#!/usr/bin/env python3
"""Execute the original KIM-1 monitor and target program in NMOS py65.

Only hardware-facing GETCH/OUTCH and SCANDS/GETKEY are intercepted, as
on the KIM Uno. Real monitor hex decoding, paper tape loader, PRTBYT,
manual-entry address/data operations and GO (RTI) execute normally.
ROM images are separate external test inputs, not distributed here.
"""
from collections import deque
from pathlib import Path
from py65.devices.mpu6502 import MPU
import hashlib
import json
import re

ROOT=Path("build")
def labels(name):
    return {k:int(v,16) for k,v in re.findall(r"^(\w+)\s*=\s*\$([a-fA-F0-9]+)",(ROOT/name).read_text(),re.M)}
class Kim:
    def __init__(self,tty=False):
        self.m=MPU()
        self.tty=tty
        for filename,address in [("KIM-1_65302.bin",0x1c00),("KIM-1_65303.bin",0x1800)]:
            b=(ROOT/"rom"/filename).read_bytes()
            assert len(b)==1024
            self.m.memory[address:address+1024]=b
        # Boot monitor from its warm entry. Hardware serial baud calibration
        # (which precedes warm entry) is outside this emulator's scope.
        m=self.m
        m.memory[0x1740]=0 if tty else 1
        m.memory[0xf2]=0xff
        m.memory[0xf1]=0x20
        m.sp=0xff
        m.pc=0x1c4f
        self.input=deque()
        self.key=None
        self.output=[]
        self.display=(0,0,0)
        self.rom_opcodes=0
        self.app_opcodes=0
    def acc(self,value):
        self.m.a=value
        self.m.p=(self.m.p&~0x82)|(2 if value==0 else 0)|(value&0x80)
    def ret(self):
        self.m.pc=(self.m.stPopWord()+1)&65535
    def tick(self):
        m=self.m
        if m.pc==0x1e5a:  # GETCH
            self.acc(self.input.popleft())
            m.y=0xff
            self.ret()
        elif m.pc==0x1ea0: # OUTCH
            self.output.append(chr(m.a))
            self.acc(0xff)
            m.y=0xff
            self.ret()
        elif m.pc==0x1f1f: # SCANDS, display and key status
            self.display=tuple(m.memory[i] for i in [0xfb,0xfa,0xf9])
            self.acc(1 if self.key is not None else 0)
            m.x=m.y=0xff
            self.ret()
        elif m.pc==0x1f6a: # GETKEY
            self.acc(0x15 if self.key is None else self.key)
            self.key=None
            m.x=m.y=0xff
            self.ret()
        else:
            assert 0x200<=m.pc<0x400 or 0x1800<=m.pc<0x2000,hex(m.pc)
            if m.pc>=0x1800:self.rom_opcodes+=1
            else:self.app_opcodes+=1
            m.step()
    def until(self,predicate,limit=2000000):
        for _ in range(limit):
            if predicate():return
            self.tick()
        raise AssertionError(f"Timeout at {self.m.pc:04X}")
    def send(self,data):
        self.input.extend(data)
        self.until(lambda:self.m.pc==0x1e5a and not self.input)
    def press(self,k,target):
        assert self.key is None
        self.key=k
        self.tick()
        self.until(lambda:self.key is None and self.m.pc==target)
    def hexkeys(self,s,target=0x1c7c):
        for ch in s:self.press(int(ch,16),target)
    @property
    def board(self):
        return list(self.m.memory[0x20:0x60])

def serial_test():
    k=Kim(tty=True)
    k.until(lambda:k.m.pc==0x1e5a)
    k.send(b"L"+(ROOT/"tessera-kim.ptp").read_bytes())
    full=(ROOT/"tessera-kim.bin").read_bytes()
    assert bytes(k.m.memory[0x200:0x200+len(full)])==full
    print("PASS actual monitor ROM LOAD accepted checksummed paper tape, exact 500-byte readback")
    k.send(b"0203 G")
    assert k.app_opcodes>0
    rows="".join(k.output).splitlines()[-8:]
    assert rows==["".join("#" if c else "." for c in k.board[i:i+8]) for i in range(0,64,8)]
    print("ACTUAL ROM + SERIAL TERMINAL: GENERATION 0")
    print("\n".join(rows))
    k.send(b"8")
    rows="".join(k.output).splitlines()[-9:]
    print("AFTER STEP")
    print("\n".join(rows))
    assert rows[0]=="01 00",rows
    expected=[[int(c=="#") for c in line] for line in rows[1:]]
    assert [c for row in expected for c in row]==k.board
    k.send(b"D88")
    assert k.m.memory[0xa0]==2 and sum(k.board)==4
    k.send(b"F")
    assert "".join(k.output).splitlines()[-9]=="02 80"
    print(f"PASS ROM GO, real PRTBYT, serial step, block and HighLife; ROM instructions {k.rom_opcodes}, app instructions {k.app_opcodes}")

def manual_test():
    data=(ROOT/"tessera-keypad.bin").read_bytes()
    sym=labels("tessera-keypad.labels")
    k=Kim()
    k.until(lambda:k.m.pc==0x1c7c)
    k.press(0x10,0x1c7c)
    k.hexkeys("0200")
    k.press(0x11,0x1c7c)
    for i,b in enumerate(data):
        assert k.m.memory[0xfa]+256*k.m.memory[0xfb]==0x200+i
        k.hexkeys(f"{b:02X}")
        assert k.m.memory[0x200+i]==b
        k.press(0x12,0x1c7c)
    assert bytes(k.m.memory[0x200:0x200+len(data)])==data
    print(f"PASS actual ROM keypad manually entered all {len(data)} bytes via AD, DA, hex digits and +")
    k.press(0x10,0x1c7c);k.hexkeys("0200")
    k.press(0x13,sym["keypad_poll"])
    assert sum(k.board)==5
    def show():
        k.tick()  # JSR SCANDS
        assert k.m.pc==0x1f1f
        k.tick()  # hardware-facing scan updates display
        return " ".join(f"{b:02X}" for b in k.display)
    print("KEYPAD GENERATION 0:",show())
    k.until(lambda:k.m.pc==sym["keypad_poll"])
    k.press(9,sym["keypad_poll"])
    display=show()
    assert display=="00 01 20",display
    print("KEYPAD ROW 1:",display)
    k.until(lambda:k.m.pc==sym["keypad_poll"])
    k.press(8,sym["keypad_poll"])
    display=show()
    assert display.startswith("01 01"),display
    print("KEYPAD NEXT GENERATION:",display)
    k.until(lambda:k.m.pc==sym["keypad_poll"])
    k.press(0xd,sym["keypad_poll"])
    k.press(8,sym["keypad_poll"])
    assert sum(k.board)==4
    print(f"PASS original ROM keypad GO, step, stable block; ROM instructions {k.rom_opcodes}, app instructions {k.app_opcodes}")

if __name__=="__main__":
    for p in sorted((ROOT/"rom").glob("*.bin")):
        print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
    serial_test()
    manual_test()
