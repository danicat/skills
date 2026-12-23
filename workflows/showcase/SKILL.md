---
name: showcase
description: >
  Standalone 5-stage Agile Showcase workflow for recording stakeholder-grade,
  narrated product demo videos of any interactive web or browser-rendered app
  with 4-layer production-endpoint sandboxing. Covers PO-led value-ordered
  storyboarding, default TTS voiceover (short 2-sentence clips), strict 1.0x
  shared-clock WebAudio + MediaRecorder capture, clean focus overlays, lossless
  ffmpeg muxing with multimodal review, and 206-Range loopback gallery playback.
  Activate when creating product demos, walkthrough videos, or release showcases.
license: Apache-2.0
metadata:
  category: workflows
  tags: "showcase, agile, demo, video, playwright, walkthrough, review, tts, voiceover"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.2.0"
  catalog: https://skills.danicat.dev
---

# Showcase: Stakeholder-Grade Narrated Product Demo Workflow

Inspired by the Agile Showcase ceremony, produce crisp, narrated, stakeholder-ready demo videos for **any web, browser-rendered, or webview app** (for terminal CLIs, apply the same storytelling, pacing, and narration rules using a terminal recorder such as `vhs` or `asciinema`). Unlike automated smoke tests that race through clicks in milliseconds, a showcase optimizes for human comprehension, faithful storytelling, `1.0x` reading speed, and safe production-isolated playback.

```mermaid
flowchart LR
    S1["1. PO Storyboard, TTS Clips & Sandbox"] --> S2["2. Pre-Check Audio (read_file)"]
    S2 --> S3["3. 1.0x Shared-Clock Capture (WebAudio + recordVideo)"]
    S3 --> S4["4. Lossless Mux (-c copy) & Multimodal Watch Gate"]
    S4 --> S5{"5. 206 Gallery & Human Review"}
    S5 -->|Approved| Ship["Ready for release"]
    S5 -->|Issues found| Fix["Log timestamped defects & re-record"]
```

---

## 1. Ownership and stakeholder storytelling structure

Script every walkthrough from the viewer's perspective before touching the browser:

* **PO-led recording:** Prefer the owning Product Owner or repository agent (not a cold subagent) to direct the showcase. Deep product context yields sharper flow selection and reliable selectors.
* **Opening statement first:** Begin over a realistically populated app with a brief 1 to 2 sentence overview framing what the product is and previewing the journeys to be shown before starting Scene 1.
* **Order by business value and breadth:** Sequence scenes from **highest to lowest business value**, and from **most generic (core delivery happy path) to most specific** (setup, admin controls, edge flows, Dark Mode).
* **Self-contained scenes with clean cuts:** Cover one clear journey per scene, each opening with a 1-sentence intro. Cut cleanly between scenes (reset state off-camera; never drag viewers through manual cleanup).
* **Realistic stage, isolated sandbox:** Seed the isolated sandbox (`mktemp -d`) with realistic synthetic data so the app looks alive from frame one (only start empty when demoing first-run onboarding).
* **Stakeholder lens and faithful roles:** Describe only the active product journey and user value (zero mention of removed features, past bugs, or internal plumbing unless explicitly requested). Keep human vs. AI responsibilities truthful (for example, human approves, AI deploys).

---

## 2. Voiceover production (required by default)

Voiceover narration paired with visual callouts is **required by default** unless the user explicitly opts out. Never silently deliver a mute video; fail fast if TTS tooling or authentication is missing.

1. **Generate short per-beat WAV clips outside the app sandbox:** Keep API credentials out of the sandboxed app process. Write **short 2-sentence clips (`~20` to `30` words each)** using plain presenter settings (for example with Gemini TTS: `gemini-api tts "<script>" -v Kore --out audio/beat-0N.wav`, default model `gemini-3.8-flash-tts`, empty `style`; provider-agnostic for any TTS engine writing `.wav`). Avoid cramming the full script into one giant TTS call (causes end-of-phrase acceleration) and avoid long director notes or sleepy style overrides like `"calm, measured"` (causes sluggish drift).
2. **Verbatim transcript in natural spoken prose:** Put zero stage directions in the spoken text. Use phonetic hints for acronyms and version numbers (`"S V G"`, `"M C P"`, `"v2.4"`).
3. **Check every audio clip before capture:** Listen to every generated WAV via `read_file` before recording Chromium; regenerate any clip that rushes, clips, or sounds unnatural.

---

## 3. Shared-clock capture, strict `1.0x` human pacing, and clean overlays

Drive real Chromium (`playwright-core >= 1.66` with `VP9` / `ffmpeg-1013`, avoiding older VP8 builds that bloat `.webm` timestamps) from an isolated scratch script with zero repository pollution:

* **Standard viewport presets (match `viewport` and `recordVideo.size`):** Desktop `1280x800` (or `1440x900`), Compact / Side-pane `720x840`, Mobile `390x844`.
* **Shared browser clock (zero drift, zero speed-ups):** Serve pre-decoded WAV clips from the local `127.0.0.1` parent host page, play each beat **live** via `AudioContext(48000)` while capturing **one continuous Opus WebM** with `MediaRecorder` (paired with an inaudible `-100 dB` `30 Hz` anti-DTX oscillator so Opus never drops silence packets) alongside Playwright `recordVideo`. Never call `page.screenshot(...)` mid-recording (it stalls frame capture and drifts sync), call `server.closeAllConnections()` when shutting down the loopback capture server, and mux video + audio losslessly with `ffmpeg -c copy` (no `adelay` offset drift, no `setpts` or `atempo` distortion).
* **Strict `1.0x` human pacing (zero speed-ups, zero shortcuts, zero exceptions):** Never accelerate video, audio, or live inputs/forms. Never instant-fill a form and click it away before a human can read it. Every visible modal, drawer, lightbox, or state transition must run at human reading speed with explicit perusal pauses (`>= 2.0` to `2.5 s`) synced to the live narration.
* **Clean visual focus overlays (`pointer-events: none`):**
  * **Smooth parent-frame SVG cursor:** Glide smoothly (`350 ms` ease) to each target before clicking.
  * **Click ripples:** Render an expanding ring at the exact click point.
  * **Morphing target spotlight:** Highlight the active control or panel, and **always clear the spotlight before closing any modal or drawer**.
  * **Adaptive bottom-center callout pill:** Explain **what** is happening and **why** it matters in one plain sentence across Light and Dark themes, positioned or slid cleanly so it **never covers action buttons** (such as `Download` or modal footers).
* **Repository hygiene:** Keep director scripts, fixtures, audio clips, and videos strictly inside temporary/scratch directories; never pollute app repos or commit binary videos (`.webm`, `.mp4`) to Git.

---

## 4. Mandatory 4-layer production-endpoint sandboxing (non-negotiable)

Never let a Showcase run read real user credentials or write test data to live production endpoints:

1. **Isolated temp directories (`mktemp -d`):** Override `HOME`, `USERPROFILE`, `XDG_CONFIG_HOME`, and any app-specific config/data directory variables so real user configs, `.env` files, and live data are physically unreachable.
2. **Strip credential and publishing environment variables:** Unset all API keys, cloud auth variables, Git tokens, and outbound publishing tokens inside the app-under-test process (always generate TTS clips in a separate host step outside the app sandbox).
3. **Loopback-only browser network firewall:** Enforce Playwright `context.route('**/*', ...)` aborting every request whose host is not `127.0.0.1`, `localhost`, `data:`, or `blob:`.
4. **Synthetic fixtures only + pre-flight dry-run check:** Populate disposable sandbox workspaces with realistic synthetic fixtures and zero live remotes or production credentials; confirm zero live publish side effects before recording.

Read [references/director-patterns.md](references/director-patterns.md) for the value-ordered storyboard template, TTS prompt rules, shared-clock WebAudio + `MediaRecorder` boilerplate, lossless muxing, sandboxing setup, and gallery server rules.

---

## 5. Lossless mux, native multimodal QA gate, and `206` gallery review

1. **Lossless mux, `< 1.0 s` A/V delta check, and post-mux posters:** Close the browser context cleanly to flush `video.webm`, save the continuous `audio.webm` from `MediaRecorder`, assert `< 1.0 s` duration delta (`|videoDur - audioDur| < 1.0 s`) via `ffprobe`, and mux with `ffmpeg -c copy` (optionally transcode to H.264 + AAC `.mp4` with `-movflags +faststart` for external sharing). Verify both `video` and `audio` streams exist (unless the user explicitly opted out of voiceover), and extract chapter poster PNGs **post-mux** with `ffmpeg` rather than calling `page.screenshot()` during recording.
2. **Fail-closed native multimodal video review (default in multimodal harnesses):** **Watch and listen to the entire final video directly via `read_file`** (in multimodal harnesses such as Antigravity) before delivering to the user. Fail closed on fast-flashing modals, rushed phrases, overlay collisions, A/V drift, or jargon leaks; fix and re-record if defects remain, and report any minor blemishes honestly. In non-multimodal harnesses, fall back to human playback in the `206` gallery.
3. **Serve via a local `127.0.0.1` HTTP `206 Partial Content` gallery:** Bare `file://` links cannot play inline in chat and sandboxed `srcdoc` breaks relative paths. Serve an interactive `<video controls>` gallery from `127.0.0.1` supporting `Accept-Ranges: bytes` (`206 Partial Content`) with chapter jump buttons and open `http://127.0.0.1:<port>/` directly for human sign-off.
4. **Close the review loop:** Mark flows **Approved**, or log defects with **State/Viewport**, **Video Timestamp & Poster Path**, **Exact Repro**, **Observed vs. Expected**, and **Fix Criterion**, fix verified issues, and re-record affected clips.
