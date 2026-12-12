"""Read-only import of Shinovi Versus differential ZIPs and complete resources.
Preserve legacy embedded DDS patches without re-encoding. No archive extraction.
"""
from __future__ import annotations
import copy, io, json, os, re, stat, struct, zipfile
from pathlib import Path
from sv_core import safe_rel, require, sha, read, LIMIT, BLOCKED, SCHEMA
from delta_codec import apply
TOTAL=2*1024**3
PASSIVE={'.cat','.tzp','.lds','.bin','.mib','.mft','.gxt','.dds','.png','.tga','.bmp','.jpg','.jpeg','.dat','.ttb','.csv','.xml','.json','.txt','.wav','.ogg','.adx','.acb','.awb','.cpk','.mp4','.usm','.spt'}

def font_resource(rel):
    return bool(re.fullmatch('(?:font_unicode_01\\.gxt|font_filter_data\\.bin|font_size_data\\.bin)',Path(rel).name,re.I))
def data_resource(rel):
    p=Path(safe_rel(rel));return len(p.parts)>1 and p.parts[0].casefold() in ('text','script','font_unicode2','font_unicode','font','2d','sfx') and not any(x.casefold() in ('modload','.git') for x in p.parts[1:]) and p.suffix.casefold() in PASSIVE and p.suffix.casefold() not in BLOCKED

def clone(ws):
    out=copy.copy(ws);out.edits=ws.edits.copy();out.staged=ws.staged.copy();out.texture_groups=ws.texture_groups.copy();out.extras=ws.extras.copy();out.skipped=[];out.font_import_notes=[];return out

def commit(ws,temp):
    ws.edits=temp.edits;ws.staged=temp.staged;ws.texture_groups=temp.texture_groups;ws.extras=temp.extras;ws.skipped=temp.skipped;ws.font_import_notes=temp.font_import_notes

def index_zip(z):
    idx={};total=0
    require(len(z.infolist())<=20000,'Too many ZIP entries')
    for i in z.infolist():
        if i.is_dir():continue
        n=safe_rel(i.filename);k=n.casefold();total+=i.file_size
        require(k not in idx and 0<=i.file_size<=LIMIT and total<=TOTAL and not stat.S_ISLNK(i.external_attr>>16) and not i.flag_bits&1,'Unsafe ZIP entry: '+n);idx[k]=i
    return idx

def entry(z,idx,name):
    n=safe_rel(name).casefold();require(n in idx,'Missing ZIP entry: '+name);return z.read(idx[n])

def hash_ok(v):return isinstance(v,str) and re.fullmatch(r'[0-9a-fA-F]{64}',v) is not None

def digest(b,h):return hash_ok(h) and sha(b)==h.lower()

def variants_for(a):
    variants=[a]+a.get('alternate_bases',[]);require(len(variants)<=32,'Too many alternate bases')
    for v in variants:require(hash_ok(v.get('source_sha256')) and 0<=v['source_size']<=LIMIT,'Invalid base descriptor')
    return variants

def validate_asset(a):
    require(a['type']=='whole-file-delta' and 0<=a['target_size']<=LIMIT and hash_ok(a.get('target_sha256')),'Unsupported asset');variants_for(a)

def asset_result(z,idx,a,src,rel):
    # A previously installed exact target is already the requested resource.
    validate_asset(a)
    if len(src)==a['target_size'] and digest(src,a['target_sha256']):return src
    v=next((v for v in variants_for(a) if v['source_size']==len(src) and digest(src,v['source_sha256'])),None)
    if v is None:return None
    patch=entry(z,idx,v['patch']);require(digest(patch,v['patch_sha256']),'Patch hash mismatch: '+rel)
    require(len(patch)>=13 and struct.unpack_from('<Q',patch,5)[0]==a['target_size'],'Invalid target length: '+rel)
    dst=apply(src,patch);require(len(dst)==a['target_size'] and digest(dst,a['target_sha256']),'Target hash mismatch: '+rel);return dst

def en_font_paths(ws,name):
    require(font_resource(name),'Invalid EN font filename')
    return [p for p in ws.layout.files() if p.name.casefold()==name.casefold() and is_target_font(ws,p)]

def is_target_font(ws,p):
    from font_inventory import is_target_font as match
    return match(ws,p)

def mismatch(rel,src,a):
    return ('Original hash mismatch / Hash do original diferente: '+rel+'\n'
            +'Encontrado / Found: '+sha(src)+' ('+str(len(src))+' bytes)\n'
            +'Esperado / Expected: '+a['source_sha256']+' ('+str(a['source_size'])+' bytes)\n'
            +'Use os arquivos originais correspondentes ou uma base compativel. / Use matching original files or a compatible base.')

def resolve_asset(ws,a,legacy_font=False):
    variants=variants_for(a);name=safe_rel(a['target_name']);require('/' not in name,'Invalid target filename')
    def matched(p):
        if not p.is_file():return None
        src=read(p);found=[v for v in variants if v['source_size']==len(src) and digest(src,v['source_sha256'])]
        if found:return ws.layout.logical(p),src,found[0]
        if font_resource(name) and len(src)==a['target_size'] and digest(src,a['target_sha256']):return ws.layout.logical(p),src,None
        return None
    paths=[];is_en_font=font_resource(name)
    for candidate in a.get('target_candidates',[]):
        require(data_resource(candidate),'Unsupported mod resource: '+candidate)
        p=ws.layout.path(candidate);require(p.name.casefold()==name.casefold(),'Target name mismatch: '+candidate);paths.append(p)
    if is_en_font:
        # Prefer the manifest path when it exists, otherwise use a known EN alias.
        # Never substitute a JP font or silently select a different existing resource.
        paths=list(dict.fromkeys(paths+en_font_paths(ws,name)))
    for p in paths:
        if p.is_file():
            result=matched(p)
            if result:return result
    existing=[p for p in paths if p.is_file()]
    if existing:require(False,mismatch(ws.layout.logical(existing[0]),read(existing[0]),a))
    require(a.get('resolve_by_hash') or legacy_font,'Original missing: '+name)
    matches=[]
    for p in ws.layout.files():
        if p.name.casefold()!=name.casefold():continue
        rel=ws.layout.logical(p)
        if is_en_font and p not in en_font_paths(ws,name):continue
        if not data_resource(rel):continue
        if any(v['source_size']==p.stat().st_size for v in variants):
            result=matched(p)
            if result:matches.append(result)
    require(len(matches)==1,'Original not uniquely identified: '+name);return matches[0]

def import_asset(ws,z,idx,a,seen,legacy_font=False):
    validate_asset(a);rel,src,v=resolve_asset(ws,a,legacy_font);key=rel.casefold();require(key not in seen,'Duplicate mod target: '+rel);seen.add(key)
    dst=asset_result(z,idx,a,src,rel);require(dst is not None,mismatch(rel,src,a));ws.stage(rel,dst,a.get('component','recursos'))
    return rel,len(dst)

def reconstruct_group(*a,**k):raise ValueError('Embedded texture deltas not supported in this version')
def validate_group(*a,**k):raise ValueError('Embedded texture deltas not supported in this version')
def texture_status(ws):return []
def validate_fonts(ws):
    from font_inventory import scan_fonts
    items=scan_fonts(ws);recognized={p for i in items if i.status=='recognized' for p in getattr(i,'paths',(i.bin_rel,i.lds_rel))}
    for rel in ws.staged:
        if font_resource(rel):require(rel in recognized,'Imported font resources incompatible: '+rel)
    return items

def summary(ws):return {'texts':len(ws.edits),'font_files':sum(font_resource(r) for r in ws.staged),'other_files':sum(not font_resource(r) for r in ws.staged),'texture_groups':0,'textures':0,'pending':[],'ignored':list(ws.skipped),'font_notes':[]}

def match_path(ws,name):
    parts=safe_rel(name).split('/');options=[]
    # Accept wrappers only when the complete relative path uniquely matches an original.
    for i in range(len(parts)):
        rel='/'.join(parts[i:]);candidates=[rel]+(['GameData/'+rel] if ws.layout.prefix=='GameData' and not rel.casefold().startswith('gamedata/') else [])
        for candidate in candidates:
            if not data_resource(candidate):continue
            try:p=ws.layout.path(candidate)
            except ValueError:continue
            if p.is_file():options.append(ws.layout.logical(p))
    options=list(dict.fromkeys(options));return options[0] if len(options)==1 else None

def _import_zip(ws,z,depth=0):
    idx=index_zip(z);seen=set();matched=0
    if 'modload.json' in idx:
        m=json.loads(z.read(idx['modload.json']));require(m['schema']==SCHEMA and m['game']==ws.layout.game,'Incompatible mod game/schema')
        require(not m.get('texture_groups') and not m.get('font_pairs'),'Unsupported manifest')
        for a in m['assets']:
            if not a.get('enabled_by_default',True):ws.skipped.append(str(a.get('target_name')));continue
            import_asset(ws,z,idx,a,seen);matched+=1
    else:
        for k,i in idx.items():
            rel=match_path(ws,i.filename)
            if not rel:continue
            require(rel not in seen,'Duplicate target');seen.add(rel);ws.stage(rel,z.read(i));matched+=1
        if not matched and depth==0:
            nested=[i for k,i in idx.items() if k.endswith('.zip')]
            require(len(nested)==1,'Select one compatible mod ZIP')
            with zipfile.ZipFile(io.BytesIO(z.read(nested[0]))) as inner:_import_zip(ws,inner,1)
            return
    require(matched,'No compatible resources in ZIP')
def import_zip(ws,path):
    temp=clone(ws)
    with zipfile.ZipFile(path) as z:_import_zip(temp,z)
    validate_fonts(temp);commit(ws,temp);return summary(ws)
def import_paths(ws,folder=None,files=None):
    temp=clone(ws);seen=set();paths=list(Path(folder).rglob('*')) if folder else [Path(p) for p in files or []]
    for p in paths:
        if not p.is_file() or p.is_symlink():continue
        rel=match_path(temp,p.relative_to(folder).as_posix() if folder else p.name)
        if not rel and not folder:
            options=[q for q in temp.layout.files() if q.name.casefold()==p.name.casefold() and data_resource(temp.layout.logical(q))]
            if len(options)==1:rel=temp.layout.logical(options[0])
        if not rel:continue
        require(rel not in seen,'Duplicate target');seen.add(rel);temp.stage(rel,read(p))
    require(seen,'No compatible original paths');validate_fonts(temp);commit(ws,temp);return summary(ws)
