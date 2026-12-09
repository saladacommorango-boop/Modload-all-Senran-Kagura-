"""Synthetic regression tests; no game assets required."""
import io,struct,tempfile,time,unittest
from pathlib import Path
from PIL import Image,ImageDraw
from motor import *

def pattern(size):
    im=Image.new('RGBA',size,(35,100,180,255));d=ImageDraw.Draw(im);w,h=size;d.rectangle((0,0,w//2-1,h//2-1),fill=(240,60,35,255));d.rectangle((w//2,h//2,w-1,h-1),fill=(20,180,70,100));return im

def png(im):
    f=io.BytesIO();im.save(f,'PNG');return f.getvalue()

def dds(w,h,fmt='DXT5',mips=1,dxgi=None):
    im=pattern((w,h));f=io.BytesIO();im.save(f,'DDS',pixel_format=fmt);b=f.getvalue();head=bytearray(b[:128]);struct.pack_into('<I',head,28,mips if mips>1 else 0)
    if mips>1:struct.pack_into('<I',head,8,u32(head,8)|0x20000);struct.pack_into('<I',head,108,u32(head,108)|0x400008)
    if dxgi is not None:head[84:88]=b'DX10';head.extend(struct.pack('<5I',dxgi,3,0,1,0))
    for i in range(mips):
        f=io.BytesIO();im.resize((max(1,w>>i),max(1,h>>i))).save(f,'DDS',pixel_format=fmt);head.extend(f.getvalue()[128:])
    return bytes(head)

class Tests(unittest.TestCase):
    def check_exact(self,original,source):
        output,spec,status,notes=convert(source,original)
        self.assertEqual(status,'DDS_EXATO');self.assertEqual(reference(output),reference(original));self.assertEqual(output[:spec.header],original[:spec.header]);self.assertEqual(len(output),len(original));self.assertEqual(decode(output).size,spec.size);return output
    def test_large_source_two_sizes(self):
        source=pattern((4096,4096))
        for fmt,w in [('DXT1',1024),('DXT5',512)]:self.check_exact(dds(w,w,fmt),source)
    def test_mips_legacy_and_dx10(self):
        for fmt,dxgi in [('DXT1',71),('DXT1',72),('DXT3',74),('DXT3',75),('DXT5',77),('DXT5',78)]:
            for dx in (None,dxgi):self.check_exact(dds(32,16,fmt,6,dx),pattern((64,32)))
    def test_uncompressed(self):
        b=io.BytesIO();pattern((16,16)).save(b,'DDS');self.check_exact(b.getvalue(),pattern((32,32)))
    def test_wrong_aspect(self):
        source=pattern((64,32));ref=dds(16,16)
        with self.assertRaises(TextureError):convert(source,ref)
        for mode in ('crop','stretch'):self.assertEqual(reference(convert(source,ref,mode)[0]).size,(16,16))
    def test_png(self):
        b,s,st,notes=convert(pattern((64,64)),png(pattern((32,32))));self.assertEqual(st,'PNG_VERIFICAR_CONTAINER');self.assertEqual(s.size,(32,32))
    def test_reject_invalid(self):
        b=dds(16,16);self.assertRaises(TextureError,reference,b[:-1]);self.assertRaises(TextureError,reference,b+b'\0');v=bytearray(b);v[84:88]=b'BAD!';self.assertRaises(TextureError,reference,bytes(v));v=bytearray(b);struct.pack_into('<I',v,112,0x200);self.assertRaises(TextureError,reference,bytes(v));self.assertRaises(TextureError,decode,png(Image.new('RGBA',(4097,1))))
    def test_batch_and_paths(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'random_name.png';src.write_bytes(png(pattern((64,64))));base=root/'Texturas_Selecionadas';a=base/'GameData/A.cat/offset_00000100.dds';b=base/'GameData/B.cat/offset_00000100.dds';bad=base/'bad.dds'
            for p in (a,b):p.parent.mkdir(parents=True);p.write_bytes(dds(16 if p==a else 32,16 if p==a else 32))
            bad.write_bytes(b'bad');before=[p.read_bytes() for p in (src,a,b,bad)];run,report=batch(src,[a,b,bad],root);self.assertEqual([i['status'] for i in report['items']],['DDS_EXATO','DDS_EXATO','ERRO']);self.assertTrue((run/'Texturas_Selecionadas'/a.relative_to(base)).is_file());self.assertTrue((run/'Texturas_Selecionadas'/b.relative_to(base)).is_file());self.assertEqual([p.read_bytes() for p in (src,a,b,bad)],before);r2,_=batch(src,[a],root);self.assertNotEqual(run,r2)

if __name__=='__main__':unittest.main(verbosity=2)
