---
name: qa-session
description: >
  Run live human-guided QA sessions (in isolated Antigravity sessions) and
  automated test suites with video capture and 4-layer live-service sandboxing.
  Works for web apps, CLIs, desktop apps, APIs, and plugins; sends crisp
  three-part bug reports via intercom. Use when running live QA, checking
  uncommitted builds, or building fail-closed test checks.
license: Apache-2.0
metadata:
  category: agentic-agile
  tags: "qa, agentic-agile, testing, playwright, regression, verification, bug-reports"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.4.0"
  catalog: https://skills.danicat.dev
---

# QA Session: Live and Automated Testing

Test any software target (web apps, CLIs, desktop apps, APIs, or plugins) with hard fail-closed checks. Choose **Track A (Live QA)** with a human tester or **Track B (Automated QA)** with repeatable checks and video proof. Keep every run isolated from real user files and live services.

```mermaid
flowchart TD
    Prep["1. Set 4-layer sandbox & build uncommitted tree"] --> Matrix["2. Pick target State Matrix"]
    Matrix --> Mode{"Choose QA Track"}
    Mode -->|"Track A: Live QA"| Scope{"Session Scope"}
    Scope -->|"Unbounded (no workspace)"| Unb["Launch unscoped session (agentapi)"]
    Scope -->|"Workspace-bounded (sandbox)"| Bnd["Launch sandbox session (agentapi)"]
    Unb --> Inspect["Check live UI, logs, and screenshots"]
    Bnd --> Inspect
    Inspect --> Dispatch["Send report via intercom (<<'EOF')"]
    Mode -->|"Track B: Automated QA"| Drive{"Stable UI/CLI controls?"}
    Drive -->|"No"| Scope
    Drive -->|"Yes"| Auto["Run Playwright video or CLI/API suite"]
    Auto --> Verify["Fail-closed check: assertions, contrast, zero errors"]
```

---

## 1. Four-layer live-service sandbox

Never let a QA run read real user secrets or write to live services (cloud APIs, Git remotes, databases, webhooks, or social feeds):

1. **Isolated temp folders (`mktemp -d`):** Point `HOME`, `USERPROFILE`, `XDG_CONFIG_HOME`, and app config vars at a fresh temp folder. Real dotfiles, `.env` files, and user state stay out of reach.
2. **Strip secret env vars:** Unset API keys, cloud auth tokens, Git tokens, and publish tokens before starting the app under test.
3. **Loopback-only browser network:** For web or webview UIs, add a Playwright `context.route('**/*', ...)` guard. Abort every call whose host is not `127.0.0.1`, `localhost`, `data:`, or `blob:`.
4. **Fake data and pre-flight check:** Seed temp workspaces with synthetic fixtures and zero live remotes. Before Live QA starts, confirm no live publish action can fire.

---

## 2. State matrix and session scope

Write down the **2 to 4 state axes** that change app behavior before you start testing:

* **Common axes:** Setup state (blank vs. set up), data state (empty vs. filled), scope (standalone vs. project), and display (Light vs. Dark, narrow vs. wide screen).
* **Pick the Antigravity session scope:**
  * **Unbounded (no workspace):** Tests first-run defaults, standalone file flows, and clean behavior with no open project.
  * **Workspace-bounded (temp sandbox):** Tests project reads, writes, local settings, builds, and Git steps safely away from real repos.

### Model picks for spawned QA sessions

Always pass an exact `modelId` to `agentapi new-conversation --model=...`. Never pass broad tier tags (`pro`, `flash`, `flash_lite`).

| QA Track | Default Model | Exact `agentapi new-conversation` Flag |
| :--- | :--- | :--- |
| **Track A: Human-Guided Live QA** (fast live loops) | Gemini Helium (Medium) | `--model=gemini-helium-medium` |
| **Track B: Automated QA** (hands-off test runs) | Gemini Neon (High) | `--model=gemini-4-neon-high` |

Check active model slugs with `agy models` or your host model list.

---

## 3. Track A: Human-Guided Live QA

Follow these four steps when testing side by side with a human:

- [ ] **Step 1: Sandbox and build the active tree.** Confirm zero live remotes or secrets. Rebuild and refresh the local install from uncommitted changes so the human tests current code. Fail fast if the build breaks.
- [ ] **Step 2: Launch a standby QA session.** Run `agentapi new-conversation --model=gemini-helium-medium`. Leave it unscoped for unbounded tests, or point it at your temp sandbox for project tests. Share the build details and state matrix.
- [ ] **Step 3: Check live state as you go.** Inspect UI screens, API replies, CLI output, saved files, and screenshots right away. Keep private scratch notes so nothing gets lost on compaction.
- [ ] **Step 4: Send the final report via `intercom`.** Use the three-part report format below. Send it to the owning engineering session with a **single-quoted heredoc (`<<'EOF'`)** so `$HOME` or `$PATH` never expand (or use `send_message` in the same workspace). Wait for replies; never poll in loops.

---

## 4. Review proof checks and bug report format

### Match review proof to change type

Attach proof that directly tests what changed:

| Change type | Proof required before review |
| :--- | :--- |
| **Any visual feature (UI, web page, visual asset, motion, or interaction)** | Narrated `1.0x` showcase video showing the full flow and settled state, with spoken audio and human-readable visual pacing verified directly (static screenshots alone are never sufficient) |
| **Speed or startup fix** | Before-and-after benchmarks on realistic-scale data (never tiny toy fixtures) |
| **Skill, doc, or prompt edit** | Plain Before vs. After summary, exact quotes of changed sections, and repo/readability checks |
| **Non-visual bug fix or backend change** | Repeatable automated tests plus a plain Before vs. After summary |
| **Public release** | Open-source check (license headers, disclaimers) plus an isolated security check before launch |

### Three-part bug report format

Split every QA report so urgent fixes never mix with new ideas:

1. **Phase 1: Bugs and immediate fixes** (broken flows, crashes, contrast bugs, security leaks, regressions).
2. **Phase 2: Feature ideas (route to `planning`)** (new ideas found in QA; log them to the backlog for `planning` and never sneak them into a bugfix pass).
3. **Systemic patterns (optional)** (repeat design or code gaps worth fixing across projects).

Every Phase 1 bug must list all five fields:

1. **State / Environment:** Exact cell from your state matrix, plus OS, screen size, and theme.
2. **Repro Steps:** Numbered steps from a clean sandbox state.
3. **Observed vs. Expected:** What happened next to what should happen.
4. **Evidence Paths:** Exact paths to screenshots, videos, logs, or saved files.
5. **Verification Check:** Exact test or visual check that proves the fix when re-run.

Read [references/bug-report-template.md](references/bug-report-template.md) for the copy-ready template.

---

## 5. Track B: Automated QA

Pair live passes with automated runs under the same four-layer sandbox:

* **Spawned session model:** Launch hands-off QA sessions with `--model=gemini-4-neon-high` (Gemini Neon High). Never use tier tags (`pro`, `flash`, `flash_lite`).
* **Stable controls first:** Automate only flows with stable selectors, CLI commands, or API hooks. Route flows that need fragile screen coordinates or timing guesses to **Track A (Live QA)**.
* **Web and webview UIs (Playwright + Chromium):** Replay core flows across your state matrix, Light and Dark modes, and target viewports (Desktop, Compact, Mobile). Record flow videos (`recordVideo` -> `.webm`, optional `.mp4`), capture key screenshots, check WCAG 2.2 AA contrast (`>= 4.5:1` text, `>= 3:1` UI), and fail on console errors, page crashes, or blocked outbound calls.
* **CLIs, APIs, and services:** Run sandboxed test suites that check exit codes, structured output, and stdout/stderr across every matrix cell.
* **Fail closed:** Missing browsers, skipped checks, uncaught errors, or broken assertions fail the run right away. Never skip checks in silence.

Read [references/automated-qa-guide.md](references/automated-qa-guide.md) for sandbox scripts, matrix examples, Playwright video config, contrast checks, and fail-closed rules.

---

## 6. Guardrails

1. **Never touch real repos:** Point workspace-bounded QA only at temp sandbox folders.
2. **Never poll in loops:** Send standby briefs or `intercom` reports and end your turn to wait.
3. **Keep QA separate from coding:** Do not patch app code inside a live QA session unless asked. Send the bug report to engineering first.
4. **Keep scratch notes private:** Never hand the human unrequested Markdown reports. Give a short verdict, proof links, and choices in chat.
5. **Pin exact model IDs:** Always pass `--model=gemini-helium-medium` for Track A and `--model=gemini-4-neon-high` for Track B.
6. **Clean ceremony handoffs:** Check stories scoped by `planning`, produce mandatory narrated `1.0x` visual demos with `showcase`, and log repeat issues for `retrospective`.
