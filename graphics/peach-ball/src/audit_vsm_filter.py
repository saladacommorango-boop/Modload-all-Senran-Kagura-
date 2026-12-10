"""Read-only audit of exact pixel shader names and resource bindings.
Usage: python audit_vsm_filter.py SKPeachBall.exe [GkarielGraphics.log]
No game code or bytecode is emitted. The runtime rechecks exact size/hash,
actual PS and bound resource descriptor. Static names do not prove visual effect.
"""
import hashlib
import pathlib
import re
import struct
import sys

p = pathlib.Path(sys.argv[1]); b = p.read_bytes()
assert hashlib.sha256(b).hexdigest() == '4285a1c9285a6d2c8ad5dcd8c5e4f8902d2c8e51001402ebc948e359e22c4c9d'
print('Executable:', p.name, hashlib.sha256(b).hexdigest())
seen = set(); matched = set()
for m in re.finditer(b'DXBC', b):
    at = m.start()
    if at + 32 > len(b): continue
    one, n, c = struct.unpack_from('<III', b, at + 20)
    if one != 1 or n < 36 or at + n > len(b) or not 0 < c <= 32 or 32+4*c > n: continue
    x = b[at:at+n]; chunks = {}
    for o in struct.unpack_from('<'+'I'*c, x, 32):
        if o < 32+4*c or o+8 > n: break
        ln = struct.unpack_from('<I',x,o+4)[0]
        if o+8+ln > n: break
        chunks[x[o:o+4]]=x[o+8:o+8+ln]
    else:
        sh=chunks.get(b'SHEX',chunks.get(b'SHDR',b'')); rd=chunks.get(b'RDEF',b'')
        if len(sh)<8 or struct.unpack_from('<I',sh)[0] != 0x40 or x in seen or len(rd)<28: continue
        seen.add(x)
        count, off=struct.unpack_from('<II',rd,8)
        if off+count*32 > len(rd): continue
        entries={}
        for i in range(count):
            v=struct.unpack_from('<8I',rd,off+i*32)
            name=rd[v[0]:].split(b'\0',1)[0]
            entries[name]=v[1:]
        # RDEF SM4 bind descriptor: type, return type, dimension, samples,
        # bind point, bind count, flags. Require both named shadow resources.
        if (entries.get(b'shadowFieldMap',())[:6] != (2,5,4,0xffffffff,15,1) or
            entries.get(b'fieldMapSampler',())[:6] != (3,0,0,0,15,1) or
            entries.get(b'shadowMap',())[:6] != (2,5,4,0xffffffff,14,1)): continue
        # Confirm at least one direct sample of texture 15 with sampler 15.
        w=struct.unpack('<'+'I'*(len(sh)//4),sh); pos=2; ops=[]
        while pos<len(w):
            op=w[pos]&2047; step=(w[pos]>>24)&127
            if op==53: step=w[pos+1]
            if not 0<step<=len(w)-pos: break
            if op in (69,72,73,74) and step>=9 and not w[pos]>>31:
                if w[pos+6]==15 and w[pos+8]==15 and (w[pos+5]>>12)&255==7 and (w[pos+7]>>12)&255==6:
                    ops.append(op)
            pos+=step
        if not ops: continue
        h=0xcbf29ce484222325
        for v in x: h=((h^v)*0x100000001b3)&0xffffffffffffffff
        matched.add((n,h));print(f'bytes={n} hash={h:016X} shadowFieldMap=t15 fieldMapSampler=s15 sample_ops={ops}')
header=pathlib.Path(__file__).with_name('shadow_filter.h').read_text()
known={(int(n),int(h,16)) for n,h in re.findall(r'\{(\d+),0x([0-9a-f]+)ULL\}',header)}
assert matched==known, (matched-known,known-matched)
print(f'PASS {len(known)} exact size/hash entries with reflected field map and sample instruction.')
if len(sys.argv)>2:
    log=pathlib.Path(sys.argv[2]).read_text(errors='replace')
    runtime=[x for x in log.splitlines() if 'PASS_INPUT ' in x and 'slot=15 ' in x and 'w=4096 h=4096 textureFmt=15 viewFmt=16 dimension=4 samples=1 bind=0x28' in x]
    print('Observed runtime RG32_FLOAT field-map candidate:',len(runtime),'PASS_INPUT lines')
    assert runtime
    print(runtime[0]); print('Depth slot 14 is distinct and deliberately excluded.')
    hashes={int(h,16) for h in re.findall(r'PS_CREATE.*hash=0x([0-9A-F]+)',log)}
    print('Known shader hashes observed in creation log:',sum(h in hashes for _,h in known),'/',len(known))
print('No proof that every material uses the field shadow map, that filtered moments look better, or that GPU can afford this pass.')
