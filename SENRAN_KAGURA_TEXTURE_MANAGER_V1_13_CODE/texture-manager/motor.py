"""Standalone, reference-based 2D texture conversion; no container or game writes."""
from __future__ import annotations
import hashlib, io, json, struct, tempfile, shutil, warnings
from pathlib import Path
from dataclasses import dataclass, replace
from PIL import Image, ImageOps

MAX_FILE = 128 * 1024 * 1024
MAX_SIDE = 4096
MAX_INPUT_SIDE = 8192
MAX_INPUT_PIXELS = 64 * 1024 * 1024
MAX_BATCH = 256
DDS_MAGIC = b'DDS '
PNG_MAGIC = b'\x89PNG\r\n\x1a\n'
# Only codecs with validated local encoder paths. No guessing of signed, array,
# volume, cubemap or padded surface layout.
LEGACY = {b'DXT1': ('DXT1', 8), b'DXT3': ('DXT3', 16), b'DXT5': ('DXT5', 16)}
DXGI = {71: ('DXT1', 8, 'BC1_UNORM'),72: ('DXT1', 8, 'BC1_SRGB'),
        74: ('DXT3',16,'BC2_UNORM'),75: ('DXT3',16,'BC2_SRGB'),
        77: ('DXT5',16,'BC3_UNORM'),78: ('DXT5',16,'BC3_SRGB')}
RGBA_MASK = (0xff,0xff00,0xff0000,0xff000000)
BGRA_MASK = (0xff0000,0xff00,0xff,0xff000000)

class TextureError(ValueError): pass

def require(ok, msg):
    if not ok: raise TextureError(msg)

def read(path):
    path = Path(path)
    require(path.is_file() and path.stat().st_size <= MAX_FILE, 'Arquivo ausente ou acima de 128 MiB.')
    with path.open('rb') as f: b=f.read(MAX_FILE+1)
    require(len(b)<=MAX_FILE,'Arquivo acima de 128 MiB.')
    return b

def u32(b, off): return struct.unpack_from('<I', b, off)[0]

def dimensions(w,h):
    require(1 <= w <= MAX_SIDE and 1 <= h <= MAX_SIDE, 'Limite: 4096 pixels por eixo.')

@dataclass(frozen=True)
class Spec:
    kind: str
    width: int
    height: int
    codec: str
    mips: int
    header: int = 0
    block: int = 0
    order: str = ''
    encoder: str = ''
    alpha_mode: int = 0
    @property
    def size(self): return (self.width,self.height)
    @property
    def ext(self): return '.'+self.kind.lower()
    def sizes(self):
        for i in range(self.mips): yield max(1,self.width>>i),max(1,self.height>>i)
    def level_bytes(self,w,h): return ((w+3)//4)*((h+3)//4)*self.block if self.block else w*h*4
    @property
    def length(self): return self.header+sum(self.level_bytes(w,h) for w,h in self.sizes()) if self.kind=='DDS' else None
    def label(self): return f'{self.width} x {self.height} | {self.codec} | {self.mips} mip(s)'

def dds_spec(b):
    require(len(b)>=128 and b[:4]==DDS_MAGIC and u32(b,4)==124 and u32(b,76)==32,'Cabecalho DDS invalido.')
    w,h=u32(b,16),u32(b,12);dimensions(w,h)
    mips=u32(b,28) or 1;require(1<=mips<=max(w,h).bit_length(),'Mipmaps invalidos.')
    require(u32(b,112)==0 and u32(b,24)<=1,'Cubemap, volume ou superficie especial nao suportada.')
    four=b[84:88];flags=u32(b,80);header=128;block=0;order='';encoder='';alpha_mode=0
    if four in LEGACY:
        require(flags&4,'FourCC invalido.');encoder,block=LEGACY[four];codec=encoder
    elif four==b'DX10':
        require(flags&4 and len(b)>=148,'DDS DX10 incompleto.')
        dx,dim,misc,n,alpha_mode=struct.unpack_from('<5I',b,128)
        require(dim==3 and misc==0 and n==1,'DDS DX10: apenas textura 2D individual.')
        require(alpha_mode in (0,1,2,3),'Modo alfa DX10 desconhecido.')
        header=148
        if dx in DXGI:encoder,block,codec=DXGI[dx]
        elif dx in (28,29,87,91,88,93):
            order={28:'RGBA',29:'RGBA',87:'BGRA',91:'BGRA',88:'BGRX',93:'BGRX'}[dx];codec=f'{order}8 DXGI {dx}'
        else:raise TextureError(f'DXGI {dx} sem codificador validado.')
    elif four==b'\0'*4:
        require(flags&0x40 and u32(b,88)==32,'DDS RGB: apenas RGBA/BGRA de 32 bits sem padding.')
        masks=struct.unpack_from('<4I',b,92)
        if masks==RGBA_MASK and flags&1:order='RGBA'
        elif masks==BGRA_MASK and flags&1:order='BGRA'
        elif masks==RGBA_MASK[:3]+(0,) and not flags&1:order='RGBX'
        elif masks==BGRA_MASK[:3]+(0,) and not flags&1:order='BGRX'
        else:raise TextureError('Mascaras RGB nao suportadas.')
        codec=order+'8'
    else:raise TextureError('FourCC sem codificador validado: '+repr(four))
    spec=Spec('DDS',w,h,codec,mips,header,block,order,encoder,alpha_mode)
    require(len(b)==spec.length,'DDS truncado, padding extra ou layout nao suportado.')
    if not block:
        # Some Shinovi GXT wrappers use DDSD_LINEARSIZE instead of DDSD_PITCH.
        # Accept only exact tightly packed surface size, never unknown padding.
        header_flags=u32(b,8);pitch=u32(b,20)
        require(pitch in (0,w*4) or (header_flags&0x80000 and not header_flags&8 and pitch==w*h*4),'DDS com pitch/padding desconhecido.')
    return spec

def input_dimensions(w,h):
    require(1 <= w <= MAX_INPUT_SIDE and 1 <= h <= MAX_INPUT_SIDE and w*h <= MAX_INPUT_PIXELS, 'Entrada acima do limite de 8192 pixels / 64 MP.')

def decode(b, allow_large=False):
    check = input_dimensions if allow_large else dimensions
    # Some Pillow builds do not decode DX10 sRGB BC1/2/3 even though the
    # compressed blocks are identical to the legacy codec. Normalize only
    # a temporary copy for preview/reading; the exported DDS header is intact.
    spec=None
    if b.startswith(DDS_MAGIC):
        require(len(b)>=128,'DDS incompleto.');check(u32(b,16),u32(b,12))
        try:spec=dds_spec(b)
        except TextureError:pass  # other source codecs may be decoded by Pillow
        if spec and spec.order:
            order='BGRA' if spec.order.startswith('BG') else 'RGBA'
            im=Image.frombytes('RGBA',spec.size,b[spec.header:spec.header+spec.level_bytes(*spec.size)],'raw',order)
            if spec.order.endswith('X') or spec.alpha_mode==3:im.putalpha(255)
            if spec.alpha_mode==2:im=Image.frombytes('RGBa',im.size,im.tobytes()).convert('RGBA')
            return im
        if spec and spec.header==148 and spec.encoder:
            head=bytearray(b[:128]);head[84:88]=spec.encoder.encode('ascii');b=bytes(head)+b[148:]
    with warnings.catch_warnings():
        warnings.simplefilter('error',Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(b)) as im:
            check(*im.size)
            require(getattr(im,'n_frames',1)==1,'Use uma imagem estatica.')
            im.load();im=im.convert('RGBA')
    if spec and spec.alpha_mode==2:im=Image.frombytes('RGBa',im.size,im.tobytes()).convert('RGBA')
    if spec and spec.alpha_mode==3:im.putalpha(255)
    return im

def reference(b):
    if b.startswith(DDS_MAGIC): return dds_spec(b)
    require(b.startswith(PNG_MAGIC),'Referencia deve ser DDS ou PNG original exportado.')
    # Pillow's RGB conversion of high bit-depth and palette data is not an
    # exact representation of that format, so only these four modes are allowed.
    require(len(b)>=33 and b[24]==8,'PNG de referencia: apenas 8 bits por canal.')
    with Image.open(io.BytesIO(b)) as im:
        dimensions(*im.size);require(im.format=='PNG' and getattr(im,'n_frames',1)==1,'PNG nao estatico.')
        require(im.mode in ('RGB','RGBA','L','LA') and 'transparency' not in im.info,'PNG de paleta/transparencia especial nao suportado como destino.')
        spec=Spec('PNG',*im.size,im.mode,1);im.verify();return spec

def resize(im, size, mode):
    require(mode in ('strict','stretch','crop','contain'),'Modo de ajuste invalido.')
    if im.size==size:return im.copy()
    if mode=='strict':require(im.width*size[1]==im.height*size[0],'Proporcoes diferentes. Escolha Esticar ou Recortar explicitamente.')
    if mode=='crop':return ImageOps.fit(im,size,method=Image.Resampling.LANCZOS)
    if mode=='contain':
        fitted=ImageOps.contain(im,size,method=Image.Resampling.LANCZOS)
        out=Image.new('RGBA',size,(0,0,0,0));out.paste(fitted,((size[0]-fitted.width)//2,(size[1]-fitted.height)//2));return out
    return im.resize(size,Image.Resampling.LANCZOS)

def pixels_for_spec(im, spec):
    # Respect explicit opaque or premultiplied DX10 alpha modes. DDS formats
    # without an alpha channel also lose alpha by definition.
    if spec.alpha_mode==3 or spec.order.endswith('X'):
        im=im.copy();im.putalpha(255)
    elif spec.alpha_mode==2:
        im=im.convert('RGBa')
        # reinterpret premultiplied bytes rather than un-premultiplying them
        im=Image.frombytes('RGBA',im.size,im.tobytes())
    return im

def encode_level(im,spec):
    im=pixels_for_spec(im,spec)
    if spec.block:
        out=io.BytesIO();im.save(out,'DDS',pixel_format=spec.encoder);encoded=out.getvalue();e=dds_spec(encoded)
        require(e.encoder==spec.encoder and e.size==im.size and e.mips==1,'Codificador DDS retornou formato incorreto.')
        payload=encoded[e.header:]
    else:
        # RGBX/BGRX reserved byte set to 255, matching typical opaque surface.
        payload=im.tobytes('raw', 'BGRA' if spec.order.startswith('BG') else 'RGBA')
    require(len(payload)==spec.level_bytes(*im.size),'Tamanho de mipmap incorreto.');return payload

def convert(source, original, mode='strict'):
    spec=reference(original);im=resize(source,spec.size,mode)
    notes=[]
    if source.width*spec.height!=source.height*spec.width:notes.append('Proporcao alterada pelo modo '+mode+'. Confira UVs.')
    if source.size!=spec.size:notes.append(f'Redimensionada de {source.width}x{source.height} para {spec.width}x{spec.height}.')
    if spec.encoder=='DXT1':notes.append('DXT1/BC1: alfa de 1 bit (transparencia parcial pode mudar).')
    if spec.kind=='DDS':
        out=bytearray(original[:spec.header])
        for size in spec.sizes():
            level=im if size==im.size else im.resize(size,Image.Resampling.LANCZOS)
            out.extend(encode_level(level,spec))
        result=bytes(out)
        require(dds_spec(result)==spec and len(result)==len(original) and result[:spec.header]==original[:spec.header], 'DDS final nao corresponde a referencia.')
        # Decoder verifies base level; the exact length of each mip is checked above.
        require(decode(result).size==spec.size,'DDS final nao decodifica na dimensao esperada.')
        if spec.alpha_mode==2:notes.append('Alfa premultiplicado conforme cabecalho DX10.')
        if spec.alpha_mode==3 or spec.order.endswith('X'):notes.append('Destino opaco; alfa removido.')
        status='DDS_EXATO'
    else:
        out=io.BytesIO();im.convert(spec.codec).save(out,'PNG');result=out.getvalue();require(reference(result)==spec,'PNG final invalido.')
        notes.append('PNG: tamanho binario pode variar; se embutido, depende do reconstrutor do jogo.')
        if spec.codec in ('L','RGB'):notes.append('Destino sem alfa; transparencia removida.')
        status='PNG_VERIFICAR_CONTAINER'
    return result,spec,status,notes

def convert_resolution(source, original, mode='contain', resolution='native'):
    """HD keeps target aspect and codec. BC top-level dimensions must align to 4."""
    if resolution=='native':return convert(source,original,mode)
    spec=reference(original)
    require(resolution in ('source','1024','2048','4096'),'Modo HD invalido.')
    if resolution=='source':
        ratio=min(1,MAX_SIDE/max(source.size));w,h=(max(1,round(x*ratio)) for x in source.size)
    else:
        side=int(resolution);ratio=side/max(spec.size);w,h=(max(1,round(x*ratio)) for x in spec.size)
    if spec.block:w,h=(min(MAX_SIDE,max(4,((x+3)//4)*4)) for x in (w,h))
    dimensions(w,h)
    if (w,h)==spec.size:return convert(source,original,mode)
    new=replace(spec,width=w,height=h);require(new.mips<=max(w,h).bit_length(),'Resolucao insuficiente para mipmaps originais.')
    im=resize(source,new.size,mode);notes=[f'HD EXPERIMENTAL: {spec.width}x{spec.height} -> {w}x{h}. Pode fechar o jogo.']
    if new.kind=='DDS':
        out=bytearray(original[:spec.header]);struct.pack_into('<II',out,12,h,w);struct.pack_into('<I',out,20,new.level_bytes(w,h) if new.block else w*4)
        for size in new.sizes():out.extend(encode_level(im if size==im.size else im.resize(size,Image.Resampling.LANCZOS),new))
        result=bytes(out)
    else:
        out=io.BytesIO();im.convert(new.codec).save(out,'PNG');result=out.getvalue()
    require(reference(result)==new and decode(result).size==new.size,'Saida HD invalida.')
    return result,new,'HD_EXPERIMENTAL',notes


def export_root(path):
    for parent in path.parents:
        if parent.name.casefold()=='texturas_selecionadas':return parent
    return None

def batch(source_path, refs, dest, mode='strict', progress=lambda *_:None):
    source_path=Path(source_path).resolve();refs=[Path(p).resolve() for p in refs];dest=Path(dest).resolve()
    require(0<len(refs)<=MAX_BATCH,'Selecione de 1 a 256 referencias.')
    require(len(set(refs))==len(refs),'Referencias repetidas.')
    require(dest.is_dir(),'Selecione uma pasta de saida existente.')
    source_raw=read(source_path);source=decode(source_raw)
    # Unique output folder; never overwrite an original or an earlier result.
    run=Path(tempfile.mkdtemp(prefix='Adaptadas_',dir=dest));out=run/'Texturas_Selecionadas';out.mkdir()
    roots={export_root(p) for p in refs};common=next(iter(roots)) if len(roots)==1 and None not in roots else None
    report={'source':str(source_path),'source_sha256':hashlib.sha256(source_raw).hexdigest(),'source_size':list(source.size),'mode':mode,'reference_export_root':str(common) if common else None,'items':[]}
    try:
        for i,p in enumerate(refs,1):
            progress(i,len(refs),p.name);entry={'reference':str(p)}
            try:
                raw=read(p);result,spec,status,notes=convert(source,raw,mode)
                rel=p.relative_to(common).with_suffix(spec.ext) if common else Path(f'{i:03d}')/(p.stem+spec.ext)
                target=out/rel;require(not target.exists(),'Nome de saida duplicado.')
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb') as f:f.write(result)
                entry.update(status=status,output=str(target.relative_to(run)),spec=spec.label(),reference_size=len(raw),output_size=len(result),reference_sha256=hashlib.sha256(raw).hexdigest(),output_sha256=hashlib.sha256(result).hexdigest(),notes=notes)
            except Exception as e:entry.update(status='ERRO',error=str(e))
            report['items'].append(entry)
        (run/'RELATORIO.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        return run, report
    except BaseException:
        shutil.rmtree(run,ignore_errors=True);raise
