"""Execute the actual assembled NMOS 6502 instructions; model only monitor I/O."""
from pathlib import Path
import random
import json
import re
import sys
from collections import deque
from py65.devices.mpu6502 import MPU
sys.path.insert(0,str(Path("tools").resolve()))
from paper_tape import decode

BINARY=Path("build/tessera-kim.bin").read_bytes()
SYM=dict((name,int(val,16)) for name,val in re.findall(r"^(\w+)\s*=\s*\$([0-9a-fA-F]+)",Path("build/tessera-kim.labels").read_text(),re.M))
BOARD=SYM["board"]
BASE=0x200
SENTINEL=0x1c00
rng=random.Random(6502)

def ref(board,highlife=False):
    result=[]
    for y in range(8):
        for x in range(8):
            n=sum(board[((y+dy)%8)*8+(x+dx)%8] for dx in [-1,0,1] for dy in [-1,0,1] if dx or dy)
            result.append(int(n in (2,3) if board[y*8+x] else n==3 or highlife and n==6))
    return result

class Machine:
    def __init__(self):
        self.m=MPU()
        self.m.memory[BASE:BASE+len(BINARY)]=BINARY
        self.m.sp=0xff
        self.m.p &= ~self.m.DECIMAL
        self.keys=deque()
        self.serial=deque()
        self.output=[]
        self.displays=[]
    @property
    def board(self):
        return list(self.m.memory[BOARD:BOARD+64])
    @board.setter
    def board(self,values):
        self.m.memory[BOARD:BOARD+64]=list(values)
    def ret(self):
        self.m.pc=(self.m.stPopWord()+1)&65535
    def tick(self):
        m=self.m
        if m.pc==SYM["SCANDS"]:
            self.displays.append(tuple(m.memory[i] for i in (0xfb,0xfa,0xf9)))
            m.a=m.x=m.y=0x55
            self.ret()
        elif m.pc==SYM["GETKEY"]:
            m.a=self.keys.popleft() if self.keys else 0xff
            m.x=m.y=0xff
            self.ret()
        elif m.pc==SYM["GETCH"]:
            assert self.serial,"No serial input available"
            m.a=self.serial.popleft()
            m.y=0xff
            self.ret()
        elif m.pc==SYM["OUTCH"]:
            self.output.append(chr(m.a))
            m.a=m.y=0xff
            self.ret()
        elif m.pc==SYM["PRTBYT"]:
            self.output.append(f"{m.a:02X}")
            m.y=0xff
            self.ret()
        else:
            assert BASE<=m.pc<BASE+len(BINARY),f"Unexpected PC {m.pc:04X}"
            m.step()
    def until(self,addr,limit=100000):
        for i in range(limit):
            if self.m.pc==addr: return i
            self.tick()
        raise AssertionError(f"Timeout at {self.m.pc:04x}, wanted {addr:04x}")
    def call(self,name,a=None):
        m=self.m
        if a is not None:m.a=a
        m.stPushWord(SENTINEL-1)
        m.pc=SYM[name]
        cycles=m.processorCycles
        self.until(SENTINEL)
        assert m.sp==0xff
        return m.processorCycles-cycles
    def keypad_command(self,code):
        self.keys.extend((code,code,0xff))
        self.tick()
        self.until(SYM["keypad_poll"])
        assert not self.keys
    def serial_command(self,code):
        self.serial.extend(code.encode("ascii"))
        self.tick()
        self.until(SYM["GETCH"])
        assert not self.serial

def check_reference():
    m=Machine()
    frames=0
    worst=0
    for high in (False,True):
        m.m.memory[SYM["rule"]]=0x80 if high else 0
        for i in range(40):
            b=[int(rng.random()<rng.choice((0.15,0.35,0.65))) for _ in range(64)]
            m.board=b
            m.m.memory[SYM["gen"]]=0
            for j in range(8):
                b=ref(b,high)
                worst=max(worst,m.call("step"))
                assert m.board==b,(high,i,j)
                assert m.m.memory[SYM["gen"]]==j+1
                frames+=1
        for mask in range(512):
            b=[0]*64
            for i,(dx,dy) in enumerate([(dx,dy) for dy in (-1,0,1) for dx in (-1,0,1)]):
                b[(dy%8)*8+(dx%8)]=(mask>>i)&1
            m.board=b
            prev=m.m.memory[SYM["gen"]]
            worst=max(worst,m.call("step"))
            assert m.board==ref(b,high),(high,mask)
            assert m.m.memory[SYM["gen"]]==(prev+1)&255
            frames+=1
    print(f"PASS {frames} full-board generations; all 512 neighborhood configurations in both rules; max {worst} emulated CPU cycles/step")

def check_controls():
    m=Machine()
    m.m.pc=BASE
    m.until(SYM["keypad_poll"])
    glider=m.board
    assert sum(glider)==5
    m.keypad_command(8)
    assert m.board==ref(glider)
    assert m.m.memory[SYM["gen"]]==1
    for _ in range(8):m.keypad_command(9)
    assert m.m.memory[SYM["row"]]==0
    m.keypad_command(10)
    assert m.m.memory[SYM["row"]]==7
    m.keypad_command(10)
    assert m.m.memory[SYM["row"]]==6
    m.keypad_command(14)
    assert sum(m.board)==0
    m.keypad_command(0)
    m.keypad_command(7)
    assert m.board[6*8]==m.board[6*8+7]==1
    assert tuple(m.m.memory[i] for i in (0xfb,0xfa,0xf9))==(0,6,0x81)
    m.keypad_command(15)
    assert m.m.memory[0xfa]==0x86
    m.keypad_command(13)
    b=m.board
    assert sum(b)==4
    m.keypad_command(8)
    assert m.board==b
    m.keypad_command(12)
    b=m.board
    m.keypad_command(8)
    m.keypad_command(8)
    assert m.board==b
    m.keypad_command(11)
    assert m.board==glider
    print("PASS keypad entry, held-key debouncing, seed/reset, step, wrap row navigation, bitmask, edit, HighLife")
    s=Machine()
    s.m.pc=BASE+3
    s.until(SYM["GETCH"])
    def screen(expected):
        rows="".join(s.output).splitlines()[-8:]
        assert len(rows)==8
        assert rows==["".join("#" if c else "." for c in expected[i:i+8]) for i in range(0,64,8)]
    screen(glider)
    s.serial_command("8");screen(ref(glider))
    s.serial_command("e");screen([0]*64)
    s.serial_command("0");screen([1]+[0]*63)
    s.serial_command("b");screen(glider)
    s.serial_command("F");screen(glider)
    assert s.m.memory[SYM["rule"]]==0x80
    print("PASS native serial entry, 8x8 output and upper/lowercase command input")

def check_package():
    assert BASE+len(BINARY)<=0x400
    assert SYM["program_end"]==BASE+len(BINARY)
    assert BINARY[0]==BINARY[3]==0x4c
    assert decode(Path("build/tessera-kim.ptp").read_bytes())==dict(enumerate(BINARY,BASE))
    print(f"PASS {len(BINARY)}-byte RAM image, entry $0200/$0203, paper-tape round trip with checksums")


def check_golly():
    fixture=json.loads(Path("tests/fixtures/golly-8x8.json").read_text())
    m=Machine()
    count=0
    for case in fixture["cases"]:
        m.board=list(map(int,case["frames"][0]))
        m.m.memory[SYM["rule"]]=0x80 if case["rule"]=="B36/S23" else 0
        m.m.memory[SYM["gen"]]=0
        for generation,frame in enumerate(case["frames"]):
            assert m.board==list(map(int,frame)),(case["name"],generation)
            count+=1
            if generation<len(case["frames"])-1:m.call("step")
        print(f'Golly PASS {case["name"]}: {len(case["frames"])} exact frames')
    print(f"PASS {count} complete Golly frames in {len(fixture['cases'])} cases ({count*64} cell states)")

if __name__=="__main__":
    check_package()
    check_controls()
    check_reference()
    check_golly()
