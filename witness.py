"""Inspect the integer counterexample without a machine learning library."""
from pathlib import Path
import itertools as it,sys,json,csv,re
from collections import Counter

def main(p):
    record=json.loads((p/'joint.json').read_text())['line43']
    assert [record[k] for k in ['kind','id','instruction','last','defect','watches','changes']]==[1,98,13,2,4,[6,11],[7,9,10,12]]
    inc=(Path('input')/'test.txt').read_text().splitlines()
    assert next(r.split()[3:] for r in inc if r.startswith('96 1 98 '))==record['input']
    w=record['weights']
    old=record['old'][:13]
    new=record['new'][:13]
    def winner(z,a):
        sums=[sum(v for j,v in enumerate(z) if a[j]==c) for c in range(4)]
        return max(range(4),key=sums.__getitem__)
    def f(a):return winner(w[winner(w[0],a)+1],a)
    def change(indices,vals):
        a=old.copy()
        for i,v in zip(indices,vals):a[i]=v
        return f(a)
    assert f(old)==2 and f(new)==3
    assert all(change([j],[new[j]])==2 for j in range(13))
    assert change([9,10],[3,3])==3
    assert all(change([i],[0])!=2 for i in [6,8,11])
    S=[6,8,9,11]
    for i,c in [(0,3),(4,2)]:
        known=[sum(w[i][j] for j in S if old[j]==v) for v in range(4)]
        outside=sum(w[i])-sum(known)
        assert all(known[c]>=known[d]+outside+(d<c) for d in range(4) if d!=c)
        print('head',i,'known votes',known,'free',outside)
    # Check literal weights and states against the formal file in a different order.
    lean=Path('Watch.lean').read_text(encoding='utf8').split('namespace Row')[1]
    def pairs(s):return [(int(a),int(b)) for a,b in re.findall(r'\((\d+),(\d+)\)',s)]
    chunks=[pairs(lean.split('def firstRest')[1].split('def lastRest')[0])+pairs(lean.split('def routeVotes')[1].split('def values')[0])]
    alts=lean.split('def values')[1].split('def pick')[0].split('=>')[1:]
    chunks.extend(map(pairs,alts))
    chunks[-1]+=pairs(lean.split('def lastRest')[1].split('def routeVotes')[0])
    assert len(chunks)==5 and all(sorted(u)==list(enumerate(v)) for u,v in zip(chunks,w))
    for key,row in [('old',old),('next',new)]:
        assert str(row).replace(' ','') in lean.split('def '+key+' :')[1].splitlines()[0]
    with (p/'line43-test.csv').open() as stream:
        r=next(x for x in csv.DictReader(stream) if [x[k] for k in ['n','T','k','id','policy','w']]==['96','96','1','98','top','1'])
        assert (r['base'],r['correct'],r['diff'])==('0','1','6')
    print('Different full predictions at six positions. In this example the stale run is correct.')
    # Independent, small exhaustive stress test of the two-pin construction.
    count=0
    for n in range(1,6):
        for w in it.combinations_with_replacement(range(1,6),n):
            for x in it.product([0,1],repeat=n):
                z=sum(i*j for i,j in zip(w,x))
                for t in range(1,sum(w)+2):
                    def vote(k):
                        return int(13+2*k+sum(v for v,d in zip(w,x) if not d)<13+sum(w)+1+sum(v for v,d in zip(w,x) if d))
                    assert vote((t+1)*vote(t))==(z!=t)
                    count+=1
    print(count,'binary inputs with quotas checked')
if __name__=='__main__':main(Path(sys.argv[1]))

