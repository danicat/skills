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
Test Suite for skill-analytics (scripts/analyze.py).

Validates:
1. SQLite schema DDL, tables, indexes, and analytical views (`v_skill_roi`,
   `v_trigger_attribution`, `v_daily_invocations`, `v_subcommand_summary`,
   `v_search_gaps`).
2. User notation parser (`::skill`, `::skill(params...)`, `//skill`, `:?query`,
   C++/CSS false-positive filtering).
3. Planner tool_call extractor (`read_file`, `view_file`, `direct_skill_view`,
   `skill_resource_view`, continuation chunk guards, `cli_invocation`,
   `.go` companion scripts, and `telemetry`).
4. Tier classification for global vs. workspace `.agents/skills/` paths.
5. Gemini 4 implicit cache-adjusted prompt-tax calculations in `v_skill_roi`.
6. Every SQL query block in `SKILL.md` and `references/queries.md`.
7. Pre-packaged CLI reports (`overview`, `roi`, `triggers`, `velocity`, `gaps`).
"""

import io
import json
import os
import pathlib
import re
import sqlite3
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)

sys.path.insert(0, SCRIPT_DIR)
import analyze


class TestSkillAnalyticsSchema(unittest.TestCase):
    """Validates DDL, tables, and views."""

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        analyze.init_db(self.conn, rebuild=True)

    def tearDown(self):
        self.conn.close()

    def test_tables_and_views_exist(self):
        cur = self.conn.cursor()
        cur.execute("SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view')")
        names = {row["name"] for row in cur.fetchall()}
        expected = {
            "skills_inventory",
            "conversations",
            "ingestion_state",
            "skill_events",
            "v_daily_invocations",
            "v_subcommand_summary",
            "v_skill_roi",
            "v_trigger_attribution",
            "v_search_gaps",
        }
        for item in expected:
            self.assertIn(item, names, f"Expected table or view '{item}' to exist in schema.")


class TestSkillAnalyticsParsersAndQueries(unittest.TestCase):
    """Validates extraction logic, ROI/trigger views, and markdown SQL queries."""

    @classmethod
    def setUpClass(cls):
        cls.conn = sqlite3.connect(":memory:")
        cls.conn.row_factory = sqlite3.Row
        analyze.init_db(cls.conn, rebuild=True)
        cls._populate_fixtures(cls.conn)

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    @classmethod
    def _populate_fixtures(cls, conn: sqlite3.Connection):
        now = "2026-10-12T12:00:00Z"
        conn.executemany(
            """
            INSERT INTO skills_inventory (
                skill_name, source_tier, source_origin, category, version,
                description, skill_path, is_always_in_prompt,
                tier1_chars, tier1_tokens_est, tier2_lines, tier2_tokens_est, synced_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("kungfu", "global", "global-gemini", "agents", "0.5.0", "Gateway skill", "/skills/kungfu/SKILL.md", 1, 320, 80, 290, 3800, now),
                ("godoctor", "plugin", "agy-game-studio", "coding", "0.2.1", "Go quality gate", "/skills/godoctor/SKILL.md", 1, 360, 90, 220, 2900, now),
                ("unused-shelfware", "plugin", "some-plugin", "coding", "0.1.0", "Never used skill", "/skills/unused/SKILL.md", 1, 400, 100, 150, 1800, now),
                ("buffer-analytics", "catalog", "danicat/skills", "analytics", "0.2.0", "Buffer SQLite", "https://skills.danicat.dev", 0, 340, 85, 160, 2100, now),
                ("skill-optimizer", "catalog", "danicat/skills", "agents", "0.5.1", "Optimize skills", "https://skills.danicat.dev", 0, 300, 75, 330, 4200, now),
            ],
        )

        conn.executemany(
            """
            INSERT INTO conversations (
                conversation_id, title, workspace_uris, git_origin_urls,
                created_at, updated_at, first_step_at, last_step_at,
                total_steps, user_input_steps, planner_steps,
                has_transcript, has_summary_db, ingested_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1, ?)
            """,
            [
                ("conv-1", "Go Refactoring", "file:///workspace/go", None, now, now, now, now, 20, 3, 10, now),
                ("conv-2", "Buffer Analytics", "file:///workspace/social", None, now, now, now, now, 30, 4, 15, now),
            ],
        )

        conn.executemany(
            """
            INSERT INTO skill_events (
                conversation_id, step_index, step_created_at, step_type,
                invocation_kind, notation_type, subcommand, target_skill,
                raw_args, subpath_or_script, page_number, trigger_mode,
                source_tier, raw_snippet, is_self_test
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("conv-1", 1, "2026-10-11T10:00:00Z", "USER_INPUT", "user_notation", "classic_//", "load", "godoctor", "//godoctor", None, 1, "user_explicit", "user_prompt", "please run //godoctor", 0),
                ("conv-1", 2, "2026-10-11T10:00:05Z", "PLANNER_RESPONSE", "direct_skill_view", None, "view_file", "kungfu", "/.gemini/config/skills/kungfu/SKILL.md", "SKILL.md", 1, "rule_driven", "global", "view_file(kungfu/SKILL.md)", 0),
                ("conv-1", 3, "2026-10-11T10:00:10Z", "PLANNER_RESPONSE", "direct_skill_view", None, "view_file", "godoctor", "/.gemini/config/plugins/agy/skills/godoctor/SKILL.md", "SKILL.md", 1, "user_explicit", "plugin", "view_file(godoctor/SKILL.md)", 0),
                ("conv-2", 1, "2026-10-12T11:00:00Z", "USER_INPUT", "user_notation", "modern_::", "load", "buffer-analytics", "::buffer-analytics", None, 1, "user_explicit", "user_prompt", "::buffer-analytics sync", 0),
                ("conv-2", 2, "2026-10-12T11:00:04Z", "PLANNER_RESPONSE", "cli_invocation", None, "load", "buffer-analytics", "load buffer-analytics", None, 1, "user_explicit", "kungfu_cli", "kungfu load buffer-analytics", 0),
                ("conv-2", 3, "2026-10-12T11:00:08Z", "PLANNER_RESPONSE", "cli_invocation", None, "load", "buffer-analytics", "load buffer-analytics/references/schema.md", "references/schema.md", 1, "autonomous", "kungfu_cli", "kungfu load buffer-analytics/references/schema.md", 0),
                ("conv-2", 4, "2026-10-12T11:00:12Z", "PLANNER_RESPONSE", "cli_invocation", None, "run", "buffer-analytics", "run buffer-analytics buffer_analytics.py sync", "buffer_analytics.py", 1, "autonomous", "kungfu_cli", "kungfu run buffer-analytics buffer_analytics.py sync", 0),
                ("conv-2", 5, "2026-10-12T11:01:00Z", "PLANNER_RESPONSE", "cli_invocation", None, "find", None, "find kubernetes helm", "kubernetes helm", 1, "autonomous", "kungfu_cli", "kungfu find kubernetes helm", 0),
            ],
        )
        conn.commit()

    def test_extract_user_notations_accuracy(self):
        known = {"godoctor", "parallel", "skill-optimizer", "buffer-analytics"}
        prompt = (
            "Let's use //godoctor and ::parallel(10 plus ::skill-optimizer!count_tokens.py "
            "and search :?telemetry schema. Ignore std::vector and https://example.com/foo."
        )
        events, explicit = analyze.extract_user_notations(
            conv_id="c1",
            step_index=1,
            step_created_at="2026-10-12T00:00:00Z",
            step_type="USER_INPUT",
            raw_content=prompt,
            known_skills=known,
        )
        self.assertIn("godoctor", explicit)
        self.assertIn("parallel", explicit)
        self.assertIn("skill-optimizer", explicit)
        notations = {(e["notation_type"], e["subcommand"], e["target_skill"]) for e in events}
        self.assertIn(("classic_//", "load", "godoctor"), notations)
        self.assertIn(("modern_::", "load", "parallel"), notations)
        self.assertIn(("modern_::", "run", "skill-optimizer"), notations)
        self.assertIn(("find_:?", "find", None), notations)

    def test_roi_and_shelfware_detection(self):
        rows = {
            r["skill_name"]: dict(r)
            for r in self.conn.execute("SELECT * FROM v_skill_roi").fetchall()
        }
        self.assertEqual(rows["unused-shelfware"]["roi_recommendation"], "SHELFWARE_CANDIDATE")
        # 100 tokens * 25 total planner_steps = 2500 uncached exposure
        self.assertEqual(rows["unused-shelfware"]["cumulative_prompt_tax_tokens"], 2500)
        # Fallback Gemini 4 95% cache discount: 100 * 2 + 0.05 * 100 * (25 - 2) = 200 + 115 = 315
        self.assertEqual(rows["unused-shelfware"]["cache_adjusted_tax_tokens"], 315)
        self.assertGreater(
            rows["unused-shelfware"]["cumulative_prompt_tax_tokens"],
            rows["unused-shelfware"]["cache_adjusted_tax_tokens"],
        )
        self.assertEqual(rows["buffer-analytics"]["resource_reads"], 1)
        self.assertEqual(rows["buffer-analytics"]["script_runs"], 1)

    def test_empirical_cache_adjusted_tax(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        analyze.init_db(conn, rebuild=True)
        now = "2026-12-05T00:00:00Z"
        conn.execute(
            """
            INSERT INTO skills_inventory (
                skill_name, source_tier, source_origin, category, version,
                description, skill_path, is_always_in_prompt,
                tier1_chars, tier1_tokens_est, tier2_lines, tier2_tokens_est, synced_at
            ) VALUES ('swarm', 'builtin', 'antigravity-builtin', 'builtin', 'unversioned',
                      'Swarm skill', '/builtin/swarm/SKILL.md', 1, 304, 76, 100, 1200, ?)
            """,
            (now,),
        )
        conn.execute(
            """
            INSERT INTO conversations (
                conversation_id, title, created_at, updated_at, first_step_at, last_step_at,
                total_steps, user_input_steps, planner_steps, cached_planner_steps,
                total_input_tokens, total_cache_read_tokens, total_output_tokens,
                has_transcript, has_summary_db, ingested_at
            ) VALUES ('conv-emp', 'Empirical Cache', ?, ?, ?, ?, 40, 4, 20, 18, 50000, 950000, 12000, 1, 1, ?)
            """,
            (now, now, now, now, now),
        )
        conn.commit()
        row = dict(conn.execute("SELECT * FROM v_skill_roi WHERE skill_name = 'swarm'").fetchone())
        # Uncached: 76 * 20 = 1520
        self.assertEqual(row["cumulative_prompt_tax_tokens"], 1520)
        # Empirical: 2 uncached turns * 76 + 18 cached turns * 76 * 0.05 = 152 + 68.4 = 220
        self.assertEqual(row["cache_adjusted_tax_tokens"], 220)
        conn.close()

    def test_slash_command_skill_extraction_and_end_to_end_ingest(self):
        content = (
            "<USER_REQUEST>/swarm build a widget</USER_REQUEST>\n"
            "/swarm is a [Slash Command]: <SKILL>\nSwarm coordinator instructions...\n</SKILL>"
        )
        events, explicit = analyze.extract_slash_command_skills(
            conv_id="c-slash",
            step_index=0,
            step_created_at="2026-12-05T00:00:00Z",
            step_type="USER_INPUT",
            raw_content=content,
            inventory={"swarm": {"source_tier": "builtin"}},
        )
        self.assertEqual(explicit, {"swarm"})
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["invocation_kind"], "slash_command")
        self.assertEqual(events[0]["subcommand"], "slash_command")
        self.assertEqual(events[0]["trigger_mode"], "user_explicit")
        self.assertEqual(events[0]["target_skill"], "swarm")

        # End-to-end ingest with real transcript token usage + slash command injection
        with tempfile.TemporaryDirectory() as tmp:
            brain_dir = pathlib.Path(tmp) / "brain"
            log_dir = brain_dir / "conv-slash-1" / ".system_generated" / "logs"
            log_dir.mkdir(parents=True)
            steps = [
                {
                    "step_index": 0,
                    "type": "USER_INPUT",
                    "created_at": "2026-12-05T01:00:00Z",
                    "content": content,
                },
                {
                    "step_index": 1,
                    "type": "PLANNER_RESPONSE",
                    "created_at": "2026-12-05T01:00:02Z",
                    "input_tokens": 25000,
                    "cache_read_tokens": 0,
                    "output_tokens": 300,
                    "tool_calls": [],
                },
                {
                    "step_index": 2,
                    "type": "PLANNER_RESPONSE",
                    "created_at": "2026-12-05T01:00:05Z",
                    "input_tokens": 1200,
                    "cache_read_tokens": 25000,
                    "output_tokens": 450,
                    "tool_calls": [],
                },
            ]
            (log_dir / "transcript.jsonl").write_text(
                "\n".join(json.dumps(s) for s in steps) + "\n", encoding="utf-8"
            )
            conn = sqlite3.connect(":memory:")
            conn.row_factory = sqlite3.Row
            analyze.init_db(conn, rebuild=True)
            analyze.ingest_conversations(
                conn=conn,
                brain_dir=brain_dir,
                summaries_db_path=pathlib.Path(tmp) / "missing_summaries.db",
                rebuild=True,
            )
            conv_row = dict(
                conn.execute("SELECT * FROM conversations WHERE conversation_id = 'conv-slash-1'").fetchone()
            )
            self.assertEqual(conv_row["planner_steps"], 2)
            self.assertEqual(conv_row["cached_planner_steps"], 1)
            self.assertEqual(conv_row["total_input_tokens"], 26200)
            self.assertEqual(conv_row["total_cache_read_tokens"], 25000)
            self.assertEqual(conv_row["total_output_tokens"], 750)

            roi_row = dict(conn.execute("SELECT * FROM v_skill_roi WHERE skill_name = 'swarm'").fetchone())
            self.assertEqual(roi_row["total_activations"], 1)
            self.assertEqual(roi_row["explicit_activations"], 1)
            self.assertEqual(roi_row["conversations_used"], 1)
            self.assertNotEqual(roi_row["roi_recommendation"], "SHELFWARE_CANDIDATE")
            conn.close()

    def test_read_file_and_go_script_extraction(self):
        known = {"ebitengineer", "sprite-design", "design-docs"}
        tool_calls = [
            {
                "name": "read_file",
                "args": {"Path": "/Users/alice/.gemini/config/plugins/agy-game-studio/skills/ebitengineer/SKILL.md"},
            },
            {
                "name": "default_api:read_file",
                "args": {
                    "Path": "/Users/alice/.gemini/config/plugins/agy-game-studio/skills/ebitengineer/SKILL.md",
                    "StartLine": 201,
                    "EndLine": 400,
                },
            },
            {
                "name": "read_file",
                "args": {"Path": "/repo/skills/game-dev/ebitengineer/references/shaders_and_text_v2.md"},
            },
            {
                "name": "run_command",
                "args": {"CommandLine": "go run game-dev/sprite-design/scripts/aseprite.go inspect hero.aseprite"},
            },
        ]
        events = analyze.extract_planner_invocations(
            conv_id="c-read",
            step_index=4,
            step_created_at="2026-11-17T07:00:00Z",
            step_type="PLANNER_RESPONSE",
            tool_calls=tool_calls,
            known_skills=known,
            explicit_skills_in_conv=set(),
        )
        skill_views = [e for e in events if e["invocation_kind"] == "direct_skill_view"]
        self.assertEqual(len(skill_views), 2)
        self.assertEqual(skill_views[0]["subcommand"], "read_file")
        self.assertEqual(skill_views[0]["page_number"], 1)
        self.assertEqual(skill_views[1]["page_number"], 2)

        res_views = [e for e in events if e["invocation_kind"] == "skill_resource_view"]
        self.assertEqual(len(res_views), 1)
        self.assertEqual(res_views[0]["target_skill"], "ebitengineer")
        self.assertEqual(res_views[0]["subpath_or_script"], "references/shaders_and_text_v2.md")

        go_runs = [e for e in events if e["subcommand"] == "script_exec"]
        self.assertEqual(len(go_runs), 1)
        self.assertEqual(go_runs[0]["target_skill"], "sprite-design")
        self.assertEqual(go_runs[0]["subpath_or_script"], "aseprite.go")

    def test_workspace_vs_global_tier_classification(self):
        self.assertEqual(
            analyze.classify_skill_path_tier("/Users/alice/.agents/skills/foo/SKILL.md"),
            ("global", 0),
        )
        self.assertEqual(
            analyze.classify_skill_path_tier("/Users/alice/projects/app/.agents/skills/foo/SKILL.md"),
            ("workspace", 0),
        )

    def test_nested_user_notation_and_telemetry(self):
        known = {"parallel", "discovery"}
        events, explicit = analyze.extract_user_notations(
            conv_id="c-nested",
            step_index=1,
            step_created_at="2026-11-17T07:05:00Z",
            step_type="USER_INPUT",
            raw_content="Please run ::parallel(10, ::discovery) now.",
            known_skills=known,
        )
        self.assertEqual(explicit, {"parallel", "discovery"})
        self.assertEqual({e["target_skill"] for e in events}, {"parallel", "discovery"})

        cli_ev = analyze.parse_kungfu_cli_segment(
            seg="kungfu telemetry status",
            conv_id="c-nested",
            step_index=2,
            step_created_at="2026-11-17T07:05:05Z",
            step_type="PLANNER_RESPONSE",
            known_skills=known,
            explicit_skills_in_conv=explicit,
        )
        self.assertIsNotNone(cli_ev)
        self.assertEqual(cli_ev["subcommand"], "telemetry")
        self.assertEqual(cli_ev["subpath_or_script"], "status")

    def test_all_reports_execute(self):
        for rpt in ("overview", "roi", "triggers", "velocity", "gaps"):
            buf = io.StringIO()
            with redirect_stdout(buf):
                analyze.run_report(self.conn, rpt, as_json=False)
            self.assertTrue(len(buf.getvalue()) > 20)

    def test_markdown_sql_queries_valid(self):
        md_files = [
            os.path.join(SKILL_DIR, "SKILL.md"),
            os.path.join(SKILL_DIR, "references", "queries.md"),
        ]
        sql_block_re = re.compile(r"```sql\s+(.*?)```", re.DOTALL)
        executed = 0
        for path in md_files:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            for match in sql_block_re.finditer(content):
                sql = match.group(1).strip()
                cur = self.conn.execute(sql)
                _ = cur.fetchall()
                executed += 1
        self.assertGreaterEqual(executed, 8)


if __name__ == "__main__":
    unittest.main()
