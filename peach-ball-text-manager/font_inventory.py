"""Read-only discovery of original resources and per-font Unicode coverage.
Never infer supported characters from arbitrary byte sequences or atlas pictures.
"""
from __future__ import annotations
import os, re, csv, struct
from pathlib import Path
from dataclasses import dataclass
from peach_core import require, read, LIMIT
from peach_codecs import font_map as fm

PT='\u00e1\u00e0\u00e2\u00e3\u00e9\u00ea\u00ed\u00f3\u00f4\u00f5\u00fa\u00fc\u00e7\u00c1\u00c0\u00c2\u00c3\u00c9\u00ca\u00cd\u00d3\u00d4\u00d5\u00da\u00dc\u00c7'
RU=''.join(chr(i) for i in range(0x410,0x450))+'\u0401\u0451'
FONT_RE=re.compile(r'(?:font)?binary(_win)?_(\d+[a-z]?)\.bin',re.I)

def resource_files(layout,folder,suffixes=None):
    p=Path(folder).resolve();base=layout.base.resolve()
    if p==layout.root.resolve():p=base
    require(p.is_dir() and p.is_relative_to(base),'Choose a folder inside the original game resources')
    if p!=base:layout.path(layout.logical(p))
    for root,dirs,names in os.walk(p,followlinks=False):
        dirs[:]=sorted(d for d in dirs if d.casefold() not in ('modload','.git') and not (Path(root)/d).is_symlink() and not getattr((Path(root)/d).lstat(),'st_file_attributes',0)&1024)
        for name in sorted(names):
            f=Path(root)/name
            if suffixes is not None and f.suffix.casefold() not in suffixes:continue
            if f.is_symlink() or getattr(f.lstat(),'st_file_attributes',0)&1024:continue
            yield layout.logical(f)


@dataclass(frozen=True)
class FontInfo:
    bin_rel:str;lds_rel:str;count:int|None;chars:str|None;pages:int|None;status:str;detail:str=''
    def coverage(self,chars):
        if self.chars is None:return None
        available=set(self.chars)
        return ''.join(c for c in dict.fromkeys(chars) if c not in available)

def inspect_font(ws,rel):
    from font_media import find_font_pair,current
    try:b,l=find_font_pair(ws,ws.layout.path(rel))
    except (ValueError,OSError) as e:return FontInfo(rel,'',None,None,None,'missing-pair',str(e))
    try:
        raw=current(ws,b)
        (n,w,h),records=fm.parse_map(raw)
        require(1<=w<=1024 and 1<=h<=1024,'Unknown font geometry')
        chars=''.join(fm.char(r[1]) for r in records)
        require(len(set(chars))==len(chars) and all(len(c)==1 for c in chars),'Invalid Unicode font map')
        groups=[[r for r in records if r[0]==i] for i in range(n)]
        require(fm.pack_map(w,h,groups)==raw,'Noncanonical font map')
    except (ValueError,OSError,struct.error,OverflowError,IndexError) as e:return FontInfo(b,l,None,None,None,'unknown',str(e))
    try:
        lds=current(ws,l);pages=fm.parse_lds(lds);require(len(pages)==n and fm.pack_lds(pages)==lds,'Unrecognized atlas structure')
        return FontInfo(b,l,len(chars),chars,n,'recognized')
    except (ValueError,OSError,struct.error,OverflowError,IndexError) as e:return FontInfo(b,l,len(chars),chars,n,'map-only',str(e))

def scan_fonts(ws,folder):
    return [inspect_font(ws,r) for r in resource_files(ws.layout,folder,{'.bin'}) if FONT_RE.fullmatch(Path(r).name)]

def font_report(ws,items,path,extra=''):
    path=ws.safe_output(path)
    from peach_core import atomic
    def writer(p):
        with p.open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f,delimiter=';');w.writerow(['bin','lds','status','glyph_count','pages','PT-BR_missing','RU_missing','target_missing','characters','detail'])
            for i in items:
                w.writerow([i.bin_rel,i.lds_rel,i.status,'' if i.count is None else i.count,'' if i.pages is None else i.pages,*['UNKNOWN' if i.chars is None else i.coverage(c) for c in (PT,RU,extra)],i.chars or '',i.detail])
    atomic(path,writer)
