---
name: showcase
description: >
  Five-stage workflow for recording crisp, narrated product demo videos of web
  or browser-rendered apps inside a 4-layer live-service sandbox. Covers PO-led
  storyboards, TTS voiceover, 1.0x shared-clock WebAudio + MediaRecorder capture,
  clean focus overlays, lossless ffmpeg muxing with multimodal watch checks, and
  local 206 gallery playback. Use for product demos or release showcases.
license: Apache-2.0
metadata:
  category: agentic-agile
  tags: "showcase, agentic-agile, agile, demo, video, playwright, walkthrough, review, tts, voiceover"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.3.0"
  catalog: https://skills.danicat.dev
---

# Showcase: Narrated Product Demo Workflow

Record crisp, narrated demo videos for any web, browser-rendered, or webview app. For terminal CLIs, apply the same script, pacing, and voice rules with a terminal recorder like `vhs` or `asciinema`. Unlike fast smoke tests, a showcase runs at `1.0x` reading speed for human clarity inside a strict live-service sandbox.

```mermaid
flowchart LR
    S1["1. Storyboard, TTS & Sandbox"] --> S2["2. Listen to Audio (read_file)"]
    S2 --> S3["3. 1.0x Capture (WebAudio + recordVideo)"]
    S3 --> S4["4. Lossless Mux (-c copy) & Watch Gate"]
    S4 --> S5{"5. 206 Gallery & Sign-Off"}
    S5 -->|Approved| Ship["Ready to ship"]
    S5 -->|Issues found| Fix["Log defects & re-record"]
```

---

## 1. Storyboard and ownership

Plan the whole walkthrough for a human viewer before opening the browser:

* **PO-led capture:** Have the owning Product Owner or repo agent direct the video rather than a cold subagent. Product knowledge gives cleaner flow picks and steady selectors.
* **Open with a framing shot:** Start over a filled, realistic screen. Give a 1 to 2 sentence overview of what the product does and preview the flows ahead before Scene 1.
* **Lead with core value:** Show the highest-value happy path first. Place narrower flows (setup, admin views, edge cases, Dark Mode) later.
* **Self-contained scenes:** Focus each scene on one flow with a one-sentence intro. Cut cleanly between scenes and reset state off-camera. Never make viewers watch manual cleanup.
* **Realistic sandbox data:** Seed your temp sandbox (`mktemp -d`) with lifelike synthetic data so frame one looks real. Start empty only when demoing first-run setup.
* **Truthful viewer lens:** Talk only about what the product does today and why it helps the user. Keep human and AI roles honest (for example, human approves, AI deploys).

---

## 2. Voiceover audio (default on)

Narrated voiceover plus visual callouts are on by default unless the user opts out. Never deliver a mute video in silence. Fail fast if TTS tools or keys are missing.

1. **Generate short WAV clips outside the app sandbox:** Run TTS in a host step so API keys never enter the app process. Keep each clip to **2 short sentences (`~20` to `30` words)** with plain presenter voice settings (for example with Gemini TTS: `gemini-api tts "<script>" -v Kore --out audio/beat-0N.wav`, model `gemini-3.8-flash-tts`, empty `style`; any TTS tool that outputs `.wav` works).
2. **Avoid rushed or sluggish reads:** Never cram a whole demo into one TTS call (it rushes endings). Skip heavy style prompts like `"calm, measured"` (they drag cadence).
3. **Write plain spoken text:** Keep stage cues out of spoken lines. Spell out phonetic hints for short acronyms and versions (`"S V G"`, `"M C P"`, `"v2.4"`).
4. **Listen before filming:** Play every WAV file via `read_file` before recording Chromium. Redo any clip that rushes, clips, or sounds stiff.

---

## 3. Shared-clock capture, `1.0x` pacing, and overlays

Drive real Chromium (`playwright-core >= 1.66` with `VP9` / `ffmpeg-1013` for exact `.webm` timing) from a scratch script outside the repo:

* **Viewport presets (match `viewport` and `recordVideo.size`):** Desktop `1280x800` (or `1440x900`), Compact `720x840`, Mobile `390x844`.
* **One shared browser clock:** Serve pre-decoded WAV clips from the local `127.0.0.1` host page. Play each beat live through `AudioContext(48000)` while `MediaRecorder` captures one continuous Opus WebM alongside Playwright `recordVideo`. Feed an inaudible `-100 dB` `30 Hz` sine tone into the stream so Opus never drops silence packets.
* **Keep capture drift-free:** Never call `page.screenshot(...)` mid-recording (it pauses frames and breaks sync). Call `server.closeAllConnections()` when stopping the local capture server. Mux video and audio with `ffmpeg -c copy` instead of `adelay`, `setpts`, or `atempo`.
* **Strict `1.0x` human speed:** Never speed up video, audio, or form entry. Never instant-fill a form and close it before a viewer can read it. Hold modals, drawers, and view changes for `>= 2.0` to `2.5 s` synced to the voice beat.
* **Clean focus overlays (`pointer-events: none`):**
  * **SVG cursor:** Glide smoothly (`350 ms` ease) to each click target.
  * **Click ripples:** Draw a brief expanding ring at each click point.
  * **Target spotlight:** Highlight the active control or card. Always clear the spotlight before closing any modal or drawer.
  * **Bottom callout pill:** Explain **what** happens and **why** it matters in one plain line across Light and Dark modes. Shift the pill if needed so it never hides action buttons or modal footers.
* **Clean repos:** Keep scripts, fixtures, audio, and video files in temp scratch dirs. Never commit `.webm` or `.mp4` binaries to Git.

---

## 4. Four-layer live-service sandbox

Never let a showcase run read real user keys or write to live services:

1. **Isolated temp folders (`mktemp -d`):** Override `HOME`, `USERPROFILE`, `XDG_CONFIG_HOME`, and app config vars so real user files and `.env` keys stay out of reach.
2. **Strip secret env vars:** Unset API keys, cloud auth vars, Git tokens, and publish tokens inside the app-under-test process. Generate TTS clips in a separate host step.
3. **Loopback-only browser network:** Add Playwright `context.route('**/*', ...)` and abort any call whose host is not `127.0.0.1`, `localhost`, `data:`, or `blob:`.
4. **Fake data and pre-flight check:** Seed temp workspaces with realistic synthetic data and zero live remotes. Confirm no live publish action can fire before recording.

Read [references/director-patterns.md](references/director-patterns.md) for the storyboard table, TTS setup, shared-clock WebAudio code, lossless mux commands, sandbox boilerplate, and gallery server rules.

---

## 5. Lossless mux, watch gate, and `206` gallery review

1. **Mux and check sync (`< 1.0 s` delta):** Close the browser context cleanly to flush `video.webm`, save `audio.webm`, and verify `|videoDur - audioDur| < 1.0 s` via `ffprobe`. Mux with `ffmpeg -c copy` (add an H.264 + AAC `.mp4` with `-movflags +faststart` if sharing outside). Confirm both streams exist, and extract chapter poster PNGs **after muxing** with `ffmpeg`.
2. **Watch and listen before delivery:** In multimodal tools like Antigravity, open the final video via `read_file` and review the whole clip. Fail closed on fast-flashing modals, rushed speech, covered buttons, sync drift, or jargon. Fix and re-record defects, and note any minor flaw honestly. In text-only setups, review in the `206` gallery.
3. **Serve a `127.0.0.1` HTTP `206` gallery:** Bare `file://` links fail inline playback, and sandboxed `srcdoc` breaks relative paths. Serve a local `<video controls>` page on `127.0.0.1` with `Accept-Ranges: bytes` (`206 Partial Content`) and chapter jump buttons, then open `http://127.0.0.1:<port>/` for human sign-off.
4. **Close the loop:** Mark good flows **Approved**. Log defects in the shared five-field format from `qa-session` (**State / Environment**, **Repro Steps**, **Observed vs. Expected**, **Evidence Paths** with video timestamp and poster, **Verification Check**). Fix real bugs and route new ideas to the backlog for `planning`.
