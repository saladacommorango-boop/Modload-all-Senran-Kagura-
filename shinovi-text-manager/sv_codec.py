#!/usr/bin/env python3
"""Shinovi Versus PC: read-only investigation and validated text-table codecs.
Run: python auditar_sv.py ORIGINAL_DIR OUTPUT_DIR
No game files are modified. Python 3 standard library only.
"""
from pathlib import Path
import collections, csv, hashlib, json, struct, sys

U32=lambda b,o:struct.unpack_from('<I',b,o)[0]
U16=lambda b,o:struct.unpack_from('<H',b,o)[0]

def need(x,msg):
    if not x: raise ValueError(msg)

def align(x,n=16): return (x+n-1)//n*n

def digest(b): return hashlib.sha256(b).hexdigest()

def index(b):
    first=U32(b,8); need(first%4==0 and first+8<len(b),'index header')
    offsets=struct.unpack_from('<%dI'%(first//4),b,8)
    paths=[]
    for o in offsets:
        start=o+8; need(first+8<=start<len(b),'index offset')
        paths.append(b[start:b.index(0,start)].decode('ascii'))
    return paths

def cat(b):
    h=U32(b,0); need(4<=h<=len(b) and h%4==0,'CAT header outside file')
    w=struct.unpack_from('<%dI'%(h//4),b)
    need(0xffffffff in w,'CAT missing sentinel'); e=w.index(0xffffffff)
    if e and e%3==0 and b[h:h+4]==b'TAMS':
        rows=[]
        for i in range(0,e,3):
            o,s,k=w[i:i+3]; next_o=w[i+3] if i+3<e else len(b)
            need(h<=o<=o+s<=k<next_o<=len(b),'named bounds')
            name_end=b.index(0,k)+1; need(name_end<=next_o,'named filename')
            name=b[k:name_end-1].decode('ascii').strip()
            need(not any(b[o+s:k]) and not any(b[name_end:next_o]),'named nonzero padding')
            rows.append({'name':name,'offset':o,'size':s,'name_offset':k,'name_raw':b[k:name_end],'data':b[o:o+s]})
        return 'named',h,rows
    need(e>0 and all(h<=o<len(b) for o in w[:e]) and all(a<b for a,b in zip(w[:e],w[1:e])),'simple offsets invalid')
    return 'simple',h,[{'name':str(i),'offset':o,'size':end-o,'data':b[o:end]} for i,(o,end) in enumerate(zip(w[:e],list(w[1:e])+[len(b)]))]

def cat_write(b,changes):
    """Rebuild only the two tested text container formats. Simple CAT alignment
    here is deliberately limited to text_unicode, not generic resources."""
    typ,h,rows=cat(b);out=bytearray(b[:h])
    for i,r in enumerate(rows):
        data=changes.get(i,r['data']);o=len(out)
        if typ=='named':
            out.extend(data);out.extend(b'\0'*(align(len(out))-len(out)));k=len(out)
            out.extend(r['name_raw'])
            if i+1<len(rows):out.extend(b'\0'*(align(len(out))-len(out)))
            struct.pack_into('<III',out,i*12,o,len(data),k)
        else:
            need(len(data)%16==0,'text CAT block alignment');struct.pack_into('<I',out,i*4,o);out.extend(data)
    return bytes(out)

def tams(b):
    need(b[:4]==b'TAMS','TAMS magic');v,c,q,f=struct.unpack_from('<4H',b,4)
    need(v==2 and f in (0,1),'TAMS version/flag'); a,z=struct.unpack_from('<2H',b,12)
    start=16+2*f; offs=[U16(b,start+2*i) for i in range(q)]
    cmdtab=start+2*q; cmds=[U16(b,cmdtab+2*i) for i in range(c)]
    need(cmdtab+2*c<=a<=z<=len(b) and (not f or U16(b,16)==0),'TAMS tables')
    need(all(a<=o<z for o in cmds),'TAMS command offsets')
    need((not q and z==len(b)) or (q and offs[0]==z and all(x<y for x,y in zip(offs,offs[1:])) and offs[-1]<len(b)),'TAMS string offsets')
    strings=[]
    for o,e in zip(offs,offs[1:]+[len(b)]):
        need(o%2==0 and e%2==0,'TAMS odd offset'); s=b[o:e].decode('utf-16le')
        need(s.endswith('\0') and '\0' not in s[:-1],'TAMS terminator')
        strings.append(s[:-1])
    return {'commands':c,'flag':f,'start':start,'text_start':z,'strings':strings,'command_bytes':b[a:z]}

def tams_write(b,changes):
    p=tams(b); strings=p['strings'].copy()
    for i,s in changes.items():
        need(0<=i<len(strings) and '\0' not in s,'bad replacement');strings[i]=s
    out=bytearray(b[:p['text_start']]);
    for i,s in enumerate(strings):
        need(len(out)<=65535,'TAMS pointer overflow')
        struct.pack_into('<H',out,p['start']+i*2,len(out));out.extend((s+'\0').encode('utf-16le'))
    need(len(out)<=65535,'TAMS size exceeds conservative limit')
    return bytes(out)

def unicode_table(b):
    first=U32(b,4);need(first%8==0 and 8<=first<len(b),'text table')
    rows=[];offs=[]
    for j in range(first//8):
        id,o=struct.unpack_from('<II',b,j*8);need(id==j and first<=o<len(b) and o%2==0,'text id/offset');offs.append(o)
    need(offs[0]==first and all(a<b for a,b in zip(offs,offs[1:])),'text offset ordering')
    for j,(o,e) in enumerate(zip(offs,offs[1:]+[len(b)])):
        raw=b[o:e].decode('utf-16le');need('\0' in raw,'text terminator');s,tail=raw.split('\0',1);need(not tail.strip('\0'),'nonzero text tail');rows.append(s)
    return rows

def unicode_write(b,changes):
    strings=unicode_table(b);out=bytearray(len(strings)*8)
    for i,s in enumerate(strings):
        s=changes.get(i,s);need('\0' not in s,'embedded NUL');struct.pack_into('<II',out,i*8,i,len(out));out.extend((s+'\0').encode('utf-16le'))
    out.extend(b'\0'*(align(len(out))-len(out)));return bytes(out)

