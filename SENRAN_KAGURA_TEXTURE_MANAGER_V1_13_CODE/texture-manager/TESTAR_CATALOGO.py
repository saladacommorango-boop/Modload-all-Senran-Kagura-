"""Regression fixtures contain only synthetic geometric textures."""
import io,struct,tempfile,time,unittest,zipfile,zlib,sys
from pathlib import Path
from PIL import Image
from TESTAR import pattern,png,dds
from catalogo import scan, export_assets,adapt_pairs,describe,filter_assets,name_key
from motor import reference,decode

def u(b,p,v):struct.pack_into('<I',b,p,v)
def leaf(items):
    names=b''.join(n.encode('ascii')+b',\r\n' for n,v in items);pad=256+((len(names)+255)//256)*256;t=256+pad;tl=12+4*len(items);head=bytearray(t+tl)
    struct.pack_into('<4I',head,0,1,1,0,256);struct.pack_into('<4I',head,256,0,2,0,256);u(head,280,pad);u(head,284,len(names));head[512:512+len(names)]=names;body=bytearray()
    for i,(n,v) in enumerate(items):u(head,t+12+4*i,len(body));body.extend(v)
    u(head,t,tl);u(head,t+4,len(items));u(head,t+8,len(body));u(head,288,len(body));out=head+body;out.extend(b'\0'*(-len(out)%256));u(out,16,len(out)-256);return out

def cat(groups):
    f,s=map(leaf,groups);p=1024;a=p+512;second=a+len(f);b=bytearray(a)+f+s
    for off,val in {16:len(b)-256,0x128:len(b)-p,p+16:len(b)-p-256,p+0x118:second-p-256,p+0x11c:second-p-512,p+0x120:len(b)-second}.items():u(b,off,val)
    return bytes(b)

def mib():
    members=[]
    for name,w,h,code,fmt in [('test_a',32,32,8,'DXT1'),('test_b',16,16,10,'DXT5')]:
        payload=zlib.compress(dds(w,h,fmt)[128:]);hbuf=bytearray(64);struct.pack_into('<5I',hbuf,0,0,len(payload),64,65537,code);struct.pack_into('<HH',hbuf,20,w,h);u(hbuf,24,0x01030200);u(hbuf,32,len(payload));u(hbuf,36,0x00020000);hbuf[40:40+len(name)]=name.encode();members.append(hbuf+payload)
    out=bytearray(24);out[:4]=b'MIB ';struct.pack_into('<II',out,4,2,7);struct.pack_into('<H',out,14,len(members))
    for i,m in enumerate(members):u(out,16+4*i,len(out));out.extend(m)
    return bytes(out)

class CatalogTests(unittest.TestCase):
    def test_exact_name_and_multi_target_filter(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'H.cat').write_bytes(cat([[('body',dds(32,32))],[('body_other',dds(16,16))]]));(p/'L.cat').write_bytes(cat([[('BODY',dds(16,16))],[('face',dds(16,16))]]))
            a,_,_=scan([p]);q=filter_assets(a,'nome:body.png');self.assertEqual(len(q),2);self.assertEqual({x.loc.relative for x in q},{'H.cat','L.cat'});self.assertEqual(len(filter_assets(a,'body')),3);self.assertEqual(name_key('offset_00000000'),'');self.assertEqual(filter_assets(a,'nome:offset_00000000'),[])
    def test_cat_zip_folder_named_members(self):
        groups=[[('first',dds(32,32)),('second',png(pattern((16,16))))],[('third',dds(16,16,'DXT1'))]]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);root=p/'game';root.mkdir();(root/'a').mkdir();(root/'b').mkdir();blob=cat(groups);(root/'a'/'same.cat').write_bytes(blob);(root/'b'/'same.cat').write_bytes(blob)
            with zipfile.ZipFile(root/'guest.zip','w',compression=zipfile.ZIP_DEFLATED) as z:z.writestr('wrap/same.cat',blob);z.writestr('../escape.cat',blob)
            a,notes,n=scan([root]);self.assertEqual(n,3);self.assertEqual(len(a),9);self.assertEqual(len(set(x.key for x in a)),9);self.assertTrue(all(x.identity=='CAT indexado' for x in a));self.assertEqual({x.name for x in a},{'first','second','third'});self.assertTrue(any('inseguro' in x for x in notes));self.assertEqual(a[1].raw(),groups[0][1][1]);self.assertFalse((p/'escape.cat').exists())
            run,report=export_assets(a,p);self.assertEqual(len(list(run.rglob('*.dds'))),6);self.assertEqual(len(list(run.rglob('*.png'))),3);self.assertTrue(all(x['status']=='OK' for x in report))
    def test_unknown_container_manual_and_lds(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);b=b'prefix'+dds(32,32)+b'gap'+png(pattern((16,16)));(p/'test.bin').write_bytes(b);(p/'test.lds').write_bytes(b);(p/'empty.cat').write_bytes(b'no images');a,n,t=scan([p]);self.assertEqual(len(a),4);self.assertTrue(all('manual' in x.identity for x in a));self.assertTrue(any('nenhuma' in x for x in n))
    def test_mib_derived(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);f=p/'test.mib';f.write_bytes(mib());a,n,t=scan([f]);self.assertEqual(len(a),2);self.assertEqual(n,[]);self.assertEqual([reference(x.raw()).codec for x in a],['DXT1','DXT5']);self.assertEqual(decode(a[0].raw()).size,(32,32));self.assertTrue(all(x.kind=='mib' for x in a));f.write_bytes(b'broken');self.assertRaises(Exception,a[0].raw)
    def test_4k_to_two_refs_zip_and_cat(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);source=p/'random.png';source.write_bytes(png(pattern((4096,4096))));originals=[dds(1024,1024,'DXT1',4),dds(512,512,'DXT5',3)];blob=cat([[('ref_a',originals[0])],[('ref_b',originals[1])]]);z=p/'ref.zip'
            with zipfile.ZipFile(z,'w') as f:f.writestr('GameData/test.cat',blob)
            a,_,_=scan([source]);b,_,_=scan([z]);self.assertEqual(len(b),2);before=z.read_bytes();run,report=adapt_pairs([(a[0],x) for x in b],p,'strict');self.assertTrue(all(x['status']=='DDS_EXATO' for x in report));
            for i,x in enumerate(report):
                new=(run/x['output']).read_bytes();s=reference(originals[i]);self.assertEqual(reference(new),s);self.assertEqual(len(new),len(originals[i]));self.assertEqual(new[:s.header],originals[i][:s.header]);self.assertEqual(decode(new).size,s.size)
            self.assertEqual(z.read_bytes(),before)
    def test_error_on_invalid_target(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/'s.png';src.write_bytes(png(pattern((64,32))));ref=p/'r.dds';ref.write_bytes(dds(16,16));a,_,_=scan([src]);b,_,_=scan([ref]);run,r=adapt_pairs([(a[0],b[0])],p,'strict');self.assertEqual(r[0]['status'],'ERRO');self.assertEqual(list(run.rglob('*.dds')),[])

def gui():
    import tkinter as tk
    from tkinter import filedialog,messagebox
    from ADAPTADOR import Adapter
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);s=p/'arbitrary.png';s.write_bytes(png(pattern((128,128))));r=p/'ref.cat';r.write_bytes(cat([[('hi',dds(32,32))],[('lo',dds(16,16))]]));z=p/'target.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('GameData/ref.cat',r.read_bytes())
        root=tk.Tk();ui=Adapter(root);root.geometry('1360x768');root.update();errors=[];messagebox.showerror=lambda *a,**k:errors.append(a);messagebox.showwarning=lambda *a,**k:errors.append(a);messagebox.showinfo=lambda *a,**k:None;root.report_callback_exception=lambda *a:errors.append(a)
        def drain():
            end=time.monotonic()+20
            while ui.busy and time.monotonic()<end:root.update();time.sleep(.02)
            root.update();assert not ui.busy and not errors,errors
        ui.scan_catalog(ui.source,[s]);drain();ui.scan_catalog(ui.target,[z]);drain();assert len(ui.source.assets)==1 and len(ui.target.assets)==2
        ui.source.tree.selection_set(*ui.source.ids);ui.target.tree.selection_set(*ui.target.ids);root.update();ui.preview(True);drain();assert len(ui.photos)==3;ui.add_pairs();assert len(ui.pairs)==2
        filedialog.askdirectory=lambda **k:str(p);ui.export_queue();drain();assert len(list(ui.last_run.rglob('*.dds')))==2
        for geometry in ['1360x768','1440x900','1040x690']:
            root.geometry(geometry);root.update();ui.redraw();root.update()
            for b in [b for b in ui.controls if b.winfo_ismapped()]:assert b.winfo_rooty()+b.winfo_height()<=root.winfo_rooty()+root.winfo_height(),(geometry,b.cget('text'))
        root.destroy();print('PASS GUI: source/destination scan, three previews, one-to-many queue, export and buttons visible at 1360x768, 1440x900, 1040x690.')

if __name__=='__main__':
    if '--gui' in sys.argv:gui()
    else:unittest.main(verbosity=2)
