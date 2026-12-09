"""Synthetic Shinovi PC CAT/GXT and ModLoad regression tests."""
import struct, tempfile, unittest, zipfile, json
from pathlib import Path
from TESTAR import dds
from TESTAR_MODLOAD import colored, write, verify_zip
from cat_texture_identity import indexed_resources
from catalogo import scan
from auto_target import resolve_members
from mod_texture import Base, export_mod, materialize_mod

def pad(b):return b+b'\0'*(-len(b)%64)
def gxt(data):return pad(struct.pack('<4I',16,1,len(data)+16,0)+data)
def cat(items,packed):
    n=len(items);names=pad(''.join(('GXT,conv1,' if i==0 else ',,')+name+'\n' if packed else 'GXT,conv,'+name+'\n' for i,(name,_) in enumerate(items)).encode())
    if packed:
        head=pad(struct.pack('<3I',64,64+len(names),0xffffffff));offs=[];data=b''
        for _,b in items:offs.append(len(data));data+=b
        t=12+4*n;return pad(head+names+struct.pack(f'<{n+3}I',t,n,t+len(data),*offs)+data)
    hsize=((4*(n+2)+63)//64)*64;off=hsize+len(names);offs=[];data=b''
    for _,b in items:offs.append(off+len(data));data+=gxt(b)
    return pad(struct.pack(f'<{n+2}I',hsize,*offs,0xffffffff))+names+data

def mixed_cat():
    # Synthetic mixed-resource candidate, not copied from a game CAT.
    names=pad(b'GMD,conv,model\nGXT,conv,head\nGXT,conv1,skin\n,,eyes\n')
    a=dds(16,16);b=dds(8,8,'DXT5');t=20
    blocks=[pad(b'opaque model bytes'),gxt(dds(32,32)),pad(struct.pack('<5I',t,2,t+len(a)+len(b),0,len(a))+a+b)]
    pos=64+len(names);offs=[]
    for block in blocks:offs.append(pos);pos+=len(block)
    return pad(struct.pack('<5I',64,*offs,0xffffffff))+names+b''.join(blocks)

class ShinoviTests(unittest.TestCase):
    def test_two_layouts(self):
        for packed in (True,False):
            b=cat([('a',dds(32,32)),('b',dds(16,16,'DXT5'))],packed);a=indexed_resources(b);self.assertEqual([x.name for x in a],['a','b']);bad=bytearray(b);bad[a[0].offset:a[0].offset+4]=b'BAD!';self.assertFalse(indexed_resources(bad))
    def test_mixed_groups(self):
        raw=mixed_cat();r=indexed_resources(raw);self.assertEqual([a.name for a in r],['head','skin','eyes']);self.assertTrue(all(a.automatic for a in r))
        # Corrupt a group offset; the new structural parser must not guess.
        bad=bytearray(raw);struct.pack_into('<I',bad,8,999);self.assertFalse(indexed_resources(bad))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);f=write(p/'game'/'2D'/'pl08_00_head.cat',raw);base=Base('Shinovi Versus',p/'game');a=scan([f])[0];self.assertEqual(len(a),3);self.assertTrue(all(x.identity=='CAT indexado' for x in a));src=scan([write(p/'source.png',colored(64,64))])[0][0];out=p/'mixed.zip';export_mod([(src,a[0])],base,out,'Mixed','1');res=verify_zip(out,base)['2D/pl08_00_head.cat'];self.assertNotEqual(res,raw);o=a[0].offset;e=o+a[0].length;self.assertEqual(res[:o],raw[:o]);self.assertEqual(res[e:],raw[e:]);self.assertEqual(f.read_bytes(),raw)
    def test_duplicates(self):
        for packed in (True,False):
            a=indexed_resources(cat([('a',dds(32,32)),('a',dds(16,16))],packed));self.assertEqual(len(a),2);self.assertTrue(all(not x.automatic for x in a))
    def test_rgb32_linear_size(self):
        from motor import reference,convert,decode
        from PIL import Image
        b=bytearray(128+16*16*4);struct.pack_into("<8I",b,0,0x20534444,124,0x81007,16,16,16*16*4,0,0);struct.pack_into("<9I",b,76,32,65,0,32,0xff0000,0xff00,0xff,0xff000000,4096)
        raw=bytes(b);out,*_=convert(Image.new("RGBA",(16,16),(200,10,30,150)),raw);self.assertEqual(out[:128],raw[:128]);self.assertEqual(decode(out).getpixel((0,0)),(200,10,30,150));struct.pack_into("<I",b,20,999)
        with self.assertRaises(ValueError):reference(bytes(b))
    def test_path_safety(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'2D').mkdir();b=Base('Shinovi Versus',p)
            for rel in ('model/a.bin','save/a.cat','model/modload/a.cat','cpk/a.cat','model/a.exe','a.cat','modload/a.cat','2D/a.dll','2D/../a.cat','font_unicode2/xx/a.bin','2D/a.cpk'):
                with self.assertRaises(ValueError):b.path(rel)
    def test_extended_character_path(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);root=p/'game';write(root/'SKShinoviVersus.exe',b'synthetic');raw=mixed_cat();rel='model/player/pl08_00_head.cat';f=write(root/rel,raw);base=Base('Shinovi Versus',root)
            a=scan([f])[0];src=scan([write(p/'source.png',colored(64,64))])[0][0]
            out=p/'character.zip';export_mod([(src,a[0])],base,out,'Character','1');res=verify_zip(out,base)[rel];o=a[0].offset;e=o+a[0].length
            self.assertNotEqual(res[o:e],raw[o:e]);self.assertEqual(res[:o],raw[:o]);self.assertEqual(res[e:],raw[e:]);self.assertEqual(f.read_bytes(),raw)
            folder,entries=materialize_mod(out,base,p);self.assertEqual((folder/rel).read_bytes(),res)
            loose=scan([write(p/'pl08_00_head.cat',raw)])[0][0];self.assertEqual(base.resolve(loose.loc),rel)
            write(root/'other/pl08_00_head.cat',raw);base=Base('Shinovi Versus',root)
            from mod_texture import DestinationPathError
            with self.assertRaises(DestinationPathError):base.resolve(loose.loc)
            base.bind_location(loose.loc,f);self.assertEqual(base.resolve(loose.loc),rel)
    def test_export_and_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);root=p/'game';raw=cat([('a',dds(32,32)),('b',dds(16,16,'DXT5'))],True);f=write(root/'2D/a.cat',raw);g=write(root/'sfx/b.cat',cat([('c',dds(16,16)),('d',dds(16,16))],False));h=write(root/'2D/x.gxt',gxt(dds(16,16)));base=Base('Shinovi Versus',root);a=scan([f,g,h])[0];src=scan([write(p/'new.png',colored(32,32))])[0][0];pairs=[(src,t) for t in a if t.name in ('a','c','x.gxt')];out=write(root/'modload/.keep',b'').parent/'test.zip';export_mod(pairs,base,out,'Test','1');res=verify_zip(out,base);self.assertEqual(set(res),{'2D/a.cat','sfx/b.cat','2D/x.gxt'});self.assertEqual(f.read_bytes(),raw);folder,entries=materialize_mod(out,base,p);new=scan([folder])[0];t=next(t for t in new if t.name=='a');pairs,err=resolve_members([t],base);self.assertFalse(err);out2=p/'only.zip';export_mod(pairs,base,out2,'Test','2');res2=verify_zip(out2,base);self.assertEqual(set(res2),{'2D/a.cat'});self.assertEqual(res2['2D/a.cat'],res['2D/a.cat'])
if __name__=='__main__':unittest.main(verbosity=2)
