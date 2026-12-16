---
name: skill-analytics
description: >
  Mine and analyze Agent Skill usage, prompt-tax ROI, and trigger attribution
  from conversation transcripts. Scans conversation history and installed skill
  tiers (built-in, plugin, global, workspace, and catalog) to detect zero-use
  shelfware and tune activation descriptions. Activate when analyzing skill
  usage over time, auditing system-prompt token overhead, measuring autonomous
  vs. manual shortcut triggers, or querying conversation skill events.
license: Apache-2.0
metadata:
  category: analytics
  tags: "agent-skills, transcripts, telemetry, usage, roi"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.4.0"
  catalog: https://skills.danicat.dev
---

# Skill analytics

The `skill-analytics` skill mines local agent conversation transcripts alongside your installed skill inventory across `builtin`, `plugin`, `global`, `workspace`, and `catalog` tiers (`skill_analytics.db`). Use these metrics to prune zero-use idle skills and improve under-performing frontmatter descriptions.

## Available scripts

- `scripts/analyze.py`: CLI (`uv run scripts/analyze.py`) for syncing conversation transcripts, running ROI/trigger/velocity/gap reports, and executing ad-hoc SQL queries.

---

## Quick start and primary actions

Run all operations with `uv run scripts/analyze.py`:

```bash
# 1. Incremental sync (only parses new or modified conversation transcripts)
uv run scripts/analyze.py sync --db skill_analytics.db

# 2. Full historical rebuild (drops and re-mines all conversations from scratch)
uv run scripts/analyze.py sync --full --db skill_analytics.db

# 3. Run pre-packaged analytical reports
uv run scripts/analyze.py report overview --db skill_analytics.db
uv run scripts/analyze.py report roi --db skill_analytics.db
uv run scripts/analyze.py report triggers --db skill_analytics.db
uv run scripts/analyze.py report velocity --db skill_analytics.db
uv run scripts/analyze.py report gaps --db skill_analytics.db

# 4. Run an ad-hoc SQL query
uv run scripts/analyze.py query "SELECT skill_name, source_tier, tier1_tokens_est, total_activations, roi_recommendation FROM v_skill_roi LIMIT 15" --db skill_analytics.db
```

When you omit `--db`, the script defaults to `skill_analytics.db` in the current working directory.

---

## Prompt tax metrics

Always-in-prompt skills impose three tracked costs in `v_skill_roi`:
- **Uncached exposure (`cumulative_prompt_tax_tokens`)**: Full uncached Tier-1 exposure across every planner turn.
- **Billed token cost (`cache_adjusted_tax_tokens`)**: Estimated billed Tier-1 token cost after accounting for prompt caching.
- **Attention dilution (`tier1_tokens_est`)**: Per-turn token footprint passed through model attention alongside all other installed skills.

For underlying raw tables (`skills_inventory`, `conversations`, `ingestion_state`, `skill_events`) and column constraints, see [`references/schema.md`](references/schema.md).

---

## Analytical SQL views

| View Name | Description | Key Columns |
| :--- | :--- | :--- |
| `v_skill_roi` | Prompt tax vs. activation ROI across all tiers | `skill_name`, `source_tier`, `is_always_in_prompt`, `tier1_tokens_est`, `cumulative_prompt_tax_tokens`, `cache_adjusted_tax_tokens`, `total_activations`, `roi_recommendation` |
| `v_trigger_attribution` | Autonomous description match vs. manual triggers | `skill_name`, `source_tier`, `total_activations`, `autonomous_activations`, `explicit_activations`, `autonomous_share_pct`, `trigger_health` |
| `v_daily_invocations` | Daily time-series across event types and actions | `day`, `invocation_kind`, `action`, `prod_count`, `test_count`, `distinct_conversations` |
| `v_subcommand_summary` | Total counts and date bounds per command or shortcut | `invocation_kind`, `action`, `total_events`, `prod_events`, `self_test_events`, `conversations` |
| `v_search_gaps` | Search queries ranked by whether they led to a load | `search_query`, `invocation_kind`, `search_count`, `led_to_load_count`, `last_searched_at` |

---

## Core SQL workflows for skill portfolio tuning

Tested SQL recipes live in [`references/queries.md`](references/queries.md).

### 1. Detect idle always-in-prompt skills

Find always-in-prompt skills (`is_always_in_prompt = 1`) that add routing overhead on every turn with `0` activations:

```sql
SELECT
    skill_name,
    source_tier,
    source_origin,
    tier1_tokens_est,
    cumulative_prompt_tax_tokens,
    cache_adjusted_tax_tokens,
    roi_recommendation
FROM v_skill_roi
WHERE is_always_in_prompt = 1
  AND total_activations = 0
  AND script_runs = 0
ORDER BY tier1_tokens_est DESC;
```

### 2. Find skills whose descriptions miss autonomous triggers

Identify skills invoked via manual shortcuts because agents miss their frontmatter descriptions (`NEEDS_DESCRIPTION_TUNING` or `WEAK_AUTONOMOUS_TRIGGER`):

```sql
SELECT
    skill_name,
    source_tier,
    total_activations,
    autonomous_activations,
    explicit_activations,
    autonomous_share_pct,
    trigger_health
FROM v_trigger_attribution
WHERE trigger_health IN ('NEEDS_DESCRIPTION_TUNING', 'WEAK_AUTONOMOUS_TRIGGER')
ORDER BY explicit_activations DESC;
```

---

## Progressive disclosure and references

- **Full schema reference**: [`references/schema.md`](references/schema.md): Complete table definitions, indexes, and analytical view logic.
- **SQL query cookbook**: [`references/queries.md`](references/queries.md): Tested queries for prompt-tax ROI, trigger attribution, progressive disclosure depth, catalog gap discovery, and multi-skill workflows.
