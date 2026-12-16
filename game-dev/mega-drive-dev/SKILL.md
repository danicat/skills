---
name: mega-drive-dev
description: >
  Hardware-accurate programming reference for the Sega Mega Drive (Genesis) and
  Mega CD (Sega CD). Covers 68000/Z80 memory maps, VDP registers, DMA budgets,
  YM2612/PSG audio, Mega CD Gate Array, Word-RAM, Graphics ASIC, PCM, CD-BIOS,
  hardware caveats, and undocumented features like Direct Color DMA. Use when
  building, debugging, or optimizing Mega Drive or Mega CD games, demos, audio
  drivers, or emulators.
license: Apache-2.0
metadata:
  category: game-dev
  tags: "sega-genesis, mega-cd, 68000, vdp, ym2612, retro-dev"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.1.0"
  catalog: https://skills.danicat.dev
---

# Sega Mega Drive and Mega CD development guide

Hardware-accurate guide for programming the Sega Mega Drive (Genesis) and Mega CD (Sega CD) in 68000/Z80 assembly or C (such as SGDK). Design for real silicon first: unmapped reads hang the 68000 permanently, DMA transfers wrap at 128 KB boundaries, and Model 1 vs. Model 2 hardware differs on TMSS, audio chips, and BIOS timing.

---

## 1. Hardware budgets at a glance

| Subsystem | Mega Drive (Base) | Mega CD (Add-On) |
| :--- | :--- | :--- |
| **CPUs** | Main 68000 @ 7.67 MHz (NTSC) / 7.60 MHz (PAL); Z80 @ 3.58 / 3.55 MHz | Adds Sub-68000 @ 12.5 MHz over the expansion bus |
| **RAM** | 64 KB Work RAM, 8 KB Z80 RAM | Adds 128 KB Boot ROM, 512 KB PRG-RAM, 256 KB Word-RAM (2M or 1M/1M) |
| **ROM / Media** | 4 MB Cartridge ROM (up to 32 MB via SSF2), odd-byte SRAM (8-32 KB) | 1x CD-ROM (150 KB/s, 75 sectors/s), 8 KB Internal Backup RAM (up to 1 MB cart) |
| **Video (VDP)** | 64 KB VRAM, 128 B CRAM (64/512 colors), 80 B VSRAM; H40 `320x224` (NTSC) / `320x240` (PAL) | Adds Graphics ASIC (affine rotation/scaling in 2M Word-RAM) and 1bpp-to-4bpp Font Expander |
| **Sprites** | H40: 80/frame, 20/line, 320 dots/line; H32: 64/frame, 16/line, 256 dots/line | Same VDP limits; 1M/1M Word-RAM adds hardware bitmap-to-cell swizzle |
| **VBlank DMA** | NTSC H40: 7,380 B/frame (~6.5-7.0 KB safe); PAL V28 H40: 17,835 B/frame | Same VDP DMA (with 1-word delay when DMAing from Word-RAM) |
| **Audio** | YM2612 (6-ch 4-op FM, Ch6 8-bit DAC) + SN76489 PSG (3 square + 1 noise) | Adds Ricoh RF5C164 (8-ch 8-bit PCM @ 32.55 kHz, 64 KB Wave RAM) + CD-DA |

---

## 2. Boot and bring-up checklists

### Mega Drive cartridge boot sequence
Run these steps in order after reset so your ROM boots cleanly on Model 1, Model 2, and soft resets:

- [ ] **Header and vectors (`$000000-$0001FF`)**: Place initial SSP/PC at `$000000`, ExtInt/HInt/VInt vectors at `$68`/`$70`/`$78`, and `'SEGA MEGA DRIVE '` or `'SEGA GENESIS    '` at `$0100`.
- [ ] **Unlock TMSS before touching the VDP**: Read `$A10001` bits 3-0; if non-zero, write `'SEGA'` (`$53454741`) to `$A14000`. Skip on Rev 0 (unmapped).
- [ ] **Drain active VDP DMA**: Soft reset does not reset the VDP. Read `$C00004` to clear the command latch and poll bit 1 (`DMA`) until `0`.
- [ ] **Initialize VDP registers (`$80-$97`)**: Keep display off (`Reg #1` bit 6 = `0`), select Mode 5 (`Reg #1` bit 2 = `1`), set table bases, clear VRAM/CRAM/VSRAM, then enable `VInt`.
- [ ] **Initialize Z80 and silence PSG**: Assert `BUSREQ` (`$A11100`), release `RESET` (`$A11200`), wait for bus grant, load the Z80 driver into `$A00000-$A01FFF` using **byte writes only**, pulse `RESET` for >= 26 us, then release `BUSREQ` and `RESET`. Mute PSG by writing `$9F, $BF, $DF, $FF` to `$C00011` (or `$7F11` from Z80).
- [ ] **Initialize controllers**: Write `$40` to `CTRL1`/`CTRL2` (`$A10009`/`$A1000B`) and `DATA1`/`DATA2` (`$A10003`/`$A10005`) so `TH` idles high.

### Mega CD disc boot sequence (Track 01)
Track 01 uses Yellow Book Mode 1 (2,048 bytes/sector); Tracks 02-99 carry Red Book CD-DA audio (minimum 4 seconds per track):

- [ ] **Sector 0 (`$000-$1FF`)**: Set System ID (`"SEGADISCSYSTEM  "`), Disc ID, and offsets/sizes for the Initial Program (IP) and System Program (SP).
- [ ] **IP (`$200-$7FF`) and SP (Sectors 1-15)**: Include the region-specific Sega security block in IP. The Boot ROM loads IP into Main Work RAM (`$FF0000`) and SP into Sub PRG-RAM (`$006000`), then enters IP and SP (`_usercall0`).
- [ ] **Drive Sub-CPU Level 2 IRQ**: Main-CPU asserts `IFL2` (`$A12000`) during Main VInt so CD-BIOS ticks at 50/60 Hz. Pass commands via the Gate Array comm registers and bulk data via Word-RAM.

---

## 3. Critical hardware caveats

These invariants pass in permissive emulators but hang, corrupt memory, or break across real console revisions:

1. **Unmapped 68000 accesses hang forever**: Real consoles withhold `DTACK` on unmapped addresses. Never touch `$A14000` on Rev 0, never read `$C00000` in write mode, and never run `CLR`/`BSET`/`BCLR` on `$C00000`, `$A12000`, or `$FF8006`.
2. **VDP port and DMA hazards**:
   - Use word or long-word writes on `$C00000`/`$C00004` (never byte writes).
   - 68K-to-VDP DMA wraps at **128 KB (`$20000`)** boundaries (bits A17-A23 never carry). Split crossing transfers and trigger ROM-sourced DMAs from Work RAM.
   - VRAM Fill and Copy do **not** halt the 68000; poll `$C00004` bit 1 (`DMA`) before the next VDP access.
3. **Z80 bus contention**:
   - Access `$A00000-$A01FFF` and `$A04000-$A04003` with `move.b` only.
   - Hold Z80 `BUSREQ` before reading `$A100xx` controllers or running 68K-to-VDP DMA if the Z80 reads cartridge ROM (prevents bus truncation and DAC jitter). Mask 68K interrupts (`SR = $2700`) while holding `BUSREQ` in main code so VInt cannot release it early.
   - Use memory-mapped `$7F11` (Z80) or `$C00011` (68K) for PSG, never Z80 `OUT ($7F)`.
4. **YM2612 busy flag and latch order**: Always poll busy exclusively from `$4000` (`$A04000`) because `$4001-$4003` behave differently on discrete YM2612 (Model 1 VA0-VA6) vs. integrated YM3438 (Model 1 VA7 / Model 2). Write frequency high byte (`$A4+`) before low byte (`$A0+`).
5. **Mega CD Word-RAM traps**:
   - In 2M mode, Sub-CPU access to `$080000-$0BFFFF` while `RET = 1` (Main owns Word-RAM) hangs the Sub-CPU permanently.
   - Direct VDP DMA from Word-RAM has a **1-word delay** (first word is garbage). Start DMA at `source + 2` and write the first word manually afterward.
6. **RF5C164 PCM traps**: Wave data is sign-magnitude and `$FF` is the unconditional hardware loop marker. Clamp positive peaks to `$FE`, obey sounding write wait states, and never read Wave RAM while `CTRL` bit 7 = `1`.
7. **Mega CD BIOS discipline**: Always call `CDCACK` after every sector transfer, never touch CDD/Fader registers (`$FF8034-$FF804A`) directly when using `_cdbios`, never mask Sub-CPU Level 4+ interrupts for milliseconds, and stop CD-DA playback before reading Mode 1 data.

---

## 4. Undocumented features and advanced techniques

The Mega Drive and Mega CD expose several undocumented behaviors used by advanced games and demos (full setup sequences and errata live in [`references/undocumented-and-quirks.md`](references/undocumented-and-quirks.md)):

- **Direct Color DMA**: Disable display (`Reg #1` bit 6 = `0`) and stream 68K-to-CRAM DMA to color 0 (`Reg #7 = 0`, `Reg #15 = 0`) to paint 512-color 2x1 pixel bitmaps (~160 px/line in H40, with DRAM refresh gaps and 100% 68K stall).
- **VDP Debug / Test Registers (`$C00018`, `$C0001C`/`$C0001E`)**: Force or hide individual layers (including the bitwise Layer-AND glitch), disable sprite pipeline phases, override PSG volume, or overclock the Z80 (`MCLK / 7`).
- **CRAM Dots**: Single-port CRAM writes during active display paint 1-2 pixel dots directly on screen; avoid via VBlank/HBlank timing or exploit for copper-bar effects.
- **Sprite Masking (`X = 0`) and SAT Cache**: An `X = 0` sprite masks lower-priority sprites on its scanlines only after a non-zero `X` sprite appears on the same line. Never modify the SAT via DMA Fill or Copy because the VDP caches Y/size/link only on direct CPU or 68K-to-VRAM DMA writes.
- **Shadow/Highlight Operators**: With `Reg #12` bit 3 = `1`, sprite palette 3 indices `$3E` (highlight) and `$3F` (shadow) act as transparent lighting layers, while `$0E`/`$1E`/`$2E` sprites resist shadowing.
- **SSG-EG (`$90-$9E`) and 68000 `TAS` Bug**: YM2612/YM3438 support hardware-looped SSG-EG envelopes (set `AR = $1F`), and the Mega Drive bus arbiter ignores the write-back cycle of 68000 `TAS` on Work RAM.

---

## 5. Reference index

Read the matching reference file on demand for complete memory maps, register bitfields, assembly sequences, and silicon errata:

| Topic | Reference File | Read When |
| :--- | :--- | :--- |
| **Mega Drive CPU, Memory & I/O** | [`references/md-architecture-and-memory.md`](references/md-architecture-and-memory.md) | Configuring the 68000 memory map, ROM header, TMSS, SRAM/SSF2 banking, Z80 `BUSREQ`/`RESET`, 3/6-button controller polling, or interrupts. |
| **Mega Drive VDP & DMA** | [`references/md-vdp-and-dma.md`](references/md-vdp-and-dma.md) | Programming VDP ports, all 24 registers (`$80-$97`), VRAM/CRAM/VSRAM layouts, planes/scrolling, sprites, Shadow/Highlight, Interlace 2, FIFO, or DMA budgets. |
| **Mega Drive Audio (YM2612 & PSG)** | [`references/md-audio.md`](references/md-audio.md) | Writing a Z80 sound driver, programming YM2612 FM operators/algorithms/timers/Ch6 DAC, driving the PSG, or handling DMA DAC jitter and YM2612 vs. YM3438 quirks. |
| **Mega CD Architecture & BIOS** | [`references/mcd-architecture-and-bios.md`](references/mcd-architecture-and-bios.md) | Coordinating Main/Sub 68000 CPUs, Gate Array registers, PRG-RAM banking, Word-RAM 2M vs. 1M/1M handshaking, CDC DMA, `_cdbios`/`_cdboot`/`_buram`, or Track 01 layout. |
| **Mega CD Graphics ASIC & PCM** | [`references/mcd-graphics-and-audio.md`](references/mcd-graphics-and-audio.md) | Using the 2M Word-RAM rotation/scaling ASIC, Font Expander, Ricoh RF5C164 8-channel PCM chip, or Red Book CD-DA playback and fader calls. |
| **Undocumented Features & Quirks** | [`references/undocumented-and-quirks.md`](references/undocumented-and-quirks.md) | Implementing Direct Color DMA, VDP debug registers, CRAM dots, sprite masking, SAT cache rules, SSG-EG, 128 KB VRAM mode, or diagnosing hardware errata. |


