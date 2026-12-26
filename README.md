# TesseraGrid for KIM Uno

<!-- hbu-portfolio-badges -->
[![Release](https://img.shields.io/github/v/release/HoneyBadgerUniverseLLC/TesseraGrid_KIMUno?include_prereleases)](https://github.com/HoneyBadgerUniverseLLC/TesseraGrid_KIMUno/releases) [![License](https://img.shields.io/github/license/HoneyBadgerUniverseLLC/TesseraGrid_KIMUno)](https://github.com/HoneyBadgerUniverseLLC/TesseraGrid_KIMUno/blob/main/LICENSE)
<!-- /hbu-portfolio-badges -->

[Project Wiki](https://github.com/HoneyBadgerUniverseLLC/TesseraGrid_KIMUno/wiki)

A deliberately tiny TesseraGrid port for the KIM Uno and KIM-1. Written in
NMOS 6502 assembly, using the standard monitor routines rather than altering
the KIM Uno firmware. It computes every generation on the target, not on the
host PC. MIT licensed, as with the rest of TesseraGrid.

**500 bytes of program code** in $0200–$03F3. Both 8×8 boards (128 bytes)
and 13 bytes of workspace occupy $0020–$00AC. No second kilobyte, EEPROM,
added RAM, floating-point library, display extension, or external processing
is required. The 6502 stack and KIM monitor's normal workspace remain reserved.

## Release 0.1.1 — hardware qualified

[Download the release](https://github.com/HoneyBadgerUniverseLLC/TesseraGrid_KIMUno/releases/tag/v0.1.1).

| Reference | Description |
|---|---|
| [6502 assembly source](src/tessera.asm) | Complete MIT-licensed implementation |
| [Full assembler listing](docs/assembly/tessera-kim.lst) | Addresses, machine bytes, instructions and symbols (500 bytes) |
| [Keypad-only assembler listing](docs/assembly/tessera-keypad.lst) | Compact 370-byte version |
| [Manual hex entry sheet](docs/assembly/TesseraGrid-KIMUno-Manual-Entry.txt) | Keypad-only machine bytes by address |
| [Hardware qualification](HARDWARE-QUALIFICATION.md) | Physical KIM Uno results, test scope and limitations |
| [Physical qualification log](docs/validation/physical-kim-uno.log) | Six Golly cases, 145 matching frames |
| [Physical recorded frames](tests/fixtures/kim-uno-hardware-2026-12-17.json) | Actual device output in machine-readable form |
| [Golly reference frames](tests/fixtures/golly-8x8.json) | Independently generated reference data |

## Modes

- $0200: KIM keypad and six-digit LED display.
- $0203: serial teleprinter mode, showing the full 8×8 grid.
- Conway B3/S23 and HighLife B36/S23, with toroidal edges.
- Step one generation at a time and watch actual cells evolve.
- Glider, blinker, block, clear, and cell editing.

The six digits represent **GG RR MM** in hexadecimal:

- GG: generation modulo 256.
- RR: row 00–07 in Conway, 80–87 in HighLife.
- MM: eight live/dead cells of the selected row, bit 7 (left) to bit 0 (right).

For example, initial glider row 1 reads 00 01 20, because the live cell is at column 2.

| Key | Action |
|---|---|
| 0–7 | Toggle selected row's column 0–7 |
| 8 | Advance one generation |
| 9 | Next row |
| A | Previous row |
| B | Load glider |
| C | Load blinker |
| D | Load 2×2 block |
| E | Clear |
| F | Switch Conway / HighLife |
| ST | Stop and return to monitor |

Preset keys reset the generation counter, but retain rule and selected row.
Switching rules retains the board and generation count. In serial mode the
header is GG RR, then 8 lines of dots and hashes. Both modes start with a
glider in Conway mode.

## Build on macOS

Install 64tass (e.g. Homebrew), Python 3; then:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
make test
```

- build/tessera-kim.bin: raw binary, load at $0200
- build/tessera-kim.ptp: checksummed KIM monitor ASCII paper tape
- build/tessera-kim.lst: annotated assembly and hex opcodes
- build/tessera-kim.labels: symbol addresses

## Load onto a KIM Uno

Use its USB-to-TTL serial interface (confirm voltage and wiring against the
actual board). The original KIM Uno uses 9600 bps, 8 data bits, no parity,
1 stop bit. Ensure another terminal isn't already connected and disable
single-step. This overwrites RAM $0200–$03F3 and uses $0020–$00AC; save any
existing program first. No firmware or EEPROM is written.

1. With the monitor active, use TAB to enter the KIM teleprinter mode.
2. Type uppercase L and send build/tessera-kim.ptp as text; use pacing
   (10 ms/character, 100 ms/line) rather than an unpaced paste.
3. Confirm the monitor completes successfully and examine $0200 (first
   byte is 4C) and the remainder of the loaded program as needed.
4. In teleprinter mode, select $0203 and G to launch the serial edition.
   A full board is printed after every command.
5. For front-panel operation, stop/reset to the monitor, switch back
   to keypad/display mode, select $0200 and press GO.

Do not use Q or other monitor commands while the program itself is running.
Power-off normally loses RAM. Use the monitor's documented save function if
persistent installation is desired.

References:
- KIM Uno maker's manual: https://obsolescence.wixsite.com/obsolescence/kim-uno-how-to-use
- MOS KIM-1 user manual, Appendix F: https://bitsavers.org/components/mosTechnology/kim-1/6500-15B_KIM-1_Users_Manual_197608.pdf

## Validation

The supplied test boots and runs the assembled binary on py65's NMOS 6502
instruction emulator. It independently compares 1,664 complete generations
against a simple Python reference, including every possible center-cell plus
eight-neighbor arrangement under both rules. It also verifies the real code
for keypad controls and serial board formatting, with monitor I/O calls
modeled at their documented entry addresses. The paper-tape encoder is
round-trip checksum tested. Separately, Golly 3.3 produced 145 full 8×8 frames (9,280 exact cell states) across six cases. The actual 6502 machine code matched every state. The reference fixtures and reproducible generator are included. The later physical KIM Uno qualification is recorded in [HARDWARE-QUALIFICATION.md](HARDWARE-QUALIFICATION.md).

Measured maximum in that emulated workload: 21,586 CPU cycles per generation
(not a physical performance measurement).

See [the full-binary emulator test log](docs/validation/full-binary-emulator.log) for the run on the Mac Studio. To regenerate Golly fixtures, run `.venv/bin/python tools/golly_oracle.py /path/to/bgolly tests/fixtures/golly-8x8.json` and rerun `make test`. The full binary has since passed physical KIM Uno qualification; see the recorded hardware evidence.

## Manual-entry and ROM-emulator qualification

For typing on an actual KIM Uno without a cable:
```sh
make manual
open build/TesseraGrid-KIMUno-Manual-Entry.txt
```

The 370-byte keypad-only image runs at 0200 through 0371. It retains all
eight-by-eight automaton features and the front-panel interface but omits
serial mode. The generated text has eight address-labelled bytes per line
and a checksum. Type each hex pair followed by +; don't type the addresses
as data. The original 500-byte serial/keypad binary is still preferred when
a cable is available.

### Run the program interactively in the ROM emulator

The ROM images are separate test inputs, not shipped in this repository or
the distribution package. The locally used images (under build/rom) are
publicly available through https://github.com/alex-code1234/emu8/tree/master/kim1.
Use the exact matching files KIM-1_65302.bin and KIM-1_65303.bin.

```sh
make test-rom
./Start-TesseraGrid-Emulator.command
./Start-TesseraGrid-Emulator.command --keypad
```

The emulator executes the original KIM-1 monitor and Tessera's assembled
6502 instructions. Only four hardware-facing I/O calls (GETCH, OUTCH,
SCANDS, GETKEY) are intercepted; the monitor's tape parser, hexadecimal
entry, print-byte routine and GO path execute as real instructions. It
starts at the monitor warm entry, not the hardware serial autobaud sequence.

The previous modeled monitor test accidentally used 1E38 for PRTBYT.
The original ROM demonstrated that the correct entry is 1E3B; release
0.1.1 fixes it. Do not use the earlier 0.1.0 binary.

Verified with the corrected build:
- Original monitor LOAD parsed the paper tape and loaded all 500 bytes
  byte-for-byte; GO ran the serial edition, and the terminal printed
  the full board, stepped generations, loaded a block and selected HighLife.
- Original monitor AD, DA, hex entry and + accepted all 370 bytes of the
  hand-entry edition. GO ran it; LED state was 00 00 00, 00 01 20 after
  row selection, then 01 01 00 after stepping.
- Both binary variants separately match all 145 Golly frames and 1,664
  full-board independent-reference generations.

Physical KIM Uno board qualification passed on 2026-12-17 for the full 500-byte binary. See [HARDWARE-QUALIFICATION.md](HARDWARE-QUALIFICATION.md) for scope and reproducible evidence. The smaller hand-entry image has not been loaded onto the physical board.

## TesseraGrid reference profile

The [desktop Rust TesseraGrid](https://github.com/HoneyBadgerUniverseLLC/TesseraGrid) is the behavioral reference. This vintage-minimal port conforms within its explicit 8×8 toroidal Life/HighLife scope. No desktop-sized history, motion tracker, bookmark storage or display features are required on the KIM Uno. The 500-byte program and 141-byte workspace remain unchanged; its generation counter deliberately wraps at 256. Run `python3 tests/reference_archive.py` to recheck all six archived device cases against both Golly and independent B/S evolution. This rechecks historical evidence, not a new hardware or assembled-binary qualification.

Maintained by Honey Badger Universe LLC. Existing copyright, license grants and third-party notices remain in effect.

Original project source is distributed under the [MIT license](LICENSE).
