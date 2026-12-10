"""Optional local use of the previously distributed V002 laboratory ZIPs.
No archives or fonts are bundled. No writes or extraction of ZIP paths.
Only reconstruct matching original resources, verify hashes, crop requested glyphs.
"""
from pathlib import Path, PurePosixPath
from io import BytesIO
import zipfile,json,struct
from peach_core import LIMIT,require,sha,SCHEMA
from delta_codec import apply,MAG
from peach_codecs import font_map as fm
from peach_glyph_catalog import groups

MAX_PACK=160*1024**2
ROOT=Path(__file__).resolve().parent

class LabLibrary:
    def __init__(self,roots=None):
        self.locations={};self.errors=[];self.groups={g['pack']:set(g['characters']) for g in groups()}
        # User may put archives beside the program or in GLYPH_LAB.
        for root in (roots if roots is not None else [ROOT,ROOT/'GLYPH_LAB',ROOT.parent]):
            root=Path(root)
            if not root.is_dir():continue
            for p in sorted(root.glob('PEACH_BALL_GLIFOS_V002_0[1-4]_*.zip')):
                try:
                    with zipfile.ZipFile(p) as z:
                        for info in z.infolist():
                            parts=PurePosixPath(info.filename).parts
                            if len(parts)==2 and parts[0] in self.groups and parts[1]=='01_FONTES.zip' and info.file_size<=MAX_PACK:
                                self.locations.setdefault(parts[0],(p,info.filename))
                except (OSError,zipfile.BadZipFile):self.errors.append(p.name)
            for name in self.groups:
                p=root/name/'01_FONTES.zip'
                if p.is_file() and p.stat().st_size<=MAX_PACK:self.locations.setdefault(name,(p,None))
    def _open(self,loc):
        p,member=loc
        if member is None:return zipfile.ZipFile(p)
        with zipfile.ZipFile(p) as z:
            info=z.getinfo(member);require(info.file_size<=MAX_PACK,'Oversized laboratory ZIP')
            return zipfile.ZipFile(BytesIO(z.read(info)))
    @staticmethod
    def _resource(z,assets,rel,old):
        a=next((a for a in assets if a.get('target_candidates')==[rel]),None)
        require(a is not None,'Laboratory resource missing: '+rel)
        require(a.get('type')=='whole-file-delta' and a.get('source_size')==len(old) and a.get('source_sha256')==sha(old),'Laboratory source differs from this game version')
        require(isinstance(a.get('target_size'),int) and 0<a['target_size']<=LIMIT,'Invalid laboratory resource size')
        info=z.getinfo(a['patch']);require(info.file_size<=LIMIT,'Laboratory patch too large')
        patch=z.read(info);require(len(patch)>=13 and patch[:4]==MAG and sha(patch)==a.get('patch_sha256') and struct.unpack_from('<Q',patch,5)[0]==a['target_size'],'Laboratory patch verification failed')
        new=apply(old,patch);require(sha(new)==a.get('target_sha256'),'Laboratory output verification failed');return new
    def tiles(self,f,chars):
        remaining=set(chars);out={};expected=f.crop('A').size
        candidates=set(self.locations)
        while remaining and candidates:
            group=max(sorted(candidates),key=lambda g:len(self.groups[g]&remaining));candidates.remove(group)
            wanted=self.groups[group]&remaining
            if not wanted:break
            try:
                with self._open(self.locations[group]) as z:
                    require(z.getinfo('modload.json').file_size<1024**2,'Oversized manifest')
                    m=json.loads(z.read('modload.json'));require(m.get('schema')==SCHEMA and m.get('game')==f.ws.layout.game,'Wrong laboratory manifest')
                    assets=m['assets'];b=self._resource(z,assets,f.bin_rel,f.b);l=self._resource(z,assets,f.lds_rel,f.l)
                    (n,w,h),rr=fm.parse_map(b);pages=fm.parse_lds(l);require(n==len(pages) and (w,h)==(f.w,f.h),'Laboratory pair incompatible')
                    lookup={fm.char(r[1]):r for r in rr};images={}
                    for c in sorted(wanted):
                        r=lookup.get(c)
                        if r is None:continue
                        if r[0] not in images:images[r[0]]=fm.decode(pages[r[0]])
                        im=images[r[0]];tile=im.crop(fm.coords(r,im.size));bb=tile.getchannel('A').getbbox()
                        if tile.size==expected and bb and bb[0]>0 and bb[1]>0 and bb[2]<expected[0] and bb[3]<expected[1]:out[c]=tile;remaining.discard(c)
                    del images,pages,l,b,rr,lookup
            except (ValueError,OSError,KeyError,TypeError,IndexError,struct.error,zipfile.BadZipFile) as e:
                self.errors.append(group+': '+str(e))
        return out
