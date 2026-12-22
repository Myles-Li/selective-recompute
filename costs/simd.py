"""Generate a diagnostic AVX2 readout. Keep the primary programs unchanged."""
from pathlib import Path
s='#include <immintrin.h>\n'+Path('work.cpp').read_text(encoding='utf8')
def change(a,b):
    global s
    assert s.count(a)==1
    s=s.replace(a,b)
change('bank.template multiply<1>(&bank.embed[i][y],&out.v[i],i);', r"""
            __m256 a[W/8];
            for(auto& lane:a)lane=_mm256_setzero_ps();
            for(int k=0;k<W;k++){
                const __m256 x=_mm256_set1_ps(bank.embed[i][y][k]);
                for(int j=0;j<W/8;j++){
                    const __m256 w=_mm256_loadu_ps(&bank.banks[0][k][j*8]);
                    a[j]=_mm256_add_ps(a[j],_mm256_mul_ps(x,w));
                }
            }
            for(int j=0;j<W/8;j++)_mm256_storeu_ps(&out.v[i][8*j],_mm256_max_ps(a[j],_mm256_setzero_ps()));
""")
change('for(int w:{0,8,16,32,64})','for(int w:{16,32})')
change('RUN(0);RUN(8);RUN(16);RUN(32);RUN(64);','RUN(16);RUN(32);')
change('return variant==0?"emit"','return variant==0?"simd"')
Path('simd.cpp').write_text(s,encoding='utf8',newline='\n')
