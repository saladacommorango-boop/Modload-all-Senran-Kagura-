# -*- coding: utf-8 -*-
"""Leitor e reconstrutor estrito de GXT indexado (DDS diretas dentro do GXT).

Implementacao independente usando a descricao publica dos campos GXT:
 tamanho do cabecalho, quantidade, tamanho do container, offsets relativos
 ao fim do cabecalho. Na duvida, NAO grava.
"""
from __future__ import annotations
from dataclasses import dataclass
import struct

from estival_cat_hd_probe import dds_info, FormatError

MAX_GXT_RESOURCE_COUNT = 4096
MAX_GXT_HEADER = 1024*1024
MAX_TRAILING_PADDING = 4096

@dataclass(frozen=True)
class GXTEntry:
    ordinal:int
    start:int
    end:int
    dds_length:int
    width:int
    height:int
    fmt:str
    mips:int
    editable:bool
    reason:str

@dataclass(frozen=True)
class GXTLayout:
    header_size:int
    resource_count:int
    total_size:int
    size_mode:str
    offsets:tuple[int,...]
    entries:tuple[GXTEntry,...]
    tail:bytes


def _u32(b,off):return struct.unpack_from('<I', b, off)[0]


def parse_gxt_member(b:bytes, *, max_resource_padding=MAX_TRAILING_PADDING):
    """GXT reconhecido somente com 1+ DDS direta, indice/tamanho completos.

    Retorna None se o membro nao comprovar esse formato. Todos os offsets
    devem apontar para intervalos nao sobrepostos; nenhuma heuristica
    permissiva de 'procurar DDS e atualizar qualquer inteiro'.
    """
    if len(b)<28:return None
    head,count,size=struct.unpack_from('<III',b,0)
    if not (16<=head<=min(MAX_GXT_HEADER,len(b)) and
            1<=count<=MAX_GXT_RESOURCE_COUNT and head>=12+4*count):return None
    candidates=[]
    for mode,extent in (('absolute',size),('data_only',head+size)):
        if head<extent<=len(b) and len(b)-extent<=MAX_TRAILING_PADDING and not any(b[extent:]):
            candidates.append((mode,extent))
    # A origem precisa determinar SEM AMBIGUIDADE como o campo size e codificado.
    # 'absolute' e 'data_only' podem coincidir apenas em circunstancias estranhas.
    if len(candidates)!=1:return None
    mode,total=candidates[0]
    try: offsets=struct.unpack_from('<'+'I'*count,b,12)
    except struct.error:return None
    if offsets[0]!=0 or not all(offsets[i]<offsets[i+1] for i in range(count-1)):
        return None
    if offsets[-1]>=total-head:return None
    entries=[];dds_count=0
    for i,rel in enumerate(offsets):
        start=head+rel
        end=head+(offsets[i+1] if i+1<count else total-head)
        if end<=start or end>total:return None
        blob=b[start:end]
        dds=dds_info(blob)
        if dds and dds['length']<=len(blob):
            trailing=blob[dds['length']:]
            editable=len(trailing)<=max_resource_padding and not any(trailing)
            if editable:dds_count+=1
            entry=GXTEntry(i,start,end,dds['length'],dds['width'],dds['height'],dds['format'],dds['mips'],editable,
                           '' if editable else 'DDS com bytes extras ou sufixo não nulo')
        else:
            entry=GXTEntry(i,start,end,0,0,0,'',0,False,'Entrada GXT não começa com uma DDS conhecida')
        entries.append(entry)
    if not dds_count:return None
    return GXTLayout(head,count,total,mode,tuple(offsets),tuple(entries),b[total:])


def repack_gxt_member(original:bytes, replacements:dict[int,bytes], *, max_resource_padding=MAX_TRAILING_PADDING):
    layout=parse_gxt_member(original,max_resource_padding=max_resource_padding)
    if not layout:raise FormatError('GXT indexado não reconhecido ou cabeçalho ambíguo')
    if not replacements:raise FormatError('Nenhuma entrada GXT solicitada')
    for n,new in replacements.items():
        if not isinstance(n,int) or n<0 or n>=layout.resource_count:
            raise FormatError('Índice de recurso GXT inválido')
        slot=layout.entries[n]
        if not slot.editable:raise FormatError(f'GXT #{n}: {slot.reason}')
        di=dds_info(new)
        if not di or di['length']!=len(new) or di['format']!=slot.fmt:
            raise FormatError(f'GXT #{n}: DDS incompatível')
        if (di['width']<slot.width or di['height']<slot.height or
            di['width']*slot.height!=di['height']*slot.width):
            raise FormatError(f'GXT #{n}: proporção ou resolução incompatível')
    # Alinhamento inferido APENAS dos offsets anteriores; no minimo 1.
    observed=(*layout.offsets,layout.total_size-layout.header_size)
    align=next((a for a in (256,128,64,32,16,8,4,1)
                if all(v%a==0 for v in observed)),1)
    out=bytearray(original[:layout.header_size]);new_offsets=[];total=0
    for slot in layout.entries:
        new_offsets.append(total)
        if slot.ordinal in replacements:
            body=replacements[slot.ordinal]
            body+=b'\0'*(-len(body)%align)
        else:
            body=original[slot.start:slot.end]
        out.extend(body);total+=len(body)
        if total>0xffffffff:raise FormatError('GXT: offsets acima de 32 bits')
    new_extent=layout.header_size+total
    if new_extent>0xffffffff:raise FormatError('GXT: tamanho acima de 32 bits')
    struct.pack_into('<I',out,8,new_extent if layout.size_mode=='absolute' else total)
    for i,rel in enumerate(new_offsets):struct.pack_into('<I',out,12+4*i,rel)
    # Padding do proprio membro sera estabelecido pelo repacker externo CAT.
    fresh=bytes(out)
    again=parse_gxt_member(fresh,max_resource_padding=max_resource_padding)
    if again is None or again.resource_count!=layout.resource_count:
        raise FormatError('GXT reconstruído falhou validação dos índices')
    for old_entry,new_entry in zip(layout.entries,again.entries):
        b0=original[old_entry.start:old_entry.end]
        b1=fresh[new_entry.start:new_entry.end]
        if old_entry.ordinal in replacements:
            src=replacements[old_entry.ordinal]
            if not b1.startswith(src) or not new_entry.editable:
                raise FormatError(f'GXT #{old_entry.ordinal}: DDS substituída não confere')
        elif b0!=b1:
            raise FormatError(f'GXT #{old_entry.ordinal}: recurso intacto foi alterado')
    return fresh
