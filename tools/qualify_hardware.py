#!/usr/bin/env python3
"""Compare actual KIM Uno serial grids to Golly fixtures.

Requires the verified full 500-byte binary already running at 0203 in TTY
mode, with no other serial client. Only sends application-level hex keys.
"""
import argparse,json,re,time
from pathlib import Path
import serial

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--port",required=True)
p.add_argument("--log",type=Path,default=Path("build/hardware/golly-hardware.json"))
a=p.parse_args()
pattern=re.compile(rb'([0-9A-F]{2}) ([0-9A-F]{2})\r\n((?:[.#]{8}\r\n){8})')
fixtures=json.loads(Path("tests/fixtures/golly-8x8.json").read_text())
s=serial.Serial(port=None,baudrate=9600,timeout=.075,write_timeout=2,rtscts=False,dsrdtr=False)
s.port=a.port;s.dtr=False;s.rts=False;s.open()
results=[]
transcript=bytearray()
def key(k):
    start=time.monotonic()
    s.write(k.encode("ascii"));s.flush()
    response=b''
    while time.monotonic()-start<5:
        response+=s.read(max(1,s.in_waiting))
        match=pattern.search(response)
        if match:
            transcript.extend(b"KEY "+k.encode()+b"\n"+response)
            gen,rr,rows=match.groups()
            cells=rows.replace(b"\r\n",b"").replace(b".",b"0").replace(b"#",b"1").decode()
            return int(gen,16),int(rr,16),cells
    raise RuntimeError(f"Key {k} timed out: {response!r}")

try:
    state=key("E")
    for case in fixtures["cases"]:
        gen,rr,board=key("E")
        high=case["rule"]=="B36/S23"
        if bool(rr&128)!=high:gen,rr,board=key("F")
        assert bool(rr&128)==high and gen==0 and board=="0"*64
        while (rr&7)!=0:gen,rr,board=key("9")
        initial=case["frames"][0]
        for row in range(8):
            for col in range(8):
                if initial[row*8+col]=="1":gen,rr,board=key(str(col))
            if row!=7:gen,rr,board=key("9")
        assert board==initial,(case["name"],"initial",board,initial)
        frames=[board]
        t=time.monotonic()
        for n,frame in enumerate(case["frames"][1:],1):
            gen,rr,board=key("8")
            assert gen==n and board==frame,(case["name"],n,board,frame)
            frames.append(board)
        results.append({"name":case["name"],"rule":case["rule"],"frames":frames,"elapsed":time.monotonic()-t})
        print(f'HARDWARE GOLLY PASS {case["name"]}: {len(frames)} exact frames',flush=True)
    total=sum(len(r["frames"]) for r in results)
    print(f"PASS PHYSICAL KIM UNO: {total} frames, {total*64} cell states",flush=True)
    a.log.write_text(json.dumps({"oracle":fixtures["oracle"], "oracle_sha256":fixtures["oracle_sha256"],"physical_port":a.port,"results":results,"total_frames":total,"total_cells":total*64},indent=2)+"\n")
    # Leave the device at a fresh Conway glider for demonstration.
    gen,rr,board=key("B")
    if rr&128:gen,rr,board=key("F")
    while rr&7:gen,rr,board=key("9")
    print("Left at Conway glider, generation",gen,flush=True)
finally:
    a.log.with_suffix(".raw").write_bytes(transcript)
    s.close()
