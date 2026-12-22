"""Extract v1.0.0 data, separate from new clocks."""
import csv,hashlib,io,sys,zipfile
from pathlib import Path
from statistics import median
from fractions import Fraction
from collections import defaultdict
def writer(f,fields):
    w=csv.writer(f,lineterminator='\n')
    w.writerow(fields.split())
    return w
def extract(path,target):
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='5ab9c1e16e5f8e6ca7d54bc31653aa0bff016d303bc1ab3ed4acb341a6e5a5f9'
    with zipfile.ZipFile(path) as z,target.open('w',newline='') as f:
        out=writer(f,'model n T rep cert_ns suffix_ns cert_count suffix_count checksum')
        for model in sorted(p.stem for p in Path('models').glob('*.txt')):
            def rows(k):
                return csv.DictReader(io.TextIOWrapper(z.open(model+'-'+k+'.csv'),encoding='utf8'))
            cost=defaultdict(dict)
            for r in rows('test'):
                if r['policy'] not in ['cert','suffix'] or int(r['id'])>=32:continue
                assert r['w']=='1' and r['diff']=='0'
                d=cost[int(r['n']),int(r['T']),r['policy']]
                key=int(r['k']),int(r['id'])
                assert key not in d
                d[key]=int(r['updates'])
            clock=defaultdict(dict)
            for r in rows('bench'):
                if r['policy'] not in ['cert','suffix']:continue
                assert int(r['requests'])==192 and int(r['w'])==1
                t=clock[int(r['n']),int(r['T']),int(r['rep'])]
                assert r['policy'] not in t
                t[r['policy']]=int(r['ns']),int(r['checksum'])
            assert len(clock)==48 and len(cost)==12
            for (n,T,rep),t in sorted(clock.items()):
                c,s=t['cert'],t['suffix']
                assert c[1]==s[1] and rep in range(-1,7)
                def count(p):
                    d=cost[n,T,p]
                    assert set(d)=={(k,j) for k in range(3) for j in range(32)}
                    return 2*sum(d.values())
                out.writerow([model,n,T,rep,c[0],s[0],count('cert'),count('suffix'),c[1]])
def read():
    cells=defaultdict(list)
    with open('archive.csv') as f:
        for r in csv.DictReader(f):
            if int(r['rep'])>=0:cells[r['model'],int(r['n']),int(r['T'])].append(r)
    assert len(cells)==54
    return cells
def analyze(dest):
    entries=[]; flips=[0,0,0]; wins=0
    with dest.open('w',newline='') as f:
        w=writer(f,'model n T count_gap ns_gap cert_wins threshold_ns extra10 extra50 extra100')
        for k,rs in read().items():
            assert sorted(int(r['rep']) for r in rs)==list(range(7))
            assert len({(r['suffix_count'],r['cert_count']) for r in rs})==1
            y=[int(r['cert_ns'])-int(r['suffix_ns']) for r in rs]
            gap=sorted(y)[3]
            assert gap>0
            win=sum(t<0 for t in y)
            wins+=win
            u=int(rs[0]['suffix_count'])-int(rs[0]['cert_count'])
            threshold='inf'
            if u>0:
                entries.append(Fraction(gap,u))
                threshold=round(float(entries[-1]),7)
            preds=[]
            for j,x in enumerate((10,50,100)):
                pred=sum(t<x*u for t in y)>=4
                assert pred==(x*u>gap)
                flips[j]+=int(pred)
                preds.append(int(pred))
            w.writerow([*k,u,gap,win,threshold,*preds])
    print('Finite thresholds',len(entries),'median',median(entries),float(median(entries)),'ns/update')
    print('Median for all cells',float(sum(sorted(entries)[26:28])/2),'ns/update')
    print('Pair wins',wins,'of',54*7,'projected cell wins for +10/+50/+100 ns',flips)
    assert len(entries)==49 and flips==[11,24,34]
if __name__=='__main__':
    if len(sys.argv)>1:extract(Path(sys.argv[1]),Path('archive.csv'))
    analyze(Path('thresholds.csv'))
