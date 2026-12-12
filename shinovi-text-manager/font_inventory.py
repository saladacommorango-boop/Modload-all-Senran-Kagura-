from dataclasses import dataclass
from pathlib import Path
import io,struct
from PIL import Image
import numpy as np
from sv_core import read,require,sha
@dataclass(frozen=True)
class FontInfo:
    bin_rel:str;lds_rel:str;size_rel:str;count:int|None;chars:str|None;pages:int|None;status:str;detail:str=''
    @property
    def paths(self):return (self.bin_rel,self.lds_rel,self.size_rel)
    def coverage(self,chars):return ''.join(c for c in dict.fromkeys(chars) if c not in set(self.chars or ''))
def current(ws,rel):
    b=read(ws.layout.path(rel))
    if rel in ws.staged:
        h,t,_=ws.staged[rel];require(sha(b)==h,'Original font changed');return t
    return b
def parse(f,a,m):
    require(len(f)>=16 and (len(f)-16)%4==0,'Filter format');n=struct.unpack_from('<I',f)[0];require(n==(len(f)-16)//4 and not any(f[4:16]) and n%256==0,'Filter header')
    pairs=list(struct.iter_unpack('<HH',f[16:]));require(all(y==i for i,(x,y) in enumerate(pairs)),'Unexpected filter indexing')
    start,pages,total=struct.unpack_from('<3I',a);require(pages==n//256 and start==12+4*pages and total==len(a),'GXT header mismatch')
    # GXT has one length per DDS page, table starts at byte 12, DDS begins at start.
    start=struct.unpack_from('<I',a)[0];require(start==12+4*pages,'GXT offsets');offsets=struct.unpack_from('<%dI'%pages,a,12);require(list(offsets)==[i*1048704 for i in range(pages)] and start+pages*1048704==len(a),'DDS page offsets');lengths=[1048704]*pages;offs=[];pos=start
    for z in lengths:
        require(a[pos:pos+4]==b'DDS ' and struct.unpack_from('<II',a,pos+12)==(1024,1024) and a[pos+84:pos+88]==b'DXT5','Only native 1024 DXT5 atlas supported');offs.append(pos);pos+=z
    require(len(m)>=16 and (len(m)-16)%6==0 and struct.unpack_from('<I',m)[0]==(len(m)-16)//6 and not any(m[4:16]),'Metric table format')
    metrics={x:(y,z) for x,y,z in struct.iter_unpack('<HHH',m[16:])};require(len(metrics)==(len(m)-16)//6,'Duplicate metrics');return pairs,offs,metrics

def is_target_font(ws,p):return p.parent.name.casefold()=='en' and p.parent.parent.name.casefold()=='font_unicode2' and p.name.casefold() in ('font_filter_data.bin','font_size_data.bin','font_unicode_01.gxt')
def scan_fonts(ws,folder=None):
    b='font_unicode2/en/font_filter_data.bin';l='font_unicode2/en/font_unicode_01.gxt';s='font_unicode2/en/font_size_data.bin'
    try:
        b,l,s=[ws.layout.logical(ws.layout.path(x)) for x in (b,l,s)];pairs,offs,metrics=parse(current(ws,b),current(ws,l),current(ws,s));mapping={x for x,y in pairs if x};return [FontInfo(b,l,s,len(mapping),''.join(chr(x) for x in sorted(mapping&set(metrics))),len(offs),'recognized',f'{len(mapping)} mapped characters; {len(metrics)} metrics')]
    except Exception as e:return [FontInfo(b,l,s,None,None,None,'missing',str(e))]
