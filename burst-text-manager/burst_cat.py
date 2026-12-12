"""Motor CAT do Burst Re:Newal, separado do motor Estival.

Não edita CATs in situ. Reconstroi seções somente a partir de um original
validado, preservando cabeçalhos, IDs, metadados e campos de voz.
"""
from __future__ import annotations
import hashlib
import struct
import re
from pathlib import Path

from mapear_burst import parse, COMMAND

FAMILIES = {'ADV': 5, 'EN': 10, 'SUB': 26}
ALIGN = {'ADV': 16, 'EN': 64, 'SUB': 64}

class BurstError(ValueError):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_commands(original: str, translated: str):
    problems = []
    if '\x00' in translated:
        problems.append('Caractere NUL proibido')
    if COMMAND.findall(original) != COMMAND.findall(translated):
        problems.append('Sequência de comandos/marcadores diferente do CAT de trabalho')
    try:
        translated.encode('utf-8', 'strict')
    except UnicodeEncodeError:
        problems.append('Texto não codificável em UTF-8')
    return problems


def check_source(path: str, family: str, expected_sha: str = ''):
    if family not in FAMILIES:
        raise BurstError('Perfil desconhecido')
    p = Path(path)
    binary = p.read_bytes()
    digest = sha256(binary)
    if expected_sha and digest.lower() != expected_sha.lower():
        raise BurstError('SHA-256 do CAT original diferente do mapeamento V1. '
                         'Escolha o mesmo CAT inglês usado na extração; não force '
                         'a saída em um arquivo desconhecido.')
    parsed = parse(p, family, 'EN')
    if parsed['records'] not in {'ADV': (4381,), 'EN': (8381,8382), 'SUB': (9702,)}[family]:
        raise BurstError('Número de registros diferente do perfil Burst conhecido')
    return binary, parsed


def rebuild(original: bytes, parsed: dict, translations: dict):
    """Retorna (CAT, relatório); recusa comandos perdidos e chaves desconhecidas.

    Textos sem alterações são mantidos na íntegra. Se uma seção foi editada,
    seu pool de UTF-8 é reconstruído e os ponteiros são atualizados. A tabela
    de entradas, as vozes, os IDs e os metadados são mantidos byte a byte.
    """
    family = parsed['family']
    if family not in FAMILIES:
        raise BurstError('Família não suportada')
    if sha256(original) != parsed['sha256']:
        raise BurstError('Bytes da fonte diferentes do parser; operação cancelada')
    entries = parsed['entries']
    index = {r['key']: r for r in entries}
    if len(index) != len(entries):
        raise BurstError('Chaves duplicadas')
    unexpected = set(translations) - set(index)
    if unexpected:
        raise BurstError(f'Chaves inexistentes no CAT: {list(sorted(unexpected))[:3]}')
    changes = {}
    for k, v in translations.items():
        if not isinstance(v, str):
            raise BurstError('Valor de PT não textual: '+k)
        if not v or v == index[k]['text']:
            continue
        problems = check_commands(index[k]['text'], v)
        if problems:
            raise BurstError(f'{k}: {"; ".join(problems)}')
        changes[k] = v
    if not changes:
        return original, {'family':family,'alterados':0,'grupos_reconstruidos':0,
                          'bytes_antes':len(original),'bytes_depois':len(original),
                          'sha256_antes':sha256(original),'sha256_depois':sha256(original)}
    base = parsed['base']
    groups = parsed['groups']
    n = len(groups)
    if n != FAMILIES[family]:
        raise BurstError('Contagem de seções inesperada')
    head_end = groups[0]['offset']
    output = bytearray(original[:head_end])
    by_section = [[] for _ in groups]
    for r in entries:
        by_section[r['section']].append(r)
    rebuilt = 0
    for i, grp in enumerate(groups):
        if i:
            # Alinhamento observado nos arquivos oficiais: ADV=16, EN/SUB=64.
            output.extend(b'\0' * (-len(output) % ALIGN[family]))
        new_start = len(output)
        if new_start % ALIGN[family]:
            raise BurstError('Desalinhamento de seção')
        old_start = grp['offset']
        old_length = grp['used_bytes']
        section_entries = by_section[i]
        group_changed = any(e['key'] in changes for e in section_entries)
        if not group_changed:
            data = original[old_start:old_start+old_length]
        else:
            rebuilt += 1
            if family == 'ADV':
                table_end = 8 + 8*len(grp['blocks']) + 48*len(section_entries)
            else:
                table_end = 12*len(section_entries)
            if any(e['text_offset'] < old_start + table_end for e in section_entries):
                raise BurstError('Ponteiro inesperado antes do fim do diretório')
            data = bytearray(original[old_start:old_start+table_end])
            pool = bytearray()
            pointer_cache = {}
            for r in section_entries:
                raw = changes.get(r['key'], r['text']).encode('utf-8')
                alias = (r['text_relative_offset'], raw)
                if alias not in pointer_cache:
                    pointer_cache[alias] = len(data) + len(pool)
                    pool.extend(raw)
                    pool.append(0)
                rel = pointer_cache[alias]
                if rel > 0xffffffff:
                    raise BurstError('Overflow de ponteiro de 32 bits')
                struct.pack_into('<I', data, r['pointer_offset']-old_start, rel)
            data.extend(pool)
        if len(data)>0xffffffff or new_start-base>0xffffffff:
            raise BurstError('CAT excederia limites do formato')
        output.extend(data)
        struct.pack_into('<I', output, base+20+i*4, new_start-base)
        struct.pack_into('<I', output, base+20+n*4+i*4, len(data))
    output.extend(b'\0' * (-len(output) % ALIGN[family]))
    if len(output)-base>0xffffffff:
        raise BurstError('Arquivo excederia 4 GiB')
    struct.pack_into('<I',output,16,len(output)-base)
    result=bytes(output)
    return result, {'family':family,'alterados':len(changes),
                    'grupos_reconstruidos':rebuilt,'bytes_antes':len(original),
                    'bytes_depois':len(result), 'sha256_antes':sha256(original),
                    'sha256_depois':sha256(result)}


def verify_generated(path: str, family: str, original_parsed: dict, translations: dict):
    """Reabre um CAT gerado e compara todos os registros (não apenas os editados)."""
    generated = parse(Path(path), family, 'PT_TESTE')
    if len(generated['entries']) != len(original_parsed['entries']):
        raise BurstError('Quantidade de registros mudou')
    for old,new in zip(original_parsed['entries'],generated['entries']):
        if old['key'] != new['key'] or old['id'] != new['id']:
            raise BurstError('IDs alterados em '+old['key'])
        expected = translations.get(old['key']) or old['text']
        if new['text'] != expected:
            raise BurstError('Texto mudou incorretamente: '+old['key'])
        if family=='ADV':
            if old['metadata_u32']!=new['metadata_u32']:
                raise BurstError('Metadados ADV alterados: '+old['key'])
            if old['voice_field_raw_hex']!=new['voice_field_raw_hex']:
                raise BurstError('Campo de voz ADV alterado: '+old['key'])
    return {'registros_conferidos':len(generated['entries']),
            'grupos_conferidos':len(generated['groups']),
            'sha256_gerado':generated['sha256'], 'resultado':'VALIDADO ESTRUTURALMENTE; JOGO NÃO TESTADO'}
