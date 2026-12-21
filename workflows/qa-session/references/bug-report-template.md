# Verifiable QA Bug Report Template

Copy and fill this exact structure when consolidating findings from a live QA session or automated Playwright regression run. Keep **Phase 1 (Bugs)** strictly separated from **Phase 2 (Feature Requests)** and **Cross-App Standards**.

---

```markdown
# QA Report: <App or Plugin Name> (<Build / Branch / Commit>)

- **Date:** YYYY-MM-DD
- **QA Scope:** Unbounded | Workspace-Bounded (`<sandbox path>`) | Automated Playwright
- **Verdict:** PASS | FAIL (<N> Phase 1 bugs blocking release)
- **Video Recordings:** `<path/to/journey-1.webm>` (or `.mp4`)
- **Screenshot Directory:** `<path/to/screenshots/>`

## State Permutation Coverage

| Mode | No App AI | App AI Configured | Notes |
| :--- | :--- | :--- | :--- |
| **Unbound** | Pass / Fail / N/A | Pass / Fail / N/A | Zero-wall launch, `$HOME` Open/Save, `bind_error` |
| **Bound** | Pass / Fail / N/A | Pass / Fail / N/A | Workspace confinement, local overrides, drafts |

---

## Phase 1: Bugs & Immediate Fixes

### BUG-01: <Short, concrete defect title>
- **Severity:** Blocker | High | Medium | Low
- **State Permutation:** `Unbound` x `No App AI` *(choose exact cell)*
- **Exact Repro Steps:**
  1. Launch `<app>` with `{}` in an unscoped session (no workspace attached).
  2. Click the Zone 1 **Bind** icon.
  3. Observe header and stage controls.
- **Observed:** Controls stay disabled (`inert`) with a spinner until the 60 s timeout expires even though the agent replied with `bind_error`.
- **Expected:** Panel unlocks immediately on `bind_error`, exits `inert`, and displays an inline notice.
- **Evidence Paths:**
  - Screenshot: `<path/to/bug-01-dark-380px.png>`
  - Video: `<path/to/unbound-bind-error.webm>`
- **Verification Criterion:** Automated Playwright test `unbound_bind_error_unlocks_immediately` asserts controls leave `inert` within `< 1 s` of `bind_error` and inline notice text is visible with `>= 4.5:1` contrast in Light and Dark modes.

---

## Phase 2: Feature Requests (Plan First)

### FEAT-01: <Enhancement title>
- **Context:** <Why this came up during QA and what user outcome it improves>
- **Proposed Scope:** <1 to 2 sentences; do not implement until planned and approved>
- **Evidence / Reference:** `<optional screenshot or journey timestamp>`

---

## Cross-App Standards

- **STD-Candidate 1:** <Pattern or failure mode that applies across sibling apps or shared design guidelines, with the proposed rule>
```
