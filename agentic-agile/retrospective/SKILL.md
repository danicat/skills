---
name: retrospective
description: >
  Run a four-phase multi-agent retrospective focused on durable improvements
  for AI agents: skills, rules, prompts, hooks, tools, and guardrails. Keeps
  phases separate across same-workspace subagents or cross-workspace sessions
  via intercom, cuts unwritten promises and fluff, and stays read-only. Use
  when running an agent fleet retrospective.
license: Apache-2.0
metadata:
  category: agentic-agile
  tags: "agentic-agile, multi-agent, facilitation, fleet, intercom"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.3.0"
  catalog: https://skills.danicat.dev
---

# Retrospective: four-phase review for AI agents

Run a low-bias retrospective across an agent fleet in four separate phases. Never merge phases into one prompt. Splitting wins, root gaps, and durable fixes stops early voices from biasing the room or jumping straight to solutions.

AI agents reset across new sessions and memory compaction. Unwritten promises, such as "remember to check X," vanish on the next run. Every surviving action must change a durable artifact that loads automatically or runs as a real check.

```mermaid
flowchart LR
    P1["Phase 1: What helped agents"] --> B1{"All N/M in?"}
    B1 --> P2["Phase 2: Root artifact gaps"]
    P2 --> B2{"All N/M in?"}
    B2 --> P3["Phase 3: Board + Durable fixes"]
    P3 --> B3{"All N/M in?"}
    B3 --> P4["Phase 4: Filter, sort, report"]
```

---

## 1. Pick the message channel

Confirm you can reach every participating agent before Phase 1 starts:

| Agent layout | Channel to use | Notes |
| :--- | :--- | :--- |
| **Same-workspace subagents or peers** | Built-in `send_message` | Send straight to each agent's conversation ID. |
| **Cross-workspace sessions** | Intercom skill | Built-in messaging can't cross workspaces. Load [intercom](https://skills.danicat.dev/workflows/intercom/) before Phase 1. |

### Safe quoting for Intercom messages

Wrap every message payload in a single-quoted `<<'EOF'` block so the shell never expands environment variables or backticks in transit:

```bash
MSG=$(cat <<'EOF'
[Retrospective · Phase 1/4: What helped agents]
Share 2 to 4 concrete bullets on which skills, rules, tools, specs, or checks helped you execute cleanly.
Hold friction for Phase 2 and durable changes for Phase 3. Read-only: do not edit files.
EOF
)
python3 scripts/session.py send --id <session-id> --message "$MSG"
```

---

## 2. Four phases, one at a time

Wait for replies from every agent before advancing. If an agent stays silent past a clear cutoff, record the miss and proceed.

### Phase 1: What helped agents execute cleanly
- Ask each agent for **2 to 4 short, concrete bullets** naming which skills, rules, tools, specs, or checks helped them ship clean work.
- Tell agents to **hold friction for Phase 2**, **hold proposed changes for Phase 3**, and make **zero file edits**.
- Wait for all replies and log them in your private scratch file.

### Phase 2: Where agents tripped and why
- Ask each agent for **2 to 4 candid, concrete bullets** describing where they tripped or wasted turns.
- Require every bullet to name the **root artifact gap** behind the trouble: a missing or misleading skill, a broken or noisy tool, a missing guardrail, or an unclear spec. Skip self-blame or vague wishes to "be more careful."
- Tell agents to **hold proposed changes for Phase 3**. Diagnose first; prescribe later.
- Wait for all replies and log them in your private scratch file.

### Phase 3: Share the full board and collect durable changes
- Group all Phase 1 and Phase 2 notes into one **internal** board. Mark group frequency (`9/9`, `3/9`, `1/9`) so agents spot broad patterns without pre-picking fixes.
- Keep raw frequency fractions inside Phase 3 only. Never copy vote counts into the Phase 4 human report.
- Send the **full grouped board** to every agent so each participant sees the whole picture.
- Ask each agent for **2 to 4 durable change proposals**. Every proposal must name the **exact target artifact** to change: a skill, an always-on rule, a prompt, a hook, a tool, a proven cross-project fix, or a concrete user-facing carryover.
- Ban unwritten "team habits" and standalone test or pipeline padding with no live failure behind them. Wait for all replies.

### Phase 4: Filter, sort, share back, and report
- **Run an upfront filter before sorting.** Cut every proposal that falls into any of these four traps:
  1. Unwritten promises or team habits with no target artifact.
  2. Premature generalizations from a single repository.
  3. Duplicates of cards already open on the board.
  4. Standalone test or pipeline fluff with no proven user or agent failure.
  Zero new cards is a valid outcome when nothing clears the bar.
- **Merge duplicates and sort surviving actions into four agent-effective buckets:**
  1. **Skill and rule updates:** Edits to skills, always-on rules, prompts, or templates.
  2. **Tool and guardrail fixes:** Repairs to CLI tools, hooks, linters, or automated checks.
  3. **Shared platform fixes:** Proven multi-project fixes owned by shared infrastructure.
  4. **Project carryovers:** Concrete user-facing fixes scoped to one repository.
- **Close the loop:** Broadcast the final filtered list back to every participating agent so the fleet shares one view.
- **Report to the human:** Follow the Phase 4 report rules below for chat replies and any requested summary document or board post.
- **Hand off to planning:** Log approved items to the backlog for the next planning pass. Never edit code during a retrospective.

#### Phase 4 report rules

Apply these four rules to the human summary and any published retrospective post:

1. **Use plain English:** Open with a 2 to 4 sentence **Executive Summary** stating the verdict first. Use direct active verbs, define rare terms on first use, and cut filler.
2. **Zero code or plumbing leaks:** Keep commit hashes, CLI flags, file paths, internal function names, file modes, and inline code ticks out of human prose unless a decision depends on them.
3. **Zero vanity counts or vote fractions:** Drop raw timings, activity counts, and Phase 3 vote fractions from the published report.
4. **Short tables with clear names:** Use compact tables with plain actor names instead of long bullet walls:
   - **What Helped Agents:** `Artifact or Check | Why It Helped | Raised By`
   - **Root Artifact Gaps:** `Friction | Root Artifact Gap | Raised By`
   - **Durable Actions:** `Priority | Target Artifact and Change | Owner`

---

## 3. Guardrails

1. **Never poll or sleep:** Broadcast each phase and end your turn right away. Let incoming replies wake you.
2. **Keep a private scratch ledger:** Track agent IDs, current phase, and exact replies in private scratch so compaction never drops data. Never treat a scratch file as user output, and never hand out standalone report files unless asked.
3. **Stay read-only:** No agent or host may edit code, change configuration files, or commit during a retrospective. Run approved changes only after human approval.
4. **Keep candid signal:** Show lone dissent alongside shared themes in Phase 3. Frequency tags separate broad gaps from local edge cases without hiding either.
