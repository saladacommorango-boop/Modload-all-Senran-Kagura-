"""Resolve selected source members against a verified destination base, not whole CAT copies."""
from catalogo import scan, name_key
from motor import require


def member_key(a):
    if a.identity=='Imagem avulsa':return ('loose',)
    if a.identity in ('CAT indexado','MIB indexado / DDS derivado') and name_key(a.name):return ('member',name_key(a.name))
    return None


def resolve_members(sources,base,loaded=(),existing=None,progress=lambda *_:None):
    """A unique original container and unique named member are required; no offset guesses."""
    existing=existing or {};cache={};loaded_by={};pairs=[];errors=[];used=set()
    if not sources:return [],[]
    resolved_locations={}
    for a in loaded:
        if a.loc not in resolved_locations:
            try:resolved_locations[a.loc]=base.resolve(a.loc)
            except (ValueError,OSError):resolved_locations[a.loc]=None
        r=resolved_locations[a.loc]
        if r:loaded_by.setdefault(r,[]).append(a)
    for i,s in enumerate(sources,1):
        progress(i,len(sources),s.label)
        try:
            rel=base.resolve(s.loc);key=member_key(s)
            require(key is not None,'Sem identidade interna segura; escolha destino manualmente.')
            if rel not in cache:
                original=scan([base.path(rel)])[0]
                # The original must identify the member even if the target is itself a mod.
                candidates=loaded_by.get(rel,[]) if rel in existing else loaded_by.get(rel,original)
                require(candidates,'Contêiner alvo sem texturas reconhecidas.')
                require(len({a.loc for a in candidates})==1,'Mais de um arquivo carregado corresponde ao mesmo alvo.')
                cache[rel]=(original,candidates)
            original,candidates=cache[rel]
            require(sum(member_key(a)==key for a in original)==1,'Membro ausente ou ambiguo no original.')
            matches=[a for a in candidates if member_key(a)==key]
            require(len(matches)==1,'Membro ausente ou ambiguo no alvo; selecione manualmente.')
            t=matches[0];dest=(rel.casefold(),t.offset)
            require(dest not in used,'Mais de uma origem aponta para o mesmo membro.')
            used.add(dest);pairs.append((s,t))
        except (ValueError,OSError) as e:errors.append((s.label,str(e)))
    return pairs,errors


def changed_members(sources,base,progress=lambda *_:None):
    pairs,errors=resolve_members(sources,base,progress=progress);changed=[]
    for a,b in pairs:
        try:
            if a.raw()!=b.raw():changed.append(a)
        except (ValueError,OSError) as e:errors.append((a.label,str(e)))
    return changed,errors
