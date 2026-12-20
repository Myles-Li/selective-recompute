"""Check the paired records and write aggregate tables. Python 3.10+."""
import sys, csv, collections, statistics, json, math
from pathlib import Path
from statistics import median
root=Path(sys.argv[1])
COUNT='requests base correct changed bits lost fixed updates reads probes notes wake forced moves joint switches switchwake weak'.split()
def grid(m):
    rows=[l.split() for l in Path('config',m+'.cfg').read_text().splitlines()]
    assert len(rows)==105
    return {(int(n),int(t),pol):int(w) for n,t,pol,w,*_ in rows}
def save(name,cols,rows):
    with (root/name).open('w',newline='') as file:
        writer=csv.writer(file,lineterminator='\n')
        writer.writerow(cols)
        writer.writerows(rows)
def measure(m):
    opts=grid(m)
    agg=collections.defaultdict(lambda:[0]*len(COUNT))
    prev={}
    exp=collections.Counter()
    with (root/(m+'-test.csv')).open() as f:
        for row in csv.DictReader(f):
            n,k,i,t,w=map(int,[row[c] for c in ('n','k','id','T','w')])
            pol=row['policy']; b=int(row['base']);a=int(row['correct'])
            err=int(row['diff']); u=int(row['updates'])
            if pol=='dense':
                prev[n,k,i,t]=b,row['hash'],row['pred']
                assert len(row['pred'])==n and n*t==u
            base,h,v=prev[n,k,i,t]
            assert b==base and (not err or sum(p!=q for p,q in zip(row['pred'],v))==err)
            assert err or a==b
            if pol in ('cert','pair','prefix','union','suffix','ordered','sweep'):
                assert err==0
            if pol in ('cert','pair','prefix','union'):assert h==row['hash']
            if pol=='symbolic':assert a==1
            if pol in ('cert','pair'):assert int(row['probes'])<=2*n*(t-1)
            if w==opts[n,t,pol]:exp[n,t,pol]+=1
            else:assert w==1
            vals=[1,b,a,int(err>0),err,b*(1-a),a*(1-b)]+[int(row[c]) for c in COUNT[7:]]
            key=(n,k,t,pol,w,int(w==opts[n,t,pol]))
            agg[key]=[x+y for x,y in zip(agg[key],vals)]
    assert len(prev)==3456 and set(exp)==set(opts) and all(x==576 for x in exp.values())
    for key,vals in sorted(agg.items()):
        assert vals[0]==192 and vals[2]-vals[1]==vals[6]-vals[5]
        yield (m,*key,*vals)
def timed(m):
    opts=grid(m)
    times=collections.defaultdict(dict)
    with (root/(m+'-bench.csv')).open() as f:
        for r in csv.DictReader(f):
            rep=int(r['rep'])
            n,t,w,b=map(int,[r[x] for x in ('n','T','w','requests')])
            p=r['policy']
            assert opts[n,t,p]==w
            if rep>=0:times[n,t,p][rep]=[int(r[x])/1000/b for x in ('ns','hot')]
    assert set(times)==set(opts)
    for (n,t,p),data in sorted(times.items()):
        assert len(data)==7
        mi,mh=zip(*[data[z] for z in range(7)])
        out=[min(mi),median(mi),max(mi),statistics.mean(mi),median(mh)]
        for base in ['sweep','suffix','prefix','union','ordered' if n==t else 'dense']:
            paired=[times[n,t,base][r][0]/data[r][0] for r in range(7)]
            out.extend([median(paired),sum(x>1 for x in paired)])
        yield [m,n,t,p,*[round(x,6) for x in out]]
models=sorted(z.stem for z in Path('models').glob('*.txt'))
assert len(models)==9
if (root/'line17-test.csv').exists():
    save('quality.csv',['model','n','kind','T','policy','warm','chosen']+COUNT,(r for m in models for r in measure(m)))
if (root/'line17-bench.csv').exists():
    save('timing.csv','model n T policy min_us med_us max_us mean_us hot_us vsSweep sweepWins vsSuffix suffixWins vsPrefix prefixWins vsUnion unionWins vsOrdOrDense otherWins'.split(),(r for m in models for r in timed(m)))

