"""Drag a texture into the actual empty mod panel, export selectively, no reference file."""
import tempfile,time
from pathlib import Path
from TESTAR import dds
from TESTAR_CATALOGO import cat
from TESTAR_MODLOAD import write,colored,verify_zip
from catalogo import scan
from mod_texture import Base,edit_container,materialize_mod

def gui():
    import tkinter as tk
    from tkinter import messagebox,filedialog,simpledialog
    from ADAPTADOR import Adapter
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);root=tk.Tk();ui=Adapter(root);root.geometry('1024x600');root.update();errors=[];prompts=[]
        messagebox.showerror=lambda *a,**k:errors.append(a);messagebox.showwarning=lambda *a,**k:errors.append(a);messagebox.showinfo=lambda *a,**k:None;messagebox.askyesno=lambda *a,**k:True;root.report_callback_exception=lambda *a:errors.append(a)
        def drain():
            end=time.monotonic()+30
            while ui.busy and time.monotonic()<end:root.update();time.sleep(.02)
            root.update();assert not ui.busy and not errors,errors
        raw=cat([[('skin',dds(32,32))],[('hair',dds(16,16))]]);f=write(p/'game'/'GameData'/'body.cat',raw);base=Base('Peach Ball',p/'game');a=scan([f])[0];image=scan([write(p/'src.png',colored(32,32))])[0][0];new,_=edit_container(raw,a[0].loc,[(image,t) for t in a],'contain');modified=write(p/'modified'/'body.cat',new)
        ui.source.game.set('Peach Ball');ui.scan_catalog(ui.source,[modified]);drain();assert ui.target.stage_visible() and not ui.target.assets
        def drag(row,widget,xy=None):
            time.sleep(.55);t=ui.source.tree;root.update();x,y,w,h=t.bbox(row);sx=x+5;sy=y+h//2;tx,ty=xy or (widget.winfo_width()//2,widget.winfo_height()//2);rx=widget.winfo_rootx()+tx;ry=widget.winfo_rooty()+ty
            t.event_generate('<ButtonPress-1>',x=sx,y=sy,rootx=t.winfo_rootx()+sx,rooty=t.winfo_rooty()+sy);root.update()
            t.event_generate('<B1-Motion>',x=rx-t.winfo_rootx(),y=ry-t.winfo_rooty(),rootx=rx,rooty=ry);root.update()
            t.event_generate('<ButtonRelease-1>',x=rx-t.winfo_rootx(),y=ry-t.winfo_rooty(),rootx=rx,rooty=ry);root.update();assert not errors,errors
        row=next(i for i,x in ui.source.ids.items() if x.name=='skin');drag(row,ui.target.stage_tree)
        assert len(ui.target.stage_rows)==1 and len(ui.pending)==1 and not ui.target.assets
        ui.mode.set('Recortar para preencher');ui.resolution.set('HD 2048');ui.toggle_language();root.update();assert ui.source.frame.cget('text')=='SOURCE — any texture';assert ui.target.tabs.tab(ui.target.stage,'text')=='Mod contents (1)';assert ui.mode.get()=='Recortar para preencher' and ui.resolution.get()=='HD 2048';assert len(ui.pending)==1;ui.mode.set('Enquadrar (sem cortar)');ui.resolution.set('Original do alvo');assert next(iter(ui.target.stage_rows.values()))[2].name=='skin';assert ui.target.displayed_selection()[0].name=='skin';assert not prompts
        drag(row,ui.target.stage_tree);assert len(ui.pending)==1
        row2=next(i for i,x in ui.source.ids.items() if x.name=='hair');drag(row2,ui.target.stage_tree);assert len(ui.pending)==2,(list(ui.pending),ui.source.tree.bbox(row2),ui.source.tree.winfo_geometry(),ui.target.stage_tree.winfo_geometry())
        ui.target.stage_tree.selection_set(next(i for i,(_,_,a) in ui.target.stage_rows.items() if a.name=='hair'));ui.remove_staged();assert len(ui.pending)==1
        def askdir(**k):prompts.append(k);return str(base.dir)
        filedialog.askdirectory=askdir;simpledialog.askstring=lambda *a,**k:'Test';out=p/'selected.zip';filedialog.asksaveasfilename=lambda **k:str(out);ui.export_modload();drain();assert len(prompts)==1 and not ui.target.assets and out.exists();assert verify_zip(out,base)
        folder,_=materialize_mod(out,base,p);final=scan([folder])[0];mod=scan([modified])[0];assert final[0].raw()==mod[0].raw() and final[1].raw()==a[1].raw() and f.read_bytes()==raw
        # Manual references remain optional; drop directly onto actual reference row.
        ui.clear_stage();ui.scan_catalog(ui.target,[f]);drain();assert not ui.target.stage_visible();t=ui.target.tree;root.update();r=next(i for i,a in ui.target.ids.items() if a.name=='hair');x,y,w,h=t.bbox(r);drag(row,t,(x+5,y+h//2));assert not ui.target.stage_visible() and len(ui.pairs)==1 and not ui.pending;assert next(iter(ui.pairs.values()))[1].name=='hair'
        for geom in ('1360x768','1024x600','800x500'):
            root.geometry(geom);root.update()
            assert ui.target.tree.winfo_ismapped() and ui.target.tabs.tab(ui.target.stage,"state")=="hidden"
            for b in [b for b in ui.controls if b.winfo_ismapped()]:assert b.winfo_rootx()+b.winfo_width()<=root.winfo_rootx()+root.winfo_width()+1 and b.winfo_rooty()+b.winfo_height()<=root.winfo_rooty()+root.winfo_height()+1,(geom,b.cget('text'))
        ui.toggle_language();root.update();assert ui.target.tabs.tab(ui.target.stage,'text')=='Conteúdo do mod (1)' and ui.source.frame.cget('text')=='ORIGEM — qualquer textura';assert len(ui.pairs)==1;ui.close();print('PASS LANGUAGE: real Tk drag events, visible mod, no target files, removal, selective verified export, manual drop, compact UI')
if __name__=='__main__':gui()
