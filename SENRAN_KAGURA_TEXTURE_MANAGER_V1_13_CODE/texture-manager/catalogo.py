"""Read-only catalogs. Never install mods or unpack archive paths onto disk."""
from __future__ import annotations
from dataclasses import dataclass, fields
from functools import lru_cache
from pathlib import Path, PurePosixPath
import hashlib, io, json, mmap, os, re, struct, tempfile, zipfile, zlib, sqlite3
from PIL import Image
from motor import decode, convert, convert_resolution, reference, dimensions, require, TextureError, MAX_SIDE, MAX_INPUT_SIDE, MAX_INPUT_PIXELS, input_dimensions
from sixgame_dds import parse_dds
from cat_texture_identity import indexed_resources, shinovi_gxt

IMAGE_EXT={'.dds','.png','.jpg','.jpeg','.bmp','.tga','.webp','.tif','.tiff'}
CONTAINER_EXT={'.cat','.bin','.lds','.mib','.gxt','.gim','.tex','.dat','.pak','.arc','.pck','.tm2','.gtx'}
EXT=IMAGE_EXT|CONTAINER_EXT|{'.zip'}
MAX_CONTAINER=512*1024**2
MAX_ARCHIVE_MEMBER=256*1024**2
MAX_ASSETS=100000
PNG=b'\x89PNG\r\n\x1a\n'

def stamp(p):
    s=p.stat();return s.st_size,s.st_mtime_ns,s.st_ctime_ns

def archive_path(name):
    n=name.replace('\\','/');p=PurePosixPath(n)
    if not n or p.is_absolute() or ':' in n or any(t=='..' for t in p.parts):raise TextureError('Caminho ZIP inseguro: '+name)
    return str(p)

@dataclass(frozen=True)
class Location:
    path: Path
    relative: str
    signature: tuple
    zip_index: int=-1
    zip_name: str=''
    crc: int=0
    member_size: int=0
    chain: tuple=()
    @property
    def display(self):return (self.path.name+"!"+"!".join([*(x[1] for x in self.chain),self.relative])) if self.zip_index>=0 else self.relative
    def check(self):require(stamp(self.path)==self.signature,'Arquivo mudou; recarregue o catalogo: '+str(self.path))
    def zip_bytes(self):
        self.check()
        current=self.path
        for index,name,crc,size in (*self.chain,(self.zip_index,self.zip_name,self.crc,self.member_size)):
            with zipfile.ZipFile(current) as z:
                info=z.infolist()[index]
                require((info.filename,info.CRC,info.file_size)==(name,crc,size),'Entrada ZIP mudou.')
                require(size<=MAX_ARCHIVE_MEMBER,'Entrada ZIP muito grande.')
                with z.open(info) as f:b=f.read(MAX_ARCHIVE_MEMBER+1)
                require(len(b)==size,'Entrada ZIP incompleta.')
            current=io.BytesIO(b)
        return b
    def part(self,offset,length):
        self.check()
        if self.zip_index>=0:b=(_cached_zip(self) if self.member_size<=32*1024**2 else self.zip_bytes())[offset:offset+length]
        else:
            with self.path.open('rb') as f:f.seek(offset);b=f.read(length)
        require(len(b)==length,'Textura incompleta.');return b

@lru_cache(maxsize=1)
def _cached_zip(loc):return loc.zip_bytes()

@dataclass(frozen=True)
class Asset:
    loc: Location
    name: str
    offset: int
    length: int
    width: int
    height: int
    codec: str
    mips: int
    kind: str
    identity: str
    ordinal: int
    @property
    def key(self):return (str(self.loc.path),(self.loc.chain,self.loc.zip_index),self.offset,self.kind)
    @property
    def label(self):return f'{self.loc.display} | {self.name}'
    @property
    def size_label(self):return f'{self.width}x{self.height}'
    @property
    def readable(self):return max(self.width,self.height)<=MAX_INPUT_SIDE and self.width*self.height<=MAX_INPUT_PIXELS
    def raw(self):
        require(self.readable,'Imagem acima do limite de entrada (8192 pixels / 64 MP).')
        b=self.loc.part(self.offset,self.length)
        if self.kind=='mib':return wrap_mib(b,self.width,self.height,self.codec)
        return b


ASSET_FIELDS=tuple(f.name for f in fields(Asset) if f.name!='loc')

def name_key(name):
    """Exact case-insensitive member names; offsets are not semantic names."""
    n=name.strip().casefold()
    if Path(n).suffix in IMAGE_EXT:n=Path(n).stem
    if not n or re.fullmatch(r'offset_[0-9a-f]+',n):return ''
    return n


def filter_assets(assets,query):
    query=query.strip().casefold()
    if query.startswith('nome:'):
        k=name_key(query[5:]);return [a for a in assets if k and name_key(a.name)==k]
    words=query.split()
    if not words:return list(assets)
    return [a for a in assets if _matches_words(a,words)]

def _matches_words(a,words):
    hay=(a.label+' '+a.codec+' '+a.size_label+' '+a.identity).casefold()
    return all(t in hay for t in words)


def png_info(b,o):
    if b[o:o+8]!=PNG:return None
    p=o+8;w=h=0;idat=False;chunks=0
    while p+12<=len(b) and p-o<=128*1024**2 and chunks<100000:
        n,kind=struct.unpack_from('>I4s',b,p);e=p+12+n
        if e>len(b) or e-o>128*1024**2:return None
        if zlib.crc32(b[p+4:e-4])&0xffffffff!=struct.unpack_from('>I',b,e-4)[0]:return None
        if chunks==0:
            if kind!=b'IHDR' or n!=13:return None
            w,h=struct.unpack_from('>II',b,p+8)
            if not 0<w<=16384 or not 0<h<=16384:return None
        elif kind==b'IHDR':return None
        if kind==b'IDAT':idat=True
        if kind==b'IEND':return (e-o,w,h) if n==0 and idat else None
        p=e;chunks+=1
    return None


def bounded_zlib(b,expected):
    require(expected<=MAX_SIDE*MAX_SIDE,'MIB maior que 4K.')
    d=zlib.decompressobj();raw=d.decompress(b,expected+1)
    require(len(raw)==expected and d.eof and not d.unused_data and not d.unconsumed_tail,'MIB: fluxo zlib/tamanho invalido.')
    return raw


def wrap_mib(compressed,w,h,codec):
    # DDS wrapper for extraction/conversion only. Native MIB format codes 8/10
    # inferred from 2D block lengths in the supplied variant; do not repack MIB.
    block={'DXT1':8,'DXT5':16}[codec];expected=((w+3)//4)*((h+3)//4)*block
    raw=bounded_zlib(compressed,expected)
    header=bytearray(128);header[:4]=b'DDS '
    struct.pack_into('<7I',header,4,124,0x81007,h,w,expected,0,0)
    struct.pack_into('<II4s',header,76,32,4,codec.encode('ascii'))
    struct.pack_into('<I',header,108,0x1000)
    return bytes(header)+raw


def mib_assets(b,loc):
    require(len(b)>=16 and b[:4]==b'MIB ' and struct.unpack_from('<II',b,4)==(2,7),'Variante MIB nao reconhecida.')
    count=struct.unpack_from('<H',b,14)[0]
    require(0<count<=8192 and 16+4*count<=len(b),'Tabela MIB invalida.')
    offs=struct.unpack_from(f'<{count}I',b,16);require(offs[0]>=16+4*count and all(x<y for x,y in zip(offs,offs[1:])) and offs[-1]<len(b),'Offsets MIB invalidos.')
    results=[];errors=[]
    for i,(o,end) in enumerate(zip(offs,(*offs[1:],len(b)))):
        try:
            require(o+40<=end,'Membro MIB curto.')
            zero,n,header,variant,code=struct.unpack_from('<5I',b,o);w,h=struct.unpack_from('<HH',b,o+20)
            require(zero==0 and variant==65537 and header>=40 and o+header+n==end and struct.unpack_from('<I',b,o+32)[0]==n,'Layout MIB desconhecido.')
            dimensions(w,h);codec={8:'DXT1',10:'DXT5'}.get(code);require(codec is not None,'Codigo MIB desconhecido: '+str(code))
            name=bytes(b[o+40:o+header]).split(b'\0',1)[0].decode('ascii');require(bool(name),'Nome MIB vazio.')
            wrap_mib(bytes(b[o+header:end]),w,h,codec) # verify bounded payload geometry
            results.append(Asset(loc,name,o+header,n,w,h,codec,1,'mib','MIB indexado / DDS derivado',i))
        except Exception as e:errors.append(f'{loc.display} membro {i}: {e}')
    return results,errors


def scan_blob(b,loc,ext):
    if ext=='.mib' and b[:4]==b'MIB ':return mib_assets(b,loc)
    if ext in IMAGE_EXT and ext not in {'.dds','.png'}:
        with Image.open(io.BytesIO(bytes(b))) as im:
            w,h=im.size;input_dimensions(w,h);require(getattr(im,'n_frames',1)==1,'Imagem animada.');im.verify()
            return [Asset(loc,Path(loc.relative).name,0,len(b),w,h,ext[1:].upper(),1,'image','Imagem avulsa',0)],[]
    named={};notes=[]
    if ext=='.cat':
        try:named={r.offset:r for r in indexed_resources(b)}
        except Exception as e:notes.append(f'{loc.display}: indice CAT indisponivel ({e})')
    if ext=='.gxt':
        r=shinovi_gxt(b,Path(loc.relative).name)
        if r:named={r.offset:r}
    out=[];pos=0;ordinal=0
    # Search small overlapping windows, skipping verified image payloads.
    # Two unbounded find() calls previously scanned entire DDS payloads for
    # PNG signatures (and vice versa), even when a valid DDS began here.
    while pos<len(b):
        if b[pos:pos+4]==b'DDS ':o=pos;is_dds=True
        elif b[pos:pos+8]==PNG:o=pos;is_dds=False
        else:
            end=min(len(b),pos+65536)
            dp=b.find(b'DDS ',pos,min(len(b),end+3))
            pp=b.find(PNG,pos,min(len(b),end+7))
            dp=dp if 0<=dp<end else -1;pp=pp if 0<=pp<end else -1
            if dp<0 and pp<0:pos=end;continue
            is_dds=dp>=0 and (pp<0 or dp<pp);o=dp if is_dds else pp
        d=parse_dds(b,o) if is_dds else None;png=png_info(b,o) if not is_dds else None
        if d or png:
            n,w,h=(d.length,d.width,d.height) if d else png
            r=named.get(o);name=(r.name+(f' [GXT {r.slot}]' if r.slot>=0 else '')) if r else (Path(loc.relative).name if o==0 and ext in IMAGE_EXT else f'offset_{o:08X}')
            ident=('CAT indexado' if r.automatic else 'CAT indexado / selecao manual') if r else ('Imagem avulsa' if o==0 and ext in IMAGE_EXT else 'Assinatura / selecao manual')
            out.append(Asset(loc,name,o,n,w,h,d.fmt if d else 'PNG',d.mips if d else 1,'dds' if d else 'png',ident,ordinal if d else -1))
            ordinal+=bool(d);pos=o+n
        else:pos=o+4
        require(len(out)<=MAX_ASSETS,'Limite de catalogo atingido.')
    if ext=='.cat' and out:
        manual=sum(a.identity=='Assinatura / selecao manual' for a in out)
        if manual:notes.append(f'{loc.display}: {manual}/{len(out)} textura(s) detectada(s) por assinatura, sem indice estrutural validado. Associacao manual; reinsercao experimental.')
    if not out:notes.append(f'{loc.display}: nenhuma DDS/PNG reconhecida; formato nao suportado ou sem texturas.')
    return out,notes


def enumerate_files(paths):
    for p in map(Path,paths):
        p=p.expanduser().resolve()
        if p.is_dir():
            for folder,dirs,files in os.walk(p,followlinks=False):
                dirs[:]=sorted(d for d in dirs if d.casefold() not in {'.git','__pycache__','modload','cache','backup','backups','diagnosticos'} and not d.casefold().startswith(('backup_','extracao_','adaptadas_')) and not (Path(folder)/d).is_symlink() and not getattr((Path(folder)/d).lstat(),'st_file_attributes',0)&1024)
                for name in sorted(files):
                    f=Path(folder)/name
                    if not f.is_symlink() and f.suffix.lower() in EXT:yield f,f.relative_to(p).as_posix()
        elif p.is_file():yield p,p.name


def scan(paths,progress=lambda *_:None,cancel=lambda:False,cache_path=None):
    found=[];notes=[];total=0;seen=set();cache=None;hits=0
    if cache_path:
        try:
            path=Path(cache_path);path.parent.mkdir(parents=True,exist_ok=True)
            cache=sqlite3.connect(path,timeout=2);cache.execute('CREATE TABLE IF NOT EXISTS catalog_v1 (k TEXT PRIMARY KEY, data TEXT NOT NULL, used INTEGER NOT NULL)')
        except (OSError,sqlite3.Error):
            if cache:cache.close()
            cache=None
    def add(loc,ext,loader):
        nonlocal total,hits
        try:
            k=repr((4,str(loc.path),loc.signature,loc.chain,loc.zip_index,loc.zip_name,loc.crc,loc.member_size,ext))
            row=None
            if cache:
                try:row=cache.execute('SELECT data FROM catalog_v1 WHERE k=?',(k,)).fetchone()
                except sqlite3.Error:pass
            if row:
                try:
                    data,e=json.loads(row[0]);a=[Asset(loc,**x) for x in data];hits+=1
                except (ValueError,TypeError):row=None
            if not row:
                a,e=loader()
                if cache:
                    data=[{name:getattr(x,name) for name in ASSET_FIELDS} for x in a]
                    try:cache.execute('INSERT OR REPLACE INTO catalog_v1 VALUES (?,?,strftime("%s","now"))',(k,json.dumps([data,e],ensure_ascii=False)))
                    except sqlite3.Error:pass
            notes.extend(e)
            for x in a:
                key=x.key
                if key not in seen:seen.add(key);found.append(x)
            total+=1
        except Exception as e:notes.append(f'{loc.display}: {e}')
    def visit_zip(z,p,sig,rel,chain=()):
        if 'modload.json' in z.namelist():
            notes.append(f'{rel}: ModLoad diferencial; abra o ZIP diretamente com a base correspondente.');return
        for i,entry in enumerate(z.infolist()):
            if cancel() or len(found)>=MAX_ASSETS:break
            if entry.is_dir():continue
            ext=Path(entry.filename).suffix.lower()
            if ext not in EXT:continue
            try:
                name=archive_path(entry.filename);require(entry.file_size<=MAX_ARCHIVE_MEMBER,'Entrada ZIP acima de 256 MiB.')
                loc=Location(p,name,sig,i,entry.filename,entry.CRC,entry.file_size,chain)
                progress(total,len(found),loc.display)
                def read_entry():
                    with z.open(entry) as f:b=f.read(MAX_ARCHIVE_MEMBER+1)
                    require(len(b)==entry.file_size,'Entrada ZIP incompleta.');return b
                if ext=='.zip':
                    require(len(chain)<2,'Limite de dois ZIPs internos.')
                    with zipfile.ZipFile(io.BytesIO(read_entry())) as inner:visit_zip(inner,p,sig,loc.display,chain+((i,entry.filename,entry.CRC,entry.file_size),))
                else:add(loc,ext,lambda:scan_blob(read_entry(),loc,ext))
            except Exception as e:notes.append(f'{rel}!{entry.filename}: {e}')
    try:
        for p,rel in enumerate_files(paths):
            if cancel() or len(found)>=MAX_ASSETS:break
            try:
                sig=stamp(p);progress(total,len(found),rel);ext=p.suffix.lower()
                if ext=='.zip':
                    with zipfile.ZipFile(p) as z:visit_zip(z,p,sig,rel)
                else:
                    require(0<sig[0]<=MAX_CONTAINER,'Arquivo vazio ou acima de 512 MiB.')
                    loc=Location(p,rel,sig)
                    def load():
                        with p.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as blob:return scan_blob(blob,loc,ext)
                    add(loc,ext,load)
            except Exception as e:notes.append(f'{rel}: {e}')
        if cancel():notes.append('Leitura cancelada; catalogo parcial.')
        if len(found)>=MAX_ASSETS:notes.append('Limite de 100.000 texturas; selecione uma subpasta.')
        if cache:
            try:
                cache.execute('DELETE FROM catalog_v1 WHERE k IN (SELECT k FROM catalog_v1 ORDER BY used DESC,rowid DESC LIMIT -1 OFFSET 30000)');cache.commit()
            except sqlite3.Error:pass
            if hits:notes.append(f'Cache: {hits} recursos reaproveitados sem reler imagens.')
        return found[:MAX_ASSETS],notes,total
    finally:
        if cache:cache.close()


def safe_component(s):
    s=re.sub(r'[^a-zA-Z0-9_.-]','_',s).strip('. ')[:100] or 'recurso'
    if s.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}:s='_'+s
    return s


def output_rel(a,extension):
    # Explicit destination path plus offset and unique container fingerprint;
    # manual import is always possible, never silently overwrite same basename.
    digest=hashlib.sha256(repr(a.key[:2]).encode()).hexdigest()[:10]
    path=[safe_component(x) for x in PurePosixPath(a.loc.relative.replace('\\','/')).parts if x not in ('.','..','/')]
    if len(path)>7:path=path[-7:]
    return Path(*path[:-1],path[-1]+'_'+digest,f'{safe_component(a.name)}_{a.offset:08X}{extension}')


def extraction_rel(a,extension):
    # Short, distinct paths are important on Windows (MAX_PATH). Keep the
    # member name recognizable and hash its full identity to avoid collisions.
    container=Path(a.loc.relative.replace('\\','/')).name
    digest=hashlib.sha256(repr(a.key).encode()).hexdigest()[:16]
    return Path(f'{safe_component(container)[:32]}_{safe_component(a.name)[:40]}_{digest}{extension}')


def describe(a):return dict(container=a.loc.relative,archive=str(a.loc.path) if a.loc.zip_index>=0 else None,path=str(a.loc.path),entry=a.loc.zip_name,offset=a.offset,member=a.name,ordinal=a.ordinal,codec=a.codec,width=a.width,height=a.height,mips=a.mips,identity=a.identity)


def export_assets(assets,dest,as_png=False,progress=lambda *_:None):
    run=Path(tempfile.mkdtemp(prefix='EXTRACAO_',dir=dest));report=[]
    for i,a in enumerate(assets,1):
        progress(i,len(assets),a.label);item=describe(a)
        try:
            b=a.raw();ext='.dds' if b.startswith(b'DDS ') else '.png' if b.startswith(PNG) else Path(a.loc.relative).suffix.lower()
            if as_png:
                f=io.BytesIO();decode(b,allow_large=True).save(f,'PNG');b=f.getvalue();ext='.png'
            path=extraction_rel(a,ext);p=run/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);item.update(status='OK',output=path.as_posix(),derived=a.kind=='mib')
        except Exception as e:item.update(status='ERRO',error=str(e))
        report.append(item)
    (run/'RELATORIO.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');return run,report


def export_staged(items,dest,as_png=False,mode='contain',resolution='native',progress=lambda *_:None):
    """Extract staged manual results; automatic entries have no resolved reference yet."""
    # Distinct automatic and manual entries can share a physical resource. Do
    # not silently overwrite one in the output: export each through its own ID.
    run=Path(tempfile.mkdtemp(prefix='EXTRACAO_',dir=dest));report=[]
    for i,(src,ref) in enumerate(items,1):
        a=ref or src;progress(i,len(items),a.label);item=describe(a)
        try:
            b=src.raw()
            if ref is not None:
                old=ref.raw();d=parse_dds(old);sd=parse_dds(b)
                if not (resolution=='native' and d and sd and d==sd and len(old)==len(b)==d.length and b[:d.header_bytes]==old[:d.header_bytes]):
                    b,_,_,_=convert_resolution(decode(b,allow_large=True),old,mode,resolution)
            ext='.dds' if b.startswith(b'DDS ') else '.png' if b.startswith(PNG) else Path(src.loc.relative).suffix.lower()
            if as_png:
                f=io.BytesIO();decode(b,allow_large=True).save(f,'PNG');b=f.getvalue();ext='.png'
            path=extraction_rel(a,ext)
            if (run/path).exists():path=Path(f'{i:04d}_{path.name}')
            (run/path).write_bytes(b);item.update(status='OK',output=path.as_posix(),adapted=ref is not None)
        except Exception as e:item.update(status='ERRO',error=str(e))
        report.append(item)
    (run/'RELATORIO.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');return run,report


def adapt_pairs(pairs,dest,mode,progress=lambda *_:None,resolution='native'):
    run=Path(tempfile.mkdtemp(prefix='ADAPTADAS_',dir=dest));report=[];previous=None;im=None
    for i,(src,ref) in enumerate(pairs,1):
        progress(i,len(pairs),ref.label);item={'source':describe(src),'destination':describe(ref)}
        try:
            if src.key!=previous:im=decode(src.raw(),allow_large=True);previous=src.key
            b,s,status,notes=convert_resolution(im,ref.raw(),mode,resolution)
            if ref.kind=='mib':status='MIB_DDS_DERIVADO';notes.append('DDS derivado; use modo experimental para reinsercao MIB compativel.')
            path=output_rel(ref,s.ext);p=run/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            item.update(status=status,output=path.as_posix(),notes=notes,sha256=hashlib.sha256(b).hexdigest())
        except Exception as e:item.update(status='ERRO',error=str(e))
        report.append(item)
    (run/'RELATORIO.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');return run,report
