"""Texture and BIN/LDS workspace helpers. No writes to original resources."""
from __future__ import annotations
import io, math, re, struct, unicodedata, mmap, zlib
from dataclasses import dataclass
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from reflexions_core import require, read, sha, LIMIT
from codecs_native import font_map as fm

def current(ws,rel):
    p=ws.layout.path(rel);old=read(p)
    if rel in ws.staged:
        h,b,_=ws.staged[rel];require(sha(old)==h,'Original changed: '+rel);return b
    return old

def find_font_pair(ws,bin_path):
    p=Path(bin_path).resolve();rel=ws.layout.logical(p)
    m=re.fullmatch(r'(?:font)?binary(_?win)?_?(\d+[a-z]?)\.bin',p.name,re.I)
    require(m is not None,'Select a recognized font BIN')
    ls=[x for x in p.parent.iterdir() if re.fullmatch(r'fontImage(_?win)?_?'+re.escape(m[2])+r'\.lds',x.name,re.I) and bool(re.fullmatch(r'fontImage(_?win)_?'+re.escape(m[2])+r'\.lds',x.name,re.I))==bool(m[1])]
    require(len(ls)==1,'Matching LDS missing or ambiguous: '+p.name);return rel,ws.layout.logical(ls[0])

def page_encode(template,canvas,old_image=None):
    """Preserve original BC7 blocks except those deliberately changed; no lossy whole-page rewrite."""
    w,h=canvas.size;ow,oh=fm.dds_size(template);fmt=struct.unpack_from('<I',template,128)[0];hdr=bytearray(template[:148]);struct.pack_into('<II',hdr,12,h,w)
    require(w==ow and h>=oh,'Unsupported atlas geometry')
    pitch=struct.unpack_from('<I',template,20)[0]
    if pitch==len(template)-148:struct.pack_into('<I',hdr,20,w*h*(4 if fmt==29 else 1))
    elif pitch in (0,ow,ow*4):pass
    else:raise ValueError('Unknown DDS pitch')
    if fmt==29:return bytes(hdr)+canvas.tobytes()
    require(fmt==98 and w%4==h%4==oh%4==0,'Unsupported atlas compression')
    try:import numpy as np;from codecs_native.bc7_encoder import bc7_mode6
    except ImportError:raise ValueError('BC7 editing needs NumPy (pip install numpy).')
    def blocks(im):return np.array(im).reshape(im.height//4,4,im.width//4,4,4).transpose(0,2,1,3,4).reshape(-1,16,4)
    orig=blocks(old_image or fm.decode(template));out=blocks(canvas);existing=np.frombuffer(template[148:],dtype=np.uint8).reshape(-1,16).copy()
    mask=np.any(orig!=out[:len(orig)],axis=(1,2))
    if mask.any():existing[mask]=np.frombuffer(bc7_mode6(out[:len(orig)][mask]),dtype=np.uint8).reshape(-1,16)
    extra=out[len(orig):];payload=existing.tobytes()
    if len(extra):
        blank=bc7_mode6(np.zeros((1,16,4),dtype=np.uint8));enc=np.tile(np.frombuffer(blank,dtype=np.uint8),(len(extra),1));mask=np.any(extra!=0,axis=(1,2))
        if mask.any():enc[mask]=np.frombuffer(bc7_mode6(extra[mask]),dtype=np.uint8).reshape(-1,16)
        payload+=enc.tobytes()
    return bytes(hdr)+payload

class FontPair:
    def __init__(self,ws,bin_rel,lds_rel):
        self.ws=ws;self.bin_rel=bin_rel;self.lds_rel=lds_rel;self.b=current(ws,bin_rel);self.l=current(ws,lds_rel)
        (n,self.w,self.h),self.records=fm.parse_map(self.b);self.pages=fm.parse_lds(self.l);require(n==len(self.pages),'Font page mismatch');self.lookup={fm.char(r[1]):r for r in self.records}
        self.groups=[[r for r in self.records if r[0]==i] for i in range(n)];require(fm.pack_map(self.w,self.h,self.groups)==self.b and fm.pack_lds(self.pages)==self.l,'Font original roundtrip failed')
        self.images={}
    def image(self,i):
        if i not in self.images:self.images[i]=fm.decode(self.pages[i])
        return self.images[i]
    def crop(self,c):
        r=self.lookup[c];im=self.image(r[0]);return im.crop(fm.coords(r,im.size))
    def missing(self,s):return ''.join(sorted(set(s)-self.lookup.keys(),key=ord))
    def build(self,tiles):
        require(tiles,'No glyphs selected');pages=list(self.pages);groups=[list(x) for x in self.groups];new={};modify={}
        donor=self.lookup.get('A') or self.records[0];cell=self.crop(fm.char(donor[1])).size
        for c,tile in tiles.items():
            require(len(c)==1 and c not in '\0\n\r\t' and tile.mode=='RGBA','Invalid glyph')
            if c in self.lookup:
                r=self.lookup[c];require(tile.size==self.crop(c).size,'Glyph PNG dimensions mismatch');modify.setdefault(r[0],{})[c]=tile
            else:
                k=fm.key(c);i=next((j for j,g in enumerate(groups) if k<=g[-1][1]),len(groups)-1);require(tile.size==cell,'New glyph PNG must use cell size '+str(cell));require(tile.getchannel('A').getbbox(),'Empty glyph');new.setdefault(i,{})[c]=tile
        for i in sorted(set(new)|set(modify)):
            old=self.image(i);W,H=old.size;added=new.get(i,{});tw,th=cell;stride_x=tw+2;stride_y=th+2;cols=W//stride_x;require(cols>0,'Atlas too narrow')
            NH=H if not added else 1<<(H+math.ceil(len(added)/cols)*stride_y-1).bit_length();require(NH<=4096,'Atlas height limit exceeded')
            canvas=Image.new('RGBA',(W,NH));canvas.paste(old,(0,0));rr=[]
            for r in groups[i]:
                c=fm.char(r[1]);a=fm.coords(r,old.size)
                if c in modify.get(i,{}):canvas.paste(modify[i][c],a[:2])
                v=list(r);v[9]*=H/NH;v[10]*=H/NH;rr.append(tuple(v))
            for j,(c,tile) in enumerate(sorted(added.items(),key=lambda x:fm.key(x[0]))):
                x=j%cols*stride_x;y=H+j//cols*stride_y;canvas.paste(tile,(x,y));base=unicodedata.normalize('NFD',c)[0];v=list(self.lookup.get(base,donor));bb=tile.getchannel('A').getbbox();v[0]=i;v[1]=fm.key(c);v[2]=(v[2]&~0xffff)|len(c.encode('utf8'));v[3]=float(max(1,bb[2]-bb[0]-1));v[4]=float(max(1,bb[3]-bb[1]-1));v[7:11]=[x/W,(x+tw)/W,y/NH,(y+th)/NH];v[11]=float(bb[0]);v[12]=float(max(0,tw-bb[0]-v[3]));rr.append(tuple(v))
            pages[i]=page_encode(self.pages[i],canvas,old);groups[i]=sorted(rr,key=lambda r:r[1])
        b=fm.pack_map(self.w,self.h,groups);l=fm.pack_lds(pages);_,rs=fm.parse_map(b);out={fm.char(r[1]):r for r in rs};after=fm.parse_lds(l);require(set(out)==set(self.lookup)|set(tiles),'Glyph inventory changed unexpectedly')
        # Verify all original glyphs unedited, including metrics and decoded pixels.
        cache={}
        for c,r in self.lookup.items():
            n=out[c];require(r[:7]==n[:7] and r[11:]==n[11:],'Original glyph metrics changed')
            if c in tiles:continue
            if r[0] not in cache:cache[r[0]]=fm.decode(after[r[0]])
            im=cache[r[0]];require(self.crop(c).tobytes()==im.crop(fm.coords(n,im.size)).tobytes(),'An unedited glyph changed (shared compressed block)')
        return b,l
    def stage_pair(self,b,l):
        (n,_,_),rr=fm.parse_map(b);require(len(fm.parse_lds(l))==n,'BIN/LDS pair incompatible');old=self.ws.staged.copy()
        try:self.ws.stage(self.bin_rel,b,'glifos');self.ws.stage(self.lds_rel,l,'glifos')
        except Exception:self.ws.staged=old;raise
    def from_ttf(self,chars,ttf):
        try:
            from fontTools.ttLib import TTFont
        except ImportError as e:raise ValueError('TTF/OTF generation requires fonttools: py -3 -m pip install fonttools') from e
        with TTFont(str(ttf),lazy=True) as check:
            cmap=check.getBestCmap() or {};missing=[c for c in chars if ord(c) not in cmap]
        require(not missing,'Selected font does not cover: '+''.join(missing))
        donor=self.lookup.get('A') or self.records[0];w,h=self.crop(fm.char(donor[1])).size;tiles={}
        for c in chars:
            font=ImageFont.truetype(str(ttf),max(1,int(h*.82)));box=font.getbbox(c);tile=Image.new('RGBA',(w,h));d=ImageDraw.Draw(tile);d.text((max(0,(w-box[2]+box[0])//2)-box[0],max(0,(h-box[3]+box[1])//2)-box[1]),c,font=font,fill='white');tiles[c]=tile
        return self.build(tiles)


def open_font_pair(ws, bin_rel, lds_rel):
    return FontPair(ws,bin_rel,lds_rel)
