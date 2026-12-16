# Mega Drive and Mega CD Undocumented Features, Hardware Quirks, and Errata

This reference documents undocumented registers, hardware-bypassing tricks, silicon errata, and revision-specific quirks for the Sega Mega Drive (Genesis) and Mega CD (Sega CD). Every section explains how the hardware behaves, how to trigger or work around it, and what breaks on real consoles or inaccurate emulators.

---

## 1. Direct Color DMA (512-Color Bitmap Mode)

Direct Color DMA (also called CRAM bitmap or Fantom bitmap) bypasses the VDP tile and 64-color palette limits to stream arbitrary 9-bit RGB pixels directly to the screen.

### How It Works
- When active display is disabled (VDP Register `$01` bit 6 = `0`), the VDP outputs the current background color (CRAM entry selected by Register `$07`) on every pixel.
- If the 68000 runs a continuous 68K-to-CRAM DMA targeting that background color entry (usually CRAM index `0`, with auto-increment Register `$0F = 0`) while display is disabled, every DMA write updates the displayed color on the fly.
- Because the VDP external access slots occur once every 2 pixels during active scan, each 16-bit CRAM word paints a 2x1 horizontal pixel block.

### Timing, Refresh, and Resolution Trade-Offs
- **Effective horizontal resolution**: In H40 mode (320 normal pixels), continuous DMA yields about 160 active bitmap pixels per line (up to ~198 pixels if you include horizontal overscan borders).
- **DRAM refresh slots**: Even with display disabled, the VDP still reserves internal VRAM refresh slots roughly every 64 normal pixels (5 times per H40 scanline). During a refresh slot, no CRAM write occurs, so the previous color stretches to 4 pixels wide. Artwork and line layouts must compensate for these fixed refresh gaps.
- **100% 68000 bus lock**: 68K-to-VDP DMA halts the 68000 for the entire transfer. You get zero CPU time during the streamed scanlines; all game logic, audio updates, and DMA setup must happen in VBlank or unstreamed border lines.
- **128 KB source wrap**: A single DMA transfer cannot cross a 128 KB (`$20000`) boundary in 68000 memory (see Section 6). Align bitmap frames inside 128 KB banks or split the transfer across VBlank/HBlank.
- **Sync precision**: A 1-cycle drift shifts the image horizontally or tears the scanline. Lock the 68000 to the raster using HInt or HV counter polling (`$C00008`) plus cycle-counted NOP/delay loops before triggering the DMA.

### Practical Setup Sequence
1. Set VDP Register `$07 = $00` (background color = CRAM index 0) and Register `$0F = $00` (auto-increment = 0 so every word hits CRAM index 0).
2. Disable display (Register `$01` bit 6 = `0`) and enable DMA (Register `$01` bit 4 = `1`).
3. Wait for the target scanline and align to the exact horizontal start cycle using the HV counter (`$C00008`) and fixed-cycle padding.
4. Write the DMA length (Registers `$13`, `$14`), 68K source address (Registers `$15`, `$16`, `$17` with bit 7 = `0`), and issue the CRAM DMA command to `$C00004`.
5. Re-enable display or reset Register `$0F = $02` in VBlank if mixing with normal tile graphics.

---

## 2. VDP Debug / Test Registers (`$C00018`, `$C0001C`, `$C0001E`)

The VDP exposes factory-test debug registers that are omitted from Sega's official manuals.

### Access Mechanism
- **Register Select (`$C00018` / `$C0001A`)**: Write the debug register index into bits 11-8 (`index << 8`). Registers `0` through `7` are writable; register `15` is readable.
- **Data Port (`$C0001C` / `$C0001E`)**: Word writes update the selected debug register. `$C0001E` mirrors `$C0001C`.

### Debug Register 0 Bitfields
| Bits | Function | Details |
| :--- | :--- | :--- |
| **14-12** | Sprite phase disable | Disables individual internal sprite pipeline phases (Y evaluation, link/tile fetch, line-buffer render). Toggling mid-frame hides sprites, repeats a single sprite row down the screen, or corrupts the line buffer. |
| **11-9** | PSG override | Bit 9 = `1` overrides normal SN76489 mixing and replaces all PSG channels with the volume of the single channel selected by bits 11-10. Used in demos for loud PCM tricks. |
| **8-7** | Layer force | `00` = normal, `01` = force Sprites, `10` = force Plane A, `11` = force Plane B. |
| **6** | Layer hide | `0` = normal rendering, `1` = hide all standard layers (use with bits 8-7 to isolate a single layer). |
| **5-2** | Memory/plane test | Alters internal row/column addressing and plane fetch multiplexing. Can expose raw 32-bit fetch buffers or break plane masking. |

**The Layer-AND Glitch**: Leaving bit 6 = `0` while forcing a layer in bits 8-7 drives both the normal output and the forced layer onto the internal pixel bus at once. Bus contention performs a bitwise AND of the two pixel indices, which demos (such as *Overdrive 2*) use for hardware masking and extra-color effects.

### Debug Register 1 Bitfields
- **Bit 0 (ZCLK)**: Switches the Z80 and PSG clock from normal `MCLK / 15` (~3.58 MHz NTSC) to `MCLK / 7` (~7.67 MHz NTSC), overclocking the Z80 to 68000 speed.
- **Bit 1 (EDCLK)**: Alters external dot-clock pin behavior.

### Hazards
- **Unlatched writes**: `$C0001C` does not latch cleanly like standard VDP ports and can sample stale bus data, causing spurious bit flips.
- **Memory corruption**: Driving test bits can issue malformed DRAM refresh or address pulses, corrupting VRAM or CRAM.
- **Silicon variance**: Behavior differs sharply across VDP revisions. Early discrete Hitachi `315-5313` chips are less stable under layer-forcing and memory-test bits than later integrated ASIC VDPs. Never ship debug-register tricks without testing across Model 1 and Model 2 hardware.

---

## 3. CRAM Dots

Writing to CRAM while active display is enabled produces visible colored dots on screen.

### Cause
CRAM is single-ported. When the 68000 (or DMA) writes a color word to CRAM during an active scanline, the VDP places the written color value directly onto the pixel output bus for that access slot instead of the pixel's palette lookup. Each write draws a 1-to-2-pixel dot of the newly written color at the current raster position.

### How to Avoid Them
- Perform full palette updates and fades strictly inside **VBlank**.
- For mid-frame palette swaps (such as underwater palettes), time writes inside **HBlank**. Because 68000 interrupt latency (44+ cycles) plus register saves often pushes an HInt handler past HBlank start, either:
  - Trigger the HInt one scanline early and busy-wait on the HV counter (`$C00008`) until HBlank begins, or
  - Use a short 68K-to-CRAM DMA (which transfers faster than CPU `move.w` loops) strictly within the HBlank window, or
  - Mask the scanline with a water-surface sprite or blank border.

### How Demos Exploit Them
- Demos intentionally write CRAM mid-line to draw extra-color "copper bars" or sparkling effects without spending tiles or sprites.
- Direct Color DMA (Section 1) is the extreme form of CRAM dots: disabling display turns the entire screen into a continuous stream of CRAM-dot updates.

---

## 4. Sprite Hardware Tricks and Quirks

### Sprite Masking (`X = 0` Rule)
The VDP stops rendering further sprites on a scanline when it encounters a sprite with `X = 0`, subject to a strict condition:
- **The "non-zero X then X = 0" rule**: A sprite with `X = 0` only masks lower-priority sprites on a scanline if **at least one sprite with `X != 0` was already parsed on that same scanline** earlier in the link list.
- If an `X = 0` sprite is the *first* sprite evaluated on a scanline, masking does **not** activate (place a dummy `X = 1` sprite at the same Y ahead of it, or pair two sprites where the first has `X != 0` and the second has `X = 0`).
- **Carryover edge case**: If the *previous* scanline hit the per-line sprite overflow limit (20 sprites in H40, 16 in H32), the internal masking flag can carry into the next scanline so that even a first-slot `X = 0` sprite triggers masking.

### Scanline Overflow Masking
- **Limits**: 20 sprites or 320 sprite pixels per scanline in H40 mode (16 sprites or 256 pixels in H32 mode).
- Once either limit is reached on a scanline, all lower-priority sprites on that line are dropped. Games use invisible/off-screen sprites (such as `X = 1` or blank tiles) stacked on specific scanlines to clip sprites behind foreground pillars or windows.

### Sprite Link List Loops
- The VDP walks the Sprite Attribute Table (SAT) starting at index `0`, following each sprite's 7-bit `link` field until `link == 0` or the frame cap is reached (80 sprites in H40, 64 in H32).
- A circular link (or self-link) does not hang the VDP; the VDP keeps traversing the loop until it hits the 80-sprite (or 64-sprite) limit, repeating those sprites or burning all remaining evaluation slots.

### SAT Cache vs. VRAM Desync
- The VDP keeps an internal write-through cache of every sprite's **Y position, size, and link** fields, updated automatically whenever the 68000 writes to the active SAT address range in VRAM.
- **X position and tile attributes** are read directly from VRAM during line rendering, not from the cache.
- **What breaks**:
  - Changing the SAT base register (Register `$05`) without rewriting the table leaves the cache holding the old table's Y/size/link values while X/tiles come from the new VRAM address.
  - Modifying the SAT via **VDP DMA Copy** or **DMA Fill** bypasses the cache update path on hardware, desynchronizing Y/size/link from VRAM.
  - The cache matches the full 17-bit VRAM address (including bit 16 `A16`) even in 64 KB mode. Writing to the SAT with a mismatched `A16` updates VRAM without updating the cache.
- **Fix**: Always update the SAT using 68K-to-VRAM DMA or direct CPU writes to the exact active SAT address.

---

## 5. Shadow and Highlight Edge Behavior

Enable Shadow/Highlight mode by setting VDP Register `$0C` bit 3 = `1`. Every normal color can render in three brightness levels: **Shadow** (half brightness), **Normal**, or **Highlight** (halfway toward white).

### Default Priority Rule
- If **both** Plane A and Plane B have priority `0` at a pixel, the pixel starts in **Shadow**.
- If **either** Plane A or Plane B has priority `1`, the pixel starts at **Normal** brightness.
- Low-priority (`0`) sprites are shadowed unless they sit over a high-priority plane; high-priority (`1`) sprites are always Normal (unless modified by an operator sprite).

### Palette 3 Operator Sprites (`$3E` and `$3F`)
Two color indices on **Palette 3 only** act as transparent lighting operators when drawn by a sprite:
- **Palette 3, index 14 (`$3E`) = Highlight operator**: Transparent pixel that raises the underlying plane pixel by one step (Shadow -> Normal, Normal -> Highlight).
- **Palette 3, index 15 (`$3F`) = Shadow operator**: Transparent pixel that lowers the underlying plane pixel by one step (Highlight -> Normal, Normal -> Shadow; Shadow stays Shadow).

### Undocumented and Edge Interactions
- **Shadow-immune sprite color 14**: Sprite pixels using color index 14 on Palettes 0, 1, or 2 (`$0E`, `$1E`, `$2E`) are **always Normal brightness**, even when the sprite has priority `0` over shadowed planes.
- **Palette 3 `$3E`/`$3F` on planes**: On Plane A or Plane B, indices `$3E` and `$3F` render as ordinary visible colors, never as lighting operators.
- **Sprite-over-sprite limitation**: Operator sprites do not modify other sprites beneath them. Because the VDP resolves a single winning sprite pixel before compositing against planes, an operator sprite pixel blocks lower-priority sprites behind it and applies its shadow/highlight effect only to the background plane.
- **Priority gating**: An operator sprite only affects pixels it beats in priority. A low-priority (`0`) operator sprite casts shadow/highlight onto low-priority planes, but is hidden behind high-priority (`1`) planes. A high-priority (`1`) operator sprite casts onto both low- and high-priority planes.
- **No double-stacking**: You cannot apply two shadow operators for "double shadow" or two highlight operators for "double highlight". Shadow + Highlight cancel back to Normal.

---

## 6. VDP Modes, Raster Quirks, and FIFO/DMA Bugs

### 128 KB VRAM Mode (Register `$01` Bit 7)
- Designed for arcade/dev hardware with two 64 KB VRAM chips. Standard consoles have only one 64 KB chip.
- **On a 64 KB console**: Setting bit 7 = `1` routes the low byte of each word write to physical VRAM and drops the high byte to the missing chip; reads duplicate the low byte into both halves.
- **Byte-wide DMA trick**: Demos enable 128 KB mode during VBlank to write single bytes (2-pixel columns or half-words) at CRAM/VSRAM speed, because bit 0 of the VRAM address is respected instead of ignored.
- **Hazard**: You must clear bit 7 before active display begins, or the VDP's split byte-lane fetches scramble all planes and sprites.

### Mode 4 (Master System Compatibility, Register `$01` Bit 2 = `0`)
- Forces VRAM address bits A14 and A15 to `0` (16 KB limit).
- The VDP still fetches 32 bits internally and discards the upper 16 bits, which are fetched from `address + 512` bytes without clean 16 KB wraparound.
- Internal address bit 1 inversion (for Z80/SMS byte order) interacts poorly with 128 KB mode and VDP DMA copies.

### Interlace Mode 2 (Register `$0C` Bits 2-1 = `11`)
- Doubles vertical resolution to 448i (NTSC) or 480i (PAL) by alternating even and odd fields.
- **8x16 tiles**: Pattern tiles become 8x16 pixels (64 bytes per tile instead of 32). Tile indices in nametables and sprites still step by 1, but each index addresses a 64-byte block.
- **Doubled coordinates**: Sprite Y coordinates (offset by 256 instead of 128) and vertical scroll values operate in doubled vertical units.
- **Half-rate raster interrupts**: HInt still fires at the base 224/240 line rate, not once per 448/480 interlaced line. To run full-resolution raster effects, poll VDP Status Register (`$C00004`) **bit 4** (Odd Frame flag: `0` = even field, `1` = odd field).

### 2-Cell Vertical Scroll + Fine Horizontal Scroll Bug
- Documented in Sega's official Genesis Software Manual: when 2-cell column vertical scrolling is active and horizontal scroll is not a multiple of 16 (`16n + m`, where `1 <= m <= 15`), the leftmost `m` pixels (up to 15 pixels) display a corrupted vertical scroll value.
- **Cause**: Scrolling horizontally by `m` pixels exposes 21 two-cell columns on screen, but VSRAM only holds 20 entries per plane. Hardware reads an invalid/ANDed VSRAM value for the partial leftmost column.
- **Fix**: Enable left-column blanking (Register `$00` bit 5 = `1`) to hide the leftmost 8 pixels, or avoid combining 2-cell VScroll with fine HScroll.

### 68K-to-VDP FIFO and DMA Bugs
- **128 KB (`$20000`) DMA source wrap**: The 68K-to-VDP DMA source counter only increments address bits A1-A16. Bits A17-A23 never carry. If a transfer crosses a 128 KB boundary (for example, `$01FFFF` to `$020000`), the source wraps back to `$000000` and transfers garbage. Align graphics inside 128 KB banks or split any crossing transfer into two DMAs.
- **DMA Fill byte order and CPU non-halt**:
  - DMA Fill length (Registers `$13`/`$14`) is in **bytes** (transferring `length + 1` bytes total including the trigger write).
  - The triggering word write to `$C00000` writes its **low byte** to the initial destination address, then fills the remaining `length` bytes using the **high byte** (with address bit 0 XORed by `1` on subsequent fill writes). To avoid surprises, put the same fill byte in both halves of the trigger word (`$XXXX`) and set Register `$0F = $01`.
  - Unlike 68K-to-VDP DMA, **DMA Fill and DMA Copy do not halt the 68000**. Do not write to VDP data/control ports until Status Register bit 1 (DMA Busy) clears to `0`.
- **Reading VDP Status (`$C00004`) side effects**: Reading `$C00004` clears VInt pending (bit 7), Sprite Overflow (bit 6), Sprite Collision (bit 5), and resets the control-port write-pending flip-flop (canceling any half-written 32-bit VDP command).
- **Read-in-write-mode 68000 hang**: Reading `$C00000` while the VDP is configured for VRAM/CRAM/VSRAM write mode causes the VDP to withhold `DTACK` permanently, freezing the 68000. Never target `$C00000` with 68000 read-modify-write instructions (`CLR`, `TAS`, `BSET`, `BCLR`, `BCHG`, `NOT`, `NEG`, `ADDI`, `ORI`, `ANDI`, `ADDQ`, `SUBQ`, shifts).
- **Reset button during DMA**: Pressing Reset resets the 68000 but does not abort an in-progress VDP DMA. Boot code must poll Status bit 1 (DMA Busy) before initializing the VDP.

---

## 7. CPU, Bus, Audio, and Hardware Revision Quirks

### 68000 `TAS` Instruction Broken Write-Back
- The Motorola 68000 `TAS` (Test and Set) instruction performs an indivisible read-modify-write bus cycle.
- On standard Model 1 and Model 2 Mega Drives, the bus arbiter does not support this cycle on Work RAM: the read and condition-code test execute normally, but the **write-back (setting bit 7) is silently ignored**.
- Sega's official manual forbids `TAS`. However, a few commercial games (notably *Gargoyles*) accidentally rely on the dropped write-back and fail on later clones or Genesis 3 revisions where `TAS` write-back works.

### Z80-68K Bus Lockups and I/O Race Conditions
- **Always wait for `BUSACK`**: Writing `$0100` to `$A11100` requests the Z80 bus, but the bus is not yours until bit 8 of `$A11100` reads `0`. Accessing `$A00000-$A0FFFF` early returns garbage or corrupts Z80 RAM.
- **`$A100xx` I/O port collision (official Sega erratum)**: If the 68000 accesses I/O ports (`$A10000-$A1001F`, such as controller ports) immediately before the Z80 enters a 68K-bus cycle (for example, streaming PCM from ROM), the Z80 bus cycle can be truncated and read corrupted data. **Fix**: Assert Z80 `BUSREQ` (`$A11100 = $0100`), wait for `BUSACK`, read controllers, then release `BUSREQ` (`$A11100 = $0000`).
- **Interrupt `BUSREQ` race**: If main code holds Z80 `BUSREQ`, an interrupt fires, and the interrupt handler requests and then *releases* `BUSREQ`, main code resumes without owning the bus and corrupts Z80 RAM. **Fix**: Disable interrupts (`move #$2700, sr`) around `BUSREQ` critical sections, or nest a bus-lock counter.

### TMSS and Motherboard Revisions
- **TMSS (Trademark Security System)**: Introduced in Model 1 VA6 and present in VA7 and Model 2. If bits 3-0 of the version register (`$A10001`) are non-zero, the 68000 must write `"SEGA"` (`$53454741`) to `$A14000` before touching any VDP port, or the VDP locks up the 68000.
- **Model 1 VA0-VA6**: Discrete YM2612 FM chip, cleaner audio mixing circuit (especially VA2-VA6). VA0-VA5 lack TMSS; VA6 adds TMSS.
- **Model 1 VA7**: First single-ASIC cost reduction; switches to integrated YM3438 FM core and a poorly designed audio amplifier with heavy hiss and distortion.
- **Model 2 (VA0-VA4)**: Integrated ASIC with YM3438 FM core; audio quality varies widely across revisions (VA0-VA1.8 suffer from harsh filtering/clipping; VA3-VA4 are cleaner).

### YM2612 vs. YM3438 Differences
- **DAC "Ladder Effect"**: The discrete NMOS **YM2612** (Model 1 VA0-VA6) has a non-linear 9-bit DAC with crossover distortion ("ladder effect") that adds grit and alters quiet tails. The CMOS **YM3438** (Model 1 VA7, Model 2 ASIC) has a linear DAC without crossover distortion, changing quiet-volume balance.
- **Status / Busy Flag Read Port**:
  - On a **discrete YM2612**, only port **`$4000`** (`$A04000`) returns the live status byte (bit 7 = Busy, bit 1 = Timer B, bit 0 = Timer A). Reading `$4001-$4003` returns the decaying latch of the last read from `$4000`, which can falsely report "not busy" or hang polling loops.
  - On a **YM3438**, all four ports (`$4000-$4003`) mirror the status register.
  - **Rule**: Always poll the busy flag exclusively from `$4000` (`$A04000`).

### SSG-EG Undocumented FM Envelope Modes (`$90-$9E`)
- Sega's 1992 Genesis Sound Manual marks registers `$90-$9E` as "proprietary, set to zero," but Yamaha's 1990 OPN2 spec documents them as **SSG-EG** (per-operator hardware envelope looping/inversion).
- Bit 3 enables SSG-EG; bits 2-0 select one of 8 modes (attack/invert/alternate/hold combinations).
- **Requirement**: Set Attack Rate `AR = $1F` for predictable SSG-EG triggering. Lower `AR` values produce hardware-dependent delayed or glitchy envelope starts.

---

## 8. Mega CD Undocumented Quirks and Errata

### Word-RAM 1M/1M Mode, Tile Swizzle, and Priority Modes
Word-RAM is 256 KB (2 Mbits), configured via Sub-CPU `$FF8002` (Main-CPU `$A12002`):
- **2M Mode (`MODE = 0`)**: Single 256 KB block owned exclusively by Main-CPU (`RET = 1`) or Sub-CPU (`RET = 0`).
  - **Sub-CPU hang trap**: If the Sub-CPU accesses Word-RAM while in 2M mode with `RET = 1` (owned by Main-CPU), the Sub-CPU hangs permanently until a forced reset.
- **1M/1M Mode (`MODE = 1`)**: Splits Word-RAM into two 128 KB banks (Word-RAM 0 and Word-RAM 1) for double-buffered streaming/FMV.
  - **2M <-> 1M word interleaving**: Switching between 2M and 1M mode rearranges existing data. Even words (`0, 2, 4...`) map to Word-RAM 0 and odd words (`1, 3, 5...`) map to Word-RAM 1. Do not expect linear data to stay contiguous across a mode switch.
  - **Sub-CPU Dot Image view (`$080000-$0BFFFF`)**: Unpacks the 128 KB 4bpp bank into 256 KB at 1 pixel per byte (low nibble = pixel, high nibble = `0` on read). Writes here obey **Priority Mode** (`PM1:PM0` in `$FF8002`): `00` = normal, `01` = underwrite (write only if destination pixel is `0`), `10` = overwrite (write only if source pixel is non-zero), `11` = prohibited.
  - **Main-CPU Hardware Cell-Swizzle view (`$220000-$23FFFF`)**: Reads the linear 512-pixel-wide 4bpp bitmap in `$200000-$21FFFF` already converted into VDP 8x8 tile format, partitioned by strip height:
    - `$220000-$22FFFF`: 64x32 cells (512x256 px) from `$200000-$20FFFF`
    - `$230000-$237FFF`: 64x16 cells (512x128 px) from `$210000-$217FFF`
    - `$238000-$23BFFF`: 64x8 cells (512x64 px) from `$218000-$21BFFF`
    - `$23C000-$23DFFF`: 64x4 cells (512x32 px) from `$21C000-$21DFFF`
    - `$23E000-$23FFFF`: 64x4 cells (512x32 px) from `$21E000-$21FFFF`

### VDP DMA from Word-RAM 1-Word Delay Erratum
- **Official Sega Hardware Manual erratum**: When the Mega Drive VDP performs a DMA directly from Mega CD Word-RAM, the Word-RAM outputs data with a **1-cycle (1-word) delay**. The first transferred word is garbage, and every subsequent word shifts by 1 word.
- **Workaround**:
  1. Set the VDP DMA source address **1 word ahead** (`source + 2`).
  2. Run the DMA transfer.
  3. After DMA completes, manually write the first word with the 68000 to the starting VDP destination address.
- **Additional precaution**: Never execute the instruction that triggers a VDP DMA from Word-RAM; place the DMA trigger routine in Main 68K Work RAM (`$FF0000-$FFFFFF`). Never access PRG-RAM from Main-CPU without halting the Sub-CPU (`BREQ`/`SRES`).

### ASIC Rotation/Scaling Trace Table Edge Cases
- **Active-operation lock**: Never modify Word-RAM, stamp maps, or the trace table while `GRON` (`$FF8058` bit 15) is `1`. Doing so causes bus collisions and corrupted output.
- **Mode restriction**: Hardware rotation/scaling runs only in **2M mode** (`MODE = 0`). Priority Mode (`PM1:PM0`) in 2M mode applies only to ASIC stamp writes, not direct Sub-CPU writes.
- **Boundary wrap**: Trace table pointers (`$FF8066`) and image buffer start addresses (`$FF805E`) that exceed Word-RAM bounds wrap or read open bus, producing torn scanlines or lockups. Verify stamp map dimensions and repeat flags match the image buffer height before writing `$FF8066` (which immediately starts the ASIC).

### Ricoh RF5C164 PCM Chip Quirks
- **`$FF` loop stop marker**: Sample data uses sign-magnitude encoding (bit 7 = sign, bits 6-0 = magnitude), reserving **`$FF`** exclusively as the hardware loop-end marker. Never allow `$FF` inside PCM audio samples. When the chip reads `$FF`, it immediately reloads the channel's 16-bit loop address (`LSH:LSL`) and re-fetches. Pointing `LSH:LSL` at a `$FF` byte stops playback silently.
- **Start address alignment**: `ST` (register `$06`) is 8 bits wide, so sample start addresses must be 256-byte aligned (`ST << 8`), whereas loop points (`LSH:LSL`) have 1-byte granularity.
- **Wave RAM read lockout**: While sounding is active (Control register `$07` bit 7 = `1`), **reading external Wave RAM is impossible**. Suspend sounding (`bit 7 = 0`) before reading back Wave RAM.
- **Mandatory register-write wait states**:
  - Writing Wave RAM while sounding: wait at least **16 clock cycles** between accesses.
  - Writing `$0008` (Channel ON/OFF): wait at least **384 source clock cycles** (one full ~32.55 kHz sample period) while sounding, or **64+ source clock cycles** while suspended.
  - Reading current Wave RAM addresses (`$0010-$001F`): wait at least **5 cycles** after Wave RAM access for a valid read.
- **No hardware interpolation**: Updating pitch (`FDH`/`FDL`), volume (`ENV`), or pan mid-note without aligning to zero-crossings or sample boundaries produces audible clicks.

### Model 1 vs. Model 2 / CDX / WonderMega BIOS and Timing Differences
- **BIOS revisions**: Model 1 (JP v1.00p, US v1.10, EU v1.00), Model 2 (US v2.00w/v2.11x, EU v2.00), CDX/Multi-Mega (v2.21x), and JVC WonderMega / X'Eye each ship different BIOS builds. Never hardcode BIOS internal RAM addresses or undocumented jump vectors; call only the documented `_cdbios` / `_buram` entry points.
- **Interrupt discipline**: The CD-BIOS runs on **Level 4 (CDD) interrupts every 13.3 ms**, alongside Level 2 (Main-CPU VInt), Level 5 (CDC), and Level 6 (Subcode). Never mask Level 4+ interrupts for millisecond-scale stretches, never call CD-BIOS routines from inside a Level 4+ handler, and use bit operations on the interrupt mask register so you do not disable BIOS-managed levels.
- **Audio mixing differences**: Model 1 requires an external headphone-to-mix patch cable for stereo with a Model 1 Mega Drive; Model 2 mixes internally through the expansion bus; WonderMega/X'Eye BIOSes drive extra hardware mixer/MIDI registers that can unbalance audio if a WonderMega BIOS image is loaded on standard hardware or flashcarts.
- **Inter-CPU mailbox timing**: The Sub-CPU runs at 12.5 MHz versus the Main-CPU's 7.67 MHz. Always use full two-way flag handshakes (`$A1200E`/`$A1200F` / `$FF800E`/`$FF800F`) when passing commands or swapping Word-RAM banks; open-loop delay counts that work on one BIOS/revision will desync on another.
