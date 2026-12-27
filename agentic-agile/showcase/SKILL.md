---
name: showcase
description: >
  Record narrated 1.0x product demo videos of visual features inside a
  live-service sandbox. Covers storyboards, synced voiceover capture, lossless
  muxing, direct watch checks, and local gallery review. Use for visual feature
  reviews or release showcases.
license: Apache-2.0
metadata:
  category: agentic-agile
  tags: "showcase, agentic-agile, agile, demo, video, playwright, walkthrough, review, tts, voiceover"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.4.0"
  catalog: https://skills.danicat.dev
---

# Showcase: Narrated Product Demo Workflow

Every visual feature (UI, web pages, and visual assets) requires a narrated 1.0x showcase video before moving to review. Static screenshots alone are never sufficient. Verify both spoken audio and human-readable visual pacing directly inside a strict live-service sandbox. For terminal CLIs, apply the same pacing and voice rules with a terminal recorder like `vhs` or `asciinema`.

```mermaid
flowchart LR
    S1["1. Storyboard, TTS & Sandbox"] --> S2["2. Listen to Audio (read_file)"]
    S2 --> S3["3. 1.0x Capture (<=720px, Shared Clock)"]
    S3 --> S4["4. Lossless Mux (-c copy) & Watch Check"]
    S4 --> S5{"5. 206 Gallery & Sign-Off"}
    S5 -->|Approved| Ship["Ready to ship"]
    S5 -->|Issues found| Fix["Log defects & re-record"]
```

---

## 1. Storyboard and standalone framing

Plan the walkthrough for a cold viewer before opening the browser:

* **PO-led capture:** Have the owning Product Owner or repo agent direct the video for cleaner flow picks and steady selectors.
* **Standalone narration:** Make every video work on its own for a cold viewer. Never reference earlier posts, prior videos, previous sprints, or dates like "this morning" or "yesterday".
* **Calm opening:** Start over a filled, settled screen with a 1 to 2 sentence overview of what the product does and preview the flows ahead.
* **Lead with core value:** Show the highest-value happy path first and put narrower flows (setup, admin views, edge recovery) later.
* **Optional Dark Mode:** Show Dark Mode only when theming or dark appearance is part of the story.
* **Self-contained scenes:** Focus each scene on one flow, cut cleanly between scenes, and reset state off-camera so viewers never watch manual cleanup.
* **Realistic sandbox data:** Seed your temp sandbox (`mktemp -d`) with lifelike synthetic data so frame one looks real. Start empty only when demoing first-run setup.
* **Truthful viewer lens:** Describe what the product does today and why it helps the user, keeping human and AI roles accurate.

---

## 2. Continuous voiceover audio

Fail fast if TTS tools or keys are missing. Never ship a silent clip or robotic OS TTS (such as `/usr/bin/say`).

1. **Natural unbroken cadence:** Write connected beats of 2 short sentences (roughly 20 to 30 words) so narration flows as one presenter track. Never cram a whole script into one giant TTS call (it rushes endings), and skip heavy style prompts like `"calm, measured"` (they drag pacing).
2. **Generate clean WAV clips outside the app sandbox:** Run TTS in a host step so API keys never enter the app process (for example: `gemini-api tts "<script>" -v Kore --out audio/beat-0N.wav`, model `gemini-3.8-flash-tts`, empty `style`).
3. **Write plain spoken text:** Keep stage cues out of spoken lines and spell phonetic hints for short acronyms and versions ("S V G", "M C P", "v2.4").
4. **Listen before filming:** Play every WAV file via `read_file` before recording Chromium and redo any clip that rushes, clips, or sounds stiff.

---

## 3. Shared-clock capture, 1.0x pacing, and safe framing

Drive real Chromium (`playwright-core >= 1.66` with VP9 / `ffmpeg-1013` for exact `.webm` timing) from a scratch script outside the repo:

* **macOS-safe viewports (`<= 720px` height):** Match `viewport` and `recordVideo.size` to `1280x720` (Desktop), `720x720` (Compact side pane), or `390x720` (Mobile) so frames fit cleanly on macOS laptop screens without clipping controls.
* **One shared browser clock:** Serve pre-decoded WAV clips from the local `127.0.0.1` host page. Play each beat live through `AudioContext(48000)` while `MediaRecorder` records one continuous Opus WebM alongside Playwright `recordVideo`. Feed an inaudible -100 dB 30 Hz sine tone so Opus never drops silence packets.
* **Second-zero sync and parked intro cursor:** Start `MediaRecorder` and beat 0 right as the settled opening screen renders. Park the cursor calmly off-target during framing intros, then glide smoothly (350 ms ease) to each target at the exact sentence describing it.
* **Drift-free capture:** Never call `page.screenshot(...)` mid-recording (it pauses frames). Call `server.closeAllConnections()` when stopping the local capture server, and mux with `ffmpeg -c copy` instead of `adelay`, `setpts`, or `atempo` hacks.
* **Strict 1.0x human speed:** Never speed up video, audio, or form entry. Hold modals, drawers, and view changes for at least 2.0 to 2.5 seconds synced to the voice beat.
* **Unobstructed overlays (`pointer-events: none`):** Pair the smooth SVG cursor with brief click ripples and a target spotlight (cleared before closing any modal or drawer). Place one plain-English caption line legible in Light and Dark modes, keeping top bars, headers, tab bars, action buttons, and modal footers completely unobstructed.
* **Clean repos:** Keep scripts, fixtures, audio, and video in temp scratch directories. Never commit `.webm` or `.mp4` binaries to Git.

---

## 4. Four-layer live-service sandbox

Never let a showcase run read real user keys or write to live services:

1. **Isolated temp folders (`mktemp -d`):** Override `HOME`, `USERPROFILE`, `XDG_CONFIG_HOME`, and app config vars so real files and `.env` keys stay out of reach.
2. **Strip secret env vars:** Unset API keys, cloud auth vars, Git tokens, and publish tokens inside the app-under-test process.
3. **Loopback-only browser network:** Add Playwright `context.route('**/*', ...)` and abort any call whose host is not `127.0.0.1`, `localhost`, `data:`, or `blob:`.
4. **Fake data and pre-flight check:** Seed temp workspaces with realistic synthetic data and zero live remotes. Confirm no live publish action can fire before recording.

Read [references/director-patterns.md](references/director-patterns.md) for runnable storyboard, TTS, WebAudio harness, sandbox, muxing, and HTTP 206 gallery snippets.

---

## 5. Lossless mux, direct watch check, and 206 gallery review

1. **Mux and verify `< 1.0 s` sync delta:** Close the browser context to flush `video.webm`, save `audio.webm`, and verify `|videoDur - audioDur| < 1.0 s` via `ffprobe`. Mux with `ffmpeg -c copy` (add H.264 + AAC `.mp4` with `-movflags +faststart` for external sharing). Confirm both streams exist, then extract chapter poster PNGs **after muxing**.
2. **Watch and listen directly before review:** Open the final video via `read_file` and verify spoken audio and visual pacing against every rule in Sections 1 to 3 before moving any visual card to `in_review`. Fail closed and re-record defects; note any tiny non-blocking blemish honestly.
3. **Serve a `127.0.0.1` HTTP 206 gallery:** Serve a local `<video controls>` page on `127.0.0.1` with `Accept-Ranges: bytes` (206 Partial Content) and chapter jump buttons, then open `http://127.0.0.1:<port>/` for human sign-off (bare `file://` links fail inline playback, and sandboxed `srcdoc` breaks relative paths).
4. **Close the loop:** Mark good flows **Approved**. Log defects using the five-field format from `qa-session` (**State / Environment**, **Repro Steps**, **Observed vs. Expected**, **Evidence Paths** with video timestamp and poster, **Verification Check**). Fix real bugs and route new ideas to the backlog for `planning`.
