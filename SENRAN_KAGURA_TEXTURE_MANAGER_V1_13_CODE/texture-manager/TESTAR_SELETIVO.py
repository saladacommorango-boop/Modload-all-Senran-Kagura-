"""Tests for selective mods, independent extraction and compact layout."""
import tempfile, unittest, time, sys
from pathlib import Path
from TESTAR import dds
from TESTAR_CATALOGO import cat
from TESTAR_MODLOAD import write, colored, verify_zip
from catalogo import scan, export_assets
from mod_texture import Base, export_mod, materialize_mod, edit_container
from auto_target import resolve_members, changed_members

class SelectiveMod(unittest.TestCase):
    def test_selective_mod_and_extraction(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);rel='GameData/models/test.cat';raw=cat([[('partA',dds(32,32))],[('partB',dds(16,16)),('partC',dds(16,16))]])
            f=write(p/'game'/rel,raw);base=Base('Peach Ball',p/'game');a=scan([f])[0];src=scan([write(p/'image.png',colored(32,32))])[0][0]
            original_mod=p/'thirdparty.zip';export_mod([(src,a[0]),(src,a[1])],base,original_mod,'Test','1');folder,entries=materialize_mod(original_mod,base,p);modded=scan([folder])[0]
            changed,errors=changed_members(modded,base);self.assertFalse(errors);self.assertEqual([x.name for x in changed],['partA','partB'])
            run,report=export_assets([changed[0]],p);self.assertEqual(report[0]['status'],'OK');self.assertEqual((run/report[0]['output']).read_bytes(),changed[0].raw())
            pairs,errors=resolve_members([changed[0]],base);self.assertFalse(errors);self.assertEqual(len(pairs),1)
            out=p/'selective.zip';export_mod(pairs,base,out,'Selective','1');folder,_=materialize_mod(out,base,p);b=scan([folder])[0];self.assertEqual(b[0].raw(),modded[0].raw());self.assertEqual(b[1].raw(),a[1].raw());self.assertEqual(b[2].raw(),a[2].raw());self.assertEqual(f.read_bytes(),raw)
            # Same named member in different game and size; adapt against its original.
            root=p/'other';g=write(root/rel,cat([[('partA',dds(64,64))],[('partB',dds(16,16)),('partC',dds(16,16))]]));other=Base('Reflexions',root);pairs,errors=resolve_members([changed[0]],other);self.assertFalse(errors);self.assertEqual(pairs[0][1].width,64)
            out=p/'cross.zip';export_mod(pairs,other,out,'Cross','1');self.assertTrue(verify_zip(out,other))
    def test_ambiguous_and_unnamed_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);raw=cat([[('same',dds(32,32))],[('same',dds(16,16))]]);f=write(p/'game'/'GameData'/'a.cat',raw);b=Base('Peach Ball',p/'game');a=scan([f])[0];pairs,errors=resolve_members(a,b);self.assertFalse(pairs);self.assertEqual(len(errors),2)
    def test_existing_mod_target(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);raw=cat([[('a',dds(32,32))],[('b',dds(16,16))]]);f=write(p/'game'/'GameData'/'a.cat',raw);base=Base('Peach Ball',p/'game');a=scan([f])[0];s=scan([write(p/'source.png',colored(32,32))])[0][0];m=p/'old.zip';export_mod([(s,a[1])],base,m,'Old','1');folder,entries=materialize_mod(m,base,p);target=scan([folder])[0]
            new,_=edit_container(raw,a[0].loc,[(s,a[0])],'contain');source=scan([write(p/'GameData'/'a.cat',new)])[0];pairs,errors=resolve_members(source[:1],base,target,entries);self.assertFalse(errors);self.assertEqual(pairs[0][1],target[0]);out=p/'new.zip';export_mod(pairs,base,out,'New','1',existing=entries);folder,_=materialize_mod(out,base,p);final=scan([folder])[0];self.assertEqual(final[0].raw(),source[0].raw());self.assertEqual(final[1].raw(),target[1].raw())

def gui():
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog, simpledialog
    import ADAPTADOR as app
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);root=tk.Tk();ui=app.Adapter(root);ui.cache_path=p/'cache.sqlite3';errors=[]
        messagebox.showerror=lambda *a,**k:errors.append(a);messagebox.showwarning=lambda *a,**k:errors.append(a);messagebox.showinfo=lambda *a,**k:None;messagebox.askyesno=lambda *a,**k:True;root.report_callback_exception=lambda *a:errors.append(a)
        def drain():
            end=time.monotonic()+30
            while ui.busy and time.monotonic()<end:root.update();time.sleep(.02)
            root.update();assert not ui.busy and not errors,errors
        raw=cat([[('a',dds(32,32))],[('b',dds(16,16))]]);f=write(p/'game'/'GameData'/'a.cat',raw);base=Base('Peach Ball',p/'game');a=scan([f])[0];src=scan([write(p/'src.png',colored(32,32))])[0][0];m=p/'existing.zip';export_mod([(src,t) for t in a],base,m,'Old','1')
        ui.source.game.set('Peach Ball');ui.bases['Peach Ball']=base;ui.scan_catalog(ui.source,[m]);drain();assert not ui.target.assets
        ui.select_changed();drain();assert len(ui.source.selected())==2
        ui.source.clear_selection();ui.source.tree.selection_set(list(ui.source.ids)[0]);root.update();ui.add_pairs();assert len(ui.pending)==1 and not ui.pairs and not ui.target.assets
        # Actual direct extraction dialog button with empty target.
        filedialog.askdirectory=lambda **kw:str(p);ui.source.extract_original_button.invoke();drain();assert len(list(ui.last_run.rglob('*.dds')))==1
        simpledialog.askstring=lambda *a,**k:'Test';out=p/'new.zip';filedialog.asksaveasfilename=lambda **kw:str(out);ui.export_modload();drain();assert out.exists();folder,_=materialize_mod(out,base,p);b=scan([folder])[0];assert b[0].raw()!=a[0].raw() and b[1].raw()==a[1].raw()
        # Layout bounds, including HD selection.
        ui.resolution.set('HD 4096')
        for width,height in [(1360,768),(1024,600),(800,500)]:
            root.geometry(f'{width}x{height}');root.update();
            for widget in [ui.hd_label,ui.cancel_button,*[x for x in ui.controls if x.cget('text') in ('Gerar ModLoad','Enviar ao alvo →','Extrair PNG','Extrair original')]]:
                assert widget.winfo_ismapped() and widget.winfo_rootx()+widget.winfo_width()<=root.winfo_rootx()+root.winfo_width()+1 and widget.winfo_rooty()+widget.winfo_height()<=root.winfo_rooty()+root.winfo_height()+1,(width,height,widget.cget('text'),widget.winfo_geometry())
        ui.close();print('PASS SELECTIVE GUI: empty target, select changed, independent extraction, generated selective mod, compact layout.')
if __name__=='__main__':
    if '--gui' in sys.argv:gui()
    else:unittest.main(verbosity=2)
