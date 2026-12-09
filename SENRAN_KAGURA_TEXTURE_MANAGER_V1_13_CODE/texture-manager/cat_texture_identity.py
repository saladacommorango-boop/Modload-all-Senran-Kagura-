# -*- coding: utf-8 -*-
"""Read-only indexed CAT texture identification, independent of DDS ordinals.

Does not rebuild containers. Only associates unique verified member names (and
explicit GXT slots), within an unambiguous pair of CAT paths. Unknown structures
are not assigned by signature order or byte offset.
"""
from dataclasses import dataclass
from pathlib import Path
from collections import defaultdict
import struct
import mmap
from estival_cat_hd_probe import parse_estival, FormatError
from sixgame_dds import parse_dds
from estival_gxt_hd import parse_gxt_member
from burst_flat_hd import _png_size

@dataclass(frozen=True)
class Resource:
    name: str
    slot: int
    offset: int
    length: int
    kind: str
    width: int
    height: int
    automatic: bool = True

    @property
    def identity(self):
        return (self.name.casefold(), self.slot)


def _u(b, p):
    return struct.unpack_from('<I', b, p)[0]


def _zero(b, lo, hi, limit=4096):
    return 0 <= hi-lo <= limit and not any(b[lo:hi])


def _direct(b, name, start, end, slot=-1):
    if not 0 <= start < end <= len(b):
        return None
    info = parse_dds(b, start)
    if info and _zero(b, start+info.length, end):
        return Resource(name, slot, start, info.length, 'dds', info.width, info.height)
    if b[start:start+8] == b'\x89PNG\r\n\x1a\n' and end-start <= 128*1024**2:
        info = _png_size(b[start:end], allow_trailing=True)
        if info and _zero(b, start+info[1], end):
            (w,h), n = info
            return Resource(name, slot, start, n, 'png', w, h)
    return None


def _hier_groups(b, detailed=False):
    """Validate named tables under the observed two-child Playable parent.

    Counts are read from tables, not hardcoded 4+16. A small nonnegative
    difference between leaf size fields and indexed end is allowed only for
    zero padding (observed in externally edited CATs). This is read-only.
    """
    marker=struct.pack('<IIII',1,1,0,256)
    # The final ancestor checks already require these exact offsets. Derive
    # them first, rather than searching every byte of every texture payload.
    if len(b)<0x12c:return []
    p=len(b)-_u(b,0x128)
    if not 1024<=p<=len(b)-512 or p+0x124>len(b):return []
    a=p+512;s=len(b)-_u(b,p+0x120)
    if not a<s<len(b) or s+256>len(b):return []
    candidates=[]
    for a in (a,s):
        if b[a:a+16]!=marker:continue
        h=a+256
        if h+36>len(b):continue
        if (_u(b,h),_u(b,h+4),_u(b,h+12))!=(0,2,256):continue
        padded,exact,stop=(_u(b,h+i) for i in (24,28,32))
        name_at=h+256; t=h+padded
        if not (1<=exact<=65536 and 256+exact<=padded<=65536 and t+12<=len(b)):continue
        raw=b[name_at:name_at+exact]
        if not raw.endswith(b',\r\n') or not _zero(b,name_at+exact,t,65536):continue
        try:names=[x.decode('ascii') for x in raw[:-3].split(b',\r\n')]
        except UnicodeError:continue
        n=len(names)
        if not 1<=n<=1024 or any(not x or len(x)>255 or any(ord(c)<32 or ord(c)>126 for c in x) for x in names):continue
        tl,count,end=(_u(b,t+i) for i in (0,4,8));dat=t+tl
        if count!=n or tl!=12+4*n or dat>len(b) or not 0<=stop-end<=255:continue
        extent=a+256+_u(b,a+16)
        if not dat<min(dat+end,extent)<=extent<=len(b) or dat+stop>extent+255:continue
        physical_end=min(dat+end,extent)
        if not _zero(b,physical_end,extent):continue
        offs=struct.unpack_from(f'<{n}I',b,t+12)
        if offs[0]!=0 or any(x>=y for x,y in zip(offs,offs[1:])) or dat+offs[-1]>=physical_end:continue
        ranges=[(name,dat+off,dat+last) for name,off,last in zip(names,offs,(*offs[1:],physical_end-dat))]
        candidates.append((a,extent,ranges,t,dat,end,stop))
    # Identify the unique consecutive pair whose ancestor fields confirm the layout.
    pairs=[]
    for first in candidates:
        a,ae,ar,*_=first
        for second in candidates:
            s,se,sr,*_=second
            p=a-512
            if p<1024 or ae!=s or se!=len(b):continue
            expected={16:len(b)-256,0x128:len(b)-p,p+16:len(b)-p-256,
                      p+0x118:s-p-256,p+0x11c:s-p-512,p+0x120:len(b)-s,
                      a+16:s-a-256,s+16:len(b)-s-256}
            if all(_u(b,k)==v for k,v in expected.items()):pairs.append((first,second) if detailed else ar+sr)
    if len(pairs)!=1:return []
    return pairs[0]


def _ui_tree_resources(b):
    """Observed Reflexions UI tree: root -> typed branches -> named leaves.

    Read-only structural validation. Every child extent is cross-checked against
    its own header and the parent offset/size table. No signature guessing.
    Unknown branches are not interpreted as image members. Duplicate names
    remain manual; the group number is a display label, not an identity match.
    """
    marker=(1,1,0,256)
    def check(ok):
        if not ok: raise FormatError('UI CAT: invalid structure')
    def header(a,e):
        check(0<=a<=e-512 and e<=len(b) and a%256==0 and e%256==0)
        check(struct.unpack_from('<4I',b,a)==marker and a+256+_u(b,a+16)==e)
        h=a+256; count,kind=_u(b,h+4),_u(b,h+8)
        check(_u(b,h)==0 and _u(b,h+12)==256 and 1<=count<=1024)
        check(_u(b,a+20)==kind and _u(b,a+24)==count)
        return h,count,kind
    def children(a,e):
        h,n,kind=header(a,e)
        check(h+20+8*n<=e)
        offs=struct.unpack_from(f'<{n}I',b,h+20)
        sizes=struct.unpack_from(f'<{n}I',b,h+20+4*n)
        check(offs[0]==((20+8*n+255)//256)*256)
        check(all(x%256==0 and y>=512 and y%256==0 and h+x+y==h+z
                  for x,y,z in zip(offs,sizes,(*offs[1:],e-h))))
        out=[]
        for o,size in zip(offs,sizes):
            lo,hi=h+o,h+o+size
            out.append((lo,hi,header(lo,hi)[2]))
        return out
    def leaf(a,e):
        h,n,kind=header(a,e);check(kind==0 and n==2)
        padded,exact,stop=(_u(b,h+i) for i in (24,28,32))
        t=h+padded;na=h+256
        check(1<=exact<=65536 and 256+exact<=padded<=65536 and t+12<=e)
        raw=b[na:na+exact];check(raw.endswith(b',\r\n') and _zero(b,na+exact,t,65536))
        names=raw[:-3].decode('ascii').split(',\r\n');n=len(names)
        check(1<=n<=1024 and all(x and len(x)<=255 and all(32<=ord(c)<127 for c in x) for x in names))
        tl,count,last=(_u(b,t+i) for i in (0,4,8));dat=t+tl
        check(tl==12+4*n and count==n and dat<e and stop==last and abs(dat+last-e)<=255)
        end=min(dat+last,e);check(_zero(b,end,e))
        offs=struct.unpack_from(f'<{n}I',b,t+12)
        check(offs[0]==0 and all(x<y for x,y in zip(offs,offs[1:])) and dat+offs[-1]<end)
        out=[]
        for name,o,z in zip(names,offs,(*offs[1:],end-dat)):
            r=_direct(b,name,dat+o,dat+z)
            check(r is not None)
            out.append(r)
        return out
    try:
        h,n,kind=header(0,len(b));check(kind==0 and n>=3)
        branches=children(0,len(b));out=[]
        for bi,(a,e,k) in enumerate(branches):
            if k!=2:continue
            for gi,(lo,hi,lk) in enumerate(children(a,e)):
                check(lk==0)
                out.extend((bi,gi,r) for r in leaf(lo,hi))
        check(bool(out))
        counts=defaultdict(int)
        for _,_,r in out:counts[r.name.casefold()]+=1
        result=[]
        for bi,gi,r in out:
            unique=counts[r.name.casefold()]==1
            name=r.name if unique else f'{r.name} [G{bi+1}.{gi+1}]'
            result.append(Resource(name,r.slot,r.offset,r.length,r.kind,r.width,r.height,unique))
        return result
    except (FormatError,UnicodeError,struct.error,ValueError):
        return []


def _shinovi_resources(b):
    """Shinovi PC CAT: CSV names plus packed DDS table or one GXT per row.
    Validate every offset and extent before returning named identities.
    Same-size writes only; no variable-size reconstruction is implied.
    """
    try:
        if len(b)<128:return []
        start,table=struct.unpack_from('<2I',b)
        if not (64<=start<table<len(b) and start%64==table%64==0 and table-start<=1024*1024):return []
        names_raw=b[start:table].rstrip(b'\0')
        if not names_raw.endswith(b'\n'):return []
        rows=[x.split(',') for x in names_raw.decode('ascii').splitlines()]
        n=len(rows)
        if not 1<=n<=8192 or any(len(x)!=3 or not x[2] or len(x[2])>255 or any(ord(c)<32 or ord(c)>126 for c in x[2]) for x in rows):return []
        names=[x[2] for x in rows]
        out=[]
        if rows[0][:2]==['GXT','conv1'] and all(x[:2]==['',''] for x in rows[1:]):
            if _u(b,8)!=0xffffffff or not _zero(b,12,start):return []
            tl,count,total=struct.unpack_from('<3I',b,table);dat=table+tl;end=table+total
            if count!=n or tl!=12+4*n or not dat<end<=len(b) or not _zero(b,end,len(b),64):return []
            offs=struct.unpack_from(f'<{n}I',b,table+12)
            if offs[0]!=0 or any(x>=y for x,y in zip(offs,offs[1:])) or dat+offs[-1]>=end:return []
            for name,o,z in zip(names,offs,(*offs[1:],end-dat)):
                r=_direct(b,name,dat+o,dat+z)
                if not r or r.kind!='dds':return []
                out.append(r)
        elif all(x[:2]==['GXT','conv'] for x in rows):
            if 4*(n+2)>start or _u(b,4*(n+1))!=0xffffffff or not _zero(b,4*(n+2),start):return []
            offs=struct.unpack_from(f'<{n}I',b,4)
            if offs[0]!=table or any(x>=y for x,y in zip(offs,offs[1:])) or offs[-1]>=len(b):return []
            for name,o,z in zip(names,offs,(*offs[1:],len(b))):
                if o%64 or z-o<16:return []
                h,count,total,zero=struct.unpack_from('<4I',b,o)
                if (h,count,zero)!=(16,1,0) or not 16<total<=z-o or not _zero(b,o+total,z,64):return []
                r=_direct(b,name,o+16,o+total)
                if not r or r.kind!='dds' or r.length+16!=total:return []
                out.append(r)
        else:return []
        counts=defaultdict(int)
        for r in out:counts[r.name.casefold()]+=1
        return [r if counts[r.name.casefold()]==1 else Resource(f'{r.name} [#{i+1}]',r.slot,r.offset,r.length,r.kind,r.width,r.height,False) for i,r in enumerate(out)]
    except (struct.error,UnicodeError,ValueError):return []


def _shinovi_mixed_resources(b):
    """Conservative mixed-resource CSV CAT variant.

    The top-level offset table indexes typed groups, not continuation rows.
    Only explicitly named GXT conv/conv1 groups are interpreted; opaque model
    groups are skipped. This does not infer names from DDS signature order.
    """
    try:
        if len(b)<128:return []
        start,first=struct.unpack_from('<2I',b)
        if not (64<=start<first<len(b) and start%64==first%64==0 and first-start<=1024*1024):return []
        raw=b[start:first].rstrip(b'\0')
        if not raw.endswith(b'\n'):return []
        rows=[x.split(',') for x in raw.decode('ascii').splitlines()]
        if not 1<=len(rows)<=8192 or any(len(x)!=3 or not x[2] or len(x[2])>255 or any(not 32<=ord(c)<=126 for c in x[2]) for x in rows):return []
        groups=[]
        for typ,conv,name in rows:
            if typ:
                if not typ.isascii() or not typ.isalnum():return []
                groups.append((typ,conv,[name]))
            elif groups and conv=='' and groups[-1][:2]==('GXT','conv1'):
                groups[-1][2].append(name)
            else:return []
        # Keep the established homogeneous formats strict. The additional
        # parser is only used when the CSV table explicitly includes other types
        # or multiple packed GXT groups.
        if not any(t!='GXT' for t,_,_ in groups) and not (len(groups)>1 and any(c=='conv1' for _,c,_ in groups)):return []
        n=len(groups)
        if 4*(n+2)>start or _u(b,4*(n+1))!=0xffffffff or not _zero(b,4*(n+2),start,1024*1024):return []
        offs=struct.unpack_from(f'<{n}I',b,4)
        if offs[0]!=first or any(x>=y for x,y in zip(offs,offs[1:])) or offs[-1]>=len(b) or any(o%64 for o in offs):return []
        out=[]
        for (typ,conv,names),o,z in zip(groups,offs,(*offs[1:],len(b))):
            if typ!='GXT':continue
            if conv=='conv' and len(names)==1:
                if z-o<16:return []
                h,count,total,zero=struct.unpack_from('<4I',b,o)
                if (h,count,zero)!=(16,1,0) or not 16<total<=z-o or not _zero(b,o+total,z,64):return []
                r=_direct(b,names[0],o+16,o+total)
                if not r or r.kind!='dds' or r.length+16!=total:return []
                out.append(r)
            elif conv=='conv1':
                if z-o<12:return []
                tl,count,total=struct.unpack_from('<3I',b,o);dat=o+tl;end=o+total
                if count!=len(names) or tl!=12+4*count or not dat<end<=z or not _zero(b,end,z,64):return []
                sub=struct.unpack_from(f'<{count}I',b,o+12)
                if sub[0]!=0 or any(x>=y for x,y in zip(sub,sub[1:])) or dat+sub[-1]>=end:return []
                for name,a,e in zip(names,sub,(*sub[1:],end-dat)):
                    r=_direct(b,name,dat+a,dat+e)
                    if not r or r.kind!='dds':return []
                    out.append(r)
            else:return []
        counts=defaultdict(int)
        for r in out:counts[r.name.casefold()]+=1
        return [r if counts[r.name.casefold()]==1 else Resource(f'{r.name} [#{i+1}]',r.slot,r.offset,r.length,r.kind,r.width,r.height,False) for i,r in enumerate(out)]
    except (struct.error,UnicodeError,ValueError):return []


def shinovi_gxt(b,name):
    """Single DDS wrapper used by loose Shinovi GXT resources."""
    if len(b)<144:return None
    h,count,total,zero=struct.unpack_from('<4I',b)
    if (h,count,zero)!=(16,1,0) or not 16<total<=len(b) or not _zero(b,total,len(b),64):return None
    r=_direct(b,name,16,total)
    return r if r and r.kind=='dds' and r.length+16==total else None


def indexed_resources(b):
    """Return verified direct image members, including PNG and indexed GXT slots."""
    try:
        idx=parse_estival(b)
        ranges=[(m.name,m.start,m.end) for m in idx.members]
    except FormatError:
        ranges=_hier_groups(b)
    if not ranges:return _shinovi_resources(b) or _shinovi_mixed_resources(b) or _ui_tree_resources(b)
    # Duplicated member names are not identities; skip all copies.
    counts=defaultdict(int)
    for name,_,_ in ranges:counts[name.casefold()]+=1
    out=[]
    for name,start,end in ranges:
        if counts[name.casefold()]!=1:continue
        direct=_direct(b,name,start,end)
        if direct:
            out.append(direct);continue
        if not 0<end-start<=128*1024**2:continue
        # For known GXT wrappers the indexed subslot is meaningful. Only use
        # validated DDS subslots; unknown wrappers are left for manual editing.
        gxt=parse_gxt_member(b[start:end])
        if gxt:
            for e in gxt.entries:
                if e.editable:
                    r=_direct(b,name,start+e.start,start+e.end,e.ordinal)
                    if r:out.append(r)
    return out


def normalized_path(value):
    parts=str(value).replace('\\','/').casefold().split('/')
    if 'gamedata' in parts:parts=parts[parts.index('gamedata')+1:]
    return '/'.join(p for p in parts if p not in ('','.'))


def choose_cat(candidates, guest_rel):
    """Exact path first; path suffix only with a unique match; basename last."""
    g=normalized_path(guest_rel)
    exact=[p for p in candidates if normalized_path(candidates[p])==g]
    if exact:return exact[0] if len(exact)==1 else None
    suffix=[p for p in candidates if (g.endswith('/'+normalized_path(candidates[p])) or
                   normalized_path(candidates[p]).endswith('/'+g))]
    if suffix:return suffix[0] if len(suffix)==1 else None
    basename=g.rsplit('/',1)[-1]
    matches=[p for p in candidates if normalized_path(candidates[p]).rsplit('/',1)[-1]==basename]
    return matches[0] if len(matches)==1 else None

