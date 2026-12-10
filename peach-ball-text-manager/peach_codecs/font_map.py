#!/usr/bin/env python3
"""Peach Ball font-map and atlas extension; requires Pillow. No full fonts bundled."""
import argparse,bisect,collections,hashlib,json,math,struct,unicodedata
from pathlib import Path
from io import BytesIO
from PIL import Image,ImageDraw,ImageOps

TARGET='ÀÁÂÃÇÉÊÍÓÔÕÚÜàáâãçéêíóôõúüō\'↑↓←→—™'
U4=struct.Struct('<4I'); RECORD=struct.Struct('<III11f'); R=Image.Resampling.LANCZOS

def req(ok,msg):
    if not ok: raise ValueError(msg)
def key(c): return int.from_bytes(c.encode('utf8'),'big')
def char(k): return k.to_bytes(4,'big').lstrip(b'\0').decode('utf8')
def sha(b): return hashlib.sha256(b).hexdigest()
def parse_map(b):
    n,w,h,c=U4.unpack_from(b); start=16+16*n
    req(0<n<1000 and len(b)==start+c*56,'Mapa: tamanho inesperado')
    ranges=[U4.unpack_from(b,16+16*j) for j in range(n)]
    rs=list(RECORD.iter_unpack(b[start:])); pos=0
    req(all(a[1]<z[1] for a,z in zip(rs,rs[1:])),'Mapa: ordem invalida')
    for j,(lo,hi,first,count) in enumerate(ranges):
        ss=rs[first:first+count]
        req(first==pos and count>0 and len(ss)==count and ss[0][1]==lo and ss[-1][1]==hi and all(r[0]==j for r in ss),'Mapa: intervalo invalido')
        req(all((r[2]&65535)==len(char(r[1]).encode('utf8')) for r in ss),'Mapa: UTF-8 invalido')
        pos+=count
    req(pos==len(rs),'Mapa: total invalido')
    return (n,w,h),rs

def pack_map(w,h,groups):
    ranges=[]; rs=[]
    for j,ss in enumerate(groups):
        req(bool(ss),'Pagina vazia')
        ranges.append(U4.pack(ss[0][1],ss[-1][1],len(rs),len(ss)))
        rs.extend(RECORD.pack(j,*r[1:]) for r in ss)
    b=U4.pack(len(groups),w,h,len(rs))+b''.join(ranges)+b''.join(rs)
    parse_map(b);return b

def dds_size(p):
    h,w=struct.unpack_from('<2I',p,12); return w,h

def parse_lds(l):
    start,n,total=struct.unpack_from('<3I',l); req(0<n<1000 and start==12+4*n and total==len(l),'LDS: cabecalho invalido')
    off=list(struct.unpack_from('<'+'I'*n,l,12))+[len(l)-start];req(off[0]==0 and all(a<b for a,b in zip(off,off[1:])),'LDS: offsets invalidos')
    out=[l[start+a:start+b] for a,b in zip(off,off[1:])]
    for p in out:
        req(p[:4]==b'DDS ' and p[84:88]==b'DX10','DDS: formato desconhecido')
        w,h=dds_size(p); fmt=struct.unpack_from('<I',p,128)[0]; sz=w*h*4 if fmt==29 else ((w+3)//4)*((h+3)//4)*16 if fmt==98 else -1
        req(sz>=0 and len(p)==148+sz and struct.unpack_from('<I',p,28)[0]==1,'DDS: tamanho invalido')
    return out

def pack_lds(pages):
    start=12+4*len(pages); offsets=[]; off=0
    for p in pages: offsets.append(off);off+=len(p)
    out=struct.pack('<3I',start,len(pages),start+off)+struct.pack('<'+'I'*len(pages),*offsets)+b''.join(pages)
    req(parse_lds(out)==pages,'LDS: falha roundtrip');return out

def coords(r,sz):return tuple(round(v*s) for v,s in zip((r[7],r[9],r[8],r[10]),(*sz,*sz)))
def decode(p):return Image.open(BytesIO(p)).convert('RGBA')
def box(im):
    b=im.getchannel('A').getbbox(); req(b is not None,'Glifo vazio');return b

def tight(im):return im.crop(box(im))
def ink(w,h,pts,th):
    s=8; a=Image.new('L',(w*s,h*s)); d=ImageDraw.Draw(a); line=[(round(x*s),round(y*s)) for x,y in pts]; sw=max(1,round(th*s));d.line(line,fill=255,width=sw,joint='curve')
    rad=sw/2
    for x,y in line:d.ellipse((round(x-rad),round(y-rad),round(x+rad),round(y+rad)),fill=255)
    m=Image.new('RGBA',(w,h),(255,255,255,0));m.putalpha(a.resize((w,h),R));return m

def fit_mark(im,w,h):return tight(im).resize((max(1,w),max(1,h)),R)

def compose(c,crop,size):
    base,mark=unicodedata.normalize('NFD',c); tile=crop(base).copy();W,H=tile.size; b=box(tile)
    # Existing ASCII punctuation supplies the visual style of each source font.
    grave=tight(crop('`')); ah=max(3,round(size*.15)); aw=max(4,round(size*.18))
    if mark=='\u0301': accent=fit_mark(ImageOps.mirror(grave),aw,ah)
    elif mark=='\u0300': accent=fit_mark(grave,aw,ah)
    elif mark=='\u0302': accent=fit_mark(crop('^'),max(5,round(size*.27)),max(3,round(size*.14)))
    elif mark=='\u0303': accent=fit_mark(crop('~'),max(5,round(size*.30)),max(3,round(size*.12)))
    elif mark=='\u0304': accent=fit_mark(crop('-'),max(5,round(size*.28)),max(2,round(size*.065)))
    elif mark=='\u0308':
        dot=crop('i'); ab=box(dot); col=dot.getchannel('A'); rows=[col.crop((0,y,W,y+1)).getbbox() is not None for y in range(H)];end=next((y for y in range(ab[1],ab[3]) if not rows[y]),ab[1]+max(2,round(size*.10)));dot=tight(dot.crop((0,0,W,end)))
        dw=max(2,round(size*.09));dh=max(2,round(size*.09));dot=dot.resize((dw,dh),R);gap=max(2,round(size*.075));accent=Image.new('RGBA',(2*dw+gap,dh));accent.paste(dot,(0,0));accent.paste(dot,(dw+gap,0))
    elif mark=='\u0327':
        cw=max(4,round(size*.18));ch=max(4,round(size*.20));
        accent=tight(ink(cw+4,ch+4,[(cw*.52+2,1.5),(cw*.38+2,ch*.32+1),(cw*.70+2,ch*.45+1),(cw*.70+2,ch*.75+1),(cw*.35+2,ch*.92+1),(cw*.10+2,ch*.82+1)],max(1.2,size*.055)))
    else:raise ValueError('Acento desconhecido')
    if base=='i' and mark!='\u0327':
        col=tile.getchannel('A'); rows=[col.crop((0,y,W,y+1)).getbbox() is not None for y in range(H)];end=next((y for y in range(b[1],b[3]) if not rows[y]),None);
        if end is None:
            # Some decorative fonts use a dotless italic i, others join dot and stem.
            if W==76: end=b[1]+max(3,round(size*.115))
        if end is not None: tile.paste((0,0,0,0),(0,0,W,end));b=box(tile)
    if mark=='\u0327':
        y=b[3]-1
        if y+accent.height>H-1:accent=accent.resize((accent.width,max(2,H-1-y)),R)
    else:
        gap=max(1,round(size*.035)); min_top=accent.height+gap+1
        if b[1]<min_top:
            body=tile.crop(b);nh=b[3]-min_top;req(nh>=body.height*.65,'Espaco insuficiente para acento')
            tile=Image.new('RGBA',(W,H));tile.paste(body.resize((body.width,nh),R),(b[0],min_top));b=box(tile)
        y=b[1]-gap-accent.height
    x=round((b[0]+b[2]-accent.width)/2);x=max(0,min(W-accent.width,x));req(0<=y and y+accent.height<=H,'Acento fora da celula');tile.alpha_composite(accent,(x,y));return tile,base

def symbol(c,crop,size):
    W,H=crop('A').size; tile=Image.new('RGBA',(W,H)); cap=box(crop('A')); base='A'
    if c=="'":
        a=ImageOps.flip(tight(crop(','))); a=a.resize((max(2,round(size*.10)),max(3,round(size*.18))),R); x=(W-a.width)//2;y=cap[1];base=','
    elif c=='—':
        b=box(crop('-'));a=fit_mark(crop('-'),round(W*.82),b[3]-b[1]);x=(W-a.width)//2;y=b[1];base='-'
    elif c=='™':
        h=max(5,round(size*.27)); t=tight(crop('T'));m=tight(crop('M')); t=t.resize((max(2,round(t.width*h/t.height)),h),R);m=m.resize((max(2,round(m.width*h/m.height)),h),R);gap=max(1,round(size*.04));a=Image.new('RGBA',(t.width+gap+m.width,h));a.paste(t,(0,0));a.paste(m,(t.width+gap,0));x=(W-a.width)//2;y=cap[1];base='T'
    elif c in '↑↓←→':
        d=round(size*.59); sw=max(1.5,round(size*.065));p=d*.5;pad=max(2,sw);a=ink(d,d,[(pad,p),(d-pad-1,p),(d*.60,d*.20)],sw);a.alpha_composite(ink(d,d,[(d-pad-1,p),(d*.60,d*.80)],sw));a=a.rotate({'→':0,'↑':90,'←':180,'↓':270}[c]);a=tight(a);x=(W-a.width)//2;y=(H-a.height)//2;base='A'
    else:raise ValueError(c)
    req(0<=x and 0<=y and x+a.width<=W and y+a.height<=H,'Simbolo fora da celula');tile.paste(a,(x,y));return tile,base

