"""Synthetic regression tests. No character textures loaded or displayed."""
import unittest,tempfile,zipfile,json,sys,time,struct
from pathlib import Path
from PIL import Image
from TESTAR import pattern,png,dds
from TESTAR_CATALOGO import cat,mib
from catalogo import scan,scan_blob,Location,stamp
from motor import decode,reference
from mod_texture import Base,PROFILES,export_mod,materialize_mod,edit_container,sha,base_hint,modload_game,EXES
from delta_codec import apply

def colored(w,h):return png(Image.new('RGBA',(w,h),(201,14,150,255)))
def write(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);return p

def verify_zip(p,base):
    with zipfile.ZipFile(p) as z:
        m=json.loads(z.read('modload.json'));assert m['game']==base.name and m['schema']=='senran-modload-recursos-v1';out={}
        for a in m['assets']:
            rel=a['target_candidates'][0];old=base.path(rel).read_bytes();patch=z.read(a['patch']);assert sha(old)==a['source_sha256'] and sha(patch)==a['patch_sha256'];new=apply(old,patch);assert sha(new)==a['target_sha256'];out[rel]=new
        return out

def flat(items):
    names=b''.join(n.encode()+b',\r\n' for n,b in items);pad=(len(names)+255)//256*256;t=1024+pad;tl=12+4*len(items);out=bytearray(t+tl)
    def put(p,v):struct.pack_into('<I',out,p,v)
    for o in (0,256,512,768):put(o+12,256)
    for o,v in ((0,1),(4,1),(0x104,1),(0x304,2),(0x318,pad),(0x31c,len(names)),(t,tl),(t+4,len(items))):put(o,v)
    out[1024:1024+len(names)]=names;start=len(out)
    for i,(_,b) in enumerate(items):put(t+12+4*i,len(out)-start);out.extend(b)
    end=len(out)-start;put(t+8,end);put(0x320,end);out.extend(b'\0'*(-len(out)%256))
    for o,base in ((16,256),(0x118,512),(0x210,768)):put(o,len(out)-base)
    return bytes(out)

class Tests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def base(self,game='Peach Ball'):
        root=self.p/game.replace(':','');prefix=PROFILES[game][1];(root/('2D' if game=='Shinovi Versus' else prefix)).mkdir(parents=True,exist_ok=True);return Base(game,root)
    def assets(self,p):return scan([p])[0]
    def source(self,size=(64,64)):return self.assets(write(self.p/'imagem_aleatoria.png',colored(*size)))[0]
    def fixture(self):return cat([[('a',dds(32,32,'DXT1',3))],[('b',dds(16,16,'DXT5',3))]])
    def test_profile_specific_base_hints(self):
        empty=self.p/'empty';empty.mkdir()
        for game in PROFILES:
            hint=base_hint(game)
            self.assertIn(game,hint)
            if game!='Ninja Wars':self.assertNotIn('Ninja Wars',hint)
            with self.assertRaises(ValueError) as cm:Base(game,empty)
            self.assertEqual(str(cm.exception),hint)
        root=self.p/'bon';write(root/EXES['Bon Appétit!'],b'synthetic');(root/'DeploymentRoot'/'Resource').mkdir(parents=True)
        for folder in (root,root/'DeploymentRoot',root/'DeploymentRoot'/'Resource'):
            self.assertEqual(Base('Bon Appétit!',folder).dir,root/'DeploymentRoot'/'Resource')
        wrong=self.p/'wrong';write(wrong/EXES['Ninja Wars'],b'synthetic');(wrong/'GameData').mkdir()
        with self.assertRaisesRegex(ValueError,'outro jogo'):Base('Peach Ball',wrong)
    def test_manifest_game_detection(self):
        for game,(name,prefix) in PROFILES.items():
            z=self.p/(prefix+'-'+name.replace(':','')+'.zip')
            with zipfile.ZipFile(z,'w') as f:f.writestr('modload.json',json.dumps({'schema':'senran-modload-recursos-v1','game':name}))
            self.assertEqual(modload_game(z),game)
    def test_all_profiles_and_zip_target(self):
        src=self.source((4097,512))
        for i,game in enumerate(PROFILES):
            b=self.base(game);rel='2D/test.cat' if game=='Shinovi Versus' else b.prefix+'/model/test.cat';raw=self.fixture();path=write(b.path(rel),raw);z=self.p/f'target{i}.zip'
            with zipfile.ZipFile(z,'w') as f:f.writestr(rel,raw)
            a=self.assets(z);self.assertEqual(len(a),2);dest=self.p/f'mod{i}.zip';export_mod([(src,t) for t in a],b,dest,'Test','1');result=verify_zip(dest,b)[rel];self.assertEqual(len(result),len(raw));self.assertEqual(path.read_bytes(),raw)
            new,_=scan_blob(result,a[0].loc,'.cat');self.assertEqual([(x.name,x.offset,x.length,x.width,x.height) for x in new],[(x.name,x.offset,x.length,x.width,x.height) for x in a]);self.assertTrue(all(result[x.offset:x.offset+x.length]!=x.raw() for x in a))
    def test_modify_existing_mod_keep_untouched(self):
        b=self.base();r1='GameData/a.cat';r2='GameData/b.cat';raw=self.fixture();p1=write(b.path(r1),raw);p2=write(b.path(r2),raw);src=self.source();a=self.assets(p1);c=self.assets(p2)
        m1=self.p/'original_mod.zip';export_mod([(src,a[0]),(src,c[0])],b,m1,'Mod','1');first=verify_zip(m1,b);folder,entries=materialize_mod(m1,b,self.p);t=self.assets(folder/r1);s=self.assets(write(self.p/'new.png',png(Image.new('RGBA',(64,64),(30,200,10,255)))))[0];m2=self.p/'new_mod.zip';export_mod([(s,t[1])],b,m2,'Mod','2',existing=entries);second=verify_zip(m2,b);self.assertEqual(second[r2],first[r2]);self.assertEqual(second[r1][t[0].offset:t[0].offset+t[0].length],first[r1][t[0].offset:t[0].offset+t[0].length]);self.assertNotEqual(second[r1],first[r1]);self.assertEqual(p1.read_bytes(),raw);self.assertEqual(p2.read_bytes(),raw)
        # An existing mod can also be a source, with no changes to its ZIP.
        before=m2.read_bytes();folder2,_=materialize_mod(m2,b,self.p);m3=self.p/'from_mod.zip';export_mod([(self.assets(folder2/r1)[0],c[0])],b,m3,'Mod','3');self.assertEqual(m2.read_bytes(),before);self.assertTrue(verify_zip(m3,b))
    def test_loose_target_preserve_other_files(self):
        b=self.base();p1=write(b.path('GameData/a.cat'),self.fixture());p2=write(b.path('GameData/b.cat'),self.fixture());src=self.source();a=self.assets(p2);altered,_=edit_container(p2.read_bytes(),a[0].loc,[(src,a[0])],'contain');z=self.p/'loose.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('GameData/a.cat',p1.read_bytes());f.writestr('GameData/b.cat',altered)
        assets=self.assets(z);target=next(t for t in assets if t.loc.relative.endswith('a.cat'));dest=self.p/'out.zip';export_mod([(src,target)],b,dest,'Test','1',preserve_assets=assets);self.assertEqual(verify_zip(dest,b)['GameData/b.cat'],altered)
    def test_mib_experimental_and_unchanged_member(self):
        b=self.base('Bon Appétit!');rel='Resource/body/test.mib';raw=mib();p=write(b.path(rel),raw);a=self.assets(p);src=self.source();out=self.p/'mib.zip'
        with self.assertRaises(ValueError):export_mod([(src,a[0])],b,out,'Test','1')
        self.assertFalse(out.exists());export_mod([(src,a[0])],b,out,'Test','1',experimental=True);new=verify_zip(out,b)[rel];after,_=scan_blob(new,a[0].loc,'.mib');self.assertEqual(len(after),2);self.assertEqual(new[after[1].offset:after[1].offset+after[1].length],raw[a[1].offset:a[1].offset+a[1].length]);self.assertEqual(p.read_bytes(),raw)
    def test_variable_png_indexed_cat(self):
        b=self.base();p=write(b.path('GameData/a.cat'),cat([[('a',png(pattern((32,32))))],[('b',dds(16,16))]]));a=self.assets(p);src=self.source();out=self.p/'v.zip';export_mod([(src,a[0])],b,out,'Test','1',experimental=True);new=verify_zip(out,b)['GameData/a.cat'];q,_=scan_blob(new,a[0].loc,'.cat');self.assertEqual([x.name for x in q],['a','b']);self.assertEqual(new[q[1].offset:q[1].offset+q[1].length],a[1].raw());self.assertEqual(q[0].width,32)
    def test_flat_png_indexed(self):
        b=self.base('Burst Re:Newal');raw=flat([('first',png(pattern((32,32)))),('second',dds(16,16))]);p=write(b.path('GameData/flat.cat'),raw);a=self.assets(p);self.assertEqual(len(a),2);src=self.source();out=self.p/'flat.zip';export_mod([(src,a[0])],b,out,'Test','1',experimental=True);new=verify_zip(out,b)['GameData/flat.cat'];q,_=scan_blob(new,a[0].loc,'.cat');self.assertEqual([x.name for x in q],['first','second']);self.assertEqual(new[q[1].offset:q[1].offset+q[1].length],a[1].raw())
    def test_ambiguous_target_and_wrong_base(self):
        b=self.base();raw=self.fixture();write(b.path('GameData/a/test.cat'),raw);write(b.path('GameData/b/test.cat'),raw);p=write(self.p/'test.cat',raw);a=self.assets(p);src=self.source();out=self.p/'x.zip'
        with self.assertRaisesRegex(ValueError,'unico'):export_mod([(src,a[0])],b,out,'Test','1')
        self.assertFalse(out.exists())
    def test_reject_changed_original_when_editing_mod(self):
        b=self.base();p=write(b.path('GameData/a.cat'),self.fixture());a=self.assets(p);src=self.source();out=self.p/'x.zip';export_mod([(src,a[0])],b,out,'Test','1');p.write_bytes(p.read_bytes()+b'bad')
        with self.assertRaisesRegex(ValueError,'Hash original'):materialize_mod(out,b,self.p)
    def test_unknown_signature_requires_opt_in(self):
        b=self.base();p=write(b.path('GameData/a.bin'),b'PREFIX'+dds(32,32)+b'END');a=self.assets(p);src=self.source();out=self.p/'x.zip'
        with self.assertRaisesRegex(ValueError,'assinatura'):export_mod([(src,a[0])],b,out,'Test','1')
        export_mod([(src,a[0])],b,out,'Test','1',experimental=True);r=verify_zip(out,b)['GameData/a.bin'];self.assertTrue(r.startswith(b'PREFIX') and r.endswith(b'END'))
    def test_same_size_4k_input_to_4k_output(self):
        b=self.base();p=write(b.path('GameData/a.dds'),dds(4096,4096,'DXT1',1));a=self.assets(p);src=self.source((4100,4100));out=self.p/'big.zip';export_mod([(src,a[0])],b,out,'Test','1');r=verify_zip(out,b)['GameData/a.dds'];self.assertEqual(reference(r).size,(4096,4096));self.assertEqual(len(r),len(p.read_bytes()))

def gui():
    import tkinter as tk
    from tkinter import filedialog,messagebox,simpledialog
    from ADAPTADOR import Adapter
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);base=Base('Peach Ball',write(p/'game'/'GameData'/'test.cat',cat([[('a',dds(32,32))],[('b',dds(16,16))]])).parent);source=write(p/'image.png',colored(64,64));target=base.path('GameData/test.cat');z=p/'out.zip';root=tk.Tk();ui=Adapter(root);root.update();errors=[];messagebox.showerror=lambda *a,**kw:errors.append(a);messagebox.showwarning=lambda *a,**kw:errors.append(a);messagebox.showinfo=lambda *a,**kw:None;messagebox.askyesno=lambda *a,**kw:True;root.report_callback_exception=lambda *a:errors.append(a)
        def drain():
            end=time.monotonic()+30
            while ui.busy and time.monotonic()<end:root.update();time.sleep(.02)
            root.update();assert not ui.busy and not errors,errors
        ui.scan_catalog(ui.source,[source]);drain();ui.scan_catalog(ui.target,[target]);drain();ui.source.tree.selection_set(*ui.source.ids);ui.target.tree.selection_set(*ui.target.ids);ui.preview(True);drain();assert len(ui.photos)==3;ui.add_pairs();assert len(ui.pairs)==2
        # The named source matches two different target containers without auto-editing.
        src_named=write(p/'a.png',colored(64,64));other=write(base.path('GameData/other.cat'),cat([[('a',dds(16,16))],[('c',dds(16,16))]]))
        ui.scan_catalog(ui.source,[src_named]);drain();ui.scan_catalog(ui.target,[target,other]);drain();ui.source.tree.selection_set(*ui.source.ids);ui.find_targets();root.update();assert len(ui.target.filtered)==2 and not ui.pairs and not ui.target.selected()
        ui.target.sort_by('res');assert [a.width for a in ui.target.filtered]==[32,16]
        ui.target.query.set('');ui.target.refilter();ui.scan_catalog(ui.source,[source]);drain();ui.scan_catalog(ui.target,[target]);drain();ui.source.tree.selection_set(*ui.source.ids);ui.target.tree.selection_set(*ui.target.ids);ui.add_pairs();assert len(ui.pairs)==2
        ui.target.base=base;simpledialog.askstring=lambda *a,**kw:kw['initialvalue'];filedialog.asksaveasfilename=lambda **kw:str(z);ui.export_modload();drain();assert z.is_file() and verify_zip(z,base)
        prompts=[]
        def askdir(**kw):prompts.append(kw);return str(base.dir)
        filedialog.askdirectory=askdir;ui.target.game.set('Ninja Wars');ui.scan_catalog(ui.target,[z]);drain();assert ui.target.existing and len(ui.target.assets)==2 and not ui.pairs
        assert ui.target.game.get()=='Peach Ball' and 'Peach Ball' in prompts[-1]['title'] and 'Ninja Wars' not in prompts[-1]['title']
        ui.scan_catalog(ui.target,[target]);drain();assert ui.target.base is not None and ui.target.base.game=='Peach Ball'
        ui.target.tree.selection_set(*ui.target.ids);ui.source.tree.selection_set(*ui.source.ids);ui.add_pairs();assert len(ui.pairs)==2
        z2=p/'out2.zip';filedialog.asksaveasfilename=lambda **kw:str(z2);ui.export_modload();drain();assert z2.is_file() and len(prompts)==1 and verify_zip(z2,base)
        for geometry in ['1360x768','1440x900','1040x690']:
            root.geometry(geometry);root.update();ui.redraw();root.update()
            for b in [b for b in ui.controls if b.winfo_ismapped()]:assert b.winfo_rooty()+b.winfo_height()<=root.winfo_rooty()+root.winfo_height() and b.winfo_rootx()+b.winfo_width()<=root.winfo_rootx()+root.winfo_width(),(geometry,b.cget('text'))
        ui.close();print('PASS GUI: load, preview, name matching across two CATs, sort, queue, export/reload ModLoad, manifest game detection, base reuse, controls visible.')

if __name__=='__main__':
    if '--gui' in sys.argv:gui()
    else:unittest.main(verbosity=2)
