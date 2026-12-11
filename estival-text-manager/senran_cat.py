# -*- coding: utf-8 -*-
"""Motor de leitura/reconstrucao de CAT para Senran Kagura: Estival Versus.
Sem dependencias externas. Nao modifica arquivos de origem.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import csv
import hashlib
import json
import os
import re
import struct
from typing import Optional

ADV_ID = re.compile(rb'(?:[a-z]{2}[0-9]{2}|[0-9]{2})_(?:dm|nv|tk)_[0-9]{5}\x00')
CONTROLES = re.compile(r'<[^<>\r\n]{1,180}>|\[[▽◇]\]')
FORMATOS = {'TEXT_E.cat': 'TEXT', 'TEXT_J.cat': 'TEXT', 'AdvTextE.cat': 'ADV', 'AdvTextJ.cat': 'ADV'}
SEC_NAMES_ADV = ('MS (historia principal)', 'AC (Arcade)', 'AT (conversas)',
                 'PB (Pair Battle)', 'PT (Pair Talk)', 'OUT (extras)', 'VT (outros)')

class CatError(Exception):
    pass


def _u32(data, pos):
    return struct.unpack_from('<I', data, pos)[0]


def _pack_u32(data, pos, value):
    if value < 0 or value > 0xFFFFFFFF:
        raise CatError('O tamanho ultrapassa o limite de 32 bits do formato CAT.')
    struct.pack_into('<I', data, pos, value)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def clean_display(text):
    return text.rstrip(' ')


def protected_sequence(text):
    return CONTROLES.findall(text)


def validate_translation(original, translated, strict_controls=True):
    issues = []
    if '\x00' in translated:
        issues.append('O texto contem NUL (caractere proibido).')
    if '\r' in translated:
        issues.append('Retorno de carro (CR) nao e permitido; use Enter (LF).')
    if any(ord(c) < 32 and c not in '\n\t' for c in translated):
        issues.append('Ha caracteres de controle invalidos no texto.')
    try:
        translated.encode('utf-8')
    except UnicodeError:
        issues.append('Texto nao pode ser codificado como UTF-8.')
    if strict_controls and protected_sequence(original) != protected_sequence(translated):
        issues.append('Comandos internos alterados ou fora de ordem. Use o Editor guiado para protege-los.')
    return issues


@dataclass
class Entry:
    section: int
    ordinal: int
    key: str
    label: str
    original: str
    raw_text: str
    text_start: int
    end: int
    pointer_pos: int
    offset_relative: int
    section_name: str
    japanese: str = ''
    translation: str = ''
    edited: bool = False

    @property
    def capacity(self):
        return len(self.raw_text.encode('utf-8'))

    @property
    def visible(self):
        return clean_display(self.original)

    @property
    def effective_translation(self):
        return self.translation if self.edited else self.visible

    @property
    def changed(self):
        return self.edited and self.translation != self.visible

    @property
    def status(self):
        if self.changed: return 'EDITADO'
        return 'ORIGINAL'


@dataclass
class Section:
    number: int
    start: int
    used_length: int
    end: int
    entries: list[Entry] = field(default_factory=list)


class CatCatalog:
    """Abre originais CAT e cria novo CAT, com suporte a textos maiores.

    Para entrada TEXT: indices <Q,I> no inicio de cada secao.
    Para entrada ADV: IDs ASCII com ponteiro u32 imediatamente antes do ID.
    Ponteiros sao relativos ao inicio da secao.
    """
    def __init__(self, path_or_bytes, kind: Optional[str] = None, expected_count=None):
        self.path = str(path_or_bytes) if isinstance(path_or_bytes, (str, Path)) else '<memoria>'
        self.data = Path(path_or_bytes).read_bytes() if isinstance(path_or_bytes, (str, Path)) else bytes(path_or_bytes)
        if kind is None:
            name = Path(self.path).name
            kind = 'ADV' if name.lower().startswith('advtext') else 'TEXT' if name.upper().startswith('TEXT_') else None
        if kind not in ('TEXT','ADV'):
            raise CatError('Tipo desconhecido. Selecione TEXT_E.cat ou AdvTextE.cat.')
        self.kind = kind
        self.sections = []
        self.entries = []
        self.by_key = {}
        self.base = 0
        self.header_start = 0
        self.n_sections = 0
        self.align = 64 if kind=='TEXT' else 16
        self.fingerprint = sha256(self.data)
        self._parse(expected_count=expected_count)

    def _parse(self, expected_count=None):
        b=self.data
        if len(b)<112 or _u32(b,0)!=1 or _u32(b,4)!=1:
            raise CatError('Cabecalho CAT nao reconhecido. Arquivo nao suportado.')
        base = _u32(b,0x0C)
        if base not in (0x20,0x40):
            raise CatError('Cabecalho CAT com alinhamento inesperado.')
        if (self.kind=='TEXT' and base!=0x40) or (self.kind=='ADV' and base!=0x20):
            raise CatError('O arquivo parece ser do tipo contrario ao selecionado.')
        self.base=base
        n=_u32(b,base+4)
        if n!=(47 if self.kind=='TEXT' else 7):
            raise CatError(f'Numero inesperado de secoes: {n}. Esperado: '+('47' if self.kind=='TEXT' else '7'))
        self.n_sections=n
        self.table_start=base+0x14
        self.size_table_start=self.table_start+4*n
        header_end=base+_u32(b,self.table_start)
        if header_end>len(b) or self.size_table_start+4*n>header_end:
            raise CatError('Tabela de secoes excede limites do arquivo.')
        self.prefix=b[:header_end]
        starts=[base+_u32(b,self.table_start+4*i) for i in range(n)]
        lengths=[_u32(b,self.size_table_start+4*i) for i in range(n)]
        if any(starts[i]>=starts[i+1] for i in range(n-1)):
            raise CatError('Indices de secoes nao estao em ordem. Se for um patch expandido antigo, use o CAT original como base e a opcao Importar CAT traduzido.')
        if starts[0]!=header_end:
            raise CatError('Primeira secao nao coincide com o fim do cabecalho.')
        for i in range(n):
            end=starts[i+1] if i+1<n else len(b)
            if starts[i]<header_end or end>len(b) or end-starts[i]<lengths[i]:
                raise CatError(f'Secao {i}: tamanho incoerente.')
            section=Section(i,starts[i],lengths[i],end)
            self.sections.append(section)
            if self.kind=='TEXT':
                self._parse_text(section, expected_count[i] if expected_count else None)
            else:
                self._parse_adv(section)
        for sec in self.sections:
            for entry in sec.entries:
                if entry.key in self.by_key:
                    raise CatError('Referencia de entrada duplicada: '+entry.key)
                self.entries.append(entry)
                self.by_key[entry.key]=entry
        if not self.entries:
            raise CatError('Nenhum texto reconhecido no arquivo CAT.')

    def _read_text(self, section:Section, rel:int, ptr_pos:int, label:str, ordinal:int):
        b=self.data
        base=section.start
        start=base+rel
        if start < base or start >= base+section.used_length:
            raise CatError(f'Ponteiro invalido na secao {section.number} ({label}).')
        end=b.find(b'\x00', start, base+section.used_length)
        if end<0:
            raise CatError(f'String sem terminador NUL na secao {section.number} ({label}).')
        text_bytes=b[start:end]
        try:
            raw_text=text_bytes.decode('utf-8')
        except UnicodeDecodeError:
            raise CatError(f'UTF-8 invalido na secao {section.number} ({label}).')
        key=f'{section.number:02d}:{ordinal:05d}'
        name=(SEC_NAMES_ADV[section.number] if self.kind=='ADV' else f'TEXT - Grupo {section.number+1:02d}')
        en=Entry(section.number,ordinal,key,label,clean_display(raw_text),raw_text,start,end,ptr_pos,rel,name)
        section.entries.append(en)

    def _parse_text(self, sec, known_count=None):
        b=self.data
        if known_count is None:
            minptr=sec.used_length
            count=0
            # A primeira string pode ter sido redirecionada. Encontrar o fim
            # da tabela tanto por min(offset) quanto pelo primeiro registro
            # estruturalmente invalido, com verificacao do inicio do texto.
            while count*12 < minptr:
                p=sec.start+count*12
                if p+12>sec.start+sec.used_length:
                    raise CatError(f'Grupo TEXT {sec.number}: tabela de referencias truncada.')
                uid, rel=struct.unpack_from('<QI',b,p)
                if rel<12 or rel>=sec.used_length or rel<count*12+12:
                    if count>0:
                        # Proxima entrada falsa: primeira string nao aponta
                        # mais para o comeco do pool; verificar o texto nesse ponto.
                        # V19: o pool pode começar por uma string EN longa (>256 bytes),
                        # mesmo quando os ponteiros foram redirecionados para PT.
                        # Ampliar leitura de uma única string, sem extrapolar seção.
                        probe=b.find(b'\x00',p,min(sec.start+sec.used_length,p+4096))
                        if probe>=p and probe>p:
                            try:
                                snippet=b[p:probe].decode('utf-8')
                                if all(c.isprintable() or c in '\n\t' for c in snippet):
                                    break
                            except UnicodeDecodeError:pass
                    raise CatError(f'Grupo TEXT {sec.number}: tabela de referencias ou primeiro texto ambíguo. Abra o original como base.')
                minptr=min(minptr,rel)
                count+=1
                if count>40000:
                    raise CatError('Numero excessivo de registros TEXT.')
            if count==0:
                raise CatError('Grupo TEXT sem registros.')
            if minptr!=count*12 and count*12>minptr:
                raise CatError(f'Grupo TEXT {sec.number}: fronteira de indice invalida.')
        else:
            count=int(known_count)
            if not 0<count<40000 or sec.start+count*12>sec.end:
                raise CatError('Contagem de campos fornecida invalida.')
        for i in range(count):
            p=sec.start+12*i
            uid, rel=struct.unpack_from('<QI',b,p)
            if rel<count*12 or rel>=sec.used_length:
                raise CatError(f'Grupo TEXT {sec.number} registro {i}: ponteiro fora da zona de textos.')
            label=f'ID {uid:016X}'
            self._read_text(sec,rel,p+8,label,i)

    def _parse_adv(self, sec):
        b=self.data
        candidates=list(ADV_ID.finditer(b,sec.start,sec.start+sec.used_length))
        if not candidates:
            raise CatError(f'Grupo ADV {sec.number} sem IDs reconheciveis.')
        for i,m in enumerate(candidates):
            p=m.start()-4
            rel=_u32(b,p)
            if rel <= m.end()-sec.start or rel>=sec.used_length:
                raise CatError(f'Grupo ADV {sec.number}: ponteiro invalido para {m.group().decode()}')
            self._read_text(sec,rel,p,m.group()[:-1].decode('ascii'),i)

    def counts(self):
        return [len(s.entries) for s in self.sections]

    def associate_japanese(self, source):
        if isinstance(source, CatCatalog):
            jp=source
        else:
            jp=CatCatalog(source, self.kind)
        n=0
        for entry in self.entries:
            peer=jp.by_key.get(entry.key)
            if peer and (self.kind=='TEXT' or peer.label==entry.label):
                entry.japanese=peer.visible
                n+=1
        return n

    def import_translation_cat(self, source):
        """Importa um CAT de PT existente, indexado pelas entradas do original.

        Nao usa os offsets do arquivo PT como sendo os do original.
        """
        b=Path(source).read_bytes()
        # Um CAT PT reorganizado pode ter o ultimo ponteiro de secao desatualizado;
        # esse formato nao deve ser regravado diretamente. Tentar recuperar para
        # importacao com o mesmo numero de entradas do original.
        try:
            other=CatCatalog(b, self.kind, expected_count=self.counts() if self.kind=='TEXT' else None)
        except CatError as err:
            if self.kind!='TEXT': raise
            other=self._parse_external_text_nonstandard(b,err)
        self.last_import_warnings=getattr(other,'warnings',[])
        imported=0
        for e in self.entries:
            old=other.by_key.get(e.key)
            if old is not None and (self.kind=='TEXT' or old.label==e.label):
                value=old.visible
                if value!=e.visible:
                    e.translation=value;e.edited=True;imported+=1
        return imported

    def _parse_external_text_nonstandard(self,b,original_error):
        """Importa somente referencias validadas de CAT TEXT antigo expandido.

        Algumas versoes legadas deixaram um ultimo offset de secao desatualizado;
        se qualquer referencia nao e segura, a entrada e ignorada e informada.
        O arquivo traduzido nunca e regravado diretamente.
        """
        base=0x40;n=47;starttab=0x54
        if len(b)<0x200 or _u32(b,0)!=1 or _u32(b,0x0c)!=base or _u32(b,0x44)!=n:
            raise original_error
        st=[base+_u32(b,starttab+4*i) for i in range(n)]
        if st[:46]!=sorted(st[:46]):raise original_error
        ref=self.sections[46]
        uid_samples=[struct.unpack_from('<Q',self.data,ref.start+12*j)[0] for j in range(min(12,len(ref.entries)))]
        chosen=None
        for pos in range(st[45]+64,len(b)-len(ref.entries)*12,64):
            if all(struct.unpack_from('<Q',b,pos+12*j)[0]==uid_samples[j] for j in range(len(uid_samples))):
                chosen=pos;break
        if chosen is None:
            raise CatError('Nao foi possivel identificar a ultima secao do CAT expandido.')
        st[46]=chosen
        other=object.__new__(CatCatalog)
        other.path='<importacao parcial CAT expandido>';other.data=b;other.kind='TEXT'
        other.sections=[];other.entries=[];other.by_key={};other.warnings=[]
        other.base=base;other.n_sections=n;other.align=64;other.fingerprint=sha256(b)
        for sec in self.sections:
            i=sec.number;start=st[i];end=st[i+1] if i+1<n else len(b)
            if start<0x200 or end>len(b) or start>=end:
                other.warnings.append(f'Grupo {i+1}: limites invalidos');continue
            for refentry in sec.entries:
                off=start+12*refentry.ordinal
                if off+12>end:
                    other.warnings.append(f'Grupo {i+1} / ID {refentry.ordinal}: indice truncado');continue
                uid,ptr=struct.unpack_from('<QI',b,off)
                if f'ID {uid:016X}'!=refentry.label:
                    other.warnings.append(f'Grupo {i+1} / ID {refentry.ordinal}: ID divergente');continue
                abs_ptr=start+ptr
                if ptr<len(sec.entries)*12 or abs_ptr>=len(b):
                    other.warnings.append(f'Grupo {i+1} / ID {refentry.ordinal}: ponteiro invalido');continue
                # Um patch legado redireciona registros do grupo 46 para uma
                # zona de strings que fica fisicamente depois do grupo 47.
                # E uma importacao so de leitura. Confirmar que o endereco
                # nao esta dentro da tabela de referencias do grupo 47.
                if abs_ptr>=end:
                    if not (i==45 and abs_ptr>=st[46]+len(self.sections[46].entries)*12):
                        other.warnings.append(f'Grupo {i+1} / ID {refentry.ordinal}: ponteiro atravessa dados estruturais');continue
                nul=b.find(b'\x00',abs_ptr,end if abs_ptr<end else len(b))
                if nul<0:
                    other.warnings.append(f'Grupo {i+1} / ID {refentry.ordinal}: sem terminador NUL');continue
                try:val=b[abs_ptr:nul].decode('utf-8').rstrip(' ')
                except UnicodeDecodeError:
                    other.warnings.append(f'Grupo {i+1} / ID {refentry.ordinal}: UTF8 invalido');continue
                e=Entry(i,refentry.ordinal,refentry.key,refentry.label,val,val,abs_ptr,nul,off+8,ptr,refentry.section_name)
                other.entries.append(e);other.by_key[e.key]=e
        return other

    def report(self, include_unchanged=False):
        result=[]
        for e in self.entries:
            if not include_unchanged and not e.changed: continue
            val=e.effective_translation
            issues=validate_translation(e.visible,val)
            result.append({'key':e.key,'id':e.label,'section':e.section_name,
                           'original_bytes':e.capacity,'translated_bytes':len(val.encode('utf-8')),
                           'expands':len(val.encode('utf-8'))>e.capacity,'issues':issues,
                           'original':e.visible,'translated':val})
        return result

    def create(self, strict_controls=True):
        """Reconstroi CAT, sem instalacao/alteracao dos originais.
        Se caber, substitui em lugar e preenche com espacos.
        Se nao couber, adiciona texto ao fim da mesma secao e redireciona ponteiro.
        Reescreve tabela de offsets/tamanhos e valida novas referencias.
        """
        errors=[]
        for e in self.entries:
            if not e.changed: continue
            errors += [f'{e.key} {e.label}: {msg}' for msg in validate_translation(e.visible,e.translation,strict_controls)]
        if errors:
            raise CatError('Ha alteracoes invalidas:\n'+'\n'.join(errors[:15])+(f'\n... e mais {len(errors)-15}.' if len(errors)>15 else ''))
        changed=[e for e in self.entries if e.changed]
        if not changed: return self.data, {'alterados':0,'expandidos':0,'bytes_antes':len(self.data),'bytes_depois':len(self.data)}
        compiled=[];new_lengths=[];expansions=0
        for sec in self.sections:
            part=bytearray(self.data[sec.start:sec.start+sec.used_length])
            for e in sec.entries:
                if not e.changed:continue
                payload=e.translation.encode('utf-8')
                prev_len=e.capacity
                local=e.text_start-sec.start
                pointer_local=e.pointer_pos-sec.start
                if len(payload)<=prev_len:
                    part[local:local+prev_len]=payload+b' '*(prev_len-len(payload))
                else:
                    newptr=len(part)
                    part.extend(payload+b'\x00')
                    _pack_u32(part,pointer_local,newptr)
                    expansions+=1
            used=len(part) if any(e.changed for e in sec.entries) else sec.used_length
            pad=(-len(part))%self.align
            part.extend(b'\x00'*pad)
            compiled.append(bytes(part));new_lengths.append(used)
        newheader=bytearray(self.prefix)
        # Relative to CAT header base, not to start of own section
        pos=len(self.prefix)
        for i,(sec,part,used) in enumerate(zip(self.sections,compiled,new_lengths)):
            _pack_u32(newheader,self.table_start+i*4,pos-self.base)
            _pack_u32(newheader,self.size_table_start+i*4,used)
            pos+=len(part)
        _pack_u32(newheader,0x10,pos-self.base)
        result=bytes(newheader)+b''.join(compiled)
        # Reanalise de ida e volta: todas as entradas e IDs devem persistir.
        verified=CatCatalog(result,self.kind,expected_count=self.counts() if self.kind=='TEXT' else None)
        if len(verified.entries)!=len(self.entries):
            raise CatError('Falha na verificacao: numero de campos mudou. Nenhum arquivo sera gravado.')
        for old in self.entries:
            new=verified.by_key.get(old.key)
            if not new or new.label!=old.label:
                raise CatError('Falha na verificacao: ID ou ordem alterado: '+old.key)
            # In-place preserva padding; comparar texto ja sem espacos extra.
            if new.visible != old.effective_translation:
                raise CatError('Falha na verificacao: texto nao coincide apos remontagem: '+old.key)
        return result, {'alterados':len(changed),'expandidos':expansions,
                        'bytes_antes':len(self.data),'bytes_depois':len(result),
                        'sha256_original':self.fingerprint,'sha256_novo':sha256(result),
                        'secoes':self.n_sections,'registros':len(self.entries)}


def project_save(catalog:CatCatalog,path):
    values={e.key:e.translation for e in catalog.entries if e.changed}
    payload={'format':'Senran Editor Projeto V1','type':catalog.kind,
             'sha256_original':catalog.fingerprint,'count':len(catalog.entries),
             'translations':values}
    Path(path).write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    return len(values)


def project_load(catalog:CatCatalog,path):
    blob=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if blob.get('format')!='Senran Editor Projeto V1' or blob.get('type')!=catalog.kind:
        raise CatError('Projeto com formato ou tipo de CAT incompativel.')
    if blob.get('sha256_original')!=catalog.fingerprint:
        raise CatError('O projeto foi feito sobre outro arquivo base. Abra o CAT original correto primeiro.')
    updated=0
    for key,t in blob.get('translations',{}).items():
        if key not in catalog.by_key:raise CatError('ID nao existe no CAT atual: '+key)
        e=catalog.by_key[key]
        errors=validate_translation(e.visible,t)
        if errors:raise CatError('Projeto invalido '+key+': '+'; '.join(errors))
        e.translation=t;e.edited=(t!=e.visible)
        updated+=1
    return updated


def csv_export(catalog:CatCatalog,path):
    with open(path,'w',encoding='utf-8-sig',newline='') as fh:
        out=csv.writer(fh,delimiter=';',quoting=csv.QUOTE_MINIMAL)
        out.writerow(['CHAVE','GRUPO','ID','ORIGINAL_EN','ORIGINAL_JP','TRADUCAO_PTBR','BYTES_ORIGINAL','STATUS'])
        for e in catalog.entries:
            out.writerow([e.key,e.section_name,e.label,e.visible,e.japanese,
                          e.effective_translation if e.edited else '',e.capacity,e.status])


def csv_import(catalog:CatCatalog,path):
    changed=0;ignored=0;bad=[]
    with open(path,'r',encoding='utf-8-sig',newline='') as fh:
        reader=csv.DictReader(fh,delimiter=';')
        if not {'CHAVE','TRADUCAO_PTBR'} <= set(reader.fieldnames or ()):
            raise CatError('CSV precisa das colunas CHAVE e TRADUCAO_PTBR, separadas por ponto e virgula.')
        prepared=[]
        for rowno,row in enumerate(reader,2):
            key=row.get('CHAVE','').strip()
            if not key or key not in catalog.by_key:
                bad.append(f'linha {rowno}: chave nao existe ({key})');continue
            t=row.get('TRADUCAO_PTBR','')
            if t is None or not t.strip():
                ignored+=1;continue
            e=catalog.by_key[key]
            errs=validate_translation(e.visible,t)
            if errs:bad.append(f'linha {rowno} ({e.label}): '+'; '.join(errs));continue
            prepared.append((e,t))
    if bad:
        raise CatError(f'Importacao cancelada para evitar entradas invalidas ({len(bad)}):\n'+'\n'.join(bad[:12]))
    for e,t in prepared:
        e.translation=t;e.edited=(t!=e.visible);changed+=1
    return changed,ignored


def write_atomic(path,raw):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    try:
        with tmp.open('wb') as fh:
            fh.write(raw);fh.flush();os.fsync(fh.fileno())
        os.replace(tmp,path)
    finally:
        if tmp.exists():tmp.unlink()
