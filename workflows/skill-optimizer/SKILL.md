---
name: skill-optimizer
description: >
  Guide for authoring, auditing, and refining Agent Skills. Covers frontmatter,
  progressive disclosure token budgets, trigger tuning, bundled scripts, and a
  plain-English, forward-looking readability and self-audit pass. Activate when
  creating new skills or refining existing ones.
license: Apache-2.0
metadata:
  category: workflows
  tags: "skills, agent-skills, optimization, standards, readability"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.7.0"
  catalog: https://skills.danicat.dev
---

# Agent Skill Optimizer

Use this playbook to author, audit, and refine Agent Skills. Every rule aims for low token cost, crisp cold-reader prose, and reliable routing across any agent host.

## Available scripts

- **`scripts/count_tokens.py`**: Audits skills and category folders against Tier 1, Tier 2, and Tier 3 token budgets.

---

## 1. Progressive disclosure token limits

Skills load in three tiers so idle skills never crowd the prompt:

1. **Tier 1: Routing metadata (50 to 100 words, <= 150 tokens):**
   - Contains `name` (1 to 64 chars) and `description` (1 to 1024 chars).
   - Loads at session start for every available skill so the host routes tasks cleanly.
   - Keep routing cost at or below 150 tokens (aim near 100 tokens).

2. **Tier 2: Skill body (<= 5,000 tokens, <= 500 lines):**
   - Covers the Markdown body of `SKILL.md` below frontmatter.
   - Loads into active context only when the skill activates.
   - Keep bodies strictly at or below 5,000 tokens and 500 lines. Move long schemas, tables, and guides into Tier 3.

3. **Tier 3: On-demand files:**
   - Load these subfolders only when a task needs them:
     - `references/`: Focused guides, schemas, cheat sheets, and templates.
     - `scripts/`: Executable helper tools and scripts.
     - `assets/`: Static templates, seed data, or starter files.

---

## 2. Frontmatter and metadata rules

Every skill starts with valid YAML frontmatter holding core IDs, a license, and a catalog URL:

```yaml
---
name: my-skill
description: >
  Short summary of what the skill covers and the outcome it delivers. Name key
  tools or formats plainly. Activate when facing the core problem or task.
license: Apache-2.0
metadata:
  category: coding
  tags: "go, refactoring, testing, quality"
  author: Maintainer Name (maintainer@example.com)
  version: "1.0.0"
  catalog: https://skills.example.com
compatibility: Requires Go 1.22+
allowed-tools: Bash(go:*) Read
---
```

### Top-level fields
- `name` (required): 1 to 64 chars, lowercase letters, digits, and single hyphens (`a-z`, `0-9`, `-`). Match the skill folder name exactly.
- `description` (required): 1 to 1024 chars. Follow the three-part blueprint below and focus on user value.
- `license` (required): Short SPDX ID (`Apache-2.0`, `MIT`) or path to a bundled license file.
- `compatibility` (optional): Plain string stating runtime needs (for example `Requires Python 3.12+ and uv`, max 500 chars). Keep it flat with zero nested YAML.
- `allowed-tools` (optional): Space-separated list of pre-approved tools.

### Metadata block (`metadata`)
- `category`: Domain folder name (`coding`, `workflows`, `writing`, `analytics`, `design`, `agentic-agile`, `game-dev`, `media`).
- `tags`: 3 to 6 domain keywords for search. Skip the skill name itself and skip noise words like `cli` or `json`.
- `author`: Maintainer name and contact (`Name (email@example.com)`).
- `version`: Semantic version (`MAJOR.MINOR.PATCH`).
- `catalog`: Base URL of the catalog hosting the skill (serving `.well-known/agent-skills/index.json`). Skip extra `homepage` and `repository` fields when one `catalog` URL covers provenance; that saves 60 to 80 tokens per skill.

### Zero contamination
Keep every public skill portable and safe to publish:
- **No machine paths:** Strip personal home paths and local machine layouts.
- **No private context:** Strip internal team names, private channels, and corporate URLs.
- **No secrets:** Strip API keys, personal tokens, and private credentials.

### Optional Agent Skills MCP Server
Connect `https://agentskills.io/mcp` in your host MCP config to query live Agent Skills docs while authoring.

---

## 3. Six-stage skill audit and refinement workflow

Run these six stages in order when creating or updating any skill.

### Stage 1: Structure and file layout
- Confirm frontmatter `name` matches the directory name.
- Check Tier 1 and Tier 2 budgets with `scripts/count_tokens.py`:
  ```bash
  uv run scripts/count_tokens.py path/to/my-skill/SKILL.md
  uv run scripts/count_tokens.py ../../workflows/ --heuristic-only
  uv run scripts/count_tokens.py path/to/my-skill/SKILL.md --json
  ```
  Auth uses local ADC or `GEMINI_API_KEY`; pass `--heuristic-only` for fast offline checks.
- Move reference guides over 100 lines into `references/` or `assets/`, and state clearly when the agent should read each file.
- Use clean relative paths from the skill root (`scripts/tool.py`, `references/guide.md`). Omit category prefixes, absolute paths, and template tokens like `{skillDir}` or `{baseDir}`.
- List every bundled script in an `## Available scripts` section near the top of `SKILL.md`.

### Stage 2: Description, triggers, and tags
Every word in `description` burns startup tokens on every session. Keep it centered on user value and omit internal plumbing (storage engines, regexes, cache layouts, or parser internals).

Use this three-part shape:

```text
[1. Concrete Scope] + [2. Key Capability] + [3. Clear User Triggers]
```

1. **Concrete scope:** State what the skill does in plain English and name the real outputs it handles.
2. **Key capability:** Name the main benefit plainly (such as isolated parallel checks or fail-closed audits) and skip internal storage or parser details.
3. **Clear triggers:** Anchor activation to real user goals, problem traits, and tool names.
   - **Zero pushy wording:** Drop lines like "Activate even if the user does not mention...". Pushy triggers cause false activations across normal chats.
   - **Describe real problem traits:** State the exact task symptoms and domain terms that call for this skill.
   - **Respect host slash commands:** Avoid triggers that collide with built-in commands like `/swarm`, `/grill-me`, `/boost`, `/teamwork`, or `/plan`.

### Stage 3: Skill body design
Keep Tier 2 prose sharp, direct, and easy to scan:

1. **Teach concrete workflows:** Give repeatable steps, commands, and checks that tell the agent what to do and verify.
2. **Keep prose easy to scan:** Target Gunning Fog at or below 12 (General Audiences) and turn multi-step flows into short checklists (`- [ ] Step 1...`).
3. **Focus on user value:** Name user outcomes plainly and cut internal plumbing or marketing hype words ("cutting-edge", "blazing-fast", "world-class", "game-changing").
4. **Hide internals behind scripts and MCP tools:** Keep only the user goal and the exact commands, flags, or API contracts the agent must call.
5. **Stay self-contained:** Make each skill work on its own. Cross-link sibling skills only when the skill explicitly coordinates a multi-skill workflow.
6. **Design for native reasoning:** Spend tokens on non-obvious invariants, breaking API traps, and exact verification commands. Skip basic coding tutorials the model already knows.

### Stage 4: Bundled script standards
Follow these rules for any helper inside `scripts/`:

- **Relative invocations:** Run examples from the skill root (`uv run scripts/analyze.py input.json`).
- **Clear setup and auth:** State the runtime (`uv`, `deno`, `bun`, `node`), expected flags, and auth mode (ADC, env var, OAuth, or offline).
- **Non-interactive CLI:** Read inputs from flags, env vars, or stdin. Never block on interactive prompts.
- **Inline dependencies:** Use PEP 723 headers (`# /// script ... # ///`) for Python via `uv run`, or native imports for Deno and Bun.
- **Clean output and errors:** Provide `--help`, send structured JSON or CSV to stdout, send logs to stderr, support `--dry-run` for stateful actions, and print actionable error messages.

### Stage 5: Operational patterns
Use proven building blocks where they prevent real failures:

- **Gotchas and edge cases:** Document schema quirks, platform limits, and exact recovery steps.
- **Copy-ready templates:** Supply short Markdown, YAML, or JSON templates for expected outputs.
- **Validation loops:** Require running a validator, fixing all reported errors, and re-running until clean.
- **Plan, validate, execute:** For batch or risky actions, generate a plan, validate it first, and execute only after checks pass.

### Stage 6: Plain-English, forward-looking, and self-audit pass
Run this three-step refinement pass before finishing any new or edited skill:

1. **Cold-reader and timeless audit:** Strip past-version history, legacy comparisons, meta-commentary, and volatile counts. Write every rule so a cold reader understands it today without past context.
2. **Sentence and jargon tightening:** Break long multi-clause bullets into short active sentences (roughly 13 to 18 words on average). Swap heavy noun stacks for everyday verbs while keeping every technical contract intact.
3. **Advisory readability and self-audit check (dogfooding):** Run your preferred advisory readability and slop checker alongside `scripts/count_tokens.py` against the budgets in Section 1 and Stage 3, then confirm the skill obeys every rule it teaches:
   - Zero gratuitous inline backticks around plain prose words or phrases.
   - Zero negative-parallelism self-echoes (avoid "X, not Y" phrasing).
   - Zero narrow personal leaks, zero em dashes, and zero catalog-specific shortcut syntax leaks.
