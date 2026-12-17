# TesseraGrid — physical KIM Uno qualification
**2026-12-17 · release 0.1.1 · PASS**

A physical KIM Uno (Arduino Pro Mini running the KIM Uno's 6502 emulator and
KIM monitor) was connected by USB-TTL serial to the Mac Studio. The monitor
responded at 9600 8N1. No firmware reflashing, extra memory, EEPROM writes,
or off-device generation calculations were used.

- Backed up the existing 504 bytes of target RAM using the monitor's
  paper-tape dump and verified all record checksums.
- Uploaded the 500-byte full binary using the monitor's tape LOAD command.
- Independently dumped it back from the device and compared all 500 bytes
  against the original compiled binary, SHA-256:
  540029ccb636f4544416522c559e2dbe9c1f0bb7090cc31339b700bff556a45e.
- The four bytes beyond the uploaded image were unchanged.
- Started the serial edition at $0203 and observed the actual glider and
  the first generation emitted by the KIM Uno.
- Loaded six Golly reference patterns using the actual application's keypad
  commands through the teleprinter interface. Matched all 145 full frames,
  or 9,280 cell states, against Golly 3.3.
- Switched the physical KIM Uno to keypad/LED mode, launched at $0200,
  checked the serial-mirrored display states and step operation:
  00 00 00, 00 01 20, 01 01 00. Reset glider with B and left at 00 01 20.

| Golly reference case | Actual matched frames |
|---|---:|
| Block | 9 |
| Blinker | 11 |
| Wrapping glider | 33 |
| Colliding gliders | 26 |
| Life soup | 33 |
| HighLife soup | 33 |
| **Total** | **145 (9,280 cell states)** |

The machine-readable physical output is retained in
tests/fixtures/kim-uno-hardware-2026-12-17.json. Independent original Golly
fixtures remain in tests/fixtures/golly-8x8.json. Hardware raw serial logs,
RAM backup and readback are preserved separately in build/hardware (not
published). A sanitized qualification transcript is included at
[docs/validation/physical-kim-uno.log](docs/validation/physical-kim-uno.log). Reproduce with tools/qualify_hardware.py using an explicitly
identified and connected device running the verified binary in TTY mode.

The 370-byte keypad-only variant passed original-ROM manual-entry and Golly
tests in py65. The *500-byte full variant's keypad interface* was exercised
on physical KIM Uno using serial-mirrored keys; physical button/LED
confirmation by the operator is a separate visual check. The smaller
370-byte edition has not been physically loaded. An original 1976 KIM-1
with a physical MOS 6502 has not yet been tested.
