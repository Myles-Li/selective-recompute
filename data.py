"""Create the public test inputs. Only raw text goes to neural inference."""
from learn import bank,ALPH
import sys
from pathlib import Path
def cases(phase):
    for n in [24,48,96]:
        for kind in [0,1,2]:
            b=48 if phase=="dev" else 192
            seed=(70000 if phase=="dev" else 90000)+n*10+kind
            x,y,src,op=bank(seed,n,b,kind)
            for i in range(b):
                text=[''.join(ALPH[u] for u in row) for row in x[i]]
                yield n,kind,i,text,y[i],src[i],op[i]
if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=True)
    for phase in ['dev','test']:
        with (out/(phase+'.txt')).open('w') as f:
            for n,k,i,text,_,_,_ in cases(phase):
                print(n,k,i,*text,file=f)

