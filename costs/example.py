"""A visible error from watching just the four-valued symbols. Standard library."""
from pathlib import Path
from math import exp
from struct import pack,unpack
import csv,io,zipfile,sys
def float32(x):
    return unpack('f',pack('f',x))[0]
def bits(x):
    return unpack('I',pack('f',x))[0]
def numbers(seed):
    # Standard MT19937 parameters, matching the C++ engine's unsampled words.
    mask=(1<<32)-1
    a=[seed]
    for i in range(1,624):
        a.append((1812433253*(a[-1]^(a[-1]>>30))+i)&mask)
    while True:
        for j in range(624):
            t=(a[j]&0x80000000)|(a[(j+1)%624]&0x7fffffff)
            x=a[(j+397)%624]^(t>>1)^(0x9908b0df if t&1 else 0)
            a[j]=x
            x^=x>>11
            x^=(x<<7)&0x9d2c5680
            x^=(x<<15)&0xefc60000
            yield x^(x>>18)

vocab='abcd>=?@._'
def firstmax(a):
    return max(range(len(a)),key=a.__getitem__)
def make(lines,model):
    theta=list(map(float,Path('models',model+'.txt').read_text().split()))
    def vector(s,j):
        weights=[exp(theta[2*vocab.index(c)+j]) for c in s[:-1]]
        return [sum(w for w,k in zip(weights,s[1:]) if d==k)/sum(weights) for d in 'abcd']
    keys=[vector(s,0) for s in lines]
    def table(i,q):
        logits=[theta[50]*sum(x*y for x,y in zip(key,q))+theta[51]*(j/len(lines)) for j,key in enumerate(keys[:i])]
        p=firstmax(logits)
        return [max(1,int((1<<20)*exp(z-logits[p])+.5)) for z in logits],p
    def instruction(i,s):
        op=firstmax([sum(theta[20+vocab.index(c)*3+g] for c in s) for g in range(3)]) if i else 0
        q=vector(s,1)
        if not op:return firstmax(q),[]
        return -1,[table(i,q)]+([table(i,[int(a==d) for a in range(4)]) for d in range(4)] if op==2 else [])
    return [instruction(i,s) for i,s in enumerate(lines)]
def read(rule,x):
    val,heads=rule;watch=[];ok=True
    for j in range(min(2,len(heads))):
        wt,p=heads[0 if not j else val+1]
        val=firstmax([sum(b for b,l in zip(wt,x) if l==a) for a in range(4)])
        watch.append(p)
        ok=ok and 2*max(wt)>sum(wt)
    return val,watch,ok
def digest(y,v):
    z=17
    for c in y:z=z*31+c
    return (z+sum((i+1)*sum(bits(c) for c in row) for i,row in enumerate(v)))%(1<<64)
def trial(model,n,k,i,T,w,report,flags=True,stop=True):
    lines=next(s.split()[3:] for s in Path('input/test.txt').read_text().splitlines() if s.startswith(f'{n} {k} {i} '))
    rules=make(lines,model)
    g=numbers(731+w)
    W=[[float32((next(g)%31-15)/(16*w)) for _ in range(w)] for _ in range(w)]
    E=[[[(next(g)%511-255)/256 for _ in range(w)] for _ in range(4)] for _ in range(n)]
    def affine(a):
        z=[0.]*w
        for x,weights in zip(a,W):
            for j,t in enumerate(weights):z[j]=float32(z[j]+float32(t*x))
        return [max(0.,x) for x in z]
    y=[0]*n
    v=[[0.]*w for _ in y];stale=v[:];active=[True]*n
    earliest=None;ended=False
    for wave in range(T):
        reads=[read(r,y) for r in rules]
        nxt=[q[0] for q in reads]
        def process(h,j):
            val,watch,ok=reads[j]
            inp=E[j][val]
            if watch:inp=[float32(a+b) for a,b in zip(inp,h[watch[-1]])]
            return affine(inp)
        full=[process(v,j) for j in range(n)]
        saved=[process(stale,j) if active[j] else stale[j] for j in range(n)]
        if earliest is None and full!=saved:
            j=next(a for a in range(n) if full[a]!=saved[a])
            earliest=wave+1,j
            if report:
                val,watch,ok=reads[j]
                d=next(a for a in range(w) if full[j][a]!=saved[j][a])
                print('First bad wave and row',earliest,'input',lines[j],'sources',watch,'awake',active[j])
                print('Source text',lines[watch[-1]],'symbol',y[watch[-1]],'channel',d,'reference',full[j][d],'stale',saved[j][d])
        ended=ended or (stop and y==nxt)
        active=[not ended and (not ok or any(y[l]!=nxt[l] or (not flags and stale[l]!=saved[l]) for l in watch)) for _,watch,ok in reads]
        y,v,stale=nxt,full,saved
    return digest(y,v),digest(y,stale),earliest,int(v!=stale)
if __name__=='__main__':
    targets=[('line43',24,0,0,5),('last17',24,1,14,24),('flat31',48,2,43,5),('line31',96,1,98,5)]
    raw=Path(sys.argv[1]) if len(sys.argv)>1 else Path('records.zip')
    if raw.is_dir():f=(raw/'raw1/audit-hold-0.csv').open()
    else:f=io.TextIOWrapper(zipfile.ZipFile(raw).open('raw1/audit-hold-0.csv'))
    obs={}
    with f:
        for r in csv.DictReader(f):
            if r['method']!='unsafe':continue
            key=(r['model'],int(r['n']),int(r['k']),int(r['id']),int(r['T']))
            if key in targets:obs[key]=r
    for key in targets:
        ans=trial(*key,16,key==targets[0])
        r=obs[key]
        assert ans==(int(r['truth']),int(r['checksum']),(int(r['first_bad']),int(r['row'])) if int(r['first_bad']) else None,int(r['wrong']))
        print(key,ans)
    # Control interaction on a shared program, using the actual two masks.
    if raw.is_dir():f=(raw/'raw1/combinations.csv').open()
    else:f=io.TextIOWrapper(zipfile.ZipFile(raw).open('raw1/combinations.csv'))
    counter=0
    with f:
        for r in csv.DictReader(f):
            if r['stop_final']!='1' or r['both_final']!='0':continue
            counter+=1
            key=(r['model'],int(r['n']),int(r['k']),int(r['id']),int(r['T']))
            for flag,stop,col in ((True,False,'flags'),(False,True,'stop'),(True,True,'both')):
                _,_,b,wrong=trial(*key,16,False,flag,stop)
                assert (b[0] if b else 0)==int(r[col+'_any']) and wrong==int(r[col+'_final'])
    print('Special cancellation cases checked',counter)
