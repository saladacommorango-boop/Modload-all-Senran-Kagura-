#!/usr/bin/env python3
"""Mapeamento somente leitura de CATs Burst fornecidos. Python 3.9+."""
import argparse
import collections
import hashlib
import json
import re
import struct
from pathlib import Path

JP = re.compile(r'[\u3040-\u30ff\u3400-\u9fff]')
COMMAND = re.compile(r'<[^<>]*>|\[[▽◇]\]')
ADV_ID = re.compile(r'[a-z]{2}\d{2}_(?:nv|dm|tk)_\d{5}')
EN_LABELS = [
    'Menus e instruções gerais (misto)', 'Rótulos curtos e interface (misto)',
    'Nomes, sistema, itens e outros textos (misto)', 'Notas de atualização e outros textos',
    'Nomes de missões', 'Descrições de missões e outros textos',
    'Descrições de biblioteca/músicas (misto)', 'Somente marcador de não exibir neste arquivo',
    'Títulos do glossário/biblioteca', 'Conteúdo do glossário/biblioteca']
ADV_LABELS = ['Hanzō — hz (inferido do prefixo/conteúdo)',
              'Hebijo — hb (inferido do prefixo/conteúdo)',
              'Yumi — ym (inferido do prefixo/conteúdo)',
              'Miyabi — my (inferido do prefixo/conteúdo)',
              'Conversas at (contexto exato a confirmar)']

def sha(data):
    return hashlib.sha256(data).hexdigest()

def u32(b, p):
    return struct.unpack_from('<I', b, p)[0]

def classify(text):
    if not text.strip(): return 'vazio'
    if text.strip() == '【表示禁止】': return 'marcador_nao_exibir'
    if text.strip() == '*': return 'asterisco_placeholder_candidato'
    if text.strip() == 'バッファ': return 'buffer_reservado_candidato'
    visible = COMMAND.sub('', text).strip()
    if not visible: return 'somente_comandos'
    if visible in ('-', '－', '―', '---'): return 'traco_placeholder_candidato'
    if re.search(r'[A-Za-z0-9\u3040-\u30ff\u3400-\u9fff]', visible) is None:
        return 'pontuacao_ou_simbolo'
    return 'texto_candidato'

def parse(path, family, language):
    b = path.read_bytes()
    assert u32(b, 0) == u32(b, 4) == 1, 'Assinatura inesperada'
    base = u32(b, 12)
    assert base == (32 if family == 'ADV' else 64)
    assert u32(b, 16) == len(b) - base
    n = u32(b, base + 4)
    assert n == {'ADV': 5, 'EN': 10, 'SUB': 26}[family]
    starts = [base + u32(b, base+20+4*i) for i in range(n)]
    sizes = [u32(b, base+20+4*n+4*i) for i in range(n)]
    assert starts == sorted(set(starts))
    assert starts[0] >= base+20+8*n
    out = {'file': path.name, 'family': family, 'language': language,
           'size_bytes': len(b), 'sha256': sha(b), 'base': base,
           'groups': [], 'entries': []}
    for g, (s, length) in enumerate(zip(starts, sizes)):
        assert s + length <= (starts[g+1] if g+1<n else len(b))
        entries = []
        blocks = []
        if family == 'ADV':
            total, nb = struct.unpack_from('<II', b, s)
            table_end = s + 8 + nb*8
            ordinal = 0
            for k in range(nb):
                count, rel = struct.unpack_from('<II', b, s+8+k*8)
                assert s+rel == table_end, 'Blocos ADV não contíguos'
                block_entries = []
                for j in range(count):
                    p = s+rel+j*48
                    rid = b[p+16:p+32].split(b'\0')[0].decode('ascii')
                    assert ADV_ID.fullmatch(rid), rid
                    r = {'section': g, 'ordinal': ordinal, 'id': rid,
                         'key': f'ADV:{g:02d}:{rid}', 'block_index': k,
                         'block': rid.split('_')[0], 'type': rid.split('_')[1],
                         'record_offset': p, 'pointer_offset': p+12,
                         'metadata_u32': list(struct.unpack_from('<3I', b, p)),
                         'voice_field_raw_hex': b[p+32:p+48].hex(),
                         'voice_field': b[p+32:p+48].replace(b'\0',b'').decode('ascii').strip()}
                    block_entries.append(r)
                    ordinal += 1
                assert len({r['block'] for r in block_entries}) == 1
                blocks.append({'block': block_entries[0]['block'], 'index': k,
                               'records': count, 'record_offset': s+rel})
                entries.extend(block_entries)
                table_end = s+rel+count*48
            assert len(entries) == total
        else:
            rel = u32(b, s+8)
            assert rel % 12 == 0
            total = rel//12
            table_end = s+rel
            for j in range(total):
                p = s+j*12
                uid = struct.unpack_from('<Q', b, p)[0]
                low, high = struct.unpack_from('<II', b, p)
                entries.append({'section': g, 'ordinal': j,
                                'id': f'{uid:016X}', 'id_low_u32': low,
                                'id_high_u32': high, 'key': f'{family}:{g:02d}:{uid:016X}',
                                'record_offset': p, 'pointer_offset': p+8})
        assert len({r['key'] for r in entries}) == len(entries)
        spans = []
        for r in entries:
            rel = u32(b, r['pointer_offset'])
            start = s+rel
            assert table_end <= start < s+length
            end = b.index(0, start, s+length)
            text = b[start:end].decode('utf-8', errors='strict')
            r.update(text_relative_offset=rel, text_offset=start, nul_offset=end,
                     bytes_utf8=end-start, text=text, chars=len(text),
                     lines=text.count('\n')+1, category=classify(text),
                     contains_japanese=bool(JP.search(text)), commands=COMMAND.findall(text),
                     translation_pt='', status='nao_traduzido', active_in_game='nao_verificado')
            spans.append((start,end+1))
        # Toda região de texto não referenciada deve conter apenas padding NUL.
        cursor = table_end
        gaps = []
        for a,z in sorted(set(spans)):
            if a > cursor and any(b[cursor:a]): gaps.append([cursor,a])
            cursor = max(cursor,z)
        if cursor < s+length and any(b[cursor:s+length]): gaps.append([cursor,s+length])
        assert not gaps, f'Texto/dados não referenciados: {gaps}'
        label = ADV_LABELS[g] if family=='ADV' else EN_LABELS[g] if family=='EN' else 'Falas por grupo; personagem e uso a confirmar'
        out['groups'].append({'section':g, 'label':label, 'offset':s,
                              'used_bytes':length, 'records':len(entries), 'blocks':blocks,
                              'categories':dict(collections.Counter(r['category'] for r in entries)),
                              'text_pool_fully_accounted':True})
        out['entries'].extend(entries)
    out['records'] = len(out['entries'])
    out['categories'] = dict(collections.Counter(r['category'] for r in out['entries']))
    out['japanese_records'] = sum(r['contains_japanese'] for r in out['entries'])
    assert sha(path.read_bytes()) == out['sha256'], 'Origem mudou durante leitura'
    return out

def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def run(args):
    dest = Path(args.output); dest.mkdir(parents=True, exist_ok=True)
    catalogs = [parse(Path(args.adv_en),'ADV','EN'), parse(Path(args.adv_jp),'ADV','JP'),
                parse(Path(args.en),'EN','EN_misto_residuos_JP'), parse(Path(args.sub),'SUB','EN')]
    en, jp, ui, sub = catalogs
    ui_jp = parse(Path(args.ui_jp),'EN','JP') if args.ui_jp else None
    sub_jp = parse(Path(args.sub_jp),'SUB','JP') if args.sub_jp else None
    catalogs += [c for c in (ui_jp, sub_jp) if c]
    other_pairs = {}
    for original, reference in ((ui, ui_jp), (sub, sub_jp)):
        if not reference: continue
        ji = {r['key']:r for r in reference['entries']}
        assert set(ji) == {r['key'] for r in original['entries']}
        other_pairs[original['family']] = [
            {'key':r['key'], 'id':r['id'], 'section':r['section'],
             'en':r['text'], 'jp':ji[r['key']]['text'], 'pt':'',
             'status':'nao_traduzido', 'en_category':r['category'],
             'jp_category':ji[r['key']]['category'],
             'en_offset':r['text_offset'], 'jp_offset':ji[r['key']]['text_offset'],
             'same_command_sequence':r['commands']==ji[r['key']]['commands']}
            for r in original['entries']]
        dump(dest/(original['family']+'_JP_EN_PT.json'),other_pairs[original['family']])
    jp_index = {r['key']:r for r in jp['entries']}
    assert set(jp_index) == {r['key'] for r in en['entries']}
    pairs = []
    for r in en['entries']:
        j = jp_index[r['key']]
        pairs.append({'key':r['key'], 'id':r['id'], 'section':r['section'], 'block':r['block'],
                      'en':r['text'], 'jp':j['text'], 'pt':'', 'status':'nao_traduzido',
                      'en_offset':r['text_offset'], 'jp_offset':j['text_offset'],
                      'same_record_metadata': r['metadata_u32']==j['metadata_u32'],
                      'same_voice_field':r['voice_field_raw_hex']==j['voice_field_raw_hex'],
                      'same_command_sequence':r['commands']==j['commands']})
    for cat in catalogs:
        dump(dest/(cat['family']+'_'+cat['language']+'_mapa.json'), cat)
    dump(dest/'ADV_JP_EN_PT.json', pairs)
    summary = {'version':'V1', 'date':'2026-11-09', 'scope':'CATs fornecidos; não inventário completo do jogo',
               'files':[{k:v for k,v in c.items() if k!='entries'} for c in catalogs],
               'adv_pairs':len(pairs), 'adv_blocks':sum(len(g['blocks']) for g in en['groups']),
               'same_record_metadata':sum(p['same_record_metadata'] for p in pairs),
               'same_voice_field':sum(p['same_voice_field'] for p in pairs),
               'same_command_sequence':sum(p['same_command_sequence'] for p in pairs),
               'english_slots':en['records']+ui['records']+sub['records'], 'translated_slots':0,
               'sub_estival_mentions':sum('estival versus' in r['text'].lower() for r in sub['entries']),
               'reinsertion_validated':False, 'game_tested':False,
               'total_structural_pairs':len(pairs)+sum(len(v) for v in other_pairs.values()),
               'missing_references':([] if ui_jp else ['JP de EN.cat'])+([] if sub_jp else ['JP de Sub.cat']),
               'warnings':['Sub.cat: uso no Burst não confirmado; contém referências ao Estival.',
                           'EN.cat tem marcadores não exibir e resíduos japoneses: não contar tudo como alvo ativo.',
                           'IDs, vozes e comandos preservados no mapa; PT vazio.',
                           'Rótulos semânticos dos grupos são inferências, não nomes no cabeçalho.']}
    dump(dest/'RESUMO.json', summary)
    dump(dest/'ADV_DIFERENCAS_JP_EN.json', [p for p in pairs if not all(p[k] for k in ('same_record_metadata','same_voice_field','same_command_sequence'))])
    readable = dest/'textos'; readable.mkdir(exist_ok=True)
    for block in sorted({p['block'] for p in pairs}):
        rows=[p for p in pairs if p['block']==block]
        (readable/(block.upper()+'_JP_EN_PT.txt')).write_text('\n\n'.join(
            f"ID: {r['key']}\nJP:\n{r['jp']}\nEN:\n{r['en']}\nPT: [PENDENTE]" for r in rows)+'\n',encoding='utf-8')
    for cat in (ui,sub):
        paired_index = {r['key']:r for r in other_pairs.get(cat['family'],[])}
        for g in cat['groups']:
            rows=[r for r in cat['entries'] if r['section']==g['section']]
            (readable/(cat['family']+f"_GRUPO_{g['section']:02d}.txt")).write_text('\n\n'.join(
                f"ID: {r['key']} | categoria EN: {r['category']}\nJP:\n{paired_index.get(r['key'],{}).get('jp','[REFERENCIA NAO FORNECIDA]')}\nEN:\n{r['text']}\nPT: [PENDENTE]" for r in rows)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k!='files'},ensure_ascii=False,indent=2))
    for c in catalogs: print(c['file'],c['records'],c['categories'])

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('adv-en','adv-jp','en','sub','output'): p.add_argument('--'+name,required=True)
    p.add_argument('--ui-jp'); p.add_argument('--sub-jp')
    run(p.parse_args())
