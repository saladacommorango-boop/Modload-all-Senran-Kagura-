"""Text codec adapter dedicated to this game only."""
import struct
from pathlib import Path
from bon_core import Row,Resource,require,read,sha
from codecs_native import bon

def bon_resources(layout):
    folder=layout.base/'Database';raw,jp,en,tx,sub=bon.load(folder);rows,groups,lookup=bon.records(jp,en,tx,sub)
    result=[]
    for name,obj in zip(bon.FILES[1:],(en,tx,sub)):
        rel=layout.logical(folder/name)
        def decoder(data,name=name):
            if name==bon.FILES[1]:e,t,s=bon.Script(data,'EN'),tx,sub
            elif name==bon.FILES[2]:e,t,s=en,bon.Database(data,'TextDB'),sub
            else:e,t,s=en,tx,bon.Database(data,'Subtitles')
            rr,_,ll=bon.records(jp,e,t,s)
            return [Row(r['id'],str(r['grupo_contexto']),r['en'],r['jp'],ll.get(r['id'],('',None))[1],r['id'] in ll and bool(r['en'].strip()),(r['indice'],r['opcode'])) for r in rr[name]]
        result.append(Resource(rel,name,raw[name],decoder(raw[name]),lambda c,o=obj:o.rebuild({k:v.encode('utf8') for k,v in c.items()}),decoder))
    return result

def load_resources(layout,errors=None):
    # Strict callers still reject any incompatible text base. The UI can opt
    # into partial discovery so text errors do not prevent reading textures.
    def attempt(label,load):
        try:return load()
        except (ValueError,OSError,AssertionError,struct.error,UnicodeError,IndexError) as exc:
            if errors is None:raise
            errors.append(f'{label}: {exc}');return []
    return attempt('Database',lambda:bon_resources(layout))
