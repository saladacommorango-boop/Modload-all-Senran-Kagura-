"""Read-only Estival font pair recognition, never writes the game."""
from dataclasses import dataclass
from pathlib import Path
import re
from estival_core import read,require,sha
from senran_font import SenranFont
from burst_font import code

@dataclass(frozen=True)
class FontInfo:
    bin_rel:str;lds_rel:str;count:int|None;chars:str|None;pages:int|None;status:str;detail:str=''
    def coverage(self,chars):
        return None if self.chars is None else ''.join(c for c in dict.fromkeys(chars) if c not in set(self.chars))

def current(ws,rel):
    raw=read(ws.layout.path(rel))
    if rel in ws.staged:
        h,b,_=ws.staged[rel];require(sha(raw)==h,'Original font changed: '+rel);return b
    return raw

def open_pair(ws,b,l):
    label=Path(b).stem.rsplit('_',1)[-1]
    f=SenranFont(current(ws,b),current(ws,l),label,'Estival Versus',ws.layout.path(b).parent)
    require(len(f.lookup)==len(f.font['records']),'Invalid Unicode map: '+b)
    for ch,r in f.lookup.items():
        require(len(ch)==1,'Invalid glyph key');g=f._groups_by_code[code(r)]
        require(int.from_bytes(r[:4],'little')==g,'Atlas index mismatch')
        f.get_sprite(ch)
    return f

FOLDERS=('GameData/system/font/E','GameData/Localize/EN/system/font','GameData/Localize/E/system/font')
def scan_fonts(ws,folder=None):
    out=[]
    for label in ('00','01','02'):
        candidates=[]
        for directory in FOLDERS:
            b=ws.layout.path(directory+'/binary_win_'+label+'.bin');l=ws.layout.path(directory+'/fontImage_win_'+label+'.lds')
            if b.is_file() and l.is_file():candidates.append((b,l))
        if len(candidates)!=1:
            out.append(FontInfo('binary_win_'+label+'.bin','',None,None,None,'missing-pair','Missing or ambiguous English pair'));continue
        b,l=map(ws.layout.logical,candidates[0])
        try:
            f=open_pair(ws,b,l);out.append(FontInfo(b,l,len(f.lookup),''.join(f.lookup),len(f.sections),'recognized'))
        except Exception as e:out.append(FontInfo(b,l,None,None,None,'unknown',str(e)))
    return out
