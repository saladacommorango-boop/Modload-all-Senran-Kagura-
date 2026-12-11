from pathlib import Path
import os
from PIL import ImageFont
from fontTools.ttLib import TTFont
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



