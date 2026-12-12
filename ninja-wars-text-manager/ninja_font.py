"""Read-only Ninja Wars font map and A8 DDS atlas parser.
The optional trailing icon/atlas blocks in BIN are deliberately not rewritten.
"""
from __future__ import annotations
import math
import struct
from dataclasses import dataclass
from PIL import Image

HEADER=struct.Struct('<I4H')
RECORD=struct.Struct('<I4h4fI')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def is_map(raw):
    return len(raw)>=HEADER.size and bool(struct.unpack_from('<I',raw)[0]&0x80000000)


@dataclass(frozen=True)
class Page:
    offset:int
    width:int
    height:int


@dataclass(frozen=True)
class Glyph:
    char:str
    page:int
    bounds:tuple[int,int,int,int]
    metrics:tuple[int,int,int,int]


def parse_atlas(raw):
    require(len(raw)>=16,'Ninja LDS: truncated header')
    start,n,total=struct.unpack_from('<3I',raw)
    require(0<n<=128 and start==12+4*n and total==len(raw) and start<total,'Ninja LDS: invalid header')
    offs=list(struct.unpack_from('<'+'I'*n,raw,12))+[total-start]
    require(offs[0]==0 and all(x<y for x,y in zip(offs,offs[1:])),'Ninja LDS: invalid page offsets')
    pages=[]
    for a,b in zip(offs,offs[1:]):
        pos=start+a;end=start+b
        require(end-pos>=128 and raw[pos:pos+4]==b'DDS ','Ninja LDS: missing DDS header')
        sz,flags,h,w,pitch,depth,mips=struct.unpack_from('<7I',raw,pos+4)
        pf=struct.unpack_from('<8I',raw,pos+76)
        require(sz==124 and 2<=w<=8192 and 2<=h<=8192 and pitch==w and mips==1 and depth<=1,'Ninja LDS: unsupported DDS geometry')
        require(pf==(32,2,0,8,0,0,0,255),'Ninja LDS: expected 8-bit alpha DDS')
        require(end-pos==128+w*h,'Ninja LDS: invalid DDS size')
        pages.append(Page(pos+128,w,h))
    return pages


def parse_pair(raw,atlas):
    require(len(raw)>=HEADER.size,'Ninja BIN: truncated header')
    flag,size,cell,height,version=HEADER.unpack_from(raw)
    n=flag&0x7fffffff
    end=HEADER.size+RECORD.size*n
    require(flag&0x80000000 and 0<n<=100000 and end+8<=len(raw) and 0<size<=1024 and 0<cell<=1024 and 0<height<=1024 and version==1,'Ninja BIN: unsupported map header')
    pages=parse_atlas(atlas);glyphs=[];prev=-1
    for key,a,b,c,d,u0,v0,u1,v1,i in RECORD.iter_unpack(memoryview(raw)[HEADER.size:end]):
        require(key>prev and i<len(pages),'Ninja BIN: invalid key order or page');prev=key
        letter=key.to_bytes(4,'big').lstrip(b'\0').decode('utf-8')
        require(len(letter)==1 and int.from_bytes(letter.encode('utf-8'),'big')==key,'Ninja BIN: invalid UTF-8 key')
        page=pages[i]
        require(all(math.isfinite(x) and 0<=x<=maximum+1e-6 for x,maximum in zip((u0,v0,u1,v1),(page.width/(page.width-1),page.height/(page.height-1),page.width/(page.width-1),page.height/(page.height-1)))),'Ninja BIN: invalid UV')
        # Original maps use (dimension - 1) as the divisor, including their
        # exclusive right/bottom boundary. UV may exceed 1 by one pixel.
        x0,y0,x1,y1=(round(t) for t in (u0*(page.width-1),v0*(page.height-1),u1*(page.width-1),v1*(page.height-1)))
        require(0<=x0<x1<=page.width and 0<=y0<y1<=page.height,'Ninja BIN: glyph outside atlas')
        require(x1-x0==y1-y0==cell,'Ninja BIN: inconsistent cell size')
        glyphs.append(Glyph(letter,i,(x0,y0,x1,y1),(a,b,c,d)))
    return cell,pages,glyphs,len(raw)-end


class NinjaFontPair:
    read_only=True
    def __init__(self,ws,bin_rel,lds_rel):
        from sixgame_media import current
        self.ws=ws;self.bin_rel=bin_rel;self.lds_rel=lds_rel
        self.b=current(ws,bin_rel);self.l=current(ws,lds_rel)
        self.w,self.pages,self.records,self.tail_size=parse_pair(self.b,self.l);self.h=self.w
        self.glyphs={r.char:r for r in self.records}
        self.lookup={r.char:(r.page,*r.bounds) for r in self.records}
        self.images={}
    def image(self,i):
        if i not in self.images:
            p=self.pages[i];mask=Image.frombytes('L',(p.width,p.height),self.l[p.offset:p.offset+p.width*p.height]);im=Image.new('RGBA',mask.size,'white');im.putalpha(mask);self.images[i]=im
        return self.images[i]
    def crop(self,c):
        r=self.glyphs[c];return self.image(r.page).crop(r.bounds)
    def missing(self,chars):
        return ''.join(sorted(set(chars)-self.lookup.keys(),key=ord))
    def build(self,*args,**kwargs):
        raise ValueError('Ninja Wars: font map and atlas are read-only; safe reconstruction is not implemented.')
    stage_pair=build
    from_ttf=build
