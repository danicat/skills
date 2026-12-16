# Mega CD Graphics ASIC, RF5C164 PCM, and CD-DA Audio Reference

The Mega CD adds three specialized media subsystems controlled exclusively by the Sub-CPU: a hardware affine-transform Graphics ASIC operating in 2M Word-RAM, an 8-channel Ricoh RF5C164 PCM sound chip with 64 KB of Wave RAM, and Red Book CD-DA audio playback with hardware fading via `_cdbios`.

---

## 1. Mega CD Graphics ASIC (Rotation and Scaling)

The Graphics ASIC renders arbitrary per-scanline affine transformations (rotation, scaling, shear, and perspective floor/sky effects) from a 2D tilemap ("stamp map") into a VDP-formatted 4bpp image buffer inside Word-RAM.

### Prerequisites
- Word-RAM must be in **2M mode** (`MODE = 0` in `$FF8002`) and owned by the **Sub-CPU** (`DMNA = 1, RET = 0`).
- All four ASIC data structures (stamp tiles, stamp map, trace vector table, and destination image buffer) must reside inside the 256 KB 2M Word-RAM (`$080000-$0BFFFF`).

### Graphics ASIC Registers (`$FF8058-$FF8066`)

All addresses written to ASIC base registers are **offsets within 2M Word-RAM** (`$080000` = offset `$00000`).

| Address | Name | Access | Bit Layout / Rules |
| :--- | :--- | :--- | :--- |
| `$FF8058` | Stamp Data Size | R/W (Word) | Bit 15: `GRON` (R, `1` = ASIC busy, `0` = complete). Bit 2: `SMS` (`0` = 256x256 map [1x1 screen], `1` = 4096x4096 map [16x16 screens]). Bit 1: `STS` (`0` = 16x16 dot stamps, `1` = 32x32 dot stamps). Bit 0: `RPT` (`1` = wrap/repeat map, `0` = out-of-bounds pixels return color `0`). |
| `$FF805A` | Stamp Map Base Address | R/W (Word) | Base address of stamp map in 2M Word-RAM. Alignment depends on `(SMS, STS)` (see table below). |
| `$FF805C` | Image Buffer V-Cell Size | R/W (Word) | Bits 4-0: `VCS4..VCS0` = `(height_in_8px_cells - 1)`, range `0-31` (1-32 cells). |
| `$FF805E` | Image Buffer Start Address | R/W (Word) | Bits 15-3: `A17..A5` (32-byte / 1-cell aligned). Bits 2-0 ignored (`0`). |
| `$FF8060` | Image Buffer Offset | R/W (Word) | Bits 5-3: `LN2..LN0` (starting scanline `0-7` inside first cell). Bits 2-0: `dot2..dot0` (starting pixel `0-7` inside first cell). |
| `$FF8062` | Image Buffer H-Dot Size | R/W (Word) | Bits 8-0: `HW8..HW0`, horizontal pixel width to render (`1-511` dots). |
| `$FF8064` | Image Buffer V-Dot Size | R/W (Word) | Bits 7-0: `VW7..VW0`, vertical scanlines to render (`1-255` dots). **Decremented to `0` during rendering; must be rewritten before every ASIC start.** |
| `$FF8066` | Trace Vector Base Address | W (Word) | Bits 15-1: `A17..A3` (8-byte aligned). **Writing this register immediately starts the ASIC operation.** |

### Stamp Map Alignment (`$FF805A`)

| `SMS` | `STS` | Map Dimensions | Stamps in Map | Map Size | Valid Address Bits in `$FF805A` | Alignment |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `0` | `0` | 256 x 256 dots | 16 x 16 | 512 B | Bits 15-7 (`A17..A9`) | 512 B |
| `0` | `1` | 256 x 256 dots | 8 x 8 | 128 B | Bits 15-5 (`A17..A7`) | 128 B |
| `1` | `0` | 4096 x 4096 dots | 256 x 256 | 128 KB | Bit 15 (`A17` only; set `A17 = 1` -> `$0A0000`) | 128 KB |
| `1` | `1` | 4096 x 4096 dots | 128 x 128 | 32 KB | Bits 15-13 (`A17..A15`) | 32 KB |

### Stamp Tiles and Stamp Map Entries
- **Stamp Generator Data**: Always starts at the base of 2M Word-RAM (`$080000`). **Stamp #0 is reserved as transparent/blank** (hardware does not fetch Stamp #0 tiles, so that memory can hold general RAM such as the trace table or small maps).
  - **16x16 stamp** (`STS = 0`): 128 bytes (4 VDP cells arranged in **column-major** order: top-left, bottom-left, top-right, bottom-right).
  - **32x32 stamp** (`STS = 1`): 512 bytes (16 VDP cells arranged in 4 columns of 4 cells).
- **Stamp Map Entry** (16-bit word per stamp):
  - Bit 15: `HFLP` (`1` = horizontal flip)
  - Bits 14-13: `RT1..RT0` (`00` = 0 deg, `01` = 90 deg, `10` = 180 deg, `11` = 270 deg clockwise)
  - Bits 12-11: `0`
  - Bits 10-0: `SNO10..SNO0` (stamp index; when `STS = 1` [32x32], `SNO1` and `SNO0` must be `0`)

### Trace Vector Table Format
The Trace Vector Table contains **4 words (8 bytes) per output scanline** (`Vdot` entries total):

| Word Offset | Field | Format | Range / Meaning |
| :--- | :--- | :--- | :--- |
| `+0` | `Xst` | Unsigned 13.3 fixed-point (`X12..X0`, `PX1..PX3`) | Starting X coordinate in stamp map (1/8 pixel precision) |
| `+2` | `Yst` | Unsigned 13.3 fixed-point (`Y12..Y0`, `PY1..PY3`) | Starting Y coordinate in stamp map (1/8 pixel precision) |
| `+4` | `dX` | Signed 5.11 fixed-point (sign, `dx3..dx0`, `dPx1..dPx11`) | Horizontal X step per rendered pixel (1/2048 pixel precision) |
| `+6` | `dY` | Signed 5.11 fixed-point (sign, `dy3..dy0`, `dPy1..dPy11`) | Horizontal Y step per rendered pixel (1/2048 pixel precision) |

For pure 2D rotation/scaling by angle `theta` and scale `s`, `dX = cos(theta)/s` and `dY = sin(theta)/s` are constant across lines, while `(Xst, Yst)` advances by `(-sin(theta)/s, cos(theta)/s)` per line. Varying `(dX, dY)` per scanline produces perspective ground planes.

### Image Buffer Output, Completion, and Timing Caveats
- **Column-major VDP cells**: The ASIC writes 4bpp pixels into the image buffer as vertical columns of `Vcell` 8x8 tiles (cell `0..Vcell-1` is column 0, cell `Vcell..2*Vcell-1` is column 1). Once finished, Sub-CPU sets `RET = 1` and Main-CPU DMAs the buffer directly to VDP VRAM.
- **Priority modes**: `PM1..PM0` in `$FF8002` apply to ASIC writes (`00` normal, `01` underwrite onto color `0`, `10` overwrite non-zero pixels), enabling multi-pass compositing in 2M Word-RAM.
- **Completion detection**: Poll `GRON` (bit 15 of `$FF8058`) until `0`, or enable **Sub-CPU Interrupt Level 1** (`IEN1 = 1` in `$FF8032`), which fires when the final pixel is written.
- **Timing formula** (`1 clock = 80 ns` @ 12.5 MHz):
  - Minimum clocks: `Vdot * (13 - 2 * (dot_offset & 3) + 9 * ((Hdot + dot_offset - 1) >> 2))` (roughly ~2.25 clocks per output pixel plus per-line setup).
  - Contention penalty: **+3 clocks** for every Sub-CPU or CDC DMA access to 2M Word-RAM while `GRON = 1`. Avoid accessing 2M Word-RAM from Sub-CPU during rendering.
  - Refresh overhead: `+3 * floor((min_clocks + contention_clocks) / 192)` clocks.
- **Offset caveat**: If `$FF8060` (line/dot offset) is non-zero and `Hdot > 8`, set `Vcell` (`$FF805C`) strictly larger than the rendered cell height so shifted rows do not wrap or clip.

### Color Numeric Operation Unit (1bpp-to-4bpp Font Expander)
Located adjacent to the ASIC at `$FF804C-$FF8056`, this combinational helper expands 1-bit monochrome font patterns into 4bpp VDP pixel data with zero CPU shifting:
- `$FF804C` (**Font Color**, R/W): Bits 7-4 = `SC13..SC10` (4-bit color index for `1` bits); Bits 3-0 = `SC03..SC00` (4-bit color index for `0` bits).
- `$FF804E` (**Font Bit**, R/W): 16-bit source bitmap (`SBF..SB0`, 16 pixels).
- `$FF8050-$FF8056` (**Font Data**, R/O, 4 words): Immediately returns the 16 expanded 4-bit pixels (4 pixels per word, MSB `SBF` in `$FF8050` bits 15-12 down to LSB `SB0` in `$FF8056` bits 3-0).

---

## 2. Ricoh RF5C164 8-Channel PCM Sound Chip

The RF5C164 is an 8-channel 8-bit PCM synthesizer clocked at **12.5 MHz** on the Sub-CPU bus, producing an internal mixing/sampling rate of **32,552 Hz** (`12,500,000 / 384`), summed across all 8 channels into a 16-bit stereo DAC with a saturating limiter (`$0000-$FFFF`).

### Sub-CPU Address Map (Odd Bytes Only)
The RF5C164 is wired to the lower 8 bits of the Sub-CPU data bus (`$FF0000-$FF3FFF`). Internal chip register `N` appears at Sub-CPU address `$FF0000 + (N * 2) + 1`. Even addresses are ignored.

| Sub-CPU Address | Chip Addr | Name | Access | Description |
| :--- | :--- | :--- | :--- | :--- |
| `$FF0001` | `$0000` | `ENV` | W (per-channel) | 8-bit channel volume/envelope multiplier (`$00` mute to `$FF` max). |
| `$FF0003` | `$0001` | `PAN` | W (per-channel) | Stereo pan: bits 7-4 = Right level (`0-15`), bits 3-0 = Left level (`0-15`). |
| `$FF0005` | `$0002` | `FDL` | W (per-channel) | Frequency step low byte (fractional bits `2^-4` down to `2^-11`). |
| `$FF0007` | `$0003` | `FDH` | W (per-channel) | Frequency step high byte (bits `2^4` down to `2^-3`). |
| `$FF0009` | `$0004` | `LSL` | W (per-channel) | Loop start address low byte (`A7..A0`). |
| `$FF000B` | `$0005` | `LSH` | W (per-channel) | Loop start address high byte (`A15..A8`). |
| `$FF000D` | `$0006` | `ST` | W (per-channel) | Sample start address high byte (`A15..A8`; low byte `A7..A0` is always `$00`, so samples start on 256-byte boundaries). |
| `$FF000F` | `$0007` | `CTRL` | W (global) | Bit 7: `ON/OFF` (`1` = sound enabled, `0` = sound suspended). Bit 6: `MOD` (`1` = bits 2-0 select channel `CB2..CB0` 0-7 for `$FF0001-$FF000D`; `0` = bits 3-0 select 4 KB Wave RAM bank `WB3..WB0` 0-15 for `$FF2001-$FF3FFF`). |
| `$FF0011` | `$0008` | `CHON` | W (global) | Per-channel On/Off (**active-low**): bit 0 = Ch 1 .. bit 7 = Ch 8. **`0` = channel playing, `1` = channel stopped** (resets channel address to `ST:$00`). Master `CTRL` bit 7 overrides `CHON`. |
| `$FF0021-$FF003F` | `$0010-$001F` | `ADDR` | R (odd bytes) | Current 16-bit Wave RAM playback pointer per channel (`$FF0021` Ch1 Low, `$FF0023` Ch1 High ... `$FF003D` Ch8 Low, `$FF003F` Ch8 High). |
| `$FF2001-$FF3FFF` | `$1000-$1FFF` | `WAVERAM` | R/W (odd bytes) | Active 4 KB bank (`WB3..WB0`) of the 64 KB Wave RAM (`$0000-$FFFF`). |

### Playback Rate (`FDH:FDL`) Formula
`FD` is an unsigned 16-bit fixed-point phase increment in **5.11 format** (5 integer bits, 11 fractional bits):

```text
FD = round((sample_rate_hz / 32552.083) * 2048)
FDH = (FD >> 8) & $FF
FDL = FD & $FF
```

For example, a 16,276 Hz sample uses `FD = $0400` (`FDH = $04, FDL = $00`, advancing 0.5 bytes per 32.552 kHz tick); a 32,552 Hz sample uses `FD = $0800` (`FDH = $08, FDL = $00`, 1.0 byte per tick).

### Wave Data Format and the `$FF` Loop-Stop Caveat
- **Sign-magnitude encoding**: The RF5C164 does **not** use two's complement or unsigned PCM. Bit 7 is the sign bit (`1` = positive, `0` = negative) and bits 6-0 are the 7-bit magnitude (`0-127`). Silence is `$00` (or `$80`).
- **`$FF` loop-stop marker**: The byte value **`$FF` is reserved as an unconditional loop trigger**. Whenever a channel reads `$FF` from Wave RAM, the hardware immediately reloads that channel's address pointer from `LSH:LSL` and continues playing.
  - **Never allow `$FF` inside audio waveform data**: Clamp positive peak samples to `$FE` during asset conversion; an accidental `$FF` mid-sample causes premature looping or glitches.
  - **Stopping one-shot samples**: The chip does not auto-mute on `$FF`. To play a one-shot SFX without looping back to the attack, place a small block of silent `$00` bytes ending in `$FF` in Wave RAM and point `LSH:LSL` to that silent loop (or poll `$FF0021-$FF003F` and set the channel's `CHON` bit to `1`).

### RF5C164 Access and Timing Caveats
Violating RF5C164 bus timing drops writes silently on real hardware (many emulators are more forgiving):

| Operation | While Sounding (`CTRL` bit 7 = `1`) | While Suspended (`CTRL` bit 7 = `0`) |
| :--- | :--- | :--- |
| **Read Wave RAM** (`$FF2001-$FF3FFF`) | **Impossible** (returns invalid data) | Allowed |
| **Write Wave RAM** (`$FF2001-$FF3FFF`) | Minimum **16 source clocks** between writes (or use CDC DMA `DD = 100`) | Allowed (no extra wait) |
| **Read Internal Regs** (`$FF0001-$FF0011`) | **Impossible** | **Impossible** |
| **Write Internal Regs** (`$FF0001-$FF0011`) | Minimum **384 source clocks** (~30.72 us) between writes to `$FF0011` / channel params | Minimum **48 source clocks** between writes |
| **Read Current Addr** (`$FF0021-$FF003F`) | Wait at least **5 cycles** after any Wave RAM access | Wait at least **5 cycles** after any Wave RAM access |

To upload large samples cleanly without clicking or dropped bytes, either suspend the chip (`CTRL` bit 7 = `0`) during initial load, stream via CDC DMA (`DD = 100`) into the selected 4 KB bank, or pad Sub-CPU byte loops with wait instructions when writing Wave RAM while sounding.

---

## 3. CD-DA Red Book Audio and Fader via `_cdbios`

CD-DA audio streams 16-bit 44.1 kHz stereo Red Book audio directly from CD Tracks 02-99 (each audio track must be at least 4 seconds long) through the Mega CD's hardware fader and stereo mixer, consuming zero CPU or RAM bandwidth during playback.

### `_cdbios` CD-DA Playback Functions
All calls pass the function ID in `d0.w`, optional parameter table pointer in `a0.l`, and invoke `jsr _cdbios` (`d0/d1/a0/a1` clobbered).

| Function | Parameters (`a0.l` table) | Behavior |
| :--- | :--- | :--- |
| `MSCSTOP` | None | Stops CD-DA playback. |
| `MSCPLAY` | `TNO.w` (track number, e.g. `$0002`) | Plays from `TNO` continuously through subsequent tracks. |
| `MSCPLAY1` | `TNO.w` | Plays `TNO` once, then stops. |
| `MSCPLAYR` | `TNO.w` | Repeats `TNO` indefinitely. |
| `MSCPLAYT` | `time.l` (`mm:ss:ff:00` BCD) | Starts playback at exact absolute disc time. |
| `MSCSEEK` | `TNO.w` | Seeks to start of `TNO` and pauses (ready for instant playback via `MSCPAUSEOFF`). |
| `MSCSEEK1` | `TNO.w` | Seeks to start of `TNO`, configured for single-track play. |
| `MSCSEEKT` | `time.l` (`mm:ss:ff:00` BCD) | Seeks to exact absolute time and pauses. |
| `MSCPAUSEON` | None | Pauses CD-DA playback. |
| `MSCPAUSEOFF` | None | Resumes paused CD-DA playback. |
| `MSCSCANFF` / `MSCSCANFR` | None | Fast-forward / fast-reverse audio scan. |
| `MSCSCANOFF` | None | Cancels scan and resumes normal playback. |
| `CDBPAUSE` | `d1.w` = timeout | Sets delay before pause mode drops into standby. |

### `_cdbios` Hardware Fader Functions

| Function | Inputs (`d1`) | Behavior & Caveats |
| :--- | :--- | :--- |
| `FDRSET` | `d1.w`: `$0000` (mute) to `$0400` (full); set bit 15 (`$8000-$8400`) to set **master volume** | Sets CD-DA volume directly. Current volume is clamped to master volume. Takes **0-13 ms** to start changing and **0-23 ms** to reach target (prevents audio pops). |
| `FDRCHG` | `d1.l`: High word = target volume (`$0000-$0400`); Low word = step per 13.3 ms (`$0001` slow .. `$0200` fast, `$0400` instant) | Smoothly ramps CD-DA volume from current level to target level over time using the BIOS Level 2 / CDD tick. |

### CD-DA Practical Caveats
1. **Mutual exclusion with data reads**: The CD drive has a single laser head. You cannot stream Mode 1 data (`ROMREAD*`) while playing CD-DA tracks. Fade out or stop music (`FDRCHG`/`MSCSTOP`) before loading data, or preload level assets into PRG-RAM / Word-RAM / PCM RAM before starting the CD-DA track.
2. **Never write `$FF8034` directly**: The hardware CD Fader register is managed by CD-BIOS; direct writes conflict with BIOS fade state. Always use `FDRSET` and `FDRCHG`.
3. **Check `CDBCHK` between commands**: CDD commands are processed asynchronously at ~75 Hz. Poll `CDBCHK` (`cc` = accepted) before issuing another `_cdbios` drive command so earlier requests are not dropped.
4. **Track pre-seek for instant music start**: Use `MSCSEEK` during a loading screen or fade-out, then call `MSCPAUSEOFF` on gameplay start to hide the 0.8-1.5 s CD seek latency.
