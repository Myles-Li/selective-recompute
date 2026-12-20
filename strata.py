"""Post hoc split of the two timing panels by development accuracy."""
import csv,statistics,io,zipfile
from pathlib import Path
def examine(base):
    rows=list(csv.DictReader(Path(base,'dispatch.csv').open()))
    for horizon in [5,None]:
        for group in [perfect,models-perfect]:
            r=[x for x in rows if x['policy']=='pull' and x['model'] in group and
               x['T']==(str(horizon) if horizon else x['n'])]
            v=[float(x['suffix']) for x in r]
            assert len(v)==3*len(group)
            if horizon is None:assert all(float(x['ordered'])<1 for x in r)
            print(base,horizon or 'n','perfect' if group==perfect else 'other',
                  sum(q>1 for q in v),'/',len(v),round(statistics.median(v),5))
    a=[float(x['suffix']) for x in rows if x['policy']=='pull' and x['model'] in perfect]
    print('Combined',sum(x>1 for x in a),'/',len(a),statistics.median(a))
if __name__=='__main__':
    models={f.stem for f in Path('models').glob('*.txt')}
    perfect=set()
    with zipfile.ZipFile('evidence.zip') as archive:
        for m in sorted(models):
            with archive.open(m+'-dev.csv') as f:
                t=[int(r['base']) for r in csv.DictReader(io.TextIOWrapper(f)) if r['n']==r['T']=='24' and r['policy']=='dense']
                assert len(t)==144
                if all(t):perfect.add(m)
    print('All correct on development length 24',sorted(perfect))
    for base in ['tables','replication']:examine(base)
    for n in ['24','48','96']:
        rows=[r for r in csv.DictReader(Path('tables/quality.csv').open()) if
            r['model'] in perfect and r['policy']=='dense' and r['n']==n and r['T']=='5']
        print('Short test',n,sum(int(r['base']) for r in rows),'/',sum(int(r['requests']) for r in rows))

