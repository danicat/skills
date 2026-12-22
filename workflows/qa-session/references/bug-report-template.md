# Verifiable QA Bug Report Template

Copy and fill this structure when consolidating findings from a live QA session or automated regression run. Keep **Phase 1 (Bugs)** strictly separated from **Phase 2 (Feature Requests)** and optional **Systemic Patterns**.

---

```markdown
# QA Report: <App / Service / CLI Name> (<Build / Branch / Commit>)

- **Date:** YYYY-MM-DD
- **QA Scope:** Unbounded | Workspace-Bounded (`<sandbox path>`) | Automated Regression
- **Verdict:** PASS | FAIL (<N> Phase 1 bugs blocking release)
- **Video Recordings:** `<path/to/journey-1.webm>` (or `.mp4`)
- **Screenshot / Log Directory:** `<path/to/artifacts/>`

## Target State Matrix Coverage

*(Customize rows and columns to match the target application's real dimensions.)*

| Dimension A (e.g. Data State) | Dimension B: Unconfigured / Logged-Out | Dimension B: Configured / Signed-In | Notes |
| :--- | :--- | :--- | :--- |
| **Fresh / Empty** | Pass / Fail / N/A | Pass / Fail / N/A | First-run onboarding, empty states |
| **Populated** | Pass / Fail / N/A | Pass / Fail / N/A | Editing, persistence, error recovery |

---

## Phase 1: Bugs & Immediate Fixes

### BUG-01: <Short, concrete defect title>
- **Severity:** Blocker | High | Medium | Low
- **State / Environment:** `Fresh / Empty` x `Signed-In` | Dark Mode | `390x844` mobile viewport
- **Exact Repro Steps:**
  1. Launch `<app>` against a clean sandbox fixture with zero saved records.
  2. Click **Import CSV** and upload an invalid UTF-8 file.
  3. Press `Escape` to dismiss the validation modal.
- **Observed:** Modal backdrop remains locked and keyboard focus cannot return to the main page until reload; error text contrast is `2.8:1` on the dark card.
- **Expected:** Pressing `Escape` closes the modal cleanly, restores focus to the trigger button, and renders the inline error message at `>= 4.5:1` contrast.
- **Evidence Paths:**
  - Screenshot: `<path/to/bug-01-dark-mobile.png>`
  - Video: `<path/to/import-error-journey.webm>`
- **Verification Criterion:** Automated Playwright test `import_error_modal_escape_and_contrast` asserts modal closes on `Escape`, focus returns to `[data-testid="import-btn"]`, and error banner contrast is `>= 4.5:1` in both Light and Dark themes.

---

## Phase 2: Feature Requests (Plan First)

### FEAT-01: <Enhancement title>
- **Context:** <Why this came up during QA and what user outcome it improves>
- **Proposed Scope:** <1 to 2 sentences; plan and approve before implementing>
- **Evidence / Reference:** `<optional screenshot, log, or video timestamp>`

---

## Systemic Patterns (Optional)

- **Pattern 1:** <Recurring defect or UX standard worth addressing across sibling components or team guidelines>
```
