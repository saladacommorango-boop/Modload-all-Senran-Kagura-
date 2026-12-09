"""HD and cache regressions: synthetic geometry, no character artwork."""
import io, tempfile, unittest, zipfile, time, sys, json
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from TESTAR import dds, png, pattern
from TESTAR_CATALOGO import cat, mib
from TESTAR_MODLOAD import write, verify_zip, colored, flat
from catalogo import scan, export_assets
from motor import convert_resolution, reference
from mod_texture import Base, export_mod, materialize_mod, edit_container

class HDCache(unittest.TestCase):
    def test_nested_zip_and_cache(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);z=p/'outer.zip';cache=p/'cache.sqlite3';one=colored(32,32);two=colored(16,16)
            with zipfile.ZipFile(z,'w') as outer:
                for i,data in enumerate([one,two]):
                    b=io.BytesIO()
                    with zipfile.ZipFile(b,'w') as inner:inner.writestr('same.png',data)
                    outer.writestr(f'{i}.zip',b.getvalue())
            a,_,_=scan([z],cache_path=cache);self.assertEqual(len(a),2);self.assertNotEqual(a[0].key,a[1].key);self.assertEqual([x.raw() for x in a],[one,two]);run,report=export_assets(a,p);self.assertEqual(len(list(run.rglob('*.png'))),2)
            with patch('catalogo.scan_blob',side_effect=AssertionError('cache deveria evitar parser')):
                b,n,_=scan([z],cache_path=cache)
            self.assertEqual(a,b);self.assertTrue(any('Cache: 2' in x for x in n))
            f=write(p/'new.png',one);scan([f],cache_path=cache);f.write_bytes(two);c,_,_=scan([f],cache_path=cache);self.assertEqual(c[0].width,16)
    def test_hd_4095_alignment(self):
        source=Image.new('RGBA',(4095,4095),(120,80,20,255));old=dds(32,32,'DXT1',3)
        out,s,_,_=convert_resolution(source,old,'stretch','source');self.assertEqual(s.size,(4096,4096));self.assertEqual(s.mips,3);self.assertEqual(reference(out),s)
    def test_hd_all_known_container_types(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=scan([write(p/'source.png',colored(128,64))])[0][0]
            for game,ext,raw,prefix in [('Peach Ball','.cat',cat([[('a',dds(32,32,'DXT1',3))],[('b',dds(16,16))]]),'GameData'),('Burst Re:Newal','.cat',flat([('a',dds(32,32)),('b',dds(16,16))]),'GameData'),('Bon Appétit!','.mib',mib(),'Resource')]:
                root=p/game;f=write(root/prefix/('test'+ext),raw);base=Base(game,root);aa=scan([f])[0];out=p/(game+'.zip')
                export_mod([(src,aa[0])],base,out,'HD test','1',experimental=True,resolution='4096');folder,entries=materialize_mod(out,base,p);bb=scan([folder])[0];self.assertEqual(bb[0].width,4096);self.assertEqual(bb[0].height,4096);self.assertEqual(aa[1].raw(),bb[1].raw());self.assertEqual(f.read_bytes(),raw)
    def test_unsupported_hd_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);s=scan([write(p/'s.png',colored(64,64))])[0][0];raw=b'prefix'+dds(32,32)+b'end';f=write(p/'a.bin',raw);a=scan([f])[0][0]
            with self.assertRaises(ValueError):edit_container(raw,a.loc,[(s,a)],'contain',True,'1024')
    def test_modified_cat_without_original(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);f=write(p/'modded.cat',cat([[('a',dds(32,32))],[('b',dds(16,16))]]));aa=scan([f])[0];self.assertEqual(len(aa),2);self.assertTrue(aa[0].raw().startswith(b'DDS '))

def gui():
    import tkinter as tk
    from tkinter import messagebox, filedialog, simpledialog
    import ADAPTADOR as app
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);root=tk.Tk();ui=app.Adapter(root);ui.cache_path=p/'cache.sqlite3';root.update();errors=[];prompts=[]
        messagebox.showerror=lambda *a,**k:errors.append(a);messagebox.showwarning=lambda *a,**k:errors.append(a);messagebox.showinfo=lambda *a,**k:None;messagebox.askyesno=lambda *a,**k:True
        root.report_callback_exception=lambda *a:errors.append(a)
        def drain():
            end=time.monotonic()+30
            while ui.busy and time.monotonic()<end:root.update();time.sleep(.02)
            root.update();assert not ui.busy and not errors,errors
        src=write(p/'source.png',colored(64,64));raw=cat([[('a',dds(32,32))],[('b',dds(16,16))]]);target=write(p/'game'/'GameData'/'test.cat',raw);base=Base('Peach Ball',target.parent)
        ui.scan_catalog(ui.source,[src]);drain();ui.scan_catalog(ui.target,[target]);drain();app.PAGE=1;ui.target.render();ui.target.tree.selection_set(*ui.target.ids);ui.target.move(1);ui.target.tree.selection_set(*ui.target.ids);assert len(ui.target.selected())==2;ui.target.sort_by('res');assert len(ui.target.selected())==2;ui.target.format.set('PNG');ui.target.refilter();assert len(ui.target.selected())==2 and not ui.target.filtered;ui.target.clear_selection();assert not ui.target.selected();ui.target.format.set('Todos');ui.target.refilter();ui.target.tree.selection_set(*ui.target.ids);ui.target.move(1);ui.target.tree.selection_set(*ui.target.ids);ui.source.tree.selection_set(*ui.source.ids);ui.add_pairs();assert len(ui.pairs)==2
        m=p/'generated.zip';export_mod(list(ui.pairs.values()),base,m,'Test','1');before=m.read_bytes()
        def askdir(**kw):prompts.append(kw);return str(base.dir)
        filedialog.askdirectory=askdir;ui.scan_catalog(ui.source,[m]);drain();assert len(ui.source.assets)==2;ui.scan_catalog(ui.target,[m]);drain();assert len(ui.target.assets)==2 and len(prompts)==1 and m.read_bytes()==before
        ui.source.tree.selection_set(*ui.source.ids);ui.preview();drain();assert 0 in ui.photos
        assert 'Ninja Wars' not in ui.games;ui.close()
        root=tk.Tk();ninja=app.Adapter(root,ninja=True);root.update();assert ninja.games==('Ninja Wars',) and ninja.source.game.get()==ninja.target.game.get()=='Ninja Wars';ninja.close();print('PASS HD CACHE GUI: selection across pages/filter/sort, generated mod in both panels, base reuse, separate Ninja Wars.')
if __name__=='__main__':
    if '--gui' in sys.argv:gui()
    else:unittest.main(verbosity=2)
