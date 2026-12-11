from dataclasses import dataclass
from pathlib import Path
import re
from reflexions_core import read,require,sha
from font_media import open_font_pair,current,find_font_pair
@dataclass(frozen=True)
class FontInfo:
    bin_rel:str;lds_rel:str;count:int|None;chars:str|None;pages:int|None;status:str;detail:str=''
    def coverage(self,chars):
        available=set(self.chars or '')
        return None if self.chars is None else ''.join(c for c in dict.fromkeys(chars) if c not in available)

def current(ws,rel):
    raw=read(ws.layout.path(rel))
    if rel in ws.staged:
        h,b,_=ws.staged[rel];require(sha(raw)==h,'Original font changed: '+rel);return b
    return raw

def is_target_font(ws,p):
    from resource_discovery import locale
    return locale(p,ws.layout.base) in (None,'en')

def scan_fonts(ws,folder=None):
    from resource_discovery import discover
    files=list(ws.layout.files());out=[]
    for label in ('00','01','02'):
        name='binary_win_'+label+'.bin';candidates=[p for p in files if re.fullmatch(r'(?:font)?binary(?:_?win)?_?'+label+r'\.bin',p.name,re.I) and is_target_font(ws,p)]
        def load(p):
            b,l=find_font_pair(ws,p);f=open_font_pair(ws,b,l);return FontInfo(b,l,len(f.lookup),''.join(f.lookup),len(f.pages),'recognized')
        try:_,info=discover(candidates,ws.layout.base,load,name);out.append(info)
        except (ValueError,OSError) as e:out.append(FontInfo(name,'',None,None,None,'missing-pair',str(e)))
    return out
