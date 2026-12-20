"""Paired timing ratios. Reports a speed ratio above one when the policy is faster."""
import csv,sys,statistics
from pathlib import Path
from collections import defaultdict,Counter
from statistics import median
p=Path(sys.argv[1])
def read(path):
    with path.open() as f:
        yield from csv.DictReader(f)
data=[]; metrics=[]
for model in sorted(z.stem for z in Path('models').glob('*.txt')):
    agg=defaultdict(Counter)
    for r in read(p/(model+'-events.csv')):
        k=(int(r['n']),int(r['T']),r['method'])
        agg[k]['count']+=1
        for c in ['updates','subChanges','publish']:agg[k][c]+=int(r[c])
    assert len(agg)==18 and all(a['count']==576 for a in agg.values())
    for key,a in sorted(agg.items()):
        metrics.append([model,*key,a['count'],a['updates'],a['subChanges'],a['publish']])
    tt=defaultdict(dict)
    for r in read(p/(model+'-extra.csv')):
        rep=int(r['rep'])
        if rep<0:continue
        k=(int(r['n']),int(r['T']),r['policy'])
        tt[k][rep]=int(r['ns'])/1000/int(r['requests'])
    assert len(tt)==39
    for (n,t,name),r in sorted(tt.items()):
        assert len(r)==11
        data.append([model,n,t,name,min(r.values()),median(r.values()),max(r.values())])
        for b in ['suffix','sweep','static','ordered']:
            if (n,t,b) in tt:
                xs=[tt[n,t,b][j]/r[j] for j in range(11)]
                data[-1].extend([median(xs),sum(x>1 for x in xs)])
            else:data[-1].extend(['',''])
def save(name,header,rows):
    with (p/name).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)
save('dispatch.csv','model n T policy min_us median_us max_us suffix wins1 sweep wins2 static wins3 ordered wins4',data)
save('counts.csv','model n T policy requests updates branchChanges publishes',metrics)
for tag in ['push','pull','cert']:
    for short in [True,False]:
        a=[r for r in data if r[3]==tag and (r[2]==5)==short]
        print(tag,'short' if short else 'long',len(a),[(b,sum(x[i]>1 for x in a),round(median(x[i] for x in a),4)) for b,i in [('suffix',7),('sweep',9),('static',11),('ordered',13)] if not (short and i==13)])

