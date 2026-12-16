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

"""
Advocu Personal API CLI for Google Developer Experts (GDE).

Supports auth verification, paginated activity listing, activity draft creation,
existing activity updates, local schema validation, --dry-run previews, and
HTTP 429 rate-limit backoff using only the Python standard library.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
import json
import os
from pathlib import Path
import re
import sys
import time
from typing import Any
from urllib import error as urllib_error
from urllib import parse as urllib_parse
from urllib import request as urllib_request

DEFAULT_BASE_URL = "https://api.advocu.com/personal-api/v1/gde"
TOKEN_ENV_VAR = "ADVOCU_API_TOKEN"
BASE_URL_ENV_VAR = "ADVOCU_BASE_URL"
USER_AGENT = "advocu-cli/0.1.0"
RATE_LIMIT_PER_MINUTE = 30

EXIT_OK = 0
EXIT_GENERAL = 1
EXIT_VALIDATION = 2
EXIT_API = 3
EXIT_AUTH = 4

DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
URL_RE = re.compile(r"^https?://(www\.)?\S+$")

LOCATION_EVENT_FORMATS = ("In-Person", "Hybrid")
HYBRID_EVENT_FORMAT = "Hybrid"
READ_ONLY_ACTIVITY_TYPES = ("github-repository", "youtube-video")
CONTENT_CREATION_TYPES = (
    "Articles",
    "Books",
    "Code contribution",
    "Demos",
    "Newsletters",
    "Podcasts",
    "Videos",
)


def _field_string(
    description: str,
    *,
    min_length: int | None = None,
    max_length: int | None = None,
    pattern: str | None = None,
    enum_count: int | None = None,
    enum_values: tuple[str, ...] | None = None,
    accepted_if: dict[str, Any] | None = None,
) -> dict[str, Any]:
    spec: dict[str, Any] = {"type": "string", "description": description}
    if min_length is not None:
        spec["minLength"] = min_length
    if max_length is not None:
        spec["maxLength"] = max_length
    if pattern is not None:
        spec["pattern"] = pattern
    if enum_values is not None:
        spec["enum"] = list(enum_values)
        spec["enumValuesCount"] = len(enum_values)
    elif enum_count is not None:
        spec["enumValuesCount"] = enum_count
    if accepted_if is not None:
        spec["acceptedIf"] = accepted_if
    return spec


def _field_integer(
    description: str,
    *,
    minimum: int | None = None,
    accepted_if: dict[str, Any] | None = None,
) -> dict[str, Any]:
    spec: dict[str, Any] = {"type": "integer", "description": description}
    if minimum is not None:
        spec["minimum"] = minimum
    if accepted_if is not None:
        spec["acceptedIf"] = accepted_if
    return spec


def _field_date(description: str) -> dict[str, Any]:
    return {
        "type": "date",
        "description": description,
        "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$",
    }


def _field_url(description: str) -> dict[str, Any]:
    return {
        "type": "url",
        "description": description,
        "maxLength": 500,
        "pattern": r"^https?:\/\/(www\.)?.*$",
    }


def _field_tags() -> dict[str, Any]:
    return {
        "type": "array[string]",
        "description": "Tags",
        "enumValuesCount": 86,
        "minItems": 0,
    }


def _field_metrics() -> dict[str, Any]:
    return {"type": "object", "description": "Activity-specific Metrics object"}


def _field_private() -> dict[str, Any]:
    return {
        "type": "boolean",
        "description": "Do you want to make this activity private?",
    }


def _event_fields(
    *,
    title_desc: str,
    date_desc: str,
    url_desc: str,
) -> dict[str, dict[str, Any]]:
    in_person_or_hybrid = {"field": "eventFormat", "in": list(LOCATION_EVENT_FORMATS)}
    hybrid_only = {"field": "eventFormat", "equals": HYBRID_EVENT_FORMAT}
    return {
        "title": _field_string(title_desc, min_length=3, max_length=200),
        "description": _field_string("What was it about?", max_length=2000),
        "tags": _field_tags(),
        "metrics": _field_metrics(),
        "eventFormat": _field_string("Select event format", enum_count=3),
        "country": _field_string(
            "Country", min_length=1, max_length=100, accepted_if=in_person_or_hybrid
        ),
        "city": _field_string(
            "City", min_length=1, max_length=100, accepted_if=in_person_or_hybrid
        ),
        "cityPlaceId": _field_string(
            "Google Place ID of the city",
            min_length=1,
            max_length=500,
            accepted_if=in_person_or_hybrid,
        ),
        "cityState": _field_string(
            "State or region of the city, e.g. California for Los Angeles",
            min_length=1,
            max_length=100,
            accepted_if=in_person_or_hybrid,
        ),
        "inPersonAttendees": _field_integer(
            "Out of all, how many people attended your session in-person?",
            minimum=0,
            accepted_if=hybrid_only,
        ),
        "activityDate": _field_date(date_desc),
        "activityUrl": _field_url(url_desc),
        "additionalInfo": _field_string("Additional information", max_length=2000),
        "private": _field_private(),
    }


ACTIVITY_SCHEMAS: dict[str, dict[str, Any]] = {
    "content-creation": {
        "endpoint": "/activity-drafts/content-creation",
        "summary": "Blog posts, articles, videos, podcasts, and open-source tutorials",
        "fields": {
            "contentType": _field_string(
                "Content type", enum_values=CONTENT_CREATION_TYPES
            ),
            "title": _field_string("What was the title?", min_length=3, max_length=200),
            "description": _field_string("What was it about?", max_length=2000),
            "tags": _field_tags(),
            "metrics": _field_metrics(),
            "activityDate": _field_date("Date published"),
            "activityUrl": _field_url("Link to Content"),
            "additionalInfo": _field_string("Additional information", max_length=2000),
            "private": _field_private(),
        },
    },
    "interaction-with-googlers": {
        "endpoint": "/activity-drafts/interaction-with-googlers",
        "summary": "Syncs, advisory calls, or collaborations with Googlers",
        "fields": {
            "title": _field_string("Title", min_length=3, max_length=200),
            "description": _field_string("Description", max_length=2000),
            "format": _field_string("Format", enum_count=8),
            "interactionType": _field_string("Interaction Type", enum_count=6),
            "tags": _field_tags(),
            "metrics": _field_metrics(),
            "activityDate": _field_date("Interaction Date"),
            "additionalInfo": _field_string("Additional information", max_length=2000),
            "additionalLinks": _field_string("Additional links", max_length=2000),
            "private": _field_private(),
        },
    },
    "mentoring": {
        "endpoint": "/activity-drafts/mentoring",
        "summary": "1:1 or group mentoring sessions for startups or developers",
        "fields": _event_fields(
            title_desc="What was the name of your mentoring session?",
            date_desc="Date of your mentoring session",
            url_desc=(
                "Event or program link (e.g. Accelerator, Solution Challenge, "
                "gdg.community.dev, or any relevant URL)"
            ),
        ),
    },
    "product-feedback-given": {
        "endpoint": "/activity-drafts/product-feedback-given",
        "summary": "Bug reports, EAP feedback, or UX reviews shared with Google teams",
        "fields": {
            "title": _field_string("Title", min_length=3, max_length=200),
            "description": _field_string("Description", max_length=2000),
            "contentType": _field_string("Content type", enum_count=2),
            "productDescription": _field_string(
                "What product was it about?", max_length=500
            ),
            "tags": _field_tags(),
            "metrics": _field_metrics(),
            "activityDate": _field_date("Participation Date"),
            "additionalInfo": _field_string("Additional information", max_length=2000),
            "private": _field_private(),
        },
    },
    "public-speaking": {
        "endpoint": "/activity-drafts/public-speaking",
        "summary": "Conference talks, meetups, panels, and webinars",
        "fields": _event_fields(
            title_desc="What was the title of your talk?",
            date_desc="Date of your talk",
            url_desc="Event link (such as gdg.community.dev) or any relevant URL",
        ),
    },
    "stories": {
        "endpoint": "/activity-drafts/stories",
        "summary": "Impact stories and community highlights",
        "fields": {
            "title": _field_string("Title of the story", min_length=3, max_length=200),
            "description": _field_string("Description", max_length=2000),
            "whyIsSignificant": _field_string(
                "Tell us more about it and why it is significant", max_length=2000
            ),
            "significanceType": _field_string("Significance type", enum_count=6),
            "activityUrl": _field_url("Link"),
            "tags": _field_tags(),
            "metrics": _field_metrics(),
            "additionalInfo": _field_string("Additional information", max_length=2000),
            "private": _field_private(),
        },
    },
    "workshop": {
        "endpoint": "/activity-drafts/workshop",
        "summary": "Hands-on training sessions, codelabs, and bootcamps",
        "fields": _event_fields(
            title_desc="What was the name of your workshop session?",
            date_desc="Date of your workshop",
            url_desc="Event link (such as gdg.community.dev) or any relevant URL",
        ),
    },
}

DRAFT_ACTIVITY_TYPES = tuple(ACTIVITY_SCHEMAS.keys())


class AdvocuError(Exception):
    """Base error carrying an explicit process exit code."""

    exit_code: int = EXIT_GENERAL


class ValidationError(AdvocuError):
    """Raised when CLI arguments or JSON payloads fail local validation."""

    exit_code: int = EXIT_VALIDATION


class ApiError(AdvocuError):
    """Raised when the Advocu API returns an error or exhausts retries."""

    exit_code: int = EXIT_API


class AuthError(AdvocuError):
    """Raised when ADVOCU_API_TOKEN is missing or rejected (401/403)."""

    exit_code: int = EXIT_AUTH


def resolve_base_url(cli_base_url: str | None) -> str:
    """Resolve and normalize the Advocu API base URL."""
    raw = (
        cli_base_url
        if cli_base_url is not None
        else os.environ.get(BASE_URL_ENV_VAR, DEFAULT_BASE_URL)
    )
    cleaned = raw.strip().rstrip("/")
    if not cleaned:
        raise ValidationError("Base URL must not be empty.")
    parsed = urllib_parse.urlsplit(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValidationError(
            f"Base URL must be a valid http(s) URL, got: {cleaned!r}"
        )
    return cleaned


def get_api_token(*, required: bool = True) -> str | None:
    """Read ADVOCU_API_TOKEN from the environment without ever printing it."""
    token = os.environ.get(TOKEN_ENV_VAR, "").strip()
    if not token:
        if required:
            raise AuthError(
                f"{TOKEN_ENV_VAR} is not set. Generate a token in Advocu "
                "(Settings > Integrations > Personal API) and run: "
                f'export {TOKEN_ENV_VAR}="<token>"'
            )
        return None
    return token


def validate_iso_datetime(value: str, flag_name: str) -> str:
    """Validate an ISO-8601 datetime query parameter such as 2026-01-01T00:00:00Z."""
    cleaned = value.strip()
    if not cleaned:
        raise ValidationError(f"{flag_name} must not be empty.")
    normalized = f"{cleaned[:-1]}+00:00" if cleaned.endswith("Z") else cleaned
    try:
        datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValidationError(
            f"{flag_name} must be a valid ISO-8601 timestamp "
            f"(e.g. 2026-01-01T00:00:00Z), got {cleaned!r}."
        ) from exc
    return cleaned


def load_json_object(json_str: str | None, input_path: str | None) -> dict[str, Any]:
    """Load a JSON object from --json, a file path, or stdin (--input -)."""
    if json_str is not None:
        source = "--json"
        raw = json_str
    elif input_path is not None:
        if input_path == "-":
            source = "stdin"
            raw = sys.stdin.read()
        else:
            path = Path(input_path)
            if not path.is_file():
                raise ValidationError(f"Input file not found: {path}")
            source = str(path)
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError as exc:
                raise ValidationError(f"Failed to read {path}: {exc}") from exc
    else:
        raise ValidationError("Provide either --json '<payload>' or --input <file|->.")

    if not raw.strip():
        raise ValidationError(f"Payload from {source} is empty.")

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid JSON in {source}: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ValidationError(
            f"Payload from {source} must be a JSON object, got {type(parsed).__name__}."
        )
    return parsed


def validate_activity_payload(
    activity_type: str,
    payload: dict[str, Any],
    *,
    allow_unknown_fields: bool = False,
    is_partial_update: bool = False,
) -> list[str]:
    """Validate an activity draft or update data dict against documented rules."""
    schema = ACTIVITY_SCHEMAS.get(activity_type)
    if schema is None:
        valid = ", ".join(DRAFT_ACTIVITY_TYPES)
        raise ValidationError(
            f"Unknown activity type {activity_type!r}. Valid types: {valid}"
        )

    if not isinstance(payload, dict) or len(payload) == 0:
        raise ValidationError("Activity payload must be a non-empty JSON object.")

    errors: list[str] = []
    fields: dict[str, dict[str, Any]] = schema["fields"]

    if not allow_unknown_fields:
        unknown = sorted(k for k in payload if k not in fields)
        if unknown:
            allowed = ", ".join(sorted(fields))
            errors.append(
                f"Unknown field(s) for '{activity_type}': {', '.join(unknown)}. "
                f"Allowed fields: {allowed}. "
                "(Pass --allow-unknown-fields if Advocu added new fields.)"
            )

    for key, value in payload.items():
        spec = fields.get(key)
        if spec is None:
            continue

        expected_type = spec["type"]
        if value is None:
            errors.append(f"Field '{key}' must not be null (omit optional fields instead).")
            continue

        if expected_type == "string":
            if not isinstance(value, str):
                errors.append(f"Field '{key}' must be a string, got {type(value).__name__}.")
                continue
            min_len = spec.get("minLength")
            max_len = spec.get("maxLength")
            if min_len is not None and len(value) < min_len:
                errors.append(
                    f"Field '{key}' length {len(value)} is below minimum {min_len}."
                )
            if max_len is not None and len(value) > max_len:
                errors.append(
                    f"Field '{key}' length {len(value)} exceeds maximum {max_len}."
                )
            if "enum" in spec and value not in spec["enum"]:
                allowed_enum = ", ".join(spec["enum"])
                errors.append(
                    f"Field '{key}' must be one of [{allowed_enum}], got {value!r}."
                )
            elif "enumValuesCount" in spec and not value.strip():
                errors.append(f"Field '{key}' must be a non-empty enum string.")

        elif expected_type == "date":
            if not isinstance(value, str) or not DATE_RE.match(value):
                errors.append(
                    f"Field '{key}' must match YYYY-MM-DD (e.g. 2026-04-15), got {value!r}."
                )
                continue
            try:
                date.fromisoformat(value)
            except ValueError:
                errors.append(f"Field '{key}' is not a valid calendar date: {value!r}.")

        elif expected_type == "url":
            if not isinstance(value, str):
                errors.append(f"Field '{key}' must be a URL string, got {type(value).__name__}.")
                continue
            max_len = spec.get("maxLength", 500)
            if len(value) > max_len:
                errors.append(
                    f"Field '{key}' length {len(value)} exceeds maximum {max_len}."
                )
            if not URL_RE.match(value):
                errors.append(
                    f"Field '{key}' must start with http:// or https:// with no whitespace, "
                    f"got {value!r}."
                )

        elif expected_type == "integer":
            if not isinstance(value, int) or isinstance(value, bool):
                errors.append(
                    f"Field '{key}' must be an integer, got {type(value).__name__}."
                )
                continue
            minimum = spec.get("minimum")
            if minimum is not None and value < minimum:
                errors.append(f"Field '{key}' must be >= {minimum}, got {value}.")

        elif expected_type == "boolean":
            if not isinstance(value, bool):
                errors.append(
                    f"Field '{key}' must be a boolean, got {type(value).__name__}."
                )

        elif expected_type == "array[string]":
            if not isinstance(value, list):
                errors.append(
                    f"Field '{key}' must be an array of strings, got {type(value).__name__}."
                )
                continue
            for idx, item in enumerate(value):
                if not isinstance(item, str) or not item.strip():
                    errors.append(
                        f"Field '{key}[{idx}]' must be a non-empty string, got {item!r}."
                    )

        elif expected_type == "object":
            if not isinstance(value, dict):
                errors.append(
                    f"Field '{key}' must be a JSON object, got {type(value).__name__}."
                )

        # Conditional acceptance checks (Accepted if ...)
        cond = spec.get("acceptedIf")
        if cond is not None:
            cond_field = cond["field"]
            has_cond_field = cond_field in payload
            if not has_cond_field and is_partial_update:
                continue
            actual = payload.get(cond_field)
            if "in" in cond and actual not in cond["in"]:
                allowed_vals = ", ".join(cond["in"])
                errors.append(
                    f"Field '{key}' is only accepted when '{cond_field}' is one of "
                    f"[{allowed_vals}], got {actual!r}."
                )
            elif "equals" in cond and actual != cond["equals"]:
                errors.append(
                    f"Field '{key}' is only accepted when '{cond_field}' is "
                    f"{cond['equals']!r}, got {actual!r}."
                )

    return errors


def normalize_patch_payload(raw_payload: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """
    Normalize a PATCH /activities/{activityId} payload into (wire_body, inner_data).

    Advocu PATCH requires {"data": { ... }}. Accepts either flat ActivityUpdateData
    fields (auto-wrapped into {"data": ...}) or an already-wrapped {"data": {...}}
    object without double-wrapping.
    """
    if len(raw_payload) == 0:
        raise ValidationError("Update payload must be a non-empty JSON object.")

    if set(raw_payload.keys()) == {"data"}:
        inner = raw_payload["data"]
        if not isinstance(inner, dict) or len(inner) == 0:
            raise ValidationError(
                "Update payload 'data' must be a non-empty JSON object."
            )
        return {"data": inner}, inner

    if "data" in raw_payload:
        raise ValidationError(
            "Ambiguous PATCH payload: pass either flat activity fields or a single "
            '{"data": {...}} wrapper object.'
        )

    return {"data": raw_payload}, raw_payload


def parse_retry_after(header_value: str | None) -> float | None:
    """Parse an HTTP Retry-After header (seconds or HTTP-date) into delay seconds."""
    if not header_value:
        return None
    cleaned = header_value.strip()
    if not cleaned:
        return None
    try:
        return max(0.0, float(cleaned))
    except ValueError:
        pass
    try:
        retry_dt = parsedate_to_datetime(cleaned)
    except (TypeError, ValueError):
        return None
    if retry_dt.tzinfo is None:
        retry_dt = retry_dt.replace(tzinfo=timezone.utc)
    delay = (retry_dt - datetime.now(timezone.utc)).total_seconds()
    return max(0.0, delay)


def format_error_body(raw_body: str) -> str:
    """Format an HTTP error response body cleanly for stderr."""
    text = raw_body.strip()
    if not text:
        return "(empty response body)"
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return text
    return json.dumps(parsed, indent=2, ensure_ascii=False)


def request_json(
    *,
    method: str,
    url: str,
    token: str,
    body: dict[str, Any] | None = None,
    timeout: float = 30.0,
    max_retries: int = 3,
    initial_backoff: float = 2.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Any:
    """Execute an authenticated JSON HTTP request with HTTP 429 retry backoff."""
    data_bytes = (
        json.dumps(body, ensure_ascii=False).encode("utf-8")
        if body is not None
        else None
    )
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }

    for attempt in range(max_retries + 1):
        req = urllib_request.Request(
            url,
            data=data_bytes,
            headers=headers,
            method=method.upper(),
        )
        try:
            with urllib_request.urlopen(req, timeout=timeout) as resp:
                status = resp.getcode()
                raw_text = resp.read().decode("utf-8", errors="replace")
                if status == 204 or not raw_text.strip():
                    return {}
                try:
                    return json.loads(raw_text)
                except json.JSONDecodeError as exc:
                    raise ApiError(
                        f"{method} {url} returned HTTP {status} with non-JSON body: "
                        f"{raw_text[:500]}"
                    ) from exc

        except urllib_error.HTTPError as exc:
            status = exc.code
            retry_header = exc.headers.get("Retry-After") if exc.headers else None
            try:
                raw_err = exc.read().decode("utf-8", errors="replace")
            finally:
                exc.close()

            if status in (401, 403):
                if status == 403 and '"cloudflare_error"' in raw_err:
                    raise ApiError(
                        f"Request blocked by Cloudflare (HTTP 403) for {method} {url}. "
                        f"Ensure a valid non-default User-Agent header is sent. "
                        f"Details: {format_error_body(raw_err)}"
                    ) from exc
                raise AuthError(
                    f"Authentication failed (HTTP {status}) for {method} {url}. "
                    f"Check {TOKEN_ENV_VAR} in Advocu "
                    "(Settings > Integrations > Personal API). "
                    f"Details: {format_error_body(raw_err)}"
                ) from exc

            if status == 429:
                retry_after = parse_retry_after(retry_header)
                if attempt < max_retries:
                    delay = (
                        retry_after
                        if retry_after is not None
                        else initial_backoff * (2**attempt)
                    )
                    print(
                        f"Rate limited (HTTP 429, limit {RATE_LIMIT_PER_MINUTE}/min). "
                        f"Retrying in {delay:.2f}s (attempt {attempt + 1}/{max_retries})...",
                        file=sys.stderr,
                    )
                    sleep_fn(delay)
                    continue
                raise ApiError(
                    f"Rate limit exceeded (HTTP 429) for {method} {url} after "
                    f"{max_retries} retries. Advocu allows at most "
                    f"{RATE_LIMIT_PER_MINUTE} requests/minute per IP. "
                    f"Details: {format_error_body(raw_err)}"
                ) from exc

            hint = ""
            if status == 400:
                hint = (
                    " Check field names, enum values, or expanded schema in Advocu "
                    "(Settings > Integrations > Personal API)."
                )
            raise ApiError(
                f"Advocu API error (HTTP {status}) for {method} {url}.{hint}\n"
                f"{format_error_body(raw_err)}"
            ) from exc

        except urllib_error.URLError as exc:
            raise AdvocuError(
                f"Network error calling {method} {url}: {exc.reason}"
            ) from exc

    raise ApiError(f"Request {method} {url} failed unexpectedly.")


def build_activities_url(
    base_url: str,
    *,
    from_date: str | None = None,
    to_date: str | None = None,
    updated_after: str | None = None,
    page: int = 0,
    size: int = 10,
) -> str:
    """Build the GET /activities URL with validated query parameters."""
    if page < 0:
        raise ValidationError(f"--page must be >= 0, got {page}.")
    if size < 1 or size > 100:
        raise ValidationError(f"--size must be between 1 and 100, got {size}.")

    params: list[tuple[str, str]] = []
    if from_date is not None:
        params.append(("from", validate_iso_datetime(from_date, "--from")))
    if to_date is not None:
        params.append(("to", validate_iso_datetime(to_date, "--to")))
    if updated_after is not None:
        params.append(
            ("updatedAfter", validate_iso_datetime(updated_after, "--updated-after"))
        )
    params.append(("page", str(page)))
    params.append(("size", str(size)))
    return f"{base_url}/activities?{urllib_parse.urlencode(params)}"


def print_json(data: Any) -> None:
    """Write formatted JSON to stdout."""
    print(json.dumps(data, indent=2, ensure_ascii=False))


def redacted_headers() -> dict[str, str]:
    """Return request headers with the Bearer token safely redacted."""
    return {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
        "Authorization": f"Bearer <{TOKEN_ENV_VAR}>",
    }


def cmd_auth_check(args: argparse.Namespace) -> int:
    """Verify ADVOCU_API_TOKEN presence and optionally run a live 1-item check."""
    base_url = resolve_base_url(args.base_url)
    token = get_api_token(required=True)
    assert token is not None

    result: dict[str, Any] = {
        "status": "ok",
        "base_url": base_url,
        "token_env": TOKEN_ENV_VAR,
        "token_set": True,
        "token_length": len(token),
        "live_check": not args.offline,
    }

    if not args.offline:
        url = build_activities_url(base_url, page=0, size=1)
        payload = request_json(
            method="GET",
            url=url,
            token=token,
            timeout=args.timeout,
            max_retries=args.max_retries,
            initial_backoff=args.initial_backoff,
        )
        content = payload.get("content") if isinstance(payload, dict) else None
        result["sample_count"] = len(content) if isinstance(content, list) else None

    print_json(result)
    return EXIT_OK


def cmd_list(args: argparse.Namespace) -> int:
    """List existing Advocu activities with optional date filters and pagination."""
    base_url = resolve_base_url(args.base_url)
    effective_size = (
        args.size if args.size is not None else (100 if args.all else 10)
    )
    if args.max_pages < 1:
        raise ValidationError(f"--max-pages must be >= 1, got {args.max_pages}.")

    first_url = build_activities_url(
        base_url,
        from_date=args.from_date,
        to_date=args.to_date,
        updated_after=args.updated_after,
        page=args.page,
        size=effective_size,
    )

    if args.dry_run:
        token = get_api_token(required=False)
        if token is None:
            print(
                f"Note: {TOKEN_ENV_VAR} is not set; export it before running live.",
                file=sys.stderr,
            )
        print_json(
            {
                "dry_run": True,
                "method": "GET",
                "url": first_url,
                "headers": redacted_headers(),
                "paginate_all": args.all,
                "max_pages": args.max_pages if args.all else 1,
                "token_set": token is not None,
            }
        )
        return EXIT_OK

    token = get_api_token(required=True)
    assert token is not None

    if not args.all:
        payload = request_json(
            method="GET",
            url=first_url,
            token=token,
            timeout=args.timeout,
            max_retries=args.max_retries,
            initial_backoff=args.initial_backoff,
        )
        print_json(payload)
        return EXIT_OK

    all_items: list[Any] = []
    pages_fetched = 0
    truncated = False
    current_page = args.page

    while pages_fetched < args.max_pages:
        url = build_activities_url(
            base_url,
            from_date=args.from_date,
            to_date=args.to_date,
            updated_after=args.updated_after,
            page=current_page,
            size=effective_size,
        )
        page_data = request_json(
            method="GET",
            url=url,
            token=token,
            timeout=args.timeout,
            max_retries=args.max_retries,
            initial_backoff=args.initial_backoff,
        )
        if not isinstance(page_data, dict) or not isinstance(
            page_data.get("content"), list
        ):
            raise ApiError(
                f"Unexpected response shape from GET {url}: expected JSON object with "
                "'content' array."
            )

        items = page_data["content"]
        all_items.extend(items)
        pages_fetched += 1

        is_last = page_data.get("last") is True
        total_pages = page_data.get("totalPages")
        reached_total = (
            isinstance(total_pages, int) and (current_page + 1) >= total_pages
        )

        if is_last or reached_total or len(items) == 0 or len(items) < effective_size:
            break

        current_page += 1
    else:
        truncated = True

    print_json(
        {
            "content": all_items,
            "count": len(all_items),
            "start_page": args.page,
            "page_size": effective_size,
            "pages_fetched": pages_fetched,
            "truncated": truncated,
        }
    )
    return EXIT_OK


def cmd_draft(args: argparse.Namespace) -> int:
    """Create a new activity draft via POST /activity-drafts/{activity_type}."""
    base_url = resolve_base_url(args.base_url)
    payload = load_json_object(args.json, args.input)

    errors = validate_activity_payload(
        args.activity_type,
        payload,
        allow_unknown_fields=args.allow_unknown_fields,
        is_partial_update=False,
    )
    if errors:
        raise ValidationError("Payload validation failed:\n- " + "\n- ".join(errors))

    url = f"{base_url}/activity-drafts/{args.activity_type}"

    if args.dry_run:
        token = get_api_token(required=False)
        if token is None:
            print(
                f"Note: {TOKEN_ENV_VAR} is not set; export it before running live.",
                file=sys.stderr,
            )
        print_json(
            {
                "dry_run": True,
                "valid": True,
                "method": "POST",
                "url": url,
                "headers": redacted_headers(),
                "body": payload,
                "token_set": token is not None,
            }
        )
        return EXIT_OK

    token = get_api_token(required=True)
    assert token is not None
    response = request_json(
        method="POST",
        url=url,
        token=token,
        body=payload,
        timeout=args.timeout,
        max_retries=args.max_retries,
        initial_backoff=args.initial_backoff,
    )
    print_json(response)
    return EXIT_OK


def cmd_update(args: argparse.Namespace) -> int:
    """Update an existing activity via PATCH /activities/{activityId}."""
    base_url = resolve_base_url(args.base_url)
    activity_id = args.activity_id.strip()
    if not activity_id:
        raise ValidationError("activity_id must not be empty.")

    raw_payload = load_json_object(args.json, args.input)
    wire_body, inner_data = normalize_patch_payload(raw_payload)

    if args.type is not None:
        errors = validate_activity_payload(
            args.type,
            inner_data,
            allow_unknown_fields=args.allow_unknown_fields,
            is_partial_update=True,
        )
        if errors:
            raise ValidationError(
                "Payload validation failed:\n- " + "\n- ".join(errors)
            )

    encoded_id = urllib_parse.quote(activity_id, safe="")
    url = f"{base_url}/activities/{encoded_id}"

    if args.dry_run:
        token = get_api_token(required=False)
        if token is None:
            print(
                f"Note: {TOKEN_ENV_VAR} is not set; export it before running live.",
                file=sys.stderr,
            )
        print_json(
            {
                "dry_run": True,
                "valid": True,
                "method": "PATCH",
                "url": url,
                "headers": redacted_headers(),
                "body": wire_body,
                "validated_type": args.type,
                "token_set": token is not None,
            }
        )
        return EXIT_OK

    token = get_api_token(required=True)
    assert token is not None
    response = request_json(
        method="PATCH",
        url=url,
        token=token,
        body=wire_body,
        timeout=args.timeout,
        max_retries=args.max_retries,
        initial_backoff=args.initial_backoff,
    )
    print_json(response)
    return EXIT_OK


def cmd_schemas(args: argparse.Namespace) -> int:
    """Print local schema metadata for one or all activity draft types."""
    if args.activity_type is not None:
        print_json(
            {
                "type": args.activity_type,
                **ACTIVITY_SCHEMAS[args.activity_type],
            }
        )
        return EXIT_OK

    print_json(
        {
            "base_url": DEFAULT_BASE_URL,
            "rate_limit_per_minute": RATE_LIMIT_PER_MINUTE,
            "patch_wrapper": '{"data": { ... }}',
            "read_only_activity_types": list(READ_ONLY_ACTIVITY_TYPES),
            "activity_types": ACTIVITY_SCHEMAS,
        }
    )
    return EXIT_OK


def _validate_non_negative_int(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Expected integer, got {raw!r}.") from exc
    if value < 0:
        raise argparse.ArgumentTypeError(f"Value must be >= 0, got {value}.")
    return value


def _validate_positive_float(raw: str) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Expected number, got {raw!r}.") from exc
    if value <= 0:
        raise argparse.ArgumentTypeError(f"Value must be > 0, got {value}.")
    return value


def _add_shared_http_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--base-url",
        default=None,
        help=(
            f"Override Advocu API base URL (default: ${BASE_URL_ENV_VAR} or "
            f"{DEFAULT_BASE_URL})."
        ),
    )
    parser.add_argument(
        "--timeout",
        type=_validate_positive_float,
        default=30.0,
        help="HTTP request timeout in seconds (default: 30).",
    )
    parser.add_argument(
        "--max-retries",
        type=_validate_non_negative_int,
        default=3,
        help="Maximum retries on HTTP 429 rate limits (default: 3).",
    )
    parser.add_argument(
        "--initial-backoff",
        type=_validate_positive_float,
        default=2.0,
        help=(
            "Initial exponential backoff in seconds when HTTP 429 omits Retry-After "
            "(default: 2.0)."
        ),
    )


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser for advocu.py."""
    parser = argparse.ArgumentParser(
        prog="advocu.py",
        description=(
            "Interact with the Advocu Personal API (GDE workspace) to verify auth, "
            "list activities, create activity drafts, and update existing activities."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # auth-check
    auth_parser = subparsers.add_parser(
        "auth-check",
        help="Verify ADVOCU_API_TOKEN is set and authenticate against GET /activities.",
    )
    auth_parser.add_argument(
        "--offline",
        action="store_true",
        help="Only check that ADVOCU_API_TOKEN is present without calling the API.",
    )
    _add_shared_http_options(auth_parser)
    auth_parser.set_defaults(func=cmd_auth_check)

    # list
    list_parser = subparsers.add_parser(
        "list",
        help="List existing activities via GET /activities.",
    )
    list_parser.add_argument(
        "--from",
        dest="from_date",
        default=None,
        help="Filter by submission date from (inclusive), e.g. 2026-01-01T00:00:00Z.",
    )
    list_parser.add_argument(
        "--to",
        dest="to_date",
        default=None,
        help="Filter by submission date to (exclusive), e.g. 2026-01-01T00:00:00Z.",
    )
    list_parser.add_argument(
        "--updated-after",
        dest="updated_after",
        default=None,
        help="Filter activities updated after this timestamp, e.g. 2026-01-01T00:00:00Z.",
    )
    list_parser.add_argument(
        "--page",
        type=int,
        default=0,
        help="Zero-based page number (default: 0).",
    )
    list_parser.add_argument(
        "--size",
        type=int,
        default=None,
        help="Page size 1-100 (default: 10, or 100 when --all is set).",
    )
    list_parser.add_argument(
        "--all",
        action="store_true",
        help="Fetch all pages starting from --page and merge content arrays.",
    )
    list_parser.add_argument(
        "--max-pages",
        type=int,
        default=50,
        help="Safety cap on pages fetched with --all (default: 50).",
    )
    list_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate arguments and print the planned HTTP request without sending it.",
    )
    _add_shared_http_options(list_parser)
    list_parser.set_defaults(func=cmd_list)

    # draft
    draft_parser = subparsers.add_parser(
        "draft",
        help="Create a new activity draft via POST /activity-drafts/{type}.",
    )
    draft_parser.add_argument(
        "activity_type",
        choices=DRAFT_ACTIVITY_TYPES,
        help="Target Advocu activity draft type.",
    )
    draft_source = draft_parser.add_mutually_exclusive_group(required=True)
    draft_source.add_argument(
        "--json",
        default=None,
        help="Inline JSON object payload.",
    )
    draft_source.add_argument(
        "--input",
        default=None,
        help="Path to a JSON file, or '-' to read from stdin.",
    )
    draft_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate payload locally and print the planned POST request without sending it.",
    )
    draft_parser.add_argument(
        "--allow-unknown-fields",
        action="store_true",
        help="Allow fields not in the local schema registry.",
    )
    _add_shared_http_options(draft_parser)
    draft_parser.set_defaults(func=cmd_draft)

    # update
    update_parser = subparsers.add_parser(
        "update",
        help='Update an existing activity via PATCH /activities/{activityId} (auto-wraps in {"data": ...}).',
    )
    update_parser.add_argument(
        "activity_id",
        help="Existing Advocu activityId.",
    )
    update_parser.add_argument(
        "--type",
        choices=DRAFT_ACTIVITY_TYPES,
        default=None,
        help="Optional activity type for local schema validation of update fields.",
    )
    update_source = update_parser.add_mutually_exclusive_group(required=True)
    update_source.add_argument(
        "--json",
        default=None,
        help='Inline JSON object (flat fields or {"data": {...}}).',
    )
    update_source.add_argument(
        "--input",
        default=None,
        help="Path to a JSON file, or '-' to read from stdin.",
    )
    update_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate payload and print the planned PATCH request without sending it.",
    )
    update_parser.add_argument(
        "--allow-unknown-fields",
        action="store_true",
        help="Allow fields not in the local schema registry when --type is set.",
    )
    _add_shared_http_options(update_parser)
    update_parser.set_defaults(func=cmd_update)

    # schemas
    schemas_parser = subparsers.add_parser(
        "schemas",
        help="Print documented activity field schemas and constraints as JSON.",
    )
    schemas_parser.add_argument(
        "activity_type",
        nargs="?",
        choices=DRAFT_ACTIVITY_TYPES,
        default=None,
        help="Optional single activity type to inspect.",
    )
    schemas_parser.set_defaults(func=cmd_schemas)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except AdvocuError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return exc.exit_code


if __name__ == "__main__":
    sys.exit(main())
