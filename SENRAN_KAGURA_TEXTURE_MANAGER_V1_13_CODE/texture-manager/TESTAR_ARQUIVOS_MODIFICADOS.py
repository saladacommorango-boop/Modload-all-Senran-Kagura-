"""Selective complete-file export; synthetic neutral fixtures."""
import tempfile, unittest, time, sys
from pathlib import Path
from TESTAR_MODLOAD import cat, dds, colored, write, verify_zip
from catalogo import scan, scan_blob
from mod_texture import Base, export_modified_files, export_mod
from auto_target import resolve_members

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
        self.raw=cat([[('skin',dds(32,32)),('hair',dds(16,16))],[('eyes',dds(16,16))]])
        self.a=write(self.p/'game/GameData/Model/pl08_00_H.cat',self.raw)
        self.b=write(self.p/'game/GameData/Model/other.cat',self.raw)
        self.src=scan([write(self.p/'skin.png',colored(32,32))])[0][0]
        self.base=Base('Peach Ball',self.p/'game')
        self.assets=scan([self.p/'game'])[0]
        self.target=next(a for a in self.assets if a.loc.path==self.a and a.name=='skin')
    def test_only_modified_cat_and_exact_patch_equivalence(self):
        pairs=[(self.src,self.target)]
        out,report=export_modified_files(pairs,self.p,base=self.base)
        rel='GameData/Model/pl08_00_H.cat';self.assertEqual([f.relative_to(out).as_posix() for f in out.rglob('*') if f.is_file()],[rel]);self.assertEqual(len(report),1)
        new=(out/rel).read_bytes();self.assertNotEqual(new,self.raw)
        z=self.p/'mod.zip';export_mod(pairs,self.base,z,'Test','1');self.assertEqual(new,verify_zip(z,self.base)[rel])
        t=self.target;self.assertEqual(new[:t.offset],self.raw[:t.offset]);self.assertEqual(new[t.offset+t.length:],self.raw[t.offset+t.length:]);self.assertEqual(self.a.read_bytes(),self.raw);self.assertEqual(self.b.read_bytes(),self.raw)
    def test_direct_detached_target_preserves_existing_changes(self):
        a=scan([self.a])[0];hair=next(x for x in a if x.name=='hair');out,_=export_modified_files([(self.src,hair)],self.p)
        mod=out/self.a.name;old=mod.read_bytes();skin=next(x for x in scan([mod])[0] if x.name=='skin');out2,_=export_modified_files([(self.src,skin)],self.p)
        new=(out2/mod.name).read_bytes();self.assertEqual(new[:skin.offset],old[:skin.offset]);self.assertEqual(new[skin.offset+skin.length:],old[skin.offset+skin.length:]);self.assertNotEqual(new,old)
    def test_automatic_selected_member_of_modified_source(self):
        srcs=scan([self.a])[0];pairs=[(self.src,a) for a in srcs if a.name in ('skin','hair')];out,_=export_modified_files(pairs,self.p,base=self.base)
        modified=next(out.rglob('*.cat'));skin=next(a for a in scan([modified])[0] if a.name=='skin');automatic,errors=resolve_members([skin],self.base);self.assertFalse(errors)
        out2,_=export_modified_files(automatic,self.p,base=self.base);result=next(out2.rglob('*.cat')).read_bytes();t=self.target;self.assertEqual(result[:t.offset],self.raw[:t.offset]);self.assertEqual(result[t.offset+t.length:],self.raw[t.offset+t.length:]);self.assertNotEqual(result,self.raw)
    def test_no_partial_export_after_failure(self):
        bad=scan([write(self.p/'bad.cat',b'prefix'+dds(32,32)+b'end')])[0][0]
        before=set(self.p.glob('Modified_files_*'))
        with self.assertRaises(ValueError):export_modified_files([(self.src,self.target),(self.src,bad)],self.p)
        self.assertEqual(before,set(self.p.glob('Modified_files_*')))
    def test_no_overwrite_or_unchanged_file(self):
        with self.assertRaisesRegex(ValueError,'Nenhuma diferenca'):export_modified_files([(self.target,self.target)],self.p)
        self.assertFalse(list(self.p.glob('Modified_files_*')))
        out,_=export_modified_files([(self.src,self.target)],self.p);out2,_=export_modified_files([(self.src,self.target)],self.p);self.assertNotEqual(out,out2)

def gui():
    import tkinter as tk
    from tkinter import filedialog,messagebox
    from ADAPTADOR import Adapter
    import i18n
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);raw=cat([[('skin',dds(32,32))],[('hair',dds(16,16))]])
        a=write(p/'game/GameData/Model/pl08_00_H.cat',raw);b=write(a.parent/'other.cat',raw);src=write(p/'skin.png',colored(32,32));dest=p/'output';dest.mkdir()
        i18n.LANG='en';root=tk.Tk();ui=Adapter(root);ui.cache_path=p/'cache.sqlite';root.update();errors=[];messagebox.showerror=lambda *a,**k:errors.append(a);messagebox.showwarning=lambda *a,**k:errors.append(a);messagebox.showinfo=lambda *a,**k:None;messagebox.askyesno=lambda *a,**k:True;root.report_callback_exception=lambda *a:errors.append(a)
        def drain():
            end=time.monotonic()+30
            while ui.busy and time.monotonic()<end:root.update();time.sleep(.02)
            root.update();assert not ui.busy and not errors,errors
        ui.scan_catalog(ui.source,[src]);drain();ui.scan_catalog(ui.target,[a.parent]);drain();target=next(x for x in ui.target.assets if x.loc.path==a and x.name=='skin');ui.add_items([ui.source.assets[0]],[target]);assert ui.target.base is None
        filedialog.askdirectory=lambda **k:str(dest);ui.export_files();drain();files=list(ui.last_run.rglob('*.cat'));assert len(files)==1 and files[0].name==a.name and a.read_bytes()==b.read_bytes()==raw
        new=files[0].read_bytes();assert new[:target.offset]==raw[:target.offset] and new[target.offset+target.length:]==raw[target.offset+target.length:]
        ui.target.clear();root.update();ui.scan_catalog(ui.source,[files[0]]);drain();skin=next(x for x in ui.source.assets if x.name=='skin');ui.add_items([skin],[]);ui.bases['Peach Ball']=Base('Peach Ball',p/'game');ui.export_files();drain();files2=list(ui.last_run.rglob('*.cat'));assert len(files2)==1 and files2[0].read_bytes()==new
        ui.close();print('PASS GUI: manual export without base, empty-target selective export, originals intact')
if __name__=='__main__':
    if '--gui' in sys.argv:gui()
    else:unittest.main(verbosity=2)
