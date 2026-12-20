"""Shared tiny program learner. No dependency, source, or halting labels."""
import os
os.environ['OMP_NUM_THREADS']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
import sys, time, json
from pathlib import Path
D=4
ALPH='abcd>=?@._'
def bank(seed,n,B,kind=0):
    """Return text and private reference data. kind 1/2 are shifted grammars."""
    r=np.random.default_rng(seed)
    dst=r.integers(D,size=(B,n))
    dst[:,:D]=r.random((B,D)).argsort(1)
    op=r.choice(3,(B,n),p=[.17,.32,.51])
    op[:,:D]=0
    arg=r.integers(D,size=(B,n))
    if kind:
        op[:,-1]=2
        # No immediate first read. Indirect reads may still alias.
        arg[:,D:]=(dst[:,D-1:-1]+r.integers(1,D,(B,n-D)))%D
    if kind==2:
        # Stress several overwrites and many simultaneous continuations.
        op[:,D::4]=2
        dst[:,D+1::4]=dst[:,D::4][:,:dst[:,D+1::4].shape[1]]
    P=3+kind
    tok=r.integers(D,size=(B,n,P,2))
    tok[:,:,:,0]=r.integers(8,10,(B,n,P))
    tok[:,:,0,0]=4
    tok[:,:,0,1]=dst
    tok[:,:,1,0]=5+op
    tok[:,:,1,1]=arg
    tok=np.take_along_axis(tok,r.random((B,n,P)).argsort(-1)[:,:,:,None],axis=2)
    rows=np.arange(B)
    y=np.zeros((B,n),int)
    last=np.zeros((B,D),int)
    src=np.full((B,n,2),-1)
    for j in range(n):
        a=arg[:,j]
        p=last[rows,a]
        v=y[rows,p]
        q=last[rows,v]
        y[:,j]=np.choose(op[:,j],[a,v,y[rows,q]])
        src[:,j,0]=np.where(op[:,j]>0,p,-1)
        src[:,j,1]=np.where(op[:,j]>1,q,-1)
        last[rows,dst[:,j]]=j
    return tok.reshape(B,n,-1),y,src,op

def train(s,mode,out,steps=900):
    import torch as t
    from torch.nn import functional as F
    t.set_num_threads(1)
    t.manual_seed(s)
    t.use_deterministic_algorithms(True)
    start=time.perf_counter()
    # Bigram pooling over every adjacent character. No marker mask.
    pool=t.nn.Parameter(.1*t.randn(len(ALPH),2))
    gate=t.nn.Parameter(.1*t.randn(len(ALPH),3))
    gains=t.nn.Parameter(t.tensor([2.,0.]))
    opt=t.optim.Adam([pool,gate,gains],lr=.065)
    for it in range(steps):
        if it in (0,220,480):
            n={0:6,220:9,480:12}[it]
            x,y,*_=bank(1466+n,n,8192)
            x=t.from_numpy(x)
            y=t.from_numpy(y)
            pos=t.arange(n).float()/n
            mask=t.ones(n,n,dtype=t.bool).triu()
            mask[0,0]=False
        ix=t.randint(len(y),(96,))
        u=x[ix]
        att=pool[u[:,:,:-1]].softmax(2)
        # Character values outside the four-name alphabet map to zero.
        features=F.one_hot(u[:,:,1:],len(ALPH))[...,:D].float()
        key,q=(att.transpose(2,3)@features).unbind(2)
        g=gate[u].sum(2).softmax(-1)
        beta,c=gains.exp()
        bias=pos*(0 if mode=='flat' else c)
        def edges(queries):
            return (beta*(queries@key.transpose(1,2))+bias).masked_fill(mask,-t.inf).softmax(-1)
        w=edges(q)
        # Compute reusable score tables for all possible second queries.
        alt=beta*key.transpose(1,2)[:,None,:,:]+bias
        table=alt.masked_fill(mask[:,None,:],-t.inf).softmax(-1)
        h=t.zeros_like(q)
        h[:,:,0]=1.
        for _ in range(n-D+1):
            v=w@h
            z=(v.unsqueeze(2)@table).squeeze(2)@h
            h=g[:,:,0:1]*q+g[:,:,1:2]*v+g[:,:,2:]*z
        a=h.gather(-1,y[ix,:,None]).squeeze(-1)
        loss=-(a[:,-1] if mode=='last' else a).clamp_min(1e-12).log().mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
        with t.no_grad():
            gains.clamp_(-2.,5.)
        if it in (219,479,steps-1):
            print(json.dumps(dict(mode=mode,s=s,it=it+1,loss=loss.item(),
              acc=(h.detach().argmax(-1)==y[ix]).float().mean().item(),
              gains=gains.detach().exp().tolist(),seconds=time.perf_counter()-start)),flush=True)
    b,c=gains.detach().exp().tolist()
    # Publish simple text parameters in binary64 round-trip decimal.
    values=np.r_[pool.detach().numpy().ravel().astype(float),gate.detach().numpy().ravel(),b,0 if mode=='flat' else c]
    np.savetxt(out/(mode+str(s)+'.txt'),values,fmt='%.17g')

if __name__=='__main__':
    output=Path(sys.argv[1])
    output.mkdir(exist_ok=True)
    for mode in (sys.argv[2:] or ['line','last','flat']):
        for s in (17,31,43):
            train(s,mode,output)

