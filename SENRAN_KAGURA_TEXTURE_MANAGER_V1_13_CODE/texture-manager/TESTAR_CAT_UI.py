"""Synthetic CAT UI hierarchy regression; no game assets included."""
import unittest, tempfile, struct, sqlite3
from contextlib import closing
from pathlib import Path
from TESTAR_CATALOGO import leaf, u
from TESTAR import dds
from TESTAR_MODLOAD import colored, verify_zip
from catalogo import scan, scan_blob, Location
from cat_texture_identity import indexed_resources
from auto_target import resolve_members, member_key
from mod_texture import Base, export_mod, edit_container

def branch(kind,children):
    n=len(children);pad=((20+8*n+255)//256)*256;out=bytearray(256+pad)
    struct.pack_into('<7I',out,0,1,1,0,256,0,kind,n)
    struct.pack_into('<5I',out,256,0,n,kind,256,0)
    for i,c in enumerate(children):
        u(out,276+4*i,len(out)-256);u(out,276+4*n+4*i,len(c));out.extend(c)
    u(out,16,len(out)-256);return bytes(out)

def texture_leaf(items):
    b=leaf(items);u(b,24,2);return bytes(b)

def opaque(kind):
    b=bytearray(512);struct.pack_into('<7I',b,0,1,1,0,256,256,kind,1);struct.pack_into('<4I',b,256,0,1,kind,256);return bytes(b)

def fixture():
    return branch(0,[opaque(5),opaque(1),branch(2,[texture_leaf([('first',dds(32,32)),('dup',dds(16,16))]),texture_leaf([('dup',dds(16,16))]),texture_leaf([('last',dds(32,32))])])])

class UITreeTests(unittest.TestCase):
    def test_names_and_duplicates(self):
        raw=fixture();a=indexed_resources(raw);self.assertEqual(len(a),4);self.assertEqual([r.automatic for r in a],[True,False,False,True]);self.assertEqual(len({r.name for r in a}),4)
        assets,_=scan_blob(raw,Location(Path('sample.cat'),'sample.cat',()),'.cat');self.assertEqual([member_key(x) for x in assets],[('member','first'),None,None,('member','last')])
    def test_invalid_parent_and_leaf_rejected(self):
        raw=bytearray(fixture());u(raw,276+12,256);self.assertEqual(indexed_resources(raw),[])
        raw=bytearray(fixture());r=indexed_resources(raw)[0];raw[r.offset:r.offset+4]=b'BAD!';self.assertEqual(indexed_resources(raw),[])
    def test_selective_export_and_resize_block(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'GameData').mkdir();base=Base('Reflexions',p);f=p/'GameData'/'ui.cat';raw=fixture();f.write_bytes(raw);a=scan([f])[0];s=p/'new.png';s.write_bytes(colored(32,32));src=scan([s])[0][0];out=p/'mod.zip'
            export_mod([(src,a[0]),(src,a[1])],base,out,'test','1');result=verify_zip(out,base)['GameData/ui.cat'];self.assertEqual(len(result),len(raw));self.assertEqual(f.read_bytes(),raw)
            self.assertEqual(result[:a[0].offset],raw[:a[0].offset]);self.assertEqual(result[a[1].offset+a[1].length:],raw[a[1].offset+a[1].length:]);self.assertNotEqual(result,raw)
            with self.assertRaisesRegex(ValueError,'tamanho variavel'):edit_container(raw,a[0].loc,[(src,a[0])],'contain',True,'1024')
            pairs,errors=resolve_members([a[0],a[1]],base);self.assertEqual(len(pairs),1);self.assertEqual(len(errors),1)
    def test_cache_version(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);f=p/'ui.cat';f.write_bytes(fixture());cache=p/'cache.sqlite';a=scan([f],cache_path=cache)[0];self.assertEqual(len(a),4)
            with closing(sqlite3.connect(cache)) as c, c:
                k,data,used=c.execute('SELECT k,data,used FROM catalog_v1').fetchone();old=k.replace('(4, ','(3, ',1);c.execute('DELETE FROM catalog_v1');c.execute('INSERT INTO catalog_v1 VALUES (?,?,?)',(old,'[[],[]]',used))
            self.assertEqual(len(scan([f],cache_path=cache)[0]),4)
