#!/usr/bin/env python3
"""Produce a large, address-labelled KIM monitor entry sheet from the binary."""
from pathlib import Path
import hashlib
b=Path("build/tessera-keypad.bin").read_bytes()
lines=[
"TESSERAGRID — KIM UNO KEYPAD EDITION",
f"{len(b)} bytes. Load at 0200. Last byte at {0x200+len(b)-1:04X}.",
"",
"Before entering: save any wanted RAM program. This replaces RAM from",
f"0200 through {0x200+len(b)-1:04X}, and uses 0020–00AC when running.",
"Turn off single-step. Press RS (reset), AD, then 0 2 0 0.",
"Press DA once. Enter each pair of hex digits, followed by +.",
"At the start of each line, confirm the displayed address matches the",
"address in the left column. Do not type the address as data.",
"After the last byte, press AD, 0 2 0 0, then GO.",
"",
"Address   Eight bytes (one pair at a time)",
"-------   ------------------------------",
]
for i in range(0,len(b),8):
    chunk=b[i:i+8]
    lines.append(f"{0x200+i:04X}      "+"  ".join(f"{v:02X}" for v in chunk))
lines.extend([
"",
"SHA-256 (binary): "+hashlib.sha256(b).hexdigest(),
"",
"Expected first display: 00 00 00 (generation 0, row 0, no live cells).",
"Press 9: 00 01 20 (the glider's first active row).",
"Press 8: generation advances; first two digits become 01.",
"0–7 toggle cell, 8 step, 9 next row, A previous row,",
"B glider, C blinker, D block, E clear, F rule (80-series rows = HighLife).",
"ST stops and returns to monitor. This smaller build has no serial UI.",
])
Path("build/TesseraGrid-KIMUno-Manual-Entry.txt").write_text("\n".join(lines)+"\n")
# Recover and check every byte in the address table.
recovered=bytearray()
for line in lines:
    if len(line)>=10 and line[:4].isalnum() and line[4:10]=="      " and all(c in "0123456789ABCDEF" for c in line[:4]):
        assert int(line[:4],16)==0x200+len(recovered)
        recovered.extend(bytes.fromhex(line[10:]))
assert bytes(recovered)==b
