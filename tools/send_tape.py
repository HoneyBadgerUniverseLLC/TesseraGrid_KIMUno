#!/usr/bin/env python3
"""Paced KIM monitor tape transfer, only to an explicitly identified port."""
import argparse
import time
from pathlib import Path
import serial
from paper_tape import decode

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",required=True,help="exact, verified KIM Uno serial adapter")
    p.add_argument("--tape",type=Path,default=Path("build/tessera-kim.ptp"))
    p.add_argument("--baud",type=int,default=9600)
    p.add_argument("--monitor-waiting",action="store_true",help="confirm monitor already in TTY load mode after L, RAM backed up")
    a=p.parse_args()
    if not a.monitor_waiting:
        p.error("enter KIM TTY monitor LOAD mode and confirm with --monitor-waiting")
    raw=a.tape.read_bytes(); memory=decode(raw)
    assert sorted(memory)==list(range(0x200,0x200+len(memory))) and max(memory)<0x400
    print(f"Transmitting {len(memory)} RAM bytes to confirmed {a.port}; no firmware or EEPROM writes.",flush=True)
    s=serial.Serial(port=None,baudrate=a.baud,timeout=.5,write_timeout=2,rtscts=False,dsrdtr=False)
    s.port=a.port;s.dtr=False;s.rts=False;s.open()
    try:
        for line in raw.splitlines():
            for character in line+b"\r\n":
                s.write(bytes([character]));s.flush();time.sleep(.010)
            time.sleep(.100)
        time.sleep(.4)
        response=s.read(4096)
        print("Monitor response:",repr(response))
        print("Verify monitor completion/readback before starting program. Transmission alone is not proof of success.")
    finally:s.close()
if __name__=="__main__":main()
