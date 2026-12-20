"""Run one stage in a fresh directory. No network calls. Python 3.10+."""
from pathlib import Path
import os,sys,subprocess,tempfile,zipfile,hashlib,shutil
p=Path(__file__).resolve().parent
os.chdir(p)
py=[sys.executable,'-B']
models=sorted(m.stem for m in Path('models').glob('*.txt'))
assert len(models)==9
def run(*args,out=None):
    print(' '.join(map(str,args)),flush=True)
    if out:
        with out.open('wb') as f:subprocess.run(args,stdout=f,check=True)
    else:subprocess.run(args,check=True)
def same(a,b):
    # Compare logical lines, tolerating Windows newlines on text output.
    assert a.is_file() and b.is_file(),(a,b)
    with a.open(encoding='utf8') as f,b.open(encoding='utf8') as g:
        for i,s in enumerate(f):
            assert s==g.readline(),(a,b,i+1)
        assert g.read()=='',(a,b)
def makebins(work):
    for name in ['engine','events']:
        run(os.environ.get('CXX','g++'),'-O3','-std=c++17','-ffp-contract=off','-Wall','-Wextra',name+'.cpp','-o',work/name)
def execute(action,out,work):
    makebins(work)
    for m in models:
        weight=Path('models',m+'.txt')
        grid=Path('config',m+'.cfg')
        test=Path('input/test.txt')
        def target(label):return out/(m+'-'+label+'.csv')
        if action=='predict':
            run(work/'engine',weight,'input/dev.txt','grid',out=target('dev'))
            run(work/'engine',weight,test,'test',grid,out=target('test'))
            run(work/'events',weight,test,'check',out=target('events'))
        else:
            run(work/'engine',weight,test,'bench',grid,'7','2',out=target('bench'))
            run(work/'events',weight,test,'bench',out=target('extra'))
    if action=='predict':
        run(*py,'select_grid.py',out,work/'cfg')
        for m in models:same(work/'cfg'/(m+'.cfg'),Path('config',m+'.cfg'))
def aggregate(out):
    run(*py,'aggregate.py',out)
    if (out/'line17-extra.csv').exists() and (out/'line17-events.csv').exists():
        run(*py,'dispatch.py',out)
def unpack(out):
    out.mkdir(exist_ok=False)
    with zipfile.ZipFile('evidence.zip') as archive:
        assert all(Path(n).name==n for n in archive.namelist())
        archive.extractall(out)
def main():
    if len(sys.argv)<2:raise SystemExit('choose check, predict, bench, aggregate, audit or unpack')
    mode=sys.argv[1]
    out=Path(sys.argv[2] if len(sys.argv)>2 else 'rerun').resolve()
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        if mode=='check':
            for line in Path('SHA256SUMS').read_text().splitlines():
                key,fn=line.split('  ',1)
                assert hashlib.sha256(Path(fn).read_bytes()).hexdigest()==key,fn
            fresh=work/'raw'
            unpack(fresh)
            for f in Path('tables').glob('*'):
                if f.suffix=='.csv':(fresh/f.name).unlink()
            aggregate(fresh)
            for f in Path('tables').glob('*'):same(f,fresh/f.name)
            run(*py,'witness.py',fresh)
            print('Checksums, archive tables and row witness passed.')
        elif mode=='unpack':unpack(out)
        elif mode in ['predict','bench']:
            out.mkdir(exist_ok=True)
            if (out/('line17-dev.csv' if mode=='predict' else 'line17-bench.csv')).exists():
                raise SystemExit('Choose a new output folder.')
            execute(mode,out,work)
            aggregate(out)
            if mode=='predict':
                same(out/'quality.csv',Path('tables/quality.csv'))
                same(out/'counts.csv',Path('tables/counts.csv')) if (out/'counts.csv').exists() else None
        elif mode=='aggregate':aggregate(out)
        elif mode=='audit':
            run(*py,'data.py',work/'input')
            for f in Path('input').glob('*.txt'):same(f,work/'input'/f.name)
            if not (out/'line17-test.csv').exists():unpack(out)
            run(*py,'audit.py',out)
            run(*py,'diagnose.py',out)
            run(*py,'witness.py',out)
            fresh=work/'old'
            unpack(fresh)
            for fn in ['dense.json','pairs24.json','pairs48.json','pairs96.json','joint.json','diagnosis.csv']:
                same(fresh/fn,out/fn)
        else:raise ValueError(mode)
if __name__=='__main__':main()

