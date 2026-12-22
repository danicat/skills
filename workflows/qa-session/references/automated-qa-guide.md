# Automated Regression, Sandboxing, State Matrices, and Video Guide

Use this reference when setting up 4-layer production sandboxing, defining a target state matrix, or running automated **real-Chromium Playwright** UI suites (or sandboxed CLI/API suites).

---

## 1. Mandatory 4-layer production-endpoint sandboxing

Enforce all four isolation barriers on every automated QA run so tests physically cannot read real user configs or call live production endpoints:

1. **Isolated temp directories (`mktemp -d`):**
   ```bash
   SANDBOX_ROOT=$(mktemp -d)
   export HOME="$SANDBOX_ROOT/home"
   export USERPROFILE="$SANDBOX_ROOT/home"
   export XDG_CONFIG_HOME="$SANDBOX_ROOT/xdg"
   export XDG_DATA_HOME="$SANDBOX_ROOT/data"
   # Also override any app-specific config or data directory env vars here
   mkdir -p "$HOME" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME"
   ```
   Real user home directories, `.env` files, cloud credentials, and personal app configs stay unreachable.
2. **Strip credential and publishing environment variables:**
   Unset every secret, cloud auth, Git token, API key, or outbound publishing variable your app or its dependencies might inspect (such as `GH_TOKEN`, `GITHUB_TOKEN`, `AWS_*`, `GOOGLE_*`, `OPENAI_*`, `STRIPE_*`, or custom webhook/publish tokens) before spawning the process under test.
3. **Loopback-only browser network firewall (browser/webview UIs):**
   Register `context.route('**/*', ...)` on every Playwright browser context before navigation and abort any request whose host is not `127.0.0.1`, `localhost`, `data:`, or `blob:`. Log and fail the test if an unexpected external network call is attempted.
4. **Synthetic fixtures only + pre-flight dry-run check:**
   Seed `$SANDBOX_ROOT/workspace` strictly with synthetic test data and zero live remotes or production credentials. Before human-driven Live QA starts, verify dry-run or sandbox status so zero live publish side effects can occur.

---

## 2. Define your target's state matrix

Choose the concrete dimensions that change your target's behaviour instead of testing only one happy path:

| Target type | Example state matrix dimensions | Core journeys to cover |
| :--- | :--- | :--- |
| **Web / SaaS app** | (`Logged-out` / `Signed-in`) x (`Empty` / `Populated`) x (`Light` / `Dark`) | First-run onboarding, CRUD workflow, form validation, persistence, responsive breakpoints |
| **CLI or local tool** | (`Unconfigured` / `Configured`) x (`Valid input` / `Malformed input`) x (`Empty dir` / `Fixture repo`) | Help/flags, dry-run safety, error exit codes, atomic file writes, idempotent re-runs |
| **Desktop / IDE plugin** | (`Unscoped` / `Project-scoped`) x (`Offline` / `Connected`) x (`Light` / `Dark`) | Cold start, local file open/save, settings overrides, error recovery, clean teardown |

---

## 3. Real-Chromium Playwright video & screenshot setup (browser UIs)

Capture both **full-journey video** and **high-signal Light/Dark screenshots** on every browser QA run:

* **Native video recording (`recordVideo`):**
  * Match `viewport` and `recordVideo.size` to the target's layout presets:
    * Desktop: `1280x800` (or `1440x900`)
    * Compact / Side-pane: `720x840` (or `460x860`)
    * Mobile: `390x844`
  * Close the browser context cleanly at the end of each journey so Playwright flushes the `.webm` file to disk.
  * When sharing videos with players that need MP4, optionally transcode `.webm` to H.264 `.mp4`:
    ```bash
    ffmpeg -y -i input.webm -c:v libx264 -pix_fmt yuv420p -movflags +faststart output.mp4
    ```
* **Theme and responsive screenshot matrix:**
  * Run each visual journey in **Light Mode** (`colorScheme: "light"`) and **Dark Mode** (`colorScheme: "dark"`).
  * Assert zero unintended horizontal overflow, clipped headers, or overlapping controls across narrow and wide viewports.

---

## 4. Automated WCAG 2.2 AA contrast checks (browser UIs)

Never eyeball theme contrast. Compute actual ratios directly in real Chromium from resolved `getComputedStyle` foreground and effective background colours:

* **Text contrast (`>= 4.5:1`):** Assert primary text, secondary/metadata text, placeholders, banners, and tooltips meet `>= 4.5:1` (or `>= 3:1` for large bold headings per WCAG 2.2 AA).
* **Non-text UI contrast (`>= 3:1`):** Verify icons, input borders, toggles, swatches, and focus rings meet at least `3:1` against their immediate surface.
* **Opaque overlays:** Confirm tooltips, popovers, and modal dialogs remain readable with no background bleed-through.

---

## 5. Fail-closed QA gate rules

Treat automated QA as a hard release gate, never an advisory check:

1. **Drivability prerequisite:** Automate only flows backed by deterministic programmatic controls (semantic DOM/UI selectors, CLI commands/exit codes, or programmatic tool/API actions mirroring user gestures). Keep flows that rely solely on brittle coordinate or timing hacks in Human-Guided Live QA.
2. **Zero silent skips:** If Chromium, a test server, or a fixture is missing, exit non-zero with a clear remediation message. Never mark missing checks as passed or skipped.
3. **Zero uncaught errors or blocked external calls:** Attach `page.on("console")`, `page.on("pageerror")`, and the loopback-only route firewall on every browser test; fail on any uncaught exception, error-level console log, or unexpected outbound request.
4. **Deterministic cleanup:** Keep all temp sandboxes, recordings, and screenshots under an isolated scratch or artifact directory; never leave test mutations inside user workspaces or production repositories.
5. **Preserve evidence:** Always retain failure screenshots, transcripts, and journey videos so engineering gets verifiable proof for every Phase 1 bug.
6. **Explicit model IDs for spawned Track B sessions:** When spawning a dedicated Antigravity session to run automated QA via `agentapi new-conversation`, default to **Gemini Neon (High)** (`--model=gemini-4-neon-high`). Never use generic tier tags (`pro`, `flash`, `flash_lite`), because Antigravity tier tags lag behind current models and resolve to outdated releases; verify current concrete `modelId` slugs (such as via `agy models` or the active model catalog) if models change instead of falling back to tier tags.
