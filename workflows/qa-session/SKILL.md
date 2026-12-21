---
name: qa-session
description: >
  End-to-end workflow for running live human-driven QA sessions and automated
  Playwright regression suites with video recording across unbounded and
  workspace-bounded sandboxes. Refreshes uncommitted builds, launches standby
  QA sessions, records Light/Dark user journeys, and emits verifiable three-part
  bug reports. Activate when running interactive QA, verifying plugin or app
  builds, or building automated UI regression suites.
license: Apache-2.0
metadata:
  category: workflows
  tags: "qa, testing, playwright, regression, verification, bug-reports"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.1.0"
  catalog: https://skills.danicat.dev
---

# QA Session: Live & Automated Verification Workflow

Run disciplined, fail-closed QA across interactive human sessions and automated real-Chromium regression suites. Test uncommitted builds safely without mutating production repositories, capture visual proof (screenshots and video), and return verifiable bug reports that engineering agents can fix and re-prove deterministically.

```mermaid
flowchart TD
    Build["1. Refresh local install from uncommitted build"] --> Mode{"QA Mode"}
    Mode -->|"Live Human QA"| Scope{"Session Scope"}
    Scope -->|"Unbounded (no workspace)"| Unb["Launch unscoped standby session ($HOME, scratch, bind_error)"]
    Scope -->|"Bounded (isolated sandbox)"| Bnd["Launch sandbox-bounded standby session (binds, writes, overrides)"]
    Unb --> Inspect["Inspect live payloads, UI, and images"]
    Bnd --> Inspect
    Inspect --> Dispatch["Dispatch verifiable 3-part report via peer messaging"]
    Mode -->|"Automated Regression + Video"| PW["Run real-Chromium Playwright journeys (Light/Dark + recordVideo)"]
    PW --> Verify["Fail-closed gate: contrast, errors, screenshots, .webm/.mp4"]
```

---

## 1. Choose session scope (Bounded vs. Unbounded)

Cover **both** scopes before declaring an app or plugin ship-ready:

| Scope | Target environment | What it verifies |
| :--- | :--- | :--- |
| **Unbounded QA session** | Unscoped session with no active workspace attached | Desktop-first zero-wall launch (`{}`), `$HOME` Open/Save via MCP server (no `<a download>`), scratch MCP resource handoffs, unbound draft recovery (`STD-2`), and immediate `bind_error` rejection when clicking Bind. |
| **Workspace-bounded QA session** | Isolated sandbox or fixture repository (never a production repo) | Successful workspace/worktree binding, workspace-scoped writes and confinement, Two-Tier Settings overrides (`<workspace>/.<app>/settings.json`), bound draft recovery (`STD-1`), and co-editing safety. |

---

## 2. Human-driven live QA loop

Follow this four-step checklist whenever running a live interactive QA pass with a human tester:

- [ ] **Step 1: Refresh the local install from the uncommitted build first.** Rebuild and install binaries/bundles from the active working tree before opening QA so you never waste a human's time testing stale code. Fail fast if the local refresh or smoke check fails.
- [ ] **Step 2: Launch a dedicated standby QA conversation.** Start a fresh session with `agentapi new-conversation` (unscoped for unbounded tests, or pointing at the isolated sandbox project directory for bounded tests) and brief the QA agent on the build under test and the state permutations to cover (`Unbound`/`Bound` x `No App AI`/`App AI`).
- [ ] **Step 3: Inspect live payloads and visuals during the session.** As the human exercises flows, the QA agent inspects tool responses, scratch/workspace files, saved disk paths, and screenshots live, logging every reproduction immediately rather than reconstructing from memory later.
- [ ] **Step 4: Dispatch the consolidated verifiable report back to engineering.** Compile findings into the strict 3-part report contract below and send it back to the owning engineering session via peer messaging (built-in `send_message` in the same workspace, or cross-workspace peer messaging using single-quoted heredoc `<<'EOF'` quoting so `$HOME`, `$PATH`, and `${PLUGIN_DATA}` never expand in transit).

---

## 3. Verifiable bug report contract

Every QA report MUST split findings cleanly into three sections so engineering never mixes urgent fixes with unplanned feature work:

1. **Phase 1: Bugs & Immediate Fixes** (broken behaviour, contrast failures, crashes, security/confinement defects, regressions).
2. **Phase 2: Feature Requests (Plan First)** (enhancements and new capabilities discovered during QA; never silently implemented inside a bugfix pass).
3. **Cross-App Standards** (systemic patterns, UX conventions, or platform rules that should propagate to shared design skills or sibling apps).

Every bug entry in Phase 1 MUST include all five verifiable fields:

1. **State Permutation:** Exact cell from (`Unbound` | `Bound`) x (`No App AI` | `App AI`).
2. **Exact Repro Steps:** Numbered, deterministic click/input sequence starting from a clean state.
3. **Observed vs. Expected:** Concrete actual outcome paired with the expected contract.
4. **Evidence Paths:** Exact absolute or artifact paths to screenshots, videos, or saved payloads.
5. **Verification Criterion:** Exact automated assertion or visual check that proves the fix when re-run.

Read [references/bug-report-template.md](references/bug-report-template.md) for the copy-ready Markdown report template.

---

## 4. Automated regression, user-journey replay, and video recording

Pair live sessions with an automated **real-Chromium Playwright** suite that replays core user journeys across every state permutation (`Unbound`/`Bound` x `No App AI`/`App AI`) and theme (`Light`/`Dark`):

* **Native video recording (`recordVideo`):** Record complete end-to-end user journeys as `.webm` (optionally transcoded to `.mp4` for easy sharing) alongside key-step Light and Dark screenshots so humans can watch full flows without reproducing them manually.
* **Accessibility and layout assertions:** Verify Light and Dark themes, narrow side-panel widths (`380` to `500 px`), WCAG 2.2 AA dark-mode contrast (`>= 4.5:1` text, `>= 3:1` non-text on elevated neutral surfaces), Shadow-DOM overlay isolation, and zero console/page errors.
* **Fail-closed gate:** Treat missing Chromium binaries, skipped tests, uncaught console errors, or contrast failures as hard gate failures. Never silently skip automated checks.

Read [references/automated-qa-guide.md](references/automated-qa-guide.md) for the permutation matrix, video recording configuration, and fail-closed verification checklist.

---

## 5. Operational guardrails

1. **Never test destructive writes against production repos:** Always point workspace-bounded QA at a disposable sandbox or fixture directory.
2. **Never poll in loops while waiting for human or peer QA input:** Dispatch prompts or launch standby sessions, then wait reactively.
3. **Keep private scratch notes silent:** Track live observations in scratch storage so compaction never drops repro steps, but present the final report concisely in chat (verdict, visual evidence paths, and decisions needed) without dumping unrequested prose files.
4. **Separate verification from implementation:** Do not edit source code inside a live QA session unless explicitly instructed; return the verified report to the owning engineering session first.
