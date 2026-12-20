"""Check archived physical output against Golly and TG-IS binary semantics.

No assembler, emulator, attached target, firmware changes or third-party
Python libraries are required; does not constitute a new hardware test.
"""
import json
from pathlib import Path

fixtures = Path(__file__).resolve().parent / "fixtures"
oracle = json.loads((fixtures / "golly-8x8.json").read_text())
hardware = json.loads((fixtures / "kim-uno-hardware-2026-12-17.json").read_text())
assert (oracle["width"], oracle["height"], oracle["boundary"]) == (8, 8, "wrap")
assert hardware["oracle_sha256"] == oracle["oracle_sha256"]
assert len(oracle["cases"]) == len(hardware["results"]) == 6

def next_generation(frame, rule):
    birth, survival = (set(map(int, part[1:])) for part in rule.split("/"))
    out = []
    for y in range(8):
        for x in range(8):
            neighbors = sum(
                int(frame[((y+dy)%8)*8+(x+dx)%8])
                for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy
            )
            out.append(str(int(neighbors in (survival if frame[y*8+x] == "1" else birth))))
    return "".join(out)

frames = cells = 0
for expected, observed in zip(oracle["cases"], hardware["results"]):
    assert (expected["name"], expected["rule"]) == (observed["name"], observed["rule"])
    assert expected["rule"] in ("B3/S23", "B36/S23")
    assert expected["frames"] == observed["frames"]
    previous = None
    for board in observed["frames"]:
        assert len(board) == 64 and set(board) <= {"0", "1"}
        if previous is not None:
            assert next_generation(previous, expected["rule"]) == board
        previous = board
        frames += 1
        cells += len(board)
assert (frames, cells) == (hardware["total_frames"], hardware["total_cells"]) == (145, 9280)
print(f"PASS archived {frames} physical frames / {cells} cells: Golly and independent TG-IS semantics")
