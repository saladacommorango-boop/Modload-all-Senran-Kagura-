"""Direct extraction buttons, both panels and languages, no target base."""
import tempfile,time
from pathlib import Path
from PIL import Image
from TESTAR import dds
from TESTAR_CATALOGO import cat
from TESTAR_MODLOAD import write
from ADAPTADOR import Adapter
import tkinter as tk
from tkinter import messagebox,filedialog

def main():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);root=tk.Tk();ui=Adapter(root);ui.cache_path=p/'cache.sqlite';root.geometry('1024x600');root.update()
        errors=[];infos=[];prompts=[]
        messagebox.showerror=lambda *a,**k:errors.append(a);messagebox.showwarning=lambda *a,**k:errors.append(a);messagebox.showinfo=lambda *a,**k:infos.append(a);root.report_callback_exception=lambda *a:errors.append(a)
        def askdir(**kw):prompts.append(kw);return str(p)
        filedialog.askdirectory=askdir
        def drain():
            end=time.monotonic()+30
            while ui.busy and time.monotonic()<end:root.update();time.sleep(.02)
            root.update();assert not ui.busy and not errors,errors
        f=write(p/'body.cat',cat([[('skin',dds(32,32))],[('hair',dds(16,16))]]));ui.scan_catalog(ui.source,[f]);drain()
        ui.source.extract_png_button.invoke();assert len(prompts)==0 and infos
        ui.source.tree.selection_set(*ui.source.ids);root.update();ui.source.extract_png_button.invoke();drain()
        images=list(ui.last_run.glob('*.png'));assert len(images)==2 and not ui.target.assets and not ui.bases
        assert sorted(Image.open(x).size for x in images)==[(16,16),(32,32)]
        ui.source.extract_original_button.invoke();drain();assert len(list(ui.last_run.glob('*.dds')))==2
        ui.add_pairs();root.update();ui.target.stage_tree.selection_set(*ui.target.stage_rows);root.update()
        ui.target.extract_png_button.invoke();drain();assert len(list(ui.last_run.glob('*.png')))==2 and not ui.bases
        ui.toggle_language();root.update();assert ui.source.extract_png_button.cget('text')=='Extract PNG'
        ui.target.extract_original_button.invoke();drain();assert len(list(ui.last_run.glob('*.dds')))==2 and not ui.bases
        ui.clear_stage=lambda:None
        for geom in ('1360x768','1024x600','800x500'):
            root.geometry(geom);root.update()
            for pane in (ui.source,ui.target):
                for b in (pane.extract_png_button,pane.extract_original_button):
                    assert b.winfo_ismapped() and b.winfo_rootx()+b.winfo_width()<=pane.frame.winfo_rootx()+pane.frame.winfo_width()+1,(geom,b.cget('text'))
        assert len(prompts)==4
        ui.close();print('PASS EXTRACTION: actual buttons, native and PNG, source and staged target, empty references, both languages, compact layout')
if __name__=='__main__':main()
