---
name: qa-session
description: >
  End-to-end workflow for running live human-driven QA sessions (in isolated
  workspace-bounded or unbounded Antigravity sessions) and automated regression
  suites with video recording and 4-layer production-endpoint sandboxing. Works
  for web apps, CLIs, desktop apps, APIs, and plugins; dispatches verifiable
  three-part bug reports via intercom. Activate when running interactive QA,
  verifying uncommitted builds, or building fail-closed regression suites.
license: Apache-2.0
metadata:
  category: workflows
  tags: "qa, testing, playwright, regression, verification, bug-reports"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.2.1"
  catalog: https://skills.danicat.dev
---

# QA Session: Live & Automated Verification Workflow

Run disciplined, fail-closed QA across **any software target** (web apps, CLIs, desktop apps, backend APIs, or plugins) using two first-class tracks: **Track A: Human-Guided Live QA** (Antigravity standby session + `intercom` report) and **Track B: Automated QA** (deterministic replay + visual proof + fail-closed gate). Isolate every run from real user configs and live production endpoints.

```mermaid
flowchart TD
    Prep["1. Apply 4-layer sandbox & build uncommitted working tree"] --> Matrix["2. Define target State Matrix"]
    Matrix --> Mode{"Choose QA Track"}
    Mode -->|"Track A: Human-Guided Live QA"| Scope{"Antigravity Session Scope"}
    Scope -->|"Unbounded (no workspace)"| Unb["Launch unscoped standby session (agentapi)"]
    Scope -->|"Workspace-Bounded (sandbox)"| Bnd["Launch sandbox-bounded standby session (agentapi)"]
    Unb --> Inspect["Inspect live outputs, UI, logs, and screenshots"]
    Bnd --> Inspect
    Inspect --> Dispatch["Dispatch verifiable report via intercom (<<'EOF')"]
    Mode -->|"Track B: Automated QA"| Drive{"Deterministic programmatic surface?"}
    Drive -->|"No (client-only gestures)"| Scope
    Drive -->|"Yes"| Auto["Run sandboxed browser (Playwright + recordVideo) or CLI/API suite"]
    Auto --> Verify["Fail-closed gate: assertions, contrast, zero errors, evidence"]
```

---

## 1. Mandatory 4-layer production-endpoint sandboxing (non-negotiable)

Never let an automated or live QA run read real user credentials or write test data to live production endpoints (cloud APIs, code hosts, databases, webhooks, or publishing channels):

1. **Isolated temp directories (`mktemp -d`):** Override `HOME`, `USERPROFILE`, `XDG_CONFIG_HOME`, and any app-specific data/config directory variable so real user dotfiles, `.env` files, cloud credentials, and local state are physically unreachable.
2. **Strip credential and publishing environment variables:** Explicitly unset all API keys, personal access tokens, cloud auth variables, and outbound publishing tokens relevant to the target app before spawning the process under test.
3. **Loopback-only browser network firewall (for browser/webview UIs):** Enforce a Playwright route interceptor (`context.route('**/*', ...)`) aborting every request whose host is not `127.0.0.1`, `localhost`, `data:`, or `blob:`.
4. **Synthetic fixtures only + pre-flight dry-run check:** Run workspace-bounded tests strictly inside disposable sandbox directories with synthetic fixture data and zero live remotes or prod credentials; before human-driven Live QA starts, confirm zero live side effects upfront.

---

## 2. Define your target's state matrix and session scope

Before testing, write down the **2 to 4 state dimensions** that actually govern behaviour for your target rather than guessing on the fly:

* **Common dimensions:** Auth/config state (unconfigured vs. configured), data state (empty vs. populated), execution scope (unscoped/standalone vs. project-bounded), and presentation (Light vs. Dark theme, mobile/narrow vs. desktop viewport).
* **Choose Antigravity session scope:**
  * **Unbounded session (no workspace attached):** Verifies standalone first-run defaults, unscoped file/config behaviour, and clean handling when no project context is present.
  * **Workspace-bounded session (disposable sandbox directory):** Verifies project-scoped reads, writes, settings overrides, builds, and Git/file operations safely without touching production repositories.

### Model selection for spawned QA sessions (mandatory)

**Never pass generic model tier tags (`pro`, `flash`, `flash_lite`)** to `agentapi new-conversation --model=...`. Antigravity tier tags lag behind current releases and resolve to outdated models. Always pass an explicit concrete `modelId`:

| QA Track | Default Model | Exact `agentapi new-conversation` Flag |
| :--- | :--- | :--- |
| **Track A: Human-Guided Live QA** (fast iteration with humans) | Gemini Helium (Medium) | `--model=gemini-helium-medium` |
| **Track B: Fully Automated QA** (unattended verification sessions) | Gemini Neon (High) | `--model=gemini-4-neon-high` |

If models change in the future, verify the current concrete `modelId` slugs (for example via `agy models` or Antigravity's active model catalog) rather than falling back to tier tags.

---

## 3. Track A: Human-Guided Live QA (Antigravity + `intercom`)

Follow this four-step checklist whenever facilitating an interactive QA pass with a human tester:

- [ ] **Step 1: Verify sandboxing and build/install from the uncommitted tree first.** Confirm zero live publish remotes or prod credentials, then rebuild and refresh the local install from the active working tree so you never waste a human's time testing stale code. Fail fast if the build or smoke check fails.
- [ ] **Step 2: Launch a dedicated standby Antigravity QA session.** Start a fresh session with `agentapi new-conversation --model=gemini-helium-medium` (Track A default; never pass generic tier tags like `pro`, `flash`, or `flash_lite`), unscoped for unbounded tests or pointed at the disposable sandbox directory for workspace-bounded tests, and brief the QA agent on the build under test and the target state matrix.
- [ ] **Step 3: Inspect live outputs and visuals during the session.** As the human exercises journeys, the QA agent inspects live UI state, API payloads, CLI transcripts, saved files, and screenshots immediately, keeping silent scratch notes so nothing is lost across compaction.
- [ ] **Step 4: Dispatch the consolidated verifiable report via `intercom`.** Package all findings into the verifiable report contract below and send it back to the owning engineering session using `intercom` with a **single-quoted heredoc (`<<'EOF'`)** so `$HOME`, `$PATH`, and other variables never expand in transit (or built-in `send_message` when inside the same workspace). Wait reactively after sending; never poll or sleep in loops.

---

## 4. Verifiable bug report contract

Split every QA report cleanly so urgent defects never mix with unplanned enhancements:

1. **Phase 1: Bugs & Immediate Fixes** (broken flows, crashes, accessibility/contrast defects, security or confinement bugs, regressions).
2. **Phase 2: Feature Requests (Plan First)** (enhancements discovered during QA; never silently implemented inside a bugfix pass).
3. **Systemic Patterns (Optional)** (recurring architecture or UX issues worth standardizing across sibling projects or team docs).

Every Phase 1 bug entry MUST include all five verifiable fields:

1. **State / Environment:** Exact cell from your target's state matrix (plus OS/viewport/theme when relevant).
2. **Exact Repro Steps:** Numbered, deterministic steps starting from a clean sandbox state.
3. **Observed vs. Expected:** Concrete actual result paired with the expected behaviour.
4. **Evidence Paths:** Exact paths to screenshots, videos, logs, or saved output payloads.
5. **Verification Criterion:** Exact automated test assertion or visual check that proves the fix when re-run.

Read [references/bug-report-template.md](references/bug-report-template.md) for the copy-ready Markdown report template.

---

## 5. Track B: Automated QA (deterministic replay, video, and fail-closed gate)

Pair live sessions with automated verification running under the same 4-layer production sandbox:

* **Spawned automated QA session model:** When launching a dedicated automated QA Antigravity session via `agentapi new-conversation`, default to **Gemini Neon (High)** (`--model=gemini-4-neon-high`). Never use generic tier tags (`pro`, `flash`, `flash_lite`); verify current concrete `modelId` slugs if models change.
* **Drivability prerequisite:** Automated QA requires the target app to expose **deterministic programmatic controls** for the flows under test (semantic DOM/UI selectors, CLI commands and exit codes, or programmatic tool/API actions mirroring user gestures). Route any flow lacking a deterministic programmatic surface to **Track A (Human-Guided Live QA)** instead of building brittle coordinate or timing hacks.
* **Browser and webview UIs (Playwright + real Chromium):** Replay core user journeys across your state matrix, Light and Dark themes, and target viewports (Desktop, Compact, Mobile). Record native journey videos (`recordVideo` -> `.webm`, optional `.mp4` transcode) plus keyframe screenshots, assert WCAG 2.2 AA contrast (`>= 4.5:1` text, `>= 3:1` non-text), and fail on any uncaught console/page error or blocked outbound network request.
* **CLIs, APIs, and headless services:** Run deterministic sandboxed integration suites capturing exit codes, structured responses, and stdout/stderr transcripts across your state matrix.
* **Fail-closed gate:** Missing runtimes/browsers, skipped checks, uncaught errors, or broken assertions fail the gate immediately; never silently skip verification.

Read [references/automated-qa-guide.md](references/automated-qa-guide.md) for sandboxing boilerplate, sample state matrices, Playwright video config, WCAG contrast checks, and fail-closed gate rules.

---

## 6. Operational guardrails

1. **Never mutate production repositories:** Point workspace-bounded QA strictly at disposable sandbox or fixture directories.
2. **Never poll in loops:** Dispatch standby sessions or `intercom` reports and end your turn to wait reactively.
3. **Separate QA from implementation:** Do not patch source code inside a live QA session unless explicitly asked; return the verifiable report to engineering first.
4. **Keep scratch notes private:** Use internal scratch notes during long sessions without handing the human unrequested prose files; deliver a concise verdict, visual evidence links, and decisions needed in chat.
5. **Always pin concrete model IDs:** Never pass `pro`, `flash`, or `flash_lite` to `agentapi new-conversation --model=...`; use `--model=gemini-helium-medium` for Track A, `--model=gemini-4-neon-high` for Track B, and check current concrete `modelId` slugs as models evolve.
