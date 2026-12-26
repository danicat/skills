---
name: planning
description: >
  Guide backlog triage, manager pushback, story refinement to Definition of
  Ready (DoR), and paused sprint handoffs on any Kanban board or issue tracker.
  Enforces pre-flight Ready pauses, the Backlog firewall, one owner per card,
  one board at a time, and clear cadence and deploy boundaries. Use when
  grooming a backlog, refining stories, or planning a sprint.
license: Apache-2.0
metadata:
  category: agentic-agile
  tags: "planning, agentic-agile, agile, backlog, refinement, definition-of-ready, kanban, ceremonies"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.3.1"
  catalog: https://skills.danicat.dev
---

# Planning: Backlog Triage and Story Refinement

Turn rough backlog items into crisp, self-contained stories ready for work. This workflow fits any Kanban board, issue tracker, or MCP board tool.

```mermaid
flowchart LR
    S0["0. Pause Ready"] --> S1["1. Triage & Push Back"]
    S1 --> S2["2. Goal & Shortlist"]
    S2 --> S3["3. Refine Stories to DoR"]
    S3 --> Check{"Passes DoR &<br/>human review?"}
    Check -->|"No"| Fix["Split, link, spike, or return to Ready"]
    Fix --> S3
    Check -->|"Yes"| S4["4. Paused Handoff & Launch"]
```

---

## 1. Core planning rules

Hold these four lines in every backlog or sprint planning pass:

1. **Keep planning separate from coding:** Confirm the Ready column is paused before touching Backlog. Never move cards out of Backlog without explicit human approval. Keep worker assignments, code edits, builds, and software installs out of planning, and stop once picked cards pass Definition of Ready (DoR) and sit paused for launch sign-off.
2. **One owner per card:** Each ready story has one clear owner from start to review. If work spans two roles, teams, or repos, split it into separate cards.
3. **Self-contained cards:** An owner must be able to build and verify a card on its own. Express task order through board links (`depends_on` or blocked-by edges) so card bodies stay free of multi-step scripts. When a card cannot stand alone, fix the root cause first:
   * **Wrong order:** Pull early steps into their own cards and link them on the board.
   * **Open questions:** Add a timeboxed spike card to answer unknowns before sprint work starts.
   * **Too big:** Slice the card into smaller vertical stories you can test on their own.
4. **One board at a time:** Finish triage, story refinement, paused handoff, and sprint launch on one board before moving to the next. Completing one board at a time keeps teams moving so they never stall waiting on unrelated boards.

---

## 2. Four-step planning flow

Run these four steps in order on one board at a time. Keep the human lead in charge of scope and launch timing.

### Step 1: Pre-flight pause, triage, and pushback
- Confirm the Ready column is paused before opening or sorting Backlog.
- Challenge retrospective outputs and proposed fixes against real code before shortlisting them. Reject fallbacks, legacy wrappers, and dev-workflow bloat early rather than rubber-stamping them into Ready.
- Scan Backlog for duplicates, stale items, and already-solved tasks. Merge duplicates, flag dead items to archive, and ask the human before deleting cards.
- Mark unclear or high-risk items as spike candidates or discovery interviews before they enter a sprint.

### Step 2: Set the sprint goal and shortlist cards
- Agree on a one-sentence goal with the human lead.
- Shortlist only cards that move that goal forward.
- Keep the batch small and realistic. A few sharp cards beat a packed queue of vague ones.

### Step 3: Story refinement with human review
- Refine every shortlisted card with the human lead before launch.
- Sharpen the Goal, Scope, Acceptance criteria, and Proof required against the DoR list below.
- Surface needed spike cards or discovery interviews up front before coding starts.
- Split multi-owner or oversized cards right away, move task order onto board links, and rewrite dense jargon into plain English.
- If an unrefined card was pulled early, return it to paused Ready and refine it before any work starts.
- Move a card out of Backlog into paused Ready only after explicit human approval and a passing DoR check.

### Step 4: Paused handoff for launch sign-off
- Present one short table to the human lead with five columns: Card, Owner, Goal, Links, and DoR Status.
- List deferred items, new spikes, or open scope choices in 1 to 3 short bullets.
- **Stop and wait** with Ready paused until the human gives a clear go-ahead to launch work.

---

## 3. Definition of Ready (DoR) checklist

Every card in Ready must meet all six checks in plain English:

- [ ] **One owner:** One human or agent role owns the card from start to review.
- [ ] **Self-contained:** Card text stays free of cross-team scripts and multi-phase plans. Board links handle order.
- [ ] **Clear goal:** 1 to 2 short sentences state what changes and why it matters.
- [ ] **Clear scope:** Concrete **In scope** and **Out of scope** lists prevent drift.
- [ ] **Testable criteria:** Checkboxes state what "done" looks like in real use (never vague wishes like "make it clean").
- [ ] **Proof required:** Exact tests, builds, or visual checks match the change type below.

### Match proof to change type

Write each card's **Proof required** lines to fit the work:

| Change type | Proof required before review |
| :--- | :--- |
| **UI motion, scroll, or interaction fix** | Real-speed (1.0x) video clip showing the full gesture and settled state (never stills alone) |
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

## 4. Cadence and handoff boundaries

Keep board rhythms, ship rules, and ceremony handoffs clear:

1. **Sprint boards vs. continuous-delivery Kanban boards:** Sprint boards run on independent sprint cadences and batch work behind a sprint goal. Continuous-delivery Kanban boards pull human-approved, refined cards straight into work without waiting for a sprint boundary, while keeping Backlog behind human approval.
2. **Deploy vs. sprint wrap-up:** Moving an approved card across `deploy -> done` always includes committing and pushing the verified changes to the main branch. Sprint wrap-up stays separate: run the retrospective, archive completed work, and cut release tags only after explicit one-off human approval.
3. **Ceremony handoffs:** Ready cards flow into coding and use `spike` for timeboxed research. Finished work passes checks in `qa-session` and demos in `showcase`, then feeds sprint lessons back into planning from `retrospective`.

---

## 5. Guardrails

1. **Write for a cold reader:** Explain any rare term on first use. An owner should grasp the card in one read without guessing context.
2. **Never shift scope in silence:** Propose cuts, splits, or deferrals clearly. Let the human lead decide what enters Ready.
3. **Wait for launch sign-off:** Treat **Paused Ready** and **Active Sprint** as a hard boundary. Unpausing Ready or starting coding requires explicit human approval.
4. **Respect the Backlog firewall:** Never move cards from Backlog to Ready without explicit human approval on the specific cards.
5. **Never install during planning or stall a sprint:** Never install software, packages, runtimes, or toolchains during planning or sprint launch. If one card lacks a local toolchain, record that gap strictly on the affected card and keep all unblocked cards moving.
