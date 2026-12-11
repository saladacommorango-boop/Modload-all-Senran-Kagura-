#!/usr/bin/env python3
"""Rebuild Reflexions EN.cat from the original + canonical CSVs. Python 3.9+."""
import argparse, csv, hashlib, pathlib, struct, collections
U=lambda b,o:struct.unpack_from('<I',b,o)[0]
def put(b,o,v):struct.pack_into('<I',b,o,v)
def sha(b):return hashlib.sha256(b).hexdigest()
ORIGINAL='09707ec9e7aefb99ff63b5c5313112255d7b82f425a91da80579463298cc4836'
def require(cond,msg):
    if not cond:raise ValueError(msg)
from .cat_container import parse
def rows(c):
    if not c or c==bytes(12):return []
    require(len(c)>=12,'Short EN block');end=U(c,8);require(12<=end<=len(c) and end%12==0,'Invalid table')
    result=[];p=end
    for i in range(end//12):
        offset=U(c,i*12+8); require(offset==p,'Noncontiguous string pool')
        p=c.index(0,offset)+1
        result.append((U(c,i*12),U(c,i*12+4),c[offset:p-1].decode('utf-8')))
    require(p==len(c),'Unexpected block tail');return result
def rebuild(original,updates):
    h,n,off,chunks=parse(original); align=U(original,h+12); b=bytearray(original[:h+off[0]])
    seen=set()
    for k,c in enumerate(chunks):
        old=rows(c); patch={i:t for (block,i),t in updates.items() if block==k}
        if patch:
            head=bytearray(c[:len(old)*12]);pool=bytearray()
            for i,(a,z,t) in enumerate(old):
                if i in patch:t=patch[i];seen.add((k,i))
                require('\x00' not in t,'NUL in text')
                put(head,i*12+8,len(head)+len(pool));pool+=t.encode('utf-8')+b'\0'
            c=bytes(head+pool)
        put(b,h+20+k*4,len(b)-h);put(b,h+20+n*4+k*4,len(c));b+=c
        b+=b'\0'*((-(len(b)-h))%align)
    require(seen==set(updates),'Unrecognized record')
    put(b,16,len(b)-h);return bytes(b)
def main():
    p=argparse.ArgumentParser();p.add_argument('--originais',type=pathlib.Path,default=pathlib.Path('ORIGINAIS'));p.add_argument('--csv',type=pathlib.Path,default=pathlib.Path('CSV'));p.add_argument('--saida',type=pathlib.Path,default=pathlib.Path('RECONSTRUIDOS/EN.cat'));args=p.parse_args()
    original=(args.originais/'EN.cat').read_bytes();require(sha(original)==ORIGINAL,'Original EN.cat SHA-256 mismatch')
    require(rebuild(original,{})==original,'Roundtrip mismatch')
    old=parse(original)[3]; parsed=[rows(c) for c in old]; updates={}; all_keys=set()
    for f in sorted((args.csv/'06_GERAIS').glob('EN_bloco_*.csv')):
        with f.open(encoding='utf-8-sig',newline='') as s:
            for r in csv.DictReader(s,delimiter=';'):
                key=int(r['bloco']),int(r['indice']);require(key not in all_keys,'Duplicate CSV record');all_keys.add(key)
                a,z,src=parsed[key[0]][key[1]]
                require(src==r['en'] and str(z)==r['chave'] and str(z)==r['id_numerico'] and sha(src.encode('utf-8'))==r['sha256_en'],'CSV identity mismatch '+r['id'])
                if r['pt_br']:
                    require(r['estado'] in ('TRADUZIDO','REVISADO_MANTER'),'Unapproved translation '+r['id']);updates[key]=r['pt_br']
    require(len(all_keys)==sum(map(len,parsed)),'Incomplete CSV')
    out=rebuild(original,updates);new=parse(out)[3];changes=0
    for k,c in enumerate(new):
        b=rows(c);a=parsed[k];require(len(a)==len(b),'Record count mismatch')
        for i,(x,y) in enumerate(zip(a,b)):
            require(x[:2]==y[:2] and y[2]==updates.get((k,i),x[2]),'Verification mismatch');changes+=x[2]!=y[2]
    args.saida.parent.mkdir(parents=True,exist_ok=True);args.saida.write_bytes(out)
    print('Roundtrip byte-identical; records:',len(all_keys),'reviewed:',len(updates),'changed:',changes,'output SHA256:',sha(out))
if __name__=='__main__':
    main()
