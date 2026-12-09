"""Exact path recovery and explicit original selection; synthetic fixtures."""
import tempfile, unittest, sys, time
from pathlib import Path
from TESTAR import dds
from TESTAR_CATALOGO import cat
from TESTAR_MODLOAD import write, colored, verify_zip
from catalogo import scan
from mod_texture import Base, DestinationPathError, export_mod

class Paths(unittest.TestCase):
    def test_copy_with_hierarchy_and_manual_choice(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);raw=cat([[('head',dds(32,32))],[('eyes',dds(16,16))]])
            a=write(p/'game/GameData/a/head.cat',raw);b=write(p/'game/GameData/b/head.cat',raw);base=Base('Peach Ball',p/'game')
            isolated=scan([write(p/'head.cat',raw)])[0];structured=scan([write(p/'copy/GameData/b/head.cat',raw)])[0]
            self.assertEqual(base.resolve(structured[0].loc),'GameData/b/head.cat')
            with self.assertRaises(DestinationPathError) as cm:base.resolve(isolated[0].loc)
            self.assertEqual(set(cm.exception.candidates),{'GameData/a/head.cat','GameData/b/head.cat'})
            with self.assertRaises(ValueError):base.bind_location(isolated[0].loc,p/'head.cat')
            with self.assertRaises(ValueError):base.bind_location(isolated[0].loc,write(p/'game/GameData/other.cat',raw))
            base.bind_location(isolated[0].loc,b)
            src=scan([write(p/'skin.png',colored(32,32))])[0][0];out=p/'out.zip';export_mod([(src,isolated[0])],base,out,'Test','1');result=verify_zip(out,base)
            self.assertEqual(set(result),{'GameData/b/head.cat'});self.assertEqual(a.read_bytes(),raw);self.assertEqual(b.read_bytes(),raw);self.assertEqual(result['GameData/b/head.cat'][isolated[1].offset:isolated[1].offset+isolated[1].length],isolated[1].raw())
    def test_shinovi_disallowed_path(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);raw=cat([[('head',dds(32,32))],[('eyes',dds(16,16))]])
            a=write(p/'game/2D/head.cat',raw);outside=write(p/'game/save/head.cat',raw);base=Base('Shinovi Versus',p/'game');asset=scan([outside])[0][0]
            with self.assertRaisesRegex(ValueError,'permitidos'):base.resolve(asset.loc)
            with self.assertRaises(ValueError):base.bind_location(asset.loc,outside)

def gui():
    import tkinter as tk
    from tkinter import filedialog,messagebox,simpledialog
    from ADAPTADOR import Adapter
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);raw=cat([[('head',dds(32,32))],[('eyes',dds(16,16))]])
        a=write(p/'game/GameData/a/head.cat',raw);b=write(p/'game/GameData/b/head.cat',raw);base=Base('Peach Ball',p/'game');target=write(p/'head.cat',raw);source=write(p/'skin.png',colored(32,32));root=tk.Tk();ui=Adapter(root);ui.cache_path=p/'cache.sqlite';root.update();errors=[];prompts=[]
        messagebox.showerror=lambda *a,**k:errors.append(a);messagebox.showwarning=lambda *a,**k:errors.append(a);messagebox.showinfo=lambda *a,**k:None;messagebox.askyesno=lambda *a,**k:prompts.append(a) or True;root.report_callback_exception=lambda *a:errors.append(a)
        def drain():
            end=time.monotonic()+30
            while ui.busy and time.monotonic()<end:root.update();time.sleep(.02)
            root.update();assert not ui.busy and not errors,errors
        ui.source.game.set('Estival Versus');ui.target.game.set('Peach Ball');ui.bases['Peach Ball']=base;ui.scan_catalog(ui.source,[source]);drain();ui.scan_catalog(ui.target,[target]);drain();ui.source.tree.selection_set(*ui.source.ids);ui.target.tree.selection_set(list(ui.target.ids)[0]);root.update();ui.add_pairs();assert len(ui.pairs)==1
        simpledialog.askstring=lambda *a,**k:'Test';out=p/'mod.zip';filedialog.asksaveasfilename=lambda **k:str(out);filedialog.askopenfilename=lambda **k:'';ui.export_modload();drain();assert not out.exists() and len(ui.pairs)==1 and len(prompts)==1
        filedialog.askopenfilename=lambda **k:str(b);ui.export_modload();drain();assert len(prompts)==2 and set(verify_zip(out,base))=={'GameData/b/head.cat'} and len(ui.pairs)==1 and a.read_bytes()==b.read_bytes()==raw
        ui.close();print('PASS PATH GUI: ambiguous CAT, cancel preserves staged mapping, choose original, exact selective ZIP')
if __name__=='__main__':
    if '--gui' in sys.argv:gui()
    else:unittest.main(verbosity=2)
