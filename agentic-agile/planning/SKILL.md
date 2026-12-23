---
name: planning
description: >
  Guide backlog triage, story scoping to Definition of Ready (DoR), and paused
  sprint handoffs on any Kanban board or issue tracker. Keeps planning separate
  from coding, enforces one owner per card, keeps stories self-contained with
  board links, and writes plain-English checks. Use when grooming a backlog,
  scoping stories, or planning a sprint.
license: Apache-2.0
metadata:
  category: agentic-agile
  tags: "planning, agentic-agile, agile, backlog, refinement, definition-of-ready, kanban, ceremonies"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.2.0"
  catalog: https://skills.danicat.dev
---

# Planning: Backlog Triage and Definition of Ready

Turn rough backlog items into crisp, self-contained stories ready for work. This workflow fits any Kanban board, issue tracker, or MCP board tool.

```mermaid
flowchart LR
    S1["1. Triage & Merge Duplicates"] --> S2["2. Sprint Goal & Picks"]
    S2 --> S3["3. Scope Each Card to DoR"]
    S3 --> Gate{"One owner &<br/>self-contained?"}
    Gate -->|"No"| Fix["Split, link card, or add spike"]
    Fix --> S3
    Gate -->|"Yes"| S4["4. Paused Handoff for Sign-Off"]
```

---

## 1. Core planning rules

Hold these three lines in every backlog or sprint planning pass:

1. **Planning is not coding:** Never unpause `Ready for Work`, assign workers to start coding, edit app code, or run builds during planning. Stop once every picked card meets Definition of Ready (DoR) and sits **paused** for human sign-off.
2. **One owner per card:** Each ready story has one clear owner from start to review. If work spans two roles, teams, or repos, split it into separate cards.
3. **Self-contained cards:** An owner must be able to build and verify a card on its own. Put task order on board links (`depends_on` or blocked-by edges), not in multi-step prose inside a card. When a card cannot stand alone, fix the root cause first:
   * **Wrong order:** Pull early steps into their own cards and link them on the board.
   * **Open questions:** Add a timeboxed `spike` card to answer unknowns before sprint work starts.
   * **Too big:** Slice the card into smaller vertical stories you can test on their own.

---

## 2. Four-step planning flow

Run these four steps in order. Keep the human lead in charge of scope and launch timing.

### Step 1: Triage and merge duplicates
- Scan the backlog for duplicates, stale items, and solved tasks.
- Merge duplicates and flag dead items to archive. Ask the human before deleting cards.
- Tag high-risk or unclear items as `spike` candidates instead of forcing them into a sprint.

### Step 2: Set the sprint goal and shortlist cards
- Agree on a one-sentence sprint goal with the human lead.
- Pick only cards that move that goal forward.
- Keep the batch small and realistic. A few sharp cards beat a packed queue of vague ones.

### Step 3: Scope each card to Definition of Ready
- Check each card against the DoR list below.
- Split multi-owner or oversized cards right away. Move task order onto board links.
- Rewrite dense or jargon-heavy card text into plain English.
- Move a card to `Ready for Work` only after it passes every DoR check, and keep the column **paused**.

### Step 4: Paused handoff for launch sign-off
- Show one short table to the human lead: `Card | Owner | Goal | Links | DoR Status`.
- Note deferred items, new spikes, or open scope choices in 1 to 3 short bullets.
- **Stop and wait** with `Ready for Work` paused until the human gives a clear go-ahead to start work.

---

## 3. Definition of Ready (DoR) checklist

Every card in `Ready for Work` must meet all six checks in plain English:

- [ ] **One owner:** One human or agent role owns the card from start to review.
- [ ] **Self-contained:** No cross-team scripts or multi-phase plans sit inside the card body. Board links handle order.
- [ ] **Clear goal:** 1 to 2 short sentences state what changes and why it matters.
- [ ] **Clear scope:** Concrete **In scope** and **Out of scope** lists prevent drift.
- [ ] **Testable criteria:** Checkboxes state what "done" looks like in real use (never vague wishes like "make it clean").
- [ ] **Proof required:** Exact tests, builds, or visual checks match the change type below.

### Match proof to change type

Write each card's **Proof required** lines to fit the work:

| Change type | Proof required before review |
| :--- | :--- |
| **UI motion, scroll, or interaction fix** | Real-speed (`1.0x`) video clip showing the full gesture and settled state (never stills alone) |
| **Speed or startup fix** | Before-and-after benchmarks on realistic-scale data (never tiny toy fixtures) |
| **Skill, doc, or prompt edit** | Plain Before vs. After summary, exact quotes of changed sections, and repo/readability checks |
| **Bug fix or feature change** | Repeatable automated tests plus a plain Before vs. After summary |
| **Public release** | Open-source check (license headers, disclaimers) plus an isolated security check before launch |

### Copy-ready story template

```markdown
## Goal
<1 to 2 short sentences on what changes and why it matters.>

## Scope
- **In scope:** <Concrete deliverables and files or surfaces.>
- **Out of scope:** <What this card does not touch.>

## Acceptance criteria
- [ ] <Clear, testable outcome 1>
- [ ] <Clear, testable outcome 2>
- [ ] <Clear, testable outcome 3>

## Proof required
- <Exact test, check, benchmark, or video clip needed for review.>
```

---

## 4. Guardrails

1. **Write for a cold reader:** Explain any rare term on first use. An owner should grasp the card in one read without guessing context.
2. **Never shift scope in silence:** Propose cuts, splits, or deferrals clearly. Let the human lead decide what enters the sprint.
3. **Hold the launch gate:** Treat **Paused Ready** vs. **Active Sprint** as a hard stop. Unpausing work or kicking off coding requires clear human sign-off.
4. **Clean ceremony handoffs:** Ready cards flow into coding, pass checks in `qa-session` and demos in `showcase`, and feed sprint lessons back here from `retrospective`.
