"""Retain the exact v1 loop bodies and make the row method replaceable."""
from pathlib import Path
import hashlib
s=Path('engine.cpp').read_bytes()
assert hashlib.sha256(s).hexdigest()=='686d8a6050365741fc18438a8dea6633128f56c7a8484e515ad8c093d7426a60'
s=s.decode()
lhs='template<bool log>\nState run(Net& m'
assert s.count(lhs)==1
body=s.replace(lhs,'template<bool log, class Machine>\nState run(Machine& m')
assert body.count('template<bool log, class Machine>')==1
Path('generated.hpp').write_text(body,encoding='utf8',newline='\n')
