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

### Commentary layer A: Rich bottom-center visual callout cards
* Pin an opaque, high-contrast card at bottom-center (`bottom: 14px`, `pointer-events: none`, high `z-index`) legible over both Light and Dark themes.
* State **what** is happening and **why** it matters in one plain sentence (never terse 3-word titles like `"Dark mode"` or `"Open settings"`).

### Commentary layer B: Default TTS voiceover narration (required unless user explicitly opts out)
Never silently drop voiceover or ship a mute demo. If TTS tooling or auth is unavailable, fail fast and tell the user what failed instead of recording a silent fallback.

1. **Generate per-chapter WAV clips outside the app sandbox:**
   Run TTS generation in a separate host step before launching the sandboxed app so API keys never enter the app-under-test environment. Example with Gemini TTS (default model `gemini-3.8-flash-tts`, 24 kHz mono WAV; swap in ElevenLabs, local TTS, or any provider that writes per-beat `.wav` files):
   ```bash
   mkdir -p "<scratch>/audio"
   gemini-api tts "Opens directly into an interactive workspace with sample tasks so new users see value immediately." \
     -v Kore --out "<scratch>/audio/beat-01.wav"
   gemini-api tts "Creating and tagging a task updates the board instantly with keyboard-friendly inline editing." \
     -v Kore --out "<scratch>/audio/beat-02.wav"
   ```
2. **Measure clip durations and lock Playwright beat holds + timestamps:**
   Measure each WAV's duration (via `ffprobe` or the WAV header) before recording, hold each beat for `>= max(3.0 s, audio_duration + 0.6 s)` so visuals never outrun the narrator, and record each beat's exact start timestamp in milliseconds relative to recording start (`beatStartMs`):
   ```bash
   ffprobe -v error -show_entries format=duration \
     -of default=noprint_wrappers=1:nokey=1 "<scratch>/audio/beat-01.wav"
   ```
   ```js
   // Inside your scratch Playwright director script
   const recordingStartMs = Date.now();
   const beatTimestampsMs = [];
   for (const beat of beats) {
     beatTimestampsMs.push(Math.max(0, Date.now() - recordingStartMs));
     await runBeatActions(page, beat);
     const holdMs = Math.max(3000, Math.ceil((beat.audioDurationSec + 0.6) * 1000));
     await page.waitForTimeout(holdMs);
   }
   ```
3. **Align and mux chapter WAV clips onto the recorded video with `ffmpeg`:**
   Use `adelay` per beat start timestamp (ms) plus `amix` (`normalize=0` preserves full voice loudness), encoding audio as `libopus` for `.webm` or `aac` for `.mp4` (see Section 4).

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

## 4. Audio muxing, fail-closed verification gate, and `127.0.0.1` `206` Range gallery

1. **Align and mux per-chapter WAV clips onto the recorded video (`adelay` + `amix`):**
   Pass the captured beat start timestamps (in milliseconds, e.g. `0`, `4200`, `8900`) to `adelay`, mix all beats with `amix=inputs=<N>:duration=longest:normalize=0`, and encode audio as `libopus` (for `.webm`) or `aac` (for `.mp4`):
   ```bash
   # Option A: Narrated .webm (copy video, encode audio with libopus)
   ffmpeg -y \
     -i "<scratch>/videos/raw.webm" \
     -i "<scratch>/audio/beat-01.wav" \
     -i "<scratch>/audio/beat-02.wav" \
     -filter_complex "[1:a]adelay=0|0[a1];[2:a]adelay=4200|4200[a2];[a1][a2]amix=inputs=2:duration=longest:normalize=0[aout]" \
     -map 0:v:0 -map "[aout]" \
     -c:v copy -c:a libopus -b:a 96k -shortest \
     "<scratch>/videos/app-narrated.webm"

   # Option B: Narrated H.264 .mp4 (faststart for instant scrubbing, encode audio with aac)
   ffmpeg -y \
     -i "<scratch>/videos/raw.webm" \
     -i "<scratch>/audio/beat-01.wav" \
     -i "<scratch>/audio/beat-02.wav" \
     -filter_complex "[1:a]adelay=0|0[a1];[2:a]adelay=4200|4200[a2];[a1][a2]amix=inputs=2:duration=longest:normalize=0[aout]" \
     -map 0:v:0 -map "[aout]" \
     -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 128k -shortest -movflags +faststart \
     "<scratch>/videos/app-narrated.mp4"
   ```
2. **Fail-closed audio and duration gate (mandatory unless the user explicitly opted out of voiceover):**
   Run both checks on the final narrated file and fail immediately if either check fails:
   ```bash
   # 1) Verify non-empty duration and that BOTH video and audio streams exist
   ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<scratch>/videos/app-narrated.mp4"
   ffprobe -v error -show_entries stream=codec_type -of csv=p=0 "<scratch>/videos/app-narrated.mp4"
   # Expected output contains both "video" and "audio"

   # 2) Verify audio is non-silent (reject -inf dB or near-silent max_volume)
   ffmpeg -v info -i "<scratch>/videos/app-narrated.mp4" -af volumedetect -f null - 2>&1 \
     | grep -E "mean_volume|max_volume"
   ```
3. **Visual poster inspection:** Save chapter poster PNGs (`page.screenshot(...)`) and visually inspect them to confirm crisp contrast, legible callouts, zero clipped chrome, and zero blank frames.
4. **Live `127.0.0.1` HTTP gallery with `Accept-Ranges: bytes` (`206 Partial Content`):**
   * Bare `file://...webm` links cannot play inline in chat, and sandboxed `srcdoc` HTML breaks relative `<video src>` paths.
   * Serve `<scratch>/showcase/` from `127.0.0.1` on an ephemeral port with full HTTP Byte-Range support (`Accept-Ranges: bytes`, `206 Partial Content`, `Content-Range`, `Content-Length`) so `<video controls>` scrubbing and chapter jump buttons (`video.currentTime = seconds`) work cleanly without restarting playback.
   * Open `http://127.0.0.1:<port>/` directly in the user's browser (or the Antigravity browser pane when available) so the human can watch, scrub, and switch across all showcased clips immediately.
