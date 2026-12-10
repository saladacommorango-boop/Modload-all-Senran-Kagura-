"""Read-only audit of the exact Peach Ball build. Does not patch any file."""
import hashlib
import struct
import sys
from pathlib import Path
p = Path(sys.argv[1]); b = p.read_bytes()
assert hashlib.sha256(b).hexdigest() == '4285a1c9285a6d2c8ad5dcd8c5e4f8902d2c8e51001402ebc948e359e22c4c9d'
assert len(b) == 5171200
h = 0xcbf29ce484222325
for v in b:
    h = ((h ^ v) * 0x100000001b3) & 0xffffffffffffffff
assert h == 0xc4e4c172a1955b20
base = 0x140000000
sections = [(0x1000, 0x2a97cb, 0x400), (0x2ab000, 0x1c57d8, 0x2a9c00), (0x471000, 0x1fe00, 0x46f400)]
def off(va):
    rva = va - base
    for start, size, raw in sections:
        if start <= rva < start + size:
            return raw + rva - start
    raise ValueError(hex(va))
def q(va): return struct.unpack_from('<Q', b, off(va))[0]
def u(va): return struct.unpack_from('<I', b, off(va))[0]
def name(vt):
    col = q(vt - 8); n = off(base + u(col + 12) + 16)
    return b[n:b.index(b'\0', n)].decode('ascii')
def sig(rva, expected):
    want = bytes.fromhex(expected); pos = off(base+rva)
    assert b[pos:pos+len(want)] == want
assert struct.unpack_from('<I', b, 60)[0] == 0x148
assert struct.unpack_from('<I', b, 0x148+24+56)[0] == 0x12cc000
assert name(0x14040e950) == '.?AVCVariantShadowRender@@'
assert name(0x140429a90) == '.?AVCShadowVsm@Tamlib@@'
assert name(0x14042a218) == '.?AVCColorDepthRenderTarget@Tamlib@@'
assert q(0x140429a98) == 0x1402747a0
assert q(0x14042a230) == 0x14027fbd0
sig(0xebc85, '488b07ba00100000448bc2488bcfff5008')
sig(0x2747a0, '48895c240848896c24104889742418574883ec20488b4108488be94883c108418bd88bfaff500848')
print(p.name, hashlib.sha256(b).hexdigest(), 'size', len(b), 'FNV64', hex(h))
print('VariantShadowRender constructor 0x1400ebbb0; VSM virtual call 0x1400ebc93; return 0x1400ebc96.')
print('CShadowVsm vtable 0x140429a90 slot 1 -> 0x1402747a0, receives width and height in EDX/R8D.')
print('CColorDepthRenderTarget vtable 0x14042a218 slot 3 -> 0x14027fbd0, stores width and height at this+0x20/+0x24.')
print('The VSM method forwards these dimensions and sets color format 16 in engine state; runtime log showed formats 15/16 and 44/45/46 at 4096 square.')
print('Other native shadow paths exist. No proof of higher resolution support or correct visual results until Windows testing.')
print('PASS static build, RTTI, vtable and code signature checks (read-only).')
