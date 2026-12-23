---
name: retrospective
description: >
  Run a four-phase multi-agent retrospective ("What went well", "What could be
  better", shared board + actions, and final wrap-up) across same-workspace
  subagents or cross-workspace sessions via intercom. Keeps phases separate,
  waits for replies without polling, tracks notes in private scratch, and stays
  read-only. Use when running a team or fleet retrospective.
license: Apache-2.0
metadata:
  category: agentic-agile
  tags: "retrospective, agentic-agile, multi-agent, facilitation, fleet, coordination, agile, intercom"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.2.0"
  catalog: https://skills.danicat.dev
---

# Retrospective: Four-Phase Multi-Agent Review

Run a crisp, low-bias retrospective across an agent fleet in four separate phases. Never merge phases into one prompt. Splitting wins, friction, and actions stops early voices from biasing the room or jumping straight to fixes.

```mermaid
flowchart LR
    P1["Phase 1: What went well"] --> B1{"All N/M in?"}
    B1 --> P2["Phase 2: What could be better"]
    P2 --> B2{"All N/M in?"}
    B2 --> P3["Phase 3: Full board + Actions"]
    P3 --> B3{"All N/M in?"}
    B3 --> P4["Phase 4: Merge, broadcast, report"]
```

---

## 1. Pick the message channel

Make sure you can reach every agent before Phase 1 starts:

| Agent layout | Channel to use | Notes |
| :--- | :--- | :--- |
| **Same-workspace subagents or peers** | Built-in `send_message` | Send straight to each agent's `conversationId`. |
| **Cross-workspace sessions** (separate repo owners) | **`intercom` skill** | `send_message` cannot cross workspaces. Load `intercom` (`https://skills.danicat.dev/workflows/intercom/`) before Phase 1. |

### Safe quoting for `intercom` messages

Build every `--message` with a **single-quoted heredoc (`<<'EOF'`)**. That keeps the shell from expanding `$HOME`, `$PATH`, `${PLUGIN_DATA}`, or backticks in transit:

```bash
MSG=$(cat <<'EOF'
[Retrospective · Phase 1/4: What went well]
Share 2 to 4 short, concrete bullets on what worked well.
Hold friction for Phase 2 and actions for Phase 3. Read-only: do not edit files.
EOF
)
python3 scripts/session.py send --id <session-id> --message "$MSG"
```

---

## 2. Four phases, one at a time

Wait for replies from every agent before moving on. If an agent stays silent past a clear cutoff, note it and proceed.

### Phase 1: What went well
- Ask every agent for **2 to 4 short, concrete bullets** on what worked well.
- Tell agents to **hold friction for Phase 2**, **hold actions for Phase 3**, and make **zero file edits**.
- Wait for all replies and save them in your private scratch file.

### Phase 2: What could be better
- Ask every agent for **2 to 4 candid, concrete bullets** on friction, spec or tool gaps, repeat work, test blind spots, or mistakes.
- Tell agents to **hold actions for Phase 3**. Diagnose first; prescribe later.
- Wait for all replies and save them in your private scratch file.

### Phase 3: Share the full board and collect actions
- Group all Phase 1 and Phase 2 notes into one **internal** board. Mark group frequency (like `9/9`, `3/9`, or `1/9`) so agents see patterns without pre-picking fixes.
- Keep raw vote fractions inside Phase 3 only. Never copy vote counts into the Phase 4 human report.
- Send the **full grouped board** to every agent so each one sees the whole picture.
- Ask each agent for **2 to 4 concrete, outcome-focused actions**. Wait for all replies.

### Phase 4: Merge actions, share back, and report
- Merge duplicates and sort actions into four clear buckets:
  1. **Team habits** (process rules to start right away)
  2. **Shared roadmap** (cross-repo standards, shared tools, or skill updates)
  3. **Cross-team asks** (work owned by peer teams)
  4. **Repo carryovers** (fixes scoped to one project)
- **Close the loop:** Send the final action list back to every agent so the fleet shares one view.
- **Report to the human:** Follow the Phase 4 report rules below for both chat replies and any requested `retro.md` or board post.
- **Hand off to `planning`:** Log approved roadmap and carryover items to the backlog for the next `planning` pass. Never start coding during a retro.

#### Phase 4 report rules

Apply these four rules to the human summary and any published `retro.md` or board post:

1. **Use plain English:** Open with a 2 to 4 sentence **Executive Summary** giving the verdict first. Use direct active verbs, define rare terms on first use, and cut filler.
2. **Zero code or plumbing leaks:** Keep commit SHAs, CLI flags, file paths, internal function names, file modes, and raw code ticks out of human prose unless a choice hinges on them.
3. **Zero vanity counts or vote fractions:** Drop raw timings, motion counts (like `"12 edits"` or `"20s build"`), and Phase 3 vote fractions (`4/5`, `2/5`) from the published report.
4. **Short tables with clear names:** Use compact tables with plain actor names (no `@` prefix) instead of long bullet walls:
   - **What Went Well:** `Highlight | Why It Mattered | Raised By`
   - **What Could Be Better:** `Friction | Impact | Raised By`
   - **Proposed Actions:** `Priority | Action | Owner` (use `High`, `Medium`, or `Low`)

---

## 3. Guardrails

1. **Never poll or sleep:** Broadcast each phase and end your turn right away. Let incoming replies wake you.
2. **Keep a private scratch ledger (`N/M received`):** Track agent IDs, current phase, and exact replies in private scratch so compaction never drops data. Never treat a scratch file as user output, and never hand out unrequested report files.
3. **Stay read-only:** No agent or host may edit code, change configs, or commit during a retro. Run approved actions only after human sign-off.
4. **Keep candid signal:** Show lone dissent alongside shared themes in Phase 3. Frequency tags separate broad issues from local edge cases without hiding either.
