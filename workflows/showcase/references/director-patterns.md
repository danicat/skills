# Showcase Director Patterns, Shared-Clock Capture, Sandboxing, and Gallery

Use this reference when storyboarding a stakeholder-grade demo, producing crisp `gemini-3.8-flash-tts` narration, wiring shared-clock WebAudio + `MediaRecorder` capture alongside Playwright `recordVideo`, enforcing 4-layer sandboxing, or serving a `206 Partial Content` playback gallery.

---

## 1. Value-ordered storyboard template (opening + self-contained scenes)

Have the owning Product Owner direct the script. Start with a brief **opening statement** over a realistically populated workspace, then order self-contained scenes from **highest to lowest business value** and **most generic (core happy path) to most specific** (setup, admin controls, edge flows, Dark Mode). Cut cleanly between scenes off-camera; never drag viewers through manual cleanup.

| Scene | Role & business value | Narration beat (`2` sentences, `~20` to `30` words) | Visual focus & `1.0x` pacing |
| :--- | :--- | :--- | :--- |
| `0. Opening` | Product framing & preview | "Acme Board brings team tasks, reviews, and release tracking into one live workspace. In the next two minutes, we will walk through creating work, shipping approvals, and theme polish." | Populated main board; `>= 2.5 s` perusal hold |
| `1. Core happy path` | Highest value, most generic | "Creating a new card opens inline editing right inside the active column. Typing the title and priority saves immediately so teammates see updates in real time." | Parent-frame SVG cursor (`350 ms`) + ripple + spotlight + human typing speed (`1.0x`) + `>= 2.0 s` hold |
| `2. Secondary workflow` | High value, collaboration | "Live filters narrow the board by owner and tag without losing scroll position. Opening the review drawer shows full context and proof before a human signs off." | Spotlight filter bar, open drawer (`>= 2.5 s` reading hold), **clear spotlight before closing drawer** |
| `3. Specific / admin / theme` | Lower breadth, polish & setup | "Switching to Dark Mode keeps every badge, border, and action button crisp and readable. Workspace settings stay isolated per project with zero manual syncing." | Spotlight toggle & settings; adaptive callout pill clears footer buttons |
| `4. Edge & recovery` | Specific resilience | "When an invalid file is uploaded, an inline notice explains exactly what went wrong. Dismissing the dialog restores the previous state without losing unsaved edits." | Spotlight inline error & recovery (`>= 2.0 s` perusal hold) |

* **Stakeholder lens:** Describe only the active product journey and user value. Never mention removed features, past bug fixes, or internal implementation plumbing unless explicitly requested. Keep human vs. AI roles truthful.

---

## 2. Voiceover production (`gemini-3.8-flash-tts`, voice `Kore`)

Voiceover narration + visual callouts are **required by default** unless the user explicitly opts out. Fail fast if TTS tooling or credentials are unavailable; never silently record a mute fallback.

1. **Short per-beat WAV clips outside the app sandbox (`2` sentences, `~20` to `30` words, empty `style`):**
   Generate clips in a separate host step before spawning the sandboxed app so API keys never enter the app environment. Keep each clip to **2 crisp sentences** with plain `Kore` and empty `style` (default model `gemini-3.8-flash-tts`, 24 kHz mono WAV; swap in any other TTS provider that outputs `.wav`).
   * **Avoid giant single-shot scripts:** Cramming a full demo into one TTS call causes end-of-phrase acceleration.
   * **Avoid heavy style overrides:** Long "Audio Profile" / "Director's Notes" or sleepy prompts like `"calm, measured"` introduce cadence drift and sluggishness. Plain `Kore` stays bright and steady.
   * **Verbatim spoken prose:** Zero stage directions in text; spell out phonetic hints for acronyms and versions (`"S V G"`, `"M C P"`, `"v2.4"`).
   ```bash
   mkdir -p "<scratch>/audio"
   gemini-api tts "Acme Board brings team tasks, reviews, and release tracking into one live workspace. Next, we will walk through creating work, approvals, and theme polish." \
     -v Kore --out "<scratch>/audio/beat-00-opening.wav"
   gemini-api tts "Creating a new card opens inline editing right inside the active column. Typing the title and priority saves immediately so teammates see updates in real time." \
     -v Kore --out "<scratch>/audio/beat-01-create.wav"
   ```
2. **Pre-capture audio check (mandatory):**
   Listen to every generated WAV file directly via `read_file` before recording Chromium. Regenerate any clip that rushes at the end, mispronounces a term, or sounds unnatural.

---

## 3. Shared browser-clock capture (`WebAudio` + `MediaRecorder`) & `1.0x` pacing

Never use fragile global `adelay` offsets, `setpts` video speed-ups, or `atempo` audio hacks. Record video and audio against the **exact same live browser clock** at strict `1.0x` real time:

* **Pin `playwright-core >= 1.66` (`VP9` / `ffmpeg-1013`):** Older Playwright builds (such as `1.53.1` with `ffmpeg-mac` VP8) bloat `.webm` timestamps by `+6 s` and break `-c copy` sync. Always verify `playwright-core >= 1.66` before recording.
* **No mid-recording `page.screenshot(...)` calls:** Taking Playwright screenshots while `recordVideo` is active stalls video frame capture and introduces audio drift. Capture chapter posters **post-mux** with `ffmpeg` instead (see Section 5).
* **Clean loopback server teardown:** Call `server.closeAllConnections()` before `server.close()` on the local `127.0.0.1` capture server so HTTP keep-alive sockets from Chromium never hang Node process exit.

1. **Parent-host shared-clock architecture:**
   * Serve your app (or an iframe host wrapper) and the pre-generated `<scratch>/audio/beat-*.wav` files from a local `127.0.0.1` HTTP server.
   * Inside the parent host page, initialize a single `AudioContext({ sampleRate: 48000 })`, connect a `MediaStreamAudioDestinationNode`, and attach a `MediaRecorder` (`audio/webm;codecs=opus`) to record **one continuous audio track** for the entire Playwright session.
   * **Anti-DTX keepalive oscillator (critical for Opus sync):** Connect a continuous `30 Hz` sine oscillator at gain `0.00001` (`-100 dB`, completely inaudible) into the `MediaStreamAudioDestinationNode` so Opus discontinuous transmission (DTX) never drops silence packets between beats and shifts audio timing.
   * Start `MediaRecorder` as soon as the page is ready (right when Playwright `recordVideo` is active), then play each pre-decoded WAV beat **live** through the `AudioContext` while driving UI actions at natural `1.0x` human speed.
   ```js
   // Parent-host shared-clock audio harness (injected or served on 127.0.0.1)
   window.__showcaseAudio = (() => {
     const ctx = new AudioContext({ sampleRate: 48000 });
     const dest = ctx.createMediaStreamDestination();

     // Inaudible -100 dB 30 Hz oscillator prevents Opus DTX from dropping silence frames
     const osc = ctx.createOscillator();
     const gain = ctx.createGain();
     osc.frequency.value = 30;
     gain.gain.value = 0.00001;
     osc.connect(gain).connect(dest);
     osc.start();

     const chunks = [];
     const recorder = new MediaRecorder(dest.stream, {
       mimeType: "audio/webm;codecs=opus",
       audioBitsPerSecond: 128000,
     });
     recorder.ondataavailable = (e) => { if (e.data.size > 0) chunks.push(e.data); };

     const decoded = new Map();
     return {
       async preload(entries) {
         await ctx.resume();
         for (const { id, url } of entries) {
           const buf = await (await fetch(url)).arrayBuffer();
           decoded.set(id, await ctx.decodeAudioData(buf));
         }
       },
       startRecording() { recorder.start(250); },
       playBeat(id) {
         const audioBuf = decoded.get(id);
         if (!audioBuf) throw new Error(`Missing preloaded beat: ${id}`);
         const src = ctx.createBufferSource();
         src.buffer = audioBuf;
         src.connect(dest);
         src.start();
         return audioBuf.duration; // Exact seconds for synced perusal hold
       },
       stopAndExportBase64() {
         return new Promise((resolve) => {
           recorder.onstop = async () => {
             osc.stop();
             const blob = new Blob(chunks, { type: "audio/webm" });
             const arr = new Uint8Array(await blob.arrayBuffer());
             let bin = "";
             for (let i = 0; i < arr.length; i++) bin += String.fromCharCode(arr[i]);
             resolve(btoa(bin));
           };
           recorder.stop();
         });
       },
     };
   })();
   ```
2. **Strict `1.0x` pacing rules (zero speed-ups, zero shortcuts):**
   * Never instant-fill a multi-field form (`locator.fill(...)`) and immediately dismiss it before a viewer can read what changed; type smoothly or pause visibly after each meaningful input.
   * Hold every modal, drawer, lightbox, or state transition at natural reading speed with explicit perusal pauses (`>= 2.0` to `2.5 s`) while the live beat finishes playing (`waitForTimeout(Math.max(2500, remainingAudioMs + 450))`).
   * Cut cleanly between self-contained scenes (reset sandbox state off-camera or fade/switch cleanly rather than making viewers watch manual teardown).

### Standard viewport presets & clean focus overlays (`pointer-events: none`)
* **Viewport presets (match `viewport` and `recordVideo.size`):** Desktop `1280x800` (or `1440x900`), Compact / Side-pane `720x840`, Mobile `390x844`.
* **Smooth parent-frame SVG cursor:** Animate a crisp high-contrast SVG pointer (`350 ms` ease-out) to each target element's center before clicking.
* **Click ripples:** Render an expanding `450 ms` ring centered on every click coordinate.
* **Morphing spotlight:** Highlight the active control, card, or banner (`2px` accent border + soft glow), and **always clear the spotlight before closing any modal, drawer, or dialog** so no orphan highlight box flashes over the background.
* **Adaptive bottom-center callout pill:** Render an opaque, high-contrast card (`pointer-events: none`, high `z-index`) legible in both Light and Dark themes stating **what** is happening and **why** it matters in one plain sentence. Reposition or slide the pill cleanly (for example to top-center or upper-right) whenever a beat targets bottom action buttons such as `Download`, `Save`, or modal footers so it **never covers interactive controls**.

---

## 4. Mandatory 4-layer production-endpoint sandboxing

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
4. **Realistic synthetic fixtures + pre-flight dry-run check:**
   Seed `$SANDBOX_ROOT/workspace` with realistic synthetic data (populated boards, sample docs, plausible names) and zero live remotes or production credentials; confirm zero live publish side effects upfront.

---

## 5. Lossless muxing, native multimodal QA gate, and `206` gallery

1. **Fail-closed `< 1.0 s` A/V duration delta check + lossless shared-clock mux (`-c copy`):**
   Because Playwright's `video.webm` (`playwright-core >= 1.66`, `VP9`/`ffmpeg-1013`) and `MediaRecorder`'s continuous `audio.webm` share the same live browser clock (with anti-DTX keepalive), verify their durations match within `< 1.0 s` and mux directly without re-encoding or timestamp surgery:
   ```bash
   # Assert < 1.0s A/V delta before muxing (catches codec/timer drift immediately)
   VID_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<scratch>/videos/video.webm")
   AUD_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<scratch>/audio/audio.webm")
   python3 -c "
   delta = abs(float('$VID_DUR') - float('$AUD_DUR'))
   assert delta < 1.0, f'A/V duration delta {delta:.3f}s >= 1.0s (check playwright-core >= 1.66 and anti-DTX oscillator)'
   print(f'PASS: A/V duration delta = {delta:.3f}s')
   "

   # Lossless WebM mux (zero drift, zero re-encode)
   ffmpeg -y -i "<scratch>/videos/video.webm" -i "<scratch>/audio/audio.webm" \
     -map 0:v:0 -map 1:a:0 -c copy -shortest \
     "<scratch>/videos/app-narrated.webm"

   # Optional H.264 + AAC .mp4 for external sharing (e.g. X/Twitter, LinkedIn, browsers)
   ffmpeg -y -i "<scratch>/videos/app-narrated.webm" \
     -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart \
     "<scratch>/videos/app-narrated.mp4"

   # Post-mux chapter poster extraction (never call page.screenshot() mid-recording)
   ffmpeg -y -ss 2.0 -i "<scratch>/videos/app-narrated.webm" -frames:v 1 "<scratch>/posters/scene-00.png"
   ffmpeg -y -ss 14.0 -i "<scratch>/videos/app-narrated.webm" -frames:v 1 "<scratch>/posters/scene-01.png"
   ```
2. **Fail-closed `ffprobe` stream check + native multimodal watch/listen gate:**
   Confirm both streams exist and are non-empty (unless the user explicitly opted out of voiceover):
   ```bash
   ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<scratch>/videos/app-narrated.webm"
   ffprobe -v error -show_entries stream=codec_type -of csv=p=0 "<scratch>/videos/app-narrated.webm"
   # Expected output contains both "video" and "audio"
   ```
   Then **watch and listen to the entire final video directly via `read_file`** (default fail-closed QA gate in multimodal harnesses such as Antigravity) before presenting it to the user:
   * **A/V sync & pacing:** Spoken narration matches the exact UI action on screen at `1.0x` reading speed; zero fast-flashing modals or instant-dismissed forms.
   * **Voice quality:** Smooth, upbeat cadence with zero rushed phrase endings, awkward silences, or mispronounced acronyms.
   * **Overlay cleanliness:** Spotlight clears before every modal/drawer closes; callout pill never obscures action buttons or footers.
   * **Stakeholder lens:** Zero internal jargon, removed-feature commentary, or role inaccuracies.

   Fail closed and re-record if defects appear; if any tiny non-blocking blemish remains, disclose it honestly alongside the gallery link. In non-multimodal harnesses, fall back to human playback in the `206` gallery.
3. **Live `127.0.0.1` HTTP gallery with `Accept-Ranges: bytes` (`206 Partial Content`):**
   * Bare `file://...webm` links cannot play inline in chat, and sandboxed `srcdoc` HTML breaks relative `<video src>` paths.
   * Serve `<scratch>/showcase/` from `127.0.0.1` on an ephemeral port with full HTTP Byte-Range support (`Accept-Ranges: bytes`, `206 Partial Content`, `Content-Range`, `Content-Length`) so `<video controls>` scrubbing and chapter jump buttons (`video.currentTime = seconds`) work cleanly without restarting playback.
   * Open `http://127.0.0.1:<port>/` directly in the user's browser (or the Antigravity browser pane when available) for immediate human review.
