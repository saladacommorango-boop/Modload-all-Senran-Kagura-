"""Shinovi native CAT / TAMS / UTF-16 codecs. Preserve all non-text records."""
from pathlib import Path
import struct
from sv_core import Row,Resource,require,read
import sv_codec as c

def pool_parse(data,alignment=16):
    start=c.U32(data,0);require(start%4==0 and 4<=start<len(data),'Offset pool start');offs=list(struct.unpack_from('<%dI'%(start//4),data));require(offs[0]==start and all(a<b for a,b in zip(offs,offs[1:])),'Pool offsets')
    strings=[]
    for a,b in zip(offs,offs[1:]+[len(data)]):
        require(a%2==0 and a<b<=len(data),'Pool bounds');s=data[a:b].decode('utf-16le');require('\0' in s,'Pool terminator');text,tail=s.split('\0',1);require(not tail.strip('\0'),'Pool padding');strings.append(text)
    return strings

def pool_write(data,changes,alignment=16):
    strings=pool_parse(data);out=bytearray(len(strings)*4)
    for i,s in enumerate(strings):struct.pack_into('<I',out,i*4,len(out));out.extend((changes.get(i,s)+'\0').encode('utf-16le'))
    out.extend(b'\0'*(c.align(len(out),alignment)-len(out)));return bytes(out)

def jimaku_parse(data):
    n=c.U32(data,0);require(0<n<=100000 and 4+8*n<len(data),'Jimaku header');r=[struct.unpack_from('<HHI',data,4+8*i) for i in range(n)];offs=[x[2] for x in r];require(offs[0]==4+8*n and all(a<b for a,b in zip(offs,offs[1:])),'Jimaku offsets');s=[]
    for a,b in zip(offs,offs[1:]+[len(data)]):
        require(a%2==0 and a<b<=len(data),'Jimaku bounds');t=data[a:b].decode('utf-16le');require('\0' in t,'Jimaku terminator');v,tail=t.split('\0',1);require(not tail.strip('\0'),'Jimaku padding');s.append(v)
    return [(a,b) for a,b,o in r],s

def jimaku_write(data,changes):
    ids,s=jimaku_parse(data);out=bytearray(data[:4+8*len(ids)])
    for i,v in enumerate(s):struct.pack_into('<I',out,8+8*i,len(out));out.extend((changes.get(i,v)+'\0').encode('utf-16le'))
    out.extend(b'\0'*(c.align(len(out))-len(out)));return bytes(out)

def resource(layout,rel,jprel,kind):
    p=layout.path(rel);raw=read(p);typ,h,blocks=c.cat(raw);jp=[]
    if jprel:
        q=layout.path(jprel)
        if q.is_file():jp=c.cat(read(q))[2]
    jmap={b['name']:b['data'] for b in jp};native=[];editors={}
    def descriptor(i,block):
        b=block['data'];name=block['name']
        if kind=='STORY':
            t=c.tams(b);return t['strings'],(name,t['command_bytes']),lambda ch:c.tams_write(b,ch)
        if kind=='UNICODE':return c.unicode_table(b),(name,),lambda ch:c.unicode_write(b,ch)
        if kind=='SUBS':ids,strings=jimaku_parse(b);return strings,(name,tuple(ids)),lambda ch:jimaku_write(b,ch)
        if kind=='TUTORIAL' and i in (1,2):return pool_parse(b),(name,),lambda ch:pool_write(b,ch,64)
        if kind=='ARCADE' and i==len(blocks)-1:return pool_parse(b),(name,),lambda ch:pool_write(b,ch,64)
        return None
    for i,b in enumerate(blocks):
        desc=descriptor(i,b)
        if desc is None:continue
        vals,meta,writer=desc
        require(writer({})==b['data'],'Block roundtrip failed: '+rel+' / '+str(i));jpvals=[]
        if b['name'] in jmap:
            try:
                jdesc=descriptor(i,dict(b,data=jmap[b['name']]))
                if jdesc and len(jdesc[0])==len(vals):jpvals=jdesc[0]
            except (ValueError,UnicodeError,struct.error,IndexError):pass
        native.append((i,vals,meta,jpvals));editors[i]=writer
    require(c.cat_write(raw,{})==raw,'CAT roundtrip failed: '+rel)
    def rows(data):
        t,hh,bs=c.cat(data);require(t==typ and hh==h and len(bs)==len(blocks),'CAT layout changed')
        result=[];editable_blocks=set(editors)
        for i,(old,new) in enumerate(zip(blocks,bs)):
            require(old['name']==new['name'],'CAT name changed')
            if i not in editable_blocks:require(old['data']==new['data'],'Non-text block changed')
        for i,oldvals,meta,jvals in native:
            vals,m,_=descriptor(i,bs[i]);require(m==meta and len(vals)==len(oldvals),'Text structure changed')
            for k,v in enumerate(vals):
                rowid=f'{i:03d}:{k:05d}';editable=bool(oldvals[k].strip()) and oldvals[k] not in ('\u4ed5\u69d8\u524a\u9664',)
                result.append(Row(rowid,str(i),v,jvals[k] if jvals else '',(i,k),editable,(i,k,meta[0])))
        return result
    def build(changes):
        edits={}
        for (i,k),v in changes.items():edits.setdefault(i,{})[k]=v
        return c.cat_write(raw,{i:editors[i](ch) for i,ch in edits.items()}) if edits else raw
    return Resource(layout.logical(p),kind,raw,rows(raw),build,rows)

def load_resources(layout,errors=None):
    specs=[('text/text_unicode.cat','text/text_unicode_jp.cat','UNICODE'),('text/JimakuData.cat',None,'SUBS'),('script/cmn/tutorial.cat','script/cmn/tutorial_jp.cat','TUTORIAL'),('script/arcade/arc_voice.cat','script/arcade_jp/arc_voice.cat','ARCADE')]
    folder=layout.base/'script/scenario'
    if folder.is_dir():
        for p in sorted(folder.glob('script_*.cat')):
            if p.name=='script_sample.cat':continue
            specs.append(('script/scenario/'+p.name,'script/scenario_jp/'+p.name,'STORY'))
    out=[]
    for rel,jp,k in specs:
        if not layout.path(rel).is_file():continue
        try:out.append(resource(layout,rel,jp,k))
        except (ValueError,OSError,AssertionError,struct.error,UnicodeError,IndexError) as e:
            if errors is None:raise
            errors.append(rel+': '+str(e))
    require(out,'No supported text resources');return out
