---
name: showcase
description: >
  Record narrated 1.0x product demo videos of visual apps (browser) and
  command-line tools (Charm VHS) inside a live-service sandbox. Covers
  storyboards, natural AI voiceover, lossless muxing, watch checks, and local
  gallery review. Use for feature reviews or release showcases.
license: Apache-2.0
metadata:
  category: agentic-agile
  tags: "agentic-agile, demo, video, playwright, vhs, tts"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.6.0"
  catalog: https://skills.danicat.dev
---

# Showcase: Narrated Product Demo Workflow

Every visual feature (UI, web pages, and visual assets) and user-facing command-line flow requires a narrated 1.0x showcase video before moving to review. Static screenshots alone are never sufficient. Verify both spoken audio and human-readable visual pacing directly inside a strict live-service sandbox.

Route capture by product surface:

| Target surface | Recorder | Runnable cookbook |
| :--- | :--- | :--- |
| **Visual apps (UI, web pages, MCP Apps)** | Real Chromium (`playwright-core >= 1.66`) | [references/director-patterns.md](references/director-patterns.md) |
| **Command-line tools (CLIs, terminal workflows)** | Charm VHS (`vhs` + `ttyd` + `ffmpeg`) | [references/vhs-cli-workflow.md](references/vhs-cli-workflow.md) |

```mermaid
flowchart LR
    S1["1. Storyboard, TTS & Sandbox"] --> S2["2. Listen to Audio (read_file)"]
    S2 --> S3["3. 1.0x Capture (<=720px, Beat-Synced)"]
    S3 --> S4["4. Lossless Mux (-c copy) & Watch Check"]
    S4 --> S5{"5. 206 Gallery & Sign-Off"}
    S5 -->|Approved| Ship["Ready to ship"]
    S5 -->|Issues found| Fix["Log defects & re-record"]
```

---

## 1. Storyboard and standalone framing

Plan the walkthrough for a cold viewer before recording:

* **PO-led capture:** Have the owning Product Owner or repo agent direct the video for cleaner flow picks and steady selectors or commands.
* **Standalone narration:** Make every video work on its own for a cold viewer. Never reference earlier posts, prior videos, previous sprints, or dates like "this morning" or "yesterday".
* **Calm opening:** Start over a filled, settled screen with a 1 to 2 sentence overview of what the product does and preview the flows ahead.
* **Lead with core value:** Show the highest-value happy path first and put narrower flows (setup, admin views, edge recovery) later.
* **Optional Dark Mode:** Show Dark Mode only when theming or dark appearance is part of the story.
* **Self-contained scenes:** Focus each scene on one flow, cut cleanly between scenes, and reset state off-camera so viewers never watch manual cleanup.
* **Realistic sandbox data:** Seed your temp sandbox (`mktemp -d`) with lifelike synthetic data so frame one looks real. Start empty only when demoing first-run setup.
* **Truthful viewer lens:** Describe what the product does today and why it helps the user, keeping human and AI roles accurate.

---

## 2. Continuous voiceover audio

Fail fast if natural AI TTS tools or keys are missing. Never ship a silent clip or use macOS `/usr/bin/say` or any robotic OS text-to-speech fallback.

1. **Natural unbroken cadence:** Write connected beats of 2 short sentences (roughly 20 to 30 words) so narration flows as one presenter track. Never cram a whole script into one giant TTS call (it rushes endings), and skip heavy style prompts like `"calm, measured"` (they drag pacing).
2. **Generate clean WAV clips outside the app sandbox:** Run TTS in a host step so API keys never enter the app process (for example: `gemini-api tts "<script>" -v Kore --out audio/beat-0N.wav`, model `gemini-3.8-flash-tts`, empty `style`).
3. **Write plain spoken text:** Keep stage cues out of spoken lines and spell phonetic hints for short acronyms and versions ("S V G", "M C P", "v2.4").
4. **Listen before filming:** Play every WAV file via `read_file` before recording and redo any clip that rushes, clips, or sounds stiff.

---

## 3. Beat-synced capture, 1.0x pacing, and safe framing

Apply four universal capture rules across every surface:

* **macOS-safe height (`<= 720px`):** Keep video height at or below 720px (`1280x720` desktop or terminal; `720x720` compact pane; `390x720` mobile) so frames fit cleanly on laptop screens without clipping controls.
* **Strict 1.0x human speed:** Never speed up video, audio, typing, or form entry. Hold key states, modals, drawers, and command outputs for at least 2.0 to 2.5 seconds synced to the voice beat.
* **Second-zero sync:** Start narration right as the settled opening screen renders, and trigger each action at the exact sentence describing it.
* **Clean repos:** Keep scripts, fixtures, audio, and video in temp scratch directories. Never commit `.webm` or `.mp4` binaries to Git.

### Browser capture (Playwright)
Drive real Chromium (`playwright-core >= 1.66` with VP9 / `ffmpeg-1013`) from a scratch script outside the repo:
* **Shared browser clock:** Serve pre-decoded WAV clips on `127.0.0.1`, play each beat through `AudioContext(48000)`, and capture one continuous Opus WebM via `MediaRecorder` alongside `recordVideo`. Feed an inaudible -100 dB 30 Hz sine tone so Opus never drops silence packets.
* **Drift-free runs:** Never call `page.screenshot(...)` mid-recording, and call `server.closeAllConnections()` when stopping the local capture server.
* **Unobstructed overlays (`pointer-events: none`):** Park the SVG cursor calmly off-target during intros, glide smoothly (350 ms ease) to targets with click ripples and a target spotlight (cleared before closing any modal), and keep captions clear of headers, tab bars, action buttons, and footers.

### Terminal capture (VHS)
Use Charm VHS (`vhs`) with readable monospace output and beat-matched `Sleep` intervals per [references/vhs-cli-workflow.md](references/vhs-cli-workflow.md).

---

## 4. Four-layer live-service sandbox

Never let a showcase run read real user keys or write to live services:

1. **Isolated temp folders (`mktemp -d`):** Override `HOME`, `USERPROFILE`, `XDG_CONFIG_HOME`, and app config vars so real files and `.env` keys stay out of reach.
2. **Strip secret env vars:** Unset API keys, cloud auth vars, Git tokens, and publish tokens inside the app-under-test process.
3. **Loopback-only network:** For browser capture, add Playwright `context.route('**/*', ...)` and abort any call outside `127.0.0.1`, `localhost`, `data:`, or `blob:`. For CLI capture, point endpoints at local `127.0.0.1` mocks or offline fixtures so zero live calls fire.
4. **Fake data and pre-flight check:** Seed temp workspaces with realistic synthetic data and zero live remotes. Confirm no live publish action can fire before recording.

Read [references/director-patterns.md](references/director-patterns.md) for browser capture snippets or [references/vhs-cli-workflow.md](references/vhs-cli-workflow.md) for scripted Charm VHS terminal recording.

---

## 5. Lossless mux, direct watch check, and 206 gallery review

1. **Mux and verify `< 1.0 s` sync delta:** Check `|videoDur - audioDur| < 1.0 s` via `ffprobe`. Copy video frames without re-encoding (`ffmpeg -c copy` for WebM + Opus, or `ffmpeg -c:v copy -c:a aac -b:a 128k -movflags +faststart` for MP4 + WAV) and avoid `adelay`, `setpts`, or `atempo` hacks. Confirm both video and audio streams exist, then extract chapter poster PNGs **after muxing**.
2. **Watch and listen directly before review:** Open the final video via `read_file` and verify spoken audio and visual pacing against every rule in Sections 1 to 3 before moving any card to `in_review`. Confirm every UI element named by the narrator (column, tab, button, layer, or modal) scrolls visibly into view and gets spotlighted on that exact beat. Fail closed and re-record defects; note any tiny non-blocking blemish honestly.
3. **Serve a `127.0.0.1` HTTP 206 gallery:** Serve a local `<video controls>` page on `127.0.0.1` with `Accept-Ranges: bytes` (206 Partial Content) and chapter jump buttons, then open `http://127.0.0.1:<port>/` for human sign-off (bare `file://` links fail inline playback, and sandboxed `srcdoc` breaks relative paths).
4. **Close the loop:** Mark good flows **Approved**. Log defects using the five-field format from `qa-session` (**State / Environment**, **Repro Steps**, **Observed vs. Expected**, **Evidence Paths** with video timestamp and poster, **Verification Check**). Fix real bugs and route new ideas to the backlog for `planning`.
