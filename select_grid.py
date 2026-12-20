"""Freeze thresholds on development requests only."""
from pathlib import Path
import csv,collections,sys
root=Path(sys.argv[1])
dest=Path(sys.argv[2])
dest.mkdir(exist_ok=True)
for fn in sorted(root.glob('*-dev.csv')):
    g=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0,0]))
    for r in csv.DictReader(fn.open()):
        a=g[(int(r['n']),int(r['T']),r['policy'])][int(r['w'])]
        a[0]+=int(r['diff'])>0
        a[1]+=int(r['updates'])
        a[2]+=1
    assert len(g)==105
    with (dest/(fn.stem.split('-')[0]+'.cfg')).open('w') as file:
        for (n,t,pol),v in sorted(g.items()):
            assert all(z==144 for _,_,z in v.values())
            def key(w):
                lost,cost,z=v[w]
                return (max(0,100*lost-z),cost,w)
            w=min(v,key=key)
            print(n,t,pol,w,*v[w],file=file)

