"""Lossless adaptive merge for old Peach Ball donor font pairs.
Keep the local glyphs (including previously added glyphs), add only missing
characters from a verified donor. Copy aligned BC7 blocks or RGBA pixels;
no rasterization or recompression. Format follows the legacy loader.
"""
import math,struct
from peach_codecs import font_map as fm
from peach_core import require


def parse(b,l):
    (n,w,h),records=fm.parse_map(b);pages=fm.parse_lds(l)
    require(n==len(pages) and 1<=n<=128 and 1<=w<=256 and 1<=h<=256 and 0<len(records)<=20000,'Incompatible font map/atlas')
    require(fm.pack_map(w,h,[[r for r in records if r[0]==i] for i in range(n)])==b and fm.pack_lds(pages)==l,'Noncanonical font pair')
    for p in pages:
        pw,ph=fm.dds_size(p);require(pw==512 and 64<=ph<=2048 and ph%4==0,'Unsupported font atlas geometry')
    for r in records:
        require(all(math.isfinite(v) for v in r[3:]),'Nonfinite glyph metrics');rect(r,pages[r[0]])
    return (w,h),records,pages

def fmt(p):return struct.unpack_from('<I',p,128)[0]

def rect(r,p):
    w,h=fm.dds_size(p);v=[r[7]*w,r[9]*h,r[8]*w,r[10]*h];a=tuple(round(x) for x in v)
    require(all(abs(x-y)<.005 for x,y in zip(v,a)) and 0<=a[0]<a[2]<=w and 0<=a[1]<a[3]<=h,'Invalid glyph UV');return a

def envelope(a):return (a[0]//4*4,a[1]//4*4,(a[2]+3)//4*4,(a[3]+3)//4*4)

def rows(p,a):
    x,y,x2,y2=a;w,_=fm.dds_size(p)
    if fmt(p)==98:
        for yy in range(y//4,y2//4):
            off=148+(yy*(w//4)+x//4)*16;yield off,(x2-x)//4*16
    else:
        for yy in range(y,y2):
            off=148+(yy*w+x)*4;yield off,(x2-x)*4

def blank(p):
    f=fmt(p);w,h=fm.dds_size(p);size=512*512*(1 if f==98 else 4);out=bytearray(148+size);out[:148]=p[:148];struct.pack_into('<II',out,12,512,512)
    pitch=struct.unpack_from('<I',p,20)[0]
    if pitch==len(p)-148:struct.pack_into('<I',out,20,size)
    elif pitch in (0,512,2048):pass
    else:raise ValueError('Unsupported DDS pitch')
    if f==98:out[148::16]=b'\x40'*(size//16)
    return out

def merge(b,l,db,dl):
    shape,records,pages=parse(b,l);ds,dr,dp=parse(db,dl);require(shape==ds,'Donor font geometry mismatch')
    old={r[1] for r in records};added=[r for r in dr if r[1] not in old]
    if not added:return b,l,0
    entries=sorted([(r,pages[r[0]]) for r in records]+[(r,dp[r[0]]) for r in added],key=lambda a:a[0][1]);groups=[];out=[];cur=None;x=y=4;rh=0
    for r,p in entries:
        a=rect(r,p);e=envelope(a);ew,eh=e[2]-e[0],e[3]-e[1];require(ew+8<=512 and eh+8<=512,'Glyph exceeds atlas')
        if x+ew+4>512:x=4;y+=rh+4;rh=0
        if cur is None or fmt(cur)!=fmt(p) or y+eh+4>512:
            cur=blank(p);out.append(cur);groups.append([]);x=y=4;rh=0
        t=(x,y,x+ew,y+eh)
        for (so,n),(to,m) in zip(rows(p,e),rows(cur,t),strict=True):
            require(n==m,'Glyph block mismatch');cur[to:to+n]=p[so:so+n]
        nx,ny=x+a[0]-e[0],y+a[1]-e[1];v=list(r);v[0]=len(groups)-1;v[7:11]=[nx/512,(nx+a[2]-a[0])/512,ny/512,(ny+a[3]-a[1])/512];groups[-1].append(tuple(v));x+=ew+4;rh=max(rh,eh)
    require(len(out)<=64 and sum(map(len,out))<=64*1024**2,'Adaptive font exceeds loader limits')
    nb=fm.pack_map(*shape,groups);nl=fm.pack_lds([bytes(p) for p in out]);_,rr,pp=parse(nb,nl)
    require(len(rr)==len(entries),'Glyph count mismatch')
    for (r,p),v in zip(entries,rr,strict=True):
        require(r[1:7]==v[1:7] and r[11:]==v[11:],'Glyph metric changed')
        q=pp[v[0]];a,z=rect(r,p),rect(v,q);require(fmt(p)==fmt(q) and (a[2]-a[0],a[3]-a[1],a[0]%4,a[1]%4)==(z[2]-z[0],z[3]-z[1],z[0]%4,z[1]%4),'Glyph rectangle changed')
        for (so,n),(to,m) in zip(rows(p,envelope(a)),rows(q,envelope(z)),strict=True):require(n==m and p[so:so+n]==q[to:to+m],'Glyph pixels changed')
    return nb,nl,len(added)
