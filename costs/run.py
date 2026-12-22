"""Drive the native experiment in an empty folder. Input files are trusted project data."""
from pathlib import Path
import os,subprocess as sp,sys,csv,zipfile,io,shutil,hashlib
assert __debug__
root=Path.cwd()
mode=sys.argv[1] if len(sys.argv)>1 else 'sample'
dest=Path(sys.argv[2] if len(sys.argv)>2 else 'native-output').resolve()
assert mode in ('sample','audit','timing','all')
def run(cmd,target=None):
    print(*cmd,flush=True)
    if target:
        with target.open('wb') as f:sp.run(cmd,check=True,stdout=f)
    else:sp.run(cmd,check=True)

def same_rows(expected,result):
    with zipfile.ZipFile(root/'records.zip') as z:
        if mode=='sample':
            old=set()
            for n in expected:
                with io.TextIOWrapper(z.open('raw1/'+n)) as f:
                    for line in f:
                        if (n!='audit-dag-0.csv' and line.startswith('line43,96,')) or (n=='audit-dag-0.csv' and line.split(',')[4].isdigit() and int(line.split(',')[4])<32):
                            old.add(line.rstrip())
            new=set(result.read_text().splitlines()[1:])
            assert old==new,(len(old),len(new))
        else:
            data=z.read('raw1/'+expected[0])
            assert data==result.read_bytes(),expected
    print('Verified',result.name)

def build():
    run([sys.executable,'-B','adapt.py'])
    run([sys.executable,'-B','make_core.py'])
    run([sys.executable,'-B','simd.py'])
    units=['work','demand','simd']
    if mode in ('audit','all'):
        run([sys.executable,'-B','ablate.py'])
        units.append('ablation')
    for unit in units:
        run([os.environ.get('CXX','g++'),'-O3','-mavx2','-std=c++17','-ffp-contract=off','-Wall','-Wextra',unit+'.cpp','-o',unit])
        print(unit,hashlib.sha256(Path(unit).read_bytes()).hexdigest(),flush=True)
def audit():
    raw=dest/'raw1'
    families=['smoke'] if mode=='sample' else ['emit','carry','layout','hold']
    for f in families:
        out=raw/('audit-'+f+'-0.csv')
        run(['./work','audit',f,'39107','7','0','1'],out)
        names=['audit-'+k+'-0.csv' for k in (['emit','carry','layout'] if f=='smoke' else [f])]
        same_rows(names,out)
    out=raw/'audit-dag-0.csv'
    run(['./demand','audit','39071','7','test' if mode=='sample' else 'all'],out)
    same_rows([out.name],out)
    if mode!='sample':
        out=raw/'audit-simd-0.csv'
        run(['./simd','audit','emit','39011','7','0','1'],out)
        same_rows([out.name],out)
        out=raw/'combinations.csv'
        run(['./ablation'],out)
        same_rows([out.name],out)
def timing(j):
    raw=dest/('raw'+str(j))
    for f in ('emit','carry','dag','layout'):
        cmd=['./demand','bench',('39071','75513')[j-1],'7','test'] if f=='dag' else [
            './work','bench',f,('39107','81527')[j-1],'7','0','1']
        run(cmd,raw/('bench-'+f+'-0.csv'))
    run(['./simd','bench','emit',('39011','85612')[j-1],'7','0','1'],raw/'bench-simd-0.csv')
def stage(j):
    home=dest/('build'+str(j))
    home.mkdir()
    for folder in ('models','input'):shutil.copytree(root/folder,home/folder)
    for name in ('adapt.py','engine.cpp','work.cpp','demand.cpp','ablate.py','make_core.py','simd.py'):
        shutil.copy2(root/name,home/name)
    os.chdir(home)
    build()
if mode=='timing':
    assert (dest/'raw1/combinations.csv').is_file()
    assert not (dest/'raw1/bench-emit-0.csv').exists()
    os.chdir(dest/'build1')
else:
    dest.mkdir(parents=True,exist_ok=False)
    (dest/'raw1').mkdir()
    stage(1)
    audit()
if mode in ('timing','all'):
    timing(1)
    (dest/'raw2').mkdir()
    stage(2)
    timing(2)
    os.chdir(root)
    run([sys.executable,'-B','analyze.py',str(dest),str(dest/'tables')])

