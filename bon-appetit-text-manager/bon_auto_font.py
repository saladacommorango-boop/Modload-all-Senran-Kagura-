"""Automatic glyph generation using installed outline fonts; original game files remain read-only."""
from pathlib import Path
import re,unicodedata as ud
from bon_core import require
from font_inventory import scan_fonts,current
from outline_sources import AutoSources

def load_fonts(ws):return scan_fonts(ws)
def english_pairs(items):
    require(len(items)==1 and all(i.status=='recognized' for i in items),'Missing or incompatible English fonts / Fontes inglesas ausentes ou incompativeis: '+ '; '.join(i.bin_rel+': '+i.detail for i in items if i.status!='recognized'))
    return items

def prepare_export(ws,items,preset,selected=None,progress=lambda s:None,paths=None,full_alphabet=False,lab=None):
    from bon_import import clone
    out=clone(ws);out.edits={k:v for k,v in ws.edits.items() if selected is None or k in selected};pairs=english_pairs(items)
    text=''.join(re.sub(r'<[^<>\r\n]{1,180}>','',v) for v in out.edits.values());raw=(preset['chars'] if full_alphabet else '')+text
    marks={c for c in text if ud.category(c).startswith('M') and any(c not in (i.chars or '') for i in pairs)}
    require(not marks,'Unsupported combining marks. Use NFC / Use caracteres compostos: '+', '.join('U+%04X'%ord(c) for c in sorted(marks)))
    chars=''.join(dict.fromkeys(c for c in raw if c.isprintable() and not c.isspace() and ud.category(c)[0] not in 'CMZ'))
    missing=''.join(dict.fromkeys(c for i in pairs for c in i.coverage(chars)))
    if not missing:return out,[]
    require(len(missing)<=1000,'Too many missing glyphs; use only necessary characters.')
    progress('Finding installed fonts / Procurando fontes instaladas');sources=AutoSources(missing,paths);reports=[]
    for i in pairs:
        absent=i.coverage(chars)
        if not absent:continue
        progress('Generating glyphs / Gerando glifos: '+Path(i.bin_rel).name)
        b,l,stats=generate(out,i,absent,sources);out.stage(i.bin_rel,b,'glifos');out.stage(i.lds_rel,l,'glifos');reports.append({'font':i.bin_rel,'lab_reused':0,**stats})
    return out,reports

def generate(ws,i,chars,sources):
    from codecs_native.bon_font import Map
    from PIL import Image,ImageDraw
    f=Map(current(ws,i.bin_rel),current(ws,i.lds_rel));require(f.can_edit(),'Unsupported font layout');tiles={}
    cap=f.crop('A').getchannel('A').getbbox();require(cap,'Missing Latin reference')
    for c in chars:
        slot=f.slots.get(c);w,h=(slot.bounds[2]-slot.bounds[0],slot.bounds[3]-slot.bounds[1]) if slot else (16,32)
        # Use original cap height and baseline, then shrink to fit actual grid cell.
        size=max(8,round((cap[3]-cap[1])*1.3));font=sources.get(c,size)
        while size>4:
            box=font.getbbox(c,anchor='ls',stroke_width=1)
            if box[2]-box[0]<=w-2 and box[3]-box[1]<=h-2:break
            size-=1;font=sources.get(c,size)
        box=font.getbbox(c,anchor='ls',stroke_width=1);bw,bh=box[2]-box[0],box[3]-box[1];require(0<bw<=w and 0<bh<=h,'Glyph does not fit fixed cell: '+repr(c))
        tile=Image.new('RGBA',(w,h));x=(w-bw)//2-box[0];y=max(-box[1]+1,min(h-box[3]-1,cap[3]));ImageDraw.Draw(tile).text((x,y),c,font=font,anchor='ls',fill='white',stroke_width=1,stroke_fill=(15,22,45,255));require(tile.getchannel('A').getbbox(),'Empty glyph: '+repr(c));tiles[c]=tile
    b,l=f.build(tiles);return b,l,dict(added=len(tiles),preserved=len(f.glyphs),bytes=len(b)+len(l))
