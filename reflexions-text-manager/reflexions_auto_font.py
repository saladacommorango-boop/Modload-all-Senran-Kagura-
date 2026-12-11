"""Automatic glyph generation using installed outline fonts; original game files remain read-only."""
from pathlib import Path
import re,unicodedata as ud
from reflexions_core import require
from font_inventory import scan_fonts,current
from outline_sources import AutoSources

def load_fonts(ws):return scan_fonts(ws)
def english_pairs(items):
    require(len(items)==3 and all(i.status=='recognized' for i in items),'Missing or incompatible English fonts / Fontes inglesas ausentes ou incompativeis: '+ '; '.join(i.bin_rel+': '+i.detail for i in items if i.status!='recognized'))
    return items

def prepare_export(ws,items,preset,selected=None,progress=lambda s:None,paths=None,full_alphabet=False,lab=None):
    from reflexions_import import clone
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
    from font_media import open_font_pair
    from unicode_expand import expand
    return expand(open_font_pair(ws,i.bin_rel,i.lds_rel),chars,sources)
