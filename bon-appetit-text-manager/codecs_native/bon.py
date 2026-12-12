#!/usr/bin/env python3
"""Bon Appetit Full Course: extractor/rebuilder for the four supplied BINs.
Python 3.9+; standard library only. No original BINs included.
"""
import argparse, collections, csv, hashlib, json, pathlib, struct, sys

FILES = ('ScriptData.bin', 'ScriptData_EN.bin', 'TextDB.bin', 'SignalCtrlSubtitlesDB.bin')
PTR = {0x35:1, 0x36:1, 0x4a:0, 0x4b:0, 0x4c:0, 0x4d:0, 0x4e:0}
ENC = ('cp932', 'utf-8', 'utf-8', 'utf-8')
MISSING = 0xffffffff
COLS = ('id','arquivo','grupo_contexto','tipo','alinhamento','indice','opcode','offset_en','sha256_en','jp','en','pt_br','status')

def check(cond, message):
    if not cond: raise ValueError(message)
def u32(b, pos): return struct.unpack_from('<I', b, pos)[0]
def put(b, pos, x): struct.pack_into('<I', b, pos, x)
def sha(b): return hashlib.sha256(b).hexdigest()
def align4(n): return (n+3)&~3
def padded(b):
    check(b'\0' not in b, 'Texto com NUL interno')
    return b+b'\0'*(align4(len(b)+1)-len(b))
def decode(raw, enc): return raw.decode(enc, errors='strict')
def read_slot(b, base, rel):
    check(rel%4==0 and base+rel<len(b), 'Offset de texto invalido')
    end=b.index(0,base+rel)
    nxt=align4(end+1)
    check(nxt<=len(b) and not any(b[end:nxt]),'Padding invalido')
    return b[base+rel:end],nxt-base

def writecsv(path, rows, cols):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols,delimiter=';',quoting=csv.QUOTE_ALL,lineterminator='\n')
        w.writeheader();w.writerows(rows)
def readcsv(path):
    with path.open('r',encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f,delimiter=';'))

class Script:
    def __init__(self,b,lang):
        self.b=b;self.lang=lang;self.enc='cp932' if lang=='JP' else 'utf-8'
        magic,n,h,cmd,par,base,version,field=struct.unpack_from('<8I',b)
        check(magic==0x4353524d and version==1 and h==48 and cmd==h+16*n and cmd<=par<=base<=len(b) and (par-cmd)%8==0,'MRSC: cabecalho inesperado')
        self.base=base;self.scenes=[];self.refs={};self.strings={};self.aliases={};self.title_refs={}
        x=0
        while x<len(b)-base:
            raw,nxt=read_slot(b,base,x);check(raw,'MRSC: texto vazio inesperado');self.strings[x]=raw;x=nxt
        check(x==len(b)-base,'MRSC: fim invalido')
        cmds=[struct.unpack_from('<2I',b,pos) for pos in range(cmd,par,8)]
        check(cmds and cmds[0][0]==0,'MRSC: parametros invalidos')
        last=0;last_title=-1
        for k in range(n):
            pos=h+16*k;sid,co,nc,title=struct.unpack_from('<4I',b,pos)
            check(co==last*8 and nc>0 and last+nc<=len(cmds),'MRSC: bloco invalido')
            check(title in self.strings and title>last_title,'MRSC: titulo invalido')
            decode(self.strings[title],'cp932');self.title_refs[pos+12]=title;last_title=title
            end_title=u32(b,pos+28) if k+1<n else len(b)-base
            scene={'id':sid,'commands':[],'title':title}
            for j in range(nc):
                i=last+j;o,op=cmds[i];e=cmds[i+1][0] if i+1<len(cmds) else base-par
                check(o<=e<=base-par and (e-o)%4==0,'MRSC: parametro fora dos limites')
                ref=None
                if op in PTR:
                    p=par+o+4*PTR[op];check(p+4<=par+e,'MRSC: campo ausente')
                    rel=u32(b,p)
                    check(title<=rel<end_title and rel in self.strings and rel not in self.refs,'MRSC: referencia inesperada')
                    decode(self.strings[rel],self.enc);self.refs[rel]=p;ref=rel
                scene['commands'].append({'op':op,'rel':ref,'index':j})
            self.scenes.append(scene);last+=nc
        check(last==len(cmds),'MRSC: comandos nao cobertos')
        check(len({s['id'] for s in self.scenes})==n,'MRSC: IDs duplicados')
        known=set(self.refs)|set(self.title_refs.values());keys=list(self.strings)
        for i,k in enumerate(keys):
            if k in known:continue
            check(i+1<len(keys) and keys[i+1] in self.refs and self.strings[k]==self.strings[keys[i+1]],'MRSC: string sem referencia conhecida')
            self.aliases[k]=keys[i+1]
    def text(self, rel):return decode(self.strings[rel],self.enc)
    def rebuild(self, edits):
        check(set(edits)<=self.refs.keys(),'MRSC: alteracao de texto nao autorizado')
        # All non-text bytes retained; update only known string offset fields.
        head=bytearray(self.b[:self.base]);pool=bytearray();mapping={}
        for old,raw in self.strings.items():
            mapping[old]=len(pool);target=self.aliases.get(old,old)
            pool+=padded(edits.get(target,raw))
        for pos,old in self.title_refs.items():put(head,pos,mapping[old])
        for old,pos in self.refs.items():put(head,pos,mapping[old])
        result=bytes(head+pool);other=Script(result,self.lang)
        check(len(other.refs)==len(self.refs) and len(other.aliases)==len(self.aliases),'MRSC: contagem mudou')
        check(all(other.strings[mapping[k]]==edits.get(self.aliases.get(k,k),v) for k,v in self.strings.items()),'MRSC: verificacao de textos falhou')
        # Mask relocated fields and compare every other byte before the text pool.
        mask=bytearray(result[:self.base])
        for p in list(self.title_refs)+list(self.refs.values()):mask[p:p+4]=self.b[p:p+4]
        check(bytes(mask)==self.b[:self.base],'MRSC: metadados alterados')
        return result

class Database:
    def __init__(self,b,kind):
        self.b=b;self.kind=kind
        magic,n,h,t,base,version,_,_=struct.unpack_from('<8I',b)
        check(magic==0x4244524d and h==32 and version==1 and h<=t<=base<=len(b),'MRDB: cabecalho inesperado')
        self.base=base;self.rows=[];self.slots={};self.ptrs={}
        if kind=='TextDB':
            check(t==base==h+24*n,'TextDB: tamanho da tabela inesperado')
            indices=[(i,h+i*24+8,0) for i in range(n)]
        else:
            check(t==h+12*n and (base-t)%16==0,'Subtitles: tabela invalida')
            indices=[];covered=set()
            for i in range(n):
                off,count,key=struct.unpack_from('<3I',b,h+i*12)
                check(off%16==0 and t+off+16*count<=base,'Subtitles: indice invalido')
                for j in range(count):
                    p=t+off+16*j;check(p not in covered,'Subtitles: indice repetido');covered.add(p);indices.append((i,p,key))
            check(len(covered)==(base-t)//16,'Subtitles: tabela nao coberta')
        for i,p,key in indices:
            vals=struct.unpack_from('<4I',b,p);r={'id':i,'key':key,'p':p,'vals':vals}
            self.rows.append(r)
            for j,rel in enumerate(vals):
                if rel==MISSING:continue
                raw,nxt=read_slot(b,base,rel);decode(raw,ENC[j]);check(rel not in self.slots,'MRDB: referencia compartilhada inesperada')
                self.slots[rel]=(raw,nxt);self.ptrs[p+4*j]=rel
        ordered=sorted(self.slots);x=0
        for k in ordered:
            check(k==x,'MRDB: lacuna de dados inesperada');x=self.slots[k][1]
        self.tail=b[base+x:]
    def text(self,r,j):
        k=r['vals'][j];return '' if k==MISSING else decode(self.slots[k][0],ENC[j])
    def rebuild(self,edits):
        allowed={r['vals'][1] for r in self.rows if r['vals'][1]!=MISSING}
        check(set(edits)<=allowed,'MRDB: alteracao fora da coluna inglesa existente')
        head=bytearray(self.b[:self.base]);pool=bytearray();mapping={}
        for old,(raw,_) in sorted(self.slots.items()):
            mapping[old]=len(pool);pool+=padded(edits.get(old,raw))
        for pos,old in self.ptrs.items():put(head,pos,mapping[old])
        result=bytes(head+pool+self.tail);other=Database(result,self.kind)
        check(other.tail==self.tail and len(other.rows)==len(self.rows),'MRDB: estrutura mudou')
        check(all(other.slots[mapping[k]][0]==edits.get(k,v[0]) for k,v in self.slots.items()),'MRDB: verificacao de textos falhou')
        mask=bytearray(result[:self.base])
        for p in self.ptrs:mask[p:p+4]=self.b[p:p+4]
        check(bytes(mask)==self.b[:self.base],'MRDB: metadados alterados')
        return result

def load(root):
    raw={f:(root/f).read_bytes() for f in FILES}
    return raw,Script(raw[FILES[0]],'JP'),Script(raw[FILES[1]],'EN'),Database(raw[FILES[2]],'TextDB'),Database(raw[FILES[3]],'SignalCtrlSubtitlesDB')

def align_scripts(jp,en):
    check([s['id'] for s in jp.scenes]==[s['id'] for s in en.scenes],'JP/EN: blocos diferentes')
    mapping={};groups=[]
    for a,b in zip(jp.scenes,en.scenes):
        u,v=a['commands'],b['commands'];sid=b['id'];aa=[i for i,x in enumerate(u) if x['op'] not in (0x4a,0x4f)];bb=[i for i,x in enumerate(v) if x['op'] not in (0x4a,0x4f)]
        check([u[i]['op'] for i in aa]==[v[i]['op'] for i in bb],'JP/EN: ancoras divergentes')
        for i,j in zip(aa,bb):
            if v[j]['rel'] is not None:mapping[(sid,j)]=(jp.text(u[i]['rel']),'COMANDO','')
        for k,((x,y),(xx,yy)) in enumerate(zip(zip([-1]+aa,[-1]+bb),zip(aa+[len(u)],bb+[len(v)]))):
            ap=[q for q in u[x+1:xx] if q['op']==0x4a];bp=[q for q in v[y+1:yy] if q['op']==0x4a]
            if len(ap)==len(bp):
                for m,n in zip(ap,bp):mapping[(sid,n['index'])]=(jp.text(m['rel']),'COMANDO','')
            else:
                g=f'GRP-{sid:04d}-{k:03d}'
                groups.append({'grupo_contexto':g,'bloco':sid,'n_jp':len(ap),'n_en':len(bp),'jp_grupo':'\n---\n'.join(jp.text(q['rel']) for q in ap),'en_grupo':'\n---\n'.join(en.text(q['rel']) for q in bp)})
                for q in bp:mapping[(sid,q['index'])]=('','POR_GRUPO',g)
    return mapping,groups

def records(jp,en,text,sub):
    pair,groups=align_scripts(jp,en);out={f:[] for f in FILES[1:]};lookup={}
    for s in en.scenes:
        sid=s['id']
        for q in s['commands']:
            rel=q['rel']
            if rel is None:continue
            j,a,g=pair[(sid,q['index'])];id=f'SC-{sid:04d}-{q["index"]:04d}'
            out[FILES[1]].append(dict(zip(COLS,[id,FILES[1],g or f'SC-{sid:04d}',f'OP_{q["op"]:02X}',a,q['index'],f'{q["op"]:02X}',rel,sha(en.strings[rel]),j,en.text(rel),'','PENDENTE'])))
            lookup[id]=(FILES[1],rel)
    for f,db,prefix in [(FILES[2],text,'TX'),(FILES[3],sub,'SUB')]:
        for i,r in enumerate(db.rows):
            vals=[db.text(r,j) for j in range(4)];rel=r['vals'][1];id=f'{prefix}-{i:05d}';present=rel!=MISSING
            # Only a heuristic: single-character entries may be glyph maps or actual UI labels.
            typ='CARACTERE_OU_ROTULO' if all(len(x)<=1 for x in vals) else 'TEXTO'
            status='PENDENTE' if present else 'SEM_EN_PRESERVAR'
            if present and typ=='CARACTERE_OU_ROTULO':status='REVISAR_TECNICO'
            out[f].append(dict(zip(COLS,[id,f,f'{prefix}-{r["key"]:08X}' if prefix=='SUB' else prefix,typ,'MESMA_LINHA',i,'',rel if present else '',sha(db.slots[rel][0]) if present else '',vals[0],vals[1],'',status])))
            if present:lookup[id]=(f,rel)
    return out,groups,lookup

def table_name(f):return pathlib.Path(f).stem+'.csv'

def extract(root,dest):
    raw,jp,en,text,sub=load(root);rows,groups,_=records(jp,en,text,sub)
    dest.mkdir(parents=True,exist_ok=True)
    for f,rs in rows.items():writecsv(dest/table_name(f),rs,COLS)
    writecsv(dest/'GRUPOS_JP_EN.csv',groups,('grupo_contexto','bloco','n_jp','n_en','jp_grupo','en_grupo'))
    manifest={'format':'BON_APPETIT_MRSC_MRDB_V01','sha256':{f:sha(b) for f,b in raw.items()},'counts':{f:len(rs) for f,rs in rows.items()},'groups':len(groups)}
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('Extracao:',manifest['counts'],'Grupos ambíguos:',len(groups))

def rebuild(root,src,dest):
    raw,jp,en,text,sub=load(root);expected,_,lookup=records(jp,en,text,sub)
    m=json.loads((src/'manifest.json').read_text(encoding='utf-8'))
    check(m['sha256']=={f:sha(b) for f,b in raw.items()},'Originais nao correspondem ao manifesto')
    edits={f:{} for f in expected};seen=set()
    for f,rows in expected.items():
        exp={r['id']:r for r in rows};table=readcsv(src/table_name(f))
        check(len(table)==len(exp),'CSV com registros faltando ou extras: '+f)
        for r in table:
            k=r['id'];check(k in exp and k not in seen,'ID desconhecido ou duplicado: '+k);seen.add(k)
            # No edits to source metadata/texts; status and pt_br can change.
            for c in COLS:
                if c in ('pt_br','status'):continue
                check(r[c]==str(exp[k][c]),'Campo de origem modificado: '+k+' '+c)
            pt=r['pt_br'];check('\x00' not in pt,'NUL em '+k)
            if not pt:continue
            check(k in lookup,'Entrada sem ingles original: '+k)
            ff,rel=lookup[k];check(ff==f,'Arquivo divergente')
            edits[f][rel]=pt.encode('utf-8')
    # Only the three target files; JP original never overwritten.
    built={FILES[1]:en.rebuild(edits[FILES[1]]),FILES[2]:text.rebuild(edits[FILES[2]]),FILES[3]:sub.rebuild(edits[FILES[3]])}
    check(root.resolve()!=dest.resolve(),'Escolha uma pasta de saida separada dos originais')
    dest.mkdir(parents=True,exist_ok=True)
    for f,b in built.items():
        check(not (dest/f).exists(),'Saida existente: '+str(dest/f))
    for f,b in built.items():(dest/f).write_bytes(b)
    print('Reinsercao:',{f:len(e) for f,e in edits.items()})

def verify(root):
    raw,jp,en,text,sub=load(root);rows,groups,_=records(jp,en,text,sub)
    print('Blocos MRSC:',len(en.scenes),'Comandos JP/EN:',sum(len(s['commands']) for s in jp.scenes),sum(len(s['commands']) for s in en.scenes))
    print('Strings MRSC JP/EN:',len(jp.strings),len(en.strings),'Referencias de texto:',len(jp.refs),len(en.refs),'Titulos internos:',len(en.title_refs),'Copias internas:',len(en.aliases))
    print('Alinhamento:',dict(collections.Counter(r['alinhamento'] for r in rows[FILES[1]])),'grupos:',len(groups))
    for f,obj in zip(FILES,(jp,en,text,sub)):
        check(obj.rebuild({})==raw[f],'Roundtrip falhou: '+f);print(f,'roundtrip byte a byte OK',sha(raw[f]))
    # Synthetic, variable-length UTF-8 edits. Never save test binaries.
    testlong='Acentos: a\u00e7\u00e3o, p\u00e3o, caf\u00e9, \u00e2nimo, \u00f5, \u00fa. TESTE DE OFFSETS'.encode('utf8')
    testshort='\u00e9'.encode('utf8')
    refs=list(en.refs);aliases=list(en.aliases.values());ed={refs[0]:testlong,refs[-1]:testshort,aliases[-1]:testlong};en.rebuild(ed)
    print('MRSC EN: teste sintetico com 3 mudancas, acentos, offsets e copia interna OK')
    for f,obj in [(FILES[2],text),(FILES[3],sub)]:
        candidates=[r['vals'][1] for r in obj.rows if r['vals'][1]!=MISSING];obj.rebuild({candidates[0]:testlong,candidates[-1]:testshort});print(f,'teste sintetico de 2 mudancas OK; textos nao ingleses e cauda preservados')
    print('MRDB: linhas EN presentes',sum(r['vals'][1]!=MISSING for r in text.rows),sum(r['vals'][1]!=MISSING for r in sub.rows),'ausentes',sum(r['vals'][1]==MISSING for r in text.rows),sum(r['vals'][1]==MISSING for r in sub.rows))
    print('VALIDACAO OFFLINE; nenhuma garantia de carregamento ou fonte in-game.')

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    for cmd in ['extrair','reconstruir','verificar']:
        a=s.add_parser(cmd);a.add_argument('--originais',type=pathlib.Path,required=True)
        if cmd=='reconstruir':a.add_argument('--csv',type=pathlib.Path,required=True)
        if cmd!='verificar':a.add_argument('--saida',type=pathlib.Path,required=True)
    a=p.parse_args()
    if a.cmd=='extrair':extract(a.originais,a.saida)
    elif a.cmd=='reconstruir':rebuild(a.originais,a.csv,a.saida)
    else:verify(a.originais)
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,UnicodeError,FileNotFoundError,struct.error) as e:sys.exit('ERRO: '+str(e))
