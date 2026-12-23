---
name: retrospective
description: >
  Facilitate a structured 4-phase multi-agent retrospective ("What went well",
  "What could have been better", shared board + proposed Actions, and final
  consolidation) across same-workspace subagents or cross-workspace agent
  sessions (using the intercom skill). Enforces strict phase isolation,
  reactive waiting, silent scratch tracking, and read-only execution. Activate
  when running a fleet, team, or multi-agent retrospective.
license: Apache-2.0
metadata:
  category: workflows
  tags: "retrospective, multi-agent, facilitation, fleet, coordination, agile, intercom"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.1.1"
  catalog: https://skills.danicat.dev
---

# Retrospective: 4-Phase Multi-Agent Facilitation

Run a disciplined, low-bias retrospective across a fleet of agents in four strictly separated phases. Never collapse phases into a single prompt: separating positives, friction, and actions stops early opinions from anchoring reflection or jumping straight to premature fixes.

```mermaid
flowchart LR
    P1["Phase 1: What went well"] --> B1{"All N/M in?"}
    B1 --> P2["Phase 2: What could have been better"]
    P2 --> B2{"All N/M in?"}
    B2 --> P3["Phase 3: Share full board + collect Actions"]
    P3 --> B3{"All N/M in?"}
    B3 --> P4["Phase 4: Consolidate, broadcast back, report to human"]
```

---

## 1. Cross-agent communication and `intercom` dependency

A multi-agent retrospective requires reaching every participating agent cleanly. Match your transport to the participant topology before starting Phase 1:

| Participant topology | Required transport | Notes |
| :--- | :--- | :--- |
| **Same-workspace subagents or peers** (single conversation/workspace) | Built-in `send_message` tool | Message each participant directly by its `conversationId`. |
| **Cross-workspace / multi-project sessions** (e.g. a manager facilitating separate repo Product Owners) | **`intercom` skill (required dependency)** | Built-in `send_message` cannot reach sessions in other workspaces. Load the `intercom` skill (`https://skills.danicat.dev/workflows/intercom/`) before Phase 1. |

### Safe quoting for cross-workspace `intercom` broadcasts

When broadcasting prompts or synthesized boards through `intercom`, always build `--message` with a **single-quoted heredoc (`<<'EOF'`)** so the shell never expands `$HOME`, `$PATH`, `${PLUGIN_DATA}`, or backticks inside retrospective content:

```bash
MSG=$(cat <<'EOF'
[Retrospective · Phase 1/4: What went well]
Share 2 to 4 crisp, concrete bullets on what worked well.
Hold criticisms and proposed actions for Phases 2 and 3. Read-only: do not edit files.
EOF
)
python3 scripts/session.py send --id <session-id> --message "$MSG"
```

---

## 2. The 4-phase process (strictly one phase at a time)

Collect replies from every participant (or explicitly note unresponsive participants after a clear cutoff) before advancing to the next phase.

### Phase 1: What went well
- Broadcast to all participants asking **only** for **2 to 4 crisp, concrete bullets** on what worked well.
- Explicitly instruct participants to **hold criticisms for Phase 2**, **hold proposed actions for Phase 3**, and make **no code or file edits**.
- Wait reactively until all replies arrive and record them in your private scratch ledger.

### Phase 2: What could have been better
- Broadcast to all participants asking **only** for **2 to 4 candid, concrete bullets** on friction points, spec or tooling gaps, repeated boilerplate, CI or testing blind spots, or self-inflicted mistakes.
- Explicitly instruct participants to **hold proposed actions for Phase 3** (diagnose first, prescribe later).
- Wait reactively until all replies arrive and record them in your private scratch ledger.

### Phase 3: Share the full board and collect proposed Actions
- Synthesize all Phase 1 and Phase 2 inputs into one grouped **internal** fleet board showing consensus frequency (for example, `9/9 unanimous` vs. `3/9 recurring` vs. `1/9 isolated`) without pre-deciding solutions. Keep these raw vote tallies strictly internal to Phase 3 grouping; never copy vote fractions into the Phase 4 human-facing report.
- Broadcast the **full synthesized board** back to every participant so each agent sees the whole fleet's perspective before proposing fixes.
- Ask each participant for **2 to 4 concrete, outcome-oriented proposed Actions** informed by the full board.
- Wait reactively until all replies arrive.

### Phase 4: Consolidate Actions, broadcast back, and report to the human
- Deduplicate, merge, and prioritize all proposed actions into one crisp consolidated list organized by ownership bucket:
  1. **Standing team workflows** (immediate process norms)
  2. **Shared roadmap work** (cross-repo standards, shared tooling, or skill updates)
  3. **Cross-org requests** (dependencies owned by peer teams)
  4. **Repo-specific carryovers** (localized fixes per project)
- **Close the alignment loop:** Broadcast the final consolidated action list back to all participating agents so every session leaves with the same shared picture.
- **Report to the human (and publish any requested `retro.md` / board artifact):** Follow the Phase 4 report quality contract below (aligned with `plain-english` and `agent-comms-guidelines`).

#### Plain-English and visual report quality (Phase 4 contract)

Apply these four rules to **both** the human chat summary and any published `retro.md` or board artifact:

1. **Apply `plain-english` rigorously:** Lead with a verdict-first **Executive Summary** (2 to 4 tight sentences), use concrete active verbs, explain any unfamiliar term briefly on first mention (zero assumed context), and cut AI filler or throat-clearing openers.
2. **Zero implementation leaks:** Never dump commit SHAs, CLI flags, package paths, internal function or variable names, file modes, or raw code ticks into human-facing retrospective prose unless a specific human decision directly hinges on them.
3. **Zero vanity metrics or leaked vote fractions:** Strip standalone timings, activity/motion counts (such as `"10+ refinements"`, `"38 skills"`, or `"23s CI"`), and raw vote tallies (`4/5`, `2/5`) from the published report. Consensus counts belong strictly to Phase 3's internal synthesis board for grouping, never sprinkled across Phase 4 output.
4. **Scannable visual tables with non-anonymous attribution:** Prefer compact Markdown tables with short cell values and plain actor names (no `@` prefix) over dense bullet paragraphs:
   - **What Went Well:** `Highlight | Why It Mattered | Raised By`
   - **What Didn't Go So Well:** `Friction | Impact | Raised By`
   - **Proposed Actions:** `Priority | Action | Owner` (using plain `High`, `Medium`, or `Low` priority labels)

---

## 3. Operational guardrails

1. **Never poll or sleep in loops:** Broadcast each phase to all participants and end your turn immediately. Let incoming messages wake you reactively.
2. **Track replies in a private scratch ledger (`N/M received`):** Maintain a silent scratch file in your internal scratch space recording participant IDs, current phase, and verbatim replies (`N/M received`) so nothing is lost if context compacts. Never assume writing a scratch file presents information to the user, and never hand the user unrequested Markdown report files.
3. **Strictly read-only on codebases:** No participant (nor the facilitator) may edit repository files, modify configs, or run commits during the retrospective. Execute approved actions only in a follow-up step after explicit human sign-off.
4. **Preserve candid signal:** Keep dissent and isolated failure reports visible in Phase 3 rather than smoothing them away; consensus counts distinguish systemic issues from local edge cases without hiding either.
