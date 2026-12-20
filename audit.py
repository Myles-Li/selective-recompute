"""Separate NumPy evaluator, replay checks and controlled paired interventions."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from data import cases
from learn import ALPH, bank, D, np
from pathlib import Path
import sys, csv, json, itertools, collections
Q=2**20
def parse(lines):
    # Reconstruct each operand by backward textual search, with no register file.
    vals=[]; parents=[]; kinds=[]
    for i,s in enumerate(lines):
        j=next(k for k,c in enumerate(s) if c in '=?@')
        v=s[j+1]; kind='=?@'.index(s[j]); pair=[]
        for _ in range(kind):
            q=next(l for l in range(i-1,-1,-1) if '>'+v in lines[l])
            pair.append(q);v=vals[q]
        vals.append(v);parents.append((pair+[-1,-1])[:2]);kinds.append(kind)
    return ''.join(vals),parents,kinds

def encode(batch,file):
    params=np.loadtxt(file)
    b,n=len(batch),len(batch[0])
    a=np.array([[[ALPH.index(c) for c in s] for s in row] for row in batch])
    logits=params[20:50].reshape(10,3)[a].sum(2)
    op=logits.argmax(-1);op[:,0]=0
    pooling=np.exp(params[:20].reshape(10,2)[a[:,:,:-1]])
    pooling/=pooling.sum(axis=2,keepdims=True)
    vectors=(a[:,:,1:,None]==np.arange(D)).astype(float)
    k,q=np.moveaxis(np.einsum("bntp,bntd->bnpd",pooling,vectors),2,0)
    beta,c=params[-2:]
    queries=np.concatenate([q[:,:,None],np.broadcast_to(np.eye(D),(b,n,D,D))],axis=2)
    s=np.einsum("bipd,bjd->bipj",queries,k)*beta+np.arange(n)/n*c
    left=np.tri(n,k=-1,dtype=bool);left[0,0]=True
    s=np.where(left[:,None],s,-np.inf)
    weights=np.where(left[:,None],np.maximum(1,np.floor(np.exp(s-s.max(axis=3,keepdims=True))*Q+.5)),0)
    return op,q.argmax(-1),weights.astype(np.int32)

def tick(model,x):
    op,imm,w=model
    values=np.eye(D,dtype=np.int32)[x]
    # Evaluate all branches, even the unused ones.
    totals=w.reshape(len(x),-1,x.shape[1])@values
    wins=totals.argmax(-1).reshape(*x.shape,D+1)
    a=w[:,:,0].argmax(-1)
    stage=wins[:,:,0]
    row,col=np.indices(stage.shape)
    b=w[row,col,stage+1].argmax(-1)
    y=np.choose(op,[imm,stage,wins[row,col,stage+1]])
    return y,np.stack((np.where(op>0,a,-1),np.where(op==2,b,-1)),axis=-1)

def trace(model):
    n=model[0].shape[1]
    x=np.zeros_like(model[0])
    code=np.zeros(len(x),dtype=np.uint64)
    mult=np.array([pow(5,i,2**64) for i in reversed(range(n))],dtype=np.uint64)
    factor=np.uint64(pow(5,n,2**64))
    stable=False
    for t in range(n):
        if not stable:
            nxt,src=tick(model,x)
            stable=np.array_equal(nxt,x)
            x=nxt
        code=code*factor+(x.astype(np.uint64)+1)@mult
        if t==4 or t+1==n:yield t+1,x,src,code.copy()

def strings(arr):
    return [''.join(ALPH[u] for u in row) for row in arr]

def paired(n,B=192):
    # Change only a literal, never the final instruction. Selection uses semantics alone.
    lines,_,_,_=bank(121000+n,n,8192,1)
    out=[];ix=[]
    for i,z in enumerate(lines):
        l=[''.join(ALPH[u] for u in row) for row in z]
        y,p,_=parse(l)
        a,b=p[-1]
        if a==b or '=' not in l[a]:continue
        for alt in 'abcd':
            if alt==y[a]:continue
            r=l.copy();j=l[a].index('=')+1;r[a]=r[a][:j]+alt+r[a][j+1:]
            y2,p2,_=parse(r)
            b2=p2[-1][1]
            if b2 in (a,b) or y2[b2]!=y[b2] or y2[b]!=y[b] or y2[-1]==y[-1]:continue
            out+= [(l,y,p[-1]),(r,y2,p2[-1])]
            ix.append([i,alt])
            break
        if len(ix)==B:return out,ix
    raise AssertionError('not enough pairs')

def pairs(z,files):
    out,ix=paired(z)
    logs={}
    for file in files:
        stats=[];bad=[]
        for start in range(0,len(out),32):
            rows,y,goal=zip(*out[start:start+32])
            model=encode(rows,file)
            _,x,_,_=list(trace(model))[-1]
            post,src=tick(model,x)
            assert np.array_equal(post,x)
            good=(np.array(strings(x))==y)
            final=np.array([r[-1] for r in strings(x)])==[l[-1] for l in y]
            pick=src[:,-1]
            match=(pick==np.array(goal)).all(1)
            # Substitute all three alternative values at each earlier position,
            # keeping every other input fixed. Compute last-row votes by deltas.
            op,imm,w=model
            w=w[:,-1]
            old=np.eye(D,dtype=np.int32)[x]
            votes=w@old
            affects=np.zeros_like(x,dtype=bool)
            j=np.arange(len(x))[:,None]
            for alt in range(D):
                changed=votes[:,None]+w.transpose(0,2,1)[:,:,:,None]*(np.eye(D,dtype=np.int32)[alt]-old)[:,:,None,:]
                hot=changed.argmax(-1)
                f=hot[:,:,0]
                value=np.where(op[:, -1:]==0,imm[:,-1:],np.where(op[:,-1:]==1,f,hot[j,np.arange(z),1+f]))
                affects|=value!=x[:,-1:]
            target=np.zeros_like(affects);target[j,np.array(goal)]=True
            genuine=(target==affects).all(1)
            h=np.stack([good,final,match,match&final,genuine&final,match&genuine&final],1)
            for i in range(0,len(h),2):
                v=h[i]&h[i+1]
                stats.append(v)
                if not v[-1]:
                    bad.append([ix[(start+i)//2],pick[i:i+2].tolist(),goal[i:i+2],v.astype(int).tolist()])
        logs[file.stem]={'counts':np.sum(stats,0).tolist(),'failures':bad}
    return {'eligible_indices':ix,'net':logs,'example':out[:2]}
def check(root,files):
    index={}
    for n,k,i,lines,y,src,ops in cases("test"):
        val,p,o=parse(lines)
        assert val==strings([y])[0] and np.array_equal(src,p) and np.array_equal(ops,o)
        index[n,k,i]=(lines,val,src,ops)
    report={}
    for file in files:
        entries={}
        with (root/(file.stem+'-test.csv')).open() as f:
            for r in csv.DictReader(f):
                if r['policy']=='dense':
                    entries[tuple(int(r[key]) for key in ('n','k','id','T'))]=r
        checked=0
        for (n,k),g in itertools.groupby(index,key=lambda key:key[:2]):
            group=list(g)
            srcgood=correct_hop=hops=0
            for start in range(0,len(group),32):
                keys=group[start:start+32]
                lines,val,src,ops=zip(*(index[key] for key in keys))
                model=encode(lines,file)
                for t,x,chosen,digest in trace(model):
                    for key,actual,truth,code in zip(keys,strings(x),val,digest):
                        r=entries[key+(t,)]
                        assert r['pred']==actual and int(r['base'])==int(actual==truth) and code==int(r['hash']), (file,key,t,r,actual,code)
                        checked+=1
                mask=np.asarray(ops)==2
                hops+=int(mask.sum())
                srcgood+=int(((chosen==np.array(src)).all(2)&mask).sum())
                correct_hop+=int(((model[0]==np.array(ops))&mask).sum())
            report[file.stem,n,k]=(hops,correct_hop,srcgood)
        assert checked==len(entries)==2*len(index)
        print(file.stem,checked,'matched dense trajectories',flush=True)
    return {str(k):v for k,v in report.items()}

if __name__=='__main__':
    d=Path(sys.argv[1])
    weights=sorted(Path('models').glob('*.txt'))
    assert len(weights)==9
    if len(sys.argv)<3 or sys.argv[2]=='dense':
        (d/'dense.json').write_text(json.dumps(check(d,weights),sort_keys=True))
    if len(sys.argv)<3 or sys.argv[2]=='pairs':
        for n in (24,48,96):
            log=pairs(n,weights)
            (d/('pairs%d.json'%n)).write_text(json.dumps(log,sort_keys=True))
            print(n,{k:v['counts'] for k,v in log['net'].items()},flush=True)

