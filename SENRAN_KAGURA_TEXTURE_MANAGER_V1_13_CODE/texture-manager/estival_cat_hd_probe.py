#!/usr/bin/env python3
"""Investigador de CAT Senran (read-only): nunca extrai ou copia texturas.

Implementacao independente baseada no formato documentado de Estival e na
especificacao DDS da Microsoft. Nao utiliza codigo de editores de terceiros.
"""
from __future__ import annotations
import argparse, hashlib, json, mmap, struct
from dataclasses import dataclass
from pathlib import Path

class FormatError(Exception): pass

def u32(b,o): return struct.unpack_from('<I',b,o)[0]
def s256(b): return hashlib.sha256(b).hexdigest()

@dataclass(frozen=True)
class Member:
    name:str
    start:int
    end:int
    ordinal:int

@dataclass(frozen=True)
class Index:
    names_length:int
    table_at:int
    table_length:int
    data_at:int
    end_relative:int
    offsets:tuple[int,...]
    members:tuple[Member,...]

# Blocos 2D comuns. Validacao deliberadamente conservadora.
DXGI={71:('BC1',8),72:('BC1_sRGB',8),74:('BC2',16),75:('BC2_sRGB',16),
      77:('BC3',16),78:('BC3_sRGB',16),80:('BC4',8),81:('BC4_SNORM',8),
      83:('BC5',16),84:('BC5_SNORM',16),95:('BC6H',16),96:('BC6H_SF16',16),
      98:('BC7',16),99:('BC7_sRGB',16)}
LEGACY={b'DXT1':('DXT1',8),b'DXT3':('DXT3',16),b'DXT5':('DXT5',16),
        b'ATI1':('BC4',8),b'ATI2':('BC5',16),b'BC4U':('BC4',8),b'BC5U':('BC5',16)}

def dds_info(b,off=0):
    if off<0 or off+128>len(b) or b[off:off+4]!=b'DDS ':return None
    if u32(b,off+4)!=124 or u32(b,off+76)!=32:return None
    height,width=u32(b,off+12),u32(b,off+16)
    mips=u32(b,off+28) or 1
    if not (1<=width<=16384 and 1<=height<=16384 and 1<=mips<=15):return None
    fourcc=bytes(b[off+84:off+88]);header=128
    if fourcc==b'DX10':
        if off+148>len(b):return None
        fmt_code,dim,misc,arrays,misc2=struct.unpack_from('<IIIII',b,off+128)
        if dim!=3 or arrays!=1 or misc & 4:return None
        if fmt_code in DXGI:
            fmt,block=DXGI[fmt_code];pixel=None
        elif fmt_code in (28,29,87,91):
            fmt='RGBA8_DX10_'+str(fmt_code);block=None;pixel=4
        else:return None
        header=148
    elif fourcc in LEGACY:
        fmt,block=LEGACY[fourcc];pixel=None
    elif fourcc==b'\0\0\0\0':
        bits=u32(b,off+88)
        if bits not in (8,16,24,32):return None
        fmt=f'RGB{bits}';pixel=bits//8;block=None
    else:return None
    n=header
    for level in range(mips):
        w=max(1,width>>level);h=max(1,height>>level)
        n+=((w+3)//4)*((h+3)//4)*block if block else w*h*pixel
    if off+n>len(b):return None
    return {'width':width,'height':height,'mips':mips,'format':fmt,'length':n,'header_bytes':header}

def parse_estival(b):
    """Localiza os membros SOMENTE se a tabela estrutural for inequívoca."""
    if len(b)<0x420: raise FormatError('Arquivo pequeno demais')
    if tuple(u32(b,base+12) for base in (0,256,512,768))!=(256,)*4:
        raise FormatError('Não possui quatro subcabeçalhos Estival conhecidos')
    if (u32(b,0),u32(b,4),u32(b,0x104),u32(b,0x304))!=(1,1,1,2):
        raise FormatError('Assinatura de contêiner desconhecida')
    padded,exact=u32(b,0x318),u32(b,0x31c)
    if exact<=0 or exact>8*1024*1024 or padded<exact or 0x400+padded>len(b):
        raise FormatError('Bloco de nomes inválido')
    name_data=bytes(b[0x400:0x400+exact]).rstrip(b'\0')
    entries=name_data.split(b',\r\n')
    if entries and entries[-1]==b'':entries.pop()
    if not 0<len(entries)<=100000:raise FormatError('Lista de nomes inválida')
    try:names=[s.decode('ascii') for s in entries]
    except UnicodeError:raise FormatError('Nomes não ASCII')
    if any(not n or len(n)>255 for n in names):raise FormatError('Nome interno inválido')
    # Alguns CATs usam padding até limites variados. Valide pelo total e contagem.
    start=0x400+exact;end=min(len(b)-12-4*len(names),0x400+padded+1024)
    matches=[]
    for at in range((start+3)&~3,end+1,4):
        if u32(b,at+4)!=len(names):continue
        table_len=u32(b,at);n=len(names)
        if table_len<12+4*n or table_len>12+4*n+4096:continue
        tab_end=at+table_len
        if tab_end>len(b):continue
        offsets=struct.unpack_from(f'<{n}I',b,at+12)
        stop=u32(b,at+8)
        if not all(offsets[i]<offsets[i+1] for i in range(n-1)):continue
        if offsets[0]<0 or stop<=offsets[-1] or tab_end+stop>len(b):continue
        ranges=tuple(Member(name,tab_end+offsets[i],tab_end+(offsets[i+1] if i+1<n else stop),i)
                     for i,name in enumerate(names))
        if not all(x.start<x.end for x in ranges):continue
        matches.append(Index(exact,at,table_len,tab_end,stop,offsets,ranges))
    if len(matches)!=1:raise FormatError(f'Tabela de offsets ambígua ou ausente ({len(matches)} candidatos)')
    return matches[0]

def member_dds(b,m):
    """Não assume DDS no início: registra DDS dentro de subcontêineres sem reinseri-los."""
    matches=[];at=m.start
    while True:
        at=b.find(b'DDS ',at,m.end)
        if at<0:break
        info=dds_info(b,at)
        if info and at+info['length']<=m.end:
            matches.append({'offset_in_member':at-m.start,**info,
                            'sha256':s256(b[at:at+info['length']])})
            at+=info['length']
        else:at+=4
    return matches

def scan_unindexed_dds(b, limit=4096):
    """Inventário somente leitura para CAT sem índice verificado.

    O scanner não atribui posições de membros nem habilita reconstrução.
    """
    result = []
    pos = 0
    total = 0
    while True:
        at = b.find(b'DDS ', pos)
        if at < 0:
            break
        info = dds_info(b, at)
        if info is None:
            pos = at + 4
            continue
        total += 1
        if len(result) < limit:
            result.append({'indice_dds': total - 1, 'offset': at,
                'bytes': info['length'], 'largura': info['width'],
                'altura': info['height'], 'formato': info['format'],
                'mipmaps': info['mips'],
                'sha256_dds': s256(b[at:at + info['length']])})
        pos = at + info['length']
    return result, total


def unrecognized_cat_report(b, reason, limit=128):
    """Relata somente metadados; nunca inclui pixel, DDS, nome interno ou bytes do CAT."""
    entries, count = scan_unindexed_dds(b, limit=limit)
    words = []
    for start in (0, 0x100, 0x200, 0x300):
        if len(b) >= start + 64:
            words.append({'subcabecalho_offset_hex': hex(start),
                'primeiros_16_inteiros_u32': [u32(b, start+i*4) for i in range(16)]})
    offsets = [x['offset'] for x in entries]
    sample = []
    for i, entry in enumerate(entries):
        item = dict(entry)
        if i+1 < len(entries):
            item['espaco_ate_proxima_dds'] = offsets[i+1] - (entry['offset'] + entry['bytes'])
        sample.append(item)
    return {'format': 'CAT não reconhecido para reconstrução',
            'reason': reason,
            'can_repack': False,
            'dds_detectadas_por_assinatura': count,
            'amostra_dds_limite': limit,
            'dds_amostra': sample,
            'cabecalhos_numericos': words,
            'aviso': ('DDS identificadas por assinatura NÃO significam que os offsets '
                      'do CAT sejam seguros para gravação. Exportação HD bloqueada.'),
            'sem_conteudo_grafico': True}


def inspect_one(path):
    path=Path(path).resolve();result={'name':path.name,'bytes':path.stat().st_size}
    with path.open('rb') as fd,mmap.mmap(fd.fileno(),0,access=mmap.ACCESS_READ) as b:
        try:idx=parse_estival(b)
        except FormatError as ex:
            # V38: Playable hierarchy validated by 4+16 local offset tables.
            try:
                from estival_hier_hd import parse_hierarchical
                nested = parse_hierarchical(b)
            except FormatError as nested_error:
                result.update(unrecognized_cat_report(b, f'CAT plano: {ex}; hierárquico: {nested_error}'))
                return result
            layers=nested['leaves']
            result.update({'format':'Estival Playable CAT hierárquico 4+16 (V38)',
                'can_repack':'experimental: índices hierárquicos e DDS confirmados; teste em jogo pendente',
                'sha256_cat':s256(b), 'quantidade_dds':20,
                'grupos':[{'inicio':hex(l['start']), 'fim':hex(l['end']),
                    'tabela':hex(l['table']), 'quantidade':l['n'],
                    'dds':[{'nome':e['name'],'offset':e['offset'],
                        'bytes':e['info']['length'],
                        'largura':e['info']['width'],'altura':e['info']['height'],
                        'formato':e['info']['format'],'mips':e['info']['mips'],
                        'sha256':e['sha256']} for e in l['entries']]}
                    for l in layers], 'sem_conteudo_grafico':True})
            return result
        result.update({'format':'Estival-estrutura-de-indice','table_at':idx.table_at,
                       'table_length':idx.table_length,'data_at':idx.data_at,
                       'end_relative':idx.end_relative,
                       'headers_lengths':{hex(off):u32(b,off) for off in (0x10,0x118,0x210,0x320)},
                       'members':[]})
        from estival_gxt_hd import parse_gxt_member
        for m in idx.members:
            d=member_dds(b,m)
            direct=(len(d)==1 and d[0]['offset_in_member']==0 and
                    m.end-m.start-d[0]['length']<=4096 and
                    all(c==0 for c in b[m.start+d[0]['length']:m.end]))
            gxt=parse_gxt_member(b[m.start:m.end])
            meta={'name':m.name,'number':m.ordinal,
               'offset':m.start,'member_bytes':m.end-m.start,
               'dds':d,'direct_dds_with_zero_padding':direct,
               'sha256':s256(b[m.start:m.end])}
            if gxt:
                meta['gxt_indexado']={'header_size':gxt.header_size,
                    'resource_count':gxt.resource_count,'total_size':gxt.total_size,
                    'size_mode':gxt.size_mode,'offsets':list(gxt.offsets),
                    'dds_editaveis':[e.ordinal for e in gxt.entries if e.editable],
                    'bloqueadas':{str(e.ordinal):e.reason for e in gxt.entries if not e.editable}}
            elif d and not direct:
                # Amostra APENAS de inteiros do possivel cabecalho para diagnosticar.
                # Nenhum trecho da imagem, DDS ou modelo entra no JSON.
                prefix=bytes(b[m.start:min(m.start+64,d[0]['offset_in_member']+m.start)])
                meta['cabecalho_desconhecido_u32']=[u32(prefix,i) for i in range(0,len(prefix)-3,4)]
            result['members'].append(meta)
        result['direct_dds_members']=sum(x['direct_dds_with_zero_padding'] for x in result['members'])
        result['dds_inside_wrappers']=sum(bool(x['dds']) and not x['direct_dds_with_zero_padding'] for x in result['members'])
        result['gxt_indexados']=sum('gxt_indexado' in x for x in result['members'])
        result['can_repack']='experimental: DDS diretas e entradas GXT verificadas; demais bloqueadas'
    return result

def compare(a,b):
    out={'original_name':a['name'],'modified_name':b['name']}
    if not a.get('members') or not b.get('members'):
        out['warning']='Pelo menos um CAT sem índice Estival confirmado';return out
    aa={x['name']:x for x in a['members']};bb={x['name']:x for x in b['members']}
    if len(aa)!=len(a['members']) or len(bb)!=len(b['members']):
        out['warning']='Nomes duplicados: comparação por nome recusada';return out
    changes=[]
    for k in sorted(aa.keys() | bb.keys()):
        x=aa.get(k);y=bb.get(k)
        if x is None or y is None:
            changes.append({'member':k,'type':'recurso adicionado ou ausente'});continue
        if x['sha256']==y['sha256']:continue
        changes.append({'member':k,'type':'alterado','old_bytes':x['member_bytes'],
           'new_bytes':y['member_bytes'], 'old_offset':x['offset'],
           'new_offset':y['offset'], 'old_dds':x['dds'], 'new_dds':y['dds']})
    out['changes']=changes;out['size_difference']=b['bytes']-a['bytes']
    return out

def main():
    parser=argparse.ArgumentParser(description='Investiga CATs sem extrair material do jogo')
    parser.add_argument('--original');parser.add_argument('--modificado')
    parser.add_argument('--saida',default='CAT_HD_DIAGNOSTICO.json')
    args=parser.parse_args()
    if not args.original:
        from tkinter import Tk, filedialog
        root=Tk();root.withdraw()
        args.original=filedialog.askopenfilename(title='CAT original (obrigatório)',filetypes=[('CAT','*.cat')])
        if not args.original: return
        args.modificado=filedialog.askopenfilename(title='CAT modificado (opcional; cancelar para omitir)',filetypes=[('CAT','*.cat')])
        args.saida=filedialog.asksaveasfilename(title='Salvar SOMENTE METADADOS',defaultextension='.json',initialfile='CAT_HD_DIAGNOSTICO.json')
        root.destroy()
        if not args.saida:return
    report={'purpose':'METADADOS APENAS; NAO INCLUI DDS NEM BYTES DE TEXTURA',
            'original':inspect_one(args.original)}
    if args.modificado:
        report['modificado']=inspect_one(args.modificado)
        report['comparacao']=compare(report['original'],report['modificado'])
    Path(args.saida).write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(f'Relatório criado: {args.saida}')

if __name__=='__main__':main()
