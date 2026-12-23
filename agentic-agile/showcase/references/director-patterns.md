# Showcase Director Patterns, Shared-Clock Capture, Sandboxing, and Gallery

Use this guide when writing a demo storyboard, generating `gemini-3.8-flash-tts` clips, wiring shared-clock WebAudio + `MediaRecorder` capture with Playwright `recordVideo`, setting up four-layer sandboxing, or serving a `206` playback gallery.

---

## 1. Value-ordered storyboard template

Have the owning Product Owner direct the script. Open with a short framing shot over a filled workspace. Then order self-contained scenes from highest to lowest value, starting with the core happy path and ending with narrower flows (setup, admin views, edge cases, Dark Mode). Reset state off-camera between scenes so viewers never sit through cleanup.

| Scene | Value and focus | Spoken beat (`2` sentences, `~20` to `30` words) | Visual focus and `1.0x` pacing |
| :--- | :--- | :--- | :--- |
| `0. Opening` | Framing and preview | "Acme Board brings team tasks, reviews, and release checks into one live workspace. In the next two minutes, we walk through creating work, approvals, and theme polish." | Filled main board; `>= 2.5 s` reading hold |
| `1. Core happy path` | Top value, broadest flow | "Creating a new card opens inline editing right inside the column. Typing the title and priority saves at once so teammates see updates live." | SVG cursor (`350 ms`) + ripple + spotlight + human typing (`1.0x`) + `>= 2.0 s` hold |
| `2. Team flow` | High value, review | "Live filters narrow the board by owner and tag without losing scroll position. Opening the review drawer shows full proof before a human signs off." | Spotlight filter bar, open drawer (`>= 2.5 s` hold), **clear spotlight before closing drawer** |
| `3. Admin and theme` | Narrower flow, polish | "Dark Mode keeps every badge, border, and button crisp and clear. Project settings stay scoped per workspace with zero manual syncing." | Spotlight toggle and settings; callout pill clears footer buttons |
| `4. Edge recovery` | Resilience | "When a bad file is uploaded, an inline note says what went wrong. Closing the dialog restores the prior state without losing unsaved edits." | Spotlight error and recovery (`>= 2.0 s` hold) |

* **Viewer lens:** Talk only about what the app does today and why it helps the user. Keep human and AI roles accurate.

---

## 2. Voiceover audio (`gemini-3.8-flash-tts`, voice `Kore`)

Voiceover plus visual callouts are on by default unless the user opts out. Fail fast if TTS tools or keys are missing; never deliver a mute fallback in silence.

1. **Short WAV clips outside the app sandbox (`2` sentences, `~20` to `30` words, empty `style`):**
   Generate clips in a host step before launching the sandboxed app so API keys never enter the app process. Use plain `Kore` with empty `style` (model `gemini-3.8-flash-tts`, 24 kHz mono WAV; any TTS tool writing `.wav` works).
   * **Skip giant single-shot scripts:** Cramming a full script into one TTS call speeds up phrase endings.
   * **Skip heavy style notes:** Long voice profiles or sleepy prompts like `"calm, measured"` drag pacing. Plain `Kore` stays bright and steady.
   * **Plain spoken lines:** Keep stage cues out of spoken text. Spell phonetic hints for acronyms and versions (`"S V G"`, `"M C P"`, `"v2.4"`).
   ```bash
   mkdir -p "<scratch>/audio"
   gemini-api tts "Acme Board brings team tasks, reviews, and release checks into one live workspace. Next, we walk through creating work, approvals, and theme polish." \
     -v Kore --out "<scratch>/audio/beat-00-opening.wav"
   gemini-api tts "Creating a new card opens inline editing right inside the column. Typing the title and priority saves at once so teammates see updates live." \
     -v Kore --out "<scratch>/audio/beat-01-create.wav"
   ```
2. **Listen before filming:**
   Play every WAV file via `read_file` before recording Chromium. Redo any clip that rushes, mispronounces a word, or sounds stiff.

---

## 3. Shared browser-clock capture and `1.0x` pacing

Never use global `adelay` offsets, `setpts` video speed-ups, or `atempo` audio shifts. Record video and audio against the **same live browser clock** at strict `1.0x` real time:

* **Pin `playwright-core >= 1.66` (`VP9` / `ffmpeg-1013`):** Confirm `playwright-core >= 1.66` before capture so `.webm` timestamps stay exact for `-c copy` muxing.
* **No mid-recording screenshots:** Calling `page.screenshot(...)` while `recordVideo` runs pauses frames and drifts audio sync. Extract chapter posters **after muxing** with `ffmpeg` (Section 5).
* **Clean server exit:** Call `server.closeAllConnections()` before `server.close()` on your `127.0.0.1` capture server so keep-alive sockets never hang Node exit.

1. **Parent-host shared-clock harness:**
   * Serve your app (or iframe wrapper) and `<scratch>/audio/beat-*.wav` from a local `127.0.0.1` HTTP server.
   * In the parent host page, open one `AudioContext({ sampleRate: 48000 })`, connect a `MediaStreamAudioDestinationNode`, and attach a `MediaRecorder` (`audio/webm;codecs=opus`) for one continuous audio track.
   * **Anti-DTX keepalive tone:** Feed a continuous `30 Hz` sine wave at gain `0.00001` (`-100 dB`, inaudible) into `MediaStreamAudioDestinationNode`. This stops Opus DTX from dropping silence packets and shifting sync.
   * Start `MediaRecorder` when Playwright `recordVideo` is live, then play each pre-decoded WAV beat live while driving UI actions at `1.0x` human speed.
   ```js
   // Parent-host shared-clock audio harness (served on 127.0.0.1)
   window.__showcaseAudio = (() => {
     const ctx = new AudioContext({ sampleRate: 48000 });
     const dest = ctx.createMediaStreamDestination();

     // Inaudible -100 dB 30 Hz tone stops Opus DTX from dropping silence frames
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
         return audioBuf.duration; // Exact seconds for synced reading hold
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
2. **Strict `1.0x` pacing:**
   * Never instant-fill a form (`locator.fill(...)`) and close it before a human can read it. Type smoothly or pause after each key field.
   * Hold modals, drawers, and view changes at reading speed (`>= 2.0` to `2.5 s`) while the live beat finishes (`waitForTimeout(Math.max(2500, remainingAudioMs + 450))`).
   * Cut cleanly between scenes and reset sandbox state off-camera.

### Viewport presets and focus overlays (`pointer-events: none`)
* **Viewport presets (match `viewport` and `recordVideo.size`):** Desktop `1280x800` (or `1440x900`), Compact `720x840`, Mobile `390x844`.
* **SVG cursor:** Animate a crisp high-contrast SVG pointer (`350 ms` ease-out) to each target's center before clicking.
* **Click ripples:** Draw an expanding `450 ms` ring at each click point.
* **Target spotlight:** Frame the active control or card (`2px` border + soft glow). Always clear the spotlight before closing a modal or drawer so no stray box flashes.
* **Adaptive callout pill:** Show an opaque, high-contrast card (`pointer-events: none`, high `z-index`) legible in Light and Dark modes. State **what** happens and **why** it matters in one plain sentence. Move the pill (for example to top-center) when a beat uses bottom buttons like `Download`, `Save`, or modal footers.

---

## 4. Four-layer live-service sandbox

Apply all four barriers before launching any app or browser during capture:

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
2. **Strip secret env vars:**
   Unset API keys, cloud auth tokens, Git tokens, and publish tokens before spawning the app under test.
3. **Loopback-only Playwright network:**
   Register `context.route('**/*', ...)` before navigation. Abort any call whose host is not `127.0.0.1`, `localhost`, `data:`, or `blob:`. Fail the run if an external call fires.
4. **Realistic fake data and pre-flight check:**
   Seed `$SANDBOX_ROOT/workspace` with realistic synthetic data (filled boards, sample docs, plausible names) and zero live remotes. Confirm no live publish action can fire upfront.

---

## 5. Lossless mux, watch gate, and `206` gallery

1. **Check `< 1.0 s` sync delta and mux with `-c copy`:**
   Playwright's `video.webm` (`playwright-core >= 1.66`) and `MediaRecorder`'s `audio.webm` share one live clock. Check that durations match within `1.0 s`, then mux with no re-encode:
   ```bash
   # Check < 1.0s A/V delta before muxing
   VID_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<scratch>/videos/video.webm")
   AUD_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<scratch>/audio/audio.webm")
   python3 -c "
   delta = abs(float('$VID_DUR') - float('$AUD_DUR'))
   assert delta < 1.0, f'A/V duration delta {delta:.3f}s >= 1.0s (check playwright-core >= 1.66 and anti-DTX tone)'
   print(f'PASS: A/V duration delta = {delta:.3f}s')
   "

   # Lossless WebM mux (zero drift, zero re-encode)
   ffmpeg -y -i "<scratch>/videos/video.webm" -i "<scratch>/audio/audio.webm" \
     -map 0:v:0 -map 1:a:0 -c copy -shortest \
     "<scratch>/videos/app-narrated.webm"

   # Optional H.264 + AAC .mp4 for external sharing
   ffmpeg -y -i "<scratch>/videos/app-narrated.webm" \
     -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart \
     "<scratch>/videos/app-narrated.mp4"

   # Post-mux chapter posters (never call page.screenshot() mid-recording)
   ffmpeg -y -ss 2.0 -i "<scratch>/videos/app-narrated.webm" -frames:v 1 "<scratch>/posters/scene-00.png"
   ffmpeg -y -ss 14.0 -i "<scratch>/videos/app-narrated.webm" -frames:v 1 "<scratch>/posters/scene-01.png"
   ```
2. **Stream check and multimodal watch gate:**
   Confirm both streams exist and are non-empty (unless the user opted out of voiceover):
   ```bash
   ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<scratch>/videos/app-narrated.webm"
   ffprobe -v error -show_entries stream=codec_type -of csv=p=0 "<scratch>/videos/app-narrated.webm"
   # Expected output contains both "video" and "audio"
   ```
   Then **watch and listen to the whole final video via `read_file`** before sharing with the user:
   * **Sync and pacing:** Speech matches on-screen actions at `1.0x` reading speed with zero flashing modals or instant-closed forms.
   * **Voice quality:** Smooth, steady cadence with no rushed endings, dead air, or misread acronyms.
   * **Clean overlays:** Spotlight clears before modals close; callout pill never hides buttons or footers.
   * **Viewer lens:** Zero internal jargon or wrong role claims.

   Fail closed and re-record if defects show up. If a tiny non-blocking blemish remains, note it honestly next to the gallery link. In text-only tools, fall back to human review in the `206` gallery.
3. **Local `127.0.0.1` HTTP `206` gallery:**
   * Bare `file://...webm` links cannot play inline in chat, and sandboxed `srcdoc` breaks relative `<video src>` paths.
   * Serve `<scratch>/showcase/` on `127.0.0.1` with an ephemeral port and Byte-Range support (`Accept-Ranges: bytes`, `206 Partial Content`, `Content-Range`, `Content-Length`) so scrubbing and chapter jump buttons (`video.currentTime = seconds`) work cleanly.
   * Open `http://127.0.0.1:<port>/` in the browser for human sign-off.
