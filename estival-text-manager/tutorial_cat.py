# -*- coding: utf-8 -*-
"""Reader/rebuilder for Estival Versus tutorialE/J CAT files.

Validates all 34 title and 42 body pointer entries and retains the full,
non-text prefix. Rewrites only string tables and their size/offset fields.
No modification of source file; no game installation operations.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import re
import struct
from pathlib import Path

TITLES = 34
BODIES = 42
BUTTONS = re.compile(r'[\u2460-\u2473]')


class TutorialError(ValueError):
    pass


def fingerprint(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _u32(blob: bytes, offset: int) -> int:
    if offset + 4 > len(blob):
        raise TutorialError('Arquivo truncado ao ler a tabela do tutorial.')
    return struct.unpack_from('<I', blob, offset)[0]


def _put32(blob: bytearray, offset: int, value: int) -> None:
    if not 0 <= value <= 0xffffffff:
        raise TutorialError('Ponteiro excedeu o tamanho suportado.')
    struct.pack_into('<I', blob, offset, value)


def validate_string(old: str, new: str) -> list[str]:
    problems = []
    if not isinstance(new, str):
        return ['Texto precisa ser uma string.']
    if '\0' in new or '\r' in new:
        problems.append('O tutorial não aceita NUL ou retorno de carro (CR).')
    if any(ord(c) < 32 and c not in '\n\t' for c in new):
        problems.append('O texto contém caracteres de controle não permitidos.')
    if BUTTONS.findall(old) != BUTTONS.findall(new):
        problems.append('Os símbolos numerados dos botões foram alterados ou reordenados.')
    try:
        new.encode('utf-8')
    except UnicodeError:
        problems.append('Texto não é UTF-8 válido.')
    return problems


def _align16(blob: bytes) -> bytes:
    return blob + b'\0' * ((-len(blob)) % 16)


def _parse_section(data: bytes, base: int, expected: int, section_end: int, name: str) -> tuple[list[str], int]:
    if base % 16 or base < 0x50 or base + expected * 4 > section_end:
        raise TutorialError(f'{name}: início ou tamanho da tabela inválido.')
    count = _u32(data, base) // 4
    if count != expected or _u32(data, base) != expected * 4:
        raise TutorialError(f'{name}: esperado {expected} registros, encontrado {count}.')
    pointers = [_u32(data, base + 4*i) for i in range(expected)]
    if any(ptr < expected * 4 or ptr >= section_end-base for ptr in pointers):
        raise TutorialError(f'{name}: ponteiro de texto fora da seção.')
    if any(a >= b for a, b in zip(pointers, pointers[1:])):
        raise TutorialError(f'{name}: ponteiros não estão em ordem.')
    output = []
    ends = []
    for idx, rel in enumerate(pointers):
        start = base + rel
        limit = base + pointers[idx+1] if idx+1 < expected else section_end
        end = data.find(b'\0', start, limit)
        if end < start:
            raise TutorialError(f'{name} #{idx:03}: string sem terminador.')
        try:
            output.append(data[start:end].decode('utf-8'))
        except UnicodeError as e:
            raise TutorialError(f'{name} #{idx:03}: UTF-8 inválido.') from e
        ends.append(end + 1)
    return output, ends[-1]


@dataclass
class TutorialCatalog:
    data: bytes
    titles: list[str]
    bodies: list[str]
    prefix: bytes
    tbase: int
    dbase: int
    sha256: str

    @classmethod
    def read(cls, source: bytes | str | Path) -> 'TutorialCatalog':
        raw = Path(source).read_bytes() if isinstance(source, (str, Path)) else bytes(source)
        if len(raw) < 160 or _u32(raw, 0) != 1 or _u32(raw, 4) != 1:
            raise TutorialError('Cabeçalho do tutorial não reconhecido.')
        if _u32(raw, 12) != 0x20 or _u32(raw, 16) + 32 != len(raw):
            raise TutorialError('Tamanho do arquivo ou cabeçalho do tutorial inválido.')
        base = 32
        tbase = base + _u32(raw, 0x38)
        dbase = base + _u32(raw, 0x3c)
        if not (0x80 <= tbase < dbase < len(raw)) or dbase % 16 or tbase % 16:
            raise TutorialError('Offsets dos títulos e descrições incompatíveis.')
        titles, title_end = _parse_section(raw, tbase, TITLES, dbase, 'Títulos')
        bodies, body_end = _parse_section(raw, dbase, BODIES, len(raw), 'Explicações')
        if tbase + _u32(raw, 0x44) != title_end or dbase + _u32(raw, 0x48) != body_end:
            raise TutorialError('Comprimento de strings não confere com o cabeçalho.')
        if any(raw[title_end:dbase]) or any(raw[body_end:]):
            raise TutorialError('Dados extras não reconhecidos; arquivo não será regravado.')
        parsed = cls(raw, titles, bodies, raw[:tbase], tbase, dbase, fingerprint(raw))
        if parsed.build() != raw:
            raise TutorialError('Recriação idêntica do arquivo original falhou.')
        return parsed

    def build(self, titles: list[str] | None = None, bodies: list[str] | None = None) -> bytes:
        new_titles = self.titles if titles is None else titles
        new_bodies = self.bodies if bodies is None else bodies
        if len(new_titles) != TITLES or len(new_bodies) != BODIES:
            raise TutorialError('Quantidade de registros alterada.')
        for typ, current, edits in [('Título', self.titles, new_titles), ('Explicação', self.bodies, new_bodies)]:
            for idx, (old, new) in enumerate(zip(current, edits)):
                issues = validate_string(old, new)
                if issues:
                    raise TutorialError(f'{typ} #{idx:03}: ' + '; '.join(issues))
        def pack(items):
            pointers = bytearray()
            data = bytearray()
            start = len(items)*4
            for text in items:
                pointers.extend(struct.pack('<I', start+len(data)))
                data.extend(text.encode('utf-8') + b'\0')
            used = len(pointers) + len(data)
            return _align16(bytes(pointers + data)), used
        tb, tused = pack(new_titles)
        bb, bused = pack(new_bodies)
        out = bytearray(self.prefix + tb + bb)
        _put32(out, 16, len(out)-32)
        _put32(out, 0x38, self.tbase-32)
        _put32(out, 0x3c, self.tbase+len(tb)-32)
        _put32(out, 0x44, tused)
        _put32(out, 0x48, bused)
        return bytes(out)

    @property
    def count(self):
        return TITLES + BODIES

    def all_texts(self):
        return {**{f'T:{i:03}': t for i, t in enumerate(self.titles)},
                **{f'B:{i:03}': t for i, t in enumerate(self.bodies)}}

    @staticmethod
    def split(texts: dict[str, str]) -> tuple[list[str], list[str]]:
        if len(texts) != TITLES + BODIES:
            raise TutorialError('Quantidade inesperada de IDs no projeto.')
        return ([texts[f'T:{i:03}'] for i in range(TITLES)],
                [texts[f'B:{i:03}'] for i in range(BODIES)])
