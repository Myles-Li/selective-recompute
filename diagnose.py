"""Post hoc diagnostics only. Never used to tune a scheduling policy."""
from audit import encode, tick, D, np, csv, json, sys, Path, cases, itertools, ALPH

def diagnose(lines,file):
    p=np.loadtxt(file)
    x=np.array([[[ALPH.index(c) for c in s] for s in line] for line in lines])
    # The same alignment as in training, including zero values for marker characters.
    logits=p[20:50].reshape(10,3)[x].sum(2)
    def prob(x):
        a=np.exp(x-x.max(axis=-1,keepdims=True))
        return a/a.sum(axis=-1,keepdims=True)
    gate=prob(logits)
    pool=prob(p[:20].reshape(10,2)[x[:,:,:-1]].swapaxes(2,3))
    key,q=np.moveaxis(pool @ (x[:,:,1:,None]==np.arange(D)).astype(float),2,0)
    n=x.shape[1];beta,c=p[-2:]
    mask=np.tri(n,k=-1,dtype=bool)
    mask[0,0]=True
    raw=beta*(q @ key.swapaxes(1,2))
    raw2=beta*key.swapaxes(1,2)[:,None]
    pos=c*np.arange(n)/n
    first=prob(np.where(mask,raw+pos,-np.inf))
    allq=prob(np.where(mask[:,None],raw2+pos,-np.inf))
    # Restore the training-time soft state and gate, including row zero self-read.
    h=np.zeros_like(q)
    h[:,:,0]=1.
    for _ in range(n):
        val=first@h
        v=(val[:,:,None]@allq).squeeze(2)@h
        h=gate[:,:,:1]*q+gate[:,:,1:2]*val+gate[:,:,2:]*v
    op=logits.argmax(-1);op[:,0]=0
    immediate=q.argmax(-1)
    def sequential(style):
        # Same frozen parameters. Intervene only on the indicated stage.
        a=np.zeros_like(op)
        b=np.arange(len(x))
        def read(s,i):
            if style=='top':return a[b,s.argmax(-1)]
            z=np.maximum(1,np.floor(np.exp(s-s.max(1,keepdims=True))*2**20+.5))
            return (z[:,None]@np.eye(D)[a[:,:i]])[:,0].argmax(-1)
        for i in range(n):
            if not i:
                a[:,0]=immediate[:,0]
                continue
            offset=(np.zeros(n) if style=='flat' else pos)[:i]
            scale=n/12 if style=='sharp' else 1.
            u=read(scale*(raw[:,i,:i]+offset),i)
            v=read(scale*(raw2[b,0,u,:i]+offset),i)
            a[:,i]=np.choose(op[:,i],[immediate[:,i],u,v])
        return a
    return {'soft':h.argmax(-1),**{k:sequential(k) for k in ['original','flat','sharp','top']}}

def autopsy(lines,weights):
    # Run the unsafe two-index heuristic. Find a first defect with a jointly
    # decisive set of changes. Compare a single change at a time to the
    # *last evaluation* of the affected row, keeping all other inputs fixed.
    model=encode(lines,weights)
    op,imm,w=model
    n=op.shape[1]
    x=np.zeros_like(op)
    active=np.ones_like(op,bool)
    watch=np.full((*x.shape,2),-1)
    held=np.zeros((*x.shape,n),int)
    times=np.zeros_like(x)
    alive=np.ones(len(x),bool)
    for r in range(n):
        cand,sel=tick(model,x)
        err=(cand!=x)&~active&alive[:,None]
        for u,i in zip(*np.where(err)):
            j,k=watch[u,i]
            old=held[u,i];new=x[u]
            js=np.where(new[:i]!=old[:i])[0]
            if len(js)<2:continue
            def local(a):
                votes=w[u,i]@np.eye(D,dtype=int)[a]
                d=votes[0].argmax()
                return int(d if op[u,i]==1 else votes[d+1].argmax())
            assert local(old)==int(x[u,i]) and local(new)==int(cand[u,i])
            assert j not in js and k not in js
            single=[]
            for z in js:
                a=old.copy();a[z]=new[z]
                single.append(local(a))
            if len(set(single+[local(old)]))==1:
                return {'row':int(u),'instruction':int(i),'last':int(times[u,i]),'defect':r,
                        'watches':[int(j),int(k)],'input':lines[u],'old':old.tolist(),
                        'new':new.tolist(),'changes':js.tolist(),'solo':single,
                        'then':local(old),'now':local(new),'operation':int(op[u,i]),
                        'weights':w[u,i,:,:i].tolist()}
        alive&=~err.any(1)
        if not alive.any():break
        held[active]=np.broadcast_to(x[:,None],held.shape)[active]
        times[active]=r
        watch[active]=sel[active]
        new=np.where(active,cand,x)
        delta=np.pad(x!=new,((0,0),(0,1)))
        if not delta.any():break
        active=delta[np.arange(len(x))[:,None,None],watch].any(2)
        x=new

if __name__=='__main__':
    folder=Path(sys.argv[1])
    groups=[list(l) for _,l in itertools.groupby(cases('test'),lambda z:(z[0],z[1]))]
    with (folder/'diagnosis.csv').open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow('model n kind id variant correct diff'.split())
        for file in sorted(Path('models').glob('*.txt')):
            ref={}
            for r in csv.DictReader((folder/(file.stem+'-test.csv')).open()):
                if r['policy']=='dense' and r['n']==r['T']:
                    ref[int(r['n']),int(r['k']),int(r['id'])]=r['pred']
            for g in groups:
                for start in range(0,len(g),32):
                    batch=g[start:start+32]
                    res=diagnose([z[3] for z in batch],file)
                    for j,(n,k,i,text,y,*_) in enumerate(batch):
                        assert ''.join(ALPH[c] for c in res['original'][j])==ref[n,k,i]
                        for variant,data in res.items():
                            out.writerow([file.stem,n,k,i,variant,int(np.array_equal(y,data[j])),
                                           int(np.any(data[j]!=res['original'][j]))])
            print(file.stem,flush=True)
    failures={}
    for m in ['last43','line43','last31','line31','flat31','line17']:
        for g in groups[-3:]:
            for start in range(0,len(g),32):
                log=autopsy([v[3] for v in g[start:start+32]],Path('models',m+'.txt'))
                if log:
                    log.update(id=start+log.pop('row'),kind=g[0][1])
                    failures[m]=log
                    break
            if m in failures:break
    (folder/'joint.json').write_text(json.dumps(failures,sort_keys=True))
    print('Witnesses',list(failures))

