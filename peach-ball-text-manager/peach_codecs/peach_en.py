#!/usr/bin/env python3
"""Parse and rebuild Peach Ball EN.cat."""
import argparse, csv, hashlib, pathlib, struct, collections
U=lambda b,o:struct.unpack_from('<I',b,o)[0]
def put(b,o,v):struct.pack_into('<I',b,o,v)
def sha(b):return hashlib.sha256(b).hexdigest()
ORIGINAL='bfbcc308430c3572844fa195018644048b3f351bdc34d380695c761fec2bb5d5'
def require(cond,msg):
    if not cond:raise ValueError(msg)
def parse(b):
    h,n=U(b,12),U(b,24)
    require((h,n)==(64,8) and U(b,16)==len(b)-h,'Unexpected container header')
    off=[U(b,h+20+i*4) for i in range(n)]; size=[U(b,h+20+n*4+i*4) for i in range(n)]
    require(off[0]==128,'Unexpected first offset')
    chunks=[]; previous=off[0]
    for o,s in zip(off,size):
        require(o==previous and o+s<=len(b)-h,'Unexpected block alignment')
        end=(o+s+63)//64*64
        require(not any(b[h+o+s:h+end]),'Unexpected padding')
        chunks.append(b[h+o:h+o+s]);previous=end
    require(h+previous==len(b),'Unexpected trailing bytes')
    return h,n,off,chunks
def rows(c):
    if not c:return []
    end=U(c,8);require(end%12==0 and end<=len(c),'Invalid table')
    result=[];p=end
    for i in range(end//12):
        offset=U(c,i*12+8); require(offset==p,'Noncontiguous string pool')
        p=c.index(0,offset)+1
        result.append((U(c,i*12),U(c,i*12+4),c[offset:p-1].decode('utf-8')))
    require(p==len(c),'Unexpected block tail');return result
def rebuild(original,updates):
    h,n,off,chunks=parse(original); b=bytearray(original[:h+off[0]])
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
        b+=b'\0'*((-(len(b)-h))%64)
    require(seen==set(updates),'Unrecognized record')
    put(b,16,len(b)-h);return bytes(b)
