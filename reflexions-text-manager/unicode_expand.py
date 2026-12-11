"""Experimental Reflexions Unicode font expansion. Keeps original DDS pages intact.
New RGBA8 pages are sorted by packed UTF-8 key, with old pages reused verbatim
when an inserted key splits an original range. No game files are written.
"""
from pathlib import Path
from collections import Counter
from io import BytesIO
import struct, unicodedata, math
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from codecs_native import font_map as fm
from reflexions_core import require, LIMIT
MAX_CHARS=3000
# Header copied structurally from the game's standard DX10 RGBA8 sRGB layout.
def dds_rgba(im):
    w,h=im.size
    hdr=bytearray(148);hdr[:4]=b'DDS '
    struct.pack_into('<7I',hdr,4,124,0x2100f,h,w,w*4,1,1)
    struct.pack_into('<II4s',hdr,76,32,4,b'DX10')
    struct.pack_into('<I',hdr,108,0x1000)
    struct.pack_into('<5I',hdr,128,29,3,0,1,0)
    return bytes(hdr)+im.tobytes()

def inventory(raw):
    # Preserve literal scalar values; do not silently normalize text.
    chars=''.join(dict.fromkeys(c for c in raw if not c.isspace() and unicodedata.category(c)[0] not in 'CMZ' and c.isprintable()))
    require(0<len(chars)<=MAX_CHARS,f'Select 1-{MAX_CHARS} visible characters; marks and controls are excluded.')
    return chars

class Sources:
    def __init__(self,paths,chars):
        self.choice={};self.fonts={};self.paths=list(map(Path,paths))
        require(self.paths,'Select at least one TTF/OTF')
        for p in self.paths:
            with TTFont(str(p),lazy=True) as f:
                cmap=f.getBestCmap() or {}
                for c in chars:
                    if c not in self.choice and ord(c) in cmap and cmap[ord(c)]!='.notdef': self.choice[c]=p
        missing=''.join(c for c in chars if c not in self.choice)
        require(not missing,'Font coverage missing: '+missing[:160]+(' ...' if len(missing)>160 else ''))
    def get(self,c,size):
        k=(self.choice[c],size)
        if k not in self.fonts:self.fonts[k]=ImageFont.truetype(str(k[0]),size)
        return self.fonts[k]

def render(f,c,src,cell,donor,anchor):
    w,h=cell;size=max(4,round((anchor[3]-anchor[1])*1.38));font=src.get(c,size);b=font.getbbox(c,anchor='ls');bw,bh=b[2]-b[0],b[3]-b[1]
    require(bw>0 and bh>0,f'Empty outline U+{ord(c):04X}')
    mask=Image.new('L',(bw+4,bh+4));ImageDraw.Draw(mask).text((2-b[0],2-b[1]),c,font=font,anchor='ls',fill=255);bb=mask.getbbox()
    require(bb,f'Empty raster U+{ord(c):04X}');mask=mask.crop(bb);scale=min(1,(w-4)/mask.width,(h-4)/mask.height)
    if scale<1:mask=mask.resize((max(1,int(mask.width*scale)),max(1,int(mask.height*scale))),Image.Resampling.LANCZOS)
    x=max(1,min(w-mask.width-1,anchor[0]));y=max(1,min(h-mask.height-1,round(anchor[3]+(b[1]+bb[1]-2)*scale)))
    tile=Image.new('RGBA',(w,h));white=Image.new('RGBA',mask.size,(255,255,255,0));white.putalpha(mask);tile.paste(white,(x,y));bb=tile.getchannel('A').getbbox()
    require(bb and bb[0]>=1 and bb[1]>=1 and bb[2]<w and bb[3]<h,f'Blank/clipped glyph U+{ord(c):04X}')
    return tile,bb

def expand(f,chars,sources,tiles=None):
    tiles=tiles or {}
    missing=f.missing(inventory(chars));require(missing,'No missing glyphs')
    donor=f.lookup.get('A') or next(r for r in f.records if f.crop(fm.char(r[1])).getchannel('A').getbbox())
    crop=f.crop(fm.char(donor[1]));cell=crop.size;anchor=crop.getchannel('A').getbbox();require(anchor,'Invalid reference glyph')
    w,h=cell;stepx=w+2;stepy=h+2;W=512;cols=W//stepx;rows=2048//stepy;capacity=cols*rows;require(capacity>0,'Unsupported cell size')
    # Merge sorted old records and new UTF-8 keys into runs; old DDS bytes are
    # never decoded/re-encoded for output, even when their ranges split.
    entries=sorted([(r[1],r[0],r) for r in f.records]+[(fm.key(c),-1,c) for c in missing],key=lambda x:x[0])
    runs=[]
    for _,pg,value in entries:
        if not runs or runs[-1][0]!=pg:runs.append((pg,[]))
        runs[-1][1].append(value)
    pages=[];groups=[];old_page_index=[];new_chars=0;total=0
    def append(page,rs,old):
        nonlocal total
        total+=len(page);require(total<=LIMIT-4096 and len(pages)<999,'Atlas output exceeds safe limit; use fewer characters')
        idx=len(pages);pages.append(page);groups.append([tuple([idx,*r[1:]]) for r in rs]);old_page_index.append(old)
    for pg,run in runs:
        if pg>=0:append(f.pages[pg],run,pg);continue
        for offset in range(0,len(run),capacity):
            chunk=run[offset:offset+capacity];H=1<<(math.ceil(len(chunk)/cols)*stepy-1).bit_length();H=max(64,H);require(H<=2048,'New page exceeds 2048 pixels');canvas=Image.new('RGBA',(W,H));rs=[]
            for j,c in enumerate(chunk):
                x=j%cols*stepx;y=j//cols*stepy;tile=tiles.get(c)
                if tile is None:tile,bb=render(f,c,sources,cell,donor,anchor)
                else:bb=tile.getchannel('A').getbbox();require(tile.size==cell and bb,'Invalid laboratory tile')
                canvas.paste(tile,(x,y));v=list(donor);v[1]=fm.key(c);v[2]=(v[2]&~0xffff)|len(c.encode('utf8'));v[3]=float(max(1,bb[2]-bb[0]-1));v[4]=float(max(1,bb[3]-bb[1]-1));v[7:11]=[x/W,(x+w)/W,y/H,(y+h)/H];v[11]=float(bb[0]);v[12]=float(max(0,w-bb[0]-v[3]));rs.append(tuple(v));new_chars+=1
            append(dds_rgba(canvas),rs,None)
    b=fm.pack_map(f.w,f.h,groups);l=fm.pack_lds(pages);_,records=fm.parse_map(b);out={fm.char(r[1]):r for r in records};after=fm.parse_lds(l)
    require(set(out)==set(f.lookup)|set(missing),'Inventory mismatch')
    for c,r in f.lookup.items():
        n=out[c];require(n[1:]==r[1:] and after[n[0]]==f.pages[r[0]],f'Original glyph changed U+{ord(c):04X}')
    cache={}
    for c in missing:
        r=out[c];i=r[0]
        if i not in cache:cache[i]=fm.decode(after[i])
        im=cache[i];require(im.crop(fm.coords(r,im.size)).getchannel('A').getbbox(),f'New glyph empty U+{ord(c):04X}')
    return b,l,{'added':new_chars,'original':len(f.lookup),'pages_before':len(f.pages),'pages_after':len(pages),'bytes':len(b)+len(l),'preserved':len(f.lookup)}

def stage_batch(ws,items,chars,paths,progress=lambda s:None):
    from font_media import open_font_pair
    chars=inventory(chars);require(items,'Select at least one font pair');require(all(i.status=='recognized' for i in items),'Select recognized pairs only')
    absent=''.join(dict.fromkeys(c for i in items for c in i.coverage(chars)))
    require(absent,'All selected pairs already cover this inventory');sources=Sources(paths,absent)
    # Transactional detached staging, then commit only after all pairs pass.
    import copy
    temp=copy.copy(ws);temp.staged=ws.staged.copy();report=[]
    for i in items:
        progress(i.bin_rel);f=open_font_pair(temp,i.bin_rel,i.lds_rel)
        missing=f.missing(chars);require(set(missing)==set(i.coverage(chars)),'Font changed since audit; scan again')
        if not missing:continue
        b,l,stats=expand(f,chars,sources);f.stage_pair(b,l);report.append({'font':i.bin_rel,**stats})
    return temp.staged,report
