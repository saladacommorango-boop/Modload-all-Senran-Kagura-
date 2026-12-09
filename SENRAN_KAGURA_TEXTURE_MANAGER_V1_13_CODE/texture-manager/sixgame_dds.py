"""Additional DDS layouts for the four new profiles; legacy parser stays intact.
Lengths are computed from documented DXGI surface geometry. No unknown layout is guessed.
"""
import struct
from generic_texture_manager import parse_dds as legacy_parse, DDSInfo, DX10_FORMATS, LEGACY

# Block-compressed typeless formats use the same byte geometry as typed variants.
_EXTRA_BLOCK={70:('BC1_TYPELESS',8),73:('BC2_TYPELESS',16),76:('BC3_TYPELESS',16),79:('BC4_TYPELESS',8),82:('BC5_TYPELESS',16),94:('BC6H_TYPELESS',16),97:('BC7_TYPELESS',16)}
# Ordinary non-planar, tightly packed color formats. Depth/video/packed planar formats are excluded.
_EXTRA_PIXEL={1:16,2:16,3:16,4:16,5:12,6:12,7:12,8:12,9:8,10:8,11:8,12:8,13:8,14:8,15:8,16:8,17:8,18:8,23:4,24:4,25:4,26:4,27:4,30:4,31:4,32:4,33:4,34:4,35:4,36:4,37:4,38:4,39:4,41:4,42:4,43:4,48:2,49:2,50:2,51:2,52:2,53:2,54:2,56:2,57:2,58:2,59:2,60:1,61:1,62:1,63:1,64:1,65:1,85:2,86:2,88:4,89:4,90:4,92:4,93:4,115:2}

def parse_dds(buf,offset=0):
    try:
        if offset<0 or offset+128>len(buf) or buf[offset:offset+4]!=b'DDS ':return None
        if struct.unpack_from('<I',buf,offset+112)[0]&0x200000:return None # volume
        if struct.unpack_from('<I',buf,offset+24)[0]>1:return None
        got=legacy_parse(buf,offset)
        if got is not None:return got
        if offset+148>len(buf) or buf[offset+84:offset+88]!=b'DX10':return None
        if struct.unpack_from('<I',buf,offset+4)[0]!=124 or struct.unpack_from('<I',buf,offset+76)[0]!=32:return None
        h,w=struct.unpack_from('<II',buf,offset+12);mips=struct.unpack_from('<I',buf,offset+28)[0] or 1
        if not(1<=w<=16384 and 1<=h<=16384 and 1<=mips<=min(15,max(w,h).bit_length())):return None
        if struct.unpack_from('<I',buf,offset+112)[0]&0xfe00:return None
        fmt,dim,misc,n,_=struct.unpack_from('<5I',buf,offset+128)
        if dim!=3 or misc&4 or n!=1:return None
        if fmt in _EXTRA_BLOCK:name,block=_EXTRA_BLOCK[fmt];pixel=0
        elif fmt in _EXTRA_PIXEL:name='DX10_'+str(fmt);block=0;pixel=_EXTRA_PIXEL[fmt]
        else:return None
        pitch=struct.unpack_from('<I',buf,offset+20)[0];flags=struct.unpack_from('<I',buf,offset+8)[0]
        if pixel and flags&8 and pitch not in (0,w*pixel):return None # padded row layout unknown
        total=148+sum(surface_bytes(name,fmt,max(1,w>>i),max(1,h>>i)) for i in range(mips))
        if offset+total>len(buf):return None
        return DDSInfo(total,w,h,name,mips,148,fmt)
    except (ValueError,IndexError,struct.error,OverflowError):return None

def surface_bytes(name,dxgi,w,h):
    block=LEGACY.get(name) or DX10_FORMATS.get(dxgi,('',0))[1] or _EXTRA_BLOCK.get(dxgi,('',0))[1]
    if block:return ((w+3)//4)*((h+3)//4)*block
    pixel=_EXTRA_PIXEL.get(dxgi) if dxgi is not None else None
    if not pixel:
        if name.startswith('RGB'):pixel=int(name[3:])//8
        elif name.startswith('DX10_RGBA8_'):pixel=4
        else:raise ValueError('Unknown DDS surface size')
    return w*h*pixel

def preview_mip(data,max_size):
    info=parse_dds(data)
    if info is None:raise ValueError('DDS invalid or unsupported')
    level=0
    while level+1<info.mips and (max(1,info.width>>level)>max_size[0]*2 or max(1,info.height>>level)>max_size[1]*2):level+=1
    w,h=max(1,info.width>>level),max(1,info.height>>level);n=surface_bytes(info.fmt,info.dxgi,w,h)
    offset=info.header_bytes+sum(surface_bytes(info.fmt,info.dxgi,max(1,info.width>>i),max(1,info.height>>i)) for i in range(level))
    header=bytearray(data[:info.header_bytes]);struct.pack_into('<II',header,12,h,w);struct.pack_into('<I',header,28,1);struct.pack_into('<I',header,8,struct.unpack_from('<I',header,8)[0]&~0x20000);struct.pack_into('<I',header,108,(struct.unpack_from('<I',header,108)[0]&~0x400008)|0x1000)
    block=info.fmt in LEGACY or info.dxgi in DX10_FORMATS or info.dxgi in _EXTRA_BLOCK
    struct.pack_into('<I',header,20,n if block else n//h)
    # Only the preview header gets a typed equivalent; actual export retains the original.
    typed={70:71,73:74,76:77,79:80,82:83,94:95,97:98,27:28,90:87,92:88}
    if info.dxgi in typed:struct.pack_into('<I',header,128,typed[info.dxgi])
    return bytes(header)+data[offset:offset+n]
