"""Regression: mixed archives, reset filters, staged search, adapted extraction."""
import tempfile,time,zipfile,tkinter as tk
from pathlib import Path
from tkinter import messagebox,filedialog,simpledialog
from PIL import Image
from TESTAR import dds,pattern,png
from TESTAR_CATALOGO import cat
from TESTAR_MODLOAD import write,verify_zip
from catalogo import scan
from mod_texture import Base,materialize_mod
from ADAPTADOR import Adapter

with tempfile.TemporaryDirectory() as d:
    p=Path(d);root=tk.Tk();ui=Adapter(root);ui.cache_path=p/'cache.sqlite';root.geometry('1024x600');root.update();errors=[]
    messagebox.showerror=lambda *a,**k:errors.append(a);messagebox.showwarning=lambda *a,**k:errors.append(a);messagebox.showinfo=lambda *a,**k:None;messagebox.askyesno=lambda *a,**k:True;root.report_callback_exception=lambda *a:errors.append(a)
    def drain():
        end=time.monotonic()+30
        while ui.busy and time.monotonic()<end:root.update();time.sleep(.02)
        root.update();assert not ui.busy and not errors,errors
    bad=write(p/'broken.zip',b'PK\x03\x04 incomplete archive');raw=cat([[('skin',dds(32,32))],[('hair',dds(16,16))]])
    dst=write(p/'game'/'GameData'/'body.cat',raw);base=Base('Peach Ball',p/'game');ui.bases['Peach Ball']=base
    src=write(p/'image.png',png(pattern((64,64))))
    good=p/'good.zip'
    with zipfile.ZipFile(good,'w') as z:z.writestr('image.png',src.read_bytes());z.writestr('broken_inner.zip',b'broken')
    ui.source.game.set('Peach Ball');ui.target.game.set('Peach Ball');ui.source.query.set('nothing');ui.source.format.set('PNG');ui.source.kind.set('Avulsa');ui.source.refilter()
    ui.scan_catalog(ui.source,[bad,dst,good]);drain();assert len(ui.source.assets)==len(ui.source.filtered)==3 and len(ui.source.notes)>=2,ui.source.notes
    assert any('broken.zip' in n for n in ui.source.notes) and any('broken_inner.zip' in n for n in ui.source.notes)
    assert ui.source.query.get()=='' and ui.source.format.get()==ui.source.kind.get()=='Todos'
    ui.scan_catalog(ui.target,[bad,dst]);drain();assert len(ui.target.filtered)==2 and any('broken.zip' in n for n in ui.target.notes)
    image=next(a for a in ui.source.assets if a.name=='image.png' or a.kind=='png');skin,hair=ui.target.assets
    ui.add_items([image],[skin,hair]);root.update();assert len(ui.pairs)==len(ui.target.stage_rows)==2
    ui.target.query.set('nome:skin');ui.target.run_filter();root.update();assert len(ui.target.stage_rows)==1 and len(ui.pairs)==2
    ui.target.clear_selection();ui.target.tree.selection_set(*ui.target.ids);ui.remove_reference_pairs();assert len(ui.pairs)==1 and not ui.target.stage_rows
    ui.target.query.set('');ui.target.run_filter();root.update();assert len(ui.target.stage_rows)==1
    ui.target.tree.selection_set(next(i for i,a in ui.target.ids.items() if a.name=="hair"));filedialog.askdirectory=lambda **k:str(p);ui.target.extract_original_button.invoke();drain();native=next(ui.last_run.glob('*.dds')).read_bytes()
    ui.target.extract_png_button.invoke();drain();im=Image.open(next(ui.last_run.glob('*.png')));assert im.size==(16,16) and im.convert('RGBA').getchannel('A').getextrema()[0]<255
    simpledialog.askstring=lambda *a,**k:'Test';out=p/'selected.zip';filedialog.asksaveasfilename=lambda **k:str(out);ui.export_modload();drain();assert verify_zip(out,base)
    folder,_=materialize_mod(out,base,p);final=scan([folder])[0];assert final[0].raw()==skin.raw() and final[1].raw()==native and dst.read_bytes()==raw
    # A different selected game must not export the existing queue.
    ui.target.game.set('Reflexions');ui.export_modload();assert errors and len(ui.pairs)==1;errors.clear()
    ui.close();print('PASS REVIEW: broken external/nested ZIP, valid CAT/ZIP, reset filters, staged search and selective removal, extracted DDS matches rebuilt mod, PNG dimensions/alpha, wrong-game protection, originals intact')
