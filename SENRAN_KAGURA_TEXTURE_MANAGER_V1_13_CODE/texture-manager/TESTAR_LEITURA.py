"""Regression for bounded signature search and exact hierarchical offsets."""
import unittest,tempfile,struct
from pathlib import Path
from TESTAR import dds,png,pattern
from TESTAR_CATALOGO import cat
from catalogo import Location,scan_blob,scan,PNG
from cat_texture_identity import indexed_resources,_hier_groups

class ReadingTests(unittest.TestCase):
    def test_signatures_cross_window(self):
        d=dds(16,16,'DXT1');p=png(pattern((16,16)))
        for image,codec in ((d,'DXT1'),(p,'PNG')):
            for offset in (65532,65533,65535,65536,65537,131071):
                with self.subTest(codec=codec,offset=offset):
                    raw=b'\0'*offset+image
                    a,_=scan_blob(raw,Location(Path('a.bin'),'a.bin',()),'.bin')
                    self.assertEqual([(x.offset,x.length,x.codec) for x in a],[(offset,len(image),codec)])
    def test_skip_payload_and_find_following(self):
        # A valid PNG byte sequence inside a DDS payload is not a separate resource.
        d=bytearray(dds(128,128,'DXT1'));p=png(pattern((16,16)))
        d[256:256+len(p)]=p
        raw=b'BAD DDS '+bytes(d)+b'\0'*70000+p
        a,_=scan_blob(raw,Location(Path('a.bin'),'a.bin',()),'.bin')
        self.assertEqual([(x.offset,x.codec) for x in a],[(8,'DXT1'),(8+len(d)+70000,'PNG')])
    def test_hierarchy_ancestor_offsets(self):
        d=dds(16,16);b=cat([[('first',d)],[('second',d)]])
        self.assertEqual([r.name for r in indexed_resources(b)],['first','second'])
        for offset in (0x128,1024+0x120,1024+0x118):
            raw=bytearray(b);struct.pack_into('<I',raw,offset,0)
            self.assertFalse(_hier_groups(raw))
            a,_=scan_blob(raw,Location(Path('bad.cat'),'bad.cat',()),'.cat')
            self.assertEqual(len(a),2)
            self.assertTrue(all(x.identity=='Assinatura / selecao manual' for x in a))
    def test_cache_catalog_match(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);f=p/'a.cat';f.write_bytes(cat([[('a',dds(16,16))],[('b',dds(16,16))]]));cache=p/'cache.sqlite'
            a,_,_=scan([f],cache_path=cache);b,notes,_=scan([f],cache_path=cache)
            self.assertEqual(a,b);self.assertTrue(any('Cache: 1' in n for n in notes))
