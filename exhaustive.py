"""Reconstruct the observed minimum watch independently from the text and weights."""
from pathlib import Path
import math,zipfile,json,itertools,csv
root=Path(__file__).resolve().parent
with zipfile.ZipFile(root/'evidence.zip') as archive:
    sample=json.loads(archive.read('joint.json'))['line43']
    a=archive.read('line43-test.csv').decode().splitlines()
o=next(r for r in csv.DictReader(a) if r['id']=='98' and r['n']==r['T']=='96' and r['k']=='1' and r['policy']=='dense')
raw=(root/'input'/'test.txt').read_text().splitlines()
lines=next(r.split()[3:] for r in raw if r.startswith('96 1 98 '))
assert lines==sample['input']
vocab='abcd>=?@._'
params=list(map(float,(root/'models/line43.txt').read_text().split()))
def pool(s,j):
    p=[math.exp(params[vocab.index(letter)*2+j]) for letter in s[:-1]]
    return [sum(w for w,d in zip(p,s[1:]) if d==c)/sum(p) for c in 'abcd']
def mode(s):
    g=[sum(params[20+3*vocab.index(c)+j] for c in s) for j in range(3)]
    return g.index(max(g))
keys=list(pool(s,0) for s in lines)
def weights(i,q):
    s=[params[50]*sum(y*z for y,z in zip(keys[j],q))+params[51]*(j/len(lines)) for j in range(i)]
    return [max(1,math.floor(2**20*math.exp(t-max(s))+.5)) for t in s]
def vote(w,x):
    a=[sum(y for y,z in zip(w,x) if z==j) for j in range(4)]
    return a.index(max(a))
def books(i):return [weights(i,pool(lines[i],1))]+[weights(i,[int(d==j) for d in range(4)]) for j in range(4)]
from functools import lru_cache
heads=lru_cache(None)(books)
def row(i,x):
    if not i or not mode(lines[i]):
        q=pool(lines[i],1)
        return q.index(max(q)),[]
    w=heads(i)
    a=vote(w[0],x)
    p=[w[0].index(max(w[0]))]
    if mode(lines[i])==1:return a,p
    y=w[a+1]
    return vote(y,x),p+[y.index(max(y))]
assert heads(13)==sample['weights']
full=[0]*96
held=full[:]
last=[-1]*96
watch=[[] for _ in held]
active=set(range(96))
failed=[]
for t in range(96):
    if t==2:assert held==sample['old']
    if t==4:assert held==sample['new']
    full=[row(i,full)[0] for i in range(96)]
    nxt=held[:]
    for i in active:
        last[i]=t
        nxt[i],watch[i]=row(i,held)
    moved={j for j in range(96) if nxt[j]!=held[j]}
    active={i for i,s in enumerate(watch) if moved.intersection(s)}
    held=nxt
    for i,(a,b) in enumerate(zip(full,held)):
        if a!=b:failed.append((t,i,a,b,last[i],watch[i]))
print('Mismatches at the first defective wave',[f for f in failed if f[0]==failed[0][0]])
assert failed[0][0]==4 and (4,13,3,2,2,[6,11]) in failed
assert ''.join('abcd'[x] for x in full)==o['pred']
assert sum(a!=b for a,b in zip(full,held))==6
# Compare with a separate left-to-right register interpreter.
mem={}
answer=[]
for s in lines:
    arg=next(j for j,d in enumerate(s) if d in '=?@')
    val=s[arg+1]
    for _ in range('=?@'.index(s[arg])):val=mem[val]
    mem[s[s.index('>')+1]]=val
    answer.append('abcd'.index(val))
assert answer==held and answer!=full
# Exhaust all 4^9 completions for the upper bound. For the lower bound test
# every size-three set against four constructed alternatives.
x=sample['old'][:13]; y=x.copy()
fix={6,8,9,11}
free=sorted(set(range(13))-fix)
for u in itertools.product(range(4),repeat=9):
    for i,d in zip(free,u):y[i]=d
    assert row(13,y)[0]==2
bad=[]
for j in [6,8,11]:
    y=x.copy();y[j]=0;bad.append(y)
y=x.copy();y[9]=y[10]=3;bad.append(y)
assert all(row(13,z)[0]!=2 for z in bad)
assert all(any(all(x[i]==z[i] for i in S) for z in bad) for S in itertools.combinations(range(13),3))
print('262144 four-pin completions passed. All 286 triples refuted.')
print('Semantic interpreter matches the stale answer, which differs at six positions.')
