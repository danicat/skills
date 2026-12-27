# Automated QA, Sandboxing, State Matrices, and Video Guide

Use this guide when setting up four-layer sandboxing, building a state matrix, or running automated **real-Chromium Playwright** UI suites (or sandboxed CLI/API suites).

---

## 1. Four-layer live-service sandbox

Apply all four barriers on every automated QA run so tests cannot read user secrets or touch live services:

1. **Isolated temp folders (`mktemp -d`):**
   ```bash
   SANDBOX_ROOT=$(mktemp -d)
   export HOME="$SANDBOX_ROOT/home"
   export USERPROFILE="$SANDBOX_ROOT/home"
   export XDG_CONFIG_HOME="$SANDBOX_ROOT/xdg"
   export XDG_DATA_HOME="$SANDBOX_ROOT/data"
   # Override any app-specific config or data env vars here
   mkdir -p "$HOME" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME"
   ```
   Real user folders, `.env` files, cloud keys, and local configs stay out of reach.
2. **Strip secret env vars:**
   Unset every key, cloud auth token, Git token, or publish token the app might read (`GH_TOKEN`, `GITHUB_TOKEN`, `AWS_*`, `GOOGLE_*`, `OPENAI_*`, `STRIPE_*`, or custom webhooks) before launching the app.
3. **Loopback-only browser network:**
   Register `context.route('**/*', ...)` before navigation. Abort any call whose host is not `127.0.0.1`, `localhost`, `data:`, or `blob:`. Log and fail the test if an external call fires.
4. **Fake data and pre-flight check:**
   Seed `$SANDBOX_ROOT/workspace` with synthetic data and zero live remotes. Confirm dry-run or sandbox status upfront so zero live publish actions can fire.

---

## 2. Build a target state matrix

Pick the axes that change app behavior instead of testing only one happy path:

| Target type | Sample state matrix axes | Core flows to cover |
| :--- | :--- | :--- |
| **Web or SaaS app** | (`Logged-out` / `Signed-in`) x (`Empty` / `Filled`) x (`Light` / `Dark`) | First-run setup, create/edit/delete, form errors, saved state, screen widths |
| **CLI or local tool** | (`Blank` / `Set up`) x (`Valid input` / `Bad input`) x (`Empty dir` / `Fixture repo`) | Help/flags, dry-run safety, exit codes, atomic writes, repeat runs |
| **Desktop or IDE plugin** | (`Unscoped` / `Project`) x (`Offline` / `Online`) x (`Light` / `Dark`) | Cold start, open/save files, settings overrides, error recovery, clean exit |

---

## 3. Playwright video and screenshots (browser UIs)

Capture **full-flow video** and **Light/Dark screenshots** on every browser QA run:

* **Native video (`recordVideo`):**
  * Match `viewport` and `recordVideo.size` to the target's layout (`<= 720px` height):
    * Desktop: `1280x720`
    * Compact / Side-pane: `720x720`
    * Mobile: `390x720`
  * Close the browser context cleanly after each flow so Playwright flushes `.webm` to disk.
  * Transcode to H.264 `.mp4` when a player needs MP4:
    ```bash
    ffmpeg -y -i input.webm -c:v libx264 -pix_fmt yuv420p -movflags +faststart output.mp4
    ```
* **Theme and width screenshots:**
  * Run each visual flow in **Light Mode** (`colorScheme: "light"`) and **Dark Mode** (`colorScheme: "dark"`).
  * Check for horizontal scroll leaks, clipped headers, or stacked buttons across narrow and wide viewports.

---

## 4. Automated WCAG 2.2 AA contrast checks

Never eyeball contrast. Compute real ratios in Chromium from resolved `getComputedStyle` foreground and background colors:

* **Text (`>= 4.5:1`):** Check body text, muted labels, placeholders, banners, and tooltips meet `>= 4.5:1` (`>= 3:1` for large bold headings).
* **Non-text UI (`>= 3:1`):** Check icons, input borders, toggles, swatches, and focus rings meet `>= 3:1` against their surface.
* **Opaque overlays:** Confirm tooltips, popovers, and dialogs stay readable with zero background bleed.

---

## 5. Fail-closed check rules

Treat automated QA as a hard stop, never a soft hint:

1. **Stable controls first:** Automate only flows backed by stable DOM selectors, CLI commands, or API actions. Route flows needing screen-coordinate hacks to Human-Guided Live QA.
2. **Zero silent skips:** If Chromium, a test server, or a fixture is missing, exit non-zero with a clear fix step. Never mark missing checks as passed or skipped.
3. **Zero uncaught errors or external calls:** Attach `page.on("console")`, `page.on("pageerror")`, and the loopback firewall on every browser test. Fail on any uncaught error, console error, or outbound call.
4. **Clean scratch output:** Keep sandboxes, videos, and screenshots in isolated scratch folders. Never leave test changes inside user workspaces or real repos.
5. **Keep change-matched proof:** For ALL visual features (UI, web pages, visual assets), attach a narrated `1.0x` showcase video and verify both spoken audio and visual pacing directly before review (static screenshots alone are never sufficient). Save failure screenshots, logs, realistic-scale benchmarks for speed fixes, and license/security check logs for public releases.
6. **Pin model IDs for Track B sessions:** Launch hands-off QA sessions with `--model=gemini-4-neon-high` (Gemini Neon High). Never pass broad tier tags (`pro`, `flash`, `flash_lite`). Check active slugs with `agy models` or your host list.
