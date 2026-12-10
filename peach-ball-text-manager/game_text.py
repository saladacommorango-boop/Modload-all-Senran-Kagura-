"""Text codec adapter dedicated to this game only."""
import struct
from pathlib import Path
from peach_core import Row,Resource,require,read,sha
from peach_codecs import peach_en as enmod, peach_campaign as cam
KNOWN={'EN.cat': 'bfbcc308430c3572844fa195018644048b3f351bdc34d380695c761fec2bb5d5', 'AdvText.cat': '784d37d0e04438c56392343c8bedaefc530f3ddc746ea527c4fa104c9d960521', 'Sub.cat': '71afd3cba300506babad135b02580da5995ddb2c2748abf917181ca8dd55dbca'}

def cat_resource(game,rel,raw,jpraw=None):
    kind={'advtext':'adv'}.get(Path(rel).stem.casefold(),Path(rel).stem.casefold())
    def parse(data, reference=False):
        blocks=(enmod.parse(data)[3] if kind=='en' else cam.parse(data,kind)[3])
        result=[]
        for k,c in enumerate(blocks):
            if reference and kind=="en" and len(c)==12 and not any(c):continue
            for i,r in enumerate(enmod.rows(c) if kind=='en' else cam.rows(c,kind)):
                if kind=='en':text=r[2];ident=r[:2]
                else:text=r[3];ident=r[:3]+(r[4],)
                result.append(Row(f'{k}:{i}',str(k),text,'',(k,i),bool(text.strip()),ident))
        return result
    originals=parse(raw); jps={}
    if jpraw:
        try:
            other=parse(jpraw,reference=True)
            # Only align verified identities within matching groups; no positional fallback.
            index={};duplicates=set()
            for x in other:
                # Voice and key plus numeric identity. Raw metadata may vary by locale.
                identity=(x.group,x.identity if kind=='en' else x.identity[:3]);
                if identity in index:duplicates.add(identity)
                index[identity]=x.en
            for x in originals:
                identity=(x.group,x.identity if kind=='en' else x.identity[:3]);
                if identity not in duplicates and identity in index:jps[x.id]=index[identity]
        except (ValueError,AssertionError,struct.error,UnicodeError,IndexError):pass
    originals=[Row(r.id,r.group,r.en,jps.get(r.id,''),r.key,r.editable,r.identity) for r in originals]
    return Resource(rel,kind,raw,originals,lambda changes:enmod.rebuild(raw,changes) if kind=='en' else cam.rebuild(raw,kind,changes),parse)

def load_resources(layout,errors=None):
    # Strict callers still reject any incompatible text base. The UI can opt
    # into partial discovery so text errors do not prevent reading textures.
    def attempt(label,load):
        try:return load()
        except (ValueError,OSError,AssertionError,struct.error,UnicodeError,IndexError) as exc:
            if errors is None:raise
            errors.append(f'{label}: {exc}');return []
    cats=[p for p in layout.files() if p.suffix.casefold()=='.cat'];out=[]
    for name,digest in KNOWN.items():
        def load():
            same=[p for p in cats if p.name.casefold()==name.casefold()]
            exact=[p for p in same if sha(read(p))==digest]
            english=[p for p in same if set(x.casefold() for x in p.relative_to(layout.base).parts[:-1])&{'en','e','english','enus'}]
            if not exact and name=='EN.cat':english=same
            choices=exact or english;require(len(choices)==1,'English resource missing or ambiguous: '+name)
            p=choices[0]
            ref=[q for q in cats if q!=p and q.name.casefold()==('jp.cat' if name=='EN.cat' else name.casefold()) and (name=='EN.cat' or set(x.casefold() for x in q.relative_to(layout.base).parts[:-1])&{'jp','j','japanese','jajp'})]
            return [cat_resource(layout.game,layout.logical(p),read(p),read(ref[0]) if len(ref)==1 else None)]
        out.extend(attempt(name,load))
    return out

