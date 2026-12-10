#!/usr/bin/env python3
"""Rebuild the English campaign CATs from original files and canonical CSVs.
Preserves raw record metadata, voice names, untouched blocks and native alignment.
Used by the Peach Ball text manager.
"""
import argparse, csv, hashlib, json, pathlib, struct
U=lambda b,o:struct.unpack_from('<I',b,o)[0]
def put(b,o,v):struct.pack_into('<I',b,o,v)
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
FAMILIES={'adv':('AdvText(4).cat','ADV.csv',32,16,56,16),'sub':('Sub(3).cat','SUB.csv',64,64,16,0)}
def parse(b,fam):
    name,_,header,align,_,_=FAMILIES[fam];h,n=U(b,12),U(b,24)
    require((h,n)==(header,9 if fam=='adv' else 7) and U(b,16)==len(b)-h,'Unexpected header '+name)
    offs=[U(b,h+20+i*4) for i in range(n)];sizes=[U(b,h+20+n*4+i*4) for i in range(n)]
    require(offs[0]==(96 if fam=='adv' else 128),'Unexpected first block')
    prev=offs[0];blocks=[]
    for o,s in zip(offs,sizes):
        require(o==prev and o+s<=len(b)-h,'Unexpected block offset')
        end=(o+s+align-1)//align*align
        require(not any(b[h+o+s:h+end]),'Nonzero padding')
        blocks.append(b[h+o:h+o+s]);prev=end
    require(h+prev==len(b),'Unexpected tail')
    return h,n,offs,blocks

def rows(c,fam):
    _,_,_,_,stride,head=FAMILIES[fam]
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
    _,_,_,align,stride,head=FAMILIES[fam];h,n,offs,blocks=parse(original,fam)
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

