"""Read-only audit of embedded DXBC pixel shader comparison sampling.
Usage: python audit_shadow.py GAME.exe [GAME.exe ...]
Counts are static candidates, not proof of runtime shader use.
"""
import collections
import hashlib
import pathlib
import re
import struct
import sys

for path in map(pathlib.Path, sys.argv[1:]):
    b = path.read_bytes()
    hist, samplers = collections.Counter(), collections.Counter()
    unique, comp = set(), set()
    malformed = 0
    for m in re.finditer(b'DXBC', b):
        p = m.start()
        if p + 32 > len(b):
            continue
        one, size, n = struct.unpack_from('<III', b, p + 20)
        if one != 1 or size < 36 or p + size > len(b) or not 0 < n <= 32 or 32 + 4*n > size:
            continue
        blob = b[p:p+size]
        for off in struct.unpack_from('<'+'I'*n, blob, 32):
            if not 32+4*n <= off <= size-8:
                continue
            tag = blob[off:off+4]
            length = struct.unpack_from('<I', blob, off+4)[0]
            if tag not in (b'SHDR', b'SHEX') or length < 8 or length % 4 or length > size-off-8:
                continue
            w = struct.unpack_from('<'+'I'*(length//4), blob, off+8)
            if w[0] >> 16 != 0 or w[1] != len(w) or blob in unique:
                continue
            unique.add(blob)
            i = 2
            while i < len(w):
                op, step = w[i]&2047, (w[i]>>24)&127
                if op == 53 and i+1 < len(w):
                    step = w[i+1]
                if not 0 < step <= len(w)-i:
                    malformed += 1
                    break
                if op in (69,70,71,72,73,74,109,126,127,128,129):
                    hist[op] += 1
                if op in (70,71):
                    comp.add(blob)
                if op == 90:
                    samplers[(w[i]>>11)&15] += 1
                i += step
    print(path.name, 'SHA256', hashlib.sha256(b).hexdigest())
    print('unique pixel shaders',len(unique),'sample opcodes',dict(hist),'comparison shaders',len(comp),'sampler declaration modes',dict(samplers),'malformed',malformed)
