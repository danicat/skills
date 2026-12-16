# Mega Drive / Genesis VDP (315-5313) and DMA Reference

This reference covers the Sega Mega Drive / Genesis Video Display Processor (YM7101 / 315-5313): memory-mapped ports, all 24 write-only registers (`$80-$97`), VRAM/CRAM/VSRAM layouts, background planes and scrolling, sprites, Shadow/Highlight, Interlace Mode 2, all three DMA modes, FIFO timing, NTSC/PAL DMA byte budgets, and critical hardware caveats.

## 1. VDP Ports (`$C00000-$C00011`)

| Address | Mirror | Access | Function |
| :--- | :--- | :---: | :--- |
| `$C00000` | `$C00002` | R/W (word / long) | **Data Port**: read or write VRAM, CRAM, or VSRAM |
| `$C00004` | `$C00006` | R (word) | **Status Register**: VDP flags (FIFO, VBlank, HBlank, DMA, sprites, PAL) |
| `$C00004` | `$C00006` | W (word / long) | **Control Port**: register writes (`$80xx-$97xx`) or 32-bit RAM/DMA command |
| `$C00008` | `$C0000A-$C0000E` | R (word) | **HV Counter**: current vertical (bits 15-8) and horizontal (bits 7-0) beam position |
| `$C00011` | `$C00013-$C00017` | W (byte) | **SN76489 PSG**: sound chip port (odd byte only) |

Long-word writes to `$C00000` or `$C00004` execute as two consecutive 16-bit word writes (upper word `D31-D16` first, lower word `D15-D0` second).

### Status Register (`$C00004` Read)

| Bit | Name | Meaning when `1` |
| :---: | :--- | :--- |
| 15-10 | Unused | Undefined (mask out when testing) |
| 9 | `EMPT` | Write FIFO is empty (all 4 slots free) |
| 8 | `FULL` | Write FIFO is full (next write stalls CPU until a slot opens) |
| 7 | `VIP` (`F`) | Vertical interrupt (`VInt`) occurred (cleared on read or interrupt ack) |
| 6 | `SOVR` | Sprite overflow on a scanline (>16 in H32 or >20 in H40, or dot limit exceeded) |
| 5 | `SCOL` (`C`) | Two sprites had overlapping non-zero pixels (cleared on read) |
| 4 | `ODD` | Odd field currently displayed in Interlace mode (`0` = even field) |
| 3 | `VB` | Vertical blanking active (also `1` when display is disabled via Reg #1 `DISP=0`) |
| 2 | `HB` | Horizontal blanking active |
| 1 | `DMA` | DMA transfer in progress (used to poll VRAM Fill / VRAM Copy completion) |
| 0 | `PAL` | PAL video mode (`0` = NTSC) |

**Side effect**: Reading `$C00004` clears the pending 2-word Control Port write latch.

### Control Port Write Formats (`$C00004` Write)

1. **Register Write (1 word)**: `100R RRRR DDDD DDDD`
   - Upper byte: `$80 + register_number` (`$80` for Reg #0 through `$97` for Reg #23).
   - Lower byte: 8-bit register value.
2. **RAM Address / DMA Command (2 words, or 1 long-word)**:
   - **Word 1**: `CD1 CD0 A13 A12 A11 A10 A9 A8 A7 A6 A5 A4 A3 A2 A1 A0`
   - **Word 2**: `0 0 0 0 0 0 0 0 CD5 CD4 CD3 CD2 0 0 A15 A14`

| Operation | `CD5..CD0` | 32-bit Base Command (OR with scrambled `A15..A0`) |
| :--- | :---: | :--- |
| VRAM Read | `%000000` | `$00000000` |
| VRAM Write | `%000001` | `$40000000` |
| CRAM Read | `%001000` | `$00000020` |
| CRAM Write | `%000011` | `$C0000000` |
| VSRAM Read | `%000100` | `$00000010` |
| VSRAM Write | `%000101` | `$40000010` |
| VRAM DMA (68K to VRAM) | `%100001` | `$40000080` |
| CRAM DMA (68K to CRAM) | `%100011` | `$C0000080` |
| VSRAM DMA (68K to VSRAM) | `%100101` | `$40000090` |
| VRAM Copy DMA | `%110000` | `$000000C0` |

Address scrambling formula for a 16-bit VDP address `addr`:
```c
uint32_t cmd = base_cmd | ((addr & 0x3FFF) << 16) | ((addr & 0xC000) >> 14);
```

### HV Counter (`$C00008` Read)

- **Non-interlace**: High byte = `VC7..VC0` (scanline counter); Low byte = `HC8..HC1` (horizontal beam position / 2).
- **Interlace Mode 2**: High byte = `VC7..VC1, VC8` (bit 8 replaces bit 0); Low byte = `HC8..HC1`.

---

## 2. Complete VDP Register Table (`$80-$97`)

All 24 VDP registers are write-only. Keep shadow copies in 68000 RAM if you need to toggle individual bits at runtime.

| Reg | Cmd | Name | Bit 7 | Bit 6 | Bit 5 | Bit 4 | Bit 3 | Bit 2 | Bit 1 | Bit 0 | Notes |
| :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| #0 | `$80` | Mode Set 1 | `0` | `0` | `L` | `IE1` | `0` | `1` | `M3` | `0` | `L`: `1` blanks leftmost 8px column with backdrop color; `IE1`: HInt enable; bit 2 must be `1`; `M3`: `1` latches HV counter |
| #1 | `$81` | Mode Set 2 | `0` | `DISP` | `IE0` | `M1` | `M2` | `1` | `0` | `0` | `DISP`: display on; `IE0`: VInt; `M1`: DMA enable; `M2`: `1`=V30 (PAL), `0`=V28; bit 2 = `1` (Mode 5) |
| #2 | `$82` | Plane A Base | `0` | `0` | `SA15` | `SA14` | `SA13` | `0` | `0` | `0` | VRAM addr = `(reg & $38) << 10` (8 KB align, e.g. `$30` = `$C000`) |
| #3 | `$83` | Window Base | `0` | `0` | `WD15` | `WD14` | `WD13` | `WD12` | `WD11` | `0` | VRAM addr = `(reg & $3E) << 10` (2 KB H32; `WD11` must be `0` in H40 -> 4 KB align) |
| #4 | `$84` | Plane B Base | `0` | `0` | `0` | `0` | `0` | `SB15` | `SB14` | `SB13` | VRAM addr = `(reg & $07) << 13` (8 KB align, e.g. `$07` = `$E000`) |
| #5 | `$85` | SAT Base | `0` | `AT15` | `AT14` | `AT13` | `AT12` | `AT11` | `AT10` | `AT9` | VRAM addr = `(reg & $7F) << 9` (512 B H32; `AT9` must be `0` in H40 -> 1 KB align) |
| #6 | `$86` | Unused | `0` | `0` | `0` | `0` | `0` | `0` | `0` | `0` | Always write `$00` |
| #7 | `$87` | Backdrop Color | `0` | `0` | `CPT1` | `CPT0` | `COL3` | `COL2` | `COL1` | `COL0` | Palette (`0-3`) and color index (`0-15`) for border and transparent backdrop |
| #8 | `$88` | Unused | `0` | `0` | `0` | `0` | `0` | `0` | `0` | `0` | Always write `$00` |
| #9 | `$89` | Unused | `0` | `0` | `0` | `0` | `0` | `0` | `0` | `0` | Always write `$00` |
| #10 | `$8A` | HInt Counter | `HIT7` | `HIT6` | `HIT5` | `HIT4` | `HIT3` | `HIT2` | `HIT1` | `HIT0` | Fires HInt every `(value + 1)` active scanlines (`$FF` = never) |
| #11 | `$8B` | Mode Set 3 | `0` | `0` | `0` | `0` | `IE2` | `VSCR` | `HSCR` | `LSCR` | `IE2`: ExtInt; `VSCR`: `0`=full, `1`=2-cell; `HSCR:LSCR`: `00`=full, `10`=cell, `11`=line (`01` prohibited) |
| #12 | `$8C` | Mode Set 4 | `RS0` | `0` | `0` | `0` | `S/TE` | `LSM1` | `LSM0` | `RS1` | `RS0/RS1` must match (`0/0`=H32 256px, `1/1`=H40 320px); `S/TE`: Shadow/Highlight; `LSM1:0`: interlace |
| #13 | `$8D` | HScroll Base | `0` | `0` | `HS15` | `HS14` | `HS13` | `HS12` | `HS11` | `HS10` | VRAM addr = `(reg & $3F) << 10` (1 KB align, e.g. `$3F` = `$FC00`) |
| #14 | `$8E` | Unused | `0` | `0` | `0` | `0` | `0` | `0` | `0` | `0` | Always write `$00` |
| #15 | `$8F` | Auto-Increment | `INC7` | `INC6` | `INC5` | `INC4` | `INC3` | `INC2` | `INC1` | `INC0` | Byte offset added to VDP address after each Data Port access (normally `2`) |
| #16 | `$90` | Plane Size | `0` | `0` | `VSZ1` | `VSZ0` | `0` | `0` | `HSZ1` | `HSZ0` | Scroll A & B size: `00`=32, `01`=64, `11`=128 cells (`10` prohibited; max 4096 cells total) |
| #17 | `$91` | Window H Pos | `RIGT` | `0` | `0` | `WHP5` | `WHP4` | `WHP3` | `WHP2` | `WHP1` | `RIGT`: `0`=left of WHP, `1`=right of WHP; `WHP` in 2-cell (16px) units |
| #18 | `$92` | Window V Pos | `DOWN` | `0` | `0` | `WVP4` | `WVP3` | `WVP2` | `WVP1` | `WVP0` | `DOWN`: `0`=above WVP, `1`=below WVP; `WVP` in 1-cell (8px) units |
| #19 | `$93` | DMA Length Low | `LG7` | `LG6` | `LG5` | `LG4` | `LG3` | `LG2` | `LG1` | `LG0` | Low byte of transfer count (`$0000` transfers 65,536 units) |
| #20 | `$94` | DMA Length High | `LG15` | `LG14` | `LG13` | `LG12` | `LG11` | `LG10` | `LG9` | `LG8` | High byte of transfer count |
| #21 | `$95` | DMA Source Low | `SA8` | `SA7` | `SA6` | `SA5` | `SA4` | `SA3` | `SA2` | `SA1` | 68K source addr bits 8..1 (or VRAM bits 7..0 for VRAM Copy) |
| #22 | `$96` | DMA Source Mid | `SA16` | `SA15` | `SA14` | `SA13` | `SA12` | `SA11` | `SA10` | `SA9` | 68K source addr bits 16..9 (or VRAM bits 15..8 for VRAM Copy) |
| #23 | `$97` | DMA Source High | `DMD1` | `DMD0` | `SA22` | `SA21` | `SA20` | `SA19` | `SA18` | `SA17` | `DMD1=0`: 68K-to-VDP (`DMD0=SA23`); `10`: VRAM Fill; `11`: VRAM Copy |

---

## 3. VDP Memory Spaces (VRAM, CRAM, VSRAM)

### VRAM (64 KB, `$0000-$FFFF`)

VRAM stores tile graphics (patterns), nametables (Plane A, Plane B, Window), the Sprite Attribute Table (SAT), and the Horizontal Scroll Table.

- **Tile format (4bpp)**: Each 8x8 pixel tile is 32 bytes (8 rows x 4 bytes/row). Each byte holds two 4-bit color indices (high nibble = left pixel, low nibble = right pixel). Index `0` is always transparent.
- **Tile base**: Always fixed at VRAM `$0000`. Tile index `N` sits at byte offset `N * 32` (`$0000-$FFFF` holds up to 2,048 tiles, shared with tables).
- **Word alignment**: Always use word (`16-bit`) or long-word (`32-bit`) Data Port writes. If `A0 = 1` (odd VRAM address), the VDP swaps the high and low bytes of the written word.

**Typical H40 VRAM layout example**:
- `$0000-$BFFF`: Pattern Generator (1,536 tiles = 48 KB)
- `$C000-$CFFF`: Plane A nametable (64x32 = 4 KB, Reg #2 = `$30`)
- `$D000-$DFFF`: Window nametable (4 KB, Reg #3 = `$34`)
- `$E000-$EFFF`: Plane B nametable (64x32 = 4 KB, Reg #4 = `$07`)
- `$F800-$FA7F`: Sprite Attribute Table (640 B used in 1 KB slot, Reg #5 = `$7C`)
- `$FC00-$FF7F`: HScroll Table (896 B used in V28 / 960 B in V30, Reg #13 = `$3F`)

### CRAM (128 Bytes, `$00-$7F`)

CRAM holds 64 color entries arranged as 4 palettes of 16 colors. Entry 0 of every palette (`$00`, `$10`, `$20`, `$30`) is transparent on planes and sprites, though any entry can be selected as the backdrop color via Reg #7.

**16-bit CRAM entry format (9-bit BGR, 512 colors)**:
```text
Bit:  15 14 13 12 11 10  9  8  7  6  5  4  3  2  1  0
       0  0  0  0 B2 B1 B0  0 G2 G1 G0  0 R2 R1 R0  0
```
Each channel uses 3 bits (`0`, `2`, `4`, `6`, `8`, `A`, `C`, `E` in hex nibbles, e.g. `$0EEE` = white, `$000E` = pure red, `$00E0` = pure green, `$0E00` = pure blue).

### VSRAM (80 Bytes, `$00-$4F`)

VSRAM holds 40 16-bit words (20 interleaved pairs of `[Plane A, Plane B]`), one pair per 2-cell (16-pixel) column across an H40 (320px) screen.
- Non-interlace / Interlace 1 uses bits 9-0 (`VS9..VS0`, range `0-1023`).
- Interlace Mode 2 uses bits 10-0 (`VS10..VS0`, range `0-2047`).
- In full-screen V-scroll mode (`VSCR = 0`), only word 0 (Plane A) and word 1 (Plane B) are read.

---

## 4. Planes (Scroll A, Scroll B, Window) and Scrolling

### Pattern Name Table (Nametable) Entry (16-bit Word)

Every cell in Plane A, Plane B, and Window is one 16-bit word:

| Bit 15 | Bits 14-13 | Bit 12 | Bit 11 | Bits 10-0 |
| :---: | :---: | :---: | :---: | :---: |
| `PRI` (Priority) | `PAL1..0` (Palette 0-3) | `VF` (V-Flip) | `HF` (H-Flip) | `TILE10..0` (Tile index `0-2047`) |

### Plane Sizes (Reg #16)

Both Plane A and Plane B share the dimensions set in Reg #16 (`VSZ1:0` and `HSZ1:0`). Nametable VRAM size cannot exceed 8 KB (4,096 cells):

| `HSZ` x `VSZ` | Cells | Pixels | VRAM Size | Valid? |
| :--- | :---: | :---: | :---: | :---: |
| `32 x 32` | 1,024 | 256 x 256 | 2 KB | Yes |
| `64 x 32` / `32 x 64` | 2,048 | 512 x 256 / 256 x 512 | 4 KB | Yes |
| `64 x 64` | 4,096 | 512 x 512 | 8 KB | Yes |
| `128 x 32` / `32 x 128` | 4,096 | 1024 x 256 / 256 x 1024 | 8 KB | Yes |
| `64 x 128` / `128 x 64` / `128 x 128` | - | - | Exceeds 8 KB | **Invalid** (wraps vertically to 32 cells) |

### Window Plane

The Window plane is a non-scrolling overlay that **replaces Plane A** (never Plane B) inside the rectangular region configured by Reg #17 (H position) and Reg #18 (V position). Its nametable stride is fixed at 32 cells wide in H32 mode (2 KB total) and 64 cells wide in H40 mode (4 KB total).

- **Disable Window**: Write `$00` to Reg #17 and `$00` to Reg #18.
- **Left-side Window H-scroll bug**: If the Window is placed on the left side (`RIGT = 0`, `WHP > 0`) and Plane A has a non-multiple-of-16 horizontal scroll, the first 1-2 columns of Plane A immediately to the right of the Window display corrupted tiles. Prefer top/bottom full-width HUD bars (`Reg #17 = $00`, `Reg #18` sets row split) or right-side windows.

### Scroll Modes (Reg #11)

- **Horizontal Scroll (`HSCR:LSCR`)**: HScroll table at Reg #13 stores interleaved 16-bit pairs `[Plane A, Plane B]` (bits 9-0 used; positive values scroll right).
  - `00` (Full screen): uses only bytes `$000-$003` (1 pair).
  - `10` (1-cell / 8-line strip): reads entry at `line_index * 4` for every 8th scanline (`0, 8, 16...`).
  - `11` (Per-line): reads entry at `line * 4` for all 224 (V28) or 240 (V30) scanlines (896 B or 960 B).
- **Vertical Scroll (`VSCR`)**: Positive VSRAM values scroll upward.
  - `0`: Full screen (VSRAM `$00` = Plane A, `$02` = Plane B).
  - `1`: 2-cell (16px) column scroll (VSRAM holds 20 pairs).
  - **2-cell V-scroll + H-scroll caveat**: Per Sega's Complement Manual (§5.4), when `VSCR = 1` and horizontal scroll is `16n + m` (`1 <= m <= 15`), the leftmost `m` pixels have undefined vertical scroll because VSRAM only holds 20 columns instead of 21. Hide the leftmost 16 pixels with a high-priority sprite column or keep horizontal scroll on 16-pixel boundaries when using 2-cell V-scroll.

### Layer Priority Order

Each pixel's winning layer is determined by the `PRI` bits of Sprite (`S`), Plane A/Window (`A`), and Plane B (`B`). Backdrop (`G`) is always lowest.

| `S` pri | `A` pri | `B` pri | Display Order (Front to Back) |
| :---: | :---: | :---: | :--- |
| `0` | `0` | `0` | `S > A > B > G` |
| `1` | `0` | `0` | `S > A > B > G` |
| `0` | `1` | `0` | `A > S > B > G` |
| `1` | `1` | `0` | `S > A > B > G` |
| `0` | `0` | `1` | `B > S > A > G` |
| `1` | `0` | `1` | `S > B > A > G` |
| `0` | `1` | `1` | `A > B > S > G` |
| `1` | `1` | `1` | `S > A > B > G` |

---

## 5. Sprites

### Sprite Attribute Table (SAT) Entry (8 Bytes / 4 Words)

The VDP traverses the SAT starting at sprite index 0, following each entry's 7-bit `LINK` field until `LINK == 0` (end of list) or the sprite limit is reached. Earlier sprites in the link chain have higher priority than later sprites.

| Word | Offset | Bit 15 | 14 | 13 | 12 | 11 | 10 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 | 0 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 0 | `+$0` | `0` | `0` | `0` | `0` | `0` | `0` | `Y9` | `Y8` | `Y7` | `Y6` | `Y5` | `Y4` | `Y3` | `Y2` | `Y1` | `Y0` |
| 1 | `+$2` | `0` | `0` | `0` | `0` | `HS1` | `HS0` | `VS1` | `VS0` | `0` | `LK6` | `LK5` | `LK4` | `LK3` | `LK2` | `LK1` | `LK0` |
| 2 | `+$4` | `PRI` | `PAL1` | `PAL0` | `VF` | `HF` | `T10` | `T9` | `T8` | `T7` | `T6` | `T5` | `T4` | `T3` | `T2` | `T1` | `T0` |
| 3 | `+$6` | `0` | `0` | `0` | `0` | `0` | `0` | `0` | `X8` | `X7` | `X6` | `X5` | `X4` | `X3` | `X2` | `X1` | `X0` |

- **Size (`HS1:0`, `VS1:0`)**: `00`=1 cell (8px), `01`=2 cells (16px), `10`=3 cells (24px), `11`=4 cells (32px). Multi-tile sprites lay out tiles in **column-major** order (top-to-bottom first, then left-to-right).
- **Screen coordinates**:
  - X visible range: `$080-$1BF` (H40, 320px) or `$080-$17F` (H32, 256px). Subtract 128 (`$080`) to map to `0..319` or `0..255`.
  - Y visible range: `$080-$15F` (V28, 224px) or `$080-$16F` (V30, 240px) in non-interlace/Interlace 1; `$100-$2BF` (V28) or `$100-$2DF` (V30) in Interlace Mode 2.
- **Sprite masking (`X = 0`)**: If a sprite on a scanline has `X == 0` (and is not the very first sprite evaluated on that scanline, unless preceded by a non-zero X sprite), it masks all lower-priority sprites on the same scanlines.

### Sprite Hardware Limits

| Resolution | Max Sprites / Frame | Max Sprites / Scanline | Max Sprite Dots / Scanline | SAT VRAM Size |
| :--- | :---: | :---: | :---: | :---: |
| **H32** (256px) | 64 | 16 | 256 dots (32 cells) | 512 bytes |
| **H40** (320px) | 80 | 20 | 320 dots (40 cells) | 640 bytes (1 KB aligned) |

**Dot overflow behavior**: The VDP stops rendering sprites on a scanline as soon as either the per-line sprite count (16/20) OR the per-line dot limit (256/320 pixels) is reached. For example, with 3-cell (24px) wide sprites on the same scanline: in H32 mode (256 dots), 10 full sprites use 240 dots and the 11th sprite is clipped to its leftmost 16 dots; in H40 mode (320 dots), 13 full sprites use 312 dots and the 14th sprite is clipped to its leftmost 8 dots. Even transparent (`0`) pixels inside a sprite's bounding box count toward the dot limit.

---

## 6. Shadow/Highlight Mode and Interlace Mode 2

### Shadow/Highlight Mode (Reg #12 `S/TE` = 1)

Enabling `S/TE` (bit 3 of Reg #12) expands the effective brightness levels from normal to three levels: **Shadow** (half brightness), **Normal**, and **Highlight** (halfway toward white).

- **Plane rule**: If **both** Plane A and Plane B have `PRI = 0` at a pixel, the pixel renders in **Shadow** (including low-priority sprites and backdrop). If either Plane A or Plane B has `PRI = 1`, the pixel renders at **Normal** brightness.
- **High-priority sprite override**: A normal sprite with `PRI = 1` always renders at **Normal** brightness, even over shadowed planes.
- **Color 14 exception**: Sprite pixels using Palette 0, 1, or 2 with color index `14` (`$0E`, `$1E`, `$2E`) always render at **Normal** brightness regardless of plane priority.
- **Operator sprites (Palette 3, Colors 14 and 15)**:
  - **Palette 3, Color 14 (`$3E`) = Highlight operator**: Invisible itself; shifts the underlying pixel up one brightness step (Shadow -> Normal, Normal -> Highlight).
  - **Palette 3, Color 15 (`$3F`) = Shadow operator**: Invisible itself; shifts the underlying pixel down one brightness step (Highlight -> Normal, Normal -> Shadow).

### Interlace Mode 2 (Reg #12 `LSM1:LSM0 = 11`)

Interlace Mode 2 doubles vertical resolution to `320x448` (NTSC) or `320x480` (PAL) by displaying even scanlines on one field and odd scanlines on the next (`Status.ODD` bit 4 toggles each frame).

- **8x16 cells**: Each tile is 64 bytes (16 rows x 4 bytes/row) instead of 32 bytes. Tile index `N` points to VRAM byte `N * 64` (max 1,024 unique 8x16 tiles in 64 KB VRAM).
- **Doubled Y coordinates**: Sprite Y positions use 10 bits (`$100` = top of visible screen), and VSRAM uses 11 bits (`VS10..VS0`).
- **Flicker warning**: Single-pixel horizontal lines flicker on CRT displays at 30 Hz (NTSC) / 25 Hz (PAL); use 2-pixel-tall strokes for crisp UI text.

---

## 7. DMA Modes, FIFO, and Transfer Budgets

Always enable `M1 = 1` (Reg #1 bit 4) before triggering DMA. Sega recommends turning `M1 = 0` when DMA is not in use.

### Mode 1: 68000 Memory to VDP (VRAM / CRAM / VSRAM)

- **Reg #23**: `DMD1 = 0`, `DMD0 = SA23`, bits 5-0 = `SA22..SA17`.
- **Reg #21 / #22**: `SA8..SA1` and `SA16..SA9` (source address shifted right by 1, since transfers are 16-bit word-aligned). Valid source ranges: ROM `$000000-$3FFFFF` and Work RAM `$FF0000-$FFFFFF`.
- **Reg #19 / #20**: Transfer length in **16-bit words** (`bytes / 2`).
- **Trigger**: Write the 32-bit VDP destination command with `CD5 = 1` (`$40000080` VRAM, `$C0000080` CRAM, `$40000090` VSRAM) to `$C00004`.
- **CPU behavior**: The 68000 is **halted** for the entire duration of the transfer and resumes automatically when finished.
- **ROM-source requirement**: When the source is in ROM (`$000000-$3FFFFF`), the final word write to `$C00004` that starts DMA **must** be executed from Work RAM (either put the routine in RAM, or store the second command word in RAM and run `move.w (ram_var), $C00004`).

### Mode 2: VRAM Fill

Fills VRAM rapidly with a single byte value without halting the 68000 (poll `Status.DMA` bit 1 before next VDP access).
1. Set Reg #15 (Auto-Increment) to `$01` (or desired stride).
2. Set Reg #19 / #20 to `length - 1` (number of subsequent byte fills).
3. Set Reg #23 to `$80` (`DMD1 = 1, DMD0 = 0`).
4. Write the 32-bit VRAM DMA write command (`$40000080 | scrambled_addr`) to `$C00004`.
5. Write a 16-bit fill word to the **Data Port** (`$C00000`): the VDP writes the **lower byte** to the initial address, then repeatedly writes the **upper byte** `length` times, incrementing by Reg #15 after each write. (Put the fill byte in both halves, e.g. `$0000`, to avoid mismatch.)

### Mode 3: VRAM Copy

Copies a contiguous block of bytes from one VRAM address to another without halting the 68000 (poll `Status.DMA` bit 1).
1. Set Reg #15 (Auto-Increment) to `$01`.
2. Set Reg #19 / #20 to byte count.
3. Set Reg #21 = source VRAM low byte (`A7..A0`), Reg #22 = source VRAM high byte (`A15..A8`).
4. Set Reg #23 = `$C0` (`DMD1 = 1, DMD0 = 1`).
5. Write `$000000C0 | scrambled_dest_addr` (`CD5 = 1, CD4 = 1`) to `$C00004`.

### Write FIFO Behavior

The VDP has a **4-word write FIFO** between the 68000 and VDP RAM.
- During **VBlank** (or when `DISP = 0`), the VDP drains the FIFO faster than the 68000 can write; the CPU never stalls.
- During **active display**, VDP slots are scarce (16 slots/line in H32, 18 slots/line in H40). Once 4 words fill the FIFO (`Status.FULL = 1`), the 68000 stalls via `/DTACK` until a slot opens (up to ~5.96 us in H32 or ~4.77 us in H40).
- VRAM writes take 2 slots per 16-bit word (byte-wide internal bus); CRAM and VSRAM writes take 1 slot per 16-bit word.

### VBlank and Active-Display DMA Byte Budgets (NTSC vs PAL)

Verified from the Sega Genesis Software Manual (p. 34). When `DISP = 0` (display disabled in Reg #1), every scanline transfers at the VBlank rate.

| DMA Mode | Display Mode | Active Display (bytes / line) | VBlank / `DISP=0` (bytes / line) |
| :--- | :---: | :---: | :---: |
| **68K to VRAM** | H32 (256px) | 16 bytes | 167 bytes |
| **68K to VRAM** | H40 (320px) | 18 bytes | 205 bytes |
| **VRAM Fill** | H32 (256px) | 15 bytes | 166 bytes |
| **VRAM Fill** | H40 (320px) | 17 bytes | 204 bytes |
| **VRAM Copy** | H32 (256px) | 8 bytes | 83 bytes |
| **VRAM Copy** | H40 (320px) | 9 bytes | 102 bytes |

*Note*: For **68K-to-CRAM** and **68K-to-VSRAM** DMA, the numbers above represent **words** (not bytes), so a single VBlank scanline can transfer all of CRAM (64 words) or all of VSRAM (40 words).

**Total VBlank 68K-to-VRAM DMA capacity per frame**:

| Video Mode | Usable VBlank Lines | H32 Max Bytes / VBlank | H40 Max Bytes / VBlank |
| :--- | :---: | :---: | :---: |
| **NTSC V28** (224 active / 262 total) | 36 lines | 6,012 bytes (~5.9 KB) | 7,380 bytes (~7.2 KB) |
| **PAL V28** (224 active / 313 total) | 87 lines | 14,529 bytes (~14.2 KB) | 17,835 bytes (~17.4 KB) |
| **PAL V30** (240 active / 313 total) | 71 lines | 11,857 bytes (~11.6 KB) | 14,555 bytes (~14.2 KB) |

In practice, reserve ~2-3 scanlines of overhead for VInt entry, register setup, and Z80 `BUSREQ`, keeping safe NTSC H40 VBlank DMA budgets around **6.5-7.0 KB per frame**.

---

## 8. Critical VDP and DMA Hardware Caveats

1. **128 KB (`$20000`) DMA source wrap**: During 68K-to-VDP DMA, the VDP only increments the lower 16 bits of the word address (Reg #21 and Reg #22). Reg #23 (`SA23..SA17`) never increments. If a transfer crosses a 128 KB boundary (for example, `$01FF00` to `$020100`), the address wraps back to `$000000` within the same 128 KB bank. Always split DMA transfers that cross a `$20000` boundary into two transfers, or align large assets inside 128 KB blocks.
2. **Z80 DMA bus conflict**: If the Z80 reads 68000 ROM (`$8000-$FFFF`) while a 68K-to-VDP DMA is active, bus contention corrupts the DMA data on early Mega Drive revisions. Assert Z80 `BUSREQ` (`$A11100 = $0100`) and wait for grant before starting DMA if your Z80 driver accesses ROM, then release `BUSREQ` after DMA completes.
3. **No byte writes to VDP Data Port**: Per official Sega errata (Complement Manual p. 19), disregard older manual text claiming byte access to VRAM/CRAM/VSRAM. Always use word (`16-bit`) or long-word (`32-bit`) accesses on `$C00000` and `$C00004`.
4. **VRAM Read post-read wait (Technical Memo #4)**: Continuous VRAM reads from `$C00000` require no delay between reads, but after the **final** VRAM read you must wait before writing the next VDP address to `$C00004`:
   - **Active display / HBlank**: wait > **116 CPU cycles**.
   - **VBlank**: wait > **12 CPU cycles**.
5. **Control Port latch reset**: Any read from `$C00004` (Status Register) or any register write resets the 2-word Control Port address latch. Never interleave status reads between the two words of an address command.
6. **Soft reset does not reset the VDP**: Per Sega's Complement Manual (§5.5), pressing the Reset button resets the 68000 but leaves the VDP running. If a DMA (Fill/Copy) was active when Reset was pressed, subsequent VDP writes are ignored until it finishes. On startup, poll `Status.DMA` (bit 1 of `$C00004`) until clear before initializing VDP registers.
7. **CRAM dots during active display**: Writing to CRAM (via CPU or DMA) while the beam is in active display outputs the written color directly onto the screen for one pixel ("CRAM dots"). Perform palette updates during VBlank or HBlank (or disable display via `DISP = 0`).
8. **DMA length `$0000` means 65,536**: Never trigger a DMA with Reg #19 = `$00` and Reg #20 = `$00` expecting a 0-byte no-op; the counter decrements before checking zero and transfers 65,536 words (128 KB).
