# Mega CD Architecture, Gate Array, and BIOS Reference

The Mega CD (Sega CD) attaches a second Motorola 68000 CPU, 768 KB of main/shared RAM, a hardware rotation/scaling ASIC, an 8-channel PCM chip, and a 1x CD-ROM drive to the Mega Drive over the expansion bus. Both 68000 CPUs run concurrently on separate buses and coordinate through Gate Array registers and shared Word-RAM.

---

## 1. Dual-68000 Architecture and Budgets

| Subsystem | Specification | Owner / Access |
| :--- | :--- | :--- |
| **Main-CPU** | Motorola 68000 @ 7.67 MHz (NTSC) / 7.60 MHz (PAL) | Mega Drive side; controls VDP, Z80, YM2612, PSG, I/O |
| **Sub-CPU** | Motorola 68000 @ 12.5 MHz | Mega CD side; controls CDD, CDC, Graphics ASIC, RF5C164 PCM, Backup RAM |
| **Boot ROM** | 128 KB (1 Mbit) | Main-CPU (`$000000-$01FFFF` in CD boot, `$400000-$41FFFF` in Cart/Mode 1 boot) |
| **PRG-RAM** | 512 KB (4 Mbit) | Sub-CPU primary RAM (`$000000-$07FFFF`); Main-CPU accesses via 128 KB banked window while Sub-CPU is halted/reset |
| **Word-RAM** | 256 KB (2 Mbit) | Shared between Main-CPU and Sub-CPU (2M single-owner mode or 1M/1M ping-pong mode) |
| **PCM Wave RAM** | 64 KB (512 Kbit) | Sub-CPU only, via 16 x 4 KB banks (`$FF2001-$FF3FFF`, odd bytes) |
| **CDC Cache** | 16 KB (128 Kbit) | Hardware CD-ROM error-correction ring buffer (buffers up to 5 frames) |
| **Internal Backup RAM** | 8 KB (64 Kbit) | Sub-CPU only (`$FE0001-$FE3FFF`, odd bytes); optional Backup RAM cartridge extends capacity up to 1 MB |
| **CD-ROM Drive** | 1x speed (150 KB/s Mode 1, 75 sectors/sec) | Average seek ~0.8 s, max seek ~1.5 s; 2,048 bytes user data per Mode 1 sector |

Only the **Main-CPU** can access the VDP and VRAM. Only the **Sub-CPU** can drive the CD-ROM, Graphics ASIC, RF5C164 PCM chip, and internal Backup RAM. Typical Mega CD engines run game logic and VDP updates on the Main-CPU while offloading CD streaming, decompression, PCM playback, and ASIC rendering to the Sub-CPU.

---

## 2. Complete Memory Maps

### Main-CPU Memory Map (CD Boot Mode)

When booting from CD, the Mega CD occupies `$000000-$3FFFFF` (where a cartridge normally sits). In **Mode 1** (booting from a cartridge with the Mega CD attached), the cartridge remains at `$000000-$3FFFFF` and the Mega CD memory space shifts up to `$400000-$7FFFFF` (Boot ROM at `$400000`, PRG-RAM window at `$420000`, Word-RAM at `$600000`).

| Address Range (CD Boot) | Size | 2M Mode | 1M/1M Mode | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `$000000-$01FFFF` | 128 KB | Boot ROM | Boot ROM | Contains Mega CD BIOS, CD player, and vector table |
| `$020000-$03FFFF` | 128 KB | PRG-RAM bank window | PRG-RAM bank window | Maps 1 of 4 banks (`BK1..BK0` in `$A12002`); requires Sub-CPU `SBRQ=1` or `SRES=0` |
| `$040000-$1FFFFF` | 1,792 KB | System reserved | System reserved | Do not access |
| `$200000-$21FFFF` | 128 KB | Word-RAM (lower half) | Word-RAM 0 or 1 | In 2M mode, accessible only when `RET=1` |
| `$220000-$23FFFF` | 128 KB | Word-RAM (upper half) | Cell-image view of `$200000-$21FFFF` | Hardware bitmap-to-VDP-cell translation view in 1M/1M mode |
| `$A00000-$A0FFFF` | 64 KB | Z80 address space | Z80 address space | Standard Mega Drive Z80 window |
| `$A10000-$A1001F` | 32 B | Mega Drive I/O & Version | Mega Drive I/O & Version | Bit 5 of `$A10001` is `0` when expansion unit (Mega CD) is attached |
| `$A12000-$A1202F` | 48 B | Gate Array registers | Gate Array registers | Main-CPU control, CDC host read, and comm registers |
| `$C00000-$C0001F` | 32 B | VDP ports | VDP ports | Standard Mega Drive VDP |
| `$FF0000-$FFFFFF` | 64 KB | Main Work RAM | Main Work RAM | Standard Mega Drive 68000 RAM |

### Sub-CPU Memory Map

| Address Range | Size | 2M Mode | 1M/1M Mode | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `$000000-$07FFFF` | 512 KB | PRG-RAM | PRG-RAM | Sub-CPU code, BIOS (`$000000-$005FFF`), TOC, audio data; `$000000-$01FDFF` write-protectable via `WP0..WP7` |
| `$080000-$0BFFFF` | 256 KB | Word-RAM (2M) | Dot-image view of `$0C0000-$0DFFFF` | In 2M mode, accessible only when `DMNA=1` (`RET=0`). In 1M mode, 1 pixel per byte (lower 4 bits) unpacked view |
| `$0C0000-$0DFFFF` | 128 KB | Unmapped (prohibited) | Word-RAM 1 or 0 (raw) | Active 1M bank assigned to Sub-CPU; never access in 2M mode |
| `$0E0000-$FDFFFF` | - | System reserved / prohibited | System reserved / prohibited | Do not access |
| `$FE0000-$FE3FFF` | 8 KB (odd bytes) | Internal Backup RAM | Internal Backup RAM | Odd byte addresses only (`$FE0001`, `$FE0003`, ...). Access through `_buram` BIOS calls |
| `$FE4000-$FEFFFF` | - | System reserved | System reserved | Mirror area; do not access |
| `$FF0000-$FF3FFF` | 16 KB (odd bytes) | RF5C164 PCM registers & Wave RAM | RF5C164 PCM registers & Wave RAM | Odd byte addresses only. `$FF0001-$FF003F` registers, `$FF2001-$FF3FFF` 4 KB Wave RAM bank |
| `$FF4000-$FF7FFF` | - | System reserved | System reserved | PCM mirror area; do not access |
| `$FF8000-$FF81FE` | 512 B | Gate Array registers | Gate Array registers | Sub-CPU control, CDC, comm, timer, IRQ mask, CDD, font, ASIC, subcode |
| `$FF8200-$FFFFFF` | - | System reserved | System reserved | Do not access |

---

## 3. Gate Array Registers

Unless noted otherwise, Gate Array registers support byte, word, and bit operations. Never use `BTST`, `BCLR`, `BSET`, or `CLR` on `$A12000` (Main) or `$FF8006` (Sub).

### Main-CPU Gate Array Registers (`$A12000-$A1202F`)

| Address | Name | Access | Bit Layout / Description |
| :--- | :--- | :--- | :--- |
| `$A12000` | BUSREQ / RESET / INT2 | R/W (no `BSET`/`BCLR`) | Bit 15: `IEN2` (R, Sub-CPU Level 2 mask state). Bit 8: `IFL2` (R/W, write `1` to trigger Sub-CPU INT2; reads `1` while pending, `0` once serviced). Bit 1: `SBRQ` (R/W, `1` = request Sub-CPU bus, `0` = release; reads `1` when bus granted). Bit 0: `SRES` (R/W, `0` = hold Sub-CPU in reset, `1` = run). |
| `$A12002` | Memory Mode / Write Protect | R/W | Bits 15-8: `WP7..WP0` (R/W, protects `$000000` to `WP * $200 - 1` in PRG-RAM from Sub-CPU writes). Bits 7-6: `BK1..BK0` (R/W, selects 128 KB PRG-RAM bank 0-3 at `$020000`). Bit 2: `MODE` (R, `0` = 2M, `1` = 1M/1M). Bit 1: `DMNA` (R/W). Bit 0: `RET` (R). |
| `$A12004` | CDC Mode | R (Word/Byte) | Bit 15: `EDT` (End of Data Transfer). Bit 14: `DSR` (Data Set Ready, `$A12008` holds valid word). Bits 10-8: `DD2..DD0` (Device Destination set by Sub-CPU). |
| `$A12006` | H-INT Vector (Level 4) | R/W (Word) | Replaces the low 16 bits of the Main-CPU Level 4 (H-INT) vector (`$000072`) while the Boot ROM is mapped at `$000000`. High word stays fixed from `$000070`. Reset value: `$FFFF`. |
| `$A12008` | CDC Host Data | R (Word) | 16-bit data word from CDC when `DD2..DD0 = 010` (Main-CPU read) and `DSR = 1`. Reading advances the CDC FIFO to the next word. |
| `$A1200A` | System Reserved | - | Do not access. |
| `$A1200C` | Stop Watch | R (Word) | Bits 11-0: free-running 12-bit counter (`0-4095`), increments every `30.72 us`. Cleared only by Sub-CPU writing `0` to `$FF800C`. |
| `$A1200E` | Communication Flag | R/W (Byte/Word) | High byte (`$A1200E`, bits 15-8): `CFM7..CFM0` (Main-CPU R/W). Low byte (`$A1200F`, bits 7-0): `CFS7..CFS0` (Main-CPU R/O, written by Sub-CPU). |
| `$A12010-$A1201E` | Communication Command 0-7 | R/W (8 words) | 16 bytes written by Main-CPU, read-only on Sub-CPU. |
| `$A12020-$A1202E` | Communication Status 0-7 | R (8 words) | 16 bytes written by Sub-CPU, read-only on Main-CPU. |

### Sub-CPU Gate Array Registers (`$FF8000-$FF804B`)

| Address | Name | Access | Bit Layout / Description |
| :--- | :--- | :--- | :--- |
| `$FF8000` | Reset / LEDs / Version | R/W | Bit 9: `LEDG` (`1` = Green READY LED on). Bit 8: `LEDR` (`1` = Red ACCESS LED on). Bits 7-4: `VER3..VER0` (R, Gate Array chip version). Bit 0: `RES0` (W: `0` resets peripherals; R: `0` = resetting, `1` = operable; takes 100 ms after reset). |
| `$FF8002` | Memory Mode / Priority | R/W | Bits 15-8: `WP7..WP0` (R). Bits 4-3: `PM1..PM0` (R/W, Priority Mode: `00` = normal, `01` = underwrite, `10` = overwrite, `11` = prohibited). Bit 2: `MODE` (R/W, `0` = 2M, `1` = 1M/1M). Bit 1: `DMNA` (R). Bit 0: `RET` (R/W). |
| `$FF8004` | CDC Mode / Reg Addr | R/W | Bit 15: `EDT` (R). Bit 14: `DSR` (R). Bit 13: `UBR` (R, Upper Byte Ready). Bits 10-8: `DD2..DD0` (R/W, Device Destination; writing resets CDC DMA circuit and address). Bits 3-0: `CA3..CA0` (R/W, LC8951 CDC internal register pointer, auto-increments on access). |
| `$FF8006` | CDC Register Data | R/W (no bit ops) | Bits 7-0: `CD7..CD0`, reads/writes the LC8951 CDC register selected by `CA3..CA0`. Never use `BTST`, `BCLR`, `BSET`, or `CLR`. |
| `$FF8008` | CDC Host Data | R (Word) | 16-bit data word from CDC when `DD2..DD0 = 011` (Sub-CPU read) and `DSR = 1`. |
| `$FF800A` | CDC DMA Address | W (Word) | Bits 15-0: `A18..A3` of DMA destination address (8-byte aligned). Upper unused bits must be `0` per destination. |
| `$FF800C` | Stop Watch | R/W (Word) | Bits 11-0: `SW11..SW0`, `30.72 us/count` (`0-4095`). Writing `0` resets counter to `0`. |
| `$FF800E` | Communication Flag | R/W (Byte/Word) | High byte (`$FF800E`): `CFM7..CFM0` (Sub-CPU R/O). Low byte (`$FF800F`): `CFS7..CFS0` (Sub-CPU R/W). |
| `$FF8010-$FF801E` | Communication Command 0-7 | R (8 words) | 16 bytes written by Main-CPU. |
| `$FF8020-$FF802E` | Communication Status 0-7 | R/W (8 words) | 16 bytes read by Main-CPU. |
| `$FF8030` | Timer W/INT3 | R/W | Bits 7-0: `TD7..TD0`. Writing `n` (`1..255`) starts countdown to `0` and triggers INT3 every `(n + 1) * 30.72 us`. Writing `0` disables INT3. Reads back reload value `n`, not current count. |
| `$FF8032` | Interrupt Mask Control | R/W | Bits 6-1: `IEN6..IEN1` (`1` = enable, `0` = mask). Bit 0 unused. |
| `$FF8034` | CD Fader | W (Word) | Hardware CD-DA fader. **Direct access prohibited** when using CD-BIOS; use `FDRSET`/`FDRCHG`. |
| `$FF8036` | CDD Control | R/W | CD drive control (`HOCK`, `DRS`, `DTS`). **Direct access prohibited** when using CD-BIOS. |
| `$FF8038-$FF8040` | CDD Status 0-4 | R (5 words) | 10-byte status packet received from CDD on INT4. **Direct access prohibited** when using CD-BIOS. |
| `$FF8042-$FF804A` | CDD Command 0-4 | W (5 words) | 10-byte command packet sent to CDD. **Direct access prohibited** when using CD-BIOS. |
| `$FF804C-$FF8056` | Font Color / Bit / Data | R/W | Color numeric operation unit (1bpp-to-4bpp VDP tile expander). See `mcd-graphics-and-audio.md`. |
| `$FF8058-$FF8066` | Rotation / Scaling ASIC | R/W | Graphics ASIC registers (2M mode only). See `mcd-graphics-and-audio.md`. |
| `$FF8068-$FF81FE` | Subcode Control & Buffer | R/W | `$FF8068`: Subcode address; `$FF8100-$FF817E`: 64-word (128-byte) Subcode buffer (INT6); `$FF8180-$FF81FE`: Subcode buffer mirror. |

---

## 4. PRG-RAM, Bank Switching, and Sub-CPU Reset

PRG-RAM is 512 KB (4 Mbit) of DRAM owned by the Sub-CPU at `$000000-$07FFFF`.

### Main-CPU Access Protocol
The Main-CPU sees only a 128 KB window at `$020000-$03FFFF` (or `$420000-$43FFFF` in Mode 1). To read or write PRG-RAM from the Main-CPU:
1. Request the Sub-CPU bus by writing `SBRQ = 1` (and keeping `SRES = 1` to pause, or `SRES = 0` to reset) to `$A12001`.
2. Poll `$A12001` until bit 1 (`SBRQ`) reads back `1`, confirming the Sub-CPU has yielded the bus.
3. Select the 128 KB bank (`0-3`) via bits 7-6 (`BK1..BK0`) of `$A12002`:
   - `BK = 00`: `$000000-$01FFFF`
   - `BK = 01`: `$020000-$03FFFF`
   - `BK = 10`: `$040000-$05FFFF`
   - `BK = 11`: `$060000-$07FFFF`
4. Transfer data through `$020000-$03FFFF`.
5. Release the Sub-CPU by clearing `SBRQ = 0` and setting `SRES = 1` in `$A12001`.

### Write Protection (`WP7..WP0`)
Bits 15-8 of `$A12002` (Main-CPU R/W, Sub-CPU R/O) protect the lower PRG-RAM range from Sub-CPU writes in 512-byte (`$200`) increments, up to `$01FDFF` (`WP = $FF` protects `$000000-$01FDFF`; `WP = $00` disables protection). The Mega CD BIOS sets `WP = $2A` (`$000000-$0053FF`) to shield the Sub-CPU exception vectors, CDBIOS ID, and CD System Program from user code bugs.

### Gate Array Forced Reset Sequence
To hard-reset the Gate Array internals (Sub-CPU registers, timers, DMA, rotation ASIC, interrupts, CDD, fader) from the Main-CPU, execute this exact 4-instruction sequence (address and operand sizes are mandatory; any other pattern is ignored):

```asm
    move.w  #$FF00, $A12002
    move.b  #$03, $A12001
    move.b  #$02, $A12001
    move.b  #$00, $A12001
```

---

## 5. Word-RAM Modes, Handshaking, and Priority

Word-RAM is 256 KB (2 Mbit) of shared DRAM configured by bit 2 (`MODE`) of Sub-CPU `$FF8002`. At power-on, Word-RAM starts in **2M mode** assigned to the Main-CPU (`MODE = 0, DMNA = 0, RET = 1`).

### 2M Mode (`MODE = 0`)
One CPU owns all 256 KB at a time. Required for the Graphics ASIC (rotation/scaling).
- **Main-CPU hands Word-RAM to Sub-CPU**: Main-CPU writes `DMNA = 1` (`$A12003`). Poll `$A12003` until `DMNA = 1` and `RET = 0`.
- **Sub-CPU returns Word-RAM to Main-CPU**: Sub-CPU writes `RET = 1` (`$FF8003`). Poll `$FF8003` until `RET = 1` and `DMNA = 0`.
- **Critical Hang Caveat**: If the **Sub-CPU** reads or writes Word-RAM in 2M mode while `RET = 1` (owned by Main-CPU), the Sub-CPU bus hangs permanently and cannot recover without a forced reset from the Main-CPU. Always verify `DMNA = 1` and `RET = 0` before touching `$080000-$0BFFFF`.

### 1M/1M Ping-Pong Mode (`MODE = 1`)
Word-RAM splits into two 128 KB banks (`Word-RAM 0` and `Word-RAM 1`), one owned by each CPU simultaneously.
- `RET = 0`: Main-CPU owns Word-RAM 0 (`$200000-$21FFFF`); Sub-CPU owns Word-RAM 1 (`$0C0000-$0DFFFF`).
- `RET = 1`: Main-CPU owns Word-RAM 1 (`$200000-$21FFFF`); Sub-CPU owns Word-RAM 0 (`$0C0000-$0DFFFF`).
- **Swap Handshake**:
  1. Main-CPU requests a bank swap by writing `DMNA = 1` to `$A12003`. (Writing `0` has no effect.)
  2. Sub-CPU sees `DMNA = 1`, finishes its frame/buffer, and toggles `RET` (`0 -> 1` or `1 -> 0`) in `$FF8003`.
  3. Hardware swaps the banks and automatically clears `DMNA` back to `0`. Main-CPU polls `DMNA == 0` to confirm the swap completed.

### 1M/1M Bitmap-to-Cell Swizzle Views
In 1M/1M mode, hardware provides two translation windows so the Sub-CPU can draw linear 4bpp bitmaps while the Main-CPU DMAs standard 8x8 VDP tiles directly to VRAM:
- **Sub-CPU Dot-Image View (`$080000-$0BFFFF`, 256 KB)**: Exposes the Sub-CPU's 128 KB 1M bank as 1 pixel per byte (lower 4 bits of each byte map to a 4-bit nibble in `$0C0000-$0DFFFF`; upper 4 bits read as `0`). Priority mode (`PM1..PM0`) applies to writes in this region.
- **Main-CPU Cell-Image View (`$220000-$23FFFF`, 128 KB)**: Automatically swizzles the linear bitmap at `$200000-$21FFFF` into VDP 8x8 tile format, partitioned into fixed vertical strip heights:

| Linear Bitmap Source | Cell-Image Destination | Virtual Bitmap Size | VDP Tile Layout |
| :--- | :--- | :--- | :--- |
| `$200000-$20FFFF` | `$220000-$22FFFF` | 512 x 256 dots | 64 x 32 cells (column-major) |
| `$210000-$217FFF` | `$230000-$237FFF` | 512 x 128 dots | 64 x 16 cells |
| `$218000-$21BFFF` | `$238000-$23BFFF` | 512 x 64 dots | 64 x 8 cells |
| `$21C000-$21DFFF` | `$23C000-$23DFFF` | 512 x 32 dots | 64 x 4 cells |
| `$21E000-$21FFFF` | `$23E000-$23FFFF` | 512 x 32 dots | 64 x 4 cells |

### Priority Modes (`PM1..PM0` in `$FF8002`)

| `PM1` | `PM0` | Mode | Behavior (per 4-bit pixel nibble) |
| :--- | :--- | :--- | :--- |
| `0` | `0` | Normal (Off) | All written pixels overwrite destination (including color `0`). |
| `0` | `1` | Underwrite | New pixel writes only where destination pixel is `0`. |
| `1` | `0` | Overwrite | Non-zero new pixels overwrite destination; color `0` pixels are skipped (transparent). |
| `1` | `1` | Prohibited | Do not use. |

In **2M mode**, priority applies only to Graphics ASIC writes to the image buffer (direct Sub-CPU writes act as normal RAM). In **1M/1M mode**, priority applies to Sub-CPU writes to the dot-image area (`$080000-$0BFFFF`).

---

## 6. Inter-CPU Communication Registers

Both CPUs share a 16-bit flag register (`$A1200E` / `$FF800E`) and two 16-byte register banks:
- **Main -> Sub**: `CFM7..CFM0` (`$A1200E` high byte, R/W on Main, R/O on Sub) + 8 Command words (`$A12010-$A1201E` / `$FF8010-$FF801E`).
- **Sub -> Main**: `CFS7..CFS0` (`$FF800F` low byte, R/W on Sub, R/O on Main) + 8 Status words (`$A12020-$A1202E` / `$FF8020-$FF802E`).

### Synchronization Caveat
If the Main-CPU and Sub-CPU read and write the communication registers at the exact same instant, a multi-bit read can return a torn mix of old and new data (single-bit flag polling is safe). Use a strict two-phase handshake:
1. Main-CPU writes parameters to `$A12010-$A1201E`, then sets a command ID or request bit in `$A1200E`.
2. Sub-CPU polls `$FF800E` until it changes, reads `$FF8010-$FF801E`, executes the command, writes results to `$FF8020-$FF802E`, and sets an acknowledge bit/value in `$FF800F`.
3. Main-CPU polls `$A1200F` for acknowledgment, reads `$A12020-$A1202E`, then clears `$A1200E` to close the transaction.

---

## 7. Sub-CPU Interrupts and Timer

Sub-CPU interrupts are gated by `$FF8032` (`IEN6..IEN1`, bits 6-1) in addition to the 68000 SR interrupt mask.

| Level | Vector | Source | Trigger Condition | User Availability |
| :--- | :--- | :--- | :--- | :--- |
| **Level 1** | `$0064` | Graphics ASIC | 2M mode rotation/scaling operation completes | User available (`_level1`) |
| **Level 2** | `$0068` | Main-CPU (`IFL2`) | Main-CPU writes `1` to bit 8 of `$A12000` (recommended during Main V-INT) | **Reserved by CD-SYSTEM**; hook via `_usercall2` |
| **Level 3** | `$006C` | General Timer (`$FF8030`) | Down-counter reaches `0` (`(n + 1) * 30.72 us`, `1 <= n <= 255`) | User available (`_level3`) |
| **Level 4** | `$0070` | CDD | Reception of 10-byte CDD status packet completes | **Reserved by CD-SYSTEM** |
| **Level 5** | `$0074` | CDC (LC8951) | Sector error correction or buffering completes | **Reserved by CD-SYSTEM** |
| **Level 6** | `$0078` | Subcode | 98-byte subcode buffering completes | **Reserved by CD-SYSTEM** |

Because PRG-RAM `$000000-$0000FF` is write-protected by the BIOS, hardware exception vectors jump through the Sub-CPU Jump Table (`$005EE0-$005FFF`). Never overwrite `_level2`, `_level4`, `_level5`, or `_level6` when using CD-BIOS. When patching a 6-byte jump table entry (`jmp $XXXXXXXX`, opcode `$4EF9`), disable interrupts first or write the 32-bit address before writing the `$4EF9` opcode.

---

## 8. CDC and DMA Destinations

The Sanyo LC8951 CD Data Controller (CDC) decodes Mode 1 sectors and transfers data either by CPU polling (`$A12008` / `$FF8008`) or hardware DMA (`$FF800A`). Destination is set in `DD2..DD0` (bits 10-8 of `$FF8004`):

| `DD2..DD0` | Destination | DMA Address (`$FF800A`) Limit | Notes |
| :--- | :--- | :--- | :--- |
| `010` (`2`) | Main-CPU Read | Unused (CPU reads `$A12008`) | Poll `DSR` (bit 14 of `$A12004`) before each word read |
| `011` (`3`) | Sub-CPU Read | Unused (CPU reads `$FF8008`) | Poll `DSR` (bit 14 of `$FF8004`) before each word read; used by BIOS `CDCTRN` |
| `100` (`4`) | PCM Wave RAM DMA | `A12..A3` (`A18..A13` must be `0`) | Transfers into the currently selected 4 KB Wave RAM bank (`WB3..WB0`) |
| `101` (`5`) | PRG-RAM DMA | `A18..A3` (full 512 KB, 8-byte aligned) | Respects `WP7..WP0` write protection |
| `111` (`7`) | Word-RAM DMA | 2M: `A17..A3` (`A18=0`); 1M: `A16..A3` (`A18..A17=0`) | **Sub-CPU must own Word-RAM**; DMA fails if attached to Main-CPU |
| `000`, `001`, `110` | Prohibited | - | Do not set |

Writing to `DD2..DD0` resets the CDC DMA circuit and clears the DMA address register, so always write `$FF8004` before writing `$FF800A`. Wait for `EDT` (bit 15 of `$FF8004`) to confirm DMA completion.

---

## 9. CD-ROM BIOS Calls (`_cdbios`, `_cdboot`, `_buram`)

### Sub-CPU BIOS PRG-RAM Layout

| Address Range | Contents | Notes |
| :--- | :--- | :--- |
| `$000000-$0000FF` | 68000 Exception Vectors | Write-protected; redirects to Jump Table |
| `$000100-$0001FF` | CDBIOS ID | Write-protected |
| `$000200-$0053FF` | CD System Program (BIOS) | Write-protected (`WP = $2A`) |
| `$005400-$005BFF` | System Work RAM | Internal BIOS state |
| `$005C00-$005E7F` | System Heap / Stack | BIOS stack |
| `$005E80-$005EDF` | Common Work Area | Shared BIOS status variables |
| `$005EE0-$005FFF` | **Jump Table** | Dynamic entry points (`_cdbios`, `_cdboot`, `_buram`, `_usercall0-3`, `_level1-6`) |
| `$006000-$00601F` | User Program Header | 11-byte module name (`"MAIN..."`), version, type, user call offsets |
| `$006020-$07FFFF` | User Sub-CPU Program | Loaded SP code and data |

### Calling Convention
Include the standard `cdbios.i` equates rather than hardcoding raw function numbers across BIOS revisions:
1. Load the function ID into `d0.w`.
2. Load scalar arguments into `d1` (or pointer to a parameter table into `a0.l`, and buffer pointer into `a1.l` where required).
3. `jsr _cdbios` (or `_cdboot`, `_buram`).
4. **Clobbered registers**: `d0`, `d1`, `a0`, `a1` are scratch registers unless documented as outputs. All other registers (`d2-d7`, `a2-a6`) are preserved. Status is returned in the carry flag (`cc` = OK/ready, `cs` = error/not ready).

### Core `_cdbios` Functions (Drive, Data Read, CDC, Status, LED)

| Function | Inputs | Purpose & Caveats |
| :--- | :--- | :--- |
| `DRVINIT` | `a0.l -> [startTNO.b, endTNO.b]` | Closes tray and reads TOC (2 s pause after read). Usually `$01, $FF` for all tracks. Bit 7 of `startTNO` auto-plays track 1. |
| `DRVOPEN` | None | Opens the loading tray (Model 1). |
| `ROMREAD` | `a0.l -> [sector.l]` | Starts continuous Mode 1 data read from logical sector. Auto-calls `CDCSTART`; must call `CDCSTOP` to halt. |
| `ROMREADN` | `a0.l -> [sector.l, count.l]` | Reads `count` sectors starting at `sector`, then auto-pauses. |
| `ROMREADE` | `a0.l -> [startSector.l, endSector.l]` | Reads sectors from `startSector` through `endSector`. |
| `ROMSEEK` | `a0.l -> [sector.l]` | Seeks to logical sector and pauses. |
| `CDCSTART` | None | Starts CDC sector decoding from current position (actual read starts 2-4 sectors early). |
| `CDCSTOP` | None | Stops CDC decoding; discards sector currently being buffered. |
| `CDCSTAT` | None | Returns `cc` if a decoded sector is ready in CDC buffer (up to 5 frames buffered), `cs` if empty. |
| `CDCREAD` | None | Prepares next buffered sector for transfer; returns `cc` if ready (`d0.l` = 4-byte sector header `mm:ss:ff:mode` in BCD). |
| `CDCTRN` | `a0.l` = dest buffer, `a1.l` = 4-byte header buffer | Transfers 2,048-byte sector via Sub-CPU read (`DD = 011`). Advances `a0` by `$800` on success. |
| `CDCACK` | None | Signals end of sector transfer to CDC. **Mandatory** after every `CDCTRN` or DMA transfer. |
| `CDBCHK` | None | Returns `cc` if previous BIOS command was accepted, `cs` if busy. |
| `CDBSTAT` | `a0.l` = status buffer | Copies CD-BIOS/CDD status block (status code, track, time, disc flags). |
| `CDBTOCREAD` | `d1.w` = track number | Returns track start time (`mm:ss:ff` BCD) and track type (bit 7 = data track). |
| `LEDSET` | `d1.w` = LED mode | Controls front-panel Green/Red LEDs (`LEDDISCIN`, `LEDACCESS`, `LEDREADY`, `LEDSTANDBY`). |

For CD-DA music (`MSC*`) and fader (`FDR*`) `_cdbios` calls, see `mcd-graphics-and-audio.md`.

### Standard Sector Read Loop (Sub-CPU)
1. Call `ROMREADN` with `[start_sector.l, sector_count.l]`.
2. Loop per sector:
   - Poll `CDCSTAT` until `cc` (sector buffered).
   - Set `$FF8004` destination (`DD = 011` for `CDCTRN`, or `101`/`111`/`100` + `$FF800A` for DMA).
   - Call `CDCREAD` and verify the returned BCD frame/time header matches the expected sector (retry on mismatch, because `CDCSTART` begins 2-4 sectors early).
   - Transfer data with `CDCTRN` (or wait for `EDT = 1` on DMA).
   - Call `CDCACK` to free the CDC buffer slot.

### `_cdboot` Functions
Used by custom loaders or multi-disc swaps to validate discs:
- `CBTINIT`: Initializes boot system and cancels pending boot.
- `CBTINT`: Calls boot interrupt manager (must be invoked from Level 2 handler during boot check).
- `CBTOPENDISC` / `CBTOPENSTAT`: Requests tray open and polls completion.
- `CBTCHKDISC` / `CBTCHKSTAT`: Checks disc type (`0` = no disc, `1` = music, `2` = CD-ROM, `3` = mixed, `4` = game system, `5` = game data, `6` = game boot, `7` = game disc).

### `_buram` Functions (Internal & Cartridge Backup RAM)
Backup RAM stores save files in blocks (1 block = `$40` bytes normal mode, or `$20` bytes in data-protected mode where BIOS mirrors/checksums each block). Filenames are 11 ASCII characters (`0-9`, `A-Z`, `_`) followed by a `$00` terminator.

| Function | Inputs | Outputs / Notes |
| :--- | :--- | :--- |
| `BRMINIT` | `a0.l` = `$640`-byte scratch RAM, `a1.l` = 12-byte string buffer | Must be called first. Keep scratch RAM intact across all `BRM*` calls. `cc` = formatted (`d0.w` = size `$2000-$100000`); `cs` = error (`d1.w`: `0` = no RAM, `1` = unformatted, `2` = other format). |
| `BRMSTAT` | `a1.l` = 12-byte string buffer | `d0.w` = free blocks, `d1.w` = file count. Negative values indicate unformatted RAM. |
| `BRMSERCH` | `a0.l -> [filename.11, 0.b]` | `cc` = found (`d0.w` = blocks, `d1.b` = mode `0` normal / `-1` protected, `a0.l` = start addr); `cs` = not found. |
| `BRMREAD` | `a0.l -> [filename.11, 0.b]`, `a1.l` = dest buffer | Reads file into `a1`. Returns `cc`/`cs`, `d0.w` = blocks, `d1.b` = mode. |
| `BRMWRITE` | `a0.l -> [filename.11, flag.b, blocks.w]`, `a1.l` = src data | `flag`: `$00` normal (64 B/block), `$FF` protected (32 B/block). Files > 8 KB require Backup RAM cartridge. |
| `BRMDEL` | `a0.l -> [filename.11, 0.b]` | Deletes file; `cc` = deleted, `cs` = not found. |
| `BRMFORMAT` | None | Initializes directory and formats Backup RAM. Call `BRMINIT` first. |
| `BRMDIR` | `a0.l` = pattern/params, `a1.l` = dest buffer | Lists matching filenames and block sizes. |
| `BRMVERIFY` | `a0.l -> [filename.11, flag.b, blocks.w]`, `a1.l` = src data | Compares written file against `a1` buffer (`cc` = match, `cs` = mismatch). |

### User Call Hooks (`_usercall0` through `_usercall3`)
The CD-SYSTEM invokes four 6-byte Jump Table entries defined by the SP User Header at `$006000`:
- `_usercall0`: One-time initialization routine, called before Level 2 interrupts are enabled.
- `_usercall1`: Main loop entry (`_usermode` passed in `d0.w`); on `rts`, BIOS waits for the next Level 2 interrupt and calls `_usercall1` again.
- `_usercall2`: Level 2 interrupt user callback, invoked after CD-SYSTEM completes its own Level 2 work.
- `_usercall3`: User-defined entry, never called automatically by the BIOS.

---

## 10. Disc Layout and Boot Security

Mega CD game discs follow Yellow Book Mode 1 (2,048 bytes/sector) for Track 01 and Red Book CD-DA for Tracks 02-99 (each audio track must be at least 4 seconds long).

### Track 01 System Area (Sectors 0-15)

| Sector(s) | Byte Offset | Contents | Details |
| :--- | :--- | :--- | :--- |
| **Sector 0** | `$000-$0FF` | **System ID** | `$000`: 16-byte disc identifier (`"SEGADISCSYSTEM  "` for bootable game disc, `"SEGADATADISC    "` for data-only disc). `$010`: Volume name/version/type. `$020`: System name/version. `$030`: IP disc offset (`$200`), IP load size (typically `$600`), IP entry/work. `$040`: SP disc offset (2048-byte aligned, lower 11 bits `0`), SP load size, SP entry/work. |
| **Sector 0** | `$100-$1FF` | **Disc ID** | Matches Mega Drive ROM header layout: `$100` hardware (`"SEGA MEGA DRIVE "` or `"SEGA GENESIS    "`), `$110` copyright/date, `$120` domestic title, `$150` overseas title, `$180` product code (`GM T-XXXXX -XX`), `$190` I/O codes, `$1F0` region code (`J`, `U`, `E`; space prohibited). |
| **Sector 0** | `$200-$7FF` | **Initial Program (IP)** | Main-CPU bootstrap code + region-specific Sega security block. Loaded into Main Work RAM (`$FF0000`) by Boot ROM. |
| **Sectors 1-15** | `$0800-$7FFF` | **System Program (SP)** | Up to 30 KB of Sub-CPU bootstrap/driver code loaded to PRG-RAM `$006000`. (Larger SPs can reside past the ISO-9660 Volume Descriptor.) |
| **Sector 16+** | `$8000+` | **ISO-9660 Volume Descriptor & Files** | Primary Volume Descriptor (`VD = 1`, `"CD001"`), path tables, root directory, and game files. |

### Boot Sequence and Region Lock
1. On power-on, the Mega CD Boot ROM initializes the Sub-CPU, reads Sector 0, and verifies `"SEGADISCSYSTEM  "` and the region-specific encrypted security block embedded in IP (Japan, USA, and Europe BIOSes each require their matching security code).
2. Boot ROM loads **IP** into Main Work RAM and **SP** into Sub-CPU PRG-RAM (`$006000`), then hands control to IP on Main-CPU and SP (`_usercall0`) on Sub-CPU.
3. IP and SP establish their communication handshake and load the main application from the ISO-9660 filesystem.

---

## 11. Critical Hardware Caveats

1. **Sub-CPU Word-RAM hang in 2M mode**: Accessing `$080000-$0BFFFF` from Sub-CPU when `MODE = 0` and `RET = 1` locks the Sub-CPU bus permanently until a Main-CPU forced reset. Always poll `DMNA == 1` and `RET == 0` first.
2. **No `BSET`/`BCLR` on `$A12000` or `$FF8006`**: Read-modify-write bit instructions malfunction on Main-CPU BUSREQ/RESET and Sub-CPU CDC Register Data. Use `MOVE.B` / `MOVE.W` instead.
3. **Never touch CDD or Fader directly when using BIOS**: Writing `$FF8034-$FF804A` directly collides with the BIOS Level 4 CDD interrupt handler and corrupts drive state. Always use `_cdbios` (`MSC*`, `ROM*`, `FDR*`).
4. **Always call `CDCACK` after every sector read**: Skipping `CDCACK` leaks a CDC buffer slot; after 5 sectors the CDC stalls.
5. **Check sector headers on `CDCREAD`**: `CDCSTART` begins decoding 2-4 sectors early, so always verify the BCD `mm:ss:ff` header before copying a sector into RAM.
6. **Communication flag tearing**: Never rely on simultaneous multi-bit read/write of `$A1200E`/`$FF800E`. Use single-bit or phased handshakes.
7. **PRG-RAM access requires BUSREQ/SRES**: Main-CPU reads/writes to `$020000-$03FFFF` fail or corrupt memory unless `SBRQ = 1` is acknowledged (or `SRES = 0`).
8. **Level 2 sync discipline**: Trigger Sub-CPU INT2 (`IFL2 = 1`) from Main-CPU V-INT so BIOS CDD/fader polling runs at a steady 50/60 Hz cadence.
9. **Odd-byte peripherals on Sub-CPU**: Both internal Backup RAM (`$FE0000-$FE3FFF`) and RF5C164 PCM (`$FF0000-$FF3FFF`) are wired to the lower data bus (odd addresses only). Word accesses must account for ignored even bytes.
