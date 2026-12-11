"""Reflexions text manager: single screen, automatic glyph generation."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from collections import Counter
import threading, queue
from profile_game import GAME
from reflexions_core import Layout, Workspace, require
from reflexions_classification import LABELS, label
from reflexions_presets import presets

from reflexions_auto_font import load_fonts, english_pairs, prepare_export
from reflexions_import import clone, summary as import_summary, texture_status, font_resource

STR = {
 'Open ModLoad':'Abrir ModLoad','Import modified files':'Importar arquivos modificados','Import folder':'Importar pasta','Import ZIP':'Importar ZIP','Select individual files':'Selecionar arquivos avulsos','Import complete':'Importação concluída','Merge import? Incoming files replace the edits of the same resource. Other resources are kept.':'Combinar importação? Os arquivos recebidos substituem as alterações do mesmo recurso. Os outros recursos serão preservados.','Unverified textures':'Texturas não verificadas','Some texture originals are missing or incompatible. Preserve their patches unchanged anyway? The loader may reject this mod. Full-file export requires compatible originals.':'Alguns originais de texturas estão ausentes ou são incompatíveis. Preservar os patches sem alteração mesmo assim? O ModLoad poderá rejeitar o mod. A exportação de arquivos completos exige originais compatíveis.','Read game files':'Ler arquivos do jogo','Translation language:':'Idioma da tradução:',
 'Complete files as folder':'Arquivos completos em pasta','Complete files as ZIP':'Arquivos completos em ZIP','Cannot reconstruct full files':'Não foi possível reconstruir os arquivos completos','These texture CATs need matching originals. No textures will be silently dropped.':'Estes CATs de textura precisam dos originais correspondentes. Nenhuma textura será descartada silenciosamente.',
 'Full alphabet':'Alfabeto completo','Large alphabet':'Alfabeto grande','The full alphabet can create a large cache. Continue?':'O alfabeto completo pode gerar um cache grande. Continuar?',
 'Category:':'Categoria:','Search:':'Buscar:','Import CSV':'Importar CSV','Export CSV':'Exportar CSV',
 'View mod':'Ver mod','Create ModLoad':'Gerar ModLoad','Export modified files':'Exportar arquivos modificados',
 'Original (EN)':'Original (EN)','Reference (JP)':'Referência (JP)','Translation':'Tradução',
 'Apply':'Aplicar','Restore':'Restaurar','File':'Arquivo','Category':'Categoria','Original':'Original','Modified':'Modificado',
 'Ready. Read the original game files.':'Pronto. Leia os arquivos originais do jogo.',
 'All texts':'Todos os textos','Export complete':'Exportação concluída','Error':'Erro','Working…':'Processando…',
 'Select the game folder':'Selecione a pasta do jogo ou GameData','Discard current edits?':'Descartar as alterações atuais?',
 'Choose output folder':'Escolha a pasta de saída','Use':'Usar','All':'Todos','None':'Nenhum',
 'Close':'Fechar','Selected edits will be exported. Fonts are generated automatically.':'As alterações marcadas serão exportadas. Os glifos são gerados automaticamente.',
 'No editable text matches the filter.':'Nenhum texto editável corresponde ao filtro.',
 'New project':'Novo projeto','Save project':'Salvar projeto','Open project':'Abrir projeto','Project':'Projeto',
 'Start a new project? Current text edits, imported fonts and textures will be cleared. Saved projects and original game files will remain unchanged.':'Iniciar um novo projeto? As alterações de texto, fontes e texturas importadas serão limpas. Os projetos salvos e os arquivos originais do jogo permanecerão intactos.',
 'Export CSV includes the current filter.':'O CSV exportado inclui o filtro atual.',
 'Export CSV includes only selected rows.':'O CSV inclui somente as linhas selecionadas.',
 'Shift + click: range · Ctrl + click: separate rows · Ctrl + A: select visible rows · Esc: clear':'Shift + clique: intervalo · Ctrl + clique: linhas separadas · Ctrl + A: selecionar visíveis · Esc: limpar',
 'Some writing systems require engine support for shaping and direction; in-game support is experimental.':'Algumas escritas exigem composição e direção de texto na engine; o suporte no jogo é experimental.'
}

class Manager:
    def __init__(self, root):
        self.root=root;root.title('Reflexions · Text Manager V1.0 Beta');root.geometry('1120x690');root.minsize(940,560)
        ttk.Style(root).theme_use('clam');ttk.Style(root).configure('.',font=('Segoe UI',9))
        self.ws=None;self.fonts=[];self.rows={};self.visible=[];self.catmap={};self.excluded=set();self.active=None;self.busy=False;self.controls=[];self.labels=[];self.review=None;self.ids={};self.reverse={};self.rebuilding=False;self.pending_textures=[]
        self.presets=presets();self.full_alphabet=tk.BooleanVar(value=False);self.language=tk.StringVar(value='Português (Brasil)');self.eng=True;self.category=tk.StringVar();self.query=tk.StringVar();self.status=tk.StringVar(value=self.tr('Ready. Read the original game files.'));self.summary=tk.StringVar();self.info=tk.StringVar();self.q=queue.Queue()
        top=ttk.Frame(root,padding=(10,8));top.pack(fill='x')
        self.button(top,'Read game files',self.open_game).pack(side='left');self.lab(top,'Translation language:').pack(side='left',padx=(12,4))
        self.lang=ttk.Combobox(top,state='readonly',textvariable=self.language,values=list(self.presets),width=32);self.lang.pack(side='left');self.controls.append((self.lang,'readonly'));self.lang.bind('<<ComboboxSelected>>',self.choose_language)
        self.full=ttk.Checkbutton(top,text=self.tr('Full alphabet'),variable=self.full_alphabet,command=self.update_summary);self.full.pack(side='left',padx=(8,0));self.labels.append((self.full,'Full alphabet'));self.controls.append((self.full,'normal'))
        self.toggle=ttk.Button(top,text='Português',command=self.toggle_language);self.toggle.pack(side='right');self.controls.append((self.toggle,'normal'))
        imp=ttk.Frame(root,padding=(10,2));imp.pack(fill='x')
        self.button(imp,'New project',self.new_project).pack(side='left',padx=(0,4));self.button(imp,'Save project',self.save_project).pack(side='left',padx=(0,4));self.button(imp,'Open project',self.open_project).pack(side='left',padx=(0,10));self.button(imp,'Open ModLoad',self.open_modload).pack(side='left');self.button(imp,'Import modified files',self.open_modified).pack(side='left',padx=(6,10))
        ttk.Label(imp,textvariable=self.status,wraplength=770).pack(side='left',fill='x',expand=True)
        bar=ttk.Frame(root,padding=(10,5));bar.pack(fill='x');self.lab(bar,'Category:').pack(side='left')
        self.combo=ttk.Combobox(bar,state='readonly',textvariable=self.category,width=36);self.combo.pack(side='left',padx=(5,12));self.controls.append((self.combo,'readonly'));self.combo.bind('<<ComboboxSelected>>',lambda _:self.refresh())
        self.lab(bar,'Search:').pack(side='left');self.search=ttk.Entry(bar,textvariable=self.query);self.search.pack(side='left',fill='x',expand=True,padx=5);self.controls.append((self.search,'normal'))
        self.button(bar,'Import CSV',self.import_csv).pack(side='left',padx=(8,3));self.button(bar,'Export CSV',self.export_csv).pack(side='left')
        ttk.Label(root,textvariable=self.summary,padding=(10,2)).pack(anchor='w')
        host=ttk.Frame(root,padding=(10,0));host.pack(fill='both',expand=True);self.tree=ttk.Treeview(host,columns=('File','Category','Original','Modified'),show='headings',selectmode='extended',height=13)
        for c,w in zip(self.tree['columns'],(98,170,330,330)):self.tree.heading(c,text=self.tr(c));self.tree.column(c,width=w,minwidth=80,stretch=c in ('Original','Modified'))
        sy=ttk.Scrollbar(host,orient='vertical',command=self.tree.yview);self.tree.configure(yscrollcommand=sy.set);self.tree.pack(side='left',fill='both',expand=True);sy.pack(side='right',fill='y');self.tree.bind('<<TreeviewSelect>>',self.select)
        self.tree.bind('<Control-a>',self.select_all_visible);self.tree.bind('<Control-A>',self.select_all_visible);self.tree.bind('<Escape>',self.clear_selection)
        self.lab(root,'Shift + click: range · Ctrl + click: separate rows · Ctrl + A: select visible rows · Esc: clear').pack(anchor='w',padx=10,pady=(2,0))
        self.tree.tag_configure('edited',foreground='#087a49');self.tree.tag_configure('excluded',foreground='#777777')
        ed=ttk.Frame(root,padding=(10,6));ed.pack(fill='x');ed.columnconfigure(0,weight=1);ed.columnconfigure(1,weight=1);ed.columnconfigure(2,weight=1)
        self.original,self.jp,self.translation=[self.editor(ed,i,t) for i,t in enumerate(('Original (EN)','Reference (JP)','Translation'))];self.translation.bind('<Control-Return>',lambda _:self.guard(self.commit))
        actions=ttk.Frame(root,padding=(10,3));actions.pack(fill='x');ttk.Label(actions,textvariable=self.info).pack(side='left',fill='x',expand=True);self.button(actions,'Restore',self.restore).pack(side='right',padx=4);self.button(actions,'Apply',self.commit).pack(side='right')
        footer=ttk.Frame(root,padding=(10,8));footer.pack(fill='x');self.button(footer,'View mod',self.show_review).pack(side='left');self.button(footer,'Create ModLoad',lambda:self.export('modload')).pack(side='right',ipadx=9,ipady=4);self.button(footer,'Export modified files',self.choose_full_export).pack(side='right',padx=7,ipady=4)
        self.query.trace_add('write',lambda *_:self.schedule_refresh());self.timer=None;self.menu();self.refresh();root.protocol('WM_DELETE_WINDOW',lambda:self.guard(self.close))
    def choose_language(self,_=None):
        # Language selection is independent of the interface language.
        self.update_summary()
    def tr(self,s):return s if self.eng else STR.get(s,s)
    def lab(self,parent,s):w=ttk.Label(parent,text=self.tr(s));self.labels.append((w,s));return w
    def button(self,parent,s,fn):w=ttk.Button(parent,text=self.tr(s),command=lambda:self.guard(fn));self.labels.append((w,s));self.controls.append((w,'normal'));return w
    def editor(self,parent,col,s):
        f=ttk.Frame(parent);f.grid(row=0,column=col,sticky='nsew',padx=3);self.lab(f,s).pack(anchor='w');t=tk.Text(f,height=5,wrap='word',font=('Segoe UI',10),undo=True);t.pack(fill='both',expand=True);t.configure(state='disabled' if col!=2 else 'normal');return t
    def menu(self):
        m=tk.Menu(self.root);p=tk.Menu(m,tearoff=False);p.add_command(label=self.tr('New project'),command=lambda:self.guard(self.new_project));p.add_separator();p.add_command(label=self.tr('Save project'),command=lambda:self.guard(self.save_project));p.add_command(label=self.tr('Open project'),command=lambda:self.guard(self.open_project));m.add_cascade(label=self.tr('Project'),menu=p);self.root.configure(menu=m)
    def toggle_language(self):
        if self.busy:return
        self.eng=not self.eng;self.toggle.config(text='Português' if self.eng else 'English');
        for w,s in self.labels:
            if w.winfo_exists():w.configure(text=self.tr(s))
        for c in self.tree['columns']:self.tree.heading(c,text=self.tr(c))
        self.menu();self.refresh();self.update_summary()
        if self.review and self.review.winfo_exists():self.review.destroy();self.review=None
    def guard(self,fn):
        if self.busy:return
        try:return fn()
        except Exception as e:messagebox.showerror(self.tr('Error'),str(e),parent=self.root)
    def job(self,work,done):
        if self.busy:return
        self.busy=True;self.status.set(self.tr('Working…'))
        for w,state in self.controls:w.configure(state='disabled')
        self.translation.configure(state='disabled');self.tree.state(['disabled'])
        def run():
            try:self.q.put(('done',work(lambda s:self.q.put(('progress',s)))))
            except Exception as e:self.q.put(('error',str(e)))
        threading.Thread(target=run,daemon=True).start()
        def poll():
            try:
                while True:
                    typ,value=self.q.get_nowait()
                    if typ=='progress':self.status.set(value);continue
                    self.busy=False
                    for w,state in self.controls:w.configure(state=state)
                    self.translation.configure(state='normal');self.tree.state(['!disabled'])
                    if typ=='error':self.update_summary();messagebox.showerror(self.tr('Error'),value,parent=self.root)
                    else:self.guard(lambda:done(value))
                    return
            except queue.Empty:self.root.after(75,poll)
        self.root.after(75,poll)
    def demand(self):require(self.ws is not None,self.tr('Ready. Read the original game files.'))
    def open_game(self):
        self.commit()
        if self.ws and (self.ws.edits or self.ws.staged or self.ws.texture_groups or self.ws.extras) and not messagebox.askyesno(self.tr('Read game files'),self.tr('Discard current edits?'),parent=self.root):return
        folder=filedialog.askdirectory(title=self.tr('Select the game folder')); 
        if not folder:return
        def work(report):
            report('Reading texts / Lendo textos');ws=Workspace(Layout(GAME,folder),allow_partial=True);require(ws.resources,'No supported CATs / Nenhum CAT reconhecido');report('Reading game fonts / Lendo fontes do jogo');return ws,load_fonts(ws)
        def done(result):
            self.ws,self.fonts=result;self.pending_textures=[];self.ws.target_language=self.language.get();self.excluded.clear();self.active=None;self.tree.selection_remove(self.tree.selection());self.ids={};self.reverse={};self.rows={};self.category.set('');self.catmap={};self.query.set('')
            for rel,res in self.ws.resources.items():
                for row in res.rows:
                    if row.editable:self.rows[(rel,row.id)]=(row,res.categories[row.id])
            self.clear_editor();self.refresh();self.update_summary()
        self.job(work,done)
    def schedule_refresh(self):
        if self.timer is not None:self.root.after_cancel(self.timer)
        self.timer=self.root.after(170,self._refresh_timer)
    def _refresh_timer(self):self.timer=None;self.guard(self.refresh)
    def flat(self,s):return s.replace('\n',' ').replace('\r',' ')[:220]
    def update_summary(self):
        if not self.ws:self.status.set(self.tr('Ready. Read the original game files.'));return
        self.ws.target_language=self.language.get();recognized=sum(i.status=='recognized' for i in self.fonts)
        try:english_pairs(self.fonts);ready=True
        except ValueError:ready=False
        self.status.set((f'{len(self.ws.resources)} CATs · {recognized}/{len(self.fonts)} font pairs loaded · '+('Automatic glyphs on export' if ready else 'EN fonts incomplete: mod export blocked')) if self.eng else (f'{len(self.ws.resources)} CATs · {recognized}/{len(self.fonts)} pares de fontes carregados · '+('Glifos automáticos ao exportar' if ready else 'Fontes EN incompletas: exportação de mod bloqueada')))
        from game_text import KNOWN
        if any(r.digest not in KNOWN.values() for r in self.ws.resources.values()):self.status.set(self.status.get()+(' · alternate base; inferred filters' if self.eng else ' · base alternativa; filtros estimados'))
        if self.ws.text_errors:self.status.set(self.status.get()+f' · {len(self.ws.text_errors)} CAT(s) not loaded / não carregado(s)')
        preserved=sum(not font_resource(r) for r in self.ws.staged)+len(self.ws.texture_groups)
        if preserved:self.status.set(self.status.get()+f' · {preserved} '+('preserved resources' if self.eng else 'recursos preservados'))
        if self.pending_textures:self.status.set(self.status.get()+f' · {len(self.pending_textures)} '+('unverified texture CATs' if self.eng else 'CATs de textura não verificados'))
        self.update_counts()
    def update_counts(self):
        if not self.ws:return
        n=len(self.csv_rows());explicit=len(self.tree.selection());edits=len(self.ws.edits);mod=len(self.selected())
        self.summary.set(f'{len(self.visible)} texts · CSV: {n} ({"selected" if explicit else "filter"}) · {edits} edited · Mod: {mod}' if self.eng else f'{len(self.visible)} textos · CSV: {n} ({"seleção" if explicit else "filtro"}) · {edits} alterados · Mod: {mod}')
    def selected_rows(self):
        selected={self.ids[i] for i in self.tree.selection() if i in self.ids}
        return [k for k in self.visible if k in selected]
    def csv_rows(self):
        return self.selected_rows() or list(self.visible)
    def select_all_visible(self,_=None):
        if not self.busy and self.visible:
            self.tree.selection_set(tuple(self.reverse[k] for k in self.visible))
            if self.active not in self.reverse:self.tree.focus(self.reverse[self.visible[0]])
            self.select()
        return 'break'
    def clear_selection(self,_=None):
        if not self.busy:
            self.tree.selection_remove(self.tree.selection());self.select()
        return 'break'
    def refresh(self):
        if self.busy:return
        self.commit(refresh=False)
        chosen=set(self.selected_rows());old_focus=self.ids.get(self.tree.focus());self.rebuilding=True
        old=self.catmap.get(self.category.get(),'all');q=self.query.get().casefold();matched=[];counts=Counter()
        if self.ws:
            for k,(r,cat) in self.rows.items():
                text=self.ws.edits.get(k,'');hay=' '.join((r.en,r.jp,text,k[1],Path(k[0]).name,label(cat,self.eng)))
                if not q or q in hay.casefold():matched.append(k);counts[cat]+=1
        # Only show filters with results in the current search, never empty categories.
        self.catmap={f'{self.tr("All texts")} ({len(matched)})':'all'} if matched else {}
        self.catmap.update({f'{label(c,self.eng)} ({counts[c]})':c for c in LABELS if counts[c]>0})
        if old not in self.catmap.values():old='all'
        self.combo['values']=list(self.catmap);self.category.set(next((s for s,c in self.catmap.items() if c==old),''))
        self.visible=[k for k in matched if old=='all' or self.rows[k][1]==old];self.tree.delete(*self.tree.get_children());self.ids={};self.reverse={}
        for i,k in enumerate(self.visible):
            r,cat=self.rows[k];iid=str(i);self.ids[iid]=k;self.reverse[k]=iid;v=self.ws.edits.get(k,'');self.tree.insert('','end',iid=iid,values=(Path(k[0]).name,label(cat,self.eng),self.flat(r.en),self.flat(v)),tags=(('excluded' if k in self.excluded else 'edited'),) if v else ())
        restored=[self.reverse[k] for k in self.visible if k in chosen]
        if restored:
            self.tree.selection_set(restored)
            focus=self.reverse.get(old_focus)
            if focus not in restored:focus=self.reverse.get(self.active)
            if focus not in restored:focus=restored[0]
            self.tree.focus(focus);self.tree.see(focus)
        else:self.tree.focus('')
        self.rebuilding=False
        self.select();self.update_summary()
    def put(self,w,s,locked=False):w.configure(state='normal');w.delete('1.0','end');w.insert('1.0',s);w.configure(state='disabled' if locked else 'normal');w.edit_reset()
    def clear_editor(self):self.put(self.original,'',True);self.put(self.jp,'',True);self.put(self.translation,'');self.info.set('')
    def select(self,_=None):
        if self.busy or self.rebuilding:return
        sel=self.tree.selection();focus=self.tree.focus();k=self.ids.get(focus if focus in sel else sel[0]) if sel else None
        if k==self.active:self.update_counts();return
        try:self.commit(refresh=False)
        except Exception as e:
            if self.active in self.reverse:
                i=self.reverse[self.active];self.tree.selection_add(i);self.tree.focus(i);self.tree.see(i)
            messagebox.showerror(self.tr('Error'),str(e),parent=self.root);return
        self.active=k
        if k is None:self.clear_editor()
        else:
            r,cat=self.rows[k];self.put(self.original,r.en,True);self.put(self.jp,r.jp,True);self.put(self.translation,self.ws.edits.get(k,r.en));self.info.set(f'{Path(k[0]).name} · {k[1]} · {label(cat,self.eng)}')
        self.update_counts()
    def commit(self,refresh=True):
        if not self.ws or not self.active:return
        k=self.active;r,cat=self.rows[k];v=self.translation.get('1.0','end-1c');old=self.ws.edits.get(k,r.en)
        if v==old:return
        self.ws.edit(*k,v);self.excluded.intersection_update(self.ws.edits)
        iid=getattr(self,'reverse',{}).get(k)
        if iid is not None and self.tree.exists(iid):self.tree.item(iid,values=(Path(k[0]).name,label(cat,self.eng),self.flat(r.en),self.flat(self.ws.edits.get(k,''))),tags=(('excluded' if k in self.excluded else 'edited'),) if k in self.ws.edits else ())
        if refresh:self.refresh()
    def restore(self):
        self.demand()
        if self.active:self.put(self.translation,self.rows[self.active][0].en);self.commit()
    def confirm_import(self):
        self.demand();self.commit()
        return not (self.ws.edits or self.ws.staged or self.ws.texture_groups or self.ws.extras) or messagebox.askyesno(self.tr('Open ModLoad'),self.tr('Merge import? Incoming files replace the edits of the same resource. Other resources are kept.'),parent=self.root)
    def open_modload(self):
        self.demand();p=filedialog.askopenfilename(title=self.tr('Open ModLoad'),filetypes=[('ZIP','*.zip')])
        if p and self.confirm_import():self.import_resources(zip_path=p)
    def open_modified(self):
        self.demand()
        dialog=tk.Toplevel(self.root);dialog.title(self.tr('Import modified files'));dialog.transient(self.root);dialog.resizable(False,False);dialog.grab_set()
        body=ttk.Frame(dialog,padding=14);body.pack(fill='both',expand=True)
        def choose(kind):
            dialog.destroy()
            if kind=='folder':p=filedialog.askdirectory(title=self.tr('Import folder'));args={'folder':p}
            elif kind=='zip':p=filedialog.askopenfilename(title=self.tr('Import ZIP'),filetypes=[('ZIP','*.zip')]);args={'zip_path':p}
            else:p=filedialog.askopenfilenames(title=self.tr('Select individual files'),filetypes=[('Game files','*.cat *.bin *.lds *.mft *.mib *.gxt *.dds *.tzp'),('All files','*.*')]);args={'files':p}
            if p and self.confirm_import():self.import_resources(**args)
        for label_,kind in [('Import folder','folder'),('Import ZIP','zip'),('Select individual files','files')]:
            ttk.Button(body,text=self.tr(label_),command=lambda k=kind:self.guard(lambda:choose(k))).pack(fill='x',pady=3)
        ttk.Button(body,text=self.tr('Close'),command=dialog.destroy).pack(fill='x',pady=(10,0))
    def import_resources(self,zip_path=None,folder=None,files=None):
        ws=self.ws
        def work(report):
            report('Importing mod / Importando mod');temp=clone(ws)
            result=temp.import_zip(zip_path) if zip_path else temp.import_modified(folder,files)
            report('Reading imported font pairs / Lendo fontes importadas');return temp,load_fonts(temp),result
        def done(data):
            self.ws,self.fonts,result=data;self.pending_textures=result['pending'];self.full_alphabet.set(False);self.excluded.clear();self.active=None;self.clear_editor();self.refresh()
            lines=[f"{result['texts']} edited texts / textos alterados",f"{result['font_files']} font files / arquivos de fontes",f"{result['other_files']} other resources / outros recursos",f"{result['textures']} DDS patches / patches DDS ({result['texture_groups']} CATs)"]
            if self.pending_textures:
                lines.append(f"{len(self.pending_textures)} unverified texture CATs / CATs não verificados.\nOriginals required for full-file export / Originais necessários para exportação completa.")
                lines.extend(r for r,_ in self.pending_textures[:3])
            if result.get('font_notes'):
                lines.append('Adaptive font import / Fontes adaptadas:')
                lines.extend(result['font_notes'])
            if result['ignored']:lines.append('Disabled assets / recursos desativados: '+', '.join(result['ignored'][:8]))
            messagebox.showinfo(self.tr('Import complete'),'\n'.join(lines),parent=self.root)
        self.job(work,done)
    def import_csv(self):
        self.demand();self.commit();p=filedialog.askopenfilename(filetypes=[('CSV','*.csv')]);
        if not p:return
        self.ws.import_csv(p);self.active=None;self.clear_editor();self.refresh()
    def export_csv(self):
        self.demand();self.commit();require(self.visible,self.tr('No editable text matches the filter.'))
        rows=self.csv_rows();explicit=bool(self.tree.selection());scope='selected' if explicit else 'filter'
        p=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')],initialfile=f'Reflexions_{scope}_{len(rows)}.csv')
        if p:
            self.ws.export_csv(p,set(rows));messagebox.showinfo(self.tr('Export CSV'),self.tr('Export CSV includes only selected rows.' if explicit else 'Export CSV includes the current filter.')+f'\n{len(rows)}\n{p}',parent=self.root)
    def selected(self):return (set(self.ws.edits)-self.excluded) if self.ws else set()
    def show_review(self):
        self.demand();self.commit()
        if self.review and self.review.winfo_exists():self.review.destroy()
        w=tk.Toplevel(self.root);self.review=w;w.title(self.tr('View mod'));w.geometry('900x480');w.transient(self.root);ttk.Label(w,text=self.tr('Selected edits will be exported. Fonts are generated automatically.')+f'\n{len(self.ws.staged)} '+('preserved files' if self.eng else 'arquivos preservados')+f' · {len(self.ws.texture_groups)} '+('preserved texture CATs' if self.eng else 'CATs de textura preservados'),padding=8).pack(anchor='w')
        frame=ttk.Frame(w,padding=6);frame.pack(fill='both',expand=True);t=ttk.Treeview(frame,columns=('Use','File','Original','Modified'),show='headings',selectmode='extended')
        for c,width in zip(t['columns'],(45,105,300,300)):t.heading(c,text=self.tr(c));t.column(c,width=width,stretch=c in ('Original','Modified'))
        sc=ttk.Scrollbar(frame,command=t.yview);t.config(yscrollcommand=sc.set);sc.pack(side='right',fill='y');t.pack(fill='both',expand=True);keys={str(i):k for i,k in enumerate(self.ws.edits)}
        def fill():
            t.delete(*t.get_children())
            for i,k in keys.items():t.insert('','end',iid=i,values=('☐' if k in self.excluded else '☑',Path(k[0]).name,self.flat(self.rows[k][0].en),self.flat(self.ws.edits[k])))
            self.update_summary()
        def click(event):
            if t.identify_column(event.x)!='#1':return
            i=t.identify_row(event.y)
            if i in keys:
                k=keys[i]
                if k in self.excluded:self.excluded.remove(k)
                else:self.excluded.add(k)
                t.set(i,'Use','☐' if k in self.excluded else '☑');self.update_summary()
                return 'break'
        def all_(yes):self.excluded.clear() if yes else self.excluded.update(keys.values());fill()
        t.bind('<Button-1>',click);b=ttk.Frame(w,padding=6);b.pack(fill='x');ttk.Button(b,text=self.tr('All'),command=lambda:all_(True)).pack(side='left');ttk.Button(b,text=self.tr('None'),command=lambda:all_(False)).pack(side='left',padx=4);ttk.Button(b,text=self.tr('Close'),command=w.destroy).pack(side='right');fill();w.grab_set()
    def choose_full_export(self):
        self.demand();self.commit()
        dialog=tk.Toplevel(self.root);dialog.title(self.tr('Export modified files'));dialog.transient(self.root);dialog.resizable(False,False);dialog.grab_set()
        body=ttk.Frame(dialog,padding=14);body.pack(fill='both',expand=True)
        def choose(kind):
            dialog.destroy();self.guard(lambda:self.export(kind))
        for label_,kind in [('Complete files as folder','folder'),('Complete files as ZIP','fullzip')]:
            ttk.Button(body,text=self.tr(label_),command=lambda k=kind:choose(k)).pack(fill='x',pady=3)
        ttk.Button(body,text=self.tr('Close'),command=dialog.destroy).pack(fill='x',pady=(10,0))
    def export(self,kind):
        self.demand();self.commit();english_pairs(self.fonts);selected=self.selected();preset=self.presets[self.language.get()];lang=self.language.get()
        full=self.full_alphabet.get()
        allow_pending=False
        if kind=='modload' and self.pending_textures:
            allow_pending=messagebox.askyesno(self.tr('Unverified textures'),self.tr('Some texture originals are missing or incompatible. Preserve their patches unchanged anyway? The loader may reject this mod. Full-file export requires compatible originals.'),parent=self.root)
            if not allow_pending:return
        if kind in ('folder','fullzip') and self.pending_textures:
            # Provide a useful diagnostic before the user chooses an output.
            # Recheck: originals may have been restored since import.
            self.pending_textures=texture_status(self.ws)
            if self.pending_textures:
                messagebox.showerror(self.tr('Cannot reconstruct full files'),self.tr('These texture CATs need matching originals. No textures will be silently dropped.')+'\n\n'+'\n'.join(f'{rel}: {error}' for rel,error in self.pending_textures[:5])+f'\n({len(self.pending_textures)} CATs)',parent=self.root);return
        if kind=='folder':dest=filedialog.askdirectory(title=self.tr('Choose output folder'),initialdir=str(self.ws.layout.root))
        else:
            initial=self.ws.layout.root
            if kind=='modload':
                existing=next((p for p in initial.iterdir() if p.is_dir() and p.name.casefold()=='modload'),None)
                if existing is not None:initial=existing
            dest=filedialog.asksaveasfilename(defaultextension='.zip',filetypes=[('ZIP','*.zip')],initialdir=str(initial),initialfile='Reflexions_ModLoad.zip' if kind=='modload' else 'Reflexions_Modified_Files.zip')
        if not dest:return
        self.ws.safe_output(dest,mod=kind=='modload',full=kind!='modload')
        ws=self.ws;items=list(self.fonts);lab=None
        def work(report):
            out,stats=prepare_export(ws,items,preset,selected,report,full_alphabet=full,lab=lab)
            if kind=='folder':path,count=out.export_full_folder(dest,report)
            elif kind=='fullzip':path=Path(dest);count=out.export_full(dest,report)
            else:path=Path(dest);count=len((lambda m:m['assets']+m.get('texture_groups',[]))(out.export_mod(dest,path.stem,'1.0','balanced',report,allow_pending_textures=allow_pending)))
            return path,count,sum(s['added'] for s in stats),sum(s['lab_reused'] for s in stats),sum(s['bytes'] for s in stats)
        def done(result):
            self.update_summary();path,count,added,reused,cache=result;msg=f'{count} files / arquivos · {added} glyphs / glifos\nFont resources / fontes: {cache/2**20:.1f} MiB\n{path}'
            if 'Latim'!=preset['script']:msg+='\n\n'+self.tr('Some writing systems require engine support for shaping and direction; in-game support is experimental.')
            messagebox.showinfo(self.tr('Export complete'),msg,parent=self.root)
        self.job(work,done)
    def new_project(self):
        if self.ws is None:
            return self.open_game()
        # Do not commit a draft before confirmation: cancelling must leave the
        # current editor (even an invalid/unfinished draft) exactly as it was.
        dirty_editor = self.active is not None and self.translation.get('1.0','end-1c') != self.ws.edits.get(self.active,self.rows[self.active][0].en)
        if (dirty_editor or self.ws.edits or self.ws.staged or self.ws.texture_groups or self.ws.extras) and not messagebox.askyesno(self.tr('New project'),self.tr('Start a new project? Current text edits, imported fonts and textures will be cleared. Saved projects and original game files will remain unchanged.'),parent=self.root):
            return
        # Keep the immutable original text catalog and selected language, but
        # reconstruct the font inventory without any staged replacements.
        temp=clone(self.ws);temp.edits.clear();temp.staged.clear();temp.texture_groups.clear();temp.extras.clear()
        def work(report):
            report('Reading original fonts / Lendo fontes originais');return temp,load_fonts(temp)
        def done(result):
            self.ws,self.fonts=result;self.pending_textures=[];self.excluded.clear()
            self.active=None;self.clear_editor()
            if self.review and self.review.winfo_exists():self.review.destroy()
            self.review=None
            self.tree.selection_remove(self.tree.selection());self.tree.focus('')
            self.category.set('');self.catmap={};self.query.set('')
            if self.timer is not None:self.root.after_cancel(self.timer);self.timer=None
            self.refresh()
            self.tree.yview_moveto(0)
        self.job(work,done)
    def save_project(self):
        self.demand();self.commit();p=filedialog.asksaveasfilename(defaultextension='.senproj',filetypes=[('Project','*.senproj')]);
        if p:self.ws.target_language=self.language.get();self.ws.save_project(p)
    def open_project(self):
        self.demand();self.commit();p=filedialog.askopenfilename(filetypes=[('Project','*.senproj')]);
        if p:
            temp=clone(self.ws)
            def work(report):
                report('Reading project / Lendo projeto');temp.load_project(p);return temp,load_fonts(temp),texture_status(temp)
            def done(result):
                self.ws,self.fonts,self.pending_textures=result
                if self.ws.target_language in self.presets:self.language.set(self.ws.target_language)
                self.excluded.clear();self.active=None;self.clear_editor();self.refresh()
            self.job(work,done)
    def close(self):
        if self.busy:return
        self.commit()
        if self.ws and (self.ws.edits or self.ws.staged or self.ws.texture_groups or self.ws.extras) and not messagebox.askyesno(self.tr('Close'),self.tr('Discard current edits?'),parent=self.root):return
        self.root.destroy()

if __name__=='__main__':
    root=tk.Tk();Manager(root);root.mainloop()
