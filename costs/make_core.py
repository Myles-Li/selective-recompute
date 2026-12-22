from pathlib import Path
text = Path('work.cpp').read_text(encoding='utf8')
assert text.count('int main(')==1
Path('core.hpp').write_text(text.split('int main(')[0],encoding='utf8',newline='\n')
