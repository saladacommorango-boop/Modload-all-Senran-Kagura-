"""Validated native CAT framing, independent of a particular release's block count."""
import struct
U=lambda b,o:struct.unpack_from('<I',b,o)[0]
def require(ok,msg):
    if not ok:raise ValueError(msg)
def parse(b):
    require(len(b)>=52 and b[:12]==b'\x01\0\0\0\x01\0\0\0\0\0\0\0','Unsupported CAT signature')
    h,n=U(b,12),U(b,24)
    require(32<=h<=4096 and h%16==0 and 1<=n<=65536 and U(b,16)==len(b)-h,'Invalid CAT header')
    require(h+20+8*n<=len(b) and U(b,h+4)==n,'Invalid CAT table count')
    align=U(b,h+12)
    require(align in (16,32,64,128,256),'Unsupported CAT alignment')
    offs=[U(b,h+20+i*4) for i in range(n)];sizes=[U(b,h+20+n*4+i*4) for i in range(n)]
    require(offs[0]>=20+8*n and offs[0]%align==0 and h+offs[0]<=len(b),'Invalid CAT first block')
    prev=offs[0];blocks=[]
    for o,s in zip(offs,sizes):
        require(o==prev and o+s<=len(b)-h,'Invalid CAT block offset')
        end=(o+s+align-1)//align*align
        require(h+end<=len(b) and not any(b[h+o+s:h+end]),'Invalid CAT padding')
        blocks.append(b[h+o:h+o+s]);prev=end
    require(h+prev==len(b),'Unexpected CAT tail')
    return h,n,offs,blocks
