# QA Bug Report Template

Copy and fill this template when wrapping up a live QA session or automated test run. Keep **Phase 1 (Bugs)** separate from **Phase 2 (Feature Ideas)** and optional **Systemic Patterns**.

---

```markdown
# QA Report: <App / Service / CLI Name> (<Build / Branch / Commit>)

- **Date:** YYYY-MM-DD
- **QA Scope:** Unbounded | Workspace-Bounded (`<sandbox path>`) | Automated
- **Verdict:** PASS | FAIL (<N> Phase 1 bugs blocking release)
- **Videos:** `<path/to/flow-1.webm>` (or `.mp4`)
- **Screenshots & Logs:** `<path/to/artifacts/>`

## State Matrix Coverage

*(Match rows and columns to your app's real state axes.)*

| Axis A (e.g. Data State) | Axis B: Blank / Logged-Out | Axis B: Set Up / Signed-In | Notes |
| :--- | :--- | :--- | :--- |
| **Empty** | Pass / Fail / N/A | Pass / Fail / N/A | First-run setup, empty states |
| **Filled** | Pass / Fail / N/A | Pass / Fail / N/A | Editing, persistence, error recovery |

---

## Phase 1: Bugs and Immediate Fixes

### BUG-01: <Short, concrete bug title>
- **Severity:** Blocker | High | Medium | Low
- **State / Environment:** `Empty` x `Signed-In` | Dark Mode | `390x844` mobile
- **Repro Steps:**
  1. Start `<app>` in a clean sandbox with zero saved records.
  2. Click **Import CSV** and upload an invalid UTF-8 file.
  3. Press `Escape` to close the error dialog.
- **Observed:** Backdrop stays locked and keyboard focus cannot return to the page until reload; error text contrast is `2.8:1` on the dark card.
- **Expected:** Pressing `Escape` closes the dialog, returns focus to the trigger button, and renders the error banner at `>= 4.5:1` contrast.
- **Evidence Paths:**
  - Screenshot: `<path/to/bug-01-dark-mobile.png>`
  - Video: `<path/to/import-error-flow.webm>` (timestamp `00:18`)
- **Verification Check:** Playwright test `import_error_modal_escape_and_contrast` confirms `Escape` closes the dialog, focus returns to `[data-testid="import-btn"]`, and error contrast is `>= 4.5:1` in Light and Dark modes.

---

## Phase 2: Feature Ideas (Route to `planning`)

### FEAT-01: <Feature idea title>
- **Context:** <Why this came up in QA and what user outcome it improves>
- **Proposed Scope:** <1 to 2 short sentences; refine in `planning` before coding>
- **Evidence / Reference:** `<optional screenshot, log, or video timestamp>`

---

## Systemic Patterns (Optional)

- **Pattern 1:** <Repeat bug or UX gap worth fixing across sibling projects or team docs>
```
