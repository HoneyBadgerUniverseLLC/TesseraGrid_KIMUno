#!/usr/bin/env python3
"""Regenerate the 8x8 torus oracle with the independently built Golly CLI."""
import argparse, hashlib, json, random, re, subprocess, tempfile
from pathlib import Path
N=8
G=[(1,0),(2,1),(0,2),(1,2),(2,2)]
def shifted(p,dx,dy):return [((x+dx)%8,(y+dy)%8) for x,y in p]
def soup(seed):
    rng=random.Random(seed)
    return [(x,y) for y in range(8) for x in range(8) if rng.random()<.35]
CASES=[
    ("block","B3/S23",8,[(3,3),(4,3),(3,4),(4,4)]),
    ("blinker","B3/S23",10,[(2,3),(3,3),(4,3)]),
    ("wrapping_glider","B3/S23",32,shifted(G,6,6)),
    ("colliding_gliders","B3/S23",25,shifted(G,0,0)+shifted([(-x,-y) for x,y in G],6,6)),
    ("life_soup","B3/S23",32,soup(1976)),
    ("highlife_soup","B36/S23",32,soup(2026)),
]
def main():
    p=argparse.ArgumentParser();p.add_argument("bgolly",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    binary=a.bgolly.resolve()
    coords=[(x-4,y-4) for y in range(8) for x in range(8)]
    queries="".join(f"get {x} {y}\n" for x,y in coords)
    cases=[]
    for name,rule,steps,points in CASES:
        initial=[int((x,y) in points) for y in range(8) for x in range(8)]
        text=f"#CXRLE Pos=-4,-4\nx = 8, y = 8, rule = {rule}:T8,8\n"+"$\n".join("".join("o" if c else "b" for c in initial[i:i+8]) for i in range(0,64,8))+"!\n"
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"pattern.rle";path.write_text(text)
            process=subprocess.run([str(binary),"-a","QuickLife","--exec","-",str(path)],input="show\n"+queries+("step 1\n"+queries)*steps,text=True,capture_output=True,check=True,timeout=60)
        assert not process.stderr.strip(),process.stderr
        values=[(int(x),int(y),int(v)) for x,y,v in re.findall(r"At (-?\d+),(-?\d+) -> (\d+)",process.stdout)]
        assert len(values)==(steps+1)*64,(name,len(values))
        frames=[]
        for i in range(0,len(values),64):
            frame=values[i:i+64]
            assert [(x,y) for x,y,v in frame]==coords
            frames.append("".join(str(v) for x,y,v in frame))
        assert frames[0]=="".join(map(str,initial))
        cases.append(dict(name=name,rule=rule,frames=frames))
        print(name,len(frames),"frames")
    version=subprocess.run([str(binary),"--help"],capture_output=True,text=True)
    oracle=next(line for line in (version.stdout+version.stderr).splitlines() if "This is bgolly" in line)
    a.out.write_text(json.dumps(dict(oracle=oracle,oracle_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),width=8,height=8,boundary="wrap",cases=cases),indent=2)+"\n")
if __name__=="__main__":main()
