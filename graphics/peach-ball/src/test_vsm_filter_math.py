"""CPU reference of the V027 positive normalized kernels, not HLSL execution."""
import random

def kernel(mode):
    if mode == 1:
        return [(0,0,.5),(0,1,.125),(0,-1,.125),(1,0,.125),(-1,0,.125)]
    return [(x,y,(2 if x==0 else 1)*(2 if y==0 else 1)/16) for y in range(-1,2) for x in range(-1,2)]

def sample(img,x,y,mode):
    h,w=len(img),len(img[0]); v=[0.,0.]
    for dx,dy,k in kernel(mode):
        q=img[min(h-1,max(0,y+dy))][min(w-1,max(0,x+dx))]
        for c in (0,1): v[c]+=k*q[c]
    return tuple(v)

rng=random.Random(2027)
for mode in (1,2):
    k=kernel(mode); assert all(a>=0 for _,_,a in k) and sum(a for _,_,a in k)==1
    for w,h in ((1,1),(1,5),(7,1),(3,3),(8,11)):
        img=[[(.25,.125) for _ in range(w)] for _ in range(h)]
        for y in range(h):
            for x in range(w): assert sample(img,x,y,mode)==(.25,.125)
    img=[[(0.,0.)]*3+[(1.,1.)]*3 for _ in range(5)]
    assert sample(img,0,2,mode)==(0.,0.) and sample(img,5,2,mode)==(1.,1.)
    assert 0<sample(img,2,2,mode)[0]<.5<sample(img,3,2,mode)[0]<1
    for _ in range(2500):
        img=[]
        for y in range(3):
            row=[]
            for x in range(3):
                d=rng.random(); row.append((d,d*d+rng.random()*.05))
            img.append(row)
        a,b=sample(img,rng.randrange(3),rng.randrange(3),mode)
        assert b>=a*a-1e-12 and 0<=a<=1 and 0<=b<=1.05
print('PASS CPU reference: normalized VSM kernels, constant regions, edge/clamp and 5000 valid-moment checks (not GPU execution)')
