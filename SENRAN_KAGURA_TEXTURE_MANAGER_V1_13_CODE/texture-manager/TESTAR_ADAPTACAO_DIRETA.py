"""Two explicit target modes; cross-game drag with different names and sizes."""
import tempfile,time,tkinter as tk
from pathlib import Path
from tkinter import filedialog,messagebox,simpledialog
from TESTAR import dds
from TESTAR_CATALOGO import cat
from TESTAR_SHINOVI import mixed_cat
from TESTAR_MODLOAD import write,colored,verify_zip
from catalogo import scan
from mod_texture import Base,materialize_mod,edit_container
from ADAPTADOR import Adapter
with tempfile.TemporaryDirectory() as d:
    p=Path(d);root=tk.Tk();ui=Adapter(root);ui.cache_path=p/'cache.sqlite3';root.geometry('1024x600');root.update();errors=[];infos=[];prompts=[]
    messagebox.showerror=lambda *a,**k:errors.append(a);messagebox.showwarning=lambda *a,**k:errors.append(a);messagebox.showinfo=lambda *a,**k:infos.append(a);messagebox.askyesno=lambda *a,**k:prompts.append(a) or True;root.report_callback_exception=lambda *a:errors.append(a)
    def drain():
        end=time.monotonic()+30
        while ui.busy and time.monotonic()<end:root.update();time.sleep(.015)
        root.update();assert not ui.busy and not errors,errors
    def drag(name,widget,xy=None):
        time.sleep(.55);now=int(time.monotonic()*1000)&0x7fffffff;t=ui.source.tree;root.update();row=next(i for i,a in ui.source.ids.items() if a.name==name);x,y,w,h=t.bbox(row);sx=x+5;sy=y+h//2;tx,ty=xy or (widget.winfo_width()//2,widget.winfo_height()//2);rx=widget.winfo_rootx()+tx;ry=widget.winfo_rooty()+ty
        t.event_generate('<ButtonPress-1>',time=now,x=sx,y=sy,rootx=t.winfo_rootx()+sx,rooty=t.winfo_rooty()+sy);root.update();t.event_generate('<B1-Motion>',time=now+20,x=rx-t.winfo_rootx(),y=ry-t.winfo_rooty(),rootx=rx,rooty=ry);root.update();t.event_generate('<ButtonRelease-1>',time=now+40,x=rx-t.winfo_rootx(),y=ry-t.winfo_rooty(),rootx=rx,rooty=ry);root.update();assert not errors,errors
    def drop(name,target):
        t=ui.target.tree;row=next(i for i,a in ui.target.ids.items() if a.name==target);x,y,w,h=t.bbox(row);drag(name,t,(x+5,y+h//2))
    raw=cat([[('source_skin',dds(64,64))],[('source_eye',dds(16,16))]]);f=write(p/'source'/'pl08_00_H.cat',raw);a=scan([f])[0];png=scan([write(p/'color.png',colored(64,64))])[0][0];new,_=edit_container(raw,a[0].loc,[(png,a[0]),(png,a[1])],'contain');f.write_bytes(new)
    target_raw=mixed_cat();dst=write(p/'game'/'2D'/'pl08_00_head.cat',target_raw);base=Base('Shinovi Versus',p/'game');ui.bases['Shinovi Versus']=base;ui.source.game.set('Estival Versus');ui.target.game.set('Shinovi Versus')
    ui.scan_catalog(ui.source,[f]);drain();assert ui.target.stage_visible() and ui.target.tabs.tab(ui.target.references,'state')=='hidden'
    drag('source_skin',ui.target.stage_tree);assert len(ui.pending)==1
    ui.scan_catalog(ui.target,[dst]);drain();assert len(prompts)==1 and not ui.pending and not ui.target.stage_visible() and ui.target.tabs.tab(ui.target.stage,'state')=='hidden'
    drop('source_skin','head');assert len(ui.pairs)==1 and not ui.pending and not ui.target.stage_visible(),(ui.pairs,ui.pending,ui.target.stage_visible(),infos,ui.target.tree.winfo_geometry(),ui.target.frame.winfo_geometry())
    drop('source_eye','eyes');assert len(ui.pairs)==2 and not ui.pending and not ui.target.stage_visible()
    assert {ref.name for _,ref in ui.pairs.values()}=={'head','eyes'}
    assert sum('adapted' in ui.target.tree.item(i,'tags') for i in ui.target.ids)==2
    # Drop on empty background, or send with no selected ref, must not create automatic entries.
    ui.target.clear_selection();ui.source.clear_selection();ui.source.tree.selection_set(next(i for i,a in ui.source.ids.items() if a.name=='source_skin'));ui.add_pairs();assert not ui.pending and len(ui.pairs)==2 and infos
    ui.show_mod();root.update();assert {ui.mod_review_tree.item(i,'values')[3] for i in ui.mod_review_tree.get_children()}=={'head','eyes'};ui.mod_review.destroy()
    ui.target.clear_selection();ui.target.tree.selection_set(next(i for i,a in ui.target.ids.items() if a.name=='eyes'));ui.remove_reference_pairs();assert len(ui.pairs)==1
    ui.source.clear_button.invoke();root.update();assert len(ui.pairs)==1 and not ui.source.assets and not ui.target.stage_visible()
    ui.target.clear_selection();ui.target.tree.selection_set(next(i for i,a in ui.target.ids.items() if a.name=='head'));filedialog.askdirectory=lambda **k:str(p);ui.target.extract_original_button.invoke();drain();native=next(ui.last_run.glob('*.dds')).read_bytes()
    simpledialog.askstring=lambda *a,**k:'Test';out=p/'result.zip';filedialog.asksaveasfilename=lambda **k:str(out);ui.export_modload();drain();assert verify_zip(out,base)
    folder,_=materialize_mod(out,base,p);after={a.name:a for a in scan([folder])[0]};before={a.name:a for a in scan([dst])[0]};assert after['head'].raw()==native and after['head'].raw()!=before['head'].raw() and after['head'].width==32;assert after['skin'].raw()==before['skin'].raw() and after['eyes'].raw()==before['eyes'].raw();assert dst.read_bytes()==target_raw
    for g in ('1360x768','1024x600','800x600'):
        root.geometry(g);root.update();assert ui.target.tree.winfo_ismapped() and ui.target.tree.bbox(ui.target.tree.get_children()[0]);assert not ui.target.stage_tree.winfo_ismapped()
    ui.target.clear_button.invoke();root.update();assert not ui.target.assets and not ui.pairs and ui.target.stage_visible();ui.close();print('PASS DIRECT: empty mod versus loaded refs, differently named cross-game drag, two replacements without leaving refs, remove, export exact selected changes, source cleared, compact UI, original intact')
