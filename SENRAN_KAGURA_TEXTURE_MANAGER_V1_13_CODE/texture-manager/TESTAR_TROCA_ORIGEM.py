"""Exercise source replacement using real Tk buttons; staged entries survive."""
import tempfile, time, tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog
from TESTAR import dds
from TESTAR_CATALOGO import cat
from TESTAR_MODLOAD import write, colored, verify_zip
from catalogo import scan
from mod_texture import Base, edit_container, materialize_mod, export_mod
from ADAPTADOR import Adapter

with tempfile.TemporaryDirectory() as d:
    p=Path(d);root=tk.Tk();ui=Adapter(root);ui.cache_path=p/'cache.sqlite3';root.geometry('1024x600');root.update()
    errors=[];prompts=[]
    messagebox.showerror=lambda *a,**k:errors.append(a)
    messagebox.showwarning=lambda *a,**k:errors.append(a)
    messagebox.showinfo=lambda *a,**k:None
    messagebox.askyesno=lambda *a,**k:prompts.append(a) or True
    root.report_callback_exception=lambda *a:errors.append(a)
    def drain():
        end=time.monotonic()+30
        while ui.busy and time.monotonic()<end:root.update();time.sleep(.015)
        root.update();assert not ui.busy and not errors,errors
    def file(path):
        filedialog.askopenfilenames=lambda **k:(str(path),)
        ui.source.files_button.invoke();drain()
    def visible(names):
        assert {a.name for a in ui.source.assets}==set(names)
        assert {a.name for a in ui.source.ids.values()}==set(names)
        assert set(ui.source.tree.get_children())==set(ui.source.ids)
    raw_a=cat([[('skin',dds(32,32))],[('hair',dds(16,16))]])
    raw_b=cat([[('eyes',dds(32,32))],[('face',dds(16,16))]])
    fa=write(p/'game'/'GameData'/'a.cat',raw_a);fb=write(p/'game'/'GameData'/'b.cat',raw_b)
    base=Base('Peach Ball',p/'game');ui.bases['Peach Ball']=base;ui.source.game.set('Peach Ball');ui.target.game.set('Peach Ball')
    src=scan([write(p/'pattern.png',colored(32,32))])[0][0];aa=scan([fa])[0];bb=scan([fb])[0]
    modified_a,_=edit_container(raw_a,aa[0].loc,[(src,aa[0])],'contain');a=write(p/'first'/'a.cat',modified_a)
    modified_b,_=edit_container(raw_b,bb[0].loc,[(src,bb[0])],'contain');b=write(p/'second'/'b.cat',modified_b)
    file(a);visible(['skin','hair']);ui.source.tree.selection_set(next(i for i,x in ui.source.ids.items() if x.name=='skin'));root.update();ui.add_pairs()
    saved=dict(ui.pending);assert len(saved)==1
    ui.source.query.set('skin');ui.source.run_filter();ui.source.sort_by('res');root.update()
    # Start folder reading with existing staged items; old catalogue is cleared immediately.
    filedialog.askdirectory=lambda **k:str(b.parent);ui.source.folder_button.invoke()
    assert not ui.source.assets and not ui.source.ids and not ui.source.marked and ui.pending==saved
    drain();visible(['eyes','face']);assert not ui.source.selected() and ui.source.query.get()=='' and ui.source.sort_key=='res'
    ui.source.tree.selection_set(next(i for i,x in ui.source.ids.items() if x.name=='eyes'));root.update();ui.add_pairs();assert len(ui.pending)==2
    # Switch back through file dialog, then clear: stage remains intact and no source selection persists.
    file(a);visible(['skin','hair']);assert not ui.source.selected()
    ui.source.clear_button.invoke();root.update();visible([]);assert not ui.source.selected() and len(ui.pending)==2 and len(ui.target.stage_rows)==2
    ui.toggle_language();root.update();assert ui.source.clear_button.cget('text')=='Clear source'
    # Extract an old source from the staged list after its browser was cleared.
    ui.target.stage_tree.selection_set(*ui.target.stage_rows);filedialog.askdirectory=lambda **k:str(p);ui.target.extract_original_button.invoke();drain();assert len(list(ui.last_run.glob('*.dds')))==2
    # Export both sources without loading the source again.
    simpledialog.askstring=lambda *a,**k:'Test';out=p/'combined.zip';filedialog.asksaveasfilename=lambda **k:str(out);ui.export_modload();drain();assert verify_zip(out,base)
    folder,_=materialize_mod(out,base,p);actual={x.name:x.raw() for x in scan([folder])[0]};assert actual['skin']==scan([a])[0][0].raw() and actual['eyes']==scan([b])[0][0].raw();assert actual['hair']==aa[1].raw() and actual['face']==bb[1].raw();assert fa.read_bytes()==raw_a and fb.read_bytes()==raw_b
    # Staged entry from a reconstructed ModLoad survives another source load too.
    ui.clear_stage();file(out);assert len(ui.source.assets)==4
    ui.source.tree.selection_set(next(i for i,x in ui.source.ids.items() if x.name=='skin'));root.update();ui.add_pairs();old=list(ui.pending.values())[0];file(b);ui.source.clear_button.invoke();root.update();assert old.raw()==actual['skin'] and len(ui.pending)==1
    # Manual mapping must also retain its source after a clear.
    ui.clear_stage();ui.scan_catalog(ui.target,[fa]);drain();file(b)
    ui.add_items([next(x for x in ui.source.assets if x.name=='eyes')],[next(x for x in ui.target.assets if x.name=='hair')]);assert len(ui.pairs)==1
    mapping=dict(ui.pairs);ui.source.clear_button.invoke();root.update();assert ui.pairs==mapping and len(ui.target.stage_rows)==1
    assert next(iter(ui.pairs.values()))[0].raw()==actual['eyes']
    # Cancelled picker should not disturb stage. Clear button must be visible in both languages.
    filedialog.askopenfilenames=lambda **k:();ui.source.files_button.invoke();root.update();assert ui.pairs==mapping
    for geo in ('1360x768','1024x600','800x600'):
        root.geometry(geo);root.update();btn=ui.source.clear_button;assert btn.winfo_ismapped() and btn.winfo_rootx()+btn.winfo_width()<=ui.source.frame.winfo_rootx()+ui.source.frame.winfo_width(),geo
    ui.toggle_language();root.update();assert ui.source.clear_button.cget('text')=='Limpar origem'
    ui.source.game.set('Peach Beach Splash');root.update();assert ui.source.capability.raw=='Experimental / sem suporte'
    ui.close();print('PASS SOURCE: file/folder replacement, immediate clear, selection/filter reset, staged items retained, combined export, ModLoad source retained, EN/PT buttons, compact layout, PBS experimental')
