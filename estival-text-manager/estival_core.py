"""Estival Versus text and ModLoad workspace. No writes to original resources.
All paths in exports are canonical logical resource paths, not exe-relative paths.
"""
from __future__ import annotations
import csv, hashlib, io, json, os, re, struct, tempfile, zipfile, stat, shutil
from pathlib import Path
from dataclasses import dataclass
from delta_codec import make, apply
from estival_classification import classify

from profile_game import GAME, EXE
EXES = {GAME: EXE}
SCHEMA='senran-modload-recursos-v1'
LIMIT=512*1024**2
BLOCKED={'.exe','.dll','.asi','.bat','.cmd','.ps1','.vbs','.js','.msi','.lnk','.scr','.com','.sys','.py','.pyd'}

def sha(b): return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def safe_rel(s):
    s=str(s).replace('\\','/'); parts=s.split('/')
    require(all(p and p not in ('.','..') and not p.endswith(('.', ' ')) and not re.search(r'[<>:"|?*\x00-\x1f]',p) and not re.fullmatch(r'(CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[1-9]|LPT[1-9])',p.split('.')[0],re.I) for p in parts),'Unsafe path: '+s)
    return '/'.join(parts)
def read(p):
    require(p.is_file() and p.stat().st_size<=LIMIT, 'Missing or oversized resource: '+str(p));return p.read_bytes()
def atomic(path,writer):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(dir=p.parent,prefix='.senran-');os.close(fd)
    try:writer(Path(name));os.replace(name,p)
    finally:Path(name).unlink(missing_ok=True)

class Layout:
    def __init__(self,game,folder):
        require(game == GAME, 'Este gerenciador aceita somente '+GAME)
        self.game=game; self.prefix='GameData'
        p=Path(folder).expanduser().resolve()
        self.root=p.parent if p.name.casefold()=='gamedata' else p
        opts=[x for x in self.root.iterdir() if x.name.casefold()=='gamedata' and x.is_dir() and not x.is_symlink() and not getattr(x.lstat(),'st_file_attributes',0)&1024]
        require(len(opts)==1,'Select the Estival Versus game folder containing GameData');self.base=opts[0].resolve()
        require(any(q.name.casefold()=='text_e.cat' for q in self.files()),'Estival Versus TEXT_E.cat not found')
    def files(self):
        for base,dirs,files in os.walk(self.base,followlinks=False):
            dirs[:]=[d for d in dirs if d.casefold() not in ('modload','.git','backup','backups','cache','mods','_backup','old') and not (Path(base)/d).is_symlink() and not getattr(Path(base,d).lstat(),'st_file_attributes',0)&1024]
            for f in files:
                p=Path(base,f)
                if p.suffix.lower() not in BLOCKED and not p.is_symlink() and not getattr(p.lstat(),'st_file_attributes',0)&1024:yield p
    def logical(self,p):
        p=Path(p).resolve();return safe_rel(self.prefix+'/'+p.relative_to(self.base).as_posix())
    def path(self,rel):
        r=safe_rel(rel);parts=r.split('/');require(len(parts)>1 and parts[0].casefold()==self.prefix.casefold(),'Wrong resource root: '+r)
        require(parts[1].casefold()!='modload' and Path(r).suffix.lower() not in BLOCKED,'Reserved resource: '+r)
        p=self.base
        for part in parts[1:]:
            nxt=p/part
            if not nxt.exists() and p.is_dir():
                candidates=[q for q in p.iterdir() if q.name.casefold()==part.casefold()];require(len(candidates)<=1,'Ambiguous case: '+r)
                if candidates:nxt=candidates[0]
            require(not nxt.is_symlink() and not (nxt.exists() and getattr(nxt.lstat(),'st_file_attributes',0)&1024),'Link rejected: '+r);p=nxt
        require(p.resolve().is_relative_to(self.base),'Outside resource folder');return p
    def resolve(self,a):
        for r in a.get('target_candidates',[]):
            p=self.path(r)
            if p.is_file():
                require(p.stat().st_size==a['source_size'] and sha(read(p))==a['source_sha256'],'Original hash mismatch: '+r);return self.logical(p)
        require(a.get('resolve_by_hash'),'Original missing: '+str(a.get('target_name')))
        matches=[p for p in self.files() if p.name.casefold()==str(a['target_name']).casefold() and p.stat().st_size==a['source_size'] and sha(read(p))==a['source_sha256']]
        require(len(matches)==1,'Original not uniquely identified: '+str(a.get('target_name')));return self.logical(matches[0])

@dataclass(frozen=True)
class Row:
    id:str; group:str; en:str; jp:str; key:object; editable:bool=True; identity:object=None

class Resource:
    def __init__(self,rel,kind,raw,rows,build,decode):
        self.rel=rel;self.kind=kind;self.raw=raw;self.digest=sha(raw);self.rows=rows;self.build=build;self.decode=decode;self.byid={r.id:r for r in rows}
        self.categories={r.id:classify(kind,self.digest,r) for r in rows}
        require(len(self.byid)==len(rows),'Duplicate record IDs')
        require(build({})==raw,'Original roundtrip failed: '+rel)
    def render(self,edits):
        require(set(edits)<=self.byid.keys(),'Unknown record')
        for k,v in edits.items():
            require(self.byid[k].editable and isinstance(v,str) and bool(v.strip()) and '\0' not in v,'Invalid translation: '+k)
            issues=self.validate_text(self.byid[k].en,v);require(not issues,k+': '+'; '.join(issues))
        out=self.build({self.byid[k].key:v for k,v in edits.items() if v!=self.byid[k].en})
        rows=self.decode(out);require(len(rows)==len(self.rows),'Record count changed')
        for a,b in zip(self.rows,rows):require(a.id==b.id and a.identity==b.identity and b.en==edits.get(a.id,a.en),'Record validation failed: '+a.id)
        return out
    def import_binary(self,raw):
        rows=self.decode(raw);require(len(rows)==len(self.rows),'Record count mismatch')
        edits={}
        for a,b in zip(self.rows,rows):
            require(a.id==b.id and a.identity==b.identity,'Record identity mismatch: '+a.id)
            if a.en!=b.en:
                require(a.editable and b.en,'Uneditable entry changed: '+a.id);edits[a.id]=b.en
        # Known Estival translations may pack their strings differently. Validate
        # every native identity and control token, and reconstruct from the original.
        # Never accept arbitrary extra binary modifications as text edits.
        rebuilt=self.render(edits)
        if rebuilt!=raw:
            require(self.kind=='text' and sha(raw) in {'0f589fed53ca7a9e6ee337e6165dc1981ce36d36a5d665a94ae4a57f09641473'},'Unsupported noncanonical CAT: '+self.rel)
        return edits

def load_resources(layout,errors=None):
    from game_text import load_resources as load
    return load(layout,errors)

class Workspace:
    def __init__(self,layout,allow_partial=False):
        self.layout=layout;self.target_language=None;self.text_errors=[];self.resources={r.rel:r for r in load_resources(layout,self.text_errors if allow_partial else None)};self.edits={};self.staged={};self.texture_groups={};self.extras={};self.skipped=[]
    def safe_output(self,path,mod=False,full=False):
        p=Path(path).expanduser().resolve()
        if mod:
            require(p.suffix.casefold()=='.zip','Choose a ModLoad ZIP / Escolha um ZIP ModLoad')
        # Never write into original resources, even via a symlink or a case alias.
        require(not p.is_relative_to(self.layout.base),'Original GameData is protected. Choose the game folder, modload (ZIP only), or another location. / GameData original protegido.')
        if not p.is_relative_to(self.layout.root):return p
        parts=p.relative_to(self.layout.root).parts
        if parts and parts[0].casefold()=='gamedata':
            raise ValueError('Original GameData is protected / GameData original protegido')
        if parts and parts[0].casefold()=='modload':
            require(mod and len(parts)==2,'Use modload only for ModLoad ZIPs, not full files or cache. / Use modload somente para ZIPs ModLoad; arquivos completos devem sair em outra pasta.')
        else:
            require(mod or full,'Choose an output outside the game directory / Escolha uma saida fora da pasta do jogo')
        return p
    def edit(self,rel,k,value):
        row=self.resources[rel].byid[k];require(row.editable and isinstance(value,str) and '\0' not in value,'Invalid or protected record: '+k)
        require(value.strip(),'Empty translation; use restore instead')
        issues=self.resources[rel].validate_text(row.en,value);require(not issues,k+': '+'; '.join(issues))
        if self.resources[rel].kind!='tutorial':value=value.rstrip(' ')
        if value==row.en:self.edits.pop((rel,k),None)
        else:self.edits[rel,k]=value
    def allowed_resource(self,rel):
        from estival_import import data_resource
        return rel in self.resources or data_resource(rel)
    def stage(self,rel,data,category='recursos'):
        from estival_import import font_resource
        p=self.layout.path(rel);original=read(p);rel=self.layout.logical(p)
        require(len(data)<=LIMIT,'Resource too large');require(self.allowed_resource(rel),'Unsupported game resource: '+rel)
        if rel in self.resources:
            edits=self.resources[rel].import_binary(data)
            self.edits={k:v for k,v in self.edits.items() if k[0]!=rel};self.edits.update({(rel,k):v for k,v in edits.items()});return
        self.texture_groups={r:v for r,v in self.texture_groups.items() if r.casefold()!=rel.casefold()}
        if data==original:self.staged.pop(rel,None)
        else:self.staged[rel]=(sha(original),bytes(data),'glifos' if font_resource(rel) else 'texturas' if Path(rel).suffix.lower() in ('.cat','.lds','.mib','.gxt','.dds','.png','.tga','.tzp') else 'recursos')
    def changes(self,include_texture_groups=True):
        for rel,r in self.resources.items():
            edits={k:v for (p,k),v in self.edits.items() if p==rel}
            if edits:
                require(sha(read(self.layout.path(rel)))==sha(r.raw),'Original changed since loading: '+rel)
                yield rel,r.raw,r.render(edits),'textos'
        for rel,(h,b,cat) in self.staged.items():
            original=read(self.layout.path(rel));require(sha(original)==h,'Original changed: '+rel);yield rel,original,b,cat
        if include_texture_groups:
            from estival_import import reconstruct_group
            for group,payload in self.texture_groups.values():
                rel,original,modified=reconstruct_group(self,group,payload);yield rel,original,modified,'texturas'
    def export_mod(self,dest,title,version,zip_profile="balanced",progress=None,allow_pending_textures=False):
        dest=self.safe_output(dest,mod=True)
        require(title.strip() and version.strip(),"Nome e versão são obrigatórios")
        require(zip_profile in ("balanced","small","fast"),"Invalid ZIP profile")
        manifest={}
        def writer(path):
            assets=[];total=0
            with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel={'balanced':6,'small':9,'fast':1}[zip_profile]) as z:
                for rel,src,dst,component in self.changes(include_texture_groups=False):
                    if progress:progress('Preparando '+rel)
                    if src==dst:continue
                    total+=len(dst);require(total<=2*1024**3,'Mod exceeds loader cache limit')
                    if component=='glifos' and rel.lower().endswith('.lds'):
                        from estival_lds_delta import make_lds_delta
                        patch=make_lds_delta(src,dst)
                    else:patch=make(src,dst)
                    require(apply(src,patch)==dst and len(patch)<=LIMIT,'Patch verification failed')
                    name=f'PATCHES/mod_{len(assets):04d}.sdp';z.writestr(name,patch)
                    assets.append(dict(type='whole-file-delta',target_name=Path(rel).name,target_candidates=[rel],source_size=len(src),target_size=len(dst),source_sha256=sha(src),target_sha256=sha(dst),patch=name,patch_sha256=sha(patch),patch_mode=chr(patch[4]),enabled_by_default=True,component=component,resolve_by_hash=True))
                from estival_import import reconstruct_group
                import copy
                counter=0
                for group,payload in self.texture_groups.values():
                    g=copy.deepcopy(group);require(g.get('legacy'),'Unsupported texture format')
                    try:rel,src,dst=reconstruct_group(self,g,payload);g['target']=rel
                    except (OSError,ValueError,struct.error,UnicodeError):
                        if not allow_pending_textures:raise
                    patches=g.pop('replacements');g.pop('legacy',None);g['patches']=patches
                    for t in patches:
                        data=payload[t.pop('data')];name=f'TEXTURES/tex_{counter:06d}.sdp';counter+=1;z.writestr(name,data);t['patch']=name
                    assets.append(g)
                require(assets or self.extras,'No changes to export');manifest.update(schema=SCHEMA,game=self.layout.game,title=title,version=version,translation_version=version,assets=assets)
                for rel,raw in self.extras.items():z.writestr(rel,raw)
                if self.extras:manifest['extras_unhandled']=list(self.extras)
                z.writestr('modload.json',json.dumps(manifest,ensure_ascii=False,indent=2))
        atomic(dest,writer);return manifest
    def export_full(self,dest,progress=None):
        dest=self.safe_output(dest,full=True);require(dest.suffix.casefold()=='.zip','Select a complete-file ZIP / Escolha um ZIP de arquivos completos');count=0
        def writer(path):
            nonlocal count
            with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
                for rel,src,dst,component in self.changes():
                    if src==dst:continue
                    if progress:progress(rel)
                    z.writestr(safe_rel(rel),dst);count+=1
                for rel,raw in self.extras.items():z.writestr(rel,raw);count+=1
                require(count,'No changes to export')
        atomic(dest,writer);return count
    def export_full_folder(self,parent,progress=None):
        # A new directory may be in the installation root or elsewhere.
        # Never merge into the original resource tree or the loader cache.
        base=self.safe_output(parent,full=True);require(base.is_dir(),'Select an existing output folder')
        target=Path(tempfile.mkdtemp(prefix='EstivalVersus_modified_',dir=base));count=0
        try:
            for rel,src,dst,component in self.changes():
                if src==dst:continue
                if progress:progress(rel)
                p=target/safe_rel(rel);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(dst);require(sha(p.read_bytes())==sha(dst),'Export verification failed');count+=1
            for rel,raw in self.extras.items():
                p=target/safe_rel(rel);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);count+=1
            require(count,'No changes to export')
            return target,count
        except Exception:
            shutil.rmtree(target,ignore_errors=True);raise
    def import_zip(self,path):
        from estival_import import import_zip
        return import_zip(self,path)
    def import_modified(self,folder=None,files=None):
        from estival_import import import_paths
        return import_paths(self,folder,files)
    def export_csv(self,path,selection=None):
        path=self.safe_output(path)
        def write(p):
            with p.open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.writer(f,delimiter=';');w.writerow(('resource','id','group','source_sha256','jp','en','translation','editable','category','context_key'))
                for rel,r in self.resources.items():
                    for row in r.rows:
                        if selection is None or (rel,row.id) in selection:
                            # Native keys are useful context for AI (scene/voice); no story text added.
                            context=' / '.join(dict.fromkeys(str(v) for v in (row.identity[:3] if r.kind in ('adv','sub') else row.identity[:2]) if v!=''))
                            w.writerow((rel,row.id,row.group,r.digest,row.jp,row.en,self.edits.get((rel,row.id),''),int(row.editable),r.categories[row.id],context))
        atomic(path,write)
    def import_csv(self,path):
        old=self.edits.copy();seen=set()
        try:
            with open(path,encoding='utf-8-sig',newline='') as f:
                reader=csv.DictReader(f,delimiter=';',strict=True)
                fields=reader.fieldnames or []
                require(len(fields)==len(set(fields)) and {'resource','id','source_sha256','en','translation'}<=set(fields), 'Invalid CSV header: keep the original columns and semicolon separator. / Cabecalho CSV invalido.')
                for r in reader:
                    require(None not in r and all(v is not None for v in r.values()), f'Invalid CSV at line {reader.line_num}: check quoting and semicolons. / CSV invalido: verifique aspas e ponto e virgula.')
                    rel,k=r['resource'],r['id'];location=f'{rel} / {k} (CSV line {reader.line_num})'
                    require(rel in self.resources,'CSV resource not loaded / Arquivo não carregado: '+location)
                    obj=self.resources[rel]
                    require(k in obj.byid,'CSV ID not found / ID não encontrado: '+location)
                    row=obj.byid[k]
                    require((rel,k) not in seen,'Duplicate CSV ID / ID duplicado: '+location)
                    require(obj.digest==r['source_sha256'],'CSV source version mismatch / Versao do arquivo diferente: '+location)
                    require(row.en==r['en'],'CSV original text mismatch / Texto original diferente: '+location)
                    seen.add((rel,k))
                    if r['translation']:self.edit(rel,k,r['translation'])
        except Exception:self.edits=old;raise
    def save_project(self,path):
        path=self.safe_output(path)
        # Project is an editable differential ZIP with optional text-only empty project.
        def write(p):
            with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
                z.writestr('project.json',json.dumps(dict(schema='senran-sixgame-project-1',game=self.layout.game,target_language=self.target_language,source={rel:sha(r.raw) for rel,r in self.resources.items()},edits=[[rel,k,v] for (rel,k),v in self.edits.items()]),ensure_ascii=False))
                for i,(rel,(h,b,cat)) in enumerate(self.staged.items()):
                    src=read(self.layout.path(rel));require(sha(src)==h,'Original changed: '+rel)
                    if cat=='glifos' and rel.lower().endswith('.lds'):
                        from estival_lds_delta import make_lds_delta
                        patch=make_lds_delta(src,b)
                    else:patch=make(src,b)
                    require(apply(src,patch)==b,'Project patch verification failed')
                    z.writestr(f'staged/{i}.sdp',patch);z.writestr(f'staged/{i}.json',json.dumps(dict(rel=rel,sha=h,target=sha(b),category=cat)))
                groups=[];counter=0
                import copy
                for group,payload in self.texture_groups.values():
                    g=copy.deepcopy(group)
                    for t in g['replacements']:
                        data=payload[t['data']];name=f'TEXTURES/tex_{counter:06d}.bin';counter+=1;z.writestr(name,data);t['data']=name
                    groups.append(g)
                if groups:z.writestr('texture_groups.json',json.dumps(groups,ensure_ascii=False))
                for rel,raw in self.extras.items():z.writestr(rel,raw)
        atomic(path,write)
    def load_project(self,path):
        old=(self.edits.copy(),self.staged.copy(),self.texture_groups.copy(),self.extras.copy(),list(self.skipped),self.target_language);self.edits={};self.staged={};self.texture_groups={};self.extras={};self.skipped=[];view=None;guest={}
        try:
            with zipfile.ZipFile(path) as z:
                require(len(z.infolist())<=20000 and len(set(z.namelist()))==len(z.namelist()) and all(i.file_size<=LIMIT for i in z.infolist()) and sum(i.file_size for i in z.infolist())<=2*1024**3,'Invalid project ZIP')
                m=json.loads(z.read('project.json'));require(m['schema']=='senran-sixgame-project-1' and m['game']==self.layout.game and m['source']=={rel:sha(r.raw) for rel,r in self.resources.items()},'Project/base mismatch')
                self.target_language=m.get('target_language') or self.target_language
                if 'Extras/USM_LEGENDAS.json' in z.namelist():
                    raw=z.read('Extras/USM_LEGENDAS.json');require(len(raw)<=16*1024**2,'Subtitle JSON too large');json.loads(raw);self.extras['Extras/USM_LEGENDAS.json']=raw
                for rel,k,v in m['edits']:self.edit(rel,k,v)
                if 'texture_view.json' in z.namelist():self.skipped.append('Seleções/convidados de textura')
                for n in z.namelist():
                    if re.fullmatch(r'staged/\d+\.json',n):
                        a=json.loads(z.read(n))
                        if not self.allowed_resource(a['rel']):self.skipped.append(a['rel']);continue
                        src=read(self.layout.path(a['rel']));require(sha(src)==a['sha'],'Original changed');patch=z.read(n[:-5]+'.sdp');require(len(patch)>=13 and struct.unpack_from('<Q',patch,5)[0]<=LIMIT,'Invalid patch size');b=apply(src,patch);require(sha(b)==a['target'],'Invalid project patch');self.stage(a['rel'],b,a['category'])
                if 'texture_groups.json' in z.namelist():
                    from estival_import import validate_group,index_zip,entry
                    idx=index_zip(z);groups=json.loads(z.read('texture_groups.json'));require(len(groups)<=1000,'Too many texture groups')
                    for g in groups:
                        payload={t['data']:entry(z,idx,t['data']) for t in g['replacements']};rel=validate_group(g,payload)
                        require(not any(r.casefold()==rel.casefold() for r in (*self.texture_groups,*self.staged,*self.resources)),'Duplicate texture group');self.texture_groups[rel]=(g,payload)
                from estival_import import validate_fonts
                validate_fonts(self)
        except Exception:self.edits,self.staged,self.texture_groups,self.extras,self.skipped,self.target_language=old;raise
        return view,guest
