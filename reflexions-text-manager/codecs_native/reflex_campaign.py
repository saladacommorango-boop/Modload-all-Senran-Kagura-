#!/usr/bin/env python3
"""Rebuild the English campaign CATs from original files and canonical CSVs.
Preserves raw record metadata, voice names, untouched blocks and native alignment.
Python 3.9+; run from project directory.
"""
import argparse, csv, hashlib, json, pathlib, struct
U=lambda b,o:struct.unpack_from('<I',b,o)[0]
def put(b,o,v):struct.pack_into('<I',b,o,v)
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
FAMILIES={'adv':('AdvText(2).cat','AdvText.csv',32,16,56,16),'sub':('Sub(1).cat','Sub.csv',64,64,16,0)}
from .cat_container import parse as parse_container
def parse(b,fam):
    require(fam in FAMILIES,"Unsupported CAT family")
    return parse_container(b)

def rows(c,fam):
    if not c:return []
    _,_,_,_,stride,head=FAMILIES[fam]
    require(len(c)>=max(head,16),"Short campaign block")
    n=U(c,0) if fam=='adv' else U(c,12)//stride
    end=head+n*stride
    require(end<=len(c) and U(c,20 if fam=='adv' else 12)==end,'Invalid table')
    pos=end;result=[]
    def get(offset):
        nonlocal pos
        require(offset==pos,'Noncontiguous string pool')
        p=c.index(0,offset);pos=p+1
        return c[offset:p].decode('utf-8')
    for i in range(n):
        j=head+i*stride
        raw=bytearray(c[j:j+stride]);to=U(c,j+(4 if fam=='adv' else 12));text=get(to)
        if fam=='adv':
            num=U(c,j);key=c[j+8:j+24].split(b'\0')[0].decode('ascii');voice=c[j+24:j+56].split(b'\0')[0].decode('ascii');put(raw,4,0)
        else:
            num=U(c,j+4);voice=get(U(c,j+8));key=voice;put(raw,8,0);put(raw,12,0)
        result.append((num,key,voice,text,bytes(raw),to))
    require(pos==len(c),'Unexpected block tail')
    return result

def rebuild(original,fam,updates):
    _,_,_,align,stride,head=FAMILIES[fam];h,n,offs,blocks=parse(original,fam);align=U(original,h+12)
    b=bytearray(original[:h+offs[0]]);seen=set()
    for k,c in enumerate(blocks):
        rr=rows(c,fam);patch={i:t for (block,i),t in updates.items() if block==k}
        if patch:
            table=bytearray(c[:head+len(rr)*stride]);pool=bytearray()
            for i,(_,_,voice,t,_,_) in enumerate(rr):
                if i in patch:t=patch[i];seen.add((k,i))
                require('\0' not in t,'NUL in text')
                j=head+i*stride;put(table,j+(4 if fam=='adv' else 12),len(table)+len(pool));pool+=t.encode('utf-8')+b'\0'
                if fam=='sub':
                    put(table,j+8,len(table)+len(pool));pool+=voice.encode('utf-8')+b'\0'
            c=bytes(table+pool)
        put(b,h+20+k*4,len(b)-h);put(b,h+20+n*4+k*4,len(c));b+=c;b+=b'\0'*((-(len(b)-h))%align)
    require(seen==set(updates),'Unrecognized record');put(b,16,len(b)-h);return bytes(b)

def build(project,fam):
    name,filename,*_=FAMILIES[fam];m=json.loads((project/'MANIFESTO.json').read_text(encoding='utf-8'))
    original=(project/'ORIGINAIS'/name).read_bytes();require(sha(original)==m['files'][name]['sha256'],'Original hash mismatch')
    require(rebuild(original,fam,{})==original,'Original roundtrip mismatch')
    h,_,offs,blocks=parse(original,fam);parsed=[rows(c,fam) for c in blocks];updates={};seen=set()
    for f in sorted((project/'CSV').glob('0[1-5]_*/'+filename)):
        with f.open(encoding='utf-8-sig',newline='') as fp:
            for r in csv.DictReader(fp,delimiter=';'):
                k,i=int(r['bloco']),int(r['indice']);key=k,i
                require(key not in seen,'Duplicate CSV record');seen.add(key)
                num,ch,voice,src,_,off=parsed[k][i]
                require(r['arquivo_en']==name and str(num)==r['id_numerico'] and ch==r['chave'] and voice==r['voz'] and src==r['en'] and sha(src.encode('utf-8'))==r['sha256_en'] and h+offs[k]+off==int(r['offset_en']),'CSV identity mismatch '+r['id'])
                if r['pt_br']:
                    require(r['estado'] in ('TRADUZIDO','REVISADO_MANTER'),'Unapproved translation '+r['id']);updates[key]=r['pt_br']
    require(len(seen)==sum(map(len,parsed)),'Incomplete CSV')
    out=rebuild(original,fam,updates);newblocks=parse(out,fam)[3];changed=[]
    for k,(old,new) in enumerate(zip(parsed,newblocks)):
        rr=rows(new,fam);require(len(rr)==len(old),'Record count changed')
        if not any(k==block for block,_ in updates):require(new==blocks[k],'Untouched block changed')
        for i,(a,b) in enumerate(zip(old,rr)):
            require(a[:3]==b[:3] and a[4]==b[4] and b[3]==updates.get((k,i),a[3]),'Record verification mismatch')
            if a[3]!=b[3]:changed.append((k,i))
    p=project/'RECONSTRUIDOS'/name;p.parent.mkdir(exist_ok=True);p.write_bytes(out)
    return {'file':'RECONSTRUIDOS/'+name,'sha256':sha(out),'original_sha256':sha(original),'records':len(seen),'reviewed':len(updates),'changed':len(changed),'changed_blocks':sorted(set(k for k,i in changed)),'roundtrip_original_identical':True,'untouched_blocks_identical':True,'previous_compatible':{}}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--project',type=pathlib.Path,default=pathlib.Path('.'));ap.add_argument('--family',choices=['all','adv','sub'],default='all');args=ap.parse_args()
    for fam in FAMILIES if args.family=='all' else [args.family]:print(json.dumps(build(args.project,fam),ensure_ascii=False))
if __name__=='__main__':main()
