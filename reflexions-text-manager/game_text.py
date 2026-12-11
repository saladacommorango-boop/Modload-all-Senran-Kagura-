"""Text codec adapter dedicated to this game only."""
import struct
from pathlib import Path
from reflexions_core import Row,Resource,require,read,sha
from codecs_native import reflex_en as enmod, reflex_campaign as cam
KNOWN={'EN.cat': '09707ec9e7aefb99ff63b5c5313112255d7b82f425a91da80579463298cc4836', 'AdvText.cat': '7fa17f36824d449e60fa02a4700021c1566b7abb7be4530493b9775dd3b27f77', 'Sub.cat': '9a750e92ab4265c3fb071caad64c747c80fb8e1d3c4120a55b9b1cd4020ff8de'}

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
    originals=parse(raw);require(originals,"No recognized text records: "+rel); jps={}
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
    from resource_discovery import discover,locale
    for name in KNOWN:
        def load():
            same=[p for p in cats if p.name.casefold()==name.casefold()]
            p,resource=discover(same,layout.base,lambda p:cat_resource(layout.game,layout.logical(p),read(p)),name)
            ref=[q for q in cats if q!=p and q.name.casefold()==('jp.cat' if name=='EN.cat' else name.casefold()) and (locale(q,layout.base)=='jp' or (name=='EN.cat' and locale(q,layout.base) is None))]
            if len(ref)==1:
                resource=cat_resource(layout.game,layout.logical(p),resource.raw,read(ref[0]))
            return [resource]
        out.extend(attempt(name,load))
    return out

