#!/usr/bin/env python3
"""CPU reference for the area-weighted downsample and dimension rounding."""
from fractions import Fraction
from random import Random

def weights(out_index, native, high):
    lo, hi = out_index * high, (out_index + 1) * high
    return [(i, min(hi, (i+1)*native)-max(lo, i*native))
            for i in range(lo//native, (hi+native-1)//native)]

for native in [320, 641, 769, 900, 1366, 1440, 1920, 2048]:
    for percent in (125,150,200):
        high = (native*percent+50)//100
        for i in range(native):
            ww = weights(i,native,high)
            assert len(ww) <= 3 and sum(w for _,w in ww)==high
            assert all(0<=j<high and w>0 for j,w in ww)
            if percent==200: assert ww==[(2*i,native),(2*i+1,native)]
        for i in range(high):
            assert 0<=((2*i+1)*native)//(2*high)<native
assert weights(0,4,5)==[(0,4),(1,1)]
assert weights(1,4,5)==[(1,3),(2,2)]
rng=Random(25)
for _ in range(5000):
    w,h=rng.randint(320,2048),rng.randint(200,2048)
    p=rng.choice((125,150,200));sw,sh=(w*p+50)//100,(h*p+50)//100
    xs,ys=weights(rng.randrange(w),w,sw),weights(rng.randrange(h),h,sh)
    total=sum(a*b for _,a in xs for _,b in ys)
    assert total==sw*sh
    value=rng.randrange(256)
    assert Fraction(sum(value*a*b for _,a in xs for _,b in ys),total)==value
    vals=[rng.randrange(256) for _ in range(len(xs)*len(ys))]
    weighted=Fraction(sum(v*a*b for v,(a,b) in zip(vals,((a,b) for _,a in xs for _,b in ys))),total)
    assert min(vals)<=weighted<=max(vals)
print('PASS CPU area filter: 24 dimension combinations, 5000 deterministic weighted samples (not HLSL execution)')
