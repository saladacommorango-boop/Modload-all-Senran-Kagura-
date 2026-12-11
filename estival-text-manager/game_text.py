"""Estival native TEXT, ADV and tutorial codec adapter."""
from pathlib import Path
from estival_core import Row, Resource, require, read, sha
from senran_cat import CatCatalog, CatError, validate_translation
from tutorial_cat import TutorialCatalog, validate_string

NAMES={'TEXT_E.cat':('text','TEXT_J.cat'),'AdvTextE.cat':('adv','AdvTextJ.cat'),'tutorialE.cat':('tutorial','tutorialJ.cat')}
# Verified published base; used only to resolve ambiguous copies, never to bypass parsing.
KNOWN={'TEXT_E.cat':'0d29f52e169ed21004bf378ed342ca798d6e285e88bc78340b653fc93d7c08b4','AdvTextE.cat':'f2c090d0f623130623caf0780227f918110ce0f9f8bbe9cb57ea0e6451bd7b54','tutorialE.cat':'b13ac705b98007e75d0f47e4fddd9538a7d2ffc8858ae2154249ddd76072aa86'}

def cat_resource(rel,raw,kind,jpraw=None):
    if kind=='tutorial':
        base=TutorialCatalog.read(raw)
        def decode(b):
            t=TutorialCatalog.read(b)
            return [Row(k,'0' if k.startswith('T:') else '1',v,'',k,bool(v.strip()),(k,)) for k,v in t.all_texts().items()]
        def build(edits):
            if not edits:return raw
            all_=base.all_texts();all_.update(edits);titles,bodies=base.split(all_);return base.build(titles,bodies)
        def validate(old,new):return validate_string(old,new)
    else:
        base=CatCatalog(raw,kind.upper());counts=base.counts()
        def decode(b):
            t=CatCatalog(b,kind.upper(),expected_count=counts if kind=='text' else None)
            return [Row(e.key,str(e.section),e.visible,'',e.key,bool(e.visible.strip()),(e.label,)) for e in t.entries]
        def build(edits):
            if not edits:return raw
            t=CatCatalog(raw,kind.upper(),expected_count=counts if kind=='text' else None)
            for k,v in edits.items():t.by_key[k].edited=True;t.by_key[k].translation=v
            return t.create()[0]
        def validate(old,new):return validate_translation(old,new)
    rows=decode(raw);refs={}
    if jpraw:
        try:
            if kind=='tutorial':other=decode(jpraw)
            else:
                jp=CatCatalog(jpraw,kind.upper());other=[Row(e.key,str(e.section),e.visible,'',e.key,True,(e.label,)) for e in jp.entries]
            idx={(r.group,r.identity):r.en for r in other}
            refs={r.id:idx[(r.group,r.identity)] for r in rows if (r.group,r.identity) in idx}
        except Exception:pass
    rows=[Row(r.id,r.group,r.en,refs.get(r.id,''),r.key,r.editable,r.identity) for r in rows]
    out=Resource(rel,kind,raw,rows,build,decode);out.validate_text=validate;return out

def load_resources(layout,errors=None):
    cats=[p for p in layout.files() if p.suffix.casefold()=='.cat'];out=[]
    for name,(kind,jpname) in NAMES.items():
        try:
            same=[p for p in cats if p.name.casefold()==name.casefold() and not set(x.casefold() for x in p.relative_to(layout.base).parts[:-1])&{'jp','j','ja','japanese'}]
            exact=[p for p in same if sha(read(p))==KNOWN[name]]
            candidates=exact or same;require(len(candidates)==1,'English CAT missing or ambiguous: '+name);p=candidates[0]
            refs=[q for q in cats if q.name.casefold()==jpname.casefold()]
            out.append(cat_resource(layout.logical(p),read(p),kind,read(refs[0]) if len(refs)==1 else None))
        except Exception as e:
            if errors is None:raise
            errors.append(f'{name}: {e}')
    return out
