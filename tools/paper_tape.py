#!/usr/bin/env python3
"""MOS KIM-1 monitor paper-tape records (ASCII hex, additive 16-bit sums)."""
import argparse
from pathlib import Path

def encode(data, start=0x200):
    lines = []
    for offset in range(0, len(data), 24):
        chunk = data[offset:offset+24]
        addr = start + offset
        fields = bytes([len(chunk), addr >> 8, addr & 255]) + chunk
        lines.append(";" + fields.hex().upper() + f"{sum(fields)&65535:04X}")
    end = bytes([0, len(lines)>>8, len(lines)&255])
    lines.append(";" + end.hex().upper() + f"{sum(end)&65535:04X}")
    return ("\r\n".join(lines) + "\r\n").encode("ascii")

def decode(tape):
    result, records = {}, 0
    ended = False
    for line in tape.decode("ascii").splitlines():
        assert not ended and line.startswith(";")
        raw = bytes.fromhex(line[1:])
        assert len(raw) >= 5 and sum(raw[:-2]) & 65535 == int.from_bytes(raw[-2:], "big")
        size, addr = raw[0], int.from_bytes(raw[1:3], "big")
        assert len(raw) == 5 + size
        if size == 0:
            assert addr == records
            ended = True
        else:
            for i, value in enumerate(raw[3:-2]):
                assert addr+i not in result
                result[addr+i] = value
            records += 1
    assert ended
    return result

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("binary",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    data=args.binary.read_bytes()
    tape=encode(data)
    assert decode(tape) == dict(enumerate(data,0x200))
    args.output.write_bytes(tape)
