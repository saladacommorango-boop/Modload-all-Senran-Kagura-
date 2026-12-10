"""Compact inventory of optional experimental glyph groups.
The JSON contains characters and sizes, not glyph images or outline fonts.
"""
import json
from pathlib import Path
from language_presets import all_presets
from peach_unicode import MAX_CHARS

NAMES={
 '01_INTERNACIONAL':'International / Internacional',
 '02_RTL':'RTL (Arabic, Hebrew, etc.)',
 '03_INDIA':'India / India',
 '04_SUDESTE_ASIA':'Southeast Asia / Sudeste Asiatico',
 '05_OUTRAS_ESCRITAS':'Other scripts / Outras escritas',
 '06_JAPONES':'Japanese / Japones',
 '07_COREANO':'Korean / Coreano',
 '08_CHINES_A':'Simplified Chinese A',
 '09_CHINES_B':'Simplified Chinese B',
 '10_SIMBOLOS_1':'Symbols A / Simbolos A',
 '10_SIMBOLOS_2':'Symbols B / Simbolos B',
 '11_CHINES_TRAD_1':'Traditional Chinese A',
 '12_CHINES_TRAD_2':'Traditional Chinese B',
 '13_CHINES_TRAD_3':'Traditional Chinese C',
}

def groups():
    data=json.loads(Path(__file__).with_name('glyph_catalog.json').read_text(encoding='utf8'))
    assert data['format']=='peach-glyph-catalog-v1'
    assert len(data['groups'])==len(NAMES)
    for g in data['groups']:
        assert g['pack'] in NAMES and len(set(g['characters']))==g['covered']<=MAX_CHARS
    return data['groups']

def presets():
    out=all_presets()
    for g in groups():
        out['LAB - '+NAMES[g['pack']]]={'script':'Laboratorio / experimental','chars':g['characters'],'custom':False,'lab':g['pack'],'cache_bytes':g['cache_bytes']}
    return out
