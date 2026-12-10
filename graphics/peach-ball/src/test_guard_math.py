# CPU reference for the HLSL acceptance criterion, not shader execution.
from math import sqrt

def choose(a,b,neighbors):
    delta=[b[i]-a[i] for i in range(3)]
    if sum(d*d for d in delta)<0.000015: return a
    for n in neighbors:
        edge=[n[i]-a[i] for i in range(3)]
        e=sum(d*d for d in edge)
        if e<0.0016: continue
        t=sum(d*v for d,v in zip(delta,edge))/e
        if 0.02<=t<=0.60 and max(abs(d-t*v) for d,v in zip(delta,edge))<=0.024:
            return (*b[:3],a[3])
    return a

white=(1,1,1,0.8); black=(0,0,0,0.4); gray=(0.5,0.5,0.5,0.1)
assert choose(white,black,[white]*8)==white # uniform surface flashing black
assert choose(white,black,[black])==white # total replacement, even at edge
assert choose(white,gray,[black])==(0.5,0.5,0.5,0.8) # plausible 2x edge
assert choose(black,gray,[white])==(0.5,0.5,0.5,0.4)
assert choose(white,(1,1,1,0),[black])==white # alpha-only change rejected
assert choose(white,(0.5,0.5,0,0),[black])==white # wrong chroma
assert choose(white,(0.9,0.9,0.9,0),[white]*8)==white # interior
assert choose((0.1,0.3,0.8,0.9),(0.3,0.4,0.5,0),[(0.5,0.5,0.2,0)])==(0.3,0.4,0.5,0.9)
print('PASS CPU reference: 8 edge/flash/alpha cases (not HLSL execution)')
