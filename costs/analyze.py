"""Rebuild the tables without scientific Python dependencies. Run from this directory."""
import csv,hashlib,io,sys,zipfile
from pathlib import Path
from statistics import median as med
from collections import defaultdict, Counter
from archive import read,analyze,writer

def stream(source,name):
    if isinstance(source,Path):
        with (source/name).open() as f:yield from csv.DictReader(f)
    else:
        with io.TextIOWrapper(source.open(name),encoding='utf8') as f:yield from csv.DictReader(f)
def tag(r):
    return r['model'],int(r['n']),int(r['T']),r.get('variant','dag'),int(r['width'])
def sid(r):
    return int(r['k']),int(r['id'])
def modes(v,w,full):
    if v in ('emit','simd'):ops=['cert','suffix','poll']+(['late','latepoll'] if w else [])
    elif v=='dag':ops=['demand','poll','suffix','reuse','smart']
    else:ops=['suffix','poll','reuse','smart','sweep']
    return ops+(['ordered'] if full else [])
def audit(source,output):
    arc=read()
    totals=defaultdict(Counter); check=Counter(); scalar={}; signature={}; compare={}
    failures=Counter(); changes=Counter()
    demand_savings=[]
    for f in ['emit','carry','layout','hold','dag','simd']:
        samples=Counter();seen=set()
        for r in stream(source,'raw1/audit-'+f+'-0.csv'):
            m,n,t,v,w=cell=tag(r)
            method=r['method'];k,i=sid(r)
            assert (m,n,t) in arc and 0<=k<3 and 0<=i<(192 if f in ('hold','dag') else 32)
            assert (f=='simd' and v=='simd' and w in (16,32) or f=='emit' and v=='emit' and w in (0,8,16,32,64) or
                    f=='carry' and v=='carry' and w in (16,32,64) or
                    f=='layout' and v in ('bank','pack') and w==64 or
                    f=='hold' and v=='carry' and w==16 or
                    f=='dag' and v=='dag' and t==5 and w in (16,32,64))
            who=(m,n,t,k,i)
            ident=cell,k,i,method
            assert ident not in seen
            seen.add(ident)
            samples[cell,method]+=1
            if f!='dag':
                assert scalar.setdefault(who,r['symbol'])==r['symbol']
                if method=='unsafe':
                    assert w==16 and v=='carry'
                    if f=='hold':
                        for key in ['all',('short' if t==5 else 'full'),('timing' if i<32 else 'rest')]:
                            failures[key,'total']+=1
                            failures[key,'final']+=int(r['wrong'])
                            failures[key,'any']+=int(int(r['first_bad'])>0)
                    continue
                assert not int(r['first_bad']) and not int(r['wrong']) and r['truth']==r['checksum']
            canon=who,w,('emit' if v in ('emit','simd') else 'carry')
            assert signature.setdefault(canon,r['checksum'])==r['checksum']
            if f=='hold' or i>=32:continue
            if method=='demand':
                demand_savings.append(compare[((m,n,t,'carry',w),k,i)]-int(r['affine']))
            if method in ('reuse','smart'):
                assert compare.setdefault((cell,k,i),int(r['affine']))==int(r['affine'])
            for col in ['rows','affine','groups','vec_only']:
                totals[cell,method][col]+=2*int(r.get(col,0))
            check[cell,method]+=2*int(r['checksum'])
        assert len(seen)=={'emit':132192,'carry':90720,'layout':57024,'hold':202176,'dag':46656,'simd':57024}[f],(f,len(seen))
        assert set(samples.values())=={576 if f in ('hold','dag') else 96}
    assert len(scalar)==31104
    with (output/'unsafe.csv').open('w',newline='') as f:
        wri=writer(f,'subset total any_bad final_bad')
        for subset in ('all','short','full','timing','rest'):
            wri.writerow([subset]+[failures[subset,c] for c in ('total','any','final')])
    print('Negative control',dict(failures))
    with (output/'counts.csv').open('w',newline='') as f:
        c=writer(f,'model n T variant width method rows affine groups vec_only checksum')
        for (cell,method),x in sorted(totals.items()):
            m,n,t,v,w=cell
            value=check[cell,method]%(1<<64)
            if v in ('emit','simd'):
                ref=arc[m,n,t][0]
                if w==0:assert value==int(ref['checksum'])
                if method!='ordered':
                    expected=int(ref[('cert' if method in ('poll','cert','latepoll') else 'suffix')+'_count'])
                    assert x['rows']==expected,(cell,method,x,expected)
                assert x['affine']==(0 if not w else 192*n if method.startswith('late') else x['rows'])
            if method=='ordered':assert x['rows']==192*n
            if v in ('bank','pack'):
                other=totals[(m,n,t,'carry',64),method]
                assert all(x[col]==other[col] for col in ('rows','affine','vec_only'))
            c.writerow([*cell,method,*[x[j] for j in ['rows','affine','groups','vec_only']],value])
            check[cell,method]=value
    assert len(compare)==25920 and len(demand_savings)==7776 and min(demand_savings)>0
    print('Exact cache-count pairs',len(compare),'demand savings checks',len(demand_savings))
    return totals,check
def combinations(source,output):
    errs={}
    for r in stream(source,'raw1/audit-hold-0.csv'):
        if r['method']=='unsafe':
            errs[tag(r)[:3]+sid(r)]=int(r['first_bad']),int(r['wrong'])
    counts=Counter()
    for r in stream(source,'raw1/combinations.csv'):
        key=r['model'],int(r['n']),int(r['T']),int(r['k']),int(r['id'])
        assert errs.pop(key)==(int(r['both_any']),int(r['both_final']))
        f,s,b=(int(r[k+'_final']) for k in ('flags','stop','both'))
        assert (f and not s)==int(r['flags_only']) and (s and not f)==int(r['stop_only']) and (s and f)==int(r['overlap'])
        for group in ['all','short' if key[2]==5 else 'full']:
            counts[group,f,s,b]+=1
    assert not errs
    with (output/'breakdown.csv').open('w',newline='') as f:
        w=writer(f,'horizon flags_wrong stop_wrong combined_wrong cases')
        for key,c in sorted(counts.items()):w.writerow([*key,c])
    print('Negative control overlap',dict(counts))

def diagnostics(output):
    def rows(file):return list(csv.DictReader((output/file).open()))
    cells=rows('cells.csv')
    with (output/'flips.csv').open('w',newline='') as f:
        wr=writer(f,'width build apparent_median negative history_pred zero_pred observed history_fp history_fn zero_fp zero_fn')
        cross=rows('crossings.csv')
        for w in (8,16,32,64):
            for i in (1,2):
                a=[r for r in cross if int(r['width'])==w and int(r['build'])==i]
                assert len(a)==54
                vals=[float(r['apparent_ns']) for r in a]
                edges=['predicted','new_base_pred']
                wr.writerow([w,i,round(med(vals),5),sum(x<0 for x in vals),
                  *[sum(int(r[j]) for r in a) for j in edges+['observed']],
                  *[sum(int(r[j])==fp and int(r['observed'])!=fp for r in a) for j in edges for fp in (1,0)]])
    paired=defaultdict(dict)
    for r in cells:
        if r['variant']=='emit' and r['method']=='cert' and r['control']=='suffix':
            paired[r['model'],r['n'],r['T']][int(r['build']),int(r['width'])]=int(r['gap_ns_block'])
    with (output/'repeat.csv').open('w',newline='') as f:
        wr=writer(f,'model n T first_both first_robust reversal count_w0 count_w8 count_w16 count_w32 count_w64')
        for k,z in sorted(paired.items()):
            widths=[0,8,16,32,64]
            nums=[sum(z[i,w]<0 for i in (1,2)) for w in widths]
            both=next((w for w,q in zip(widths,nums) if q==2),-1)
            stable=next((w for j,w in enumerate(widths) if min(nums[j:])==2),-1)
            reversal=any(q==2 and 0 in nums[j+1:] for j,q in enumerate(nums))
            wr.writerow([*k,both,stable,int(reversal),*nums])
    print('Both builds lose at zero then win by width 64',
          sum(int(r['count_w0'])==0 and int(r['count_w64'])==2 for r in rows('repeat.csv')))

def clocks(source,check):
    packed=defaultdict(dict)
    for build in (1,2):
        for panel in ('emit','carry','layout','dag','simd'):
            for r in stream(source,'raw%d/bench-%s-0.csv'%(build,panel)):
                m,n,t,v,w=cell=tag(r);rep=int(r['rep']);op=r['method']
                assert rep in range(-1,7) and int(r['requests'])==192
                actual='carry' if v=='dag' and op!='demand' else v
                assert int(r['checksum'])==check[(m,n,t,actual,w),op]
                slot=packed[build,cell,rep]
                assert op not in slot and op in modes(v,w,n==t)
                slot[op]=(int(r['ns']),int(r['cpu_tick'])*1e9/int(r['ticks_sec']),int(r['rank']))
    assert len(packed)==2*8*(54*12+27*3)
    for (build,cell,rep),slot in packed.items():
        m,n,t,v,w=cell
        k=len(modes(v,w,n==t))
        assert sorted(x[2] for x in slot.values())==list(range(k))
    return packed

def summarize(source,output,cost,check):
    blocks=clocks(source,check)
    arc=read()
    table=defaultdict(dict); stats=defaultdict(list)
    cells=sorted(set(cell for b,cell,r in blocks))
    def paired(i,c,a,b):
        pairs=[(blocks[i,c,j][a],blocks[i,c,j][b]) for j in range(7)]
        gap=[x[0]-y[0] for x,y in pairs]
        ratio=[y[0]/x[0] for x,y in pairs]
        clean=[x[0]-y[0] for x,y in pairs if all(z[1]>=.9*z[0] for z in (x,y))]
        return (med(gap),med(ratio),sum(x<0 for x in gap),len(clean),int(med(clean)<0) if len(clean)>=4 else -1)
    def times(i,c,a):
        return [blocks[i,c,j][a][0] for j in range(7)]
    with (output/'cells.csv').open('w',newline='') as f:
        wr=writer(f,'model n T variant width method control build method_us control_us gap_ns_block speedup wins clean clean_win')
        for cell in cells:
            m,n,t,v,w=cell
            if v in ('emit','simd'):
                contests=[('cert','suffix'),('poll','suffix')]
                if w:contests.extend([('cert','late'),('poll','latepoll'),('latepoll','late')])
            elif v=='dag':
                contests=[('demand',ctrl) for ctrl in ('smart','reuse','poll','suffix')]
            else:
                contests=[('poll','suffix'),('smart','reuse'),('smart','suffix'),('poll','reuse'),('reuse','suffix'),('smart','sweep')]
            if n==t:contests.extend([(a,'ordered') for a in modes(v,w,True) if a!='ordered'])
            for a,b in contests:
                vals=[]
                for build in (1,2):
                    result=paired(build,cell,a,b)
                    wr.writerow([*cell,a,b,build,med(times(build,cell,a))/192000,med(times(build,cell,b))/192000,*result])
                    vals.append(result)
                for h in ('all','short' if t==5 else 'full'):
                    stats[v,w,h,a,b].append(vals)
    with (output/'summary.csv').open('w',newline='') as f:
        wr=writer(f,'variant width horizon method control cells first second both neither both5 median1 median2 pair1 pair2 eligible_clean both_clean')
        for k,vals in sorted(stats.items()):
            eligible=[q for q in vals if min(x[4] for x in q)>=0]
            wr.writerow([*k,len(vals),*[sum(q[j][0]<0 for q in vals) for j in (0,1)],
                sum(max(x[0] for x in q)<0 for q in vals),sum(min(x[0] for x in q)>=0 for q in vals),
                sum(min(x[1] for x in q)>=1.05 for q in vals),
                *[round(med(q[j][1] for q in vals),6) for j in (0,1)],
                *[sum(q[j][2] for q in vals) for j in (0,1)],len(eligible),sum(all(x[4] for x in q) for q in eligible)])
    with (output/'crossings.csv').open('w',newline='') as f:
        wr=writer(f,'model n T width build apparent_ns predicted observed new_base_pred base_gap now_gap')
        for (m,n,t),rs in arc.items():
            old=med(int(r['cert_ns'])-int(r['suffix_ns']) for r in rs)
            saved=int(rs[0]['suffix_count'])-int(rs[0]['cert_count'])
            extra=int(rs[0]['suffix_count'])-n*192
            assert extra>0
            for i in (1,2):
                base=paired(i,(m,n,t,'emit',0),'cert','suffix')[0]
                for w in (8,16,32,64):
                    c=m,n,t,'emit',w
                    delta=paired(i,c,'suffix','late')[0]
                    y=paired(i,c,'cert','suffix')[0]
                    wr.writerow([m,n,t,w,i,delta/extra,int(delta*saved>old*extra),int(y<0),int(delta*saved>base*extra),base,y])
    with (output/'layout.csv').open('w',newline='') as f:
        wr=writer(f,'model n T variant width method build baseline_us layout_us ratio')
        for m,n,t,v,w in cells:
            if v not in ['pack','bank','simd']:continue
            for i in (1,2):
                for a in modes(v,w,n==t):
                    x=med(times(i,(m,n,t,'emit' if v=='simd' else 'carry',w),a))
                    y=med(times(i,(m,n,t,v,w),a))
                    wr.writerow([m,n,t,v,w,a,i,x/192000,y/192000,x/y])
    print('Matched timed method blocks',sum(len(v) for (i,c,r),v in blocks.items() if r>=0))

def main():
    output=Path(sys.argv[2] if len(sys.argv)>2 else 'rebuilt')
    output.mkdir(exist_ok=True)
    assert __debug__
    analyze(output/'thresholds.csv')
    raw=Path(sys.argv[1]) if len(sys.argv)>1 else Path('records.zip')
    src=raw if raw.is_dir() else zipfile.ZipFile(raw)
    costs,checks=audit(src,output)
    combinations(src,output)
    summarize(src,output,costs,checks)
    diagnostics(output)
    if len(sys.argv)==1:
        for p in Path('tables').glob('*.csv'):
            assert (output/p.name).read_bytes()==p.read_bytes(),p
        print('All distributed CSV tables match.')
if __name__=='__main__':main()
