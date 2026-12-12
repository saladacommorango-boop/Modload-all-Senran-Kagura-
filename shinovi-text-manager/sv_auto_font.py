"""Experimental DXT5 Unicode expansion using verified blank cells only."""
import io,re,struct,unicodedata as ud
from PIL import Image,ImageDraw
import numpy as np
from sv_core import require
from font_inventory import scan_fonts,current,parse
from outline_sources import AutoSources

def load_fonts(ws):return scan_fonts(ws)
def english_pairs(items):
    require(len(items)==1 and items[0].status=='recognized','English Unicode font missing/incompatible: '+ '; '.join(i.detail for i in items));return items

def generate(f,a,m,chars,paths=None):
    pairs,offs,metrics=parse(f,a,m);mapping={x:y for x,y in pairs if x};images=[Image.open(io.BytesIO(a[p:p+1048704])).convert('RGBA') for p in offs]
    def crop(slot):
        y,x=divmod(slot%256,16);return images[slot//256].crop((x*64,y*64,(x+1)*64,(y+1)*64))
    def bbox(im):return im.getchannel('A').point(lambda v:255 if v>=128 else 0).getbbox()
    # A zero filter key alone is not sufficient: some slots have special icons.
    free=[y for x,y in pairs if not x and 32<=y<len(pairs)-1 and not crop(y).getchannel('A').getbbox()];missing=[c for c in chars if ord(c) not in mapping];require(len(missing)<=len(free),f'Not enough verified blank cells: {len(missing)} needed, {len(free)} available');sources=AutoSources(missing,paths) if missing else None
    out=bytearray(a);nf=bytearray(f);nm=bytearray(m);new=[];oldblocks=set();cap=bbox(crop(mapping[ord('A')]));require(cap,'No Latin reference');capheight=cap[3]-cap[1]
    for c in chars:
        cp=ord(c);require(0<cp<65536,'Font only supports BMP Unicode')
        if cp not in mapping:
            slot=free.pop(0);sz=max(8,round(capheight/0.76));font=sources.get(c,sz)
            while sz>6:
                bb=font.getbbox(c,anchor='ls',stroke_width=2);bw,bh=bb[2]-bb[0],bb[3]-bb[1]
                if bw<=58 and bh<=58:break
                sz-=1;font=sources.get(c,sz)
            bb=font.getbbox(c,anchor='ls',stroke_width=2);bw,bh=bb[2]-bb[0],bb[3]-bb[1];tile=Image.new('RGBA',(64,64));x=(64-bw)//2-bb[0];base=max(-bb[1]+2,min(62-bb[3],cap[3]));ImageDraw.Draw(tile).text((x,base),c,font=font,anchor='ls',fill=(255,255,255,255),stroke_width=2,stroke_fill=(0,0,0,180));require(bbox(tile),'Empty glyph '+repr(c));buf=io.BytesIO();tile.save(buf,format='DDS',pixel_format='DXT5');data=buf.getvalue();require(len(data)==4224 and data[84:88]==b'DXT5','Pillow DXT5 encoder unavailable');y,x=divmod(slot%256,16);start=offs[slot//256]+128
            for row in range(16):
                dest=start+((y*16+row)*256+x*16)*16;out[dest:dest+256]=data[128+row*256:128+(row+1)*256];oldblocks.update(range(dest,dest+256,16))
            struct.pack_into('<H',nf,16+4*slot,cp);mapping[cp]=slot;box=bbox(tile)
        else:slot=mapping[cp];box=bbox(crop(slot))
        require(box,'Mapped glyph has no visible pixels: '+repr(c));x=max(0,min(31,round(box[0]/2)));w=max(1,min(32,round((box[2]-box[0])/2)));nm.extend(struct.pack('<HHH',cp,x,w));new.append(c)
    struct.pack_into('<I',nm,0,len(metrics)+len(new));npairs,noffs,nmetrics=parse(bytes(nf),bytes(out),bytes(nm));require(noffs==offs and all(nmetrics[k]==v for k,v in metrics.items()) and bytes(nm[16:len(m)])==m[16:],'Original metrics changed');require(all(npairs[i]==p for i,p in enumerate(pairs) if p[0]),'Original filter entries changed');require(all(bytes(out[k:k+16])==a[k:k+16] for p in offs for k in range(p+128,p+1048704,16) if k not in oldblocks),'Original compressed block changed');require(all(ord(c) in nmetrics and ord(c) in {x for x,y in npairs} for c in new),'Missing generated character');return bytes(nf),bytes(out),bytes(nm),{'added':len(new),'atlas_added':len(missing),'preserved':len(metrics),'lab_reused':0,'bytes':len(nf)+len(out)+len(nm)}

def prepare_export(ws,items,preset,selected=None,progress=lambda s:None,paths=None,full_alphabet=False,lab=None):
    from sv_import import clone
    out=clone(ws);out.edits={k:v for k,v in ws.edits.items() if selected is None or k in selected};i=english_pairs(items)[0];text=''.join(re.sub(r'<[^<>\r\n]{1,180}>','',v) for v in out.edits.values());raw=(preset['chars'] if full_alphabet else '')+text
    require(not any(ud.category(c).startswith('M') for c in text),'Use NFC precomposed letters');chars=''.join(dict.fromkeys(c for c in raw if c.isprintable() and not c.isspace() and ud.category(c)[0] not in 'CMZ'));missing=i.coverage(chars)
    if not missing:return out,[]
    require(len(missing)<=1000,'Too many missing glyphs');progress('Generating Unicode glyphs / Gerando glifos Unicode');f,a,m,stats=generate(*(current(out,p) for p in i.paths),missing,paths)
    for rel,data in zip(i.paths,(f,a,m)):out.stage(rel,data,'glifos')
    return out,[stats]
