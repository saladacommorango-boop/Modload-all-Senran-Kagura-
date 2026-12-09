# -*- coding: utf-8 -*-
"""Editor universal de DDS embutidos nos CATs de Estival/Burst.

V25 beta segura: scanner de qualquer pasta CAT + DDS (incl. DX10), substituicao
in-place de tamanho identico com backup, e preparacao experimental de DDS HD.
AUMENTO DE RESOLUCAO NAO E REINSERIDO: exige repacker CAT especifico.
"""
from __future__ import annotations
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
import hashlib
import io
import json
import mmap
import os
import shutil
import struct
import tempfile
import uuid
import gzip
import json
from datetime import datetime

try:
    from PIL import Image, ImageTk
except ImportError:
    Image = None
    ImageTk = None

# Formato, tamanho de bloco; em DX10 o prefixo tem 148 bytes.
DX10_FORMATS = {
    71: ('BC1',8), 72: ('BC1_SRGB',8), 74: ('BC2',16), 75: ('BC2_SRGB',16),
    77: ('BC3',16), 78: ('BC3_SRGB',16), 80: ('BC4',8), 81: ('BC4_SNORM',8),
    83: ('BC5',16), 84: ('BC5_SNORM',16), 95: ('BC6H',16), 96: ('BC6H_SF16',16),
    98: ('BC7',16), 99: ('BC7_SRGB',16),
}
LEGACY = {'DXT1':8,'DXT3':16,'DXT5':16,'ATI1':8,'ATI2':16,'BC4U':8,'BC5U':16}
MAX_PIXELS = 16384 * 16384
MAX_REPLACE_BYTES = 512 * 1024 * 1024


class TextureError(ValueError):
    pass


@dataclass(frozen=True)
class DDSInfo:
    length: int
    width: int
    height: int
    fmt: str
    mips: int
    header_bytes: int
    dxgi: int | None = None


def parse_dds(buf, offset=0):
    """Detecta DDS 2D comum, inclusive FourCC DX10; rejeita arrays e cubemaps.

    Nao assume que 'DDS ' e sempre textura; tambem valida o cabecalho e o payload.
    """
    try:
        if offset < 0 or offset + 128 > len(buf) or buf[offset:offset+4] != b'DDS ':
            return None
        if struct.unpack_from('<I',buf,offset+4)[0]!=124 or struct.unpack_from('<I',buf,offset+76)[0]!=32:
            return None
        height,width=struct.unpack_from('<II',buf,offset+12)
        mips=struct.unpack_from('<I',buf,offset+28)[0] or 1
        if not (1 <= width <= 16384 and 1 <= height <= 16384 and 1 <= mips <= 15):
            return None
        if width*height>MAX_PIXELS or struct.unpack_from('<I',buf,offset+112)[0] & 0x0000FE00:
            return None  # cubemap / volume, requer implementacao especifica
        fourcc=buf[offset+84:offset+88]
        head=128; dxgi=None; pixel_bits=0
        if fourcc==b'DX10':
            if offset+148>len(buf):return None
            dxgi,resource_dim,misc_flag,array_size,misc2=struct.unpack_from('<IIIII',buf,offset+128)
            if resource_dim!=3 or array_size!=1 or misc_flag & 0x4:return None
            if dxgi in DX10_FORMATS:
                fmt,block=DX10_FORMATS[dxgi]
            elif dxgi in (28,29,87,91):
                fmt=f'DX10_RGBA8_{dxgi}';block=None;pixel_bits=4
            else:return None
            head=148
        elif fourcc in (b'DXT1',b'DXT3',b'DXT5',b'ATI1',b'ATI2',b'BC4U',b'BC5U'):
            fmt=fourcc.decode('ascii');block=LEGACY[fmt]
        elif fourcc==b'\0\0\0\0':
            bits=struct.unpack_from('<I',buf,offset+88)[0]
            if bits not in (8,16,24,32):return None
            fmt=f'RGB{bits}';block=None;pixel_bits=bits//8
        else:return None
        total=head
        for i in range(mips):
            w=max(1,width>>i);h=max(1,height>>i)
            total+=(((w+3)//4)*((h+3)//4)*block) if block else w*h*pixel_bits
        if offset+total>len(buf):return None
        return DDSInfo(total,width,height,fmt,mips,head,dxgi)
    except (struct.error,IndexError,ValueError):
        return None


def dds_from_png_exact(png_bytes, original):
    """Usa o compressor Pillow e todas as mips, sem mudar tamanho de CAT."""
    if Image is None:raise TextureError('Pillow indisponivel: instale Pillow para PNG.')
    old=parse_dds(original)
    if old is None:raise TextureError('DDS original invalido.')
    if old.fmt not in ('DXT1','DXT3','DXT5'):
        raise TextureError('PNG automatico requer DXT1/3/5. Para '+old.fmt+', importe DDS no formato original.')
    if not png_bytes.startswith(b'\x89PNG\r\n\x1a\n'):
        raise TextureError('O arquivo nao e PNG valido.')
    with Image.open(io.BytesIO(png_bytes)) as im:
        im.load();img=im.convert('RGBA')
    if img.size!=(old.width,old.height):
        raise TextureError('Tamanho '+str(img.size)+' nao corresponde ao original '+str((old.width,old.height))+'. Use PREPARAR HD somente para exportar.')
    payload=bytearray(original[:128])
    for i in range(old.mips):
        size=(max(1,old.width>>i),max(1,old.height>>i))
        resized=img if i==0 else img.resize(size,Image.Resampling.LANCZOS)
        out=io.BytesIO();resized.save(out,format='DDS',pixel_format=old.fmt)
        comp=out.getvalue(); got=parse_dds(comp)
        if got is None or got.width!=size[0] or got.height!=size[1] or got.fmt!=old.fmt:
            raise TextureError(f'Pillow nao gerou DXT valido no mip {i}.')
        payload+=comp[128:]
    result=bytes(payload)
    if len(result)!=len(original) or parse_dds(result)!=old:
        raise TextureError('Imagem recomposta nao cabe no DDS original.')
    return result


