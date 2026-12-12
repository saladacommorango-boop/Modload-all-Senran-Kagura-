"""Binary difference stream, no game bytes copied unless modified.
SKD2 X: input image + XOR runs; C: COPY(base offset,length) / ADD(authored bytes).
No external dependencies; compress in ZIP. For redistribution use only with source files you can lawfully process.
"""
import struct,hashlib
from collections import defaultdict
MAG=b'SKD2'

def sha(b): return hashlib.sha256(b).hexdigest()

def make(source: bytes, target: bytes) -> bytes:
    # ZIP export calls us with bytes, but direct project workflows may supply
    # bytearray/memoryview. In C-mode a bytearray slice is unhashable.
    if not isinstance(source, bytes):source=bytes(source)
    if not isinstance(target, bytes):target=bytes(target)
    out=bytearray(MAG + (b'X' if len(source)==len(target) else b'C') + struct.pack('<Q',len(target)))
    if len(source)==len(target):
        n=len(source);j=0
        if source==target:
            return bytes(out)
        # Skip unchanged portions in C-level bytes comparisons instead of
        # executing one Python iteration for every byte of a large game CAT.
        # Only the search for the first mismatch is accelerated; patch runs
        # retain the same 30-byte gap merging and the same SKD2 format.
        skip=8192
        while j<n:
            if source[j:j+skip]==target[j:j+skip]:
                j+=min(skip,n-j)
                continue
            if source[j]==target[j]:j+=1;continue
            start=j;j+=1; end=j
            while j<n:
                if source[j]!=target[j]:end=j+1
                if j-end > 30:break
                j+=1
            run=bytes(a^b for a,b in zip(source[start:end],target[start:end]))
            out+=b'X'+struct.pack('<QI',start,len(run))+run
        return bytes(out)
    # Bound the index to ~64K sampled windows rather than one hash per 8 bytes
    # for arbitrary-size source CATs. The old implementation needed roughly
    # 150 MiB RAM for a 2 MiB random CAT and scaled dangerously toward GBs.
    # Sparse anchors can enlarge a patch by at most roughly a sample stride
    # around edits while keeping memory stable for multi-hundred-MiB CATs.
    window=16
    max_windows=65536
    available=max(0,len(source)-window+1)
    step=max(8,(available+max_windows-1)//max_windows)
    idx=defaultdict(list)
    for i in range(0,available,step):
        key=source[i:i+window]
        if len(idx[key])<12:idx[key].append(i)
    def search(t):
        k=target[t:t+window]
        best=(0,0)
        for p in idx.get(k,[]):
            end=min(len(source)-p,len(target)-t)
            length=window
            # compare in 512B chunks avoids checking each byte in Python for large matching sequences
            while length+512<=end and source[p+length:p+length+512]==target[t+length:t+length+512]:length+=512
            while length<end and source[p+length]==target[t+length]:length+=1
            if length>best[1]:best=(p,length)
        return best
    cur=0;pending=bytearray()
    def flush():
        if pending:
            out.extend(b'A'+struct.pack('<I',len(pending))+pending)
            pending.clear()
    while cur<len(target):
        if cur+window>len(target):
            pending.extend(target[cur:]);break
        p,n=search(cur)
        if n>=32:
            flush();out+=b'C'+struct.pack('<QI',p,n);cur+=n
        else:
            pending.append(target[cur]);cur+=1
    flush()
    return bytes(out)

def apply(source: bytes, patch: bytes) -> bytes:
    if patch[:4]!=MAG:raise ValueError('Invalid patch')
    mode=patch[4:5];target_len=struct.unpack_from('<Q',patch,5)[0];p=13
    if mode==b'X':
        if target_len!=len(source):raise ValueError('XOR length')
        out=bytearray(source)
        while p<len(patch):
            op=patch[p:p+1];p+=1
            if op!=b'X':raise ValueError('Bad XOR operation')
            offset,n=struct.unpack_from('<QI',patch,p);p+=12
            if offset+n>len(out) or p+n>len(patch):raise ValueError('Invalid XOR offset')
            for i,v in enumerate(patch[p:p+n]):out[offset+i]^=v
            p+=n
        return bytes(out)
    if mode!=b'C':raise ValueError('Bad patch mode')
    out=bytearray()
    while p<len(patch):
        op=patch[p:p+1];p+=1
        if op==b'C':
            offset,n=struct.unpack_from('<QI',patch,p);p+=12
            if offset+n>len(source):raise ValueError('Invalid copy offset')
            out+=source[offset:offset+n]
        elif op==b'A':
            n=struct.unpack_from('<I',patch,p)[0];p+=4
            if p+n>len(patch):raise ValueError('Invalid add length')
            out+=patch[p:p+n];p+=n
        else:raise ValueError('Bad opcode')
        if len(out)>target_len:raise ValueError('Overflow')
    if len(out)!=target_len:raise ValueError('Wrong resulting length')
    return bytes(out)

