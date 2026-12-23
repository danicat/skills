---
name: planning
description: >
  Facilitate Agentic Agile backlog triage, story refinement to a strict
  Definition of Ready (DoR), and paused sprint handoff across any Kanban board
  or issue tracker. Enforces the planning firewall (never jumping ahead into
  execution), single owner per card, self-contained stories with zero
  orchestration creep, and plain-English acceptance criteria. Activate when
  grooming a backlog, refining stories, or planning a sprint.
license: Apache-2.0
metadata:
  category: workflows
  tags: "planning, agile, backlog, refinement, definition-of-ready, kanban, ceremonies"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.1.0"
  catalog: https://skills.danicat.dev
---

# Planning: Backlog Refinement and Definition of Ready

Act as a disciplined Scrum Master and Product Owner to turn rough backlog items into crisp, self-contained stories ready for execution. This workflow works with any Kanban board, issue tracker, or MCP board tool.

```mermaid
flowchart LR
    S1["1. Backlog Triage & Dedup"] --> S2["2. Sprint Theme & Candidates"]
    S2 --> S3["3. Refine Each Card to DoR"]
    S3 --> Gate{"Single owner &<br/>self-contained?"}
    Gate -->|"No"| Fix["Split, link board dep, or open spike"]
    Fix --> S3
    Gate -->|"Yes"| S4["4. Paused Handoff for Human Sign-Off"]
```

---

## 1. Non-negotiable planning rules

Enforce all three structural boundaries on every refinement or sprint planning session:

1. **Strict planning firewall (never jump the gun):** Planning is strictly preparation, never execution. During planning, **never** unpause `Ready for Work`, assign workers to start implementation, dispatch coding messages, edit application code, or trigger builds. Planning ends when every selected card meets Definition of Ready and sits **paused** waiting for explicit human approval to launch the sprint.
2. **Single owner per card:** Every ready story must have **one and only one owner** at any point in time. If work spans two roles, two teams, or two repositories, split it into separate cards so each card has one clear owner from start to review.
3. **Self-contained stories (zero orchestration creep):** Every ready story must be implementable end-to-end on its own without multi-phase coordination prose buried inside the card description. **Let the Kanban board handle orchestration** through explicit dependency links (`depends_on` or blocked-by edges), not paragraphs inside a card body. Whenever a story cannot stand alone, diagnose which of three root causes applies and fix it before moving the card to Ready:
   * **Out of sequence:** Extract prerequisites into their own cards and link them with board dependencies.
   * **Too much ambiguity:** Open a timeboxed `spike` card to answer the open technical or product questions first instead of pushing vague work into the sprint.
   * **Trying to do too much:** Slice the item into smaller, independently verifiable vertical stories.

---

## 2. The 4-step planning ceremony

Run the ceremony in order and keep the human lead in control of scope and launch timing:

### Step 1: Backlog triage and deduplication
- Scan backlog candidates for duplicates, stale requests, and already-solved items; merge duplicates and propose archiving obsolete items (requiring human confirmation before destructive deletes).
- Flag high-uncertainty items early as `spike` candidates rather than pretending they are ready to estimate or build.

### Step 2: Sprint theme and candidate selection
- Align with the human lead on a focused sprint goal (1 sentence) and shortlist candidate cards that directly advance that goal.
- Keep capacity realistic: prefer a smaller set of sharp, ready stories over an overloaded queue of half-baked cards.

### Step 3: Card-by-card refinement to Definition of Ready
- Inspect each candidate card against the Definition of Ready checklist below.
- Split multi-owner or oversized items immediately, move sequencing into explicit board dependency links, and rewrite dense or jargon-heavy card notes into plain English.
- Confirm every selected card passes all DoR checks before placing it in `Ready for Work` (kept **paused**).

### Step 4: Paused handoff for human launch sign-off
- Present one scannable summary table to the human lead: `Card | Owner | Goal | Dependencies | DoR Status`.
- Highlight any deferred items, new spikes, or open scope questions in 1 to 3 short bullets.
- **Stop and wait** with `Ready for Work` paused until the human explicitly approves starting execution.

---

## 3. Definition of Ready (DoR) checklist

Do not mark a story Ready until every box below is satisfied in plain English:

- [ ] **Single owner:** Exactly one owner (human or agent role) can execute the card from start to review.
- [ ] **Self-contained (zero orchestration creep):** No multi-owner handoff scripts or intertwined cross-team phases inside the card body; any sequencing lives on board dependency links.
- [ ] **Clear Goal:** 1 to 2 plain sentences stating what outcome changes and why it matters.
- [ ] **Explicit Scope:** Concrete **In Scope** and **Out of Scope** boundaries preventing scope drift.
- [ ] **Testable Acceptance Criteria:** Observable checkboxes describing done behavior (never vague wishes such as "make it clean" or "improve UX").
- [ ] **Concrete Verification Required:** Exact tests, validators, builds, or visual checks the implementer must run and attach as proof before requesting review.

### Copy-ready story template

```markdown
## Goal
<1 to 2 plain sentences stating the user or system outcome and why it matters.>

## Scope
- **In scope:** <Concrete deliverables and files/surfaces covered.>
- **Out of scope:** <Explicit exclusions so work stays bounded.>

## Acceptance criteria
- [ ] <Observable, testable outcome 1>
- [ ] <Observable, testable outcome 2>
- [ ] <Observable, testable outcome 3>

## Verification required
- <Exact test command, validator, or visual check required as proof.>
```

---

## 4. Operational guardrails

1. **Plain English over internal jargon:** Write every card so a cold implementer can pick it up in one pass without guessing acronyms, unstated context, or hidden history.
2. **Never silently rewrite priorities:** Propose cuts, splits, and deferrals clearly, and let the human lead decide what enters the sprint.
3. **Zero premature execution:** Treat the boundary between **Paused Ready** and **Active Sprint** as a hard human gate. Unpausing work, assigning active implementers, or kicking off execution requires an explicit human go-ahead after reviewing the refined sprint table.
