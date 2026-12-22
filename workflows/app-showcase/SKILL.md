---
name: app-showcase
description: >
  Standalone 5-stage workflow for recording human-watchable, annotated product
  demo videos of any interactive web or browser-rendered app with 4-layer
  production-endpoint sandboxing. Covers storyboarding, human-paced Chromium
  capture (>= 3.0s beats, SVG cursor glide, click ripples, target spotlight),
  optional provider-agnostic TTS narration and rich callout cards, visual
  verification, and live 206-Range loopback gallery playback. Activate when
  creating product demos, feature walkthrough videos, or visual release
  showcases.
license: Apache-2.0
metadata:
  category: workflows
  tags: "demo, video, playwright, walkthrough, review, presentation"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.1.0"
  catalog: https://skills.danicat.dev
---

# App Showcase: Human-Watchable Product Demo Workflow

Produce crisp, annotated demo videos covering the key user journeys of **any web, browser-rendered, or webview app** (for terminal CLIs, apply the same storyboard, pacing, and narration rules using a terminal recorder such as `vhs` or `asciinema`). Unlike fast automated smoke tests that race through clicks in milliseconds, a showcase optimizes for human comprehension, visual clarity, and safe production-isolated playback.

```mermaid
flowchart LR
    S1["1. Storyboard & Sandbox"] --> S2["2. Human-Paced Director (>= 3.0s + Focus + Commentary)"]
    S2 --> S3["3. Encode, Mux & Verify"]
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
* **Commentary layer (two combinable first-class options):**
  * **Rich bottom-center visual callout cards:** Explain **what** is happening and **why** it matters in one plain sentence (never terse 3-word titles). Keep high contrast across both Light and Dark themes.
  * **Provider-agnostic TTS narration (optional):** Generate per-chapter voiceover clips using any TTS engine (such as Gemini TTS, ElevenLabs, or a local TTS model) **outside** the sandboxed app-under-test process, lock each beat hold to `max(3.0 s, audio_duration + 0.6 s)`, and mux into the final video with `ffmpeg` (or sync playback).
* **Repository hygiene:** Keep director scripts, fixtures, audio clips, and videos strictly inside temporary/scratch directories; never pollute app repos or commit binary videos (`.webm`, `.mp4`) to Git.

---

## 3. Mandatory 4-layer production-endpoint sandboxing (non-negotiable)

Never let an automated Showcase run read real user credentials or publish test data to live production endpoints:

1. **Isolated temp directories (`mktemp -d`):** Override `HOME`, `USERPROFILE`, `XDG_CONFIG_HOME`, and any app-specific config/data directory variables so real user configs, `.env` files, and live data are physically unreachable.
2. **Strip credential and publishing environment variables:** Unset all API keys, cloud auth variables, Git tokens, and outbound publishing tokens inside the app-under-test process (run any TTS narration generation in a separate step outside the sandboxed app process).
3. **Loopback-only browser network firewall:** Enforce Playwright `context.route('**/*', ...)` aborting every request whose host is not `127.0.0.1`, `localhost`, `data:`, or `blob:`.
4. **Synthetic fixtures only + pre-flight dry-run check:** Populate disposable sandbox workspaces with synthetic fixtures and zero live remotes or production credentials; verify zero live publish side effects before recording.

Read [references/director-patterns.md](references/director-patterns.md) for the storyboard table, SVG cursor/ripple/spotlight specs, TTS muxing, sandboxing boilerplate, and gallery server rules.

---

## 4. Encoding, visual verification, and `206 Partial Content` gallery delivery

1. **Encode and verify:** Close each browser context cleanly to flush `.webm` (optionally transcode to H.264 `.mp4` and/or mux TTS audio via `ffmpeg`), capture chapter poster PNGs, verify non-empty duration (`ffprobe`), and **visually inspect poster frames** to catch blank frames, clipped chrome, or low contrast before delivery.
2. **Serve via a local `127.0.0.1` HTTP `206 Partial Content` gallery:**
   * Bare `file://...webm` links cannot play inline in chat, and sandboxed `srcdoc` HTML breaks relative media paths.
   * Serve an interactive `<video controls>` gallery from a **local `127.0.0.1` HTTP server supporting `Accept-Ranges: bytes` (`206 Partial Content`)** with per-app switcher and chapter jump buttons, and open `http://127.0.0.1:<port>/` directly in the user's browser (or the Antigravity browser pane when available) so the human can watch, scrub smoothly, and switch clips immediately.

---

## 5. Human review loop (standalone)

Close every showcase with an explicit decision:

* **Approved:** Mark the showcased flows signed off for release.
* **Issues found:** Log each defect with five concise fields (**State/Viewport**, **Video Timestamp & Poster Path**, **Exact Repro**, **Observed vs. Expected**, and **Fix Criterion**), fix verified issues, and re-record affected clips.
