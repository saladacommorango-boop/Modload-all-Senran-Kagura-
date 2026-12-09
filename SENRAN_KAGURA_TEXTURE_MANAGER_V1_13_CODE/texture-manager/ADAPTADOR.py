"""Independent read-only texture browser and reference adapter (Tk)."""
from __future__ import annotations
import os, sys, queue, threading, time, tempfile, copy, tkinter as tk
from i18n import ttk, filedialog, messagebox, simpledialog, tr, switch, DisplayVar, ChoiceVar
import i18n
from pathlib import Path
from PIL import Image, ImageTk
from motor import decode, convert_resolution, require
from auto_target import resolve_members, changed_members
from catalogo import scan, export_assets, export_staged, adapt_pairs, filter_assets, name_key
from mod_texture import EXES, Base, DestinationPathError, ALLOWED, is_modload, materialize_mod, export_mod, export_modified_files, PROFILES, base_hint, modload_game, raw_container, read_file

GAMES=('Estival Versus','Burst Re:Newal','Shinovi Versus','Reflexions','Peach Ball','Bon Appétit!','Peach Beach Splash','Ninja Wars')
RESOLUTIONS={'Original do alvo':'native','Preservar origem (até 4K)':'source','HD 1024':'1024','HD 2048':'2048','HD 4096':'4096'}
MODES={'Enquadrar (sem cortar)':'contain','Proporção exata':'strict','Esticar para alvo':'stretch','Recortar para preencher':'crop'}
FILES=[('Recursos de textura','*.cat *.zip *.mib *.bin *.lds *.gxt *.gim *.tex *.dat *.pak *.arc *.pck *.tm2 *.gtx *.dds *.png *.jpg *.jpeg *.bmp *.tga *.webp *.tif *.tiff'),('Todos os arquivos','*.*')]
PAGE=350

class CatalogPane:
    def __init__(self,app,parent,title,game,multiple):
        self.app=app;self.existing={};self.base=None;self.assets=[];self.notes=[];self.filtered=[];self.page=0;self.ids={};self.query=tk.StringVar();self.game=ChoiceVar(value=game);self.count=DisplayVar(value='Nenhuma textura');self.timer=None;self.sort_key=None;self.sort_reverse=False;self.marked={};self.format=ChoiceVar(value='Todos');self.kind=ChoiceVar(value='Todos')
        self.is_target=title.startswith('ALVO');self.frame=ttk.LabelFrame(parent,text=title,padding=5)
        top=ttk.Frame(self.frame);top.pack(fill='x');ttk.Combobox(top,textvariable=self.game,values=[tr(v) for v in app.games],state='readonly',width=18).pack(side='left',fill='x',expand=True)
        self.capability=DisplayVar(value='');ttk.Label(top,textvariable=self.capability,foreground='#ab2626').pack(side='right',padx=2);self.game.trace_add('write',self.update_capability);self.update_capability()
        top=ttk.Frame(self.frame);top.pack(fill='x',pady=(2,0))
        self.files_button=app.button(top,'Arquivos / ZIP',lambda:self.open(False));self.files_button.pack(side='left',padx=2);self.folder_button=app.button(top,'Pasta',lambda:self.open(True));self.folder_button.pack(side='left',padx=2);self.clear_button=app.button(top,'Limpar' if self.is_target else 'Limpar origem',self.clear);self.clear_button.pack(side='left')
        row=ttk.Frame(self.frame);row.pack(fill='x',pady=4);ttk.Label(row,text='Buscar:').pack(side='left');ttk.Entry(row,textvariable=self.query).pack(side='left',fill='x',expand=True,padx=3);self.extract_png_button=app.button(row,'Extrair PNG',lambda:self.extract(True));self.extract_png_button.pack(side='right',padx=(2,0));self.extract_original_button=app.button(row,'Extrair original',lambda:self.extract(False));self.extract_original_button.pack(side='right')
        if title.startswith('ORIGEM'):app.button(top,'Marcar alteradas',app.select_changed).pack(side='left',padx=2)
        # Give the reference controls a real Notebook-page parent. Repacking
        # siblings into a page can leave the catalog obscured on some Tk builds.
        if self.is_target:
            self.tabs=ttk.Notebook(self.frame);self.tabs.pack(fill='both',expand=True)
            self.stage=ttk.Frame(self.tabs);self.references=ttk.Frame(self.tabs)
            self.tabs.add(self.stage,text=tr('Conteúdo do mod (0)'));self.tabs.add(self.references,text=tr('Referências opcionais'));self.tabs.hide(self.references)
        catalog_parent=self.references if self.is_target else self.frame
        filters=ttk.Frame(catalog_parent);filters.pack(fill='x');ttk.Label(filters,text='Formato:').pack(side='left');f=ttk.Combobox(filters,textvariable=self.format,values=[tr(v) for v in ['Todos','DDS','PNG','MIB','Outros']],width=8,state='readonly');f.pack(side='left');f.bind('<<ComboboxSelected>>',lambda e:self.refilter());ttk.Label(filters,text='Tipo:').pack(side='left',padx=(5,0));f=ttk.Combobox(filters,textvariable=self.kind,values=[tr(v) for v in ['Todos','Indexado','Avulsa','Manual','MIB']],width=10,state='readonly');f.pack(side='left');f.bind('<<ComboboxSelected>>',lambda e:self.refilter());app.button(filters,'Limpar seleção',self.clear_selection).pack(side='right');tbl=ttk.Frame(catalog_parent);self.table_frame=tbl;tbl.pack(fill='both',expand=True);self.tree=ttk.Treeview(tbl,columns=('arquivo','membro','res','fmt','id'),show='headings',selectmode='extended' if multiple else 'browse',height=8)
        for key,label,width,stretch in [('arquivo','Contêiner / arquivo',172,True),('membro','Textura',140,True),('res','Res.',65,False),('fmt','Formato',70,False),('id','Tipo',83,False)]:
            self.tree.heading(key,text=tr(label),command=lambda k=key:self.sort_by(k));self.tree.column(key,width=width,minwidth=45,stretch=stretch)
        self.tree.tag_configure('adapted',background='#d5efda',foreground='#145b29');self.tree.tag_configure('warn',foreground='#ab2626');self.tree.tag_configure('muted',foreground='#777777');self.tree.grid(row=0,column=0,sticky='nsew');sb=ttk.Scrollbar(tbl,orient='vertical',command=self.tree.yview);sb.grid(row=0,column=1,sticky='ns');hs=ttk.Scrollbar(tbl,orient='horizontal',command=self.tree.xview);hs.grid(row=1,column=0,sticky='ew');self.tree.configure(yscrollcommand=sb.set,xscrollcommand=hs.set);tbl.rowconfigure(0,weight=1);tbl.columnconfigure(0,weight=1)
        self.tree.bind('<Double-1>',lambda e:app.preview());self.tree.bind('<<TreeviewSelect>>',lambda e:app.selection_info())
        nav=ttk.Frame(catalog_parent);nav.pack(fill='x',pady=(3,0));app.button(nav,'<',lambda:self.move(-1)).pack(side='left');app.button(nav,'>',lambda:self.move(1)).pack(side='left',padx=2);ttk.Label(nav,textvariable=self.count).pack(side='left',padx=4);app.button(nav,'Log',self.show_log).pack(side='right')
        tbl.pack_forget();nav.pack_forget();nav.pack(side='bottom',fill='x',pady=(3,0));tbl.pack(fill='both',expand=True)
        self.query.trace_add('write',self.search_later)
        if self.is_target:
            # The right-hand container is the actual mod, not a hidden queue.
            self.ref_nav=nav
            refbar=ttk.Frame(self.references);refbar.pack(side='bottom',fill='x');app.button(refbar,'Remover adaptação',app.remove_reference_pairs).pack(side='left');app.button(refbar,'Esvaziar mod',app.clear_stage).pack(side='left',padx=3)
            ttk.Label(self.stage,text='Arraste texturas da origem para cá.').pack(anchor='w')
            stagebar=ttk.Frame(self.stage);stagebar.pack(side='bottom',fill='x')
            app.button(stagebar,'Remover',app.remove_staged).pack(side='left');app.button(stagebar,'Esvaziar mod',app.clear_stage).pack(side='left',padx=3)
            body=ttk.Frame(self.stage);body.pack(fill='both',expand=True)
            self.stage_tree=ttk.Treeview(body,columns=('file','name','res','mode'),show='headings',selectmode='extended',height=5)
            for k,t,w in [('file','Contêiner',155),('name','Textura',120),('res','Res.',65),('mode','Origem / modo',125)]:
                self.stage_tree.heading(k,text=tr(t));self.stage_tree.column(k,width=w,minwidth=45,stretch=k in ('file','name','mode'))
            self.stage_tree.grid(row=0,column=0,sticky='nsew');vs=ttk.Scrollbar(body,orient='vertical',command=self.stage_tree.yview);vs.grid(row=0,column=1,sticky='ns');hs=ttk.Scrollbar(body,orient='horizontal',command=self.stage_tree.xview);hs.grid(row=1,column=0,sticky='ew');self.stage_tree.configure(yscrollcommand=vs.set,xscrollcommand=hs.set);body.columnconfigure(0,weight=1);body.rowconfigure(0,weight=1)
            self.stage_rows={};self.stage_tree.bind('<Double-1>',lambda e:app.preview());self.stage_tree.bind('<<TreeviewSelect>>',lambda e:app.selection_info())
            self.tabs.select(self.stage)
    def update_capability(self,*_):
        self.capability.set('Experimental / sem suporte' if self.game.get()=='Peach Beach Splash' else 'Leitura experimental' if self.game.get() not in PROFILES else '')
    def stage_visible(self):
        return self.is_target and self.tabs.select()==str(self.stage)
    def show_stage(self):
        if self.is_target and not self.assets:
            self.tabs.add(self.stage);self.tabs.select(self.stage);self.tabs.hide(self.references)
    def show_references(self):
        if self.is_target and self.assets:
            self.tabs.add(self.references);self.tabs.select(self.references);self.tabs.hide(self.stage)
    def displayed_selection(self):
        if self.stage_visible():return [self.stage_rows[i][2] for i in self.stage_tree.selection() if i in self.stage_rows]
        return self.selected()
    def search_later(self,*_):
        if self.timer:self.frame.after_cancel(self.timer)
        self.timer=self.frame.after(180,self.run_filter)
    def run_filter(self):
        self.timer=None;self.refilter()
    def refilter(self):
        if self.timer:self.frame.after_cancel(self.timer);self.timer=None
        query=self.query.get()
        if i18n.LANG=='en':query=query.replace('name:','nome:')
        self.filtered=filter_assets(self.assets,query)
        fmt=self.format.get();kind=self.kind.get()
        if fmt!='Todos':self.filtered=[a for a in self.filtered if (a.kind==fmt.lower() if fmt!='Outros' else a.kind not in ('dds','png','mib'))]
        if kind!='Todos':self.filtered=[a for a in self.filtered if self.kind_label(a).rstrip('*')==kind]
        self.sort_filtered();self.page=0;self.render()
        if self.is_target:self.app.refresh_pairs()
    def sort_filtered(self):
        if self.sort_key:
            keys={'arquivo':lambda a:a.loc.display.casefold(),'membro':lambda a:a.name.casefold(),'res':lambda a:(a.width*a.height,a.width,a.height),'fmt':lambda a:a.codec,'id':lambda a:self.kind_label(a)}
            self.filtered.sort(key=keys[self.sort_key],reverse=self.sort_reverse)
    def sort_by(self,key):
        if self.app.busy:return
        if self.sort_key==key:self.sort_reverse=not self.sort_reverse
        else:self.sort_key=key;self.sort_reverse=(key=='res')
        self.sort_filtered();self.page=0;self.render()
    def kind_label(self,a):return 'MIB*' if a.kind=='mib' else 'Indexado' if a.identity=='CAT indexado' else 'Manual*' if a.identity=='CAT indexado / selecao manual' else 'Avulsa' if a.identity=='Imagem avulsa' else 'Manual'
    def remember_selection(self):
        for a in self.ids.values():self.marked.pop(a.key,None)
        for i in self.tree.selection():
            if i in self.ids:self.marked[self.ids[i].key]=self.ids[i]
    def clear_selection(self):
        self.marked.clear();self.tree.selection_remove(*self.tree.selection());self.app.selection_info()
    def render(self):
        self.remember_selection();self.tree.delete(*self.tree.get_children());self.ids={};start=self.page*PAGE
        for i,a in enumerate(self.filtered[start:start+PAGE],start):
            identity=self.kind_label(a)
            iid=str(i);self.ids[iid]=a;tags=('warn',) if max(a.width,a.height)>=4096 or a.kind=='mib' else ('muted',) if identity=='Manual' else ()
            mapped=self.is_target and a.key in self.app.pairs
            self.tree.insert('','end',iid=iid,values=(a.loc.display,a.name,a.size_label,a.codec,tr(identity)),tags=('adapted',) if mapped else tags)
        self.tree.selection_set(*[i for i,a in self.ids.items() if a.key in self.marked]);self.update_count()
    def update_count(self):
        self.count.set(f'{len(self.filtered):,}/{len(self.assets):,} | {len(self.marked)} sel. | pág. {self.page+1}/{max(1,(len(self.filtered)+PAGE-1)//PAGE)}'.replace(',','.'))
    def move(self,n):
        page=self.page+n
        if 0<=page<max(1,(len(self.filtered)+PAGE-1)//PAGE):self.page=page;self.render()
    def selected(self):
        self.remember_selection();self.update_count();visible=[self.ids[i] for i in self.tree.selection() if i in self.ids];keys={a.key for a in visible};return visible+[a for k,a in self.marked.items() if k not in keys]
    def set_catalog(self,assets,notes,existing=None,base=None):
        if self.is_target:
            self.app.reset_target_stage()
        # A new catalog must not inherit a search/filter that hides its rows.
        # Drop all old row identities before any rendering or selection callbacks.
        # Staged entries own their Asset references independently of this catalogue.
        if self.timer:self.frame.after_cancel(self.timer);self.timer=None
        self.marked.clear();self.ids={};self.tree.delete(*self.tree.get_children())
        self.filtered=[];self.page=0
        self.query.set('');self.format.set('Todos');self.kind.set('Todos')
        self.existing=existing or {};self.base=base or (self.app.bases.get(self.game.get()) if self.is_target else None);self.assets=list(assets);self.notes=list(notes);self.refilter();self.app.clear_previews();self.app.update_base_label();self.app.selection_info()
        if self.is_target:
            if assets:self.show_references()
            else:self.show_stage()
        return True
    def open(self,folder):
        if self.app.busy:return
        paths=[filedialog.askdirectory(parent=self.app.root,title='Escolher pasta de recursos')] if folder else list(filedialog.askopenfilenames(parent=self.app.root,title='Escolher CAT, ZIP ou imagens',filetypes=FILES))
        paths=[p for p in paths if p]
        if paths:self.app.scan_catalog(self,paths)
    def clear(self):
        if self.app.busy:return
        if not self.is_target:
            self.app.clear_source();return
        if self.app.confirm_target_reload():self.set_catalog([],[])
    def extract(self,as_png=True):
        if self.app.busy:return
        assets=self.displayed_selection()
        if not assets:messagebox.showinfo('Extração','Selecione as texturas que deseja extrair.',parent=self.app.root);return
        dest=filedialog.askdirectory(parent=self.app.root,title='Pasta de extração',mustexist=True)
        if dest:
            if self.stage_visible():
                items=[(self.app.pending[k],None) if m=='a' else self.app.pairs[k] for i in self.stage_tree.selection() if i in self.stage_rows for m,k,_ in [self.stage_rows[i]]]
                mode=MODES[self.app.mode.get()];resolution=RESOLUTIONS[self.app.resolution.get()]
                self.app.run_export(lambda progress:export_staged(items,dest,as_png,mode,resolution,progress))
            elif self.is_target and any(a.key in self.app.pairs for a in assets):
                items=[self.app.pairs.get(a.key,(a,None)) for a in assets];mode=MODES[self.app.mode.get()];resolution=RESOLUTIONS[self.app.resolution.get()]
                self.app.run_export(lambda progress:export_staged(items,dest,as_png,mode,resolution,progress))
            else:self.app.run_export(lambda progress:export_assets(assets,dest,as_png,progress))
    def show_log(self):
        w=tk.Toplevel(self.app.root);w.title(tr('Relatório de leitura'));w.geometry('850x450');t=tk.Text(w,wrap='word');t.pack(fill='both',expand=True);t.insert('end',tr(f'{len(self.assets)} imagens identificadas.\n\n')+'\n'.join(self.notes));t.configure(state='disabled')

class Adapter:
    def __init__(self,root,ninja=False):
        self.games=('Ninja Wars',) if ninja else tuple(g for g in GAMES if g!='Ninja Wars');self.cache_path=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.cache')/'SenranTextureManager'/'catalog.sqlite3';self.root=root;self.product='Ninja Wars' if ninja else 'SENRAN KAGURA';root.title(self.product+tr(' | Gerenciador de Texturas — Beta'));root.geometry(f'{min(1320,root.winfo_screenwidth()-20)}x{min(720,root.winfo_screenheight()-90)}');root.minsize(800,600)
        self.workspace=tempfile.TemporaryDirectory(prefix='senran_texturas_');self.bases={};self.base_label=DisplayVar(value='Base do alvo: não escolhida');self.risk=tk.BooleanVar(value=False);self.keep_target=tk.BooleanVar(value=False);self.busy=False;self.cancel_event=threading.Event();self.messages=queue.Queue();self.controls=[];self.pairs={};self.pending={};self.provenance={};self.queue_game=None;self.drag_items=[];self.drag_start=None;self.photos={};self.preview_images={};self.last_run=None;self.status=DisplayVar(value='Abra a origem, escolha o jogo no alvo e arraste as texturas para montar o mod.');self.detail=DisplayVar(value='Selecione na origem; o alvo pode ficar vazio.');self.mode=ChoiceVar(value=next(iter(MODES)));self.pair_count=DisplayVar(value='0 destinos na fila');self.rgb=tk.BooleanVar(value=True);self.resolution=ChoiceVar(value=next(iter(RESOLUTIONS)));self.on_result=None
        main=ttk.Frame(root,padding=8);main.pack(fill='both',expand=True)
        head=ttk.Frame(main);head.pack(fill='x');ttk.Label(head,text='GERENCIADOR DE TEXTURAS',font=('Segoe UI',16,'bold')).pack(side='left');self.language_button=self.button(head,'Português' if i18n.LANG=='en' else 'English',self.toggle_language);self.language_button.pack(side='right')
        footer=ttk.Frame(main);footer.pack(side='bottom',fill='x')
        pan=ttk.Panedwindow(main,orient='horizontal');pan.pack(fill='both',expand=True,pady=3)
        self.source=CatalogPane(self,pan,'ORIGEM — qualquer textura',self.games[0],True);self.target=CatalogPane(self,pan,'ALVO — conteúdo do mod','Ninja Wars' if ninja else 'Peach Ball',True);pan.add(self.source.frame,weight=1);pan.add(self.target.frame,weight=1)
        self.source.tree.bind('<ButtonPress-1>',self.drag_press,add='+');self.source.tree.bind('<B1-Motion>',self.drag_motion,add='+');self.source.tree.bind('<ButtonRelease-1>',self.drag_release,add='+')
        line=ttk.Frame(footer);line.pack(fill='x');self.button(line,'Localizar no alvo',self.find_targets).pack(side='left');self.button(line,'Ver prévias',self.preview).pack(side='left',padx=3);self.button(line,'Simular',lambda:self.preview(True)).pack(side='left');self.button(line,'Zoom',self.zoom).pack(side='left',padx=3);ttk.Checkbutton(line,text='RGB',variable=self.rgb,command=self.redraw).pack(side='right')
        prev=ttk.Frame(footer);prev.pack(fill='x',pady=2);self.preview_frame=prev;self.preview_line=line;self.compact=False;self.canvases=[]
        for i,title in enumerate(('Origem','Alvo atual','Resultado adaptado')):
            pane=ttk.Frame(prev);pane.grid(row=0,column=i,sticky='nsew',padx=3);prev.columnconfigure(i,weight=1,uniform='preview');ttk.Label(pane,text=title).pack();c=tk.Canvas(pane,width=1,height=96,bg='#25313a',highlightthickness=0);c.pack(fill='x');self.canvases.append(c)
        ttk.Label(footer,textvariable=self.detail,wraplength=700).pack(anchor='w')
        line=ttk.Frame(footer);line.pack(fill='x',pady=2);self.button(line,'Enviar ao alvo →',self.add_pairs).pack(side='left');self.button(line,'Ver mod',self.show_mod).pack(side='left',padx=3);ttk.Label(line,textvariable=self.pair_count).pack(side='left',padx=2);self.button(line,'Gerar ModLoad',self.export_modload).pack(side='right');self.button(line,'Exportar arquivos modificados',self.export_files).pack(side='right',padx=3)
        line=ttk.Frame(footer);line.pack(fill='x');self.button(line,'Exportar adaptadas',self.export_queue).pack(side='left');self.button(line,'Abrir saída',self.open_output).pack(side='left',padx=3);self.button(line,'Base original do alvo...',self.choose_base).pack(side='right');ttk.Label(line,textvariable=self.base_label).pack(side='right',padx=3)
        options=ttk.Frame(footer);options.pack(fill='x');ttk.Checkbutton(options,text='Experimental (HD/MIB/CAT)',variable=self.risk).pack(side='left');ttk.Checkbutton(options,text='Incluir demais recursos das referências',variable=self.keep_target).pack(side='left',padx=4);self.target.game.trace_add('write',lambda *_:self.update_base_label())
        line=ttk.Frame(footer);line.pack(fill='x');ttk.Label(line,text='Ajuste:').pack(side='left');ttk.Combobox(line,textvariable=self.mode,values=[tr(v) for v in MODES],width=23,state='readonly').pack(side='left',padx=3);ttk.Label(line,text='Resolução de saída:').pack(side='left');ttk.Combobox(line,textvariable=self.resolution,values=[tr(v) for v in RESOLUTIONS],state='readonly',width=24).pack(side='left',padx=3);self.hd_label=ttk.Label(line,text='',foreground='#ab2626');self.hd_label.pack(side='left');self.resolution.trace_add('write',lambda *_:self.hd_label.configure(text=tr('HD: risco') if self.resolution.get()!=next(iter(RESOLUTIONS)) else ''))
        line=ttk.Frame(footer);line.pack(fill='x');self.cancel_button=ttk.Button(line,text='Cancelar leitura',command=self.cancel_event.set,state='disabled');self.cancel_button.pack(side='right');self.progress=ttk.Progressbar(line,mode='determinate',length=90);self.progress.pack(side='right',padx=3);ttk.Label(line,textvariable=self.status,wraplength=540).pack(side='left',fill='x',expand=True)
        self.poll_id=root.after(70,self.poll)
        root.bind('<Configure>',self.resize_previews,add='+')
        root.protocol('WM_DELETE_WINDOW',self.close)
    def toggle_language(self):
        if self.busy:return
        lang='en' if i18n.LANG=='pt' else 'pt'
        choices=[self.source.game,self.target.game,self.source.format,self.source.kind,self.target.format,self.target.kind,self.mode,self.resolution]
        displays=[self.source.count,self.target.count,self.source.capability,self.target.capability,self.base_label,self.status,self.detail,self.pair_count]
        switch(self.root,lang,choices,displays)
        self.root.title(self.product+tr(' | Gerenciador de Texturas — Beta'))
        self.language_button.configure(text='Português' if lang=='en' else 'English')
        self.source.render();self.target.render();self.refresh_pairs()
        self.hd_label.configure(text=tr('HD: risco') if self.resolution.get()!=next(iter(RESOLUTIONS)) else '')
        self.update_base_label();self.selection_info()
    def resize_previews(self,event):
        if event.widget is not self.root:return
        self.compact=event.height<690
        if self.compact and self.preview_frame.winfo_manager():self.preview_frame.pack_forget()
        elif not self.compact and not self.preview_frame.winfo_manager():self.preview_frame.pack(after=self.preview_line,fill='x',pady=2)
        h=64 if self.compact else 96
        for c in self.canvases:
            if int(c.cget('height'))!=h:c.configure(height=h)
    def close(self):
        if self.busy:
            messagebox.showinfo('Operação em curso','Conclua ou cancele a leitura antes de fechar.',parent=self.root);return
        self.root.after_cancel(self.poll_id);self.workspace.cleanup();self.root.destroy()
    def button(self,parent,label,fn):
        b=ttk.Button(parent,text=label,command=fn,width=0);self.controls.append(b);return b
    def lock(self,value,cancellable=False):
        self.busy=value
        for b in self.controls:
            if b.winfo_exists():b.configure(state='disabled' if value else 'normal')
        self.cancel_button.configure(state='normal' if value and cancellable else 'disabled')
        if not value:self.progress.stop();self.progress.configure(mode='determinate',value=0)
    def launch(self,fn,callback,cancellable=False):
        if self.busy:return
        self.cancel_event.clear();self.on_result=callback;self.lock(True,cancellable);self.progress.configure(mode='indeterminate');self.progress.start(12)
        def work():
            try:self.messages.put(('result',fn()))
            except Exception as e:self.messages.put(('error',str(e)))
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        for _ in range(100):
            try:msg=self.messages.get_nowait()
            except queue.Empty:break
            if msg[0]=='progress':self.status.set(msg[1])
            else:
                self.lock(False)
                try:
                    if msg[0]=='error':self.status.set('Operação não concluída.');messagebox.showerror('Erro',msg[1],parent=self.root)
                    elif self.on_result:self.on_result(msg[1])
                except Exception as e:messagebox.showerror('Erro',str(e),parent=self.root)
        self.poll_id=self.root.after(70,self.poll)
    def update_base_label(self):
        game=self.target.game.get();base=self.target.base
        self.base_label.set('Base: '+game+(' ✓' if base and base.game==game else ' (pendente)'))
    def ask_base(self,game):
        kw={'parent':self.root,'title':base_hint(game)}
        old=self.bases.get(game)
        if old and old.root.is_dir():kw['initialdir']=str(old.root)
        folder=filedialog.askdirectory(**kw)
        if not folder:return None
        try:return Base(game,folder)
        except Exception as e:messagebox.showerror('Base original — '+game,str(e),parent=self.root);return None
    def confirm_target_reload(self):
        if not (self.pending or self.pairs):return True
        return messagebox.askyesno('Substituir alvo','Carregar novos arquivos no alvo apagará as texturas do mod em montagem. Deseja continuar?',parent=self.root,default='no',icon='warning')
    def reset_target_stage(self):
        self.pairs.clear();self.pending.clear();self.provenance.clear();self.queue_game=None
        self.keep_target.set(False);self.refresh_pairs()
    def clear_source(self):
        # Clear only the browser, not pending/manual items or workspace files.
        if self.busy:return
        self.drag_items=[];self.drag_start=None;self.source.tree.configure(cursor='')
        self.source.set_catalog([],[])
        self.status.set('Origem limpa. Conteúdo do mod preservado.')
    def scan_catalog(self,pane,paths):
        if self.busy or not paths:return
        if pane is self.target and not self.confirm_target_reload():return
        mods=[];valid=[];probe_notes=[]
        for p in paths:
            try:
                if Path(p).is_file() and is_modload(p):mods.append(p)
                valid.append(p)
            except Exception as e:probe_notes.append(f'{p}: {e}')
        paths=valid
        base=None;game=pane.game.get()
        if mods:
            if len(paths)!=1:messagebox.showerror('ModLoad','Abra um ModLoad por vez neste lado.',parent=self.root);return
            try:game=modload_game(mods[0])
            except Exception as e:messagebox.showerror('ModLoad',str(e),parent=self.root);return
            if game not in self.games:messagebox.showerror('ModLoad','Use a ferramenta correspondente a '+game,parent=self.root);return
            base=self.bases.get(game)
            if not base or not base.dir.is_dir():base=self.ask_base(game)
            if not base:return
        last=[0.0]
        def progress(n,count,label):
            now=time.monotonic()
            if now-last[0]>=.12:self.messages.put(('progress',f'Lendo {n} arquivos, {count} texturas: {label[-100:]}'));last[0]=now
        def work():
            if mods:
                folder,entries=materialize_mod(mods[0],base,self.workspace.name)
                assets,notes,n=scan([folder],progress,self.cancel_event.is_set)
                return assets,probe_notes+notes,n,entries,base
            assets,notes,n=scan(paths,progress,self.cancel_event.is_set,self.cache_path);return assets,probe_notes+notes,n,{},None
        def done(result):
            assets,notes,n,entries,b=result
            # Commit the replacement only after a successful, nonempty target scan.
            if pane is self.target and (self.cancel_event.is_set() or not assets):
                self.status.set('Leitura cancelada. Alvo anterior preservado.' if self.cancel_event.is_set() else 'Nenhuma textura encontrada. Alvo anterior preservado.')
                if not self.cancel_event.is_set():
                    detail='\n\n'+'\n'.join(notes[:8]) if notes else ''
                    messagebox.showinfo('Leitura',tr('Nenhuma textura encontrada. Alvo anterior preservado.')+detail,parent=self.root)
                return
            if pane.set_catalog(assets,notes,entries,b):
                if b:
                    self.bases[b.game]=b
                    pane.game.set(b.game);self.update_base_label()
                self.status.set(f'{len(assets)} texturas em {n} recursos. {len(notes)} avisos; consulte Log.')
        # Once a new source has been chosen, replace its old catalogue immediately.
        # Target replacement remains transactional and guarded by confirmation.
        if pane is self.source:self.clear_source()
        self.status.set('Indexando sem gerar miniaturas...');self.launch(work,done,True)
    def choose_base(self):
        game=self.target.game.get()
        if game not in PROFILES:messagebox.showwarning('ModLoad','Perfil de exportação ainda não validado para '+game,parent=self.root);return False
        if self.target.existing and self.target.base and self.target.base.game!=game:
            messagebox.showerror('Jogo','O ModLoad aberto pertence a '+self.target.base.game+'. Recarregue o alvo.',parent=self.root);return False
        base=self.ask_base(game)
        if not base:return False
        self.target.base=base;self.bases[game]=base;self.update_base_label()
        self.status.set('Base original de '+game+': '+str(base.dir));return True
    def select_changed(self):
        if not self.source.assets:messagebox.showinfo('Alteradas','Abra os recursos na origem primeiro.',parent=self.root);return
        game=self.source.game.get();base=self.bases.get(game)
        if game not in PROFILES:messagebox.showwarning('Alteradas','Sem perfil de comparação para esse jogo.',parent=self.root);return
        if not base or not base.dir.is_dir():base=self.ask_base(game)
        if not base:return
        self.bases[game]=base;assets=list(self.source.assets)
        def progress(i,n,label):self.messages.put(('progress',f'Comparando {i}/{n}: {label[-75:]}'))
        def done(result):
            changed,errors=result;pane=self.source;pane.clear_selection();pane.marked={a.key:a for a in changed};pane.tree.selection_set(*[i for i,a in pane.ids.items() if a.key in pane.marked]);pane.update_count();pane.notes.extend('Comparação: '+a+' — '+e for a,e in errors);self.status.set(f'{len(changed)} alteradas selecionadas; {len(errors)} sem comparação. Consulte Log.')
            messagebox.showinfo('Comparação',f'{len(changed)} textura(s) com bytes diferentes selecionada(s). {len(errors)} sem correspondência segura (Log).',parent=self.root)
        self.launch(lambda:changed_members(assets,base,progress),done)
    def find_targets(self):
        src=self.source.selected()
        if len(src)!=1:
            messagebox.showinfo('Localizar','Selecione uma única textura de origem.',parent=self.root);return
        k=name_key(src[0].name)
        if not k:
            messagebox.showinfo('Localizar','Esta textura não tem nome interno confiável. Use a busca por arquivo/resolução e confira as prévias.',parent=self.root);return
        matches=filter_assets(self.target.assets,'nome:'+src[0].name)
        if not matches:
            self.status.set('Nenhum nome interno igual no alvo. A associação manual continua disponível.');return
        self.target.format.set('Todos');self.target.kind.set('Todos');self.target.query.set(('name:' if i18n.LANG=='en' else 'nome:')+src[0].name)
        self.target.refilter();self.target.show_references()
        self.status.set(f'{len(matches)} textura(s) com nome igual no alvo. Escolha os destinos e confira as prévias; nada foi aplicado.')
    def export_files(self):
        self.export_modload(modified_files=True)
    def export_modload(self,modified_files=False):
        if not (self.pairs or self.pending):messagebox.showinfo('Fila','Arraste uma textura da origem para o conteúdo do mod.',parent=self.root);return
        game=self.target.game.get()
        if self.queue_game and self.queue_game!=game:messagebox.showerror('Fila','A fila pertence a '+self.queue_game+'. Volte a esse jogo ou remova os itens da fila.',parent=self.root);return
        if game not in PROFILES:messagebox.showwarning('ModLoad','Não há perfil de ModLoad validado para '+game+'. A extração e a adaptação de imagens continuam disponíveis.',parent=self.root);return
        if modified_files:
            path=filedialog.askdirectory(parent=self.root,title='Pasta para arquivos modificados')
            if not path:return
            resolution=RESOLUTIONS[self.resolution.get()];risk=self.risk.get() or resolution!='native';mode=MODES[self.mode.get()]
            if risk and not messagebox.askyesno('Risco experimental','HD, MIB, CAT com tamanho variável e recursos por assinatura podem falhar no jogo. Continuar?',parent=self.root):return
            def done_files(result):
                folder,report=result;self.last_run=folder;self.status.set('Arquivos modificados exportados: '+str(len(report)));messagebox.showinfo('Arquivos modificados exportados',str(folder)+'\n'+tr('Somente os arquivos alterados foram exportados. Originais intactos.'),parent=self.root)
            if not self.pending:
                pairs=list(self.pairs.values())
                self.status.set('Preparando arquivos modificados...');self.launch(lambda:export_modified_files(pairs,path,mode,risk,resolution,lambda i,n,label:self.messages.put(('progress',f'Exportando {i}/{n}: {label[-110:]}'))),done_files);return
        if self.target.base is None or self.target.base.game!=game or not self.target.base.dir.is_dir():
            if self.target.existing:messagebox.showerror('Base original','A base do ModLoad aberto está ausente ou pertence a outro jogo. Recarregue o alvo.',parent=self.root);return
            cached=self.bases.get(game)
            if cached and cached.dir.is_dir():self.target.base=cached;self.update_base_label()
            elif not self.choose_base():return
        if not modified_files:
            title=simpledialog.askstring('Nome do mod','Nome:',parent=self.root,initialvalue='Mod de texturas')
            if not title or not title.strip():return
            version=simpledialog.askstring('Versão','Versão:',parent=self.root,initialvalue='1.0')
            if not version or not version.strip():return
            path=filedialog.asksaveasfilename(parent=self.root,title='Salvar novo ModLoad',defaultextension='.zip',filetypes=[('ModLoad ZIP','*.zip')])
            if not path:return
        resolution=RESOLUTIONS[self.resolution.get()];risk=self.risk.get() or resolution!='native';base=copy.copy(self.target.base);base.overrides={};mode=MODES[self.mode.get()];pairs=list(self.pairs.values());keep=self.keep_target.get() and not modified_files;existing=dict(self.target.existing) if keep else {};preserve=list(self.target.assets) if keep else []
        if not modified_files and risk and not messagebox.askyesno('Risco experimental','HD, MIB, CAT com tamanho variável e recursos por assinatura podem falhar no jogo. Continuar?',parent=self.root):return
        def progress(i,n,label):self.messages.put(('progress',f'{"Exportando" if modified_files else "ModLoad"} {i}/{n}: {label[-110:]}'))
        def done(result):
            if isinstance(result,list):
                for issue in result:
                    loc=issue.loc;choices=issue.candidates
                    detail='\n'.join(choices[:12]) if choices else tr('Nenhum arquivo com esse nome foi encontrado na base selecionada.')
                    if len(choices)>12:detail+='\n...'
                    if not messagebox.askyesno('Localizar original',tr('Indique o arquivo original correspondente. O mod em montagem sera preservado.')+'\n\n'+loc.display+'\n\n'+detail,parent=self.root,default='yes'):return
                    selected=filedialog.askopenfilename(parent=self.root,title='Escolher arquivo original',initialdir=str(base.path(choices[0]).parent if choices else base.dir),filetypes=[('Arquivo original','*'+Path(loc.relative).suffix),('Todos os arquivos','*.*')])
                    if not selected:return
                    try:base.bind_location(loc,selected)
                    except (ValueError,OSError) as e:messagebox.showerror('Localizar original',str(e),parent=self.root);return
                self.status.set('Preparando arquivos modificados...' if modified_files else 'Preparando ModLoad...');self.launch(work,done);return
            if modified_files:done_files(result);return
            file,report=result;self.last_run=file.parent;self.status.set(f'ModLoad pronto: {file.name} | {len(report)} recurso(s).');messagebox.showinfo('ModLoad gerado',f'{file}\n{len(report)} recurso(s) validados por hashes.\nOriginais intactos. Teste no jogo.',parent=self.root)
        pending=list(self.pending.values());loaded=list(self.target.assets)
        def work():
            unresolved=[]
            locations=list(dict.fromkeys([a.loc for a in pending]+[t.loc for _,t in pairs]+[a.loc for a in preserve if Path(a.loc.relative).suffix.lower() in ALLOWED]))
            for loc in locations:
                try:base.resolve(loc)
                except DestinationPathError as e:unresolved.append(e)
            if unresolved:return unresolved
            automatic,errors=resolve_members(pending,base,loaded if keep else (),existing,progress)
            require(not errors,'Não foi possível localizar o destino de algumas texturas. Abra referências opcionais apenas para esses itens e arraste sobre o membro correto. Nenhum ZIP parcial foi gerado:\n'+'\n'.join(a+': '+e for a,e in errors[:12]))
            manual=[]
            for src,ref in pairs:
                if keep or raw_container(ref.loc)==read_file(base.path(base.resolve(ref.loc))):manual.append((src,ref));continue
                resolved,fail=resolve_members([ref],base)
                require(not fail,'Referência modificada sem membro original identificável: '+ref.label)
                manual.append((src,resolved[0][1]))
            all_pairs=manual+automatic;keys=[(base.resolve(t.loc).casefold(),t.offset) for _,t in all_pairs];require(len(keys)==len(set(keys)),'Destino repetido na fila. Remova a associação duplicada.')
            if modified_files:return export_modified_files(all_pairs,path,mode,risk,resolution,progress,base)
            return export_mod(all_pairs,base,path,title,version,mode,risk,existing,progress,preserve,resolution)
        self.status.set('Preparando arquivos modificados...' if modified_files else 'Preparando ModLoad...');self.launch(work,done)
    def selection_info(self):
        if self.busy:return
        a=self.source.selected();b=self.target.displayed_selection()
        text=[]
        if a:text.append('Origem: '+a[0].label+' • '+a[0].size_label+' '+a[0].codec)
        if b:text.append('Destino: '+b[0].label+f' • {b[0].size_label} {b[0].codec} • {len(b)} selecionada(s)')
        self.detail.set(' | '.join(text) or 'Selecione na origem; o alvo pode ficar vazio.')
    def clear_previews(self):
        self.preview_images={};self.redraw()
    def draw(self,index,image=None):
        c=self.canvases[index];c.delete('all');self.photos.pop(index,None);c.update_idletasks()
        if image is None:return
        im=image.copy();scale=min(max(1,c.winfo_width()-8)/im.width,max(1,c.winfo_height()-6)/im.height);im=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.LANCZOS)
        if self.rgb.get():im=im.convert('RGB')
        else:
            bg=Image.new('RGBA',im.size,(140,140,140,255));bg.alpha_composite(im.convert('RGBA'));im=bg.convert('RGB')
        photo=ImageTk.PhotoImage(im,master=self.root);self.photos[index]=photo;c.create_image(c.winfo_width()/2,c.winfo_height()/2,image=photo)
    def redraw(self):
        for i in range(3):self.draw(i,self.preview_images.get(i))
    def preview(self,adapt=False):
        sources=self.source.selected();refs=self.target.displayed_selection()
        if not sources and not refs:messagebox.showinfo('Prévia','Selecione uma textura.',parent=self.root);return
        if adapt and (not sources or not refs):messagebox.showinfo('Simular','Selecione uma origem e um destino.',parent=self.root);return
        mode=MODES[self.mode.get()];resolution=RESOLUTIONS[self.resolution.get()]
        def work():
            images={};notes=[];src=None;ref=None
            for i,items in enumerate((sources,refs)):
                if items:
                    try:
                        raw=items[0].raw();im=decode(raw,allow_large=True);images[i]=im
                        if i==0:src=im
                        else:ref=raw
                    except Exception as e:notes.append(('Origem' if i==0 else 'Destino')+': '+str(e))
            if adapt and src is not None and ref is not None:
                try:
                    out,spec,status,extra=convert_resolution(src,ref,mode,resolution);images[2]=decode(out);notes.extend([spec.label(),*extra]);
                    if refs[0].kind=='mib':notes.append('DDS derivado do MIB; reinserção experimental.')
                except Exception as e:notes.append('Conversão: '+str(e))
            return images,notes
        def done(result):
            self.preview_images,notes=result;self.redraw();self.selection_info();self.status.set(' | '.join(notes)[:1000] if notes else 'Prévia pronta.')
            if self.compact and self.preview_images:self.zoom()
        self.status.set('Decodificando somente os itens selecionados...');self.launch(work,done)
    def zoom(self):
        if not self.preview_images:return
        w=tk.Toplevel(self.root);w.title(tr('Prévia ampliada'));w.geometry(f'{min(1100,self.root.winfo_screenwidth()-25)}x{min(600,self.root.winfo_screenheight()-100)}');w.photos=[]
        for i,title in enumerate(('Origem','Referência','Adaptada')):
            if i not in self.preview_images:continue
            frame=ttk.Frame(w,padding=4);frame.pack(side='left',fill='both',expand=True);ttk.Label(frame,text=title).pack();im=self.preview_images[i].copy();im.thumbnail((345,520));p=ImageTk.PhotoImage(im.convert('RGB') if self.rgb.get() else im,master=w);w.photos.append(p);ttk.Label(frame,image=p).pack(fill='both',expand=True)
    def show_mod(self):
        # Review the actual export queue, independently of catalog pages/filters.
        w=getattr(self,'mod_review',None)
        if w is not None and w.winfo_exists():
            self.refresh_mod_review();w.deiconify();w.lift();return
        w=tk.Toplevel(self.root);self.mod_review=w
        w.transient(self.root)
        w.geometry(f'{min(1050,self.root.winfo_screenwidth()-40)}x{min(420,self.root.winfo_screenheight()-100)}')
        w.minsize(480,240)
        body=ttk.Frame(w,padding=8);body.pack(fill='both',expand=True)
        self.mod_review_count=ttk.Label(body);self.mod_review_count.pack(anchor='w',pady=(0,5))
        footer=ttk.Frame(body);footer.pack(side='bottom',fill='x',pady=(5,0))
        ttk.Button(footer,text='Fechar',command=w.destroy).pack(side='right')
        ttk.Label(footer,text='Somente alterações enfileiradas; o catálogo permanece intacto.',wraplength=365).pack(side='left',fill='x',expand=True)
        table=ttk.Frame(body);table.pack(fill='both',expand=True)
        t=ttk.Treeview(table,columns=('source_game','source','target_file','target','resolution'),show='headings',selectmode='extended')
        self.mod_review_tree=t
        for key,label,width in [('source_game','Jogo de origem',125),('source','Textura de origem',180),('target_file','Contêiner de destino',300),('target','Textura de destino',170),('resolution','Res. origem / referência',155)]:
            t.heading(key,text=tr(label));t.column(key,width=width,minwidth=70,stretch=True)
        t.grid(row=0,column=0,sticky='nsew')
        vs=ttk.Scrollbar(table,orient='vertical',command=t.yview);vs.grid(row=0,column=1,sticky='ns')
        hs=ttk.Scrollbar(table,orient='horizontal',command=t.xview);hs.grid(row=1,column=0,sticky='ew')
        t.configure(yscrollcommand=vs.set,xscrollcommand=hs.set);table.rowconfigure(0,weight=1);table.columnconfigure(0,weight=1)
        w.bind('<Escape>',lambda e:w.destroy())
        self.refresh_mod_review()
    def refresh_mod_review(self):
        w=getattr(self,'mod_review',None)
        if w is None or not w.winfo_exists():return
        w.title(tr('Ver mod'))
        n=len(self.pending)+len(self.pairs)
        self.mod_review_count.configure(text=f'{tr("Texturas no mod")}: {n}  |  {tr("Jogo de destino")}: {self.queue_game or self.target.game.get()}')
        t=self.mod_review_tree;t.delete(*t.get_children())
        for key,src in self.pending.items():
            t.insert('','end',values=(self.provenance.get(('a',key),''),src.name,tr('Automático (a resolver na exportação)'),src.name,src.size_label))
        for key,(src,ref) in self.pairs.items():
            t.insert('','end',values=(self.provenance.get(('m',key),''),src.name,ref.loc.display,ref.name,f'{src.size_label} / {ref.size_label}'))
    def drag_press(self,event):
        self.drag_items=[];self.drag_start=None
        if self.busy or self.source.tree.identify_region(event.x,event.y) not in ('cell','tree'):return
        row=self.source.tree.identify_row(event.y)
        if row not in self.source.ids:return
        self.drag_start=(event.x_root,event.y_root)
        if row in self.source.tree.selection() and not(event.state & 5):self.drag_items=self.source.selected()
        else:self.drag_items=[self.source.ids[row]]
    def drag_motion(self,event):
        if self.drag_start and self.drag_items and max(abs(event.x_root-self.drag_start[0]),abs(event.y_root-self.drag_start[1]))>5:
            self.source.tree.configure(cursor='hand2')
    def drag_release(self,event):
        items,start=self.drag_items,self.drag_start;self.drag_items=[];self.drag_start=None;self.source.tree.configure(cursor='')
        if self.busy or not items or not start or max(abs(event.x_root-start[0]),abs(event.y_root-start[1]))<=5:return
        f=self.target.frame;x,y=event.x_root,event.y_root
        if not(f.winfo_rootx()<=x<f.winfo_rootx()+f.winfo_width() and f.winfo_rooty()<=y<f.winfo_rooty()+f.winfo_height()):return
        refs=[];t=self.target.tree
        if not self.target.stage_visible() and t.winfo_rootx()<=x<t.winfo_rootx()+t.winfo_width() and t.winfo_rooty()<=y<t.winfo_rooty()+t.winfo_height():
            row=t.identify_row(y-t.winfo_rooty())
            if row in self.target.ids:refs=[self.target.ids[row]]
        self.add_items(items,refs)
        return 'break'
    def add_pairs(self):
        # Button equivalent of drag-and-drop. Only a selected real reference is manual.
        self.add_items(self.source.selected(),[] if self.target.stage_visible() else self.target.selected())
    def add_items(self,src,refs=()):
        game=self.target.game.get();refs=list(refs)
        if not src:messagebox.showinfo('Mod','Selecione uma ou mais texturas na origem.',parent=self.root);return
        if (self.pairs or self.pending) and self.queue_game and self.queue_game!=game:messagebox.showerror('Mod','O mod atual pertence a '+self.queue_game+'. Esvazie-o ou volte ao jogo anterior.',parent=self.root);return
        if any(not a.readable for a in list(src)+refs):messagebox.showwarning('Limite','Entrada máxima: 8192 pixels por eixo e 64 MP.',parent=self.root);return
        if not refs:
            if self.target.assets:
                messagebox.showinfo('Mod','Selecione uma textura do alvo ou arraste sobre a linha de destino. Para montar um mod livre, limpe o alvo.',parent=self.root);return
            if game not in PROFILES:messagebox.showwarning('Mod','Sem perfil de ModLoad para '+game,parent=self.root);return
            for a in src:self.pending[a.key]=a;self.provenance[('a',a.key)]=self.source.game.get()
        else:
            if len(src)!=1:messagebox.showinfo('Mod','Para substituir uma referência específica, arraste uma textura por vez.',parent=self.root);return
            dup=[a for a in refs if a.key in self.pairs and self.pairs[a.key][0].key!=src[0].key]
            if dup and not messagebox.askyesno('Substituir textura',f'{len(dup)} destinos já têm outra origem. Substituir?',parent=self.root):return
            self.pending.pop(src[0].key,None);self.provenance.pop(('a',src[0].key),None)
            for a in refs:self.pairs[a.key]=(src[0],a);self.provenance[('m',a.key)]=self.source.game.get()
        self.queue_game=game;self.refresh_pairs()
        if self.target.assets:
            self.target.show_references();self.target.clear_selection();self.target.marked={a.key:a for a in refs};self.target.tree.selection_set(*[i for i,a in self.target.ids.items() if a.key in self.target.marked]);self.target.update_count()
        else:
            self.target.show_stage();self.target.stage_tree.selection_set(*[i for i,(_,_,a) in self.target.stage_rows.items() if a.key in {x.key for x in src}])
        self.status.set(f'{len(self.pending)+len(self.pairs)} textura(s) no mod de {game}. Arraste mais ou gere o ZIP.')
    def refresh_pairs(self):
        n=len(self.pairs)+len(self.pending);self.pair_count.set(f'{n} no mod')
        if not n:self.queue_game=None
        if not hasattr(self,'target'):return
        t=self.target.stage_tree;old={self.target.stage_rows[i][:2] for i in t.selection() if i in self.target.stage_rows};t.delete(*t.get_children());self.target.stage_rows={}
        for mode,items in [('a',self.pending),('m',self.pairs)]:
            for key,value in items.items():
                src,ref=(value,None) if mode=='a' else value
                query=self.target.query.get()
                if i18n.LANG=='en':query=query.replace('name:','nome:')
                if not filter_assets([src]+([ref] if ref else []),query):continue
                item='s'+str(len(self.target.stage_rows));self.target.stage_rows[item]=(mode,key,src)
                t.insert('','end',iid=item,values=((ref or src).loc.display,(ref or src).name,src.size_label,self.provenance.get((mode,key),'')+(' / ref.' if ref else ' / auto')))
                if (mode,key) in old:t.selection_add(item)
        self.target.tabs.tab(self.target.stage,text=tr(f'Conteúdo do mod ({n})'))
        # Refresh row markings without rebuilding the reference catalogue.
        for iid,a in self.target.ids.items():
            identity=self.target.kind_label(a);tags=('adapted',) if a.key in self.pairs else ('warn',) if max(a.width,a.height)>=4096 or a.kind=='mib' else ('muted',) if identity=='Manual' else ()
            self.target.tree.item(iid,tags=tags)
        self.refresh_mod_review()
    def remove_reference_pairs(self):
        for a in self.target.selected():
            self.pairs.pop(a.key,None);self.provenance.pop(('m',a.key),None)
        self.refresh_pairs()
    def remove_staged(self):
        for i in self.target.stage_tree.selection():
            mode,key,_=self.target.stage_rows[i];(self.pending if mode=='a' else self.pairs).pop(key,None);self.provenance.pop((mode,key),None)
        self.refresh_pairs()
    def clear_stage(self):
        if not (self.pending or self.pairs):return
        if messagebox.askyesno('Esvaziar mod','Remover todas as texturas do mod em montagem?',parent=self.root):
            self.pairs.clear();self.pending.clear();self.provenance.clear();self.refresh_pairs()
    def run_export(self,fn):
        def progress(i,n,label):self.messages.put(('progress',f'Exportando {i}/{n}: {label[-110:]}'))
        def done(result):
            self.last_run,report=result
            failures=[r for r in report if r['status']=='ERRO'];ok=len(report)-len(failures)
            self.status.set(f'{ok}/{len(report)} concluídas. {self.last_run}')
            msg=f'{ok}/{len(report)} arquivos gerados.\n{self.last_run}\nConfira RELATORIO.json. Nenhum CAT/MIB original foi alterado.'
            if failures:
                msg+='\n\n'+tr('Falhas (primeiras 5):')+'\n'+'\n'.join(f"{r.get('member',r.get('destination',{}).get('member',''))}: {r.get('error','')}" for r in failures[:5])
                messagebox.showwarning('Exportação',msg,parent=self.root)
            else:messagebox.showinfo('Exportação',msg,parent=self.root)
        self.status.set('Preparando exportação...');self.launch(lambda:fn(progress),done)
    def export_queue(self):
        if not self.pairs:messagebox.showinfo('Fila','Exportar adaptadas exige referências manuais. Para extrair imagens sem alvo, use Extrair PNG ou Extrair original no painel.',parent=self.root);return
        out=filedialog.askdirectory(parent=self.root,title='Pasta de saída das texturas adaptadas')
        if out:
            pairs=list(self.pairs.values());mode=MODES[self.mode.get()];resolution=RESOLUTIONS[self.resolution.get()];self.run_export(lambda p:adapt_pairs(pairs,out,mode,p,resolution))
    def open_output(self):
        if not self.last_run:messagebox.showinfo('Saída','Nenhuma exportação realizada.',parent=self.root);return
        if os.name=='nt':os.startfile(self.last_run)
        else:
            import subprocess;subprocess.Popen(['xdg-open',str(self.last_run)])

def main():
    # Public application starts in English; canonical settings remain unchanged.
    i18n.LANG='en'
    root=tk.Tk();Adapter(root,ninja=False);root.mainloop()

if __name__=='__main__':
    main()
