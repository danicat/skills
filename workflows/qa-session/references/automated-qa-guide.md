# Automated Regression, User-Journey Replay, and Video Recording Guide

Use this reference when building or running automated **real-Chromium Playwright** QA suites for interactive webviews, MCP Apps, or browser-based tools.

---

## 1. Mandatory state-permutation matrix

Replay core user journeys across every applicable cell of this matrix so regressions in secondary modes never ship undetected:

| Journey | Unbound + No App AI | Unbound + App AI | Bound + No App AI | Bound + App AI |
| :--- | :--- | :--- | :--- | :--- |
| **Cold start (`{}`)** | Zero-wall usable view | Zero-wall usable view | Bound workspace view | Bound workspace view |
| **File Open / Save** | `$HOME` Open/Save via MCP server (shows real path; no `<a download>`) | Same | Workspace-confined Open/Save | Same |
| **Bind handshake** | Zone 1 Bind -> `inert` + Cancel -> `bind_error` instant unlock | Same | Bound badge / worktree icon | Same |
| **Draft recovery** | Inline banner (`Open draft`/`Dismiss`), `${PLUGIN_DATA}/drafts/` | Same | Inline banner, `<workspace>/.<app>/drafts/` | Same |
| **Two-Tier Settings** | General settings (`${PLUGIN_DATA}/settings.json`) | General + App AI status card | General + Workspace overrides (`<workspace>/.<app>/settings.json`) | All + App AI status card |
| **App AI action** | Lazy **Configure App AI** prompt on click (never blocks launch) | Runs App AI -> reversible preview (`Accept`/`Reject`) | Lazy **Configure App AI** prompt on click | Runs App AI -> reversible preview -> disk save |

---

## 2. Real-Chromium Playwright video & screenshot setup

Capture both **full-journey video** and **high-signal Light/Dark screenshots** on every run so humans can inspect visual craft and end-to-end transitions directly:

* **Native video recording (`recordVideo`):**
  * Configure the browser context with `recordVideo: { dir: "<artifacts>/videos", size: { width: 460, height: 860 } }` for side-panel apps (or `{ width: 1280, height: 800 }` for global apps).
  * Close the browser context cleanly at the end of each journey so Playwright flushes the `.webm` file to disk.
  * When sharing videos across environments that lack WebM playback, optionally transcode `.webm` to H.264 `.mp4` (`ffmpeg -y -i input.webm -c:v libx264 -pix_fmt yuv420p -movflags +faststart output.mp4`) and include the final path in the bug report.
* **Theme and viewport screenshot matrix:**
  * Run each visual journey in **Light Mode** (`colorScheme: "light"`) and **Dark Mode** (`colorScheme: "dark"`).
  * For side panels, assert layout integrity at narrow widths (`380 px` minimum and `460 px` typical) with zero horizontal overflow or clipped toolbar controls.
  * For global apps, verify both desktop (`1280 x 800`) and narrow split (`760 x 800`) viewports.

---

## 3. Automated WCAG 2.2 AA dark-mode contrast checks

Never eyeball dark mode contrast. Assert computed contrast directly in real Chromium across visible UI elements:

* **Surface luminance:** Verify dark chrome surfaces use elevated dark neutrals (`#181A20` to `#282C36`) rather than pure `#000000` with low-contrast icons.
* **Text contrast (`>= 4.5:1`):** Compute WCAG relative-luminance contrast ratios from resolved `getComputedStyle` foreground and effective background colours for primary labels, secondary/metadata text, placeholders, inline banners, and tooltips.
* **Non-text UI contrast (`>= 3:1`):** Verify SVG icon strokes, input borders, colour swatches, toggles, and focus rings meet at least `3:1` against their immediate surface.
* **Opaque overlays and Shadow DOM:** Confirm floating tooltips, popovers, and drawers render with `opacity: 1` opaque backgrounds inside isolated Shadow DOM roots with zero style bleed.

---

## 4. Fail-closed QA gate rules

Treat automated QA as a hard release gate, never an advisory check:

1. **Zero silent skips:** If Chromium is missing, a server fails to boot, or a fixture is unavailable, exit non-zero with an actionable installation/remediation message. Never mark missing checks as passed or skipped.
2. **Zero uncaught errors:** Attach `page.on("console")` and `page.on("pageerror")` listeners on every test and fail on any uncaught exception or error-level console log (unless explicitly expected and asserted by an error-handling test).
3. **Deterministic cleanup:** Store all temporary sandboxes, videos, and screenshots under an isolated scratch or artifact directory; never leave test mutations inside user workspaces or production repositories.
4. **Evidence on failure and pass:** Always preserve failure screenshots and journey videos so engineering receives exact visual proof in the Phase 1 bug report.
