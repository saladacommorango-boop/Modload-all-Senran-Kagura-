"""Bon Appetit MFT/MIB v2 font reader (GXT Morton-tiled atlases).
No game bytes or third-party font data are embedded in this implementation.
Coverage counts are nonblank mapped cells, excluding repeated placeholder tiles.
Experimental writes are restricted to the English UTF-8 fixed-grid RGBA font.
"""
from __future__ import annotations
import io, struct, functools, math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw

GRID=struct.Struct('<II4H')
DIRECT=struct.Struct('<II4HII')
RGBA=0x0c001000
BC1=0x85000000
BC3=0x87000000


def require(ok,msg):
    if not ok:raise ValueError(msg)


def u16(b,p):return struct.unpack_from('<H',b,p)[0]
def u32(b,p):return struct.unpack_from('<I',b,p)[0]


@dataclass(frozen=True)
class Page:
    start:int; end:int; offset:int; length:int; width:int; height:int; fmt:int

@dataclass(frozen=True)
class Glyph:
    char:str; page:int; bounds:tuple[int,int,int,int]


@functools.lru_cache(maxsize=8)
def morton_indices(w,h):
    """Vita GXT swizzle: y in the even bits, x in the odd bits."""
    require(w>0 and h>0 and w&(w-1)==0 and h&(h-1)==0,'GXT requires power-of-two grid')
    bits=min(w,h).bit_length()-1
    spread=[sum(((i>>j)&1)<<(2*j) for j in range(bits)) for i in range(min(w,h))]
    mask=(1<<bits)-1
    xx=[(spread[x&mask]<<1)|((x>>bits)<<(2*bits)) for x in range(w)]
    yy=[spread[y&mask]|((y>>bits)<<(2*bits)) for y in range(h)]
    return tuple(a|b for a in yy for b in xx)


def rearrange(data,w,h,bpp,encode=False):
    require(len(data)==w*h*bpp,'Invalid GXT pixel/block size')
    indices=morton_indices(w,h)
    try:
        import numpy as np
    except ImportError:
        out=bytearray(len(data));src=memoryview(data)
        for i,j in enumerate(indices):
            if encode:out[j*bpp:(j+1)*bpp]=src[i*bpp:(i+1)*bpp]
            else:out[i*bpp:(i+1)*bpp]=src[j*bpp:(j+1)*bpp]
        return bytes(out)
    a=np.frombuffer(data,dtype=np.uint8).reshape(-1,bpp);ix=np.asarray(indices)
    if not encode:return a[ix].tobytes()
    out=np.empty_like(a);out[ix]=a;return out.tobytes()


def parse_mib(b):
    require(len(b)>=32 and b[:4]==b'MIB ' and struct.unpack_from('<IIH',b,4)==(2,7,1),'Unsupported MIB v2 header')
    n=u16(b,14);table=16+4*n;require(0<n<=512 and table<=len(b),'Invalid MIB page count')
    offsets=list(struct.unpack_from('<'+'I'*n,b,16))+[len(b)]
    require(offsets[0]==(table+15)&~15 and not any(b[table:offsets[0]]) and all(a<z and a%16==0 for a,z in zip(offsets,offsets[1:])),'Invalid MIB page offsets')
    pages=[]
    for a,z in zip(offsets,offsets[1:]):
        require(a+112<=z,'Truncated MIB entry');prefix=u32(b,a+8);g=a+prefix
        require(prefix in (48,64) and g+64<=z and b[g:g+4]==b'GXT\0','Invalid GXT entry')
        ver,num,off,size,p4,p8,res=struct.unpack_from('<7I',b,g+4)
        o,s,pal,flags,typ,fmt,w,h,mips=struct.unpack_from('<6I2HI',b,g+32)
        require((ver,num,off,p4,p8,res)==(0x10000003,1,64,0,0,0) and (o,s,pal,flags,typ,mips)==(off,size,0xffffffff,0,0,1),'Unsupported GXT texture metadata')
        require(0<w<=2048 and 0<h<=2048 and w&(w-1)==0 and h&(h-1)==0 and fmt in (RGBA,BC1,BC3),'Unsupported GXT texture format')
        expected=w*h*4 if fmt==RGBA else w*h//(2 if fmt==BC1 else 1)
        require(size==expected and g+off+size==z,'GXT texture extent mismatch')
        pages.append(Page(a,z,g+off,size,w,h,fmt))
    return pages


def decode_page(b,p):
    raw=b[p.offset:p.offset+p.length];w,h=p.width,p.height
    if p.fmt==RGBA:return Image.frombytes('RGBA',(w,h),rearrange(raw,w,h,4))
    require(w%4==h%4==0,'Invalid BC geometry')
    bc1=p.fmt==BC1
    payload=rearrange(raw,w//4,h//4,8 if bc1 else 16)
    hdr=bytearray(128);hdr[:4]=b'DDS ';struct.pack_into('<7I',hdr,4,124,0x81007,h,w,len(payload),0,1);struct.pack_into('<II4s',hdr,76,32,4,b'DXT1' if bc1 else b'DXT5');struct.pack_into('<I',hdr,108,0x1000)
    with Image.open(io.BytesIO(hdr+payload)) as im:return im.convert('RGBA')


def block_start(key):
    if key==0:return 0,1
    a=key.to_bytes(4,'big').lstrip(b'\0')
    if len(a)==2 and 0xc0<=a[0]<=0xdf and 0x80<=a[1]<=0xbf:
        start=((a[0]&31)<<6)|(a[1]&63)
    elif len(a)==3 and 0xe0<=a[0]<=0xef and all(0x80<=x<=0xbf for x in a[1:]):
        start=((a[0]&15)<<12)|((a[1]&63)<<6)|(a[2]&63)
    else:return None
    return (start,len(a)) if start%256==0 else None


def key_for_block(start):
    # U+0000 block of multibyte UTF-8 is intentionally keyed as C0 80.
    if start==0:return 0xc080
    return int.from_bytes(chr(start).encode('utf-8'),'big')


def decode_cp932(key):
    try:
        c=key.to_bytes(4,'big').lstrip(b'\0').decode('cp932')
        return c if len(c)==1 and c.isprintable() else None
    except (UnicodeError,OverflowError):return None


def grid_char(key,i,utf8):
    if not utf8:
        if key and (key&255)+i>255:return None
        return decode_cp932(key+i)
    start=block_start(key)
    if start is None:return None
    cp,n=start
    try:
        c=chr(cp+i)
        return c if c.isprintable() and len(c.encode('utf-8'))==n else None
    except (ValueError,UnicodeError):return None


class Map:
    def __init__(self,b,l):
        require(len(b)>=108 and b[:4]==b'MFT ' and struct.unpack_from('<5I',b,4)==(2,16,0x10001,32,0),'Unsupported MFT v2 header')
        stride,total,enc,table,ext,n,groups=struct.unpack_from('<HHIIIHH',b,44)
        require(stride==16 and enc in (0,1) and table==92 and 0<n<=512 and groups in (0,1),'Unsupported MFT table')
        self.b=b;self.l=l;self.utf8=bool(enc);self.pages=parse_mib(l);self.grid=[];self.direct=[];self.images={};self.unknown=[];self.placeholders=0
        require(n+groups==len(self.pages) and table+n*16<=len(b),'MFT/MIB page count mismatch')
        self.grid=list(GRID.iter_unpack(b[table:table+n*16]));seen=set()
        for i,(key,zero,w,h,nx,ny) in enumerate(self.grid):
            p=self.pages[i]
            require(key not in seen and zero==0 and (nx,ny)==(16,16) and p.width in (w*nx,2*w*nx) and h*ny==p.height and 0<w<=128 and 0<h<=128,'Unsupported MFT grid geometry');seen.add(key)
            if self.utf8 and block_start(key) is None:self.unknown.append(key)
        if not groups:
            require(total==n and ext==0 and len(b)==table+n*16,'Unexpected MFT trailing block')
        else:
            require(groups==1 and not self.utf8 and ext==table+n*16 and ext+8<=len(b),'Unsupported MFT direct map')
            start,count,cell=struct.unpack_from('<IHH',b,ext)
            require(start==0 and total==n+1+count and ext+8+count*24==len(b) and count==u32(b,72) and cell==32,'Invalid MFT direct table')
            for key,zero,x,y,w,h,page,flags in DIRECT.iter_unpack(b[ext+8:]):
                require(zero==flags==0 and n<=page<len(self.pages) and w>0 and h>0 and x+w<=self.pages[page].width and y+h<=self.pages[page].height,'Invalid MFT direct glyph')
                c=decode_cp932(key)
                if c:self.direct.append(Glyph(c,page,(x,y,x+w,y+h)))
        self.glyphs={};self.slots={}
        for i,(key,_,w,h,nx,ny) in enumerate(self.grid):
            if key in self.unknown:continue
            im=self.image(i);w=im.width//nx;h=im.height//ny
            tiles=[im.crop((j%nx*w,j//nx*h,(j%nx+1)*w,(j//nx+1)*h)) for j in range(nx*ny)]
            frequent=Counter(t.tobytes() for t in tiles)
            for j,tile in enumerate(tiles):
                c=grid_char(key,j,self.utf8)
                if c is None:continue
                g=Glyph(c,i,(j%nx*w,j//nx*h,(j%nx+1)*w,(j//nx+1)*h));self.slots.setdefault(c,g)
                if not tile.getchannel('A').getbbox():continue
                # CJK font sheets use repeated X fallback cells. Exclude highly
                # repeated pixel-identical cells rather than claiming support.
                if frequent[tile.tobytes()]>=8:self.placeholders+=1;continue
                self.glyphs.setdefault(c,g)
        for g in self.direct:
            self.slots[g.char]=g
            if self.image(g.page).crop(g.bounds).getchannel('A').getbbox():self.glyphs[g.char]=g
        self.w,self.h=self.grid[0][2:4]
    def image(self,i):
        if i not in self.images:self.images[i]=decode_page(self.l,self.pages[i])
        return self.images[i]
    def crop(self,c):
        g=self.glyphs[c];return self.image(g.page).crop(g.bounds)
    def missing(self,s):return ''.join(sorted(set(s)-self.glyphs.keys(),key=ord))
    def can_edit(self):
        # Fixed-grid UTF-8 English layout; do not attempt unknown MFT tables,
        # CP932 fonts, icon pages or block-compressed rewrites.
        return (self.utf8 and not self.direct and not self.unknown and self.grid[:2]==[(0,0,16,32,16,16),(0xc080,0,16,32,16,16)] and all(p.fmt==RGBA for p in self.pages[:2]) and self.b[76:92].rstrip(b'\0')==b'en_font00' and not any(self.b[64:76]))
    def build(self,tiles):
        require(self.can_edit(),'Bon Appetit: only the recognized English UTF-8 grid supports experimental editing')
        require(tiles and len(tiles)<=1024,'Select 1 to 1024 glyphs')
        records=list(self.grid);chunks=[self.l[p.start:p.end] for p in self.pages];changes={};expected={}
        for c,tile in tiles.items():
            require(len(c)==1 and c.isprintable() and not c.isspace() and ord(c)<=0xffff and tile.mode=='RGBA' and tile.getchannel('A').getbbox(),'Invalid glyph')
            cp=ord(c);key=0 if cp<128 else key_for_block(cp&~255);i=next((i for i,r in enumerate(records) if r[0]==key),None)
            if i is None:
                require(cp>=128 and len(records)<128 and block_start(key) is not None,'Unsupported new glyph page')
                i=len(records);records.append((key,0,16,32,16,16));p=self.pages[1];template=bytearray(chunks[1]);name=(f'{key:04x}' if key<0x10000 else f'{key:06x}');name=(name[:2]+'_'+name[2:]).encode('ascii');require(len(name)<=8,'Unsupported MIB page label');template[40:48]=name.ljust(8,b'\0');template[p.offset-p.start:]=bytes(p.length);chunks.append(bytes(template));changes[i]=Image.new('RGBA',(256,512))
            w,h=(self.pages[i].width//16,self.pages[i].height//16) if i<len(self.pages) else records[i][2:4];require(tile.size==(w,h),'Glyph PNG dimensions mismatch: expected '+str((w,h)))
            if i<len(self.pages):require(self.pages[i].fmt==RGBA,'Cannot rewrite compressed/icon font page')
            j=cp if key==0 else cp-block_start(key)[0];require(0<=j<256 and grid_char(key,j,True)==c,'Invalid character mapping')
            xy=(j%16*w,j//16*h);im=changes.setdefault(i,self.image(i).copy() if i<len(self.pages) else Image.new('RGBA',(256,512)));im.paste(tile,xy);expected[c]=tile.tobytes()
        for i,im in changes.items():
            p=self.pages[i] if i<len(self.pages) else self.pages[1];rel=p.offset-p.start;chunks[i]=chunks[i][:rel]+rearrange(im.tobytes(),im.width,im.height,4,True)
        # All table/page entries are sorted by their packed character base.
        order=sorted(range(len(records)),key=lambda i:records[i][0]);n=len(order)
        head=bytearray(self.b[:92]);struct.pack_into('<H',head,46,n);struct.pack_into('<H',head,60,n);outb=bytes(head)+b''.join(GRID.pack(*records[i]) for i in order)
        head=bytearray(self.l[:16]);struct.pack_into('<H',head,14,n);offset=(16+4*n+15)&~15;offsets=[]
        for i in order:offsets.append(offset);offset+=len(chunks[i])
        outl=bytes(head)+struct.pack('<'+'I'*n,*offsets)+bytes((-(16+4*n))%16)+b''.join(chunks[i] for i in order)
        check=Map(outb,outl);require(set(self.glyphs)|set(tiles)==set(check.glyphs),'Unexpected character coverage change')
        for c in self.glyphs:
            if c not in tiles:require(self.crop(c).tobytes()==check.crop(c).tobytes(),'Unedited glyph changed')
        for c,data in expected.items():require(check.crop(c).tobytes()==data,'Edited glyph failed verification')
        # Every unchanged full page (including unknown padding and icon data)
        # must still be byte-identical.
        for new_i,old_i in enumerate(order):
            if old_i<len(self.pages) and old_i not in changes:
                p=self.pages[old_i];q=check.pages[new_i];require(self.l[p.start:p.end]==outl[q.start:q.end],'Original MIB page changed')
        return outb,outl


class BonFontPair:
    def __init__(self,ws,bin_rel,lds_rel):
        from font_inventory import current
        self.ws=ws;self.bin_rel=bin_rel;self.lds_rel=lds_rel;self.b=current(ws,bin_rel);self.l=current(ws,lds_rel);self.map=Map(self.b,self.l);self.w=self.map.w;self.h=self.map.h
        self.pages=self.map.pages;self.lookup={c:(g.page,*g.bounds) for c,g in self.map.glyphs.items()};self.read_only=not self.map.can_edit()
    def crop(self,c):return self.map.crop(c)
    def missing(self,s):return self.map.missing(s)
    def build(self,tiles):return self.map.build(tiles)
    def stage_pair(self,b,l):
        require(not self.read_only,'Font is read-only');check=Map(b,l);require(check.can_edit(),'Imported MFT/MIB is not the supported English grid');old=self.ws.staged.copy()
        try:self.ws.stage(self.bin_rel,b,'glifos');self.ws.stage(self.lds_rel,l,'glifos')
        except Exception:self.ws.staged=old;raise
    def from_ttf(self,chars,ttf):
        require(not self.read_only,'Font is read-only')
        try:from fontTools.ttLib import TTFont
        except ImportError as e:raise ValueError('TTF/OTF generation requires fonttools') from e
        with TTFont(str(ttf),lazy=True) as font:
            cmap=font.getBestCmap() or {};require(all(ord(c) in cmap for c in chars),'Selected TTF/OTF does not cover all characters')
        tiles={}
        for c in chars:
            g=self.map.slots.get(c);w,h=(g.bounds[2]-g.bounds[0],g.bounds[3]-g.bounds[1]) if g else (16,32)
            for size in range(max(1,int(h*.75)),0,-1):
                font=ImageFont.truetype(str(ttf),size);box=font.getbbox(c,stroke_width=1)
                if box[2]-box[0]<=w and box[3]-box[1]<=h:break
            tile=Image.new('RGBA',(w,h));d=ImageDraw.Draw(tile);d.text(((w-box[2]+box[0])//2-box[0],(h-box[3]+box[1])//2-box[1]),c,font=font,fill='white',stroke_width=1,stroke_fill=(15,22,45,255));tiles[c]=tile
        return self.build(tiles)
