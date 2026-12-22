---
name: app-showcase
description: >
  Standalone 5-stage workflow for recording human-watchable, narrated product
  demo videos of any interactive web or browser-rendered app with 4-layer
  production-endpoint sandboxing. Covers storyboarding, default provider-agnostic
  TTS voiceover narration, human-paced Chromium capture (>= 3.0s beats, SVG
  cursor glide, click ripples, target spotlight, callout cards), ffmpeg audio
  muxing with fail-closed audio verification, and live 206-Range loopback
  gallery playback. Activate when creating product demos, feature walkthrough
  videos, or visual release showcases.
license: Apache-2.0
metadata:
  category: workflows
  tags: "demo, video, playwright, walkthrough, review, presentation, tts, voiceover"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.1.1"
  catalog: https://skills.danicat.dev
---

# App Showcase: Human-Watchable Product Demo Workflow

Produce crisp, annotated demo videos covering the key user journeys of **any web, browser-rendered, or webview app** (for terminal CLIs, apply the same storyboard, pacing, and narration rules using a terminal recorder such as `vhs` or `asciinema`). Unlike fast automated smoke tests that race through clicks in milliseconds, a showcase optimizes for human comprehension, visual clarity, and safe production-isolated playback.

```mermaid
flowchart LR
    S1["1. Storyboard, TTS & Sandbox"] --> S2["2. Human-Paced Director (>= max(3.0s, TTS + 0.6s))"]
    S2 --> S3["3. Mux Audio & Fail-Closed Gate"]
    S3 --> S4["4. 127.0.0.1 206-Range Gallery"]
    S4 --> S5{"5. Human Review"}
    S5 -->|Approved| Ship["Ready for release"]
    S5 -->|Issues found| Fix["Log timestamped defects & re-record"]
```

---

## 1. Universal feature storyboard

Script every walkthrough before recording so each clip tells a clear story instead of looking like a test log:

* **Showcase vs. smoke test:** Automated tests optimize for speed and assertion coverage. Showcases optimize for **human comprehension**: deliberate beats, unmistakable visual focus, and plain explanations of **what** is happening and **why** it matters.
* **Universal 6-beat demo arc (adapt chapters to the product):**
  1. **First-impression launch:** Cold start or entry point showing immediate user value.
  2. **Core primary workflow:** End-to-end creation, editing, search, or primary task completion.
  3. **Secondary or power capability:** Filters, shortcuts, automation, or collaboration flow.
  4. **Visual and accessibility polish:** Light/Dark theme toggle or responsive layout check.
  5. **Real output proof:** Persistence, save, export, or generated artifact confirmation.
  6. **Graceful error handling and recovery:** Validation notice, cancel/undo, or safe recovery flow.

---

## 2. Human-paced director, visual focus, and commentary

Drive real Chromium (`playwright-core` `recordVideo`) from an isolated scratch script with zero repository pollution:

* **Standard viewport presets (match `viewport` and `recordVideo.size`):**
  * **Desktop:** `1280x800` (or `1440x900`)
  * **Compact / Side-pane:** `720x840`
  * **Mobile:** `390x844`
* **Human-paced timing rule:** Hold every beat for **`>= max(3.0 s, audio_duration + 0.6 s)`**. Never rush transitions below `3.0 s`; viewers need time to read UI state changes and callout cards.
* **Required visual focus cues (`pointer-events: none`):**
  * **Smooth SVG cursor glide:** Animate a visible synthetic pointer smoothly to each target before clicking.
  * **Click ripples:** Trigger an expanding ring at the exact click point so every action reads clearly.
  * **Target spotlight:** Highlight the active button, panel, or banner with a crisp bounding outline/glow during the beat.
* **Commentary layer (both required by default):**
  * **Rich bottom-center visual callout cards:** Explain **what** is happening and **why** it matters in one plain sentence (never terse 3-word titles). Keep high contrast across both Light and Dark themes.
  * **TTS voiceover narration (required by default; only skip if the user explicitly opts out):** Never silently skip voiceover or deliver a mute video. If TTS tooling or authentication is unavailable, **fail fast** with a clear error instead of recording a silent fallback. Follow the 4-step voiceover pipeline:
    1. **Generate per-chapter WAV clips outside the app sandbox** so API credentials never enter the sandboxed app-under-test process (for example with Gemini TTS: `gemini-api tts "<script>" -v Kore --out audio/beat-0N.wav`, default model `gemini-3.8-flash-tts`, or any other TTS engine that writes per-beat `.wav` files).
    2. **Measure clip durations and capture beat timestamps:** Read each WAV's duration (`ffprobe` or WAV header), lock each beat's Playwright dwell hold to `>= max(3.0 s, audio_duration + 0.6 s)`, and record exact beat start timestamps in milliseconds.
    3. **Align and mux audio onto the video with `ffmpeg`:** Delay each beat clip by its captured start timestamp (`adelay`), mix with `amix`, and encode audio as `libopus` (for `.webm`) or `aac` (for `.mp4`).
    4. **Pass the fail-closed audio gate:** Confirm both video and audio streams exist (`ffprobe`) and verify non-silent audio (`ffmpeg -af volumedetect`) before serving the gallery.
* **Repository hygiene:** Keep director scripts, fixtures, audio clips, and videos strictly inside temporary/scratch directories; never pollute app repos or commit binary videos (`.webm`, `.mp4`) to Git.

---

## 3. Mandatory 4-layer production-endpoint sandboxing (non-negotiable)

Never let an automated Showcase run read real user credentials or publish test data to live production endpoints:

1. **Isolated temp directories (`mktemp -d`):** Override `HOME`, `USERPROFILE`, `XDG_CONFIG_HOME`, and any app-specific config/data directory variables so real user configs, `.env` files, and live data are physically unreachable.
2. **Strip credential and publishing environment variables:** Unset all API keys, cloud auth variables, Git tokens, and outbound publishing tokens inside the app-under-test process (always generate TTS narration clips in a separate host step outside the sandboxed app process).
3. **Loopback-only browser network firewall:** Enforce Playwright `context.route('**/*', ...)` aborting every request whose host is not `127.0.0.1`, `localhost`, `data:`, or `blob:`.
4. **Synthetic fixtures only + pre-flight dry-run check:** Populate disposable sandbox workspaces with synthetic fixtures and zero live remotes or production credentials; verify zero live publish side effects before recording.

Read [references/director-patterns.md](references/director-patterns.md) for the storyboard table, SVG cursor/ripple/spotlight specs, TTS muxing, sandboxing boilerplate, and gallery server rules.

---

## 4. Encoding, fail-closed audio/visual verification, and `206 Partial Content` gallery delivery

1. **Mux, encode, and run the fail-closed gate:**
   * Close each browser context cleanly to flush `.webm`, then align and mux the per-beat WAV clips using `ffmpeg` (`adelay` per beat start timestamp + `amix`, encoded as `libopus` for `.webm` or `aac` for `.mp4`).
   * **Fail-closed audio gate (mandatory unless the user explicitly requested a mute video):** Verify with `ffprobe` that both `video` and `audio` streams exist with non-empty duration, and verify with `ffmpeg -af volumedetect` that the audio track is non-silent. Fail immediately if narration is missing or silent.
   * **Visual poster verification:** Capture chapter poster PNGs and visually inspect them to catch blank frames, clipped chrome, or low contrast before delivery.
2. **Serve via a local `127.0.0.1` HTTP `206 Partial Content` gallery:**
   * Bare `file://...webm` links cannot play inline in chat, and sandboxed `srcdoc` HTML breaks relative media paths.
   * Serve an interactive `<video controls>` gallery from a **local `127.0.0.1` HTTP server supporting `Accept-Ranges: bytes` (`206 Partial Content`)** with per-app switcher and chapter jump buttons, and open `http://127.0.0.1:<port>/` directly in the user's browser (or the Antigravity browser pane when available) so the human can watch, scrub smoothly, and switch clips immediately.

---

## 5. Human review loop (standalone)

Close every showcase with an explicit decision:

* **Approved:** Mark the showcased flows signed off for release.
* **Issues found:** Log each defect with five concise fields (**State/Viewport**, **Video Timestamp & Poster Path**, **Exact Repro**, **Observed vs. Expected**, and **Fix Criterion**), fix verified issues, and re-record affected clips.
