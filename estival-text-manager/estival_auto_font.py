"""Native Estival glyph generation using installed outline fonts."""
from pathlib import Path
import os, copy, struct, unicodedata as ud, re
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont, TTCollection
from estival_core import require
from font_inventory import scan_fonts,open_pair
from senran_font import SenranFont

def load_fonts(ws):return scan_fonts(ws)

def english_pairs(items):
    require(len(items)==3 and all(i.status=='recognized' for i in items),'Three original E BIN/LDS pairs are required. / Sao necessarios os tres pares de fontes E originais: '+ '; '.join(i.bin_rel+': '+i.detail for i in items if i.status!='recognized'))
    return items

def font_paths():
    roots = [Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'] if os.name == 'nt' else [Path('/usr/share/fonts'), Path('/usr/local/share/fonts')]
    if os.name == 'nt' and os.environ.get('LOCALAPPDATA'):
        roots.append(Path(os.environ['LOCALAPPDATA']) / 'Microsoft/Windows/Fonts')
    roots += [Path.home()/'.fonts', Path.home()/'.local/share/fonts'] if os.name != 'nt' else []
    paths = set()
    for root in roots:
        if root.is_dir():
            for p in root.rglob('*'):
                if p.suffix.lower() in ('.ttf', '.otf', '.ttc', '.otc') and p.is_file(): paths.add(p)
    # Font names are only preferences; cmap coverage is always checked.
    preferred = ('segoeui.ttf','arial.ttf','calibri.ttf','tahoma.ttf','notosans-regular.ttf','dejavusans.ttf','liberationsans-regular.ttf','notosanscjk-regular.ttc','msgothic.ttc','msyh.ttc','malgun.ttf','nirmala.ttf')
    def rank(p):
        n = p.name.lower()
        return (preferred.index(n) if n in preferred else len(preferred),
                any(x in n for x in ('italic','bold','thin','light','black','condensed','symbol','emoji','dingbat','wingding','math')), n, str(p))
    return sorted(paths, key=rank)


class AutoSources:
    def __init__(self, chars, paths=None):
        self.choice = {}; self.fonts = {}; remaining = {ord(c) for c in chars}
        for p in font_paths() if paths is None else paths:
            if not remaining: break
            try:
                p=Path(p)
                if p.suffix.lower() in ('.ttc','.otc'):
                    with p.open('rb') as f:
                        h=f.read(12)
                    if h[:4]!=b'ttcf': continue
                    count=min(64,int.from_bytes(h[8:12],'big'))
                else: count=1
                for idx in range(count):
                    if not remaining:break
                    with TTFont(str(p),fontNumber=idx,lazy=True) as f:
                        cmap=f.getBestCmap() or {}; covered={n for n in remaining if cmap.get(n) not in (None,'.notdef')}
                        if not covered:continue
                    # Verify FreeType can open this face before committing it.
                    ImageFont.truetype(str(p),16,index=idx,layout_engine=ImageFont.Layout.BASIC)
                    for n in covered:self.choice[chr(n)]=(p,idx)
                    remaining-=covered
            except Exception:
                continue
        if remaining:
            missing=' '.join(f'U+{n:04X} ({chr(n)})' for n in sorted(remaining)[:30])
            raise ValueError('No installed font covers: '+missing+'\nInstall a font for this language, then export again. / Instale uma fonte para esse idioma e exporte novamente.')
    def get(self,c,size):
        p,idx=self.choice[c];key=(p,idx,size)
        if key not in self.fonts:self.fonts[key]=ImageFont.truetype(str(p),size,index=idx,layout_engine=ImageFont.Layout.BASIC)
        return self.fonts[key]



def render_sprite(f,c,sources):
    model=ud.normalize('NFD',c)[0]
    if model not in f.lookup or not f.get_sprite(model).getchannel('A').getbbox():model='A' if c.isupper() else 'a' if c.islower() else 'A'
    ref=f.get_sprite(model);w,h=ref.size;cap=f.get_sprite('A').getchannel('A').getbbox();require(cap,'Invalid cap glyph')
    # Calibrate the local typeface's capital height against the original atlas.
    nominal=max(8,round((cap[3]-cap[1])*1.33));face=sources.get(c,nominal)
    cb=face.getbbox('A',anchor='ls');refheight=max(1,cb[3]-cb[1]);size=max(6,round(nominal*(cap[3]-cap[1])/refheight));face=sources.get(c,size)
    b=face.getbbox(c,anchor='ls');bw,bh=b[2]-b[0],b[3]-b[1];require(bw>0 and bh>0,f'Empty glyph U+{ord(c):04X}')
    mask=Image.new('L',(bw+4,bh+4));ImageDraw.Draw(mask).text((2-b[0],2-b[1]),c,font=face,anchor='ls',fill=255);bb=mask.getbbox();require(bb,f'Empty glyph U+{ord(c):04X}');mask=mask.crop(bb)
    scale=min(1,(w-4)/mask.width,(h-4)/mask.height)
    if scale<1:mask=mask.resize((max(1,round(mask.width*scale)),max(1,round(mask.height*scale))),Image.Resampling.LANCZOS)
    x=max(1,min(w-mask.width-1,round((w-mask.width)/2)));y=max(1,min(h-mask.height-1,round(cap[3]+(b[1]+bb[1]-2)*scale)))
    tile=Image.new('RGBA',(w,h));white=Image.new('RGBA',mask.size,(255,255,255,0));white.putalpha(mask);tile.paste(white,(x,y));return tile,model,tile.getchannel('A').getbbox()

def expand(f,chars,sources):
    missing=[c for c in chars if c not in f.lookup];old={c:(bytes(r),f.get_sprite(c).tobytes()) for c,r in f.lookup.items()};prepared=[];bounds={}
    for c in missing:
        pic,model,bb=render_sprite(f,c,sources);prepared.append((c,pic,model));bounds[c]=bb
    f.extra_pages_enabled=True;f.add_many(prepared)
    for c,bb in bounds.items():
        r=f.lookup[c];flags=struct.unpack_from('<I',r,8)[0];struct.pack_into('<I',r,8,(flags&~0xffff)|len(c.encode('utf8')))
        struct.pack_into('<2f',r,12,float(max(1,bb[2]-bb[0])),float(max(1,bb[3]-bb[1])))
        struct.pack_into('<2f',r,44,float(bb[0]),float(max(0,f.get_sprite(c).width-bb[2])))
    b,l=f.save_bytes();out=SenranFont(b,l,f.name,f.game,f.font_directory)
    require(set(out.lookup)==set(old)|set(missing),'Glyph inventory mismatch')
    for c,(rec,pixels) in old.items():
        nr=bytes(out.lookup[c]);require(nr[4:28]==rec[4:28] and nr[44:]==rec[44:] and out.get_sprite(c).tobytes()==pixels,'Original glyph changed: '+repr(c))
    for c in missing:require(out.get_sprite(c).getchannel('A').getbbox(),'New glyph empty: '+repr(c))
    return b,l,dict(added=len(missing),bytes=len(b)+len(l),preserved=len(old),pages=len(out.sections))

def prepare_export(ws,items,preset,selected=None,progress=lambda s:None,paths=None,full_alphabet=False,lab=None):
    from estival_import import clone
    out=clone(ws);out.edits={k:v for k,v in ws.edits.items() if selected is None or k in selected};pairs=english_pairs(items)
    # Exclude engine markup from glyph demand; preserve literal visible button icons.
    text=''.join(re.sub(r'<[^<>\r\n]{1,180}>','',v) for v in out.edits.values())
    raw=(preset['chars'] if full_alphabet else '')+text
    marks={c for c in text if ud.category(c).startswith('M') and any(c not in (i.chars or '') for i in pairs)}
    require(not marks,'Unsupported combining marks / Use caracteres compostos NFC: '+', '.join('U+%04X'%ord(c) for c in sorted(marks)))
    chars=''.join(dict.fromkeys(c for c in raw if c.isprintable() and not c.isspace() and ud.category(c)[0] not in 'CMZ'))
    missing=''.join(dict.fromkeys(c for i in pairs for c in i.coverage(chars)))
    if not missing:return out,[]
    require(len(missing)<=1000,'Too many missing glyphs for the native 64-page limit; use only necessary characters.')
    progress('Finding installed fonts / Procurando fontes instaladas');sources=AutoSources(missing,paths);reports=[]
    for i in pairs:
        if not i.coverage(chars):continue
        progress('Generating glyphs / Gerando glifos: '+Path(i.bin_rel).name);f=open_pair(out,i.bin_rel,i.lds_rel)
        b,l,stats=expand(f,chars,sources);out.stage(i.bin_rel,b,'glifos');out.stage(i.lds_rel,l,'glifos');reports.append({'font':i.bin_rel,'lab_reused':0,**stats})
    return out,reports
