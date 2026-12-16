---
name: procedural-sfx
description: >
  Synthesize and validate retro and arcade game sound effects from plain-text
  .sfx scripts for Ebitengine with zero external audio files. Activate when
  creating or tuning game SFX.
license: Apache-2.0
metadata:
  category: game-dev
  tags: "sfx, audio, dsp, synthesis, chiptune, ebitengine"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.4.0"
  catalog: https://skills.danicat.dev
---

# Procedural sound effects: SFX DSL and synthesis engine

`procedural-sfx` compiles plain-text `.sfx` scripts directly into `44.1 kHz`, 16-bit signed little-endian stereo PCM buffers (`[]byte`) in memory with zero external audio files.

- **Complete `.sfx` DSL grammar and 18-preset reference**: [`references/sfx_dsl.md`](references/sfx_dsl.md)

---

## Companion skills

- **`procedural-music`**: Companion skill for multi-track background music (`.music`). Both synthesize 4-byte aligned `44.1 kHz` stereo PCM, while keeping SFX (`18` presets, SVF sweeps, LFSR noise, pitch curves) separate from multi-bar musical scores.
- **`lyria`**: Pair `procedural-sfx` for fast, predictable gameplay cues (lasers, hits, jumps, UI ticks) with `lyria` when a game calls for AI-generated ambient stems or soundtracks.
- **`game-design` and `vibe-game-developer`**: Map each player verb, hitstop, screen shake, and UI state transition to a distinct sound silhouette so actions feel physical without cluttering the mix.
- **`ebitengineer`**: Pre-compile `.sfx` scripts once at boot, mask buffer lengths and seek offsets with `&^ 3`, share a single `audio.Context`, and enforce per-cue cooldowns inside `Update()`.

---

## Available scripts and curated SFX library

Run CLI commands from the skill root (`go run ./scripts <command> ...`):

- **CLI commands (`scripts/play.go`)**: `validate`, `play`, `demo`, `presets`, `presets-json`, `export`, and `synth-json`.
- **18 curated `.sfx` cues in `scripts/`**:
  - Weapons and impacts: `laser_arcade.sfx`, `plasma_gun.sfx`, `explosion_arcade.sfx`, `explosion_deep.sfx`, `sword_clash.sfx`, `shield_deflect.sfx`, `hit_punch.sfx`, `hit_damage.sfx`.
  - Movement and pickups: `jump_arcade.sfx`, `jump_spring.sfx`, `coin_pickup.sfx`, `gem_shimmer.sfx`, `powerup_fanfare.sfx`, `footstep_stone.sfx`, `engine_thruster.sfx`.
  - UI cues: `ui_select.sfx`, `ui_confirm.sfx`, `ui_error.sfx`.

```bash
# Validate .sfx files against production thresholds
go run ./scripts validate scripts/*.sfx

# Play an .sfx file (add -loop for continuous cues) or play the showcase demo
go run ./scripts play scripts/laser_arcade.sfx
go run ./scripts play -loop scripts/engine_thruster.sfx
go run ./scripts demo

# List all 18 archetype presets (table or JSON) and inspect a single cue as JSON
go run ./scripts presets
go run ./scripts presets-json
go run ./scripts synth-json -out laser.wav scripts/laser_arcade.sfx

# Export a compiled .sfx cue to a 44.1 kHz 16-bit stereo WAV file
go run ./scripts export scripts/laser_arcade.sfx laser.wav
```

---

## Quick-start `.sfx` DSL syntax

Layer synchronized `track` stems starting at `t = 0`, chain inline `seq` events, or trigger single-line `step` cues. See [`references/sfx_dsl.md`](references/sfx_dsl.md) for all attributes and the 18 built-in `preset=` table.

```text
title "Deep Cinematic Explosion"
type sfx

inst transient wave=noise noise_filter=0.90 vol=0.32 adsr=0.001,0.04,0.00,0.04 hpf=800
inst rumble    preset=explosion_deep vol=0.40 adsr=0.005,0.25,0.25,0.55

track punch transient: transient:80ms R:720ms
track boom  rumble:    120Hz->20Hz:800ms
```

- Single-channel sequences: `seq: laser(950Hz->120Hz):150ms R:100ms | coin(B5):70ms coin(E6):220ms`
- One-line cues: `step preset=arcade_laser dur=140ms`
- Built-in presets (`preset=`): `arcade_laser`, `plasma_gun`, `explosion_arcade`, `explosion_deep`, `coin_pickup`, `gem_shimmer`, `jump_arcade`, `jump_spring`, `sword_clash`, `shield_deflect`, `hit_punch`, `hit_damage`, `powerup_fanfare`, `ui_select`, `ui_confirm`, `ui_error`, `footstep_stone`, `engine_thruster`.

---

## Acoustic envelope and multi-layer sound design

Convincing impacts model three distinct physical stages:

```text
Amplitude
  1.0 |    /\   <-- 1. Transient (1 to 15 ms: sharp high-frequency snap)
      |   /  \
  0.5 |  /    \______  <-- 2. Body (15 to 150 ms: pitch sweep & fundamental weight)
      | /            \________
  0.0 +-----------------------\--> Time (ms)
                               \-- 3. Tail (150 to 600 ms: filtered decay & ring)
```

1. **Transient (`1ms` to `15ms`)**: Initial crack or spark using fast attack (`0.001` to `0.004` sec) and high-passed noise (`hpf=800` to `2200`) or bright FM modulation so cues cut through background music.
2. **Body (`15ms` to `150ms`)**: Core pitch drop carrying mass (`curve=hyper` for impacts, `curve=exp` for lasers and jumps).
3. **Tail (`150ms` to `600ms`)**: Room decay (`lpf=1200->150`, `mod_index=5.5->0.2`) settling cleanly to silence.

---

## Production validation (`ValidateProductionSFX`)

Run `go run ./scripts validate scripts/*.sfx` before shipping to verify duration, loudness, peak headroom, DC offset, and click-free boundaries on every cue.

---

## Zero-allocation Ebitengine integration

Pre-compile `.sfx` scripts into **4-byte aligned** `[]byte` buffers (`len(pcm) &^ 3`) at startup so `Update()` and `Draw()` never allocate or synthesize mid-frame. Enforce a per-cue cooldown (`30ms` to `60ms`) and fail fast on unknown cue names:

```go
type SoundManager struct {
	audioCtx *audio.Context
	sounds   map[string][]byte
	lastPlay map[string]time.Time
}

func AlignPCM(pcm []byte) []byte {
	return pcm[:len(pcm)&^3]
}

func NewSoundManager(audioCtx *audio.Context) (*SoundManager, error) {
	if audioCtx == nil {
		return nil, fmt.Errorf("sfx: nil audio.Context")
	}
	const laserDSL = `
title "Arcade Pulse Laser"
type sfx
inst laser preset=arcade_laser duty=0.50->0.125 vol=0.32
track main laser: 950Hz->110Hz:140ms
`
	laserPCM, err := CompileDSL(laserDSL)
	if err != nil {
		return nil, fmt.Errorf("compile laser SFX: %w", err)
	}
	if rep, err := ValidateProductionSFX(laserPCM); err != nil || !rep.Passed {
		return nil, fmt.Errorf("validate laser SFX: %w", err)
	}
	return &SoundManager{
		audioCtx: audioCtx,
		sounds:   map[string][]byte{"laser": AlignPCM(laserPCM)},
		lastPlay: make(map[string]time.Time, 8),
	}, nil
}

func (sm *SoundManager) PlaySFX(name string, cooldown time.Duration) error {
	pcm, ok := sm.sounds[name]
	if !ok {
		return fmt.Errorf("sfx: unknown cue %q", name)
	}
	if len(pcm) < 4 {
		return fmt.Errorf("sfx: cue %q has empty aligned buffer", name)
	}
	now := time.Now()
	if last, exists := sm.lastPlay[name]; exists && now.Sub(last) < cooldown {
		return nil
	}
	sm.lastPlay[name] = now
	player := sm.audioCtx.NewPlayerFromBytes(pcm[:len(pcm)&^3])
	player.Play()
	return nil
}
```
