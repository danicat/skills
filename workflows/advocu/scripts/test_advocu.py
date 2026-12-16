#!/usr/bin/env python3
# Copyright 2026 Daniela Petruzalek
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///

"""Unit and HTTP contract tests for workflows/advocu/scripts/advocu.py."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib import parse as urllib_parse

SCRIPT_DIR = Path(__file__).resolve().parent
SCRIPT_PATH = SCRIPT_DIR / "advocu.py"
sys.path.insert(0, str(SCRIPT_DIR))

import advocu  # noqa: E402


class FakeAdvocuState:
    """Shared request recorder and response router for the local test server."""

    def __init__(self, expected_token: str = "test-secret-token-value") -> None:
        self.expected_token = expected_token
        self.requests: list[dict[str, object]] = []
        self.rate_limit_failures_remaining = 0
        self.retry_after_header: str | None = None
        self.force_status: int | None = None
        self.force_body: dict[str, object] | None = None
        self.pages: dict[int, list[dict[str, object]]] = {
            0: [{"activityId": "act-1", "type": "content-creation"}],
        }


def start_fake_server(state: FakeAdvocuState) -> tuple[ThreadingHTTPServer, str]:
    """Start an ephemeral localhost HTTP server mimicking Advocu Personal API."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

        def _send_json(
            self,
            status: int,
            payload: dict[str, object],
            extra_headers: dict[str, str] | None = None,
        ) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            if extra_headers:
                for k, v in extra_headers.items():
                    self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def _handle(self, method: str) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else ""
            parsed_url = urllib_parse.urlsplit(self.path)
            query = urllib_parse.parse_qs(parsed_url.query)

            state.requests.append(
                {
                    "method": method,
                    "path": parsed_url.path,
                    "query": query,
                    "auth": self.headers.get("Authorization"),
                    "content_type": self.headers.get("Content-Type"),
                    "user_agent": self.headers.get("User-Agent"),
                    "body": json.loads(raw_body) if raw_body else None,
                }
            )

            if self.headers.get("Authorization") != f"Bearer {state.expected_token}":
                self._send_json(401, {"error": "Unauthorized"})
                return

            if state.rate_limit_failures_remaining > 0:
                state.rate_limit_failures_remaining -= 1
                headers = {}
                if state.retry_after_header is not None:
                    headers["Retry-After"] = state.retry_after_header
                self._send_json(
                    429,
                    {"error": "Too Many Requests"},
                    extra_headers=headers,
                )
                return

            if state.force_status is not None:
                self._send_json(
                    state.force_status,
                    state.force_body or {"error": "Forced error"},
                )
                return

            if method == "GET" and parsed_url.path == "/personal-api/v1/gde/activities":
                page = int(query.get("page", ["0"])[0])
                size = int(query.get("size", ["10"])[0])
                items = state.pages.get(page, [])[:size]
                self._send_json(200, {"content": items})
                return

            if method == "POST" and parsed_url.path.startswith(
                "/personal-api/v1/gde/activity-drafts/"
            ):
                self._send_json(201, {"id": "draft-12345"})
                return

            if method == "PATCH" and parsed_url.path.startswith(
                "/personal-api/v1/gde/activities/"
            ):
                activity_id = parsed_url.path.rsplit("/", 1)[-1]
                body_obj = json.loads(raw_body)
                self._send_json(
                    200,
                    {
                        "activityId": activity_id,
                        "type": "content-creation",
                        "data": body_obj.get("data", {}),
                        "submissionDate": "2026-01-10T12:00:00Z",
                        "updatedDate": "2026-04-15T09:30:00Z",
                    },
                )
                return

            self._send_json(404, {"error": f"Not found: {method} {parsed_url.path}"})

        def do_GET(self) -> None:
            self._handle("GET")

        def do_POST(self) -> None:
            self._handle("POST")

        def do_PATCH(self) -> None:
            self._handle("PATCH")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
    )
    thread.start()
    host, port = server.server_address
    base_url = f"http://{host}:{port}/personal-api/v1/gde"
    return server, base_url


def run_cli(
    args: list[str],
    *,
    env_overrides: dict[str, str | None] | None = None,
    stdin_text: str | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run advocu.py as a subprocess with deterministic environment."""
    env = os.environ.copy()
    env.pop(advocu.TOKEN_ENV_VAR, None)
    env.pop(advocu.BASE_URL_ENV_VAR, None)
    if env_overrides:
        for k, v in env_overrides.items():
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


class SchemaValidationTests(unittest.TestCase):
    """Tests for local payload validation across all 7 activity types."""

    def test_valid_content_creation(self) -> None:
        errors = advocu.validate_activity_payload(
            "content-creation",
            {
                "contentType": "Articles",
                "title": "Debugging Go escape analysis",
                "description": "Walkthrough of heap allocations.",
                "tags": ["Go", "Cloud"],
                "metrics": {"readers": 1200},
                "activityDate": "2026-04-10",
                "activityUrl": "https://example.com/go-escape-analysis",
                "additionalInfo": "Featured in newsletter",
                "private": False,
            },
        )
        self.assertEqual(errors, [])

    def test_content_creation_enforces_verified_content_type_enum(self) -> None:
        for valid_type in advocu.CONTENT_CREATION_TYPES:
            errors = advocu.validate_activity_payload(
                "content-creation",
                {"title": "Sample Title", "contentType": valid_type},
            )
            self.assertEqual(errors, [], f"Expected {valid_type!r} to be valid")

        bad_errors = advocu.validate_activity_payload(
            "content-creation",
            {"title": "Sample Title", "contentType": "Article"},
        )
        self.assertEqual(len(bad_errors), 1)
        self.assertIn("Articles", bad_errors[0])
        self.assertIn("Videos", bad_errors[0])

    def test_rejects_unknown_fields_by_default(self) -> None:
        # interaction-with-googlers uses additionalLinks, not activityUrl
        errors = advocu.validate_activity_payload(
            "interaction-with-googlers",
            {
                "title": "API review sync",
                "activityUrl": "https://example.com/notes",
            },
        )
        self.assertTrue(any("Unknown field" in e for e in errors))

        allowed_errors = advocu.validate_activity_payload(
            "interaction-with-googlers",
            {
                "title": "API review sync",
                "activityUrl": "https://example.com/notes",
            },
            allow_unknown_fields=True,
        )
        self.assertEqual(allowed_errors, [])

    def test_stories_rejects_activity_date(self) -> None:
        errors = advocu.validate_activity_payload(
            "stories",
            {"title": "Community impact story", "activityDate": "2026-04-10"},
        )
        self.assertTrue(any("activityDate" in e for e in errors))

    def test_validates_lengths_dates_urls_and_types(self) -> None:
        errors = advocu.validate_activity_payload(
            "content-creation",
            {
                "title": "Hi",  # below min 3
                "activityDate": "2026-02-30",  # invalid calendar date
                "activityUrl": "ftp://example.com/post",  # wrong scheme
                "private": "yes",  # not bool
                "tags": ["Go", ""],  # empty string in array
                "metrics": "100",  # not dict
            },
        )
        self.assertEqual(len(errors), 6)

    def test_conditional_event_format_location_rules(self) -> None:
        # Missing or non-In-Person/Hybrid eventFormat rejects city/country
        for activity_type in ("mentoring", "public-speaking", "workshop"):
            errors = advocu.validate_activity_payload(
                activity_type,
                {
                    "title": "Go Workshop",
                    "eventFormat": "Virtual",
                    "country": "Brazil",
                    "city": "Sao Paulo",
                },
            )
            self.assertEqual(len(errors), 2)

            # In-Person accepts location fields but rejects inPersonAttendees
            errors_in_person = advocu.validate_activity_payload(
                activity_type,
                {
                    "title": "Go Workshop",
                    "eventFormat": "In-Person",
                    "country": "Brazil",
                    "city": "Sao Paulo",
                    "cityPlaceId": "ChIJ0WGkg4FEzpQRrlsz_whLqZs",
                    "cityState": "Sao Paulo",
                    "inPersonAttendees": 45,
                },
            )
            self.assertEqual(len(errors_in_person), 1)
            self.assertIn("inPersonAttendees", errors_in_person[0])

            # Hybrid accepts both location fields and inPersonAttendees
            errors_hybrid = advocu.validate_activity_payload(
                activity_type,
                {
                    "title": "Go Workshop",
                    "eventFormat": "Hybrid",
                    "country": "Brazil",
                    "city": "Sao Paulo",
                    "inPersonAttendees": 45,
                },
            )
            self.assertEqual(errors_hybrid, [])

    def test_bool_is_not_accepted_as_integer(self) -> None:
        errors = advocu.validate_activity_payload(
            "public-speaking",
            {
                "title": "Keynote Talk",
                "eventFormat": "Hybrid",
                "inPersonAttendees": True,
            },
        )
        self.assertTrue(any("integer" in e for e in errors))

    def test_partial_patch_allows_location_without_resending_event_format(self) -> None:
        errors = advocu.validate_activity_payload(
            "public-speaking",
            {"city": "London", "country": "United Kingdom"},
            is_partial_update=True,
        )
        self.assertEqual(errors, [])

    def test_normalize_patch_payload_wrapping(self) -> None:
        wire, inner = advocu.normalize_patch_payload({"title": "Updated Title"})
        self.assertEqual(wire, {"data": {"title": "Updated Title"}})
        self.assertEqual(inner, {"title": "Updated Title"})

        wire2, inner2 = advocu.normalize_patch_payload(
            {"data": {"title": "Already Wrapped"}}
        )
        self.assertEqual(wire2, {"data": {"title": "Already Wrapped"}})
        self.assertEqual(inner2, {"title": "Already Wrapped"})

        with self.assertRaises(advocu.ValidationError):
            advocu.normalize_patch_payload({})

        with self.assertRaises(advocu.ValidationError):
            advocu.normalize_patch_payload({"data": {"title": "x"}, "title": "y"})


class HttpContractAndCliTests(unittest.TestCase):
    """End-to-end CLI tests against an ephemeral localhost HTTP server."""

    def setUp(self) -> None:
        self.state = FakeAdvocuState()
        self.server, self.base_url = start_fake_server(self.state)

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def test_auth_check_missing_token_fails_fast(self) -> None:
        proc = run_cli(["auth-check", "--base-url", self.base_url])
        self.assertEqual(proc.returncode, advocu.EXIT_AUTH)
        self.assertIn("ADVOCU_API_TOKEN", proc.stderr)
        self.assertEqual(len(self.state.requests), 0)

    def test_auth_check_success_never_prints_token(self) -> None:
        proc = run_cli(
            ["auth-check", "--base-url", self.base_url],
            env_overrides={advocu.TOKEN_ENV_VAR: self.state.expected_token},
        )
        self.assertEqual(proc.returncode, advocu.EXIT_OK, proc.stderr)
        self.assertNotIn(self.state.expected_token, proc.stdout)
        self.assertNotIn(self.state.expected_token, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["status"], "ok")
        self.assertTrue(data["token_set"])
        self.assertTrue(data["live_check"])
        self.assertEqual(data["sample_count"], 1)

    def test_auth_check_401_exits_with_auth_code(self) -> None:
        proc = run_cli(
            ["auth-check", "--base-url", self.base_url],
            env_overrides={advocu.TOKEN_ENV_VAR: "wrong-token"},
        )
        self.assertEqual(proc.returncode, advocu.EXIT_AUTH)
        self.assertIn("HTTP 401", proc.stderr)
        self.assertNotIn("wrong-token", proc.stderr)

    def test_sends_explicit_cli_user_agent_and_distinguishes_cloudflare_403(self) -> None:
        self.state.force_status = 403
        self.state.force_body = {
            "cloudflare_error": True,
            "error_code": 1010,
            "title": "Error 1010: Access denied",
        }
        proc = run_cli(
            ["auth-check", "--base-url", self.base_url],
            env_overrides={advocu.TOKEN_ENV_VAR: self.state.expected_token},
        )
        self.assertEqual(proc.returncode, advocu.EXIT_API)
        self.assertIn("Cloudflare", proc.stderr)
        self.assertEqual(self.state.requests[0]["user_agent"], advocu.USER_AGENT)

    def test_list_filters_and_pagination_all(self) -> None:
        self.state.pages = {
            0: [{"activityId": "a1"}, {"activityId": "a2"}],
            1: [{"activityId": "a3"}],
        }
        proc = run_cli(
            [
                "list",
                "--base-url",
                self.base_url,
                "--from",
                "2026-01-01T00:00:00Z",
                "--to",
                "2026-12-31T23:59:59Z",
                "--updated-after",
                "2026-02-01T00:00:00Z",
                "--size",
                "2",
                "--all",
            ],
            env_overrides={advocu.TOKEN_ENV_VAR: self.state.expected_token},
        )
        self.assertEqual(proc.returncode, advocu.EXIT_OK, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["count"], 3)
        self.assertEqual(payload["pages_fetched"], 2)
        self.assertFalse(payload["truncated"])
        self.assertEqual([x["activityId"] for x in payload["content"]], ["a1", "a2", "a3"])
        first_query = self.state.requests[0]["query"]
        self.assertEqual(first_query["from"], ["2026-01-01T00:00:00Z"])
        self.assertEqual(first_query["to"], ["2026-12-31T23:59:59Z"])
        self.assertEqual(first_query["updatedAfter"], ["2026-02-01T00:00:00Z"])

    def test_draft_dry_run_makes_no_network_calls_and_redacts_token(self) -> None:
        payload = json.dumps(
            {
                "title": "Writing clear Go skills",
                "activityDate": "2026-04-12",
                "activityUrl": "https://example.com/go-skills",
            }
        )
        proc = run_cli(
            [
                "draft",
                "content-creation",
                "--json",
                payload,
                "--dry-run",
                "--base-url",
                self.base_url,
            ],
            env_overrides={advocu.TOKEN_ENV_VAR: self.state.expected_token},
        )
        self.assertEqual(proc.returncode, advocu.EXIT_OK, proc.stderr)
        self.assertEqual(len(self.state.requests), 0)
        self.assertNotIn(self.state.expected_token, proc.stdout)
        out = json.loads(proc.stdout)
        self.assertTrue(out["dry_run"])
        self.assertEqual(out["method"], "POST")
        self.assertTrue(out["url"].endswith("/activity-drafts/content-creation"))
        self.assertEqual(out["headers"]["Authorization"], "Bearer <ADVOCU_API_TOKEN>")

    def test_draft_live_post_from_stdin_and_file(self) -> None:
        body = {
            "title": "GDE Product Feedback",
            "productDescription": "Gemini API structured outputs",
            "activityDate": "2026-04-10",
        }
        proc = run_cli(
            [
                "draft",
                "product-feedback-given",
                "--input",
                "-",
                "--base-url",
                self.base_url,
            ],
            env_overrides={advocu.TOKEN_ENV_VAR: self.state.expected_token},
            stdin_text=json.dumps(body),
        )
        self.assertEqual(proc.returncode, advocu.EXIT_OK, proc.stderr)
        self.assertEqual(json.loads(proc.stdout), {"id": "draft-12345"})
        self.assertEqual(len(self.state.requests), 1)
        req = self.state.requests[0]
        self.assertEqual(req["method"], "POST")
        self.assertEqual(req["body"], body)

        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = Path(tmpdir) / "payload.json"
            file_path.write_text(json.dumps(body), encoding="utf-8")
            proc2 = run_cli(
                [
                    "draft",
                    "product-feedback-given",
                    "--input",
                    str(file_path),
                    "--base-url",
                    self.base_url,
                ],
                env_overrides={advocu.TOKEN_ENV_VAR: self.state.expected_token},
            )
            self.assertEqual(proc2.returncode, advocu.EXIT_OK, proc2.stderr)

    def test_update_wraps_in_data_object(self) -> None:
        proc = run_cli(
            [
                "update",
                "act-999",
                "--type",
                "content-creation",
                "--json",
                json.dumps({"title": "Refined Post Title"}),
                "--base-url",
                self.base_url,
            ],
            env_overrides={advocu.TOKEN_ENV_VAR: self.state.expected_token},
        )
        self.assertEqual(proc.returncode, advocu.EXIT_OK, proc.stderr)
        self.assertEqual(len(self.state.requests), 1)
        req = self.state.requests[0]
        self.assertEqual(req["method"], "PATCH")
        self.assertEqual(req["path"], "/personal-api/v1/gde/activities/act-999")
        self.assertEqual(req["body"], {"data": {"title": "Refined Post Title"}})
        resp = json.loads(proc.stdout)
        self.assertEqual(resp["activityId"], "act-999")
        self.assertEqual(resp["data"]["title"], "Refined Post Title")

    def test_rate_limit_429_retries_and_succeeds(self) -> None:
        self.state.rate_limit_failures_remaining = 2
        self.state.retry_after_header = "0.01"
        sleeps: list[float] = []

        result = advocu.request_json(
            method="GET",
            url=f"{self.base_url}/activities?page=0&size=1",
            token=self.state.expected_token,
            max_retries=3,
            initial_backoff=1.0,
            sleep_fn=sleeps.append,
        )
        self.assertEqual(result, {"content": [{"activityId": "act-1", "type": "content-creation"}]})
        self.assertEqual(sleeps, [0.01, 0.01])
        self.assertEqual(len(self.state.requests), 3)

    def test_rate_limit_429_exponential_backoff_exhausted(self) -> None:
        self.state.rate_limit_failures_remaining = 5
        self.state.retry_after_header = None
        sleeps: list[float] = []

        with self.assertRaises(advocu.ApiError) as ctx:
            advocu.request_json(
                method="GET",
                url=f"{self.base_url}/activities?page=0&size=1",
                token=self.state.expected_token,
                max_retries=2,
                initial_backoff=1.5,
                sleep_fn=sleeps.append,
            )
        self.assertEqual(ctx.exception.exit_code, advocu.EXIT_API)
        self.assertEqual(sleeps, [1.5, 3.0])

    def test_http_400_surfaces_validation_details(self) -> None:
        self.state.force_status = 400
        self.state.force_body = {
            "message": "Invalid enum value",
            "field": "contentType",
        }
        proc = run_cli(
            [
                "draft",
                "content-creation",
                "--json",
                json.dumps({"title": "Valid Title", "contentType": "Articles", "tags": ["BadTag"]}),
                "--base-url",
                self.base_url,
            ],
            env_overrides={advocu.TOKEN_ENV_VAR: self.state.expected_token},
        )
        self.assertEqual(proc.returncode, advocu.EXIT_API)
        self.assertIn("HTTP 400", proc.stderr)
        self.assertIn("Invalid enum value", proc.stderr)

    def test_schemas_offline_output(self) -> None:
        proc = run_cli(["schemas"])
        self.assertEqual(proc.returncode, advocu.EXIT_OK, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(len(data["activity_types"]), 7)
        self.assertIn("stories", data["activity_types"])

        single = run_cli(["schemas", "mentoring"])
        self.assertEqual(single.returncode, advocu.EXIT_OK, single.stderr)
        mentoring = json.loads(single.stdout)
        self.assertEqual(mentoring["type"], "mentoring")
        self.assertIn("inPersonAttendees", mentoring["fields"])


if __name__ == "__main__":
    unittest.main()
