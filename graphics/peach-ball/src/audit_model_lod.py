"""Read-only inventory of identifiable geometry/LOD terms in the supplied EXE.
Absence of a string is NOT proof that a feature is absent in native code/assets.
"""
import hashlib
import re
import sys
from pathlib import Path

b = Path(sys.argv[1]).read_bytes()
sha = hashlib.sha256(b).hexdigest()
expected = '4285a1c9285a6d2c8ad5dcd8c5e4f8902d2c8e51001402ebc948e359e22c4c9d'
if sha != expected:
    raise SystemExit('Different executable; this report is specific to the supplied build.')
strings = [(m.start(), m.group().decode('ascii')) for m in re.finditer(rb'[\x20-\x7e]{4,}', b)]
wide = [(m.start(), m.group().decode('utf-16le')) for m in re.finditer(rb'(?:[\x20-\x7e]\x00){4,}', b)]
pattern = re.compile(r'lod|level.?of.?detail|model.?detail|mesh.?detail|polygon.?detail|decimat|simplif.*mesh', re.I)
print('Peach Ball supplied executable; SHA-256:', sha)
print('Size:', len(b), 'bytes')
print('ASCII / UTF-16LE printable sequences:', len(strings), '/', len(wide))
for label, rows in [('ASCII', strings), ('UTF-16LE', wide)]:
    hits = [(pos, s) for pos, s in rows if pattern.search(s)]
    print(label, 'LOD keyword matches (including potential unrelated strings):', len(hits))
    for pos, s in hits[:80]:
        print(f'  raw offset 0x{pos:X}: {s[:180]}')
    if len(hits) > 80:
        print('  additional matches omitted')
rtti = [(pos, s) for pos, s in strings if s.startswith(('.?AV', '.?AU')) and s.endswith('@@')]
print('RTTI-style printable names:', len(rtti))
geo = re.compile(r'model|mesh|shape|cull|render|chara|scene|object|lod|distance', re.I)
print('Relevant RTTI-style names (name presence only):')
for pos, s in rtti:
    if geo.search(s):
        print(f'  0x{pos:X}: {s}')
print('\nConclusion: no confirmed native model-LOD control, distance threshold,')
print('or mapping between high/low mesh variants identified by this inventory.')
print('Model assets are not supplied. RTTI/name absence does not rule out stripped')
print('or data-driven LOD. No native model selection hook or EXE patch is justified.')
