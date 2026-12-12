from pathlib import Path
import struct,csv,re,sys,hashlib

def parse(data):
    assert data[:4]==b'TTB0'
    hdr,g,l,n,version,g0,i0,t0,s0=struct.unpack_from('<9I',data,4)
    assert hdr==g0==176 and i0==g0+16*g and t0==i0+8*n and s0==t0+l*(4+16*n)
    groups=[]; j=0; ids=[]
    for i in range(g):
        h,v,c,o=struct.unpack_from('<4I',data,g0+16*i)
        assert o==8*j
        groups.append((h,j,c)); j+=c
    assert j==n
    # ID table is sorted by hash within groups; second field is global row number.
    for h,j,c in groups:
        local={idx:hh for hh,idx in struct.iter_unpack('<II',data[i0+8*j:i0+8*(j+c)])}
        assert set(local)==set(range(j,j+c))
        ids.extend((h,local[i]) for i in range(j,j+c))
    langs={}; last=0
    for k in range(l):
        p=t0+k*(4+16*n); lang=data[p:p+4].decode('ascii'); records=[]
        for i in range(n):
            q=p+4+16*i; a,z,x,y=struct.unpack_from('<4I',data,q)
            assert a==last and s0+a+z<=len(data)
            raw=data[s0+a:s0+a+z]; assert not z or raw[-1]==0
            text=raw[:-1].decode('utf8') if z else ''
            records.append((q,a,z,x,y,text,raw)); last=a+z
        langs[lang]=records
    assert last==len(data)-s0
    return s0,groups,ids,langs

def rebuild(data,changes):
    s0,groups,ids,langs=parse(data); header=bytearray(data[:s0]); pool=bytearray()
    for lang,rows in langs.items():
        for i,(q,a,z,x,y,t,raw) in enumerate(rows):
            if lang=='enUS' and i in changes:
                assert z>1 and '\x00' not in changes[i]
                raw=changes[i].encode('utf8')+b'\0'
            struct.pack_into('<II',header,q,len(pool),len(raw));pool.extend(raw)
    return bytes(header+pool)

def tags(s): return re.findall(r'<[^<>]*>',s)

def validate(original,modified,changes):
    sa,ga,ia,la=parse(original); sb,gb,ib,lb=parse(modified)
    assert sa==sb and ga==gb and ia==ib and list(la)==list(lb)
    assert original[:struct.unpack_from('<I',original,32)[0]]==modified[:struct.unpack_from('<I',modified,32)[0]]
    for lang,rows in la.items():
        for i,(a,b) in enumerate(zip(rows,lb[lang])):
            assert a[3:5]==b[3:5]
            if lang=='enUS' and i in changes:
                assert b[5]==changes[i] and tags(a[5])==tags(b[5])
                assert a[5].count('\n')==b[5].count('\n'),(i,a[5],b[5])
            else: assert a[6]==b[6]

def load_changes(path):
    with open(path,encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f,delimiter=';'))
    return {int(r['indice']):r['pt'] for r in rows if r['pt']!=''}
if __name__=='__main__':
    orig=Path(sys.argv[1]).read_bytes(); changes=load_changes(sys.argv[2]); out=rebuild(orig,changes); validate(orig,out,changes);Path(sys.argv[3]).write_bytes(out)
    print('Validado:',len(changes),'registros; SHA256',hashlib.sha256(out).hexdigest())
