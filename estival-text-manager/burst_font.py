# -*- coding: utf-8 -*-
"""Burst Re:Newal font tables and LDS/DDS atlas editor.
Preserves every original glyph. Supports editing characters through transparent
PNG, with all edited sprites relocated to the *last RGBA8* page.
Not a generic DDS writer. Do not use with arbitrary DDS or other Senran games.
"""
from __future__ import annotations
from pathlib import Path
import copy, io, struct, hashlib, datetime, os, shutil, unicodedata
from PIL import Image

NAMES=('00','00a','01','02')
FONT_SUBDIR=Path('GameData/Localize/EN/system/font')

class FontError(Exception):pass

def key(ch):
    if len(ch)!=1 or ch in '\x00\n\r\t':raise FontError('Use um único caractere Unicode, sem controles.')
    buf=ch.encode('utf-8')
    if len(buf)>4:raise FontError('UTF-8 acima de 4 bytes não suportado.')
    return int.from_bytes(buf,'big')

def to_char(raw):
    try:return raw.to_bytes(max(1,(raw.bit_length()+7)//8),'big').decode('utf-8')
    except UnicodeError:return None

def sha(b):return hashlib.sha256(b).hexdigest()

def parse_bin(data):
    if len(data)<32:raise FontError('BIN pequeno demais.')
    groups,cell_w,cell_h,count=struct.unpack_from('<4I',data)
    if not (1<=groups<=64 and 1<=count<=50000 and 1<=cell_w<=512):raise FontError('BIN não reconhecido.')
    start=16+16*groups
    if len(data)!=start+56*count:raise FontError('Tamanho BIN inválido para a tabela de 56 bytes.')
    gr=[struct.unpack_from('<4I',data,16+16*i) for i in range(groups)]
    recs=[bytearray(data[start+i*56:start+(i+1)*56]) for i in range(count)]
    if sum(n for a,b,idx,n in gr)!=count:raise FontError('Somatório dos grupos inválido.')
    return {'cell_w':cell_w,'cell_h':cell_h,'groups':groups,'ranges':gr,'records':recs}

def code(rec):return struct.unpack_from('<I',rec,4)[0]
def page(rec):return struct.unpack_from('<I',rec,8)[0]
def uv(rec):return struct.unpack_from('<4f',rec,28)

def write_bin(font):
    recs=font['records'];groupcount=font['groups']
    # Keep original group partition sizes as far as possible by grouping codes by
    # original boundary end. This preserves the number of texture index groups.
    old=[x[1] for x in font['ranges']]
    recs=sorted(recs,key=code)
    chunks=[[] for _ in range(groupcount)]
    for rec in recs:
        value=code(rec)
        idx=next((i for i,end in enumerate(old) if value<=end),groupcount-1)
        chunks[idx].append(rec)
    # Do not allow holes or empty groups: original ranges may contain gaps;
    # keep a valid table of monotonically increasing keys.
    for i,chunk in enumerate(chunks):
        if not chunk:raise FontError('Grupo de fonte vazio; operação cancelada.')
    newgr=[];idx=0
    for chunk in chunks:
        start,end=code(chunk[0]),code(chunk[-1]);newgr.append((start,end,idx,len(chunk)));idx+=len(chunk)
    payload=bytearray(struct.pack('<4I',groupcount,font['cell_w'],font['cell_h'],len(recs)))
    for x in newgr: payload+=struct.pack('<4I',*x)
    for chunk in chunks:
        for r in chunk:payload+=r
    assert len(payload)==16+16*groupcount+56*len(recs)
    test=parse_bin(bytes(payload))
    assert sorted(code(r) for r in test['records'])==sorted(code(r) for r in recs)
    return bytes(payload)

def parse_lds(data):
    if len(data)<32:raise FontError('LDS incompleto.')
    header_size,n,total=struct.unpack_from('<3I',data)
    if header_size!=12+4*n or total!=len(data) or not (1<=n<=128):raise FontError('Cabeçalho LDS não reconhecido.')
    offsets=[struct.unpack_from('<I',data,12+4*i)[0] for i in range(n)]
    if offsets[0]!=0 or offsets!=sorted(set(offsets)):
        raise FontError('Índice LDS inválido.')
    sections=[data[header_size+offsets[i]:header_size+(offsets[i+1] if i+1<n else len(data)-header_size)] for i in range(n)]
    if not all(d.startswith(b'DDS ') for d in sections):raise FontError('Páginas DDS inválidas.')
    return sections

def write_lds(sections):
    n=len(sections);head=12+4*n;tot=head+sum(map(len,sections))
    out=bytearray(struct.pack('<3I',head,n,tot));offset=0
    for p in sections:
        out+=struct.pack('<I',offset);offset+=len(p)
    for p in sections:out+=p
    return bytes(out)

def dds_image(dds):
    with Image.open(io.BytesIO(dds)) as im:return im.convert('RGBA')

def rgba_dds(dds, img):
    if dds[:4]!=b'DDS ' or len(dds)<128:
        raise FontError('Cabeçalho DDS inválido.')
    dx10=dds[84:88]==b'DX10'
    if dx10:
        if len(dds)<148 or int.from_bytes(dds[128:132],'little') not in (28,29):
            raise FontError('Formato DDS DX10 não é RGBA8 (28/29).')
    else:
        # DDS antigos do Estival: BGRA8 sem extensão DX10, máscaras explícitas.
        masks=struct.unpack_from('<4I',dds,92)
        bits=struct.unpack_from('<I',dds,88)[0]
        if bits!=32 or masks!=(0x00ff0000,0x0000ff00,0x000000ff,0xff000000):
            raise FontError('DDS legado desconhecido: somente BGRA8 suportado.')
    w,h=img.size
    if w!=struct.unpack_from('<I',dds,16)[0]:
        raise FontError('Largura da página não pode mudar automaticamente.')
    header=bytearray(dds[:148] if dx10 else dds[:128])
    struct.pack_into('<I',header,12,h)
    struct.pack_into('<I',header,20,w*4)
    payload=img.convert('RGBA').tobytes() if dx10 else img.convert('RGBA').tobytes('raw','BGRA')
    result=bytes(header)+payload
    # Verify image bytes and header through the public Pillow decoder.
    with Image.open(io.BytesIO(result)) as check:
        check.load()
        if check.convert('RGBA').size!=(w,h):raise FontError('DDS reconstruído com dimensões erradas.')
    return result

class BurstFont:
    def __init__(self, bin_data,lds_data,label='00'):
        self.name=label;self.initial_bin=bin_data;self.initial_lds=lds_data
        self.font=parse_bin(bin_data);self.sections=parse_lds(lds_data)
        self.base_images=[None]*len(self.sections)
        self.image=dds_image(self.sections[-1])
        self._index()
        # The untouched English font 01 ends in BC7; it is decoded for editing
        # and converted to RGBA8 on save using a valid RGBA page header.
        self.edits=[]
    def _rgba_template(self):
        last=self.sections[-1]
        if last[84:88]!=b'DX10':
            # Permite preservar o cabeçalho BGRA8 nativo do Estival.
            if struct.unpack_from('<I',last,88)[0]==32 and struct.unpack_from('<4I',last,92)==(0x00ff0000,0x0000ff00,0x000000ff,0xff000000):
                return last
        if last[84:88]==b'DX10' and int.from_bytes(last[128:132],'little') in (28,29):return last
        # The original Burst font 01 last page uses BC7 (DXGI 98); reuse a
        # trusted RGBA8 header from one of its existing other DDS pages.
        for p in self.sections[:-1]:
            if p[:4]==b'DDS ' and int.from_bytes(p[128:132],'little') in (28,29):
                if struct.unpack_from('<I',p,16)[0]==self.image.width:return p
        raise FontError('Não há DDS RGBA8 compatível para exportar esta fonte.')
    def _index(self):
        self.lookup={to_char(code(r)):r for r in self.font['records'] if to_char(code(r))}
        self.bycode={code(r):r for r in self.font['records']}
        if len(self.bycode)!=len(self.font['records']):raise FontError('Codes repetidos no BIN.')
    def _original_image(self,p):
        p=int(p)
        if p<1 or p>len(self.sections):raise FontError('Página não disponível: '+str(p))
        if p==len(self.sections):return self.image
        if self.base_images[p-1] is None:self.base_images[p-1]=dds_image(self.sections[p-1])
        return self.base_images[p-1]
    def get_sprite(self,ch):
        rec=self.lookup.get(ch)
        if rec is None:raise FontError(f'Caractere ausente: {ch!r}')
        # Some original char flags contain virtual page bits. Only 0xFFFF section is physical.
        p=page(rec)&0xffff
        src=self._original_image(p);u0,u1,v0,v1=uv(rec)
        r=[round(u0*src.width),round(v0*src.height),round(u1*src.width),round(v1*src.height)]
        if r[2]<=r[0] or r[3]<=r[1]:raise FontError('UV inválida: '+repr(ch))
        return src.crop(tuple(r))
    def add_or_replace(self,ch,sprite,base_char=None,allow_replace=False):
        key(ch)
        exists=ch in self.lookup
        if exists and not allow_replace:raise FontError('O caractere já existe; use a função de substituir.')
        if not exists and base_char not in self.lookup:raise FontError('Selecione uma letra-modelo já existente.')
        ref=self.lookup[ch if exists else base_char]
        target_w=round((uv(ref)[1]-uv(ref)[0])*self._original_image(page(ref)&0xffff).width)
        target_h=round((uv(ref)[3]-uv(ref)[2])*self._original_image(page(ref)&0xffff).height)
        if target_w<=0 or target_h<=0:raise FontError('Glifo-modelo sem dimensões válidas.')
        if target_w!=target_h:
            # For multi-page resources the original atlas can be differently sized;
            # use physical pixel glyph square to avoid a stretched rectangle.
            target_h=target_w
        # Some reference sprites are implicit masks with no actual visual glyph.
        sprite=sprite.convert('RGBA')
        if sprite.size!=(target_w,target_h):sprite=sprite.resize((target_w,target_h),Image.Resampling.LANCZOS)
        pos=self._find_free(target_w)
        if pos is None:
            self._grow_last_page()
            pos=self._find_free(target_w)
        if pos is None:raise FontError('Sem espaço livre seguro na página final. Não foi alterado.')
        x,y=pos
        self.image.paste(sprite,(x,y))
        nr=bytearray(ref)
        struct.pack_into('<I',nr,4,key(ch))
        struct.pack_into('<I',nr,8,len(self.sections))
        w,h=self.image.size
        struct.pack_into('<4f',nr,28,x/w,(x+target_w)/w,y/h,(y+target_h)/h)
        if exists:
            self.font['records'].remove(ref)
        self.font['records'].append(nr)
        self._index()
        self.edits.append(ch)
        return pos
    def _find_free(self,sp_size):
        # This game uses equally spaced cells with a two-pixel margin in its atlas;
        # do not overwrite an existing glyph merely because its bitmap is blank.
        pitch=sp_size+2
        W,H=self.image.size
        reserved=[]
        for r in self.font['records']:
            if (page(r)&0xffff)!=len(self.sections):continue
            u0,u1,v0,v1=uv(r)
            reserved.append((round(u0*W),round(v0*H),round(u1*W),round(v1*H)))
        for y in range(0,H-sp_size+1,pitch):
            for x in range(0,W-sp_size+1,pitch):
                # treat any non-empty pixel or existing UV as occupied
                if any(x<right+1 and x+sp_size>left-1 and y<bottom+1 and y+sp_size>top-1
                       for left,top,right,bottom in reserved):continue
                crop=self.image.getchannel('A').crop((x,y,x+sp_size,y+sp_size))
                if crop.getbbox() is None:return x,y
        return None
    def _grow_last_page(self):
        W,H=self.image.size
        if H>=512:raise FontError('Atlas final cheio (máximo seguro V5: altura 512).')
        if H not in (128,256):raise FontError('Expansão deste tamanho de atlas ainda não foi testada.')
        newer=Image.new('RGBA',(W,512))
        newer.paste(self.image,(0,0))
        p=len(self.sections)
        # Re-scale UV normalized to the *old* height for every glyph physically
        # referencing the modified DDS page; leave all earlier pages untouched.
        for rec in self.font['records']:
            if page(rec)&0xffff==p:
                u0,u1,v0,v1=uv(rec)
                struct.pack_into('<4f',rec,28,u0,u1,v0*H/512,v1*H/512)
        self.image=newer
    def save_bytes(self):
        if not self.edits and self.image.size==dds_image(self.sections[-1]).size:
            return self.initial_bin,self.initial_lds
        sections=list(self.sections)
        sections[-1]=rgba_dds(self._rgba_template(),self.image)
        return write_bin(self.font),write_lds(sections)
    def commit_game(self,root,check_disk=True):
        root=Path(root).resolve();base=root/FONT_SUBDIR
        binpath=base/f'binary_win_{self.name}.bin';ldspath=base/f'fontImage_win_{self.name}.lds'
        if not binpath.is_file() or not ldspath.is_file():raise FontError('Arquivos da fonte não encontrados.')
        if check_disk and (binpath.read_bytes()!=self.initial_bin or ldspath.read_bytes()!=self.initial_lds):
            raise FontError('Arquivos modificados fora do editor. Reabra a fonte antes de salvar.')
        newbin,newlds=self.save_bytes()
        trial=BurstFont(newbin,newlds,self.name)
        if sorted(trial.bycode)!=sorted(self.bycode):raise FontError('Falha de validação da tabela.')
        stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backups=base/f'BACKUP_FONTES_GERENCIADOR_{stamp}'
        counter=2
        while backups.exists():backups=base/f'BACKUP_FONTES_GERENCIADOR_{stamp}_{counter}';counter+=1
        backups.mkdir(parents=True)
        targets=[(binpath,self.initial_bin,newbin),(ldspath,self.initial_lds,newlds)]
        for p,old,new in targets:(backups/p.name).write_bytes(old)
        try:
            for p,old,new in targets:
                tmp=p.with_name(p.name+'.temp_senran')
                tmp.write_bytes(new);os.replace(tmp,p)
            for p,old,new in targets:
                if p.read_bytes()!=new:raise FontError('Falha de verificação da gravação '+p.name)
        except Exception:
            for p,old,new in targets:p.write_bytes(old)
            raise
        self.initial_bin=newbin;self.initial_lds=newlds
        return backups

def load_from_game(root,name):
    if name not in NAMES:raise FontError('Fonte desconhecida.')
    folder=Path(root)/FONT_SUBDIR
    return BurstFont((folder/f'binary_win_{name}.bin').read_bytes(),(folder/f'fontImage_win_{name}.lds').read_bytes(),name)


def commit_fonts_atomically(root, fonts):
    """Write several changed Burst fonts with one backup and rollback boundary.

    The caller must prepare the fonts in memory. No writes occur until every
    reconstructed BIN/LDS is validated and all disk originals are rechecked.
    """
    root=Path(root).resolve();base=root/FONT_SUBDIR
    if not fonts:raise FontError('Nenhuma fonte para salvar.')
    transactions=[]
    for f in fonts:
        if f.name not in NAMES:raise FontError('Fonte desconhecida no lote.')
        binpath=base/f'binary_win_{f.name}.bin';ldspath=base/f'fontImage_win_{f.name}.lds'
        oldbin,oldlds=f.initial_bin,f.initial_lds
        if not binpath.is_file() or not ldspath.is_file():raise FontError('Arquivo original ausente: '+f.name)
        if binpath.read_bytes()!=oldbin or ldspath.read_bytes()!=oldlds:
            raise FontError('Arquivo alterado no disco. Reabra as fontes antes de gravar.')
        if not f.edits:continue
        newbin,newlds=f.save_bytes()
        trial=BurstFont(newbin,newlds,f.name)
        if sorted(trial.bycode)!=sorted(f.bycode):raise FontError('Falha de validação da fonte '+f.name)
        # Every original code point remains present, and every requested code is mapped.
        if not set(code(r) for r in parse_bin(oldbin)['records']).issubset(set(trial.bycode)):
            raise FontError('Perda de códigos originais na fonte '+f.name)
        transactions.extend([(binpath,oldbin,newbin),(ldspath,oldlds,newlds)])
    if not transactions:return None
    stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    backups=base/f'BACKUP_FONTES_PRESETS_{stamp}'
    suffix=2
    while backups.exists():
        backups=base/f'BACKUP_FONTES_PRESETS_{stamp}_{suffix}';suffix+=1
    backups.mkdir(parents=True)
    for p,old,new in transactions:(backups/p.name).write_bytes(old)
    written=[]
    try:
        for p,old,new in transactions:
            if p.read_bytes()!=old:raise FontError('Alteração externa durante gravação: '+p.name)
            tmp=p.with_name(p.name+'.temp_senran')
            tmp.write_bytes(new);os.replace(tmp,p);written.append((p,old))
        for p,old,new in transactions:
            if p.read_bytes()!=new:raise FontError('Verificação falhou: '+p.name)
    except Exception:
        for p,old in written:p.write_bytes(old)
        for p,old,new in transactions:
            p.with_name(p.name+'.temp_senran').unlink(missing_ok=True)
        raise
    for f in fonts:
        for p,old,new in transactions:
            if p.name==f'binary_win_{f.name}.bin':f.initial_bin=new
            elif p.name==f'fontImage_win_{f.name}.lds':f.initial_lds=new
    return backups
