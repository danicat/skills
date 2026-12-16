# Mega Drive / Genesis Architecture, Memory Map, and I/O Reference

This reference covers the Motorola 68000 main CPU, memory map, cartridge header, TMSS unlock sequence, SRAM and SSF2 bank switching, Z80 bus arbitration, controller I/O protocols, interrupts, and hardware version detection for the Sega Mega Drive / Genesis (16-bit mode).

## 1. Main CPU and Clock Specifications

The Mega Drive uses a dual-CPU architecture: a Motorola 68000 as the main processor and a Zilog Z80 as the sound co-processor.

| Component | NTSC (Japan / USA) | PAL (Europe) | Notes |
| :--- | :--- | :--- | :--- |
| Master clock | 53.693175 MHz | 53.203424 MHz | All clocks derive from this oscillator |
| 68000 CPU clock | 7.670454 MHz (MCLK / 7) | 7.600489 MHz (MCLK / 7) | 16-bit data bus, 24-bit address bus, big-endian |
| Z80 CPU clock | 3.579545 MHz (MCLK / 15) | 3.546895 MHz (MCLK / 15) | 8-bit data bus, 16-bit address bus, little-endian |
| Frame rate | ~59.92 Hz (262 lines) | ~49.70 Hz (313 lines) | VInt fires once per frame (~16.7 ms NTSC, ~20.1 ms PAL) |
| Work RAM (68000) | 64 KB (`$FF0000-$FFFFFF`) | 64 KB (`$FF0000-$FFFFFF`) | Mirrored across `$E00000-$FFFFFF` |
| Sound RAM (Z80) | 8 KB (`$0000-$1FFF` Z80) | 8 KB (`$0000-$1FFF` Z80) | Mapped at `$A00000-$A01FFF` in 68000 space |

**68000 alignment rule**: Word (`16-bit`) and long-word (`32-bit`) accesses must target even addresses. Reading or writing a word or long-word at an odd address triggers an Address Error exception (vector 3, `$00000C`).

**Unmapped bus hang**: Production consoles do not assert `DTACK` (Data Transfer Acknowledge) for prohibited or unmapped address ranges. Any 68000 read or write to an unmapped address hangs the CPU permanently until hard reset.

---

## 2. 68000 Memory Map

| Address Range | Size | Target | Notes |
| :--- | :--- | :--- | :--- |
| `$000000-$3FFFFF` | 4 MB | Cartridge ROM / SRAM | Standard ROM up to 4 MB; `$200000-$3FFFFF` can map SRAM or banked ROM |
| `$400000-$9FFFFF` | 6 MB | Reserved / Expansion | Sega CD, 32X, or unmapped (hangs 68000 if no hardware responds) |
| `$A00000-$A0FFFF` | 64 KB | Z80 address space | Requires Z80 `BUSREQ` before access (see Section 5) |
| `$A10000-$A1001F` | 32 B | System I/O registers | Version register, controller ports 1, 2, and Expansion |
| `$A10020-$A10FFF` | - | Prohibited | Do not access |
| `$A11000-$A11001` | 2 B | Memory Mode register | Bit 8: `0` = ROM mode (production), `1` = D-RAM devkit refresh mode |
| `$A11100-$A11101` | 2 B | Z80 `BUSREQ` | Bit 8 (or byte bit 0): `1` = request bus, `0` = release bus |
| `$A11200-$A11201` | 2 B | Z80 `RESET` | Bit 8 (or byte bit 0): `0` = assert reset, `1` = release reset |
| `$A13000-$A130FF` | 256 B | Cartridge `/TIME` region | SRAM control (`$A130F1`) and SSF2 bank registers (`$A130F3-$A130FF`) |
| `$A14000-$A14003` | 4 B | TMSS security register | Write `'SEGA'` (`$53454741`) on hardware version `>= 1` |
| `$A14100-$A14101` | 2 B | TMSS ROM bank switch | Bit 0: `0` = TMSS OS ROM, `1` = Cartridge ROM (set by boot ROM) |
| `$C00000-$C0001F` | 32 B | VDP and PSG ports | Data (`$C00000`), Control (`$C00004`), HV (`$C00008`), PSG (`$C00011`) |
| `$C00020-$DFFFFF` | - | VDP mirrors / Prohibited | Avoid mirrors; `$C00020-$DFFFFF` partially mirrors VDP with gaps |
| `$E00000-$FEFFFF` | - | Work RAM mirrors | Mirrors `$FF0000-$FFFFFF`; always use `$FF0000-$FFFFFF` |
| `$FF0000-$FFFFFF` | 64 KB | 68000 Work RAM | Main RAM; stack typically grows downward from `$000000` (wraps to `$FFFFFE`) |

---

## 3. Cartridge Vector Table, ROM Header, and TMSS

### 68000 Vector Table (`$000000-$0000FF`)

The first 256 bytes of ROM hold 64 big-endian 32-bit vectors. Key entries:

| Offset | Vector | Purpose |
| :--- | :--- | :--- |
| `$000000` | Initial SSP | Initial Supervisor Stack Pointer (commonly `$00000000` or `$00FFFE00`) |
| `$000004` | Initial PC | Program entry point after reset |
| `$000008-$00003C` | CPU exceptions | Bus Error, Address Error, Illegal Instruction, Zero Divide, CHK, TRAPV, Privilege, Trace, Line-A, Line-F |
| `$000068` | Level 2 Auto-Vector | External Interrupt (`ExtInt`, TH pin transition on I/O port) |
| `$000070` | Level 4 Auto-Vector | Horizontal Interrupt (`HInt`, scanline counter) |
| `$000078` | Level 6 Auto-Vector | Vertical Interrupt (`VInt`, start of VBlank) |
| `$000080-$0000BC` | `TRAP #0` to `#15` | Software trap handlers |

### Standard Cartridge Header (`$000100-$0001FF`)

Sega's boot ROM (TMSS) and emulators inspect the 256-byte header starting at `$000100`. Pad unused character fields with ASCII spaces (`$20`).

| Offset | Size | Field | Format / Required Value |
| :--- | :--- | :--- | :--- |
| `$0100` | 16 B | Console name | `'SEGA MEGA DRIVE '` or `'SEGA GENESIS    '` (TMSS checks `'SEGA'` at `$0100`) |
| `$0110` | 16 B | Copyright and date | `'(C)SEGA YYYY.MMM'` or `'(C)T-XX YYYY.MMM'` |
| `$0120` | 48 B | Domestic title | ASCII (or Shift-JIS), space-padded |
| `$0150` | 48 B | Overseas title | ASCII, space-padded |
| `$0180` | 14 B | Serial and revision | `'GM XXXXXXXX-XX'` (`GM` = game, `AI` = educational) |
| `$018E` | 2 B | ROM checksum | 16-bit sum of all big-endian words from `$000200` to ROM end |
| `$0190` | 16 B | I/O device support | Space-padded codes: `J` = 3-button pad, `6` = 6-button pad, `K` = keyboard, `M` = mouse, `R` = RS232C, `C` = CD-ROM |
| `$01A0` | 8 B | ROM address range | Two 32-bit addresses: start (`$00000000`) and end (e.g., `$000FFFFF` for 1 MB) |
| `$01A8` | 8 B | Work RAM range | Fixed: `$00FF0000`, `$00FFFFFF` |
| `$01B0` | 12 B | External RAM info | If unused: 12 spaces (`$20`). If SRAM present: see below |
| `$01BC` | 12 B | Modem info | Space-padded if unused |
| `$01C8` | 40 B | Memo / Reserved | Fill with spaces (`$20`) |
| `$01F0` | 16 B | Region support | Space-padded combination of `J` (Japan), `U` (USA), `E` (Europe) |

**External RAM header format (`$01B0-$01BB`)**:
- `$01B0-$01B1`: `'RA'` (`$52, $41`)
- `$01B2`: `%1x1yz000` where `x` = preservation (`1` = battery-backed non-volatile, `0` = volatile) and `yz` = bus width (`11` = odd bytes D7-D0, `10` = even bytes D15-D8, `00` = 16-bit word, `01` = serial EEPROM)
- `$01B3`: `%abc00000` where `abc` = device type (`001` = SRAM, `010` = EEPROM)
- `$01B4-$01B7`: 32-bit SRAM start address (e.g. `$00200001`)
- `$01B8-$01BB`: 32-bit SRAM end address (e.g. `$00203FFF` for 8 KB odd-byte SRAM)

Example for an 8 KB battery-backed odd-byte SRAM cartridge:
```asm
    dc.b 'RA', %11111000, %00100000    ; $F8, $20
    dc.l $00200001, $00203FFF
```

### TMSS (Trademark Security System) Unlock

Hardware revision 1 and later (Model 1 VA6+, Model 2, Model 3, Nomad) include TMSS. On boot, the TMSS BIOS checks for `'SEGA'` at `$000100` (or `$000101`), displays `"PRODUCED BY OR UNDER LICENSE FROM SEGA ENTERPRISES LTD."`, maps the cartridge, and jumps to the cartridge entry point.

Before your code touches any VDP port (`$C00000-$C00009`), it must unlock the VDP by writing `'SEGA'` (`$53454741`) to `$A14000` if the hardware version is non-zero. On revision 0 consoles (no TMSS), `$A14000` is unmapped and writing to it can lock the bus. Always check `$A10001` first:

```asm
    move.b  $A10001, d0         ; Read hardware version register
    andi.b  #$0F, d0            ; Isolate VER3..VER0
    beq.s   .skip_tmss          ; Version 0 has no TMSS
    move.l  #'SEGA', $A14000    ; Unlock VDP on version >= 1
.skip_tmss:
    tst.w   $C00004             ; Optional: verify VDP responds and clear latch
```

---

## 4. Cartridge SRAM and SSF2 Bank Switching

### Standard Cartridge SRAM

Sega's standard backup RAM maps into `$200000-$3FFFFF`, usually wired to the odd byte lane (`D7-D0`) only:
- **8 KB (64 Kbit)**: odd addresses `$200001-$203FFF`
- **32 KB (256 Kbit)**: odd addresses `$200001-$20FFFF`

For cartridges up to 2 MB (`$000000-$1FFFFF`), SRAM is permanently visible at `$200001+` without bank switching. For cartridges larger than 2 MB, ROM overlaps `$200000-$3FFFFF` and SRAM is toggled via the `/TIME` control register at `$A130F1` (byte write):

| `$A130F1` Bit | Meaning |
| :--- | :--- |
| Bit 0 | `0` = map ROM at `$200000-$3FFFFF`; `1` = map SRAM at `$200000-$3FFFFF` |
| Bit 1 | `0` = SRAM writable; `1` = SRAM write-protected (read-only) |

Typical sequence for ROMs larger than 2 MB:
1. Write `$01` to `$A130F1` (enable SRAM, writable).
2. Read or write odd bytes in `$200001-$203FFF` using byte instructions (`move.b`, `movep.w` / `movep.l`). Never execute code from `$200000-$3FFFFF` while SRAM is mapped.
3. Write `$00` to `$A130F1` (restore ROM mapping) before returning to ROM code above `$200000`.

**Official Sega SRAM reliability caveats**:
- Factory-new SRAM contents are undefined (often `$FF`, but not guaranteed). Always validate a magic signature and checksum on boot and initialize SRAM when invalid.
- Never store critical save headers or checksums in the very first address (`$200001`) or very last address (`$203FFF` / `$20FFFF`). Power-off voltage decay has the highest chance of corrupting boundary addresses.

### SSF2 Bank Switching Mapper (ROMs > 4 MB)

Standard 68000 cartridge space caps at 4 MB (`$000000-$3FFFFF`). The official Sega SSF2 mapper (introduced for *Super Street Fighter II* and supported by modern flashcarts and emulators) splits the 4 MB region into eight 512 KB slots controlled by odd-byte write-only registers at `$A130F1-$A130FF`:

| Register | 68000 Address Slot | Size | Power-On Default Bank |
| :--- | :--- | :--- | :--- |
| `$A130F1` | `$000000-$07FFFF` (or SRAM enable) | 512 KB | Bank 0 (fixed on original SSF2; SRAM control on hybrid carts) |
| `$A130F3` | `$080000-$0FFFFF` | 512 KB | Bank 1 |
| `$A130F5` | `$100000-$17FFFF` | 512 KB | Bank 2 |
| `$A130F7` | `$180000-$1FFFFF` | 512 KB | Bank 3 |
| `$A130F9` | `$200000-$27FFFF` | 512 KB | Bank 4 |
| `$A130FB` | `$280000-$2FFFFF` | 512 KB | Bank 5 |
| `$A130FD` | `$300000-$37FFFF` | 512 KB | Bank 6 |
| `$A130FF` | `$380000-$3FFFFF` | 512 KB | Bank 7 |

Writing a 6-bit page index (`$00-$3F`) to a slot register maps that 512 KB ROM page into the slot, supporting up to 32 MB of ROM. Keep the bank-switching routine in Slot 0 (`$000000-$07FFFF`) or Work RAM (`$FF0000-$FFFFFF`) so the CPU does not pull the rug out from under its own instruction fetch.

---

## 5. Z80 Bus Arbitration and 68K-Z80 Caveats

### Z80 Memory Map and 68000 View

| Z80 Address | 68000 Address | Size | Target |
| :--- | :--- | :--- | :--- |
| `$0000-$1FFF` | `$A00000-$A01FFF` | 8 KB | Z80 Sound RAM (mirrored at `$2000-$3FFF` on Z80) |
| `$4000-$4003` | `$A04000-$A04003` | 4 B | YM2612 FM synthesizer (`A0/D0` Part I, `A1/D1` Part II) |
| `$6000` | `$A06000` | 1 B | 9-bit serial bank register (bit 0 shifted 9 times, LSB first, selecting 68K `A15..A23`) |
| `$7F11` | `$C00011` (68K) | 1 B | SN76489 PSG (Z80 writes `$7F11`; 68K writes `$C00011`) |
| `$8000-$FFFF` | Prohibited from 68K | 32 KB | Banked 32 KB window into 68000 memory space |

### Bus Arbitration Registers (`$A11100` and `$A11200`)

Both `$A11100` (`BUSREQ`) and `$A11200` (`RESET`) respond to word writes (bit 8 active: `$0100` / `$0000`) or byte writes to the even address (bit 0 active: `$01` / `$00`). Word writes are standard in Sega documentation.

| Register | Write `$0100` (Bit 8 = 1) | Write `$0000` (Bit 8 = 0) | Read Bit 8 (`$A11100` byte bit 0) |
| :--- | :--- | :--- | :--- |
| `$A11100` (`BUSREQ`) | Request Z80 bus (halt Z80) | Release Z80 bus (resume Z80) | `0` = 68K owns Z80 bus; `1` = Z80 still active |
| `$A11200` (`RESET`) | Release Z80 reset (run) | Assert Z80 reset (hold reset) | Write-only (do not rely on read value) |

**Standard Z80 access sequence (loading a Z80 driver or writing Z80 RAM)**:
```asm
    move.w  #$0100, $A11100     ; 1. Request Z80 bus
    move.w  #$0100, $A11200     ; 2. Ensure Z80 is out of reset (required to grant bus)
.wait_z80:
    btst    #0, $A11100         ; 3. Poll bit 0 of even byte (bit 8 of word)
    bne.s   .wait_z80           ;    Loop while 1 (Z80 still holds bus)

    ; 4. Copy Z80 program/data to $A00000-$A01FFF using BYTE writes only

    move.w  #$0000, $A11200     ; 5. Assert Z80 reset (if restarting driver)
    ; Wait at least ~26 Z80 cycles (~56 68K cycles, e.g. small dbra loop)
    move.w  #$0000, $A11100     ; 6. Release Z80 bus
    move.w  #$0100, $A11200     ; 7. Release Z80 reset so Z80 boots from $0000
```

If you only need to read or write Z80 RAM without restarting the Z80 driver, omit steps 5 and 7: request `BUSREQ`, wait for bit 0 to clear, perform byte accesses, and write `$0000` to `$A11100` to resume the Z80.

### Critical 68K-Z80 Caveats

1. **Byte access only to Z80 space**: The Z80 data bus is 8 bits wide. Always use `move.b` when reading or writing `$A00000-$A01FFF` or `$A04000-$A04003`. Word writes to Z80 RAM write only the upper byte and drop the lower byte.
2. **Z80 must be out of reset to grant `BUSREQ`**: On power-on, `$A11200` is asserted (Z80 in reset). Writing `$0100` to `$A11100` while `$A11200` is `$0000` will not release the bus on all hardware revisions until `$A11200` is set to `$0100`.
3. **Never switch the Z80 bank register from the 68000**: Official Sega errata (Correction to Manual p. 77) state that writing `$A06000` from the 68000 does not reliably set the Z80 bank register. Always perform the 9 serial writes to `$6000` from Z80 code.
4. **Assert `BUSREQ` before 68000 accesses to `$A100xx` (I/O ports)**: Per Sega's Complement Manual (§5.1), if the 68000 reads or writes `$A100xx` immediately before a Z80 bus cycle into 68000 ROM (`$8000-$FFFF`), the Z80 bus cycle can be truncated and read corrupted data. Wrap controller polling in `BUSREQ` (`$A11100 = $0100` ... `$0000`) when the Z80 streams PCM from ROM.
5. **Disable interrupts while holding `BUSREQ` in main code**: Per Sega's Complement Manual (§5.5), if main code requests `BUSREQ` and a `VInt` fires, polls controllers, and releases `BUSREQ`, main code will resume writing Z80 RAM while the Z80 is running, corrupting Z80 RAM. Mask interrupts (`ori #$0700, sr` or disable VInt) around main-loop Z80 bus locks.
6. **Assert `BUSREQ` during 68K-to-VDP DMA**: If the Z80 reads 68000 ROM (`$8000-$FFFF`) while the VDP is running a 68K-to-VDP DMA, bus contention corrupts the DMA transfer or stalls the audio driver. Pause the Z80 with `BUSREQ` before starting ROM/RAM-to-VDP DMA on early revisions (Model 1 VA0-VA6).
7. **Read YM2612 busy flag only from `$4000`**: Per Sega's Complement Manual (§5.5), reading the FM status register from `$4001` (`$A04001`) instead of `$4000` (`$A04000`) can return false "not busy" status on some YM2612 chips and lock up sound playback.

---

## 6. Hardware Version Register and System I/O Ports

### Hardware Version Register (`$A10001`)

Read-only byte at `$A10001` (word read at `$A10000` returns the version byte in the lower 8 bits).

| Bit | Name | Value `0` | Value `1` |
| :--- | :--- | :--- | :--- |
| 7 | `MODE` | Domestic (Japan) | Overseas (USA / Europe) |
| 6 | `VMOD` | NTSC (60 Hz, 7.67 MHz) | PAL (50 Hz, 7.60 MHz) |
| 5 | `DISK` | Expansion unit (Sega CD / FDD) connected | Not connected |
| 4 | `RSV` | Reserved | Reserved |
| 3-0 | `VER3..0` | `$0` = Rev 0 (no TMSS) | `$1-$F` = TMSS present (must write `'SEGA'` to `$A14000`) |

### I/O Port Register Map (`$A10001-$A1001F`)

Both byte access (at the odd address) and word access (at the even address, where only the lower byte is meaningful) are valid.

| Odd Address | Even Word | Register | Access | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `$A10001` | `$A10000` | `VERSION` | R | Hardware region, video standard, and TMSS revision |
| `$A10003` | `$A10002` | `DATA1` | R/W | Controller Port 1 parallel data |
| `$A10005` | `$A10004` | `DATA2` | R/W | Controller Port 2 parallel data |
| `$A10007` | `$A10006` | `DATA3` | R/W | Expansion Port parallel data |
| `$A10009` | `$A10008` | `CTRL1` | R/W | Controller Port 1 direction and `TH` interrupt enable |
| `$A1000B` | `$A1000A` | `CTRL2` | R/W | Controller Port 2 direction and `TH` interrupt enable |
| `$A1000D` | `$A1000C` | `CTRL3` | R/W | Expansion Port direction and `TH` interrupt enable |
| `$A1000F` | `$A1000E` | `TxDATA1` | R/W | Port 1 serial transmit data |
| `$A10011` | `$A10010` | `RxDATA1` | R | Port 1 serial receive data |
| `$A10013` | `$A10012` | `S-CTRL1` | R/W | Port 1 serial mode and status |
| `$A10015` | `$A10014` | `TxDATA2` | R/W | Port 2 serial transmit data |
| `$A10017` | `$A10016` | `RxDATA2` | R | Port 2 serial receive data |
| `$A10019` | `$A10018` | `S-CTRL2` | R/W | Port 2 serial mode and status |
| `$A1001B` | `$A1001A` | `TxDATA3` | R/W | Expansion Port serial transmit data |
| `$A1001D` | `$A1001C` | `RxDATA3` | R | Expansion Port serial receive data |
| `$A1001F` | `$A1001E` | `S-CTRL3` | R/W | Expansion Port serial mode and status |

### `DATA`, `CTRL`, and `S-CTRL` Bit Layouts

**`DATA` (`$A10003`, `$A10005`, `$A10007`)**:

| Bit 7 | Bit 6 | Bit 5 | Bit 4 | Bit 3 | Bit 2 | Bit 1 | Bit 0 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `PD7` (unused) | `PD6` (`TH`) | `PD5` (`TR`) | `PD4` (`TL`) | `PD3` (Right) | `PD2` (Left) | `PD1` (Down) | `PD0` (Up) |

**`CTRL` (`$A10009`, `$A1000B`, `$A1000D`)**:

| Bit 7 | Bit 6 | Bit 5 | Bit 4 | Bit 3 | Bit 2 | Bit 1 | Bit 0 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `INT` | `PC6` (`TH`) | `PC5` (`TR`) | `PC4` (`TL`) | `PC3` | `PC2` | `PC1` | `PC0` |

- `INT`: `0` = `TH` external interrupt disabled, `1` = `TH` high-to-low transition triggers Level 2 External Interrupt (also requires VDP Reg #11 `IE2 = 1`).
- `PC6..PC0`: `0` = Input, `1` = Output. For standard 3-button and 6-button controllers, write `$40` (`%0100_0000`) to `CTRL` so `TH` (bit 6) is output and bits 5-0 are inputs.

**`S-CTRL` (`$A10013`, `$A10019`, `$A1001F`)**:

| Bit 7 | Bit 6 | Bit 5 | Bit 4 | Bit 3 | Bit 2 | Bit 1 | Bit 0 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `BPS1` | `BPS0` | `SIN` | `SOUT` | `RINT` | `RERR` (R) | `RRDY` (R) | `TFUL` (R) |

- `BPS1:0` baud rate: `00` = 4800, `01` = 2400, `10` = 1200, `11` = 300 bps.
- `SIN`: `0` = `TR` parallel, `1` = `TR` serial in. `SOUT`: `0` = `TL` parallel, `1` = `TL` serial out.

---

## 7. Controller Reading Protocols (3-Button and 6-Button)

All controller buttons are **active-low** (`0` = pressed, `1` = released). Initialize each controller port once at boot by writing `$40` to `CTRL1` (`$A10009`) and `CTRL2` (`$A1000B`), and `$40` to `DATA1` (`$A10003`) and `DATA2` (`$A10005`) so `TH` idles high.

### 3-Button Controller Protocol

A 3-button pad uses a 74HC157 multiplexer controlled by `TH` (bit 6 of `DATA`).

| Step | Write to `DATA` | Wait | Bit 5 | Bit 4 | Bit 3 | Bit 2 | Bit 1 | Bit 0 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `$40` (`TH = 1`) | 2-3 `nop` | `C` | `B` | `Right` | `Left` | `Down` | `Up` |
| 2 | `$00` (`TH = 0`) | 2-3 `nop` | `Start` | `A` | `0` | `0` | `Down` | `Up` |

**Identification**: When `TH = 0`, bits 3 and 2 are wired to ground (`00`), distinguishing a Sega Genesis pad from an unconnected port (`11`) or Master System 2-button pad.

```asm
; Read Port 1 (3-button) -> returns active-high byte in d0: [Start A C B R L D U]
; Wrap with Z80 BUSREQ if Z80 accesses 68K ROM
read_pad1_3btn:
    lea     $A10003, a0
    move.b  #$40, (a0)          ; TH = 1
    nop
    nop
    move.b  (a0), d0            ; d0 = ?1CBRLDU
    move.b  #$00, (a0)          ; TH = 0
    nop
    nop
    move.b  (a0), d1            ; d1 = ?0SA00DU
    move.b  #$40, (a0)          ; Leave TH = 1 idle
    andi.b  #$3F, d0            ; d0 = 00CBRLDU
    andi.b  #$30, d1            ; d1 = 00SA0000
    lsl.b   #2, d1              ; d1 = SA000000
    or.b    d1, d0              ; d0 = SACBRLDU (active-low)
    not.b   d0                  ; Invert to active-high (1 = pressed)
    rts
```

### 6-Button Controller Protocol

A 6-button controller extends the 3-button protocol with an internal state machine that counts rapid `TH` high-to-low transitions. If `TH` stays idle for ~1.5 ms, an internal timeout resets the counter back to Step 1, keeping 6-button pads fully compatible with 3-button games.

| Pulse | Write to `DATA` | Bit 5 | Bit 4 | Bit 3 | Bit 2 | Bit 1 | Bit 0 | Meaning |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | `$40` (`TH = 1`) | `C` | `B` | `Right` | `Left` | `Down` | `Up` | Standard 3-button read |
| 2 | `$00` (`TH = 0`) | `Start` | `A` | `0` | `0` | `Down` | `Up` | Standard 3-button read |
| 3 | `$40` (`TH = 1`) | `C` | `B` | `Right` | `Left` | `Down` | `Up` | Advance state machine |
| 4 | `$00` (`TH = 0`) | `Start` | `A` | `0` | `0` | `Down` | `Up` | Advance state machine |
| 5 | `$40` (`TH = 1`) | `C` | `B` | `Right` | `Left` | `Down` | `Up` | Advance state machine |
| 6 | `$00` (`TH = 0`) | `Start` | `A` | `0` | `0` | `0` | `0` | **6-button signature**: bits 3-0 are all `0` |
| 7 | `$40` (`TH = 1`) | `C` | `B` | `Mode` | `X` | `Y` | `Z` | **Extra buttons** in bits 3-0 (active-low) |
| 8 | `$00` (`TH = 0`) | `Start` | `A` | `1` | `1` | `1` | `1` | Optional confirmation: bits 3-0 are all `1` |
| Idle | `$40` (`TH = 1`) | - | - | - | - | - | - | Return `TH` high; wait >1.5 ms before next poll |

On a 3-button pad, Pulse 6 returns `00DU` in bits 3-0 (where `Down` and `Up` are `11` when unpressed, never both `0` on a healthy pad), so testing `(pulse6 & $0F) == 0` reliably detects a 6-button pad.

### Controller Timing and Hardware Caveats

- **TH settle delay**: After toggling `TH` (`$40` / `$00`), wait at least 2 `nop` instructions (8 CPU cycles, ~1.04 us) before reading `DATA`. Reading immediately on the next instruction can sample stale multiplexer outputs on long extension cables or third-party pads.
- **6-button timeout window**: Complete Pulses 1 through 8 within ~1.1 ms (easy in a tight routine, which takes ~15-20 us), and never poll a 6-button pad more than once every ~1.6 ms (polling once per `VInt` at 16.7 ms / 20.1 ms is always safe). If polled too quickly, the state machine will not have reset and button reads will shift out of phase.
- **Simultaneous opposite directions**: Per Sega's Complement Manual (p. 19), worn rubber membranes or heavy pressure can close `Up+Down` or `Left+Right` at the same time. Always sanitize directional input (for example, cancel opposing pairs or give one direction precedence) so movement math never divides by zero or wraps.

---

## 8. Interrupts

The Mega Drive uses 68000 auto-vectored interrupts at three priority levels. Interrupts are masked in the 68000 Status Register (`SR` bits 10-8: `$2700` masks all, `$2500` allows VInt only, `$2300` allows VInt + HInt, `$2000` allows all).

| Interrupt | 68000 Level | Vector | Enable Bit | Trigger Timing |
| :--- | :---: | :---: | :--- | :--- |
| Vertical Interrupt (`VInt`) | Level 6 (highest) | `$000078` | VDP Reg #1 bit 5 (`IE0 = 1`) | Start of VBlank (line 224 in V28, line 240 in V30) |
| Horizontal Interrupt (`HInt`) | Level 4 | `$000070` | VDP Reg #0 bit 4 (`IE1 = 1`) | Right before HBlank on every `(Reg #10 + 1)` active scanlines |
| External Interrupt (`ExtInt`) | Level 2 (lowest) | `$000068` | VDP Reg #11 bit 3 (`IE2 = 1`) + I/O `CTRL` bit 7 (`INT = 1`) | High-to-low edge on port `TH` pin (light gun, modem, link cable) |

### Interrupt Programming Rules

- **`HInt` counter reload (VDP Reg #10)**: Writing `$00` to Reg #10 fires `HInt` on every active scanline; `$01` fires every 2nd line; `$N` fires every `(N + 1)` lines. The counter reloads automatically at the end of VBlank and whenever it underflows during active display.
- **VDP control-port atomicity**: If `HInt` or `VInt` writes to `$C00004` while main code is halfway through a two-word VDP address write (or DMA setup), the VDP command latch will be corrupted. Either keep all VDP writes inside `VInt`/`HInt`, or mask interrupts around main-loop VDP command sequences.
- **Interrupt acknowledgment**: The 68000 automatically acknowledges `VInt` and `HInt` during the interrupt acknowledge cycle (no explicit VDP register write is required to clear them). Always save and restore all modified CPU registers (`movem.l`) and return with `rte`.
- **PAL timing difference**: On PAL systems (`$A10001` bit 6 = `1`), `VInt` fires every ~20 ms (50 Hz) instead of ~16.7 ms (60 Hz). Adjust frame-driven physics and music tempo tables when `VMOD = 1`; YM2612 hardware timers are unaffected by the 50/60 Hz frame rate difference (only ~0.9% clock difference).
