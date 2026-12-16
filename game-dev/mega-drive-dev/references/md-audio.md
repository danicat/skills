# Mega Drive / Genesis Audio Hardware Reference

The Mega Drive audio subsystem pairs a dedicated Zilog Z80 CPU (3.58 MHz NTSC / 3.55 MHz PAL) with two sound generators: a Yamaha YM2612 (OPN2) 6-channel FM synthesizer with 8-bit PCM DAC support, and a Texas Instruments SN76489 Programmable Sound Generator (PSG) integrated inside the VDP.

Run your audio driver on the Z80. The 68000 can write to both chips directly, but doing so stalls the main CPU on YM2612 busy waits and risks bus contention.

---

## 1. Sound Architecture and Bus Rules

### Hardware Specifications

| Component | NTSC Clock | PAL Clock | Capabilities |
| :--- | :--- | :--- | :--- |
| **Z80 Sub-CPU** | 3.579545 MHz | 3.546893 MHz | 8 KB dedicated Sound RAM (`$0000-$1FFF`), 32 KB banked window into 68K space |
| **YM2612 (OPN2)** | 7.670454 MHz (68K clock) | 7.600489 MHz (68K clock) | 6 FM channels (4 operators each), stereo L/R panning, 1 LFO, 2 timers, Ch6 8-bit DAC |
| **SN76489 PSG** | 3.579545 MHz (Z80 clock) | 3.546893 MHz (Z80 clock) | 3 square-wave tone channels, 1 noise channel (periodic/white), 4-bit attenuation, mono |

### Memory Maps (Z80 vs 68000)

| Resource | Z80 Address | 68000 Address | Access Rules |
| :--- | :--- | :--- | :--- |
| **Z80 Sound RAM (8 KB)** | `$0000-$1FFF` (mirrored `$2000-$3FFF`) | `$A00000-$A01FFF` | 68K must hold Z80 BUSREQ; **byte access only** from 68K |
| **YM2612 Part I Address / Status** | `$4000` | `$A04000` | Write: register index (Ch 1-3 & globals). Read: status register |
| **YM2612 Part I Data** | `$4001` | `$A04001` | Write: register data (Ch 1-3 & globals). Do not read for status |
| **YM2612 Part II Address** | `$4002` | `$A04002` | Write: register index (Ch 4-6). Do not read for status |
| **YM2612 Part II Data** | `$4003` | `$A04003` | Write: register data (Ch 4-6). Do not read for status |
| **Z80 Bank Register** | `$6000` (`$6000-$60FF`) | `$A06000` | Write bit 0 nine times serially (A15 first, A23 last) to set 32 KB bank |
| **SN76489 PSG** | `$7F11` | `$C00011` | Write-only byte port. Memory-mapped (do **not** use Z80 `OUT ($7F)`) |
| **68K Bank Window (32 KB)** | `$8000-$FFFF` | Prohibited (`$A08000-$A0FFFF`) | Z80 reads/writes 68K ROM/RAM through selected bank; 68K must never access |

> **Manual Erratum (PSG Port):** Some editions of the Sega Genesis Sound Software Manual contain Master System example code using Z80 I/O `OUT ($7F)`. On Mega Drive, the PSG is **memory-mapped** at `$7F11` (Z80) and `$C00011` (68000).

### 68000 Control of the Z80 (`$A11100` / `$A11200`)

The 68000 controls the Z80 through two word-aligned control registers (bit 8 of a word write, or bit 0 of a byte write to the even address):

| Register | Bit | Write | Read |
| :--- | :--- | :--- | :--- |
| **`$A11100` (Z80 BUSREQ)** | D8 (word) / D0 (byte) | `1` (`$0100`): Request Z80 bus<br>`0` (`$0000`): Release Z80 bus | `0`: 68K owns Z80 bus (Z80 halted)<br>`1`: Z80 is running (bus busy) |
| **`$A11200` (Z80 RESET)** | D8 (word) / D0 (byte) | `0` (`$0000`): Assert Z80 reset<br>`1` (`$0100`): Release Z80 reset | Write-only |

**Z80 Startup and Program Load Sequence:**
1. Assert BUSREQ: write `$0100` to `$A11100`.
2. Release RESET: write `$0100` to `$A11200` (required so Z80 SRAM is accessible).
3. Wait until bit 0 of byte `$A11100` (or bit 8 of word `$A11100`) reads `0`.
4. Copy the Z80 driver into `$A00000-$A01FFF` using **byte writes only**.
5. Assert RESET: write `$0000` to `$A11200` (clears Z80 and YM2612; hold for at least 26 microseconds).
6. Release BUSREQ: write `$0000` to `$A11100`.
7. Release RESET: write `$0100` to `$A11200` (Z80 starts executing from `$0000`).

### Z80 Bank Register (`$6000`)

The Z80 accesses the 68000 address space in 32 KB windows mapped to Z80 `$8000-$FFFF`. Set the 9-bit bank address (corresponding to 68000 address lines `A15` through `A23`) by writing bit 0 of `$6000` nine times in sequence, shifting LSB first:

| Write # | 1st | 2nd | 3rd | 4th | 5th | 6th | 7th | 8th | 9th |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **68K Address Bit** | `A15` | `A16` | `A17` | `A18` | `A19` | `A20` | `A21` | `A22` | `A23` |

- **Z80 Interrupt:** The Z80 receives only the VDP vertical interrupt (VInt), asserted once per frame (16.67 ms NTSC / 20 ms PAL) for roughly 1 scanline (~64 microseconds).
- **Bus-Contention Rules (68K I/O and Interrupts):**
  - **Controller I/O (`$A100xx`) hazard:** If the 68000 accesses `$A100xx` immediately before the Z80 enters a 68K bus cycle, the Z80 bus cycle can be truncated and corrupt data. Always assert Z80 BUSREQ before reading `$A100xx`, or synchronize accesses so the Z80 is not reading the 68K bus.
  - **Interrupt-during-BUSREQ hazard:** If the 68000 main loop acquires Z80 BUSREQ and an interrupt handler (such as VInt reading joypads) releases BUSREQ before returning, the main loop will corrupt Z80 RAM when it resumes. Disable 68K interrupts while holding Z80 BUSREQ, or track nested BUSREQ state.
  - **68K access to YM2612:** The 68000 must acquire Z80 BUSREQ before touching `$A04000-$A04003`.
  - **Shared PSG access:** Both CPUs can write to the PSG at any time without BUSREQ, but software must coordinate access so writes do not interleave mid-command.

---

## 2. YM2612 (OPN2) FM Synthesizer

The YM2612 provides 6 FM channels split across two register banks:
- **Part I (`$4000` address / `$4001` data):** Global registers (`$22-$2B`) and FM Channels 1-3 (`$30-$B6`).
- **Part II (`$4002` address / `$4003` data):** FM Channels 4-6 (`$30-$B6`). Global registers do not exist in Part II.

### Status Register and Busy Polling

Reading **`$4000`** (`$A04000` from 68K) returns the status byte:

| Bit | Flag | Meaning |
| :--- | :--- | :--- |
| **D7** | `BUSY` | `1` = YM2612 is busy processing the previous write; `0` = ready for next write |
| **D6-D2** | Unused | Always `0` |
| **D1** | `OVERFLOW B` | `1` = Timer B has overflowed (when Timer B Enable is set in `$27`) |
| **D0** | `OVERFLOW A` | `1` = Timer A has overflowed (when Timer A Enable is set in `$27`) |

> **Critical Rule (Always Poll `$4000`):** Never read `$4001`, `$4002`, or `$4003` to check the busy flag. On discrete YM2612 chips (Model 1 VA0-VA6), only `$4000` returns live status; reading `$4001-$4003` returns a decaying latch of the last `$4000` read, causing drivers to misread busy state and drop writes or hang. Although later integrated YM3438 ASICs (Model 1 VA7 / Model 2 / Model 3) mirror live status across `$4000-$4003`, always poll `$4000` (`$A04000`) only.

**Write Protocol:**
1. Poll `$4000` until bit 7 is `0`.
2. Write the register index to `$4000` (Part I) or `$4002` (Part II).
3. Wait for the address-write delay (at least 17 FM clock cycles, ~2.2 microseconds; usually satisfied by Z80 instruction overhead).
4. Write the register value to `$4001` (Part I) or `$4003` (Part II).
5. Poll `$4000` bit 7 (or wait ~83 FM clock cycles, ~10.8 microseconds) before the next write.

### Global Registers (Part I Only, `$22-$2B`)

| Reg | Bit Layout | Function |
| :--- | :--- | :--- |
| **`$22`** | `D3`: `LFO EN`, `D2-D0`: `LFO FREQ` | Global LFO enable (`1` = on) and frequency (`D7-D4` unused) |
| **`$24`** | `D7-D0`: `TIMER A[9:2]` | Timer A upper 8 bits (write `$24` before `$25`) |
| **`$25`** | `D1-D0`: `TIMER A[1:0]` | Timer A lower 2 bits (`D7-D2` unused) |
| **`$26`** | `D7-D0`: `TIMER B[7:0]` | Timer B 8-bit counter |
| **`$27`** | `D7-D6`: `CH3 MODE`, `D5`: `RST B`, `D4`: `RST A`, `D3`: `EN B`, `D2`: `EN A`, `D1`: `LD B`, `D0`: `LD A` | Channel 3 mode and Timer A/B control |
| **`$28`** | `D7-D4`: `OP4..OP1`, `D2-D0`: `CH` | Key On (`1`) / Key Off (`0`) per operator (`D3` unused) |
| **`$2A`** | `D7-D0`: `DAC DATA` | 8-bit unsigned PCM sample (replaces Ch6 when DAC enabled) |
| **`$2B`** | `D7`: `DAC EN` | `1` = Ch6 outputs DAC; `0` = Ch6 outputs FM (`D6-D0` unused) |

#### LFO Frequency (`$22`, bits 2-0)

The LFO is triply enabled: global enable in `$22` bit 3, per-channel sensitivity (`AMS`/`FMS`) in `$B4-$B6`, and per-operator `AM` enable in `$60-$6E`.

| `LFO FREQ` | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Frequency (Hz)** | 3.98 | 5.56 | 6.02 | 6.37 | 6.88 | 9.63 | 48.1 | 72.2 |

#### Timers A and B (`$24-$27`)

Neither timer generates a CPU interrupt; poll bits 0 and 1 of `$4000` to detect overflow.

- **Timer A (10-bit, `$24` high / `$25` low):**
  - Period = `144 * (1024 - TA) / Fm` (approx. `18.77 us * (1024 - TA)` NTSC; `18.95 us * (1024 - TA)` PAL).
  - Range: `0.0188 ms` (`TA = 1023`) to `19.22 ms` (`TA = 0`) on NTSC.
- **Timer B (8-bit, `$26`):**
  - Period = `2304 * (256 - TB) / Fm` (approx. `300.4 us * (256 - TB)` NTSC; `303.1 us * (256 - TB)` PAL).
  - Range: `0.300 ms` (`TB = 255`) to `76.9 ms` (`TB = 0`) on NTSC.
- **Timer Control Bits (`$27`, bits 5-0):**
  - `LOAD A/B` (bits 0-1): `1` starts counting; `0` stops.
  - `ENABLE A/B` (bits 2-3): `1` latches overflow into `$4000` status bit; `0` cycles silently without setting flag.
  - `RESET A/B` (bits 4-5): writing `1` clears the `$4000` overflow flag; writing `0` has no effect.

#### Channel 3 Mode (`$27`, bits 7-6)

Only **Channel 3** supports per-operator frequency modes (Channel 6 does not, despite misstatements in early Sega manuals).

| D7 | D6 | Mode | Behavior |
| :---: | :---: | :--- | :--- |
| `0` | `0` | **Normal** | All 4 operators share Ch3 frequency (`$A2/$A6`) |
| `0` | `1` | **Special (Ch3 Extended)** | Each operator uses an independent frequency register (`$A2/$A6`, `$A8-$AE`) |
| `1` | `0` | **CSM (Composite Sine Mode)** | Same 4 independent frequencies as Special mode, plus Timer A overflow auto-triggers Ch3 Key On/Off (used for formant/speech synthesis) |
| `1` | `1` | **Illegal / Unused** | Do not use |

#### Key On / Key Off (`$28`)

Always written to Part I (`$4000/$4001`), even for Channels 4-6.

| `CH[2:0]` (bits 2-0) | `000` (0) | `001` (1) | `010` (2) | `100` (4) | `101` (5) | `110` (6) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **FM Channel** | Ch 1 | Ch 2 | Ch 3 | Ch 4 | Ch 5 | Ch 6 |

Bits 7-4 control Operators 4, 3, 2, and 1 respectively (`$F0 | ch` keys all four operators on; `$00 | ch` keys all four off). Values `011` (3) and `111` (7) are invalid.

---

### Per-Operator Registers (`$30-$9E`, Part I & Part II)

Each operator register group spans 12 active addresses: `Base + OperatorOffset + ChannelOffset`.
- **ChannelOffset (bits 1-0):** `+0` = Ch 1/4, `+1` = Ch 2/5, `+2` = Ch 3/6 (`+3` is unused).
- **OperatorOffset (bits 3-2) -- Hardware Slot Order Warning:**

| Offset | Hardware Operator | Common Pitfall |
| :--- | :--- | :--- |
| **`+0`** (`$x0, $x1, $x2`) | **Operator 1 (S1)** | Matches Sega manual |
| **`+4`** (`$x4, $x5, $x6`) | **Operator 3 (S3)** | Sega's 1992 manual mislabels this as OP2 |
| **`+8`** (`$x8, $x9, $xA`) | **Operator 2 (S2)** | Sega's 1992 manual mislabels this as OP3 |
| **`+C`** (`$xC, $xD, $xE`) | **Operator 4 (S4)** | Matches Sega manual |

| Base | Bit Layout | Function |
| :--- | :--- | :--- |
| **`$30+`** | `D6-D4`: `DT1`, `D3-D0`: `MUL` | Detune (`DT1`) and frequency multiplier (`MUL`; `D7` unused) |
| **`$40+`** | `D6-D0`: `TL` | Total Level attenuation (`0` = loudest, `127` = silent; ~0.75 dB/step; `D7` unused) |
| **`$50+`** | `D7-D6`: `RS`, `D4-D0`: `AR` | Rate Scaling (`RS`) and Attack Rate (`AR`, `0-31`; `D5` unused) |
| **`$60+`** | `D7`: `AM`, `D4-D0`: `D1R` | LFO Amplitude Modulation enable (`AM`) and First Decay Rate (`0-31`; `D6-D5` unused) |
| **`$70+`** | `D4-D0`: `D2R` | Secondary Decay Rate / Sustain Rate (`0-31`; `0` = hold sustain forever; `D7-D5` unused) |
| **`$80+`** | `D7-D4`: `D1L`, `D3-D0`: `RR` | First Decay Level (`D1L`, `0-15`, ~3 dB/step; `15` = 93 dB) and Release Rate (`RR`, `0-15`) |
| **`$90+`** | `D3`: `EN`, `D2`: `ATK`, `D1`: `ALT`, `D0`: `HLD` | SSG-EG envelope generator (`0` = standard ADSR; bit 3 = enable; `D7-D4` unused) |

**Key Operator Details:**
- **`MUL` (`$30+` bits 3-0):** `0` multiplies by `0.5` (one octave down); `1-15` multiply by `1x-15x`.
- **`DT1` (`$30+` bits 6-4):** Bit 6 is sign (`0` = positive, `1` = negative); bits 5-4 are magnitude (`0-3`). Both `000` and `100` apply zero detune.
- **`TL` (`$40+` bits 6-0):** Changing `TL` on carrier ("slot") operators changes channel volume; changing `TL` on modulator operators changes timbre/brightness.
- **`RS` (`$50+` bits 7-6):** Scales envelope speed with pitch (`FinalRate = 2 * Rate + floor(KC / 2^(3 - RS))`, where `KC` is the 5-bit key code from Block + upper F-Number bits). Higher notes decay faster.
- **`SSG-EG` (`$90+` bits 3-0):** Undocumented in Sega's manual ("set to 0"), but functional on YM2612/YM3438 silicon. When `EN` (bit 3) = `1`, `ATK` (bit 2) inverts the envelope, `ALT` (bit 1) alternates direction each cycle, and `HLD` (bit 0) holds the final level after one cycle. Set `AR = 31` for crisp repeating waveforms.

---

### Per-Channel Registers (`$A0-$B6`, Part I & Part II)

Channel offset: `+0` = Ch 1/4, `+1` = Ch 2/5, `+2` = Ch 3/6.

| Base | Bit Layout | Function |
| :--- | :--- | :--- |
| **`$A0+`** | `D7-D0`: `F-NUM[7:0]` | Frequency Number lower 8 bits |
| **`$A4+`** | `D5-D3`: `BLOCK`, `D2-D0`: `F-NUM[10:8]` | Octave (`BLOCK`, `0-7`) and Frequency Number upper 3 bits (`D7-D6` unused) |
| **`$A8-$AA`** | `D7-D0`: `CH3 SUPP F-NUM[7:0]` | Ch3 Special/CSM supplementary F-Num low (Part I only) |
| **`$AC-$AE`** | `D5-D3`: `CH3 BLOCK`, `D2-D0`: `CH3 F-NUM[10:8]` | Ch3 Special/CSM supplementary Block + F-Num high (Part I only; `D7-D6` unused) |
| **`$B0+`** | `D5-D3`: `FEEDBACK`, `D2-D0`: `ALGORITHM` | OP1 self-feedback (`0` = off, `1-7` = increasing) and operator topology (`D7-D6` unused) |
| **`$B4+`** | `D7`: `L`, `D6`: `R`, `D5-D4`: `AMS`, `D2-D0`: `FMS` | Stereo output (`L`/`R`, `1` = on) and LFO AM/FM sensitivity (`D3` unused) |

> **Critical Write Order (Frequency Registers):** Always write the **high byte (`$A4+` or `$AC+`) first**, then the **low byte (`$A0+` or `$A8+`)**. Writing `$A4+` latches the value into a temporary buffer; writing `$A0+` commits all 14 bits atomically.

#### Frequency Formula and Ch3 Special Mode Mapping

`F-Num = round((144 * f_note * 2^(20 - Block)) / Fm)` where `Fm` is the 68K clock (7,670,454 Hz NTSC / 7,600,489 Hz PAL).

In **Channel 3 Special / CSM Mode** (`$27` bit 6 or 7 set), the four operators map to frequency registers in non-sequential hardware order (Sega's 1992 manual lists these incorrectly):

| Ch3 Operator | High Byte (write 1st) | Low Byte (write 2nd) |
| :--- | :---: | :---: |
| **Operator 1 (S1)** | `$AD` | `$A9` |
| **Operator 2 (S2)** | `$AE` | `$AA` |
| **Operator 3 (S3)** | `$AC` | `$A8` |
| **Operator 4 (S4)** | `$A6` | `$A2` |

#### Algorithms (`$B0+`, bits 2-0)

Carriers (output slots) are shown in brackets `[ ]`. Operator 1 always accepts optional self-feedback (`$B0+` bits 5-3).

| Alg | Operator Topology | Carriers (Volume Control) | Typical Uses |
| :---: | :--- | :--- | :--- |
| **0** | `1 -> 2 -> 3 -> [4]` | OP4 | Distorted guitar, punchy synth bass |
| **1** | `(1 + 2) -> 3 -> [4]` | OP4 | Harp, PSG-like leads |
| **2** | `(1 + (2 -> 3)) -> [4]` | OP4 | Bass, electric guitar, brass, piano |
| **3** | `((1 -> 2) + 3) -> [4]` | OP4 | Strings, acoustic guitar, chimes |
| **4** | `(1 -> [2]) + (3 -> [4])` | OP2, OP4 | Flute, bells, drums, chorus voices |
| **5** | `1 -> ([2] + [3] + [4])` | OP2, OP3, OP4 | Brass, organ |
| **6** | `(1 -> [2]) + [3] + [4]` | OP2, OP3, OP4 | Xylophone, vibraphone, drums, organ |
| **7** | `[1] + [2] + [3] + [4]` | OP1, OP2, OP3, OP4 | Additive synthesis, pipe organ, 4-note chords in Ch3 Special mode |

#### LFO Sensitivity (`$B4+`)

- **`AMS` (bits 5-4, AM depth in dB):** `0` = 0 dB, `1` = 1.4 dB, `2` = 5.9 dB, `3` = 11.8 dB.
- **`FMS` (bits 2-0, FM depth in % of a semitone):** `0` = 0%, `1` = +/-3.4%, `2` = +/-6.7%, `3` = +/-10%, `4` = +/-14%, `5` = +/-20%, `6` = +/-40%, `7` = +/-80%.

### Channel 6 DAC (8-bit PCM Playback)

Setting bit 7 of **`$2B`** to `1` switches Channel 6 from FM to DAC mode. Writing unsigned 8-bit PCM samples (`$00-$FF`, silence/center at `$80`) to **`$2A`** streams audio directly to the internal 9-bit DAC.

- **Panning:** Channel 6's `L`/`R` bits in Part II register **`$B6`** still control stereo output for the DAC. No other Ch6 FM registers affect DAC output.
- **Software Timing:** The YM2612 has no sample FIFO or DMA for PCM. The Z80 must write `$2A` at a fixed sample rate using cycle-counted loops (or Timer A/B polling). Select register `$2A` once on `$4000` and stream consecutive bytes to `$4001` to avoid resending the address byte between samples (unless interleaving FM updates).

---

## 3. SN76489 PSG

The SN76489 is integrated inside the VDP and accessed as a single write-only byte port: **`$7F11`** from the Z80 or **`$C00011`** from the 68000. It has 3 square-wave tone channels (Ch 0-2, called Tone 1-3 in Sega docs) and 1 noise channel (Ch 3).

### Latch / Data Byte Protocol

| Byte Type | D7 | D6 | D5 | D4 | D3 | D2 | D1 | D0 | Purpose |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Latch / Data** | `1` | `C1` | `C0` | `T` | `D3` | `D2` | `D1` | `D0` | Select channel (`C1:C0`), type (`T`), and write low 4 bits |
| **Data (2nd byte)** | `0` | - | `D9` | `D8` | `D7` | `D6` | `D5` | `D4` | Write upper 6 bits to the currently latched register |

- **Channel (`C1:C0`):** `00` = Tone 1, `01` = Tone 2, `10` = Tone 3, `11` = Noise.
- **Type (`T`):** `0` = Frequency / Noise control; `1` = Attenuation (volume).

### Tone Channels (10-bit Period)

Write two bytes to set a tone channel's 10-bit divider `n` (`d9..d0`):
1. **First byte (Latch):** `1 | C1 | C0 | 0 | d3 | d2 | d1 | d0`
2. **Second byte (Data):** `0 | 0 | d9 | d8 | d7 | d6 | d5 | d4`

**Frequency Formula:**
`f = N / (32 * n)` where `N = 3,579,545 Hz` (NTSC) or `3,546,893 Hz` (PAL), and `n` is `1` to `1023`.
- Higher `n` produces lower pitch (lowest NTSC pitch at `n = 1023` is ~109.3 Hz).
- `n = 0` or `n = 1` outputs a constant DC level (useful for rough 4-bit PSG PCM via rapid attenuation modulation).

### Noise Channel (`C1:C0 = 11`, `T = 0`)

Single-byte write: `1 | 1 | 1 | 0 | 0 | FB | NF1 | NF0`

| Field | Value | Effect |
| :--- | :---: | :--- |
| **`FB` (bit 2)** | `0` | **Periodic noise** (metallic, low-frequency buzzing pulse) |
| **`FB` (bit 2)** | `1` | **White noise** (hiss, percussion, explosions) |
| **`NF1:NF0` (bits 1-0)** | `00` | `Clock / 2` (highest fixed pitch, ~`N / 512`) |
| | `01` | `Clock / 4` (medium fixed pitch, ~`N / 1024`) |
| | `10` | `Clock / 8` (lowest fixed pitch, ~`N / 2048`) |
| | `11` | **Tone 3 linked:** Noise shift register clocks at Tone 3's output frequency (allows pitched metallic bass or swept jet/wind effects; mute Tone 3's attenuator if you only want the noise output) |

Writing to the noise control register resets the internal 16-bit LFSR shift register.

### Attenuation (`T = 1`)

Single-byte write: `1 | C1 | C0 | 1 | A3 | A2 | A1 | A0`

| `A3:A0` | `$0` | `$1` | `$2` | `$3` | `$4` | `$5` | `$6` | `$7` | `$8` | `$9` | `$A` | `$B` | `$C` | `$D` | `$E` | `$F` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Attenuation** | 0 dB (max) | 2 dB | 4 dB | 6 dB | 8 dB | 10 dB | 12 dB | 14 dB | 16 dB | 18 dB | 20 dB | 22 dB | 24 dB | 26 dB | 28 dB | **Off** |

**Power-On / Pause Silence Sequence:** Write the 4 bytes `$9F, $BF, $DF, $FF` to `$7F11` (or `$C00011`) to mute all four PSG channels immediately.

---

## 4. Practical Driver Caveats and Hardware Revisions

### Z80 Wait States and 68K Bus Arbitration

- Whenever the Z80 reads or writes its 68K bank window (`$8000-$FFFF`), the bus arbiter must request the 68000 bus. Each banked access stalls the Z80 for roughly 3.3 Z80 cycles on average (and stalls the 68000 for roughly 11 68K cycles), with exact latency depending on 68K instruction alignment and DRAM refresh cycles.
- Keep hot driver state, FM patch tables, and temporary PCM buffers in Z80 Sound RAM (`$0000-$1FFF`), which has zero wait states when the 68K is not holding BUSREQ.

### 68K DMA Stalling Z80 ROM Reads (DAC Jitter)

- During a 68K-to-VDP DMA transfer (ROM/RAM to VRAM/CRAM/VSRAM), the VDP takes exclusive ownership of the 68000 bus.
- If the Z80 attempts to read PCM samples from cartridge ROM (`$8000-$FFFF`) while a 68K DMA is active, the Z80 is stalled until DMA finishes (or, on some early board revisions, suffers bus glitches). This stretches sample intervals and causes audible **DAC jitter** (crackling/buzzing at 60 Hz during VBlank DMAs).
- **Mitigations:**
  1. **Buffer PCM in Z80 RAM:** Read PCM chunks from ROM into a ring buffer in Z80 RAM outside VBlank (or in small bursts), and stream `$2A` strictly from Z80 RAM during VBlank DMA.
  2. **Halt Z80 during DMA:** If not streaming DAC, assert Z80 BUSREQ before triggering VDP DMA and release it afterward (Sega's official recommendation for maximum bus safety on early revisions).
  3. **Avoid reading `$A00000-$A0FFFF` from 68K during DMA:** Never mix Z80 bus accesses with active VDP DMA.

### YM2612 Write Delays

- Even without polling `$4000`, the YM2612 needs ~17 FM cycles after an address write (`$4000`/`$4002`) and ~83 FM cycles after a data write (`$4001`/`$4003`).
- On the Z80 (3.58 MHz vs 7.67 MHz FM clock), 83 FM cycles equals ~39 Z80 T-states. A `BIT 7, (IX+0)` / `JR NZ` polling loop on `$4000` is the safest approach and works identically across all console revisions.
- Never write back-to-back to `$A04000-$A04003` from the 68000 without polling `$A04000` bit 7; the 68000 is fast enough to overrun the YM2612 with consecutive `MOVE.B` instructions.

### Model 1 (YM2612) vs Model 2 / ASIC (YM3438) Differences

| Behavior | Model 1 VA0-VA6 (Discrete YM2612) | Model 1 VA7 / Model 2 / Model 3 (YM3438 ASIC) | Driver Impact |
| :--- | :--- | :--- | :--- |
| **9-bit DAC "Ladder Effect"** | Non-linear resistor ladder doubles the step between `-1` and `0`, adding audible crossover distortion / grit to quiet decays | Redesigned CMOS DAC removes crossover distortion; cleaner noise floor, softer quiet tails | Mix quiet pads/reverbs carefully; tracks relying on YM2612 grit sound cleaner/thinner on Model 2 |
| **Busy Flag Port Decoding** | Only **`$4000`** returns live status; `$4001-$4003` return a decaying latch of the last `$4000` read | All four ports (`$4000-$4003`) mirror live status | **Always poll `$4000` (`$A04000`) only** |
| **DAC Time-Slot Hold** | Short pulse per channel slot in TDM output | Holds DAC sample across the slot window | Slight tonal difference on raw PCM playback |
| **Audio Filtering & Stereo** | Headphone jack is stereo; mono RF/AV out on Model 1; stronger low-pass filtering on later VA revisions | Stereo on AV out; harsher/different op-amp filtering on early Model 2 | Test FM + PSG balance on both Model 1 and Model 2 hardware |

### NTSC vs PAL Timing

- **VInt-driven music:** Running a music tick on Z80 VInt plays 16.7% slower on 50 Hz PAL than 60 Hz NTSC unless you run a 6-tick-per-5-frame accumulator (run 2 ticks every 5th PAL frame) or use separate tempo tables.
- **YM2612 Timer-driven music:** Timer A/B periods scale only with the master clock (~0.9% difference between NTSC 7.67 MHz and PAL 7.60 MHz), so timer-driven drivers keep consistent tempo across regions without tempo tables.
