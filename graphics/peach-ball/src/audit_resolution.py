# Read-only static audit of the exact supplied Peach Ball build. No EXE patch.
from pathlib import Path
import hashlib, struct, sys
p=Path(sys.argv[1]); b=p.read_bytes(); sha=hashlib.sha256(b).hexdigest()
expected='4285a1c9285a6d2c8ad5dcd8c5e4f8902d2c8e51001402ebc948e359e22c4c9d'
if sha!=expected: raise SystemExit('Different executable; offsets not verified. Refusing to interpret.')
# .data VA 0x140471000, file offset 0x46f400
# .text VA 0x140001000, file offset 0x400
rows=[struct.unpack_from('<II',b,0x480360+8*i) for i in range(10)]
cap=struct.unpack_from('<I',b,0x46f400+0x47baac-0x471000)[0]
clip=b[0x1098ca-0x1000+0x400:0x1098e6-0x1000+0x400]
assert clip.hex()=='83f8077e0cc705cb4dbd0007000000eb0b85c00f48c68905be4dbd00' and cap==7
print(p.name,sha)
print('Static table VA 0x140481f60; table index | dimensions | config loader range')
for i,(w,h) in enumerate(rows): print(f'{i}: {w}x{h} {"0..7" if i<=cap else "outside clamp"}')
print('Initial maximum index global: 7. Config read at VA 0x1401098c4, clamps 0..7 at 0x1401098ca..0x1401098e5.')
print('This is one observed table and loader path, not proof of every possible display mode. 1440x900 is present in real V016 logs despite not in this table. No runtime or disk patch attempted.')
