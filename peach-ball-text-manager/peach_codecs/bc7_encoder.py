import numpy as np
WEIGHTS=np.array([0,4,9,13,17,21,26,30,34,38,43,47,51,55,60,64],dtype=np.int32)
def bc7_mode6(blocks):
    x=blocks.astype(np.int32).copy();visible=x[:,:,3]>0
    white=np.all((x[:,:,:3]>=235)|~visible[:,:,None],axis=(1,2));x[white,:,:3]=255
    for k in np.where(~white)[0]:
        inds=np.where(visible[k])[0]
        if len(inds):
            for m in np.where(~visible[k])[0]:
                n=inds[np.argmin((inds//4-m//4)**2+(inds%4-m%4)**2)];x[k,m,:3]=x[k,n,:3]
        else:x[k,:,:3]=0
    outputs=[]
    for start in range(0,len(x),1024):
        v=x[start:start+1024];N=len(v);ids=np.arange(N);metric=np.array([1,1,1,4]);mean=v.mean(axis=1,keepdims=True)
        p0=v[ids,np.argmax(((v-mean)**2*metric).sum(axis=2),axis=1)];p1=v[ids,np.argmax(((v-p0[:,None,:])**2*metric).sum(axis=2),axis=1)]
        best=np.full(N,1e30);best0=np.empty((N,4),np.int32);best1=best0.copy();bestidx=np.empty((N,16),np.int32);bp0=np.zeros(N,np.int32);bp1=bp0.copy()
        for a in (0,1):
            for b in (0,1):
                e0=np.clip(np.rint((p0-a)/2),0,127).astype(np.int32);e1=np.clip(np.rint((p1-b)/2),0,127).astype(np.int32);q0=e0*2+a;q1=e1*2+b
                colors=((64-WEIGHTS[None,:,None])*q0[:,None,:]+WEIGHTS[None,:,None]*q1[:,None,:]+32)//64
                err=(((v[:,:,None,:]-colors[:,None,:,:])**2)*metric).sum(axis=3);idx=err.argmin(axis=2);total=err.min(axis=2).sum(axis=1);better=total<best
                best[better]=total[better];best0[better]=e0[better];best1[better]=e1[better];bestidx[better]=idx[better];bp0[better]=a;bp1[better]=b
        for e0,e1,idx,a,b in zip(best0,best1,bestidx,bp0,bp1):
            if idx[0]>=8:e0,e1=e1,e0;a,b=b,a;idx=15-idx
            bits=64;pos=7
            for u,w in zip(e0,e1):bits|=int(u)<<pos;pos+=7;bits|=int(w)<<pos;pos+=7
            bits|=int(a)<<pos;pos+=1;bits|=int(b)<<pos;pos+=1
            for j,k in enumerate(idx):bits|=int(k)<<pos;pos+=3 if j==0 else 4
            assert pos==128;outputs.append(bits.to_bytes(16,'little'))
    return b''.join(outputs)
