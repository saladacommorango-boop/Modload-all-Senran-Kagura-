from dataclasses import dataclass
from pathlib import Path
import re
from nw_core import read,require,sha
from ninja_font import parse_pair
@dataclass(frozen=True)
class FontInfo:
    bin_rel:str;lds_rel:str;count:int|None;chars:str|None;pages:int|None;status:str;detail:str=''
    def coverage(self,chars):return ''.join(c for c in dict.fromkeys(chars) if c not in set(self.chars or ''))
def current(ws,rel):
    b=read(ws.layout.path(rel))
    if rel in ws.staged:
        h,t,_=ws.staged[rel];require(sha(b)==h,'Original font changed');return t
    return b
def is_target_font(ws,p):return p.parent.name.casefold()=='en' and bool(re.fullmatch(r'(?:binary_0[0-5]\.bin|fontImage_0[0-5]\.lds)',p.name,re.I))
def scan_fonts(ws,folder=None):
    files=list(ws.layout.files());out=[]
    for k in range(6):
        bn=f'binary_{k:02d}.bin';ln=f'fontImage_{k:02d}.lds';br=bn;lr=ln
        try:
            bs=[p for p in files if p.name.casefold()==bn.casefold() and is_target_font(ws,p)];require(len(bs)==1,'Missing or ambiguous English font '+bn);p=bs[0];br=ws.layout.logical(p)
            ls=[q for q in p.parent.iterdir() if q.name.casefold()==ln.casefold()];require(len(ls)==1,'Missing atlas '+ln);lr=ws.layout.logical(ls[0]);_,pages,glyphs,_=parse_pair(current(ws,br),current(ws,lr));require(k!=5 or set(g.char for g in glyphs)==set('0123456789'),'Unexpected numeric font')
            out.append(FontInfo(br,lr,len(glyphs),''.join(g.char for g in glyphs),len(pages),'recognized','Numeric only' if k==5 else 'A8 SDF'))
        except Exception as e:out.append(FontInfo(br,lr,None,None,None,'missing',str(e)))
    return out
