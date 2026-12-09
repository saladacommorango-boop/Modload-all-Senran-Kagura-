"""Texture-only ModLoad pipeline. No game writes. Explicit reference base.
Known profiles use the existing senran-modload-recursos-v1 / SKD2 protocol.
"""
from pathlib import Path
import json, zipfile, hashlib, os, tempfile, struct, zlib, re, shutil
from collections import defaultdict, Counter
from catalogo import scan, scan_blob, indexed_resources, Location, stamp, wrap_mib, describe, IMAGE_EXT, MAX_CONTAINER, MAX_ARCHIVE_MEMBER
from motor import require, decode, convert, convert_resolution, reference, TextureError, MAX_SIDE
from delta_codec import make, apply
from cat_texture_identity import _hier_groups
from burst_flat_hd import validate_flat, SIZE_FIELDS, FormatError
from sixgame_dds import parse_dds

SCHEMA='senran-modload-recursos-v1'
SHINOVI_ROOTS={'2d','2d_jp','2d_bg','sfx','sfx_jp','script','text','font','dd_font','font_unicode2'}
SHINOVI_GRAPHICS={'.cat','.gxt','.dds'}
SHINOVI_RESERVED={'userdata', 'savedata', 'tools', 'steamworks', 'steam', 'plugins', 'redist', 'settings', 'save', 'bin', 'logs', 'cache', 'config', 'backup', 'steamapps', 'backups', 'modload', 'saves', 'cpk', '_commonredist', 'save_data', 'mods', 'system', 'configs'}
SHINOVI_EXT={'.cat','.gxt','.bin','.cuf','.lds','.dat','.txt','.csv','.dds'}
PROFILES={'Shinovi Versus':('Shinovi Versus','@shinovi'),'Estival Versus':('Estival Versus','GameData'), 'Burst Re:Newal':('Burst Re:Newal','GameData'), 'Reflexions':('Reflexions','GameData'), 'Peach Ball':('Peach Ball','GameData'), 'Bon Appétit!':('Bon Appetit!','Resource'), 'Ninja Wars':('Ninja Wars','GameData')}
EXES={'Shinovi Versus':'SKShinoviVersus.exe','Estival Versus':'SKEstivalVersus.exe','Burst Re:Newal':'SKBurstReNewal.exe','Reflexions':'SKReflexions.exe','Peach Ball':'SKPeachBall.exe','Bon Appétit!':'SKBonAppetit.exe','Ninja Wars':'Neptunia x SENRAN KAGURA Ninja Wars.exe'}
BLOCKED={'.exe','.dll','.asi','.bat','.cmd','.ps1','.vbs','.js','.msi','.lnk','.scr','.com','.sys','.py','.pyd'}
ALLOWED={'.cat','.mib','.bin','.lds','.gxt','.gim','.tex','.dat','.pak','.arc','.pck','.tm2','.gtx','.dds','.png'}
LIMIT=MAX_CONTAINER
TOTAL_LIMIT=2*1024**3

def sha(b):return hashlib.sha256(b).hexdigest()
def safe_rel(s):
    s=str(s).replace('\\','/');p=s.split('/')
    require(all(x and x not in ('.','..') and not x.endswith(('.', ' ')) and not re.search(r'[<>:"|?*\x00-\x1f]',x) and not re.fullmatch(r'(CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[1-9]|LPT[1-9])',x.split('.')[0],re.I) for x in p),'Caminho inseguro: '+s)
    return '/'.join(p)

def shinovi_reserved(part):
    return part.startswith('.') or part.casefold() in SHINOVI_RESERVED

def shinovi_allowed(rel):
    parts=safe_rel(rel).split('/')
    if len(parts)<2 or any(shinovi_reserved(x) for x in parts[:-1]):return False
    root=parts[0].casefold();ext=Path(rel).suffix.lower()
    if root=='font_unicode2':return len(parts)>2 and parts[1].casefold() in ('en','jp') and ext in SHINOVI_EXT
    if root in SHINOVI_ROOTS:return ext in SHINOVI_EXT
    return ext in SHINOVI_GRAPHICS

def read_file(p):
    require(p.is_file() and p.stat().st_size<=LIMIT,'Arquivo ausente ou acima de 512 MiB: '+str(p))
    return p.read_bytes()

def base_hint(game):
    if game not in PROFILES:return 'Perfil de ModLoad nao validado para '+game+'.'
    if game=='Shinovi Versus':return 'Escolha a raiz de Shinovi Versus (SKShinoviVersus.exe), contendo 2D, sfx ou outras pastas de recursos originais.'
    if game=='Bon Appétit!':return 'Escolha a pasta de Bon Appétit! (SKBonAppetit.exe), Resource ou DeploymentRoot.'
    if game=='Ninja Wars':return 'Escolha a pasta de Ninja Wars, GameData ou a raiz que contem Text/text.ttb.'
    return 'Escolha a pasta de '+game+' ('+EXES[game]+') ou sua pasta GameData.'


def modload_game(path):
    """Read only the validated manifest profile, not the patch payloads."""
    with zipfile.ZipFile(path) as z:
        manifest=json.loads(zip_entry(z,'modload.json',8*1024**2))
    require(manifest.get('schema')==SCHEMA,'Schema de ModLoad nao suportado.')
    games=[g for g,(name,_) in PROFILES.items() if name==manifest.get('game')]
    require(len(games)==1,'Jogo do ModLoad nao suportado: '+str(manifest.get('game')))
    return games[0]


class DestinationPathError(TextureError):
    def __init__(self,loc,candidates=()):
        self.loc=loc;self.candidates=tuple(candidates)
        super().__init__('Destino sem caminho original unico: '+loc.relative+'. '+('Existem varios arquivos com esse nome. Selecione o original correto.' if self.candidates else 'Nenhum original encontrado nas pastas permitidas do jogo. Confira a base selecionada.'))

class Base:
    def __init__(self,game,folder):
        require(game in PROFILES,'ModLoad ainda nao validado para '+game)
        self.game=game;self.name,self.prefix=PROFILES[game];root=Path(folder).resolve();require(root.is_dir(),base_hint(game))
        opts=[root/'DeploymentRoot'/'Resource',root/'Resource'] if self.prefix=='Resource' else [root/'GameData']
        if game=='Shinovi Versus':opts=[root] if (root/EXES[game]).is_file() or any(x.is_dir() and x.name.casefold() in SHINOVI_ROOTS for x in root.iterdir()) else []
        if root.name.casefold()==self.prefix.casefold() and game!='Shinovi Versus':opts=[root]
        if game=='Ninja Wars' and (root/'Text/text.ttb').is_file():opts=[root]
        found=[x.resolve() for x in opts if x.is_dir()];require(len(found)==1,base_hint(game) if not found else 'Mais de uma pasta Resource encontrada. Escolha diretamente a Resource original de '+game+'.')
        self.root=root;self.dir=found[0];self.names=None;self.overrides={}
        for candidate in (root, self.dir.parent, self.dir.parent.parent if self.prefix=='Resource' else self.dir.parent):
            detected=[g for g,exe in EXES.items() if (candidate/exe).is_file()]
            require(not detected or game in detected,'A instalacao detectada pertence a outro jogo: '+', '.join(detected))
    def path(self,rel):
        parts=safe_rel(rel).split('/')
        if self.game=='Shinovi Versus':
            require(shinovi_allowed(rel),'Recurso Shinovi fora das pastas ou formatos permitidos: '+rel)
            tail=parts
        else:
            require(len(parts)>1 and parts[0].casefold()==self.prefix.casefold(),'Raiz logica incorreta: '+rel)
            require(parts[1].casefold()!='modload' and Path(rel).suffix.lower() not in BLOCKED,'Caminho reservado ou executavel.');tail=parts[1:]
        p=self.dir
        for x in tail:
            q=p/x
            if not q.exists() and p.is_dir():
                matches=[v for v in p.iterdir() if v.name.casefold()==x.casefold()];require(len(matches)<=1,'Caminho ambiguo: '+rel)
                if matches:q=matches[0]
            require(not q.is_symlink() and not (q.exists() and getattr(q.lstat(),'st_file_attributes',0)&1024),'Link recusado: '+rel);p=q
        require(p.resolve().is_relative_to(self.dir),'Caminho fora da instalacao.')
        return p
    def logical(self,p):
        rel=p.relative_to(self.dir).as_posix()
        return safe_rel(rel if self.game=='Shinovi Versus' else self.prefix+'/'+rel)
    def bind_location(self,loc,selected):
        # Explicit choice, restricted to a real original under this game base.
        p=Path(selected).absolute();require(p.is_relative_to(self.dir),'Escolha um arquivo dentro da base original selecionada.')
        rel=self.logical(p);q=self.path(rel)
        require(q.is_file() and p.name.casefold()==Path(loc.relative).name.casefold(),'Escolha o arquivo original com o mesmo nome: '+Path(loc.relative).name)
        self.overrides[loc]=rel
        return rel
    def resolve(self,loc):
        if loc in self.overrides:
            rel=self.overrides[loc];require(self.path(rel).is_file(),'Original ausente: '+rel);return rel
        # A loose file physically under the vanilla root already has an exact path.
        if loc.zip_index<0 and loc.path.is_relative_to(self.dir):
            rel=self.logical(loc.path)
            require(self.path(rel).is_file(),'Original ausente: '+rel);return rel
        rel=safe_rel(loc.relative);parts=rel.split('/');markers=[i for i,x in enumerate(parts) if x.casefold()==self.prefix.casefold()]
        if self.game=='Shinovi Versus':
            if len(parts)>1 and shinovi_allowed(rel):
                p=self.path(rel)
                if p.is_file():return self.logical(p)
            markers=[i for i,x in enumerate(parts[:-1]) if x.casefold() in SHINOVI_ROOTS]
            if markers:
                candidate='/'.join(parts[markers[0]:]);p=self.path(candidate);require(p.is_file(),'Original correspondente ausente: '+candidate);return self.logical(p)
        if markers:
            candidate='/'.join([self.prefix,*parts[markers[-1]+1:]])
            p=self.path(candidate);require(p.is_file(),'Original correspondente ausente: '+candidate);return self.logical(p)
        if self.game!='Shinovi Versus' and len(parts)>1:
            candidate=self.prefix+'/'+rel;p=self.path(candidate)
            if p.is_file():return self.logical(p)
        # An isolated loose CAT may have been copied with its original directory
        # hierarchy intact. Recover only explicit resource-root paths, not guesses
        # based on arbitrary parent folder names.
        if loc.zip_index<0:
            full=loc.path.parts
            roots=SHINOVI_ROOTS if self.game=='Shinovi Versus' else {self.prefix.casefold()}
            for i in reversed([i for i,x in enumerate(full[:-1]) if x.casefold() in roots]):
                candidate='/'.join(full[i:] if self.game=='Shinovi Versus' else (self.prefix,*full[i+1:]))
                try:
                    p=self.path(candidate)
                    if p.is_file():return self.logical(p)
                except (ValueError,OSError):pass
        # Bare CAT names can occur in several folders. Never choose an ambiguous one.
        if self.names is None:
            self.names=defaultdict(list)
            for folder,dirs,files in os.walk(self.dir,followlinks=False):
                if self.game=='Shinovi Versus':dirs[:]=[x for x in dirs if not shinovi_reserved(x)]
                dirs[:]=[x for x in dirs if x.casefold() not in ('modload','.git') and not (Path(folder)/x).is_symlink() and not getattr((Path(folder)/x).lstat(),'st_file_attributes',0)&1024]
                for n in files:self.names[n.casefold()].append(Path(folder)/n)
        candidates=self.names.get(parts[-1].casefold(),[])
        if len(parts)>1:
            suffix='/'.join(parts).casefold();matches=[x for x in candidates if self.logical(x).casefold().endswith('/'+suffix)]
            if matches:candidates=matches
        valid=[]
        for p in candidates:
            try:
                if self.path(self.logical(p)).is_file():valid.append(p)
            except (ValueError,OSError):pass
        candidates=valid
        if len(candidates)!=1:raise DestinationPathError(loc,[self.logical(p) for p in candidates])
        r=self.logical(candidates[0]);require(self.path(r).is_file(),'Original ausente: '+r);return r

def is_modload(path):
    if Path(path).suffix.lower()!='.zip':return False
    with zipfile.ZipFile(path) as z:return 'modload.json' in z.namelist()

def zip_entry(z,name,limit=LIMIT):
    require(len([i for i in z.infolist() if i.filename==name])==1,'Entrada ZIP ausente ou duplicada: '+name)
    i=z.getinfo(name);require(i.file_size<=limit,'Entrada ZIP acima do limite.')
    return z.read(i)

def materialize_mod(path,base,workspace):
    """Reconstruct a ModLoad in a private directory; retain verified metadata."""
    folder=Path(tempfile.mkdtemp(prefix='alvo_',dir=workspace));entries={};total=0
    with zipfile.ZipFile(path) as z:
        manifest=json.loads(zip_entry(z,'modload.json',8*1024**2))
        require(manifest.get('schema')==SCHEMA and manifest.get('game')==base.name,'Schema/jogo do ModLoad nao corresponde a selecao.')
        for a in manifest['assets']:
            require(a.get('type')=='whole-file-delta','Tipo de patch nao suportado.')
            candidates=a.get('target_candidates',[])
            if base.game=='Shinovi Versus':require(len(candidates)==1 and not a.get('resolve_by_hash') and Path(safe_rel(candidates[0])).name.casefold()==str(a.get('target_name','')).casefold(),'Shinovi exige caminho exato e nome correspondente.')
            matches=[base.path(r) for r in candidates if base.path(r).is_file()]
            if not candidates and base.game=='Peach Ball' and a.get('resolve_by_hash'):
                name=str(a.get('target_name',''));require(name and safe_rel(name)==name and '/' not in name,'Nome de recurso invalido.')
                matches=[]
                for directory,dirs,files in os.walk(base.dir,followlinks=False):
                    dirs[:]=[d for d in dirs if d.casefold() not in ('modload','.git') and not (Path(directory)/d).is_symlink() and not getattr((Path(directory)/d).lstat(),'st_file_attributes',0)&1024]
                    for n in files:
                        if n.casefold()!=name.casefold():continue
                        p=Path(directory)/n
                        if p.is_symlink() or getattr(p.lstat(),'st_file_attributes',0)&1024:continue
                        if p.stat().st_size==a['source_size'] and sha(read_file(p))==a['source_sha256']:matches.append(base.path(base.logical(p)))
            require(len(set(matches))==1,'Original do patch ausente ou ambiguo: '+str(candidates or a.get('target_name')))
            p=matches[0];rel=base.logical(p);require(rel.casefold() not in {r.casefold() for r in entries},'Mesmo recurso repetido.')
            old=read_file(p);require(len(old)==a['source_size'] and sha(old)==a['source_sha256'],'Hash original incorreto: '+rel)
            require(0<=a['target_size']<=LIMIT,'Saida ModLoad acima do limite.')
            patch=zip_entry(z,safe_rel(a['patch']));require(sha(patch)==a['patch_sha256'] and len(patch)>=13 and patch[:4]==b'SKD2' and struct.unpack_from('<Q',patch,5)[0]==a['target_size'],'Patch invalido: '+rel)
            total+=a['target_size'];require(total<=TOTAL_LIMIT,'ModLoad acima de 2 GiB.')
            new=apply(old,patch);require(len(new)==a['target_size'] and sha(new)==a['target_sha256'],'Hash reconstruido incorreto: '+rel)
            f=folder/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(new)
            entries[rel]={'file':f,'original_hash':a['source_sha256'],'target_hash':a['target_sha256'],'component':a.get('component','other'),'enabled':a.get('enabled_by_default',True)}
    return folder,entries

def raw_container(loc):
    loc.check();return loc.zip_bytes() if loc.zip_index>=0 else read_file(loc.path)

def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def put(b,p,n):struct.pack_into('<I',b,p,n)

def rebuild_mib(raw,loc,items):
    assets,errors=scan_blob(raw,loc,'.mib');n=struct.unpack_from('<H',raw,14)[0];require(not errors and len(assets)==n,'MIB parcialmente reconhecido.')
    offsets=struct.unpack_from(f'<{n}I',raw,16);out=bytearray(raw[:offsets[0]]);expected={}
    for i,(start,end) in enumerate(zip(offsets,(*offsets[1:],len(raw)))):
        put(out,16+4*i,len(out));a=assets[i];member=raw[start:end];new=items.get(a.offset)
        if new is not None:
            spec=reference(new);require(spec.kind=='DDS' and spec.mips==1 and spec.codec==a.codec,'MIB exige DDS derivada compativel.')
            payload=zlib.compress(new[spec.header:],6);head=bytearray(raw[start:a.offset]);put(head,4,len(payload));put(head,32,len(payload));struct.pack_into('<HH',head,20,*spec.size);member=bytes(head)+payload;expected[i]=new[spec.header:]
        else:expected[i]=raw[a.offset:end]
        out.extend(member)
    result=bytes(out);after,errors=scan_blob(result,loc,'.mib');require(not errors and len(after)==n,'MIB reconstruido nao validado.')
    for a,b in zip(assets,after):
        wanted_size=reference(items[a.offset]).size if a.offset in items else (a.width,a.height)
        require((a.name,*wanted_size,a.codec)==(b.name,b.width,b.height,b.codec),'Identidade MIB alterada.')
        payload=result[b.offset:b.offset+b.length]
        if a.offset in items:require(wrap_mib(payload,b.width,b.height,b.codec)[128:]==expected[a.ordinal],'MIB: payload alterado divergiu.')
        else:require(payload==expected[a.ordinal],'MIB: membro nao selecionado alterado.')
    return result

def rebuild_flat_png(raw,replacements):
    idx=validate_flat(raw,guest=True);allowed={r.offset:r for r in indexed_resources(raw) if r.slot==-1};require(set(replacements)<=allowed.keys(),'CAT plano: membro nao indexado.')
    out=bytearray(raw[:idx.data_at]);blocks=[];new_offsets=[]
    for m in idx.members:
        old=raw[m.start:m.end];new=old
        if m.start in replacements:
            r=allowed[m.start];new=replacements[m.start]+old[r.length:]
        new_offsets.append(len(out)-idx.data_at);blocks.append(new);out.extend(new)
    end=len(out)-idx.data_at;out.extend(raw[idx.data_at+idx.end_relative:]);
    if len(raw)%256==0:out.extend(b'\0'*(-len(out)%256))
    require(len(out)<=LIMIT,'CAT reconstruido grande demais.')
    for i,offset in enumerate(new_offsets):put(out,idx.table_at+12+4*i,offset)
    put(out,idx.table_at+8,end);put(out,0x320,end+(u32(raw,0x320)-idx.end_relative))
    for pos,base in SIZE_FIELDS:put(out,pos,len(out)-base)
    result=bytes(out);q=validate_flat(result,guest=True);require([m.name for m in q.members]==[m.name for m in idx.members],'Indice CAT alterado.')
    for m,block in zip(q.members,blocks):require(result[m.start:m.end]==block,'Membro CAT divergiu: '+m.name)
    return result

def rebuild_hier_png(raw,replacements):
    groups=_hier_groups(raw,True);require(groups and len(raw)%256==0,'CAT hierarquico nao validado.')
    require(all(x[0]%256==0 and x[1]%256==0 for x in groups),'Alinhamento desconhecido.')
    first,second=groups;p=first[0]-512;allowed={r.offset:r for r in indexed_resources(raw) if r.slot==-1};require(set(replacements)<=allowed.keys(),'Membro nao indexado.')
    blocks=[];expected=[]
    for start,extent,ranges,t,dat,end,stop in groups:
        head=bytearray(raw[start:dat]);body=bytearray();delta=0;exp=[]
        for i,(name,lo,hi) in enumerate(ranges):
            put(head,t-start+12+4*i,len(body));old=raw[lo:hi];new=old
            if lo in replacements:new=replacements[lo]+old[allowed[lo].length:];delta+=len(new)-len(old)
            body.extend(new);exp.append(new)
        tail=raw[ranges[-1][2]:extent];require(not any(tail),'Rodape desconhecido.')
        put(head,t-start+8,end+delta);put(head,288,stop+delta);part=head+body+tail;part.extend(b'\0'*(-len(part)%256));put(part,16,len(part)-256);blocks.append(part);expected.append(exp)
    before=bytearray(raw[:first[0]]);s=len(before)+len(blocks[0]);total=s+len(blocks[1]);require(total<=LIMIT,'CAT reconstruido grande demais.')
    for off,val in {16:total-256,0x128:total-p,p+16:total-p-256,p+0x118:s-p-256,p+0x11c:s-p-512,p+0x120:total-s}.items():put(before,off,val)
    result=bytes(before+blocks[0]+blocks[1]);after=_hier_groups(result,True);require(after,'Indice CAT reconstruido invalido.')
    for old,new,exp in zip(groups,after,expected):
        require([x[0] for x in old[2]]==[x[0] for x in new[2]],'Identidades CAT alteradas.')
        for i,((name,lo,hi),wanted) in enumerate(zip(new[2],exp)):
            got=result[lo:hi];require(got==wanted or (i==len(exp)-1 and got.rstrip(b'\0')==wanted.rstrip(b'\0')),'Membro CAT divergiu: '+name)
    return result

def edit_container(raw,loc,pairs,mode,experimental=False,resolution='native'):
    ext=Path(loc.relative).suffix.lower();require(ext in ALLOWED,'Formato de destino nao exportavel: '+ext)
    assets,notes=scan_blob(raw,loc,ext);by={a.offset:a for a in assets};items={};details=[]
    require(resolution=='native' or experimental,'HD exige modo experimental.')
    previous=None;image=None
    for src,target in pairs:
        a=by.get(target.offset);require(a and a.name==target.name and (a.width,a.height,a.codec,a.length)==(target.width,target.height,target.codec,target.length),'Identidade do alvo mudou: '+target.name)
        require(a.offset not in items,'Destino repetido.')
        require(max(a.width,a.height)<=MAX_SIDE,'Alvo acima de 4096 pixels: selecione uma referencia original de ate 4K.')
        old=raw[a.offset:a.offset+a.length]
        if a.kind=='mib':old=wrap_mib(old,a.width,a.height,a.codec)
        source=src.raw()
        # Exact supported/unsupported DDS-to-DDS transfer, only when entire header agrees.
        d=parse_dds(old);sd=parse_dds(source)
        if resolution=='native' and d and sd and d==sd and len(old)==len(source)==d.length and source[:d.header_bytes]==old[:d.header_bytes]:new=source;notes=['DDS copiada com cabecalho e tamanho identicos.']
        else:
            if previous!=src.key:image=decode(source,allow_large=True);previous=src.key
            new,_,_,notes=convert_resolution(image,old,mode,resolution)
        if new==old:continue
        if resolution!='native' and reference(new).size!=(a.width,a.height):
            require(ext in ('.dds','.png','.cat','.mib'),'HD nao validado para este formato.')
            if ext=='.cat':require(any(r.offset==a.offset and r.slot==-1 for r in indexed_resources(raw)),'HD exige membro CAT direto e indexado.')
        if ext not in ('.dds','.png') and a.identity not in ('CAT indexado','CAT indexado / selecao manual','MIB indexado / DDS derivado'):
            require(experimental,'Alvo por assinatura, sem indice validado: habilite modo experimental.')
        items[a.offset]=new;details.append({'source':describe(src),'target':describe(a),'notes':notes})
    if not items:return raw,details
    if ext=='.mib':
        require(experimental,'Reconstrucao MIB experimental: habilite a opcao de risco.')
        return rebuild_mib(raw,loc,items),details
    if ext in ('.dds','.png') and len(assets)==1 and assets[0].offset==0 and assets[0].length==len(raw):return items[0],details
    if all(len(b)==by[o].length for o,b in items.items()):
        out=bytearray(raw);end=-1
        for o,b in sorted(items.items()):require(o>=end,'Texturas sobrepostas.');out[o:o+len(b)]=b;end=o+len(b)
        return bytes(out),details
    require(ext=='.cat' and experimental,'Tamanho variavel: apenas CAT indexado em modo experimental.')
    if not _hier_groups(raw):
        try:validate_flat(raw,guest=True)
        except FormatError as e:raise ValueError('CAT indexado para leitura e substituicao de tamanho fixo; reconstrucao de tamanho variavel nao validada.') from e
    out=rebuild_hier_png(raw,items) if _hier_groups(raw) else rebuild_flat_png(raw,items)
    after={r.identity:r for r in indexed_resources(out)};old_index={r.offset:r for r in indexed_resources(raw)}
    for o,b in items.items():
        require(o in old_index and old_index[o].identity in after,'Membro perdido apos reconstruir.');r=after[old_index[o].identity];require(out[r.offset:r.offset+r.length]==b,'Textura reconstruida divergiu.')
    return out,details

def export_mod(pairs,base,destination,title,version,mode='contain',experimental=False,existing=None,progress=lambda *_:None,preserve_assets=(),resolution='native'):
    destination=Path(destination).resolve();require(destination.suffix.lower()=='.zip' and not destination.exists(),'Escolha um novo ZIP; nao sobrescrevemos mods.')
    require(title.strip() and version.strip(),'Nome e versao obrigatorios.');require(pairs,'Fila vazia.')
    # Never export over game resources. The existing modload folder is allowed only outside the resource tree.
    if base.game=='Shinovi Versus' and destination.is_relative_to(base.dir):
        require(destination.relative_to(base.dir).parts[0].casefold()=='modload','Salve o ZIP fora da raiz de recursos ou na pasta modload.')
    else:require(not destination.is_relative_to(base.dir),'Salve o ZIP fora da pasta de recursos do jogo.')
    grouped=defaultdict(list);locations={}
    for src,t in pairs:
        rel=base.resolve(t.loc);require(Path(rel).suffix.lower() in ALLOWED,'Destino nao e recurso de textura.')
        key=rel.casefold();require(key not in locations or locations[key]==t.loc,'Dois arquivos-alvo diferentes apontam para o mesmo original: '+rel)
        locations[key]=t.loc;grouped[rel].append((src,t))
    extra={}
    for t in preserve_assets:
        if Path(t.loc.relative).suffix.lower() not in ALLOWED:continue
        if t.loc in extra.values() or t.loc in locations.values():continue
        rel=base.resolve(t.loc);key=rel.casefold();require(key not in locations and key not in {r.casefold() for r in extra},'Alvo ambiguo: '+rel);extra[rel]=t.loc
    existing=existing or {};rels=list(dict.fromkeys([*grouped,*existing,*extra]));require(len({r.casefold() for r in rels})==len(rels),'Caminhos duplicados.')
    destdir=destination.parent;require(destdir.is_dir(),'Pasta de saida ausente.');fd,temp=tempfile.mkstemp(prefix='.texture_',suffix='.tmp',dir=destdir);os.close(fd);temp=Path(temp)
    manifest={'schema':SCHEMA,'game':base.name,'title':title.strip(),'version':version.strip(),'assets':[]};report=[];total=0
    try:
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for i,rel in enumerate(rels,1):
                progress(i,len(rels),rel);original=read_file(base.path(rel));old_entry=existing.get(rel);component='texture' if base.name in ('Estival Versus','Burst Re:Newal') else 'texturas';enabled=True
                if old_entry:
                    require(sha(original)==old_entry['original_hash'],'Original do mod mudou: '+rel);component=old_entry['component'];enabled=old_entry['enabled']
                if rel in grouped:
                    loc=locations[rel.casefold()];target=raw_container(loc)
                    if old_entry:require(sha(target)==old_entry['target_hash'],'Alvo do mod mudou: '+rel)
                    if not old_entry and target!=original:
                        # A loose modified target may use a different packing. Require compatible texture identities, or explicit experimental approval.
                        orig_assets,_=scan_blob(original,loc,Path(rel).suffix.lower());tgt_assets,_=scan_blob(target,loc,Path(rel).suffix.lower());
                        old_ids=Counter((a.name,a.kind,a.width,a.height,a.codec) for a in orig_assets);new_ids=Counter((a.name,a.kind,a.width,a.height,a.codec) for a in tgt_assets)
                        if old_ids!=new_ids:require(experimental,'Mod alvo possui estrutura diferente do original: habilite modo experimental ou use um original.')
                    result,details=edit_container(target,loc,grouped[rel],mode,experimental,resolution);component='texture' if base.name in ('Estival Versus','Burst Re:Newal') else 'texturas'
                elif old_entry:
                    result=read_file(old_entry['file']);require(sha(result)==old_entry['target_hash'],'Recurso do mod mudou: '+rel);details=[]
                else:
                    result=raw_container(extra[rel]);details=[]
                    if result!=original:
                        a,_=scan_blob(original,extra[rel],Path(rel).suffix.lower());b,_=scan_blob(result,extra[rel],Path(rel).suffix.lower());require(a and b,'Original/alvo sem texturas reconhecidas: '+rel)
                        require(experimental or Counter((x.name,x.kind,x.width,x.height,x.codec) for x in a)==Counter((x.name,x.kind,x.width,x.height,x.codec) for x in b),'Estrutura diferente em alvo preservado: '+rel)
                if result==original:continue
                total+=len(result);require(total<=TOTAL_LIMIT and len(result)<=LIMIT,'Mod excede limites do loader.')
                patch=make(original,result);require(len(patch)<=LIMIT and apply(original,patch)==result,'Verificacao SKD2 falhou: '+rel)
                name=f'PATCHES/mod_{len(manifest["assets"]):04d}.sdp';z.writestr(name,patch)
                manifest['assets'].append(dict(type='whole-file-delta',target_name=Path(rel).name,target_candidates=[rel],source_size=len(original),target_size=len(result),source_sha256=sha(original),target_sha256=sha(result),patch=name,patch_sha256=sha(patch),patch_mode=chr(patch[4]),enabled_by_default=enabled,component=component,resolve_by_hash=False))
                report.append({'path':rel,'edited':details,'preserved_without_new_edit':not bool(details),'original_size':len(original),'result_size':len(result)})
            require(manifest['assets'],'Nenhuma diferenca para exportar.');z.writestr('modload.json',json.dumps(manifest,ensure_ascii=False,indent=2));
        with zipfile.ZipFile(temp) as z:require(z.testzip() is None,'ZIP final corrompido.')
        require(not destination.exists(),'Arquivo de saida ja existe.');os.replace(temp,destination)
        return destination,report
    finally:temp.unlink(missing_ok=True)


def export_modified_files(pairs,destination,mode='contain',experimental=False,resolution='native',progress=lambda *_:None,base=None):
    """Export only changed complete target containers, preserving all other members.

    Explicit references need no game base. A base may supply exact relative paths
    for automatic mappings already resolved against original resources.
    Always create a fresh output directory; never write to a loaded resource.
    """
    destination=Path(destination).resolve();require(destination.is_dir(),'Pasta de saida ausente.')
    require(pairs,'Fila vazia.')
    grouped=defaultdict(list);locations={};paths={}
    for src,t in pairs:
        loc=t.loc;rel=safe_rel(base.resolve(loc) if base else loc.relative)
        require(Path(rel).suffix.lower() in ALLOWED,'Formato de destino nao exportavel: '+rel)
        key=rel.casefold();require(key not in locations or locations[key]==loc,'Dois arquivos-alvo diferentes possuem o mesmo caminho de saida: '+rel)
        locations[key]=loc;paths[key]=rel;grouped[key].append((src,t))
    # Case-insensitive file/directory collisions must also fail on Linux.
    for key in grouped:
        parts=key.split('/')
        require(not any('/'.join(parts[:i]) in grouped for i in range(1,len(parts))),'Caminhos de saida conflitantes: '+paths[key])
    out=Path(tempfile.mkdtemp(prefix='Modified_files_',dir=destination));report=[]
    try:
        for i,(key,items) in enumerate(grouped.items(),1):
            rel=paths[key];loc=locations[key];progress(i,len(grouped),rel)
            raw=raw_container(loc);result,details=edit_container(raw,loc,items,mode,experimental,resolution)
            if result==raw:continue
            require(len(result)<=LIMIT,'Arquivo modificado acima do limite: '+rel)
            f=out.joinpath(*rel.split('/'));f.parent.mkdir(parents=True,exist_ok=True)
            with f.open('xb') as stream:stream.write(result)
            require(sha(read_file(f))==sha(result),'Verificacao do arquivo exportado falhou: '+rel)
            report.append({'path':rel,'edited':details,'original_size':len(raw),'result_size':len(result),'sha256':sha(result)})
        require(report,'Nenhuma diferenca para exportar.')
        return out,report
    except BaseException:
        shutil.rmtree(out)
        raise
