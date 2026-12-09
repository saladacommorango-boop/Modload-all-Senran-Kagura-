"""Review window lists all queued changes without disturbing the browser."""
import tempfile, tkinter as tk, time
from pathlib import Path
from tkinter import messagebox
from ADAPTADOR import Adapter
from TESTAR_MODLOAD import cat, dds, colored, write
from catalogo import scan
import i18n
with tempfile.TemporaryDirectory() as d:
    p=Path(d);i18n.LANG='en';root=tk.Tk();ui=Adapter(root);ui.cache_path=p/'cache.sqlite';root.geometry('800x600');root.update()
    errors=[];root.report_callback_exception=lambda *a:errors.append(a)
    messagebox.showerror=lambda *a,**k:errors.append(a);messagebox.showwarning=lambda *a,**k:errors.append(a);messagebox.askyesno=lambda *a,**k:True
    def drain():
        end=time.monotonic()+20
        while ui.busy and time.monotonic()<end:root.update();time.sleep(.02)
        root.update();assert not ui.busy and not errors,errors
    def rows():
        return [ui.mod_review_tree.item(i,'values') for i in ui.mod_review_tree.get_children()]
    ui.show_mod();root.update();assert not rows() and ui.mod_review.title()=='View mod';w=ui.mod_review
    ui.show_mod();assert ui.mod_review is w
    f=write(p/'source.cat',cat([[('source_skin',dds(32,32))],[('source_hair',dds(16,16))]]));ui.scan_catalog(ui.source,[f]);drain()
    skin,hair=ui.source.assets;ui.add_items([skin],[]);root.update();assert len(rows())==1 and rows()[0][2]=='Automatic (resolved at export)';assert ui.target.stage_visible()
    ui.target.query.set('nothing matches');ui.target.refilter();ui.show_mod();root.update();assert len(rows())==1 and ui.target.query.get()=='nothing matches'
    t=write(p/'GameData/Model/dest.cat',cat([[('dest_head',dds(16,16))],[('dest_eye',dds(32,32))]]));ui.scan_catalog(ui.target,[t]);drain();assert not rows()
    head,eye=ui.target.assets;ui.add_items([skin],[head]);ui.add_items([hair],[eye]);root.update();assert len(rows())==2 and not ui.target.stage_visible()
    ui.target.query.set('no matches');ui.target.refilter();selected=ui.target.tree.selection();ui.show_mod();root.update();assert len(rows())==2 and ui.target.query.get()=='no matches' and selected==ui.target.tree.selection()
    assert {r[3] for r in rows()}=={head.name,eye.name};assert all('dest.cat' in r[2] for r in rows())
    ui.source.clear();root.update();assert len(rows())==2
    ui.toggle_language();root.update();assert ui.mod_review.title()=='Ver mod' and ui.mod_review_tree.heading('target','text')=='Textura de destino'
    ui.toggle_language();root.update();assert ui.mod_review.title()=='View mod' and len(rows())==2
    ui.target.query.set('');ui.target.refilter();ui.target.clear_selection();ui.target.tree.selection_set(next(i for i,a in ui.target.ids.items() if a.key==head.key));ui.remove_reference_pairs();root.update();assert len(rows())==1 and rows()[0][3]==eye.name
    w.destroy();ui.show_mod();root.update();assert len(rows())==1 and ui.mod_review is not w
    ui.clear_stage();root.update();assert not rows() and len(ui.target.assets)==2
    ui.close();assert not errors,errors
    print('PASS VIEW MOD: empty and manual modes, filters/selection preserved, live changes, source cleared, language toggle, close/reopen')
