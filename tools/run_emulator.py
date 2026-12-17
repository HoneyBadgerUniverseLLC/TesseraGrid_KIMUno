#!/usr/bin/env python3
"""Play the actual assembled program on an NMOS CPU + original monitor ROM.

The console translates only the physical monitor I/O calls. No Python
cellular automaton or replacement display logic is used by the running app.
"""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path("tests").resolve()))
from test_monitor_rom import Kim, labels
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--keypad",action="store_true",help="use 370-byte front-panel build")
    p.add_argument("--demo",action="store_true",help="play several commands, then exit")
    a=p.parse_args()
    print("TESSERAGRID — KIM UNO ROM EMULATOR")
    print("6502-era monitor and target instructions; hardware I/O intercepted.")
    print("0-7 toggle cell | 8 step | 9 next row | A previous | B glider | C blinker")
    print("D block | E clear | F rule | Q quit emulator")
    if a.keypad:
        k=Kim()
        data=Path("build/tessera-keypad.bin").read_bytes()
        sym=labels("tessera-keypad.labels")
        k.until(lambda:k.m.pc==0x1c7c)
        k.press(0x10,0x1c7c); k.hexkeys("0200"); k.press(0x11,0x1c7c)
        for b in data:
            k.hexkeys(f"{b:02X}");k.press(0x12,0x1c7c)
        assert bytes(k.m.memory[0x200:0x200+len(data)])==data
        k.press(0x10,0x1c7c);k.hexkeys("0200");k.press(0x13,sym["keypad_poll"])
        def display():
            k.tick();k.tick()
            print("\nLED: "+" ".join(f"{c:02X}" for c in k.display),flush=True)
            k.until(lambda:k.m.pc==sym["keypad_poll"])
        def command(c):
            k.press(int(c,16),sym["keypad_poll"]);display()
        print(f"ROM manual entry verified: {len(data)} bytes");display()
    else:
        k=Kim(tty=True)
        k.until(lambda:k.m.pc==0x1e5a)
        k.send(b"L"+Path("build/tessera-kim.ptp").read_bytes())
        k.output.clear()
        k.send(b"0203 G")
        def display():
            print("\n".join("".join(k.output).splitlines()[-9:]),flush=True)
            k.output.clear()
        def command(c):
            k.send(c.encode("ascii"));display()
        print("ROM paper-tape loader and GO verified");display()
    if a.demo:
        for c in "988D88F":
            print("\nKey",c);command(c)
        return
    while True:
        try:s=input("KIM> ").strip().upper()
        except (EOFError,KeyboardInterrupt):break
        if not s: continue
        if s=="Q":break
        if any(c not in "0123456789ABCDEF" for c in s):
            print("Use hexadecimal keys 0–F or Q.");continue
        for c in s:command(c)
if __name__=="__main__":main()
