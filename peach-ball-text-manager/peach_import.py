"""Read-only import of Peach Ball differential ZIPs and complete resources.
Preserve legacy embedded DDS patches without re-encoding. No archive extraction.
"""
from __future__ import annotations
import copy, io, json, os, re, stat, struct, zipfile
from pathlib import Path
from peach_core import safe_rel, require, sha, read, LIMIT, BLOCKED, SCHEMA
from delta_codec import apply
TOTAL=2*1024**3
PASSIVE={'.cat','.tzp','.lds','.bin','.mib','.mft','.gxt','.dds','.png','.tga','.bmp','.jpg','.jpeg','.dat','.ttb','.csv','.xml','.json','.txt','.wav','.ogg','.adx','.acb','.awb','.cpk','.mp4','.usm','.spt'}

def font_resource(rel):
    return bool(re.fullmatch(r'(?:font)?binary(?:_win)?_\d+[a-z]?\.bin|fontimage(?:_win)?_\d+[a-z]?\.lds',Path(rel).name,re.I))

def data_resource(rel):
    p=Path(safe_rel(rel));return len(p.parts)>1 and p.parts[0].casefold()=='gamedata' and not any(x.casefold() in ('modload','.git') for x in p.parts[1:]) and p.suffix.casefold() in PASSIVE and p.suffix.casefold() not in BLOCKED

def clone(ws):
    out=copy.copy(ws);out.edits=ws.edits.copy();out.staged=ws.staged.copy();out.texture_groups=ws.texture_groups.copy();out.skipped=[];out.font_import_notes=[];return out

def commit(ws,temp):
    ws.edits=temp.edits;ws.staged=temp.staged;ws.texture_groups=temp.texture_groups;ws.skipped=temp.skipped;ws.font_import_notes=temp.font_import_notes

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
    return [ws.layout.path('GameData/Localize/EN/'+d+'/'+name) for d in ('system/font','Binary/Font')]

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
    paths=[];is_en_font=font_resource(name) and any(safe_rel(c).casefold().startswith('gamedata/localize/en/') for c in a.get('target_candidates',[]))
    for candidate in a.get('target_candidates',[]):
        require(data_resource(candidate),'Unsupported mod resource: '+candidate)
        p=ws.layout.path(candidate);require(p.name.casefold()==name.casefold(),'Target name mismatch: '+candidate);paths.append(p)
    if is_en_font:
        # Prefer the manifest path when it exists, otherwise use a known EN alias.
        # Never substitute a JP font or silently select a different existing resource.
        paths=list(dict.fromkeys(paths+en_font_paths(ws,name)))
    for p in paths:
        if p.is_file():
            result=matched(p);require(result is not None,mismatch(ws.layout.logical(p),read(p),a));return result
    require(a.get('resolve_by_hash') or legacy_font,'Original missing: '+name)
    matches=[]
    for p in ws.layout.files():
        if p.name.casefold()!=name.casefold():continue
        rel=ws.layout.logical(p)
        if (legacy_font or is_en_font) and not rel.casefold().startswith('gamedata/localize/en/'):continue
        if not data_resource(rel):continue
        if any(v['source_size']==p.stat().st_size for v in variants):
            result=matched(p)
            if result:matches.append(result)
    require(len(matches)==1,'Original not uniquely identified: '+name);return matches[0]

def import_asset(ws,z,idx,a,seen,legacy_font=False):
    validate_asset(a);rel,src,v=resolve_asset(ws,a,legacy_font);key=rel.casefold();require(key not in seen,'Duplicate mod target: '+rel);seen.add(key)
    dst=asset_result(z,idx,a,src,rel);require(dst is not None,mismatch(rel,src,a));ws.stage(rel,dst,a.get('component','recursos'))
    return rel,len(dst)

def import_legacy_pair(ws,z,idx,f,seen):
    from peach_font_compat import parse,merge
    i=f['index'];require(type(i) is int and 0<=i<=5,'Invalid legacy font pair')
    a,b=f['binary'],f['image'];bn=f'FontBinary_Win_{i:02d}.bin';ln=f'FontImage_Win_{i:02d}.lds'
    for d,name in ((a,bn),(b,ln)):
        validate_asset(d);require(d['target_name'].casefold()==name.casefold(),'Invalid font target')
        require(all(safe_rel(c).casefold() in {('GameData/Localize/EN/'+folder+'/'+name).casefold() for folder in ('system/font','Binary/Font')} for c in d.get('target_candidates',[])),'Invalid EN font path')
    # Resolve the pair together. Real Steam path first, recovered layout second.
    pair=next(((bp,lp) for bp,lp in zip(en_font_paths(ws,bn),en_font_paths(ws,ln)) if bp.is_file() and lp.is_file()),None)
    require(pair is not None,'Missing complete EN font pair: '+bn+' / '+ln)
    bp,lp=pair;br,lr=ws.layout.logical(bp),ws.layout.logical(lp);ob,ol=read(bp),read(lp)
    require(not ({br.casefold(),lr.casefold()}&seen),'Duplicate mod font pair: '+br)
    nb=asset_result(z,idx,a,ob,br);nl=asset_result(z,idx,b,ol,lr)
    if nb is None or nl is None:
        require(all(f.get(k) for k in ('donor_binary','donor_image','donor_binary_sha256','donor_image_sha256')),mismatch(br if nb is None else lr,ob if nb is None else ol,a if nb is None else b)+'\nNo verified donor pair / Sem par doador verificado.')
        db=entry(z,idx,f['donor_binary']);dl=entry(z,idx,f['donor_image']);require(digest(db,f['donor_binary_sha256']) and digest(dl,f['donor_image_sha256']),'Donor font hash mismatch: '+bn)
        nb,nl,added=merge(ob,ol,db,dl);ws.font_import_notes.append(f'{br}: adaptive / adaptativo, +{added} glyphs / glifos')
    parse(nb,nl);ws.stage(br,nb,'glifos');ws.stage(lr,nl,'glifos');seen.update((br.casefold(),lr.casefold()));return len(nb)+len(nl)

def geom(t):
    block={'DXT1':8,'DXT5':16}.get(t['format']);w,h,m=t['width'],t['height'],t['mips'];require(block and 1<=w<=16384 and 1<=h<=16384 and 1<=m<=15,'Unsupported DDS geometry')
    n=0
    for i in range(m):
        n+=((w+3)//4)*((h+3)//4);require(not(i+1<m and w==h==1),'Too many DDS mips');w=max(1,w//2);h=max(1,h//2)
    require(n*block+128==t['length']<=LIMIT,'Invalid DDS size');return n,block

def validate_group(group,payload):
    rel=safe_rel(group['target']);require(data_resource(rel) and Path(rel).suffix.casefold()=='.cat' and 0<group['source_size']<=LIMIT and hash_ok(group['source_sha256']),'Invalid texture CAT: '+rel)
    require(0<len(group['replacements'])<=10000,'Invalid DDS count');end=0
    for t in sorted(group['replacements'],key=lambda t:t['offset']):
        n,b=geom(t);o=t['offset'];require(o>=end and o+t['length']<=group['source_size'] and hash_ok(t['source_sha256']),'Overlapping/out-of-range DDS: '+rel);end=o+t['length']
        name=safe_rel(t['data']);require(name.startswith('TEXTURES/'),'Invalid texture payload path');data=payload[name]
        require(len(data)==(n+7)//8+n*b and digest(data,t['data_sha256']),'Invalid DDS payload: '+name)
    return rel

def reconstruct_group(ws,group,payload):
    # Same masked-block format as the legacy Peach Ball ModLoad. Allow rebasing only
    # when every embedded source DDS matches exactly; never apply a partial group.
    rel=group['target'];p=ws.layout.path(rel);src=read(p);require(len(src)==group['source_size'],'Texture CAT size mismatch: '+rel);out=bytearray(src)
    for t in group['replacements']:
        n,b=geom(t);o=t['offset'];old=src[o:o+t['length']];require(digest(old,t['source_sha256']),'Original DDS hash mismatch: '+rel+' @'+str(o))
        u=lambda i:struct.unpack_from('<I',old,i)[0]
        require(old[:4]==b'DDS ' and u(4)==124 and u(76)==32 and old[84:88].decode('ascii')==t['format'] and u(12)==t['height'] and u(16)==t['width'] and (u(28) or 1)==t['mips'] and not u(112)&0x20fe00 and u(24)<=1,'Original DDS header mismatch: '+rel)
        data=payload[t['data']];mask=(n+7)//8
        # Merge consecutive edited blocks rather than copying each pixel block separately.
        i=0
        while i<n:
            if not data[i//8]&(1<<(i%8)):i+=1;continue
            j=i+1
            while j<n and data[j//8]&(1<<(j%8)):j+=1
            out[o+128+i*b:o+128+j*b]=data[mask+i*b:mask+j*b];i=j
    return ws.layout.logical(p),src,bytes(out)

def texture_status(ws):
    pending=[]
    for rel,(group,payload) in ws.texture_groups.items():
        try:
            reconstruct_group(ws,group,payload)
        except (OSError,ValueError,struct.error,UnicodeError) as e:pending.append((rel,str(e)))
    return pending

def validate_fonts(ws):
    from font_inventory import scan_fonts
    fonts=scan_fonts(ws,ws.layout.base);recognized={x for i in fonts if i.status=='recognized' for x in (i.bin_rel,i.lds_rel)}
    for rel in ws.staged:
        if font_resource(rel):require(rel in recognized,'Imported font pair incompatible: '+rel)
    return fonts

def summary(ws):
    return {'texts':len(ws.edits),'font_files':sum(font_resource(r) for r in ws.staged),'other_files':sum(not font_resource(r) for r in ws.staged),'texture_groups':len(ws.texture_groups),'textures':sum(len(g['replacements']) for g,p in ws.texture_groups.values()),'pending':texture_status(ws),'ignored':list(ws.skipped),'font_notes':list(getattr(ws,'font_import_notes',[]))}

def import_zip(ws,path):
    temp=clone(ws)
    with zipfile.ZipFile(path) as z:
        _import_zip(temp,z,0)
    validate_fonts(temp);result=summary(temp);commit(ws,temp);return result

def _import_zip(ws,z,depth):
    idx=index_zip(z);seen=set();matched=0;total=0
    # Release ZIPs often contain a single inner ModLoad ZIP in modload/.
    if 'modload.json' not in idx:
        roots=[i for k,i in idx.items() if 'gamedata' in k.split('/')[:-1]]
        nested=[i for k,i in idx.items() if k.endswith('.zip')]
        if not roots and nested:
            require(depth==0 and len(nested)==1,'Select one inner ModLoad ZIP; multiple/nested mods are ambiguous')
            with zipfile.ZipFile(io.BytesIO(z.read(nested[0]))) as inner:_import_zip(ws,inner,depth+1)
            return
    if 'modload.json' in idx:
        m=json.loads(z.read(idx['modload.json']));require(m['schema']==SCHEMA and m['game']==ws.layout.game,'Incompatible mod game/schema')
        require(len(m['assets'])<=10000 and len(m.get('font_pairs',[]))<=6 and len(m.get('texture_groups',[]))<=1000,'Too many mod assets')
        for a in m['assets']:
            if not a.get('enabled_by_default',True):ws.skipped.append('Disabled: '+a['target_name']);continue
            rel,n=import_asset(ws,z,idx,a,seen);total+=n;matched+=1;require(total<=TOTAL,'Mod exceeds resource limit')
        for f in m.get('font_pairs',[]):
            total+=import_legacy_pair(ws,z,idx,f,seen);matched+=2;require(total<=TOTAL,'Mod exceeds resource limit')
        for g in m.get('texture_groups',[]):
            payload={t['data']:entry(z,idx,t['data']) for t in g['replacements']};rel=validate_group(g,payload);key=rel.casefold();require(key not in seen and not any(r.casefold()==key for r in ws.resources),'Duplicate or text CAT texture group: '+rel);seen.add(key)
            ws.texture_groups={r:v for r,v in ws.texture_groups.items() if r.casefold()!=key};ws.staged={r:v for r,v in ws.staged.items() if r.casefold()!=key};ws.texture_groups[rel]=(copy.deepcopy(g),payload);matched+=1;total+=g['source_size'];require(total<=TOTAL,'Mod exceeds resource limit')
    else:
        for k,i in idx.items():
            parts=safe_rel(i.filename).split('/');roots=[j for j,x in enumerate(parts) if x.casefold()=='gamedata']
            if not roots:continue
            rel='/'.join(parts[roots[0]:]);require(data_resource(rel),'Unsupported game resource: '+rel);p=ws.layout.path(rel);require(p.is_file(),'Original missing: '+rel);rel=ws.layout.logical(p)
            require(rel.casefold() not in seen,'Duplicate resource target: '+rel);seen.add(rel.casefold());ws.stage(rel,z.read(i));matched+=1
    require(matched,'No supported resources in ZIP')

def import_paths(ws,folder=None,files=None):
    temp=clone(ws);seen=set();matched=0;total=0
    if folder is not None:
        base=Path(folder).resolve();require(base.is_dir() and not base.is_relative_to(ws.layout.base),'Select an independent exported folder, not the original GameData / Selecione uma pasta exportada independente')
        # Permit the independent output folder created beside GameData, even inside
        # the game root. Reject reading the original installation as an import.
        if base.is_relative_to(ws.layout.root):
            parts=base.relative_to(ws.layout.root).parts
            require(parts and parts[0].casefold() not in ('gamedata','modload') and not base.is_relative_to(ws.layout.base),'Select an independent exported folder, not the original game or cache / Selecione uma pasta exportada independente')
        if base.name.casefold()=='gamedata':root=base
        else:
            choices=[p for p in base.iterdir() if p.is_dir() and p.name.casefold()=='gamedata'];require(len(choices)==1,'Choose a folder containing GameData, or GameData itself');root=choices[0]
        require(not root.is_symlink() and not getattr(root.lstat(),'st_file_attributes',0)&1024,'Linked folders are not supported')
        entries=[]
        for d,dirs,names in os.walk(root,followlinks=False):
            for name in dirs:
                p=Path(d)/name;require(not p.is_symlink() and not getattr(p.lstat(),'st_file_attributes',0)&1024,'Linked folder rejected: '+str(p))
            for name in names:
                p=Path(d)/name;entries.append(('GameData/'+p.relative_to(root).as_posix(),p))
    else:
        entries=[];byname={}
        for p in ws.layout.files():byname.setdefault(p.name.casefold(),[]).append(p)
        for path in files or []:
            p=Path(path);parts=p.parts;roots=[j for j,x in enumerate(parts) if x.casefold()=='gamedata'];rel='/'.join(parts[roots[-1]:]) if roots else None
            if rel is None:
                candidates=byname.get(p.name.casefold(),[]);require(len(candidates)==1,'Ambiguous original for '+p.name+'; import a folder with GameData paths');rel=ws.layout.logical(candidates[0])
            entries.append((rel,p))
    require(0<len(entries)<=20000,'No files to import or too many files')
    for rel,p in entries:
        require(data_resource(rel),'Unsupported game resource: '+rel);require(not p.is_symlink() and not getattr(p.lstat(),'st_file_attributes',0)&1024,'Linked file rejected: '+str(p));target=ws.layout.path(rel);require(target.is_file(),'Original missing: '+rel);rel=ws.layout.logical(target)
        require(rel.casefold() not in seen,'Duplicate resource: '+rel);seen.add(rel.casefold());data=read(p);total+=len(data);require(total<=TOTAL,'Import exceeds resource limit');temp.stage(rel,data);matched+=1
    validate_fonts(temp);result=summary(temp);commit(ws,temp);return result
