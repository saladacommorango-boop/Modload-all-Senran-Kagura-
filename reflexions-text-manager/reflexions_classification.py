"""Native categories: mapped only on verified original hashes. No game text embedded."""
from pathlib import Path
import json
LABELS={'interface': ('Interface e menus', 'Interface & menus'), 'controles': ('Controles', 'Controls'), 'opcoes': ('Opções', 'Options'), 'catalogo': ('Roupas e acessórios', 'Clothes & accessories'), 'galeria': ('Galeria', 'Gallery'), 'musicas': ('Músicas', 'Music'), 'diorama': ('Diorama', 'Diorama'), 'nomes': ('Personagens', 'Characters'), 'arcos': ('Títulos dos arcos', 'Story arc titles'), 'creditos': ('Créditos', 'Credits'), 'glossario': ('Glossário', 'Glossary'), 'tecnico': ('Marcadores e técnicos', 'Markers & technical'), 'perfis': ('Perfis', 'Profiles'), 'tutoriais': ('Tutoriais', 'Tutorials'), 'desbloqueios': ('Desbloqueios', 'Unlocks'), 'historia': ('História', 'Story'), 'legendas_falas': ('Legendas e interações', 'Subtitles & interactions'), 'sistema_personagem': ('Vozes do sistema', 'System voices'), 'interacao_maos': ('Interações com as mãos', 'Hand interactions'), 'interacao_reflexologia': ('Reflexologia', 'Reflexology'), 'vestuario_diorama_interacao': ('Vestiário e diorama', 'Dressing room & diorama'), 'other': ('Outros / revisar', 'Other / review')}
MAP=json.loads(Path(__file__).with_name('category_ids.json').read_text(encoding='utf8'))
def label(key,english=False):return LABELS.get(key,('Todos os textos','All records'))[int(english)]
def classify(kind,digest,row):
    return MAP.get(digest,{}).get(row.id,'historia' if kind=='adv' else 'legendas_falas' if kind=='sub' else 'other')

# The native keys are not positional record IDs. Unknown/ambiguous entries fall
# back to broad categories; filters inferred for untested releases are not guarantees.
from collections import defaultdict
NATIVE=json.loads(Path(__file__).with_name('category_native.json').read_text(encoding='utf8'))
def identity(kind,row):return tuple(row.identity if kind=='en' else row.identity[:3])
def classify_rows(kind,digest,rows):
    if digest in MAP:return {r.id:classify(kind,digest,r) for r in rows}
    fallback='historia' if kind=='adv' else 'legendas_falas' if kind=='sub' else 'other'
    old_groups=defaultdict(dict);consensus=defaultdict(set)
    for g,key,cat in NATIVE.get(kind,[]):
        k=tuple(key);old_groups[g][k]=cat;consensus[k].add(cat)
    new_groups=defaultdict(set)
    for r in rows:new_groups[r.group].add(identity(kind,r))
    matched={}
    if kind=='en':
        for g,keys in new_groups.items():
            candidates=[]
            for og,values in old_groups.items():
                common=len(keys & values.keys());union=len(keys|values.keys())
                if common and union and common/union>=.80:candidates.append((common/union,og))
            candidates.sort(reverse=True)
            if candidates and (len(candidates)==1 or candidates[0][0]>candidates[1][0]):matched[g]=candidates[0][1]
    result={}
    for r in rows:
        k=identity(kind,r);known=old_groups.get(matched.get(r.group),{}).get(k);choices=consensus.get(k,set())
        result[r.id]=known or (next(iter(choices)) if len(choices)==1 else fallback)
    return result
