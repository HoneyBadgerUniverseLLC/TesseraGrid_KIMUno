"""Exercise the identical independent-reference suite on the smaller build."""
from pathlib import Path
import re
import test_6502 as t
t.BINARY=Path("build/tessera-keypad.bin").read_bytes()
t.SYM=dict((name,int(val,16)) for name,val in re.findall(r"^(\w+)\s*=\s*\$([0-9a-fA-F]+)",Path("build/tessera-keypad.labels").read_text(),re.M))
assert t.SYM["program_end"]==0x200+len(t.BINARY)
assert t.BINARY[0]==0xd8  # CLD at keypad entry
t.check_reference()
t.check_golly()
