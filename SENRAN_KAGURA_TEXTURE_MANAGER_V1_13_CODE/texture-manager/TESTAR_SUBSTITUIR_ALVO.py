"""Target replacement: confirm, decline, cancel, empty scan, reset filters."""
import tempfile, time, tkinter as tk
from pathlib import Path
from tkinter import messagebox, filedialog
from unittest.mock import patch
from TESTAR import dds
from TESTAR_CATALOGO import cat
from TESTAR_MODLOAD import write, colored
from mod_texture import Base, export_mod
import ADAPTADOR as app
import i18n

with tempfile.TemporaryDirectory() as d:
    p=Path(d);root=tk.Tk();ui=app.Adapter(root);ui.cache_path=p/'cache.sqlite3';errors=[];prompts=[];accept=[True]
    messagebox.showerror=lambda *a,**kw:errors.append(a)
    messagebox.showwarning=lambda *a,**kw:errors.append(a)
    messagebox.showinfo=lambda *a,**kw:None
    def ask(*a,**kw):prompts.append((a,kw));return accept[0]
    messagebox.askyesno=ask;root.report_callback_exception=lambda *a:errors.append(a)
    def drain():
        end=time.monotonic()+30
        while ui.busy and time.monotonic()<end:root.update();time.sleep(.02)
        root.update();assert not ui.busy and not errors,errors
    def state():return (dict(ui.pending),dict(ui.pairs),dict(ui.provenance),ui.queue_game,list(ui.target.assets),dict(ui.target.existing),ui.target.tabs.select(),ui.target.query.get(),ui.target.format.get(),ui.target.kind.get())
    src=write(p/'source.cat',cat([[('skin',dds(32,32))],[('hair',dds(16,16))]]))
    dst=write(p/'game'/'GameData'/'body.cat',cat([[('skin',dds(32,32))],[('eyes',dds(16,16))]]));base=Base('Peach Ball',p/'game');ui.bases['Peach Ball']=base
    ui.scan_catalog(ui.source,[src]);drain();ui.add_items(ui.source.assets[:1]);root.update();assert len(ui.pending)==1 and not ui.target.assets
    old=state();accept[0]=False;filedialog.askopenfilenames=lambda **kw:[str(dst)];ui.target.open(False);drain();assert state()==old and len(prompts)==1 and prompts[-1][1]['default']=='no'
    # Source reload and a cancelled file picker must not prompt or change the target.
    ui.scan_catalog(ui.source,[src]);drain();filedialog.askopenfilenames=lambda **kw:[];ui.target.open(False);assert state()==old and len(prompts)==1
    accept[0]=True;empty=p/'empty';empty.mkdir();filedialog.askdirectory=lambda **kw:str(empty);ui.target.open(True);drain();assert state()==old and len(prompts)==2
    # Cancel a scan returning even a partial result.
    real_scan=app.scan
    def partial(*a,**kw):
        result=real_scan(*a,**kw);ui.cancel_event.set();return result
    with patch.object(app,'scan',partial):ui.scan_catalog(ui.target,[dst]);drain()
    assert state()==old and len(prompts)==3
    ui.target.query.set('not found');ui.target.format.set('PNG');ui.target.kind.set('Avulsa');ui.target.refilter();ui.scan_catalog(ui.target,[dst]);drain()
    assert len(prompts)==4 and not ui.pending and not ui.pairs and not ui.provenance and ui.queue_game is None and len(ui.target.filtered)==2 and not ui.target.stage_visible()
    assert ui.target.query.get()=='' and ui.target.format.get()==ui.target.kind.get()=='Todos'
    # Manual mapping must also be cleared by confirmed replacement, not by decline.
    ui.add_items(ui.source.assets[:1],ui.target.assets[:1]);root.update();assert len(ui.pairs)==1
    ui.toggle_language();root.update();old=state();accept[0]=False;ui.scan_catalog(ui.target,[dst]);drain();assert state()==old and prompts[-1][0][0]=='Replace target'
    accept[0]=True;image=write(p/'new.png',colored(32,32));from catalogo import scan
    s=scan([image])[0][0];t=scan([dst])[0][0];z=p/'mod.zip';export_mod([(s,t)],base,z,'Test','1')
    ui.scan_catalog(ui.target,[z]);drain();assert ui.target.existing and not ui.pairs and not ui.pending and len(ui.target.assets)==2
    # Empty target: no confirmation.
    ui.target.show_references();ui.target.clear();root.update();assert not ui.target.assets and not ui.target.existing
    n=len(prompts);ui.scan_catalog(ui.target,[dst]);drain();assert len(prompts)==n and len(ui.target.assets)==2
    # Actual Folder button with existing references only: no prompt in either language.
    n=len(prompts);accept[0]=False
    folder=p/'folder';write(folder/'nested'/'other.cat',cat([[('face',dds(32,32))],[('body',dds(16,16))]]))
    filedialog.askdirectory=lambda **kw:str(folder)
    ui.target.open(True);drain();assert len(prompts)==n and len(ui.target.assets)==2 and {a.name for a in ui.target.assets}=={'face','body'}
    assert not ui.target.stage_visible() and ui.target.tree.winfo_ismapped() and ui.target.table_frame.master is ui.target.references
    for geometry in ('1360x768','1024x600','800x600'):
        root.geometry(geometry);root.update()
        row=ui.target.tree.get_children()[0];assert ui.target.tree.bbox(row),geometry
        x,y,w,h=ui.target.tree.bbox(row)
        visible=root.winfo_containing(ui.target.tree.winfo_rootx()+x+5,ui.target.tree.winfo_rooty()+y+h//2)
        assert visible==ui.target.tree,(geometry,visible,ui.target.tree.winfo_width(),ui.target.tree.winfo_height(),ui.target.frame.winfo_width(),ui.source.frame.winfo_width(),(x,y,w,h))
    ui.toggle_language();root.update();ui.target.open(True);drain();assert len(prompts)==n
    # A loaded ModLoad by itself is a reference, not a newly staged item.
    ui.scan_catalog(ui.target,[z]);drain();assert ui.target.existing and len(prompts)==n
    ui.target.open(True);drain();assert len(prompts)==n and not ui.target.existing
    ui.close();print('PASS TARGET REPLACEMENT: empty, decline, confirm, cancelled picker/scan, no textures, filter reset, manual/automatic mappings, ModLoad, PT/EN, folder reload with references only, visible rows in compact layouts.')
