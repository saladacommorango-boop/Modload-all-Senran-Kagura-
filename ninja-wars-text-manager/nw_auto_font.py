"""Experimental SDF glyph expansion: original records, cells and auxiliary tail preserved."""
from pathlib import Path
import re,struct,unicodedata as ud
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt
from nw_core import require
from font_inventory import scan_fonts,current
from outline_sources import AutoSources
from ninja_font import parse_pair
from ninja_font_audit import read_map,tail_info,atlas,pack_atlas,HEADER,REC,key

def load_fonts(ws):return scan_fonts(ws)
def english_pairs(items):
    require(len(items)==6 and all(i.status=='recognized' for i in items[:5]),'English text font pairs missing: '+ '; '.join(i.bin_rel+': '+i.detail for i in items if i.status!='recognized'))
    return items[:5]
def crop(raw,pages,g):
    p=pages[g.page];a=np.frombuffer(raw,np.uint8,p.width*p.height,p.offset).reshape(p.height,p.width);x,y,X,Y=g.bounds;return a[y:Y,x:X]
def generate(b,l,chars,sources):
    h,rs,tail=read_map(b);ti=tail_info(tail);require(ti['offset_in_bounds'] and ti['relative_offset']==ti['group_table_end'],'Unknown auxiliary block layout')
    cell,pages,records,_=parse_pair(b,l);g={r.char:r for r in records};require(all(r.bounds[0]%cell==r.bounds[1]%cell==0 for r in records),'Unknown font cell grid')
    pp,_=atlas(l);pp=[bytearray(x) for x in pp];used={(r.page,*r.bounds[:2]) for r in records};free=[]
    for i,p in enumerate(pages):
        a=np.frombuffer(l,np.uint8,p.width*p.height,p.offset).reshape(p.height,p.width)
        for y in range(0,p.height-cell+1,cell):
            for x in range(0,p.width-cell+1,cell):
                if (i,x,y) not in used and not a[y:y+cell,x:x+cell].any():free.append((i,x,y))
    # Add pages only when verified existing slots are insufficient. Match the
    # original A8 DDS format; use compact grid-aligned heights.
    dims=[(p.width,p.height) for p in pages]
    while len(free)<len(chars):
        w=pages[0].width;hgt=cell*max(1,min(2048//cell,(len(chars)-len(free)+(w//cell)-1)//(w//cell)))
        require(len(pp)<128,'Atlas page limit');header=bytearray(pp[0][:128]);struct.pack_into('<III',header,12,hgt,w,w);pi=len(pp);pp.append(header+bytearray(w*hgt));dims.append((w,hgt))
        free.extend((pi,x,y) for y in range(0,hgt-cell+1,cell) for x in range(0,w-cell+1,cell))
    ref=g['A'];aa=crop(l,pages,ref);yy,xx=np.where(aa>=128);cap=int(yy.max()-yy.min()+1);baseline=int(yy.max()+1);refw=int(xx.max()-xx.min()+1);added=[]
    for ch,(pi,x,y) in zip(chars,free):
        sz=max(6,round(cap/0.72));font=sources.get(ch,sz)
        while sz>5:
            bb=font.getbbox(ch,anchor='ls');bw,bh=bb[2]-bb[0],bb[3]-bb[1]
            if bw<=cell-8 and bh<=cell-6:break
            sz-=1;font=sources.get(ch,sz)
        bb=font.getbbox(ch,anchor='ls');bw,bh=bb[2]-bb[0],bb[3]-bb[1];require(bw>0 and bh>0,'Empty glyph '+repr(ch));im=Image.new('L',(cell,cell));x0=(cell-bw)//2-bb[0];base=max(-bb[1]+3,min(cell-bb[3]-3,baseline));ImageDraw.Draw(im).text((x0,base),ch,font=font,anchor='ls',fill=255)
        mask=np.array(im)>=128;require(mask.any(),'Empty glyph '+repr(ch));sd=distance_transform_edt(mask)-distance_transform_edt(~mask);sdf=np.clip(np.rint(128+sd*128/(cell/10)),0,255).astype(np.uint8)
        w,hgt=dims[pi]
        for row in range(cell):
            off=128+(y+row)*w+x;require(not any(pp[pi][off:off+cell]),'Occupied glyph cell');pp[pi][off:off+cell]=sdf[row].tobytes()
        # Native metrics are signed cell-relative values. Estimate from actual
        # visible ink and use the original donor's offsets as calibration.
        a,bm,c,d=ref.metrics;neww=max(1,int(round(c+(bw-refw))));r=REC.pack(key(ch),a+int((refw-bw)/2),bm,neww,d,x/(w-1),y/(hgt-1),(x+cell)/(w-1),(y+cell)/(hgt-1),pi);added.append(r)
    newb=HEADER.pack(0x80000000|len(rs+added),*read_map(b)[0][1:])+b''.join(sorted(rs+added,key=lambda x:REC.unpack(x)[0]))+tail;newl=pack_atlas([bytes(x) for x in pp]);h2,rs2,t2=read_map(newb);c2,p2,g2,_=parse_pair(newb,newl);g2={r.char:r for r in g2};require(t2==tail and h2[1:]==h[1:] and [r for r in rs2 if REC.unpack(r)[0] not in {key(c) for c in chars}]==rs,'Original font metadata changed');require(set(g2)==set(g)|set(chars),'Glyph inventory mismatch')
    for ch,r in g.items():require(r==g2[ch] and np.array_equal(crop(l,pages,r),crop(newl,p2,g2[ch])),'Original glyph changed')
    return newb,newl,{'added':len(chars),'preserved':len(g),'pages_added':len(p2)-len(pages),'bytes':len(newb)+len(newl),'lab_reused':0}
def prepare_export(ws,items,preset,selected=None,progress=lambda s:None,paths=None,full_alphabet=False,lab=None):
    from nw_import import clone
    out=clone(ws);out.edits={k:v for k,v in ws.edits.items() if selected is None or k in selected};pairs=english_pairs(items);text=''.join(re.sub(r'<[^<>\r\n]{1,180}>','',v) for v in out.edits.values());raw=(preset['chars'] if full_alphabet else '')+text
    require(not any(ud.category(c).startswith('M') for c in text),'Use NFC precomposed letters');chars=''.join(dict.fromkeys(c for c in raw if c.isprintable() and not c.isspace() and ud.category(c)[0] not in 'CMZ'))
    missing=''.join(dict.fromkeys(c for i in pairs for c in i.coverage(chars)));require(len(missing)<=1000,'Too many missing characters');reports=[]
    if not missing:return out,reports
    sources=AutoSources(missing,paths)
    for i in pairs:
        absent=i.coverage(chars)
        if not absent:continue
        progress('Generating A8 SDF: '+Path(i.bin_rel).name);b,l,stats=generate(current(out,i.bin_rel),current(out,i.lds_rel),absent,sources);out.stage(i.bin_rel,b,'glifos');out.stage(i.lds_rel,l,'glifos');reports.append(stats)
    return out,reports
