---
name: vibe-game-developer
description: >
  Workflow router and orchestrator for building 2D games in Go with
  Ebitengine. Coordinates game design and GDD creation (game-design), engine
  architecture and WebAssembly builds (ebitengineer), 2D HD and pixel-art
  sprites (sprite-design and nano-banana), procedural and AI audio and video
  cutscenes (procedural-sfx, procedural-music, lyria, and gemini-omni), Go
  verification (godoctor), and multi-agent scaling (swarm-coding, parallel).
license: Apache-2.0
metadata:
  category: game-dev
  tags: "games, ebitengine, go, 2d, wasm"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.4.0"
  catalog: https://skills.danicat.dev
---

# Vibe game developer: 2D Go game workflow router

`vibe-game-developer` is the primary router for building 2D games in Go with Ebitengine (`github.com/hajimehoshi/ebiten/v2`). Use it to classify requests, choose between pure-code procedural and generative AI asset pipelines, and compose specialized skills as modular building blocks.

> [!NOTE]
> **Genre-agnostic and modular design**:
> Every skill in this suite works as an independent building block for any 2D genre, including top-down RPGs, bullet-heavens, twin-stick or vertical shmups, `2:1` isometric tactics, roguelike deckbuilders, grid or physics puzzles, visual novels, rhythm games, and side-scrolling platformers. Never assume side-scrolling gravity or a single fixed asset pipeline. Activate only the skills needed for the current task, and mix procedural DSL skills (`sprite-design`, `procedural-sfx`, `procedural-music`) with generative media skills (`nano-banana`, `lyria`, `gemini-omni`) in pure or hybrid builds.

## Skill ecosystem and intent routing matrix

Each skill owns a distinct domain and works either standalone or as part of a full build:

| User Intent / Task | Target Skill | Role & Core Capabilities |
| :--- | :--- | :--- |
| **Game design and GDD creation** | `game-design` | **Game Designer**: Runs a focused one-decision-at-a-time interview across any 2D genre, locks in visual and audio pipeline choices, and writes `GDD.md`. |
| **Ebitengine architecture and WASM** | `ebitengineer` | **Engine Architect**: Scaffolds `internal/` packages, virtual resolution scaling, scene state machines, fixed-timestep updates, zero-allocation `Draw()` loops, Kage shaders, and `GOOS=js GOARCH=wasm` builds. |
| **Sprites, tilesets, and animation** | `sprite-design` | **2D Technical Artist**: Normalizes AI sprite grids into `.sprite`, `.png`, `.json`, and `.aseprite` at pixel-art or 2D HD resolutions, or compiles procedural `.sprite` assets for Ebitengine. |
| **Generative art and turnaround sheets** | `nano-banana` | **AI Visual Artist**: Generates character turnaround sheets, raw `4x4` chroma-key animation grids, `4:1` parallax layers, portraits, and card illustrations. |
| **Procedural SFX (`.sfx`)** | `procedural-sfx` | **SFX Designer**: Synthesizes and validates retro and arcade gameplay sound effects from plain-text `.sfx` scripts with zero external audio files. |
| **Procedural BGM (`.music`)** | `procedural-music` | **Procedural Composer**: Composes and validates looping multi-channel `.music` soundtracks using retro 16-bit synth or macOS real-instrument playback. |
| **Generative studio AI music** | `lyria` | **AI Music Composer**: Generates studio soundtracks, songs with lyrics, and image-inspired audio tracks. |
| **AI video cutscenes and editing** | `gemini-omni` | **AI Video Director**: Generates, edits, interpolates, extends, and upscales `3s` to `15s` animated cutscenes (`360p` to `4k`) with synchronized audio. |
| **Go verification and mutation testing** | `godoctor` | **Go Quality Gate**: Runs guarded edits, compiler and lint checks, test coverage queries, and mutation testing. |
| **Parallel multi-agent scaling** | `swarm-coding`, `parallel` | **Multi-Agent Coordinators**: Split large engine builds or asset batches across concurrent workers on disjoint packages or files. |

## Architecture and workflow composition

```mermaid
flowchart TD
    Design["1. game-design (GDD.md)"] --> Engine["2. ebitengineer (Scene FSM, Virtual Canvas, WASM)"]
    Design --> VisChoice{"Visual Pipeline"}
    Design --> AudChoice{"Audio and Video Pipeline"}

    VisChoice -->|"Path A: 2-Step AI (2D HD or Pixel)"| Nano["nano-banana (Turnaround Sheet -> 4x4 Chroma Grid)"]
    Nano --> SpriteNorm["sprite-design (normalize -> .sprite / .aseprite / .png + .json)"]
    VisChoice -->|"Path B: Pure-Code DSL"| SpriteDSL["sprite-design (.sprite SDF & Pixel DSL)"]
    Engine -->|"Particles, Text & Shaders"| EngineVFX["ebitengineer (GeoM, text/v2, Particle Pools, Kage)"]

    AudChoice -->|"Procedural SFX"| ProcSFX["procedural-sfx (.sfx DSL)"]
    AudChoice -->|"Procedural BGM"| ProcMus["procedural-music (.music DSL)"]
    AudChoice -->|"AI Studio BGM"| Lyria["lyria (AI Studio Music)"]
    AudChoice -->|"AI Video Cutscenes"| Omni["gemini-omni (AI Video Cutscenes)"]

    Engine --> QA["godoctor (Build, Lint, Coverage & Mutation Gate)"]
    SpriteNorm --> QA
    SpriteDSL --> QA
    ProcSFX --> QA
    ProcMus --> QA

    QA --> LocalTest["Localhost Playtest (60 FPS WASM)"]
    QA --> CloudDeploy["Cloud Run / Static Web Hosting (Parallel Optional)"]
    Swarm["swarm-coding / parallel (Optional Scaling)"] -.-> Engine
    Swarm -.-> CloudDeploy
```

## Asset pipeline decision rules

Follow the pipeline choice recorded in `GDD.md`, or help the user select the right mix before creating assets.

### Sprites, visuals, and engine VFX

Align on animation motion tags, camera projection (`2D side-profile`, `3/4 top-down`, `2:1 isometric`, or `front-facing ortho`), resolution (`256x256+` Native 2D HD vs. `32x32`/`64x64` pixel art), and production path first:

- **Path A: Two-step AI character sheet to sprite grid (`nano-banana` + `sprite-design`)**:
  - Best for expressive heroes, bosses, NPCs, creatures, and isometric units with 4 or more motion tags (`idle`, `walk`, `run`, `jump`, `fall`, `crouch`, `sleep`, `attack`, `hit`, `death`).
  - **Step 1**: Use `nano-banana` to create a character turnaround sheet matching the target camera projection and color palette.
  - **Step 2**: Pass that reference sheet to `nano-banana` to generate uniform `4x4` chroma-key animation grids, then run `sprite-design` to normalize frames, export game-ready sprite sheets and looping `.gif` previews, and wire frame playback.
  - **Fail fast on auth errors**: If media generation fails due to missing credentials, stop immediately and report the exact error instead of fabricating mock images or switching pipelines silently.
- **Path B: Pure-code procedural `.sprite` DSL (`sprite-design`)**:
  - Best for zero-asset builds, geometric enemies, vehicles, puzzle tokens, projectiles, pickups, props, and seamless tilesets.
  - Author declarative `.sprite` files, validate them with `sprite-design`, and load them directly in Ebitengine or export to `.aseprite` and `.png` + `.json`.
- **Backgrounds, portraits, and runtime VFX (`nano-banana` + `ebitengineer`)**:
  - Use `nano-banana` for title art, seamless `4:1` parallax layers, visual novel portraits, and deckbuilder card illustrations.
  - Use `ebitengineer` for particle pools, HUD typography, 2D transforms, procedural textures, and screen shaders.

### Audio, music, and video cutscenes

- **Choose `procedural-sfx`** for low-latency gameplay SFX cues (lasers, slashes, explosions, jumps, coins, UI ticks, engine loops) authored as `.sfx` scripts with zero external audio files.
- **Choose `procedural-music`** for original sample-exact looping `.music` soundtracks using retro 16-bit synth or macOS real-instrument playback.
- **Choose `lyria`** for studio AI music tracks, vocal songs, or image-to-music soundtracks from concept art or screenshots.
- **Choose `gemini-omni`** for animated `3s` to `15s` intro/outro cutscenes, animated title loops, first-and-last-frame transitions, or `4k` promotional videos with synchronized audio.
- **Choose a hybrid audio and cutscene pipeline** when combining `procedural-sfx` for zero-latency gameplay SFX with `procedural-music` for looping stage themes, `lyria` for orchestral or vocal boss/menu tracks, and `gemini-omni` for video cutscenes.

## End-to-end lifecycle, WebAssembly build, and deployment

Run phases sequentially from scratch or enter at any stage:

1. **Game design (`game-design`)**: Run focused discovery to lock mechanics, virtual resolution, controls, and pipeline choices into `GDD.md`.
2. **Engine scaffolding (`ebitengineer`)**: Scaffold `internal/` packages, virtual resolution scaling, scene FSM or overlay stack, fixed-timestep loop, and zero-allocation rendering.
3. **Visual assets (`nano-banana` + `sprite-design`)**: Confirm motion tags, projection, and resolution, then execute Path A (`nano-banana` -> `normalize`) or Path B (`.sprite` DSL) and verify looping `.gif` previews.
4. **Audio and cutscenes (`procedural-sfx`, `procedural-music`, `lyria`, `gemini-omni`)**: Synthesize `.sfx` cues, `.music` scores or `lyria` tracks, and optional `gemini-omni` cutscenes.
5. **Parallel scaling (optional: `swarm-coding`, `parallel`)**: Fan out independent packages or asset batches across workers with disjoint file ownership.
6. **Verification and deployment (`godoctor` + `ebitengineer`)**: Run `godoctor` build, lint, coverage, and mutation checks, compile `GOOS=js GOARCH=wasm`, test locally on `http://localhost:8080`, and optionally deploy containers to Cloud Run in parallel.

### WebAssembly build and Cloud Run deployment

Hand off WebAssembly compilation (`public/game.wasm` + `wasm_exec.js`), local HTTP serving, multi-stage Docker containerization, and Google Cloud Run deployment to `ebitengineer` (see `ebitengineer/references/server_architecture.md`).
