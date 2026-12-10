# Scalar Python reference for V021 HLSL, not actual GPU shader execution.
from math import sqrt
from random import Random

def sat(v): return min(1.0, max(0.0, v))
def blend(c, old, neighborhood):
    lo = [min(v[i] for v in neighborhood) for i in range(3)]
    hi = [max(v[i] for v in neighborhood) for i in range(3)]
    mean = [sum(v[i] for v in neighborhood)/9 for i in range(3)]
    sigma = [sqrt(max(0, sum(v[i]**2 for v in neighborhood)/9-mean[i]**2)) for i in range(3)]
    lower = [max(lo[i], min(c[i], mean[i]-1.25*sigma[i])) for i in range(3)]
    upper = [min(hi[i], max(c[i], mean[i]+1.25*sigma[i])) for i in range(3)]
    clip = [max(lower[i], min(upper[i], old[i])) for i in range(3)]
    d = max(abs(old[i]-c[i]) for i in range(3))
    outside = max(abs(old[i]-clip[i]) for i in range(3))
    threshold = .12 + (.055-.12)*sat(2*max(hi[i]-lo[i] for i in range(3)))
    confidence = sat(1-d/threshold)*sat(1-outside/.025)
    w = .40*confidence**2
    return tuple(c[i]+w*(clip[i]-c[i]) for i in range(3))+(c[3],), w

c=(.5,.5,.5,.7); old=(.53,.53,.53,.1)
assert blend(c,old,[c]*9)[0]==c  # uniform region
assert blend(c,c,[c]*9)[0]==c  # stable image
n=[c]+[(.47,.47,.47,1)]*4+[(.56,.56,.56,1)]*4
r,w=blend(c,old,n); assert .5<r[0]<.53 and 0<w<=.4 and r[3]==.7
r,w=blend(c,(1,1,1,0),n); assert r==c and w==0  # cut or motion
edge=[c]+[(0,0,0,1)]*4+[(1,1,1,1)]*4
assert blend(c,(.57,.57,.57,0),edge)[0]==c  # strong-edge rejection
assert blend(c,(.56,.5,.5,0),[c]*9)[0]==c  # chroma jump / outlier
r,w=blend(c,old,edge); assert w<blend(c,old,n)[1]  # less history on strong edges
rng=Random(21)
for _ in range(5000):
    v=tuple(rng.random() for _ in range(4)); h=tuple(rng.random() for _ in range(4)); ns=[v]+[tuple(rng.random() for _ in range(4)) for _ in range(8)]
    r,w=blend(v,h,ns); assert 0<=w<=.4 and r[3]==v[3]
    for i in range(3): assert min(x[i] for x in ns)-1e-12<=r[i]<=max(x[i] for x in ns)+1e-12
print('PASS CPU temporal reference: 7 targeted cases + 5000 deterministic range/alpha checks (not HLSL execution)')
