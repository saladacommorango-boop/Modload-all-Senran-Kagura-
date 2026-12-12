from dataclasses import dataclass
from pathlib import Path
import re
from bon_core import read,require,sha
from codecs_native.bon_font import Map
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

def is_target_font(ws,p):return p.name.casefold() in ('en_font00.mft','en_font00.mib')

def scan_fonts(ws,folder=None):
    candidates=[p for p in ws.layout.files() if p.name.casefold()=='en_font00.mft'];out=[]
    if len(candidates)!=1:return [FontInfo('en_font00.mft','',None,None,None,'missing-pair','Missing or ambiguous English MFT/MIB')]
    p=candidates[0];b=ws.layout.logical(p);l=''
    try:
        matches=[q for q in p.parent.iterdir() if q.name.casefold()=='en_font00.mib'];require(len(matches)==1,'Matching MIB not found');l=ws.layout.logical(matches[0]);m=Map(current(ws,b),current(ws,l));require(m.can_edit(),'English font is not recognized as editable');return [FontInfo(b,l,len(m.glyphs),''.join(m.glyphs),len(m.pages),'recognized')]
    except Exception as e:return [FontInfo(b,l,None,None,None,'unknown',str(e))]
