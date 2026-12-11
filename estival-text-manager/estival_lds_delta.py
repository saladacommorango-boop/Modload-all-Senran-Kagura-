import struct
from delta_codec import MAG
from estival_core import sha
from burst_font import parse_lds

def make_lds_delta(old,new):
    before=parse_lds(old);after=parse_lds(new);offset=12+4*len(before);offsets={}
    for pg in before:offsets[sha(pg)]=(offset,len(pg));offset+=len(pg)
    out=bytearray(MAG+b'C'+struct.pack('<Q',len(new)))
    def add(b):out.extend(b'A'+struct.pack('<I',len(b))+b)
    add(new[:12+4*len(after)])
    for pg in after:
        found=offsets.get(sha(pg))
        if found:out.extend(b'C'+struct.pack('<QI',*found))
        else:add(pg)
    return bytes(out)
