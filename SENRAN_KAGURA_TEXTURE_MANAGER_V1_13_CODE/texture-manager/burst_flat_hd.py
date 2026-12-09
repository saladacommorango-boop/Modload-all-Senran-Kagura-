# -*- coding: utf-8 -*-
"""Burst V73: reconstrução e fusão seletiva de CAT plano indexado, inclusive PNG nativo.

Base original obrigatória. Aceita DDS e PNG diretamente como membros, seguindo
o modelo do CAT convidado real. Nunca converte PNG a DDS obrigatoriamente.
Não reinterpreta wrappers nem altera o jogo.
A relação observada do campo 0x320 é o comprimento indexado da tabela,
NÃO o comprimento total menos 0x400, como era exigido anteriormente.
"""
from __future__ import annotations
from pathlib import Path
import hashlib
import mmap
import struct
from functools import lru_cache
import zlib
from estival_cat_hd_probe import parse_estival, dds_info, FormatError

MAX_SOURCE = 128 * 1024 * 1024
MAX_RESULT = 256 * 1024 * 1024
MAX_DDS = 128 * 1024 * 1024
MAX_PNG = 128 * 1024 * 1024
MAX_MEMBERS = 16384
SIZE_FIELDS = ((0x10, 0x100), (0x118, 0x200), (0x210, 0x300))
PNG_MAGIC = b'\x89PNG\r\n\x1a\n'


def _u32(b, pos):
    return struct.unpack_from('<I', b, pos)[0]


def _set(b, pos, val):
    if not 0 <= val < (1 << 32):
        raise FormatError('Campo u32 acima do limite durante reconstrução HD')
    struct.pack_into('<I', b, pos, val)


def validate_flat(b, *, guest=False):
    """Confirma índice e campos *existentes*, antes de aceitar qualquer gravação."""
    if not (0x520 <= len(b) <= MAX_RESULT):
        raise FormatError('CAT plano fora dos limites para inspeção HD')
    idx = parse_estival(b)
    if not (1 <= len(idx.members) <= MAX_MEMBERS):
        raise FormatError('Quantidade de membros fora do limite')
    if idx.offsets[0] != 0 or len(set(m.name.casefold() for m in idx.members)) != len(idx.members):
        raise FormatError('Nomes duplicados ou offsets sem início zero')
    for at, base in SIZE_FIELDS:
        if _u32(b, at) != len(b) - base:
            raise FormatError(f'Campo de tamanho 0x{at:X} inválido')
    # O campo é o total de bytes dos membros, sem o padding de fim de arquivo.
    field320 = _u32(b, 0x320)
    # O CAT original acompanha o fim indexado. Editores externos podem ajustar
    # o campo pelo incremento de tamanho ALINHADO, incluindo até 255 bytes de
    # padding final extra. Aceitamos isso somente para importação/validação da
    # saída; nunca para transformar um CAT convidado na referência original.
    slack = field320 - idx.end_relative
    if (slack != 0 and not guest) or not 0 <= slack <= 255:
        raise FormatError('Campo 0x320 não validado para este perfil Burst')
    if idx.table_length != 12 + 4*len(idx.members):
        raise FormatError('Índice com campos adicionais não reconhecidos')
    if any(b[idx.table_at + 12 + 4*len(idx.members):idx.data_at]):
        raise FormatError('Metadados desconhecidos na tabela de offsets')
    if idx.data_at + idx.end_relative > len(b):
        raise FormatError('Membros fora do arquivo')
    trailer = b[idx.data_at+idx.end_relative:]
    if len(trailer) > 4096 or any(trailer):
        raise FormatError('Rodapé desconhecido ou dados após o fim dos membros')
    # O perfil observado tem padding ao múltiplo de 0x100. Não presumir que
    # todos os CATs seguem essa convenção: aceitar qualquer tamanho válido.
    return idx


def _png_size(blob, *, allow_trailing=False):
    """Valida estrutura E fluxo comprimido PNG, sem converter a textura.

    A V73 verificava CRCs mas nao testava IDAT/zlib. Um PNG com deflate
    danificado e CRC atualizado podia ser instalado em CATs. A saida preserva
    exatamente os bytes de origem depois que todas as verificacoes passam.
    """
    if len(blob)>MAX_PNG or not blob.startswith(PNG_MAGIC):
        return None
    pos=8
    image=None
    expected=None
    z=None
    total=0
    filter_offsets=[]
    filter_index=0
    seen_idat=False
    ended_idat=False
    while pos + 12 <= len(blob):
        n=struct.unpack_from('>I',blob,pos)[0]
        tag=blob[pos+4:pos+8]
        end=pos+12+n
        if n>MAX_PNG or end>len(blob):return None
        if (zlib.crc32(blob[pos+4:end-4]) & 0xffffffff) != struct.unpack_from('>I',blob,end-4)[0]:
            return None
        if pos==8:
            if tag!=b'IHDR' or n!=13:return None
            w,h,depth,kind,cm,filter_method,interlace=struct.unpack_from('>IIBBBBB',blob,pos+8)
            legal={0:(1,2,4,8,16),2:(8,16),3:(1,2,4,8),4:(8,16),6:(8,16)}
            channels={0:1,2:3,3:1,4:2,6:4}
            if not (1<=w<=4096 and 1<=h<=4096 and w*h<=4096*4096):return None
            if depth not in legal.get(kind,()) or cm!=0 or filter_method!=0 or interlace not in (0,1):return None
            bits=channels[kind]*depth
            if not interlace:
                expected=h*(1+(w*bits+7)//8)
            else:
                # Adam7: somar as linhas compactadas de cada subimagem.
                passes=((0,0,8,8),(4,0,8,8),(0,4,4,8),(2,0,4,4),
                        (0,2,2,4),(1,0,2,2),(0,1,1,2))
                expected=0
                for x0,y0,dx,dy in passes:
                    pw=max(0,(w-x0+dx-1)//dx)
                    ph=max(0,(h-y0+dy-1)//dy)
                    if pw and ph: expected+=ph*(1+(pw*bits+7)//8)
            if expected>MAX_PNG:return None
            # Verifica códigos de filtro PNG (0..4) a cada linha, mesmo
            # quando os IDAT são divididos em chunks arbitrários.
            # Não guarda os pixels nem os scanlines completos na memória.
            row_pos=0
            if interlace:
                for x0,y0,dx,dy in passes:
                    pw=max(0,(w-x0+dx-1)//dx)
                    ph=max(0,(h-y0+dy-1)//dy)
                    if pw and ph:
                        stride=1+(pw*bits+7)//8
                        for _ in range(ph):
                            filter_offsets.append(row_pos)
                            row_pos+=stride
            else:
                stride=1+(w*bits+7)//8
                filter_offsets=list(range(0,expected,stride))
                row_pos=len(filter_offsets)*stride
            if row_pos!=expected:return None
            image=(w,h)
            z=zlib.decompressobj()
        elif tag==b'IHDR':
            return None
        if tag==b'IDAT':
            if ended_idat:return None
            seen_idat=True
            payload=memoryview(blob)[pos+8:end-4]
            try:
                for start in range(0,len(payload),65536):
                    data=payload[start:start+65536]
                    while data:
                        part=z.decompress(data,min(1048576,expected-total+1))
                        part_start=total
                        total+=len(part)
                        if total>expected:return None
                        while filter_index<len(filter_offsets) and filter_offsets[filter_index]<total:
                            loc=filter_offsets[filter_index]-part_start
                            if loc<0 or part[loc]>4:return None
                            filter_index+=1
                        data=z.unconsumed_tail
                        if z.eof and data:return None
            except zlib.error:
                return None
        elif seen_idat:
            ended_idat=True
        if tag==b'IEND':
            if n!=0 or not seen_idat or (not allow_trailing and end!=len(blob)):return None
            try:
                extra=z.flush()
            except zlib.error:
                return None
            if (extra or not z.eof or z.unused_data or z.unconsumed_tail or
                total!=expected or filter_index!=len(filter_offsets)):
                return None
            return image,end
        # Um chunk critico desconhecido pode mudar a interpretacao da imagem.
        if tag not in (b'IHDR',b'PLTE',b'IDAT',b'IEND') and not (tag[0]&32):
            return None
        pos=end
    return None


def verify_new_dds_header(blob, info):
    """Exige um cabeçalho DDS 2D coerente para novas DDS com mipmaps.

    A contagem de níveis e o tamanho do payload, sozinhos, não garantem que
    APIs gráficas reconheçam uma textura com mipmaps. Não altera os bytes do
    arquivo do usuário: recusa inconsistências com uma explicação específica.
    Preserva a tolerância da V75 a DDS antigas com apenas um mipmap.
    """
    if info['mips'] <= 1:
        return
    flags = _u32(blob, 8)
    required_flags = 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000
    if (flags & required_flags) != required_flags:
        raise FormatError('DDS com vários mipmaps sem flags obrigatórias no cabeçalho')
    caps = _u32(blob, 108)
    if (caps & (0x1000 | 0x8 | 0x400000)) != (0x1000 | 0x8 | 0x400000):
        raise FormatError('DDS com vários mipmaps sem DDSCAPS_TEXTURE/COMPLEX/MIPMAP')
    caps2 = _u32(blob, 112)
    if caps2 & (0xFE00 | 0x200000):
        raise FormatError('DDS de cubemap/volume não é compatível com CAT plano 2D')
    # Para blocos BC/DXT, o primeiro nível é armazenado em blocos de 4x4.
    block_size = (8 if info['format'] in ('DXT1', 'BC1', 'BC1_sRGB', 'BC4', 'BC4_SNORM')
                  else 16 if info['format'] in ('DXT3','DXT5','BC2','BC2_sRGB',
                                               'BC3','BC3_sRGB','BC5','BC5_SNORM',
                                               'BC6H','BC6H_SF16','BC7','BC7_sRGB')
                  else None)
    if block_size is not None:
        if not flags & 0x80000:
            raise FormatError('DDS BC/DXT com mipmaps sem flag DDSD_LINEARSIZE')
        expected = ((info['width'] + 3)//4) * ((info['height'] + 3)//4) * block_size
        if _u32(blob, 20) != expected:
            raise FormatError('DDS com tamanho linear incorreto no cabeçalho; '
                              f'esperado {expected} bytes no primeiro mip')
        if not _u32(blob, 80) & 0x4:
            raise FormatError('DDS BC/DXT sem flag FOURCC no pixel format')


@lru_cache(maxsize=128)
def _native_member_locations(path, size, mtime_ns):
    """Cache somente de offsets/nomes, invalidado por tamanho e modificação."""
    data=Path(path).read_bytes()
    idx=validate_flat(data)
    return frozenset((m.start,m.name) for m in idx.members)


def can_preserve_png_in_flat_cat(asset):
    """Prova que o DDS selecionado é membro direto de CAT plano conhecido.

    Apenas arquivos dentro do limite legado de reconstrução por realocação;
    nunca supor que uma DDS encontrada numa subestrutura é membro plano.
    """
    try:
        path=Path(asset.cat).resolve()
        stat=path.stat()
        if stat.st_size > MAX_SOURCE:
            return False
        locations=_native_member_locations(str(path),stat.st_size,stat.st_mtime_ns)
        return (asset.offset,asset.internal_name) in locations
    except (OSError, ValueError, FormatError, AttributeError):
        return False


def indexed_png_members(path):
    """Lê PNGs diretos de CAT convidado, por nome interno; não exibe pixels."""
    path=Path(path)
    if path.stat().st_size>MAX_SOURCE:
        return []
    found=[]
    # V81: mapear o CAT sem manter outra cópia integral na memória. Apenas
    # recursos PNG reconhecidos são copiados e colocados no spool de imagens.
    with path.open('rb') as fp, mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ) as data:
        idx=validate_flat(data,guest=True)
        for member in idx.members:
            if data[member.start:member.start+8]!=PNG_MAGIC:
                continue
            blob=data[member.start:member.end]
            info=_png_size(blob,allow_trailing=True)
            if info is None:continue
            (width,height),n=info
            if len(blob)-n>4096 or any(blob[n:]):continue
            found.append({'name':member.name,'width':width,'height':height,
                          'bytes':blob[:n], 'member_ordinal':member.ordinal})
    return found


def repack_burst_flat(original, replacements):
    """Reconstitui CAT plano (até 128/256 MiB) e verifica todos os membros.

    replacements: {offset_dds_original: bytes_dds_ou_png}. Somente membros de
    DDS diretas; um PNG válido pode substituir o membro DDS e continua PNG.
    Membros não selecionados são copiados sem alteração.
    """
    if not replacements:
        raise FormatError('Nenhuma textura para reconstrução')
    if len(original)>MAX_SOURCE:
        raise FormatError('CAT original acima do limite HD (128 MiB)')
    idx=validate_flat(original)
    allowed={m.start:m for m in idx.members}
    if set(replacements)-set(allowed):
        raise FormatError('Offsets de DDS não correspondem aos membros indexados do original')
    newmembers=[]
    changed={}
    for member in idx.members:
        blob=original[member.start:member.end]
        if member.start not in replacements:
            newmembers.append(blob)
            continue
        old=dds_info(blob)
        if (old is None or old['length']>len(blob) or
            len(blob)-old['length']>4096 or any(blob[old['length']:])):
            raise FormatError(member.name+': DDS original não direta ou com sufixo desconhecido')
        candidate=replacements[member.start]
        if not isinstance(candidate,bytes):
            raise FormatError(member.name+': textura modificada deve ser bytes')
        new_format = None
        if candidate.startswith(PNG_MAGIC):
            parsed_png=_png_size(candidate)
            if parsed_png is None:
                raise FormatError(member.name+': PNG malformado (chunks, CRC ou resolução)')
            (w,h),actual_length=parsed_png
            if actual_length != len(candidate):
                raise FormatError(member.name+': PNG com dados extras após IEND')
            if (w<old['width'] or h<old['height'] or
                w*old['height']!=h*old['width']):
                raise FormatError(member.name+': resolução PNG menor ou proporção alterada')
            # O PNG deve ser mantido exatamente como no CAT modificado de
            # referência. Não recompactar nem alterar bytes de transparência.
            new_format='PNG'
            new_dimensions=(w,h)
        else:
            new=dds_info(candidate)
            if not new or new['length']!=len(candidate) or len(candidate)>MAX_DDS:
                raise FormatError(member.name+': DDS nova inválida ou acima de 128 MiB')
            # V75: CAT plano indexa bytes e offsets, nao uma quantidade fixa
            # de mipmaps. Uma DDS 4K pode conter 13 niveis embora a DDS
            # original de 1024 px tenha apenas um. Exigir igualdade da contagem
            # recusava texturas estruturadas corretamente (caso real V74).
            # Mantemos o mesmo codec e conferimos integralmente o payload,
            # os limites e o numero maximo de mipmaps conforme a resolucao.
            if new['format'] != old['format']:
                raise FormatError(
                    member.name+': compressão DDS diferente ('+
                    old['format']+' -> '+new['format']+'); '
                    'somente troca de mipmaps dentro do mesmo codec é permitida')
            max_mips = max(new['width'], new['height']).bit_length()
            if not 1 <= new['mips'] <= max_mips:
                raise FormatError(
                    member.name+': quantidade de mipmaps incompatível com resolução '
                    f'{new["width"]}x{new["height"]} '
                    f'({new["mips"]}, máximo {max_mips})')
            verify_new_dds_header(candidate, new)
            if (new['width']<old['width'] or new['height']<old['height'] or
                new['width']*old['height']!=new['height']*old['width']):
                raise FormatError(member.name+': resolução menor ou proporção alterada')
            new_format=new['format']
            new_dimensions=(new['width'],new['height'])
        if candidate==blob[:old['length']]:
            newmembers.append(blob)
            continue
        updated=candidate+blob[old['length']:]
        newmembers.append(updated)
        changed[member.name]={'old':(old['width'],old['height']),
                              'new':new_dimensions,
                              'source_format':old['format'],'member_format':new_format,
                              'mips_original':old['mips'],
                              'mips_new':(new['mips'] if new_format!='PNG' else None)}
    if not changed:raise FormatError('Não existem alterações binárias nas DDS aceitas')
    # Reutilizar bytes de prefixo e membros intactos; nenhum campo desconhecido é editado.
    out=bytearray(original[:idx.data_at])
    offsets=[]
    for block in newmembers:
        offsets.append(len(out)-idx.data_at)
        out.extend(block)
        if len(out)>MAX_RESULT:
            raise FormatError('CAT reconstruído ultrapassa 256 MiB')
    stop=len(out)-idx.data_at
    old_tail=original[idx.data_at+idx.end_relative:]
    out.extend(old_tail)
    # Preserva convenção de alinhamento observada nos CATs múltiplos de 256.
    if len(original)%256==0:
        out.extend(b'\0' * ((-len(out))%256))
    if len(out)>MAX_RESULT:raise FormatError('CAT reconstruído ultrapassa 256 MiB')
    _set(out,idx.table_at+8,stop)
    for i,off in enumerate(offsets): _set(out,idx.table_at+12+4*i,off)
    for pos,base in SIZE_FIELDS: _set(out,pos,len(out)-base)
    _set(out,0x320,len(out)-(len(original)-_u32(original,0x320)))
    result=bytes(out)
    newidx=validate_flat(result,guest=True)
    if ([m.name for m in newidx.members] != [m.name for m in idx.members] or
        len(newidx.members)!=len(idx.members)):
        raise FormatError('Índice divergiu após reconstrução')
    for oldm,newm,block in zip(idx.members,newidx.members,newmembers):
        if result[newm.start:newm.end]!=block:
            raise FormatError(oldm.name+': membro divergiu após reconstrução')
    if result[newidx.data_at+newidx.end_relative:][:len(old_tail)] != old_tail:
        raise FormatError('Padding original alterado após reconstrução')
    # Prova de que somente os campos explícitos mudaram no índice/cabeçalho.
    oldhead=bytearray(original[:idx.data_at]);newhead=bytearray(result[:idx.data_at])
    allowed_fields=[*SIZE_FIELDS,(0x320,0),(idx.table_at+8,0)]
    allowed_fields += [(idx.table_at+12+4*i,0) for i in range(len(idx.members))]
    for pos,_ in allowed_fields:
        newhead[pos:pos+4]=oldhead[pos:pos+4]
    if oldhead!=newhead:
        raise FormatError('Cabeçalho não reconhecido foi modificado')
    report={'profile':'Burst CAT plano indexado / DDS ou PNG nativo / realocação V73',
            'original_bytes':len(original),'result_bytes':len(result),
            'sha256_original':hashlib.sha256(original).hexdigest(),
            'sha256_result':hashlib.sha256(result).hexdigest(),
            'changed_members':changed, 'members_preserved':len(idx.members)-len(changed)}
    return result,report



def _recover_flat_replacements(original: bytes, modified: bytes):
    """Recupera SOMENTE membros realmente modificados de um CAT reconstruído.

    Não confia em offsets ou cabeçalhos de terceiros. O candidato inteiro deve
    ser byte a byte reproduzível por repack_burst_flat a partir do mesmo original.
    Assim duas versões HD podem ser fundidas por nome de membro, em vez de tentar
    mesclar seus cabeçalhos binários (o que corromperia offsets).
    """
    if len(original) > MAX_SOURCE or len(modified) > MAX_RESULT:
        raise FormatError('CAT fora dos limites da fusão HD')
    old = validate_flat(original)
    new = validate_flat(modified, guest=True)
    if (old.table_at != new.table_at or old.data_at != new.data_at or
        len(old.members) != len(new.members) or
        [m.name for m in old.members] != [m.name for m in new.members]):
        raise FormatError('Índice dos CATs reconstruídos diverge do original')
    patches = {}
    for a, b in zip(old.members, new.members):
        left = original[a.start:a.end]
        right = modified[b.start:b.end]
        if left == right:
            continue
        original_dds = dds_info(left)
        if original_dds is None:
            raise FormatError(a.name+': membro original não é DDS direta')
        if original_dds['length'] > len(left):
            raise FormatError(a.name+': tamanho da DDS original inválido')
        if right.startswith(PNG_MAGIC):
            # CATs reais incluem padding de alinhamento APOS a textura,
            # sem fazer parte do PNG. A igualdade do sufixo logo abaixo
            # prova que esses bytes foram preservados do DDS original.
            png = _png_size(right, allow_trailing=True)
            if png is None:
                raise FormatError(a.name+': PNG reconstruído inválido')
            actual_length = png[1]
        else:
            info = dds_info(right)
            if info is None:
                raise FormatError(a.name+': membro reconstruído não é DDS/PNG')
            actual_length = info['length']
        # Apenas a textura pode mudar: bytes de padding/sufixo ficam intactos.
        if right[actual_length:] != left[original_dds['length']:]:
            raise FormatError(a.name+': sufixo original foi modificado')
        patches[a.start] = right[:actual_length]
    if not patches:
        if modified != original:
            raise FormatError('Cabeçalho diferente sem DDS modificada')
        return {}
    expected, _ = repack_burst_flat(original, patches)
    if expected != modified:
        raise FormatError('CAT modificado não é reconstruível pelo perfil Burst plano')
    return patches


def merge_repacked_burst_flat(original: bytes, previous: bytes, incoming: bytes):
    """Funde duas versões HD do MESMO CAT original por textura e não por byte.

    Recusa mudanças incompatíveis na mesma DDS/PNG. Não mexe em bytes fora dos
    membros ou em campos não reconhecidos. Retorna o CAT validado resultante.
    """
    first = _recover_flat_replacements(original, previous)
    second = _recover_flat_replacements(original, incoming)
    merged = dict(first)
    for offset, payload in second.items():
        if offset in merged and merged[offset] != payload:
            raise FormatError('Duas importações HD alteram o mesmo membro de maneiras diferentes')
        merged[offset] = payload
    if not merged:
        return original
    result, _ = repack_burst_flat(original, merged)
    return result
