"""Automatically discover the game's font pairs and build missing glyphs at export.
No font files are distributed. Use locally installed outline fonts only.
"""
from pathlib import Path
import os, re, copy, unicodedata as ud
from PIL import ImageFont
from fontTools.ttLib import TTFont, TTCollection
from peach_core import require
from font_inventory import scan_fonts
from font_media import open_font_pair
from peach_unicode import expand, inventory, MAX_CHARS


def load_fonts(ws):
    return scan_fonts(ws, ws.layout.base)


def english_pairs(items):
    found = [i for i in items if i.bin_rel.casefold().startswith('gamedata/localize/en/')]
    # Prefer the game's actual EN/system/font folder, not backup/duplicate fonts.
    for folder in ('gamedata/localize/en/system/font/', 'gamedata/localize/en/binary/font/'):
        group = [i for i in found if i.bin_rel.casefold().startswith(folder)]
        if len(group) == 6:
            found = group; break
    expected = {f'fontbinary_win_{n:02d}.bin' for n in range(6)}
    require(len(found) == 6 and {Path(i.bin_rel).name.casefold() for i in found} == expected
            and all(i.status == 'recognized' for i in found),
            'Six original EN BIN/LDS pairs are required (00-05). / Sao necessarios os seis pares originais EN BIN/LDS (00-05).')
    return found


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


def prepare_export(ws, items, preset, selected=None, progress=lambda s:None, paths=None, full_alphabet=True, lab=None):
    """Detached export copy: never changes project state or original files."""
    out=copy.copy(ws);out.edits={k:v for k,v in ws.edits.items() if selected is None or k in selected};out.staged=ws.staged.copy();out.texture_groups=ws.texture_groups.copy()
    pairs=english_pairs(items)
    raw=(preset['chars'] if full_alphabet else '')+''.join(out.edits.values())
    # Combining marks cannot be generated as independent glyphs by this engine.
    # Do not silently drop new marks in edited text.
    marks={c for v in out.edits.values() for c in v if ud.category(c).startswith('M')}
    absent_marks={c for c in marks if any(c not in (i.chars or '') for i in pairs)}
    require(not absent_marks,'Unsupported combining marks / Marcas combinantes nao suportadas: '+', '.join(f'U+{ord(c):04X}' for c in sorted(absent_marks))+'\nUse precomposed characters when possible (NFC).')
    # Limit only visible requested glyphs, not the amount of text.
    visible=''.join(dict.fromkeys(c for c in raw if not c.isspace() and ud.category(c)[0] not in 'CMZ' and c.isprintable()))
    if not visible:return out,[]
    require(len(visible)<=MAX_CHARS, f'Maximum {MAX_CHARS} visible characters per export. Turn off Full alphabet to use only translated characters. / Desmarque Alfabeto completo.')
    chars=inventory(visible)
    missing=''.join(dict.fromkeys(c for i in pairs for c in i.coverage(chars)))
    if not missing:return out,[]
    progress('Finding installed fonts / Procurando fontes instaladas')
    reports=[]
    if lab is None:
        from peach_local_lab import LabLibrary
        lab=LabLibrary()
    sources=None
    for i in pairs:
        progress('Generating glyphs / Gerando glifos: '+Path(i.bin_rel).name)
        f=open_font_pair(out,i.bin_rel,i.lds_rel)
        require(set(f.missing(chars))==set(i.coverage(chars)), 'Font changed since loading / Fonte alterada apos leitura; releia o jogo')
        if not f.missing(chars):continue
        needed=f.missing(chars);tiles=lab.tiles(f,needed) if lab.locations else {}
        fallback=''.join(c for c in needed if c not in tiles)
        if fallback:
            # Coverage may differ per pair; only request the characters not already supplied by a local lab.
            if sources is None or any(c not in sources.choice for c in fallback):
                try:sources=AutoSources(fallback, paths)
                except ValueError as e:
                    extra=('\nLocal lab: '+lab.errors[-1]) if lab.errors else '\nInstall a suitable local font or use compatible optional glyph laboratory archives.'
                    raise ValueError(str(e)+extra) from e
        b,l,stats=expand(f,chars,sources,tiles=tiles);f.stage_pair(b,l);reports.append({'font':i.bin_rel,'lab_reused':len(tiles),'local_generated':len(fallback),**stats})
    return out,reports
