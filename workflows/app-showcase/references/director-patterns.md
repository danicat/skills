# Showcase Director Patterns, Sandboxing, Commentary, and Playback Gallery

Use this reference when scripting a human-paced Playwright showcase, enforcing 4-layer production sandboxing, adding SVG focus cues and TTS/callout commentary, or serving a `206 Partial Content` playback gallery.

---

## 1. Generic storyboard template (`>= max(3.0s, audio_duration + 0.6s)`)

Adapt this 6-beat arc to any interactive web or browser-rendered app (example: a collaborative task & notes web app):

| Beat | Dwell hold | Rich bottom-center callout (*what* + *why*) | Visual focus |
| :--- | :--- | :--- | :--- |
| `1. First impression` | `3.5 s` (or TTS `+ 0.6 s`) | "Opens directly into an interactive workspace with sample tasks so new users see value immediately." | Spotlight main board |
| `2. Core workflow` | `3.5 s` / step | "Creating and tagging a task updates the board instantly with keyboard-friendly inline editing." | SVG cursor glide + click ripple + card spotlight |
| `3. Power feature` | `3.5 s` | "Live filtering narrows the board by priority and assignee without losing scroll position." | Spotlight filter bar & filtered list |
| `4. Theme & layout` | `3.5 s` | "Switching to Dark Mode preserves crisp WCAG AA contrast across cards, icons, and metadata." | Spotlight theme toggle & surface |
| `5. Save & export` | `3.0 s` | "Changes persist immediately and export a clean report ready to share with the team." | Spotlight export toast / output |
| `6. Error & recovery` | `3.5 s` | "Invalid imports surface a clear inline reason and recover cleanly without losing unsaved edits." | Spotlight inline error & undo banner |

---

## 2. Viewport presets, SVG visual focus cues, and commentary

### Standard viewport presets (match `viewport` and `recordVideo.size`)
* **Desktop:** `1280x800` (or `1440x900`)
* **Compact / Side-pane:** `720x840`
* **Mobile:** `390x844`

### Required visual focus cues (non-intrusive, `pointer-events: none`)
* **Smooth SVG cursor glide:** Animate a crisp high-contrast SVG pointer (`350` to `500 ms` ease-out) from the previous target to the next element's center before clicking.
* **Click ripples:** Render an expanding `450 ms` ring centered on the click coordinates so every click reads clearly at video playback speed.
* **Target spotlight:** Highlight the active control, card, or banner with a subtle luminous bounding outline (`2px` accent border + soft glow) for the full beat dwell.

### Commentary option A: Rich bottom-center visual callout cards
* Pin an opaque, high-contrast card at bottom-center (`bottom: 14px`, `pointer-events: none`, high `z-index`) legible over both Light and Dark themes.
* State **what** is happening and **why** it matters in one plain sentence (never terse 3-word titles like `"Dark mode"` or `"Open settings"`).

### Commentary option B: Provider-agnostic TTS narration (combinable)
1. Generate one crisp voiceover clip per chapter using any TTS provider (for example Gemini TTS, ElevenLabs, or a local TTS model) **outside** the sandboxed app-under-test process so the app never sees API credentials.
2. Measure each clip's duration with `ffprobe`, and lock that beat's Playwright dwell hold to `max(3.0 s, audio_duration + 0.6 s)` so visuals never outrun the narrator.
3. Align chapter audio clips to recorded beat timestamps and mux into the final video with `ffmpeg` (or play synced audio inside the gallery).

---

## 3. Mandatory 4-layer production-endpoint sandboxing

Enforce all four isolation barriers before launching any app or browser context during Showcase capture:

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
2. **Strip credential and publishing environment variables:**
   Unset every API key, cloud auth variable, Git token, or outbound publishing token relevant to the app under test before spawning it.
3. **Loopback-only Playwright network firewall:**
   Register `context.route('**/*', ...)` before navigation and abort any request whose host is not `127.0.0.1`, `localhost`, `data:`, or `blob:`. Fail the recording if an unexpected external call is attempted.
4. **Synthetic fixtures only + pre-flight dry-run check:**
   Seed `$SANDBOX_ROOT/workspace` with synthetic fixture data and zero live remotes or production credentials; confirm zero live publish side effects upfront.

---

## 4. Encoding, visual verification, and `127.0.0.1` `206` Range gallery

1. **Duration check, optional `.mp4` transcode, and TTS audio mux:**
   ```bash
   # Verify non-empty duration
   ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<scratch>/videos/app.webm"

   # Optional H.264 .mp4 transcode (faststart for instant scrubbing)
   ffmpeg -y -i "<scratch>/videos/app.webm" \
     -c:v libx264 -pix_fmt yuv420p -movflags +faststart \
     "<scratch>/videos/app.mp4"

   # Optional mux with aligned TTS narration track
   ffmpeg -y -i "<scratch>/videos/app.mp4" -i "<scratch>/audio/narration.m4a" \
     -c:v copy -c:a aac -shortest -movflags +faststart \
     "<scratch>/videos/app-narrated.mp4"
   ```
2. **Visual poster inspection:** Save chapter poster PNGs (`page.screenshot(...)`) and visually inspect them to confirm crisp contrast, legible callouts, zero clipped chrome, and zero blank frames.
3. **Live `127.0.0.1` HTTP gallery with `Accept-Ranges: bytes` (`206 Partial Content`):**
   * Bare `file://...webm` links cannot play inline in chat, and sandboxed `srcdoc` HTML breaks relative `<video src>` paths.
   * Serve `<scratch>/showcase/` from `127.0.0.1` on an ephemeral port with full HTTP Byte-Range support (`Accept-Ranges: bytes`, `206 Partial Content`, `Content-Range`, `Content-Length`) so `<video controls>` scrubbing and chapter jump buttons (`video.currentTime = seconds`) work cleanly without restarting playback.
   * Open `http://127.0.0.1:<port>/` directly in the user's browser (or the Antigravity browser pane when available) so the human can watch, scrub, and switch across all showcased clips immediately.
