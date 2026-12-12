#!/usr/bin/env python3
"""Ninja Wars font inventory and isolated registration probes. Python 3.10+.
Never overwrites original files. No third-party packages needed.
"""
import argparse, hashlib, json, math, re, struct, sys
from pathlib import Path

HEADER = struct.Struct('<I4H')
REC = struct.Struct('<I4h4fI')
PAIR_RE = re.compile(r'binary_(\d+)\.bin', re.I)
RU = ''.join(chr(x) for x in range(0x410, 0x450)) + '\u0401\u0451'
PT = 'ÀÁÂÃÇÉÊÍÓÔÕÚÜàáâãçéêíóôõúü'
PL = 'ĄĆĘŁŃÓŚŹŻąćęłńóśźż'
GR = ''.join(chr(x) for x in range(0x391,0x3aa) if x != 0x3a2) + ''.join(chr(x) for x in range(0x3b1,0x3ca)) + 'ΆΈΉΊΌΎΏάέήίόύώϊϋΐΰΪΫ'

def req(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def key(c):
    req(len(c)==1 and c!='\0','Use um caractere Unicode diferente de NUL')
    return int.from_bytes(c.encode('utf8'),'big')
def letter(k):
    try:
        c=k.to_bytes(4,'big').lstrip(b'\0').decode('utf8')
        return c if len(c)==1 and key(c)==k else None
    except (ValueError, UnicodeError):return None

def atlas(raw):
    req(len(raw)>=16,'LDS truncado');start,n,total=struct.unpack_from('<3I',raw)
    req(0<n<=4096 and start==12+4*n and total==len(raw) and start<total,'Cabecalho LDS desconhecido')
    offs=list(struct.unpack_from('<'+'I'*n,raw,12))+[total-start]
    req(offs[0]==0 and all(a<b for a,b in zip(offs,offs[1:])),'Offsets LDS invalidos')
    pages=[];info=[]
    for i,(a,b) in enumerate(zip(offs,offs[1:])):
        p=raw[start+a:start+b];pages.append(p)
        req(len(p)>=128 and p[:4]==b'DDS ','Pagina sem DDS: '+str(i))
        sz,flags,h,w,pitch,depth,mips=struct.unpack_from('<7I',p,4)
        pf=struct.unpack_from('<8I',p,76)
        a8=sz==124 and 2<=w<=8192 and 2<=h<=8192 and pitch==w and mips==1 and depth<=1 and pf==(32,2,0,8,0,0,0,255) and len(p)==128+w*h
        info.append(dict(index=i,width=w,height=h,pitch=pitch,mips=mips,flags=flags,pixel_format=list(pf),a8=a8,bytes=len(p),sha256=sha(p)))
    return pages,info

def pack_atlas(pages):
    start=12+4*len(pages);offs=[];total=0
    for p in pages:offs.append(total);total+=len(p)
    return struct.pack('<3I',start,len(pages),start+total)+struct.pack('<'+'I'*len(pages),*offs)+b''.join(pages)

def tail_info(t):
    req(len(t)>=8,'Bloco auxiliar truncado')
    n,offset=struct.unpack_from('<2I',t)
    req(n<=(len(t)-8)//8,'Quantidade de grupos auxiliares invalida')
    pos=8;groups=[]
    for i in range(n):
        req(pos+8<=len(t),'Cabecalho de grupo truncado')
        k,m=struct.unpack_from('<2I',t,pos);pos+=8
        req(m<=(len(t)-pos)//20,'Grupo auxiliar truncado')
        groups.append(dict(key=k,records=m,offset=pos));pos+=20*m
    return dict(groups=n,relative_offset=offset,group_table_end=pos,remainder_bytes=len(t)-pos,offset_in_bounds=(not n or 0<offset<len(t)),sha256=sha(t),group_headers=groups)

def read_map(raw):
    req(len(raw)>=20,'BIN truncado');flag,a,b,c,d=HEADER.unpack_from(raw)
    n=flag&0x7fffffff;end=12+32*n
    req(flag&0x80000000 and n>0 and end+8<=len(raw),'Formato moderno BIN nao reconhecido')
    rs=[raw[p:p+32] for p in range(12,end,32)]
    return (flag,a,b,c,d),rs,raw[end:]

def audit_pair(b,l):
    result=dict(bin_bytes=len(b),lds_bytes=len(l),bin_sha256=sha(b),lds_sha256=sha(l))
    try:
        h,rs,t=read_map(b);values=[REC.unpack(r) for r in rs];ks=[r[0] for r in values];chars={letter(k) for k in ks};chars.discard(None)
        result.update(header=list(h),flag_byte_10=b[10],byte_11=b[11],glyph_count=len(rs),unique_valid_utf8=len(chars),invalid_keys=sum(letter(k) is None for k in ks),duplicate_keys=len(ks)-len(set(ks)),sorted_keys=all(x<y for x,y in zip(ks,ks[1:])),upper_page_bits=sum(bool(r[-1]>>16) for r in values),nonfinite_uv=sum(not all(math.isfinite(v) for v in r[5:9]) for r in values),missing={name:''.join(c for c in chars0 if c not in chars) for name,chars0 in [('ptBR',PT),('ruRU',RU),('plPL',PL),('elGR',GR)]},tail_bytes=len(t))
        try:result['tail']=tail_info(t)
        except Exception as e:result['tail_error']=str(e)
    except Exception as e:result['map_error']=str(e);values=[]
    try:
        _,infos=atlas(l);result['pages']=infos
        result['invalid_page_references']=sum((r[-1]&65535)>=len(infos) for r in values)
        result['out_of_range_uv']=sum(not all(math.isfinite(v) and -1e-6<=v<=1+1e-6+1/max(1,dim-1) for v,dim in zip(r[5:9],(infos[r[-1]&65535]['width'],infos[r[-1]&65535]['height'])*2)) for r in values if (r[-1]&65535)<len(infos))
    except Exception as e:result['atlas_error']=str(e)
    return result

def probe(b,l,new_char,donor='A',mode='alias'):
    h,rs,t=read_map(b);ti=tail_info(t);pages,info=atlas(l);values=[REC.unpack(r) for r in rs];ks=[r[0] for r in values]
    req(ti['offset_in_bounds'],'Offset auxiliar desconhecido; escrita bloqueada')
    req(b[10]==1 and b[11]==0,'Flags de fonte nao verificadas')
    req(all(letter(k) is not None for k in ks) and all(x<y for x,y in zip(ks,ks[1:])),'Mapa fora do perfil experimental')
    req(all(r[-1]<len(pages) and all(math.isfinite(v) for v in r[5:9]) for r in values),'Paginas ou UV desconhecidos')
    req(all(p['a8'] for p in info),'Somente DDS A8 reconhecido no experimento')
    k=key(new_char);req(k not in ks,'Novo caractere ja existe');req(key(donor) in ks,'Caractere doador ausente')
    r=list(values[ks.index(key(donor))]);r[0]=k
    if mode=='page':
        req(len(pages)<128,'Limite experimental de 128 paginas')
        # Exact page duplicate: keeps the metrics and UV of the donor. This is a
        # registration test, not a renderer for arbitrary glyph shapes.
        p=pages[r[-1]];r[-1]=len(pages);outpages=pages+[p];nl=pack_atlas(outpages)
    else:outpages=pages;nl=l
    outrec=sorted(rs+[REC.pack(*r)],key=lambda x:struct.unpack_from('<I',x)[0])
    nb=HEADER.pack(0x80000000|len(outrec),*h[1:])+b''.join(outrec)+t
    h2,rs2,t2=read_map(nb);p2,_=atlas(nl)
    req(t2==t and h2[1:]==h[1:] and [x for x in rs2 if struct.unpack_from('<I',x)[0]!=k]==rs,'Registros antigos alterados')
    req(p2[:len(pages)]==pages and len(p2)==len(outpages),'Paginas antigas alteradas')
    return nb,nl,dict(mode=mode,new_char=new_char,donor=donor,old_records=len(rs),new_records=len(rs2),old_pages=len(pages),new_pages=len(p2),tail_preserved=True,original_records_preserved=True,original_pages_preserved=True,bin_sha256=sha(nb),lds_sha256=sha(nl))

def scan(folder):
    folder=Path(folder).resolve();out=[]
    for p in sorted(folder.rglob('*')):
        m=PAIR_RE.fullmatch(p.name)
        if not p.is_file() or not m:continue
        pair=[x for x in p.parent.iterdir() if x.is_file() and x.name.casefold()==('fontImage_'+m[1]+'.lds').casefold()]
        if len(pair)!=1:out.append(dict(bin=str(p.relative_to(folder)),error='LDS ausente ou ambiguo'));continue
        try:r=audit_pair(p.read_bytes(),pair[0].read_bytes())
        except Exception as e:r=dict(error=str(e))
        out.append(dict(bin=str(p.relative_to(folder)),lds=str(pair[0].relative_to(folder)),**r))
    return out

def selftest():
    d=bytearray(128+64*64);d[:4]=b'DDS ';struct.pack_into('<7I',d,4,124,0x100f,64,64,64,0,1);struct.pack_into('<8I',d,76,32,2,0,8,0,0,0,255);struct.pack_into('<I',d,108,0x1000);d[128+65]=255
    l=pack_atlas([bytes(d)]);r=REC.pack(key('A'),10,0,0,0,0,0,16/63,16/63,0)
    # Tail: group count, relative pointer to the trailing synthetic data,
    # group header, 20 byte opaque record, and payload.
    t=struct.pack('<4I',1,36,7,1)+bytes(range(20))+b'payload'
    b=HEADER.pack(0x80000001,16,16,16,1)+r+t
    for mode in ('alias','page'):
        nb,nl,info=probe(b,l,'Ж','A',mode);a=audit_pair(nb,nl);assert a['glyph_count']==2 and a['tail']['sha256']==sha(t) and a['invalid_page_references']==0 and info['original_pages_preserved']
        print(mode, json.dumps(info,ensure_ascii=False))
    bad=b[:12+32]+struct.pack('<2I',2,0)
    try:probe(bad,l,'Ж');raise AssertionError('Truncado aceito')
    except ValueError:pass
    try:probe(b,l,'A');raise AssertionError('Duplicado aceito')
    except ValueError:pass
    print('OK: alias, nova pagina, grupo truncado bloqueado, caractere duplicado bloqueado.')

def main():
    ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('audit');a.add_argument('folder');a.add_argument('report')
    p=sub.add_parser('probe');p.add_argument('bin');p.add_argument('lds');p.add_argument('outdir');p.add_argument('--new',required=True);p.add_argument('--donor',default='A');p.add_argument('--mode',choices=['alias','page'],default='alias')
    sub.add_parser('selftest');args=ap.parse_args()
    if args.cmd=='selftest':selftest();return
    if args.cmd=='audit':
        folder=Path(args.folder).resolve();dest=Path(args.report).resolve();req(folder.is_dir(),'Pasta nao encontrada');req(not dest.is_relative_to(folder),'Salve o relatorio fora da pasta de fontes');data=scan(folder)
        with dest.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
        print(len(data),'pares. Relatorio:',dest);return
    bp,lp=Path(args.bin).resolve(),Path(args.lds).resolve();dest=Path(args.outdir).resolve();req(not dest.is_relative_to(bp.parent) and not dest.is_relative_to(lp.parent),'Escolha pasta nova fora das pastas de origem')
    req(bp.parent==lp.parent and PAIR_RE.fullmatch(bp.name) and lp.name.casefold()==('fontImage_'+PAIR_RE.fullmatch(bp.name)[1]+'.lds').casefold(),'Selecione BIN e LDS do mesmo par')
    nb,nl,info=probe(bp.read_bytes(),lp.read_bytes(),args.new,args.donor,args.mode);dest.mkdir(parents=True,exist_ok=False)
    (dest/bp.name).write_bytes(nb);(dest/lp.name).write_bytes(nl);(dest/'RELATORIO.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8');print('EXPERIMENTAL: arquivos de teste, nao ModLoad. O novo caractere desenha o doador. ',dest)
if __name__=='__main__':
    try:main()
    except Exception as e:print('ERRO:',e,file=sys.stderr);sys.exit(1)
