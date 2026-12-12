"""Native Burst Re:Newal CAT adapter; no writes to the original game."""
from pathlib import Path
from burst_core import Row, Resource, require, read, sha
from burst_cat import rebuild, check_commands
from mapear_burst import parse

class BytesSource:
    def __init__(self,raw,name):self.raw=raw;self.name=name
    def read_bytes(self):return self.raw

NAMES={'EN.cat':('EN','JP.cat'),'AdvText.cat':('ADV','AdvText.cat'),'Sub.cat':('SUB','Sub.cat')}
KNOWN={'EN.cat':'cb615593dacf242fb58840b31894b3847cf4cd6dbf32e03bb498db07e5d9a25a','AdvText.cat':'ab2d69ad43e36b7b671581372a70528aa568fc8144d5ab4f074dd1a128d75727','Sub.cat':'ca45263d89a4d61d047eaec6b6d610e8b2849901c1febf6191619d70017134cb'}
def cat_resource(rel,raw,family,jpraw=None):
    def native(b):return parse(BytesSource(b,Path(rel).name),family,'EN')
    base=native(raw)
    def identity(r):return (r['id'],r['section'],r['ordinal'],r.get('block_index'),tuple(r.get('metadata_u32',())),r.get('voice_field_raw_hex',''))
    def rows(p):
        return [Row(r['key'],str(r['section']),r['text'],'',r['key'],bool(r['text'].strip()) and r['category'] not in {'vazio','marcador_nao_exibir','asterisco_placeholder_candidato','buffer_reservado_candidato','somente_comandos','traco_placeholder_candidato'},identity(r)) for r in p['entries']]
    def decode(b):return rows(native(b))
    def build(edits):return rebuild(raw,base,edits)[0]
    rr=rows(base);refs={}
    if jpraw:
        try:
            jp=native(jpraw);idx={r['key']:r for r in jp['entries']};refs={r['key']:idx[r['key']]['text'] for r in base['entries'] if r['key'] in idx and r['id']==idx[r['key']]['id']}
        except (AssertionError,ValueError,IndexError,KeyError):pass
    rr=[Row(r.id,r.group,r.en,refs.get(r.id,''),r.key,r.editable,r.identity) for r in rr]
    out=Resource(rel,{'EN':'text','ADV':'adv','SUB':'sub'}[family],raw,rr,build,decode);out.validate_text=check_commands;return out

def load_resources(layout,errors=None):
    cats=[p for p in layout.files() if p.suffix.casefold()=='.cat'];out=[]
    def lang(p):
        parts={x.casefold() for x in p.relative_to(layout.base).parts[:-1]}
        if parts&{'jp','j','ja','japanese'}:return 'jp'
        if parts&{'en','e','english','inglês'}:return 'en'
        return ''
    for name,(family,jpname) in NAMES.items():
        try:
            same=[p for p in cats if p.name.casefold()==name.casefold() and lang(p)!='jp']
            exact=[p for p in same if sha(read(p))==KNOWN[name]]
            candidates=exact or [p for p in same if lang(p)=='en'] or same;require(len(candidates)==1,'English CAT missing or ambiguous: '+name);p=candidates[0]
            refs=[q for q in cats if q.name.casefold()==jpname.casefold() and q!=p and (lang(q)=='jp' or jpname.casefold()=='jp.cat')]
            out.append(cat_resource(layout.logical(p),read(p),family,read(refs[0]) if len(refs)==1 else None))
        except Exception as e:
            if errors is None:raise
            errors.append(f'{name}: {e or type(e).__name__}')
    return out
