from pathlib import Path
from nw_core import Row,Resource,require,read
import ttb

def load_resources(layout,errors=None):
    p=layout.path('GameData/Text/text.ttb');raw=read(p);_,groups,ids,langs=ttb.parse(raw)
    grp={i:k for k,(_,start,n) in enumerate(groups) for i in range(start,start+n)}
    def decode(data):
        _,gg,ii,ll=ttb.parse(data);require(gg==groups and ii==ids and list(ll)==list(langs),'TTB identity mismatch')
        for l in ll:
            if l!='enUS':require([r[3:] for r in ll[l]]==[r[3:] for r in langs[l]],'Non-target language changed')
        return [Row(str(i),str(grp[i]),r[5],ll['jaJP'][i][5],i,bool(r[5].strip()),(ii[i],r[3],r[4])) for i,r in enumerate(ll['enUS'])]
    require(ttb.rebuild(raw,{})==raw,'TTB original roundtrip')
    return [Resource(layout.logical(p),'OTHER',raw,decode(raw),lambda c:ttb.rebuild(raw,c),decode)]
