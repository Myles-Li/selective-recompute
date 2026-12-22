"""Check the frozen files. Use Python without optimization."""
import hashlib,sys,subprocess as sp,zipfile,tempfile
from pathlib import Path
if not __debug__:raise RuntimeError('Assertions must be enabled')
manifest=Path('SHA256SUMS').read_text().splitlines()
seen=set()
for line in manifest:
    h,n=line.split('  ',1)
    assert n not in seen and Path(n).is_file()
    assert hashlib.sha256(Path(n).read_bytes()).hexdigest()==h,n
    seen.add(n)
print('Manifest OK',len(seen),flush=True)
for name,number in [('base',29),('proof',21)]:
    log=Path('proofs',name+'.log').read_text()
    assert 'sorry' not in log and 'replaying ' in log and 'error:' not in log
    assert sum(l.startswith("'") for l in log.splitlines())==number
with tempfile.TemporaryDirectory() as tmp:
    sp.run([sys.executable,'-B','analyze.py','records.zip',tmp],check=True)
    saved={s.name:s.read_bytes() for s in Path('tables').glob('*.csv')}
    assert saved=={s.name:s.read_bytes() for s in Path(tmp).glob('*.csv')}
sp.run([sys.executable,'-B','example.py'],check=True)
print('Tables and example verified. Native runs and Lean compilation are separate.')

