---
name: fleet-orchestration
description: >
  Coordinate multi-layer agent fleets across workspaces and boards. Enforces
  parent-verifies-child review, safe cross-project messaging, concise review
  briefs, clear deploy and release-tag boundaries, explicit board metadata,
  and single-decision human escalations. Use when managing agent layers,
  coordinating peer sessions, reviewing deliverables, or enforcing board
  discipline.
license: Apache-2.0
metadata:
  category: agentic-agile
  tags: "fleet-orchestration, agentic-agile, multi-agent, coordination, intercom, kanban, governance, handoffs"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.1.1"
  catalog: https://skills.danicat.dev
---

# Fleet Orchestration: Multi-Agent Ways of Working

Run a multi-layer agent fleet with direct checks, reliable cross-project messaging, and crisp ship rules. Each layer checks real state directly so errors stop early instead of climbing the chain.

```mermaid
flowchart LR
    H["Human Lead"] <-->|"1 board / 1 decision"| CoS["Chief of Staff"]
    CoS <-->|"Verify & route"| Mgr["Domain Managers"]
    Mgr <-->|"Verify & review"| PO["Product Owners"]
    PO <-->|"Verify & check proof"| W["Ephemeral Workers"]
```

---

## 1. Parent verifies child (zero simple relays)

The fleet runs in five layers: Human, Chief of Staff, Domain Managers, Product Owners, and Ephemeral Workers.

Each parent layer checks the work of its direct reports before passing anything upward:

1. **Check real state:** Inspect git status, diffs, build outputs, test runs, card specs, board links, and attached proof yourself. Never pass a child's status claim upward unchecked.
2. **Bounce weak work early:** Return shallow specs, vague proof, silent fallbacks, legacy wrappers, or dev-workflow bloat to the direct report. Fix them before escalating to the next layer.
3. **Challenge summaries and retro outputs:** Treat child summaries and retro notes as candidate signals. Check each claim against live code and board history before acting on it.

---

## 2. Fleet messaging

Pick the channel that matches workspace boundaries, and wait for replies without burning turns:

| Agent layout | Channel | Rule |
| :--- | :--- | :--- |
| **Same project or workspace** | Built-in `send_message` | Stays inside one project scope and rejects cross-project delivery. |
| **Separate workspaces or projects** | `intercom` (`session.py send`) | Required for cross-project delivery across peer sessions. |

### Safe quoting and reactive waiting

- **Quote every `intercom` message with `<<'EOF'`:** Build `--message` inside a single-quoted heredoc so the shell never expands `$HOME`, `$PATH`, `${PLUGIN_DATA}`, or backticks in transit:

```bash
MSG=$(cat <<'EOF'
From: <actor>
Card: <CARD-ID> (board: <board-id>)
Action: <short action needed; full details on card>
EOF
)
python3 scripts/session.py send --id <session-id> --message "$MSG"
```

- **Wait reactively:** End your turn after sending a message or handoff and let incoming replies wake you. Never run polling loops, `sleep` timers, or watcher loops.
- **Keep cards as the source of truth:** Write full reports, QA findings, and change requests on the board card. Keep messages as short pointers naming the card ID, board, and action needed.

---

## 3. Review, deploy, and release lifecycle

Keep review sign-off, normal pushes to main, and versioned releases strictly separate:

### Manager Review Brief (`in_review`)
- Post a concise Manager Review Brief of **at most 20 lines** on every card moving to `in_review` for human approval.
- Cover four short headings: **Verdict**, **Key Outcomes**, **Proof and Where to Look**, and **Decision Needed**.
- Inspect both card artifacts and event attachments before declaring proof complete or missing.
- Keep `in_review` sign-off focused on the card's changes; never ask for a release tag in a card review prompt.

### Deploy to Done (`deploy -> done`)
- Moving an approved card across `deploy -> done` always includes committing and pushing the verified changes to `origin/main` (and checking remote CI when present).
- Never mark a card `done` while its changes sit only in a local commit.
- If a repository is local-only with no configured remote, flag that explicitly to the parent and human lead before closing the card.
- After shipping skill-catalog changes, verify global skill installs are synced.
- Hold release tags until sprint wrap-up.

### Concurrent work in a shared repository
Isolate parallel cards in separate git worktrees so uncommitted diffs never collide:
- Leave the primary checkout untouched whenever another card's uncommitted changes await review there.
- Record the exact worktree path and branch name in each card's review proof.
- Fast-forward the primary checkout (`pull --ff-only`) and remove the stale worktree right after pushing an approved branch to `origin/main`.

### Sprint wrap-up order
Run sprint wrap-up in strict sequence:

1. Run `retrospective` across the participating fleet.
2. Critically filter retrospective actions against real code and drop low-value churn.
3. Archive completed sprint cards.
4. Cut release tags only after explicit one-off human approval.

---

## 4. Board discipline and escalation

Keep multi-board state clean and respect human focus:

1. **Pass explicit write metadata:** Include `board`, `session_id`, and plain `actor` handles (no `@` prefix) on every board write. Explicit metadata keeps multi-board calls routed cleanly and keeps audit trails clear.
2. **Respect the Backlog firewall:** Never move cards from Backlog to Ready, unpause Ready, or launch a sprint without explicit human approval on those cards. Use [planning](https://skills.danicat.dev/agentic-agile/planning/) for backlog triage, story refinement, and Definition of Ready checks.
3. **Keep board cadences separate:** Sprint boards run on their own sprint rhythms. Continuous-delivery Kanban boards pull human-approved, refined cards straight into work without waiting on sprint boards.
4. **Escalate one item at a time:** Bring one board or one clear decision to the human lead per escalation. Never call a working list, shortlist, or plan final while the human is still weighing items.
5. **Never install during planning or stall a sprint:** Never install software, packages, runtimes, or toolchains during planning or sprint launch. Record any missing local toolchain strictly on the affected card and keep all unblocked cards moving.

---

## 5. Guardrails

1. **Zero simple relays:** Each parent layer checks proof against live state before approving or escalating.
2. **Zero polling:** Send once with safe quoting, then wait reactively for replies.
3. **Zero premature tags:** Push approved cards to `origin/main` on `deploy -> done`. Hold release tags until sprint wrap-up behind explicit one-off approval.
4. **Clean skill boundaries:** Use `planning` for triage and story refinement, and `qa-session` for live and automated checks. Use `showcase` for product demos and `retrospective` for four-phase team reviews.
