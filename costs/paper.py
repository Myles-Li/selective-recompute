"""Regenerate the eight-page supplement. ReportLab 4.4.9 and the archived tables."""
import csv,statistics as st,sys
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor as C
from reportlab.platypus import Paragraph
from xml.sax.saxutils import escape
def rows(file):return list(csv.DictReader(Path('tables',file+'.csv').open()))
data=rows('summary')
def get(v,w,a,b,h='all'):
    return next(r for r in data if (r['variant'],r['width'],r['method'],r['control'],r['horizon'])==(v,str(w),a,b,h))
def number(v,w,a,b,h='all',col='both'):return int(get(v,w,a,b,h)[col])
cells=rows('cells')
def find(m,n,t,v,w,a,b,i):
    return next(r for r in cells if (r['model'],r['n'],r['T'],r['variant'],r['width'],r['method'],r['control'],r['build'])==(m,str(n),str(t),v,str(w),a,b,str(i)))
def f(x,n=3):return f'{float(x):.{n}f}'
ink=C('#102C39');main=C('#113F48');jade=C('#007369');gold=C('#A0441E')
slate=C('#395362');rule=C('#BCD3D3');light=C('#E7F2EF');sand=C('#F7EEE6')
paper=C('#FFFFFF')
W,H=595,842
x=50;b=W-x;span=b-x
pdf=Canvas(sys.argv[1] if len(sys.argv)>1 else 'supplement.pdf',pagesize=(W,H),invariant=1)
title='When does skipping a row pay?'
pdf.setAuthor('');pdf.setCreator('ReportLab');pdf.setTitle(title)
pdf.setSubject('Paired CPU tests of certified recurrent updates and alternative schedules')
def txt(u,v,s,size=10,face='Helvetica',color=ink,right=False):
    pdf.setFillColor(color);pdf.setFont(face,size)
    (pdf.drawRightString if right else pdf.drawString)(u,v,str(s))
def rect(u,v,w,h,c):
    pdf.setFillColor(c);pdf.rect(u,v,w,h,fill=1,stroke=0)
def line(y):
    pdf.setLineWidth(.6);pdf.setStrokeColor(rule);pdf.line(x,y,b,y)
def page(n,sub,heading):
    global y,num
    num=n
    txt(x,H-37,'SELECTIVE RECOMPUTE     /     EXPERIMENTAL SUPPLEMENT',8.5,'Helvetica-Bold',jade)
    txt(b,H-37,sub.upper(),8.5,'Helvetica-Bold',slate,True)
    line(H-49);line(48)
    txt(x,30,'Recurrent inference     /     1.1.0',8.5,'Helvetica',slate)
    txt(b,30,f'{n}    /    8',8.5,'Helvetica-Bold',jade,True)
    s=27 if n==1 else 23.5
    assert pdf.stringWidth(heading,'Times-Bold',s)<span
    txt(x,H-86,heading,s,'Times-Bold')
    y=H-102
def para(text,size=11.5,leading=15.3,gap=10,color=ink,face='Times-Roman',indent=0):
    global y
    obj=Paragraph(escape(text),ParagraphStyle('body',fontName=face,fontSize=size,leading=leading,textColor=color))
    _,h=obj.wrap(span-indent,1000);y-=h;obj.drawOn(pdf,x+indent,y);y-=gap
def small(text):para(text,9.1,12.3,10,slate,'Helvetica')
def head(s):
    global y
    y-=16
    txt(x,y,s,12,'Helvetica-Bold',jade);y-=7
def box(s):
    global y
    rect(x,y-33,span,33,light)
    assert pdf.stringWidth(s,'Times-Bold',12.5)<span-20
    txt(x+10,y-21,s,12.5,'Times-Bold',main);y-=45
def table(headers,body,widths,accent=(),size=9.3,ht=20):
    global y
    widths=[span*t/sum(widths) for t in widths]
    for i,row in enumerate([headers]+body):
        assert len(row)==len(widths)
        if i==0 or i in accent or i%2==0:rect(x,y-ht,span,ht,main if i==0 else light if i in accent else C('#F2F6F6'))
        u=x
        for j,(col,w) in enumerate(zip(row,widths)):
            face='Helvetica-Bold' if i==0 or i in accent else 'Helvetica'
            z=size if i else min(size,9.1)
            assert pdf.stringWidth(str(col),face,z)<w-9,(num,col,w)
            txt(u+w-6 if j else u+6,y-(ht+z*.72)*.5,col,z,face,paper if not i else main if i in accent else ink,j>0)
            u+=w
        y-=ht
    line(y);y-=10
def close():
    print('Page',num,'final y',round(y,1))
    assert y>=43,(num,y)
    pdf.showPage()

page(1,'Results',title)
para("A register tells a program where to look next. A correction can move that address. Should the system check which lines need to wake up, or just run everything after the first change?",14,18,12,main)
head('Abstract')
both=number('emit',64,'cert','suffix')
bothlate=number('emit',64,'cert','late')
a=number('carry',64,'poll','suffix');z=number('carry',64,'smart','reuse')
wins=sum(number('dag',w,'demand','smart') for w in (16,32,64))
para(f"We added matrix work to a frozen four-symbol executor [1]. At width 64, watching at most two sources beat eagerly updating the entire suffix in {both} of 54 settings in both timing runs. Letting the suffix defer its matrix work until the end reduced that count to {bothlate}. When vectors entered later steps, watching beat a plain suffix in {a} settings. Giving both the same one-step cache reduced that count to {z}. A local proof explains why both caches trigger exactly the same matrix calls, even when the schedules visit different rows.")
para(f"For five rounds and final outputs only, a backward pass over the requested dependencies beat cached polling in {wins} of 81 settings in both runs. Planning ahead works because the symbols control all routing. The added features are synthetic. These tests establish a cost boundary for this executor, with no claim about the quality or speed of language models.")
para("A suffix update revisits every line after the first change. A certificate inspects at most two change flags for a sleeping line. If those flags cannot guarantee correctness, the line stays active. The 54 settings combine nine checkpoints, three lengths and two stopping horizons.")
head('An example with changing addresses')
para("Consider line43, a trained checkpoint, on 96-line programs at five rounds and width 64. Every method must return all 96 final symbols and all 96 vectors. If an intermediate vector will be overwritten before anything reads it, even a perfectly correct update can be wasted.")
def chart():
    global y
    m='line43';u=96;t=5
    def v(op,i):
        r=find(m,u,t,'dag',64,'demand',op if op!='demand' else 'smart',i)
        return float(r['method_us' if op=='demand' else 'control_us'])
    txt(x,y-9,'FINAL-OUTPUT PANEL',8,'Helvetica-Bold',slate)
    txt(b,y-9,'MEDIAN MICROSECONDS PER REQUEST',8,'Helvetica-Bold',slate,True)
    y-=20
    for op,label in [('suffix','Continuous suffix'),('poll','Watch two sources'),('smart','Watch and reuse'),('reuse','Suffix and reuse'),('demand','Plan from outputs')]:
        for j,c in [(1,jade),(2,C('#7EA7A6'))]:
            val=v(op,j)
            rect(x+122,y-7-(j-1)*9,235*val/max(v('suffix',1),v('suffix',2)),7,c)
        txt(x,y-11,label,9.5,'Helvetica-Bold' if op=='demand' else 'Helvetica')
        txt(b,y-11,f'{v(op,1):.1f}    /    {v(op,2):.1f}',9.5,'Helvetica',ink,True)
        y-=25
chart()
small("Dark and light bars show runs 1 and 2. Each time includes text processing, routing, the vector calculation and output checksumming. This panel times all five controls together. Table 5 reports all widths and lengths.")
head('What to measure first')
para("Count expensive operations after both methods have used the same information. Then ask which intermediate values a consumer actually needs. These two checks changed the decision here.")
close()

page(2,'Archive','What the 67 ns estimate means')
para("The original experiment [1] timed small integer decisions. Its generic certificate implementation and specialized flag polling have the same visit counts but different overheads. The historical price calculation concerns only the generic version. We asked how expensive one extra operation would have to be before doing fewer row updates paid for tracking their sources.")
head('Reconstructing the matched comparison')
para("Each cell fixes a checkpoint, length n in {24, 48, 96} and horizon T in {5, n}. Nine checkpoints give 54 cells. A block runs programs 0 through 31 from each of three templates twice, for 192 requests. Counts from the 576-program quality test would describe a different population. We used the matching 96 programs, doubled the counts and kept the original block units.")
para("Within each block methods run in randomized order. The comparison includes scoring, table preparation, scheduling, row execution and the final checksum. We use the full request time. A second clock in the archive skips preparation and is excluded.")
para("The certificate controller won 22 of 378 individual pairs. Yet its median paired time difference was positive in every cell. The seven repetitions share the same inputs. We excluded the warm-up and kept the later, separately compiled timing panel out of this calculation.")
head('Proposition 1. A conditional price')
para("Let g be the median of the seven paired differences, each certificate time minus its corresponding suffix time. Let d equal suffix updates minus certificate updates per block. If every update in both schedules adds exactly c nanoseconds and nothing else changes, the new median gap is")
box("g - c d.     The certificate wins exactly when c d > g.")
para("Proof. Subtract the two augmented times in each pair. Each original difference decreases by the same signed amount c d, preserving order and ties. For d positive the crossing is g/d, with equality a tie. When d is zero or negative and g is positive, no nonnegative price suffices. Cross.shift through Cross.noGain check the integer arithmetic. Rational prices can be compared in common subunits.")
table(['Extra ns per update','0','10','50','100'],[['Projected wins out of 54','0','11','24','34']],[195,75,75,75,75])
head('Which median?')
para("In 49 cells d was positive. Their middle threshold is 80,775 / 1,199 = 67.36864 ns. Retaining five infinite thresholds gives 80.13977 ns for the entire panel. Neither value is a machine constant. The five nonpositive savings came from last17 at all three long horizons and line17 at the two longer lengths with T = n.")
para("For example, flat31 at n = T = 24 saved 2,398 updates in 192 requests and trailed by 161,550 ns per block. That cell supplies the finite median. We return to the same cell on page 5.")
small("The paired measurements are in archive.csv and tables/thresholds.csv. A price is hypothetical here. Width, implementation, output requirements and memory placement are empirical interventions on later pages.")
close()


page(3,'Operator','A vector can change silently')
para("The original model encodes shuffled pairs of characters into keys, a query and a choice of literal, direct read or indirect read. One wave updates all rows from the preceding wave. Each read returns the winner of an integer-weighted vote over earlier symbols. A second read uses the first winner as its address. Ties go to the smallest label. The first maximum score before rounding determines p. Its weight need not control the vote.")
head("Two workloads with the same symbol trajectory")
para("Every initial symbol is a, and every initial vector is zero. Each row i produces symbol z by the old rule and a vector of width w. E[i,z] is a fixed embedding. The matrix M is shared. The activation replaces negative coordinates with zero. Vectors have no path back to the symbol rule.")
box("Readout     ReLU(E[i,z] M)                    Carry     ReLU((E[i,z] + v[p]) M)")
para("Carry uses p from the last executed head. A literal adds zero. A weak vote still uses its largest-weight position for the vector, but the row must run again. In Readout we either compute the vector on every active update or delay it until all symbols are final. Both versions return identical final arrays. The deferred version is unavailable if intermediate vectors must be emitted.")
para("The synthetic, untrained matrix entries are integers from -15 to 15 divided by 16w. Embeddings use integers from -255 to 255 divided by 256. We use the C++ MT19937 stream seeded with 731 + w and reduce words modulo 31 and 511 respectively. Arithmetic is float32 in input order without contraction. These transformations perform actual output work. No accuracy benefit is assumed.")
head('A missed change in the second round')
para("In line43, length 24, template 0, program 0, row 5 reads rows 1 and 4 at the first update, using zero-based indices. Both symbols remain a. Row 4 acquires a vector. With scalar-only notification row 5 sleeps, leaving its first coordinate at 0.085449 instead of 0.079560. The final vector still differs at round five. The standalone example reconstructs this from text and weights.")
head('Table 1. Failures at width 16, all 31,104 evaluations')
table(['Ablation','Any bad wave','Wrong final vector'],[
    ['Symbol notifications, no early stop','27,470','21,332'],
    ['Full notifications, scalar stop','8,932','8,932'],
    ['Symbol notifications and scalar stop','28,491','23,513'],
    ['Full notifications and full stop','0','0']],[248,108,139],(4,))
small("All four schedules preserved the symbols. The two defects interact. Among 4,978 cases that recovered despite a bad wave, four cases on the same program failed under the stop-only ablation and recovered the final value when both defects were present. Checking only the final result misses earlier errors.")
close()

page(4,'Correctness','When two schedules do the same work')
para("A scheduled row can be cheap to inspect and expensive to project. Separate these decisions by recording a key. It contains the new symbol z, the index p and the entire input state at p. A literal uses z and an empty source. The source symbol is retained even though the projection only reads its vector. This conservative choice makes the cache test executable with one change flag per source.")
head('Proposition 2. Equal sets of projection calls')
para("Consider synchronous deterministic updates, with fixed per-row parameters and one key function per row. Each new state is a function of its key. Two schedules start from the same state. Each visits every row first. On a visit it produces the prescribed state and may install a set of sources whose values determine its entire key against arbitrary joint changes elsewhere.")
para("A skipped row must have a valid set from the preceding wave. It retains its output and source set, and no source in that set changed during that wave. Any new set is already listening for changes made in its installation wave. Both schedules project on the first wave and thereafter exactly on visits with a key different from the preceding wave's key.")
box("Both schedules produce the dense trajectory and project at the same rows and waves.")
para("Proof. Agreement with the preceding input on the installed set preserves its key. It also preserves the certificate, since every input agreeing on that set agrees with the original input there. Induction across skipped waves therefore preserves the prescribed output. Induction over the full state gives equality to the dense run. On this common trajectory a changed key forces a visit in either schedule. An unchanged key costs no projection even on a visit. This proves the claim.")
head("Why the two implementations qualify")
para("A suffix skips only rows whose earlier inputs did not change. In polling, a strict majority weight fixes each vote at that source's symbol. Keeping the first source stable fixes the address. Keeping the last source stable also fixes the vector. Failed certificates force a visit. A cache hit tests equal z, equal p and an unchanged full state at p. If the whole state is stable, additional rounds have no key changes. If only the last row changes, strict causality gives the same conclusion.")
para("The result counts logical per-row projections. Vectorized implementations can group them differently. Visits, scanning, branch prediction and packing can still cost different amounts. Equality of outputs alone is insufficient. Even a constant function can receive different keys.")
para("For a concrete instance, line43 at length 96 and five rounds requires 86,840 suffix visits versus 65,842 polling visits in a 192-request block at width 64. Both caches reduce that to exactly 63,396 projections. The observation matches the theorem even though many updates leave the symbol alone.")
small("Cross.Plan.lockstep proves the trajectory and pointwise statement. Cross.key_eq checks the cache test. Cross.indirect checks address selection. Cross.projected handles symbol preservation. These results assume the stated mathematical rules. The implementations are tested separately.")
close()

page(5,'Measured crossings','A wider row need not cost more')
para("Readout preserves the original visit counts and adds a matrix-vector product. Width zero removes the product. Even at zero, some results differ from the historical clocks. The new build has different surrounding code and permits AVX2. The runs also took place at different times.")
head('Table 2. Certificate versus eager suffix across 54 cells')
body=[]
for w in (0,8,16,32,64):
    r=get('emit',w,'cert','suffix')
    body.append([w,r['first'],r['second'],r['both'],r['both5'],f(r['median1']),f(r['median2'])])
table(['Width','Run 1','Run 2','Both','Both 1.05x','Ratio 1','Ratio 2'],body,[68,60,60,60,86,74,74],(5,))
small("Each win uses a strictly negative median of paired certificate minus suffix times. Ratios are suffix time divided by certificate time, paired within a block, then summarized by medians within and across cells. Both 1.05x requires a ratio of at least 1.05 in each run.")
para("Only 18 of the 42 repeated wins at width 64 were repeated losses at zero. The five cells with nonpositive historical savings lost in both runs at every tested width.")
head('Table 3. The historical median cell, flat31 at n = T = 24')
body=[]
for w in (0,8,16,32,64):
    r,s=[find('flat31',24,24,'emit',w,'cert','suffix',i) for i in (1,2)]
    body.append([w,f(r['method_us'],2),f(r['control_us'],2),f(r['speedup']),f(s['speedup'])])
table(['Width','Cert, us','Suffix, us','Ratio 1','Ratio 2'],body,[75,100,100,100,100],(3,5))
para("Times are run 1 medians in microseconds per request. On this one cell the certificate loses at widths 0 and 8, wins at 16, loses at 32 and wins at 64 in both runs. At 64, deferred suffix takes only 21.03 us and the ordered pass 16.59 us in run 1. Comparing only the two eager alternatives would give poor advice.")
head('Calibrating the price model')
para("For each cell, divide the median time of eager suffix minus deferred suffix by the extra projections beyond one per row. This apparent price includes implementation effects. It uses no certificate time at the new width. Across cells, run 1 medians are 47, 125, 70 and 243 ns in increasing width order.")
para("Applying each cell's price in run 1 to its historical gap predicts 24, 36, 25 and 41 wins. It misses 8, 3, 9 and 1 cell decisions respectively. Substitution of the fresh zero-width gaps still misses 7, 3, 9 and 2. This is an in-sample sensitivity check with shared suffix clocks. The price is not a prospective latency forecast.")
close()


page(6,'Strong controls','Which intermediate vectors matter?')
para("Carry feeds the vector into later rows. Deferring every projection to one final pass is no longer valid at five rounds. The suffix starts at the row after the earliest change. Polling checks two saved positions per row, using sentinels for literal and uncertified cases. Both read the previous state. Both can also reuse the last projection when the entire key agrees.")
head("Table 4. Carry, both horizons, 54 cells per width")
body=[]
for w in (16,32,64):
    for a,b0,label in [('poll','suffix','Plain'),('smart','reuse','Both cached')]:
        r=get('carry',w,a,b0)
        body.append([str(w)+'    '+label,r['first'],r['second'],r['both'],f(r['median1']),f(r['median2'])])
table(['Polling vs suffix','Run 1','Run 2','Both','Ratio 1','Ratio 2'],body,[152,63,63,60,78,78],(2,4,6))
para("At width 64, pooling one block from each cell gives 3,544,384 visits for suffix and 2,906,840 for polling. With caching both perform 2,257,886 projections. The same count equality holds per program in all 25,920 timed-input comparisons across widths and layout variants, including repeated configurations. The remaining time difference pays for control flow and data movement.")
head("Following final outputs backward")
para("An extra control first runs five scalar rounds, recording a recipe for each row's vector. A recipe stores the row, its label and a parent recipe from an earlier round, or the zero input. An identical consecutive recipe reuses its identifier. Mark all final recipes and their ancestors, then evaluate only the marked recipes in forward order. The same operation and embedding are applied to the same parent by induction on recipe order. Cross.marked formalizes this last argument given closure under parents.")
para("The control requires no intermediate outputs. Its five-round implementation reserves up to 481 vector slots, including zero. At width 64 it makes 405,862 projections across 27 blocks versus 955,284 for either one-step cache. All 7,776 program, model and width combinations on the timing subset use fewer projections with demand.")
head('Table 5. Demand against both caches, five rounds')
body=[]
for w in (16,32,64):
    left=get('dag',w,'demand','smart')
    right=get('dag',w,'demand','reuse')
    body.append([w,left['both']+' / 27',f(left['median1']),f(left['median2']),right['both']+' / 27',f(right['median1']),f(right['median2'])])
table(['Width','vs poll','Ratio 1','Ratio 2','vs suffix','Ratio 1','Ratio 2'],body,[52,70,70,70,78,70,70],(3,))
small("Wins must repeat. Ratios are control time divided by demand time. The separately built five-round panel remeasures the controls in the same blocks. At T = n, the one-pass ordered control wins all 81 Carry comparisons against cached polling in both runs. Strict causality gives the final result in one pass [1].")
close()

page(7,'Sensitivity','Width, working set and timing noise')
para("The case for skipping changes with code generation. In the timed readout functions of the first executable, disassembly showed scalar float multiplies at width 16 and packed multiplies at 32. A separate build explicitly groups eight outputs per AVX2 vector at both widths. The input summation order is unchanged. This rebuild can affect more than instruction selection.")
head('Table 6. Eager readout, explicit AVX2 and default code')
layout=rows('layout')
def ratios(var,w,a):
    return [st.median(float(r['ratio']) for r in layout if (r['variant'],int(r['width']),r['method'],int(r['build']))==(var,w,a,i)) for i in (1,2)]
body=[]
for w in (16,32):
    plain=get('emit',w,'cert','suffix')
    tuned=get('simd',w,'cert','suffix')
    body.append([w,plain['both'],tuned['both'],*[f(x) for x in ratios('simd',w,'suffix')]])
table(['Width','Default wins','AVX2 wins','Suffix ratio 1','Suffix ratio 2'],body,[75,105,105,105,105])
small("Wins compare certificate with suffix, requiring both runs out of 54 cells. Suffix ratios divide default time by explicit AVX2 time using medians from separate blocks. The default build also permits AVX2.")
head('Table 7. Carry at width 64, layout diagnostics')
body=[]
for val,lab in [('bank','Replicas'),('pack','Groups of four')]:
    for a,b0,label in [('suffix','reuse','Suffix'),('poll','smart','Poll')]:
        body.append([lab+' / '+label,*[f(x) for op in (a,b0) for x in ratios(val,64,op)]])
table(['Variant and schedule','Plain 1','Plain 2','Cached 1','Cached 2'],body,[164,73,73,89,89],(2,4))
para("Each ratio divides the original Carry median by the new median in a different block, summarized over 54 cells. A ratio above one favors the new layout. Replicas replace one 16 KiB matrix by 96 identical copies, indexed by row, for a 1.5 MiB allocation. Packing groups up to four active projections within a wave, handles leftovers singly and preserves the order of each dot product. Ordered execution stays scalar across rows.")
para("At width 16, the explicit AVX2 build has a faster median suffix and repeated certificate wins fall from 39 to 26. Both Carry variants have ratios below one throughout Table 7. Within each variant cached polling beats cached suffix in 10 of 54 cells in both runs. Neither variant has a cell where this advantage reaches 1.05x twice.")
para("The variants change the access pattern and opportunities for reuse. We did not measure DRAM traffic, isolate bandwidth or batch independent requests. The whole bank may fit in cache. The layout ratios are descriptive, without the within-block pairing used for controller comparisons.")
head("Timing safeguards")
r=get('carry',64,'smart','reuse')
small(f"One thread ran on virtual CPU 4 in Linux under WSL2. The host coordinated timing with other heavy tests but did not isolate other users, cooling or frequency. Dropping pairs where either process CPU time was below 90% of elapsed time leaves {r['eligible_clean']} cells with at least four pairs in each run for cached Carry at width 64. Polling wins both filtered medians in {r['both_clean']}. All headline results retain every block.")
close()


page(8,'Context','What the comparison establishes')
head('Relationship to existing work')
para("The original executor and integer certificates come from [1]. Self-adjusting computation already connects memoization with change propagation [2]. Build systems distinguish scheduling from rebuilding [3]. Demand-driven recomputation [4] and output-based dataflow pruning [5] motivate the backward control. Our equal-call statement is an elementary consequence of requiring both schedules to preserve a whole key. It does not assert minimal work for every valid algorithm.")
para("Delta networks [6] suppress recurrent activation updates. InkStream [7] narrows work on evolving graphs. Incrementally computable networks [8] change connectivity to maintain results after input edits. FlashLoop [9] and LoopDAS [10] study sparse work across loops. Cavs [11] batches dynamic neural graphs. We isolate a different comparison within one fixed computation, with directly checked intermediate states and a benchmark that lets the suffix exploit the same cache.")
head('Limits and reproducibility')
para("We use synthetic programs, frozen learned symbolic routing, four labels and a deterministic untrained feature transform. The measured outcome is agreement with full evaluation. Some reference predictions are wrong. The two runs use identical inputs and byte-identical executables rebuilt with the same compiler. Timings share hardware and data. They cannot establish general speedups, improved task accuracy or performance on a GPU.")
para("The host used an Intel Core i9-13900HX, GCC 13.3.0 and float contraction disabled. The README specifies reproduction and audit scope. All schedules pay for encoding, voting, branch preparation, notification and output checksumming as applicable. No timing includes disk reads, compilation, process startup, model training or loading fixed parameters. The reference recomputes votes and vector coordinates independently of the scheduling loops but shares the original encoding. Separate Python tests rebuild selected examples from text and parameters. OpenAI Codex assisted with research design, code, experiments, formalization, checks and writing. The question originated in the AI4Math project.")
head("References and project materials")
refs=[
 ("Selective Recompute (2026). When can a recurrent model safely skip a step? v1.0.0.","https://github.com/Myles-Li/selective-recompute/tree/v1.0.0"),
 ("Acar, Blume & Donham (2011). A consistent semantics of self-adjusting computation.","https://arxiv.org/abs/1106.0478"),
 ("Mokhov, Mitchell & Peyton Jones (2018). Build systems a la carte, Definition 2.1.","https://www.microsoft.com/en-us/research/wp-content/uploads/2018/03/build-systems-a-la-carte.pdf"),
 ("Hammer et al. (2014). Adapton. Composable, demand-driven incremental computation.","https://matthewhammer.org/adapton/adapton-pldi2014.pdf"),
 ("Abadi et al. (2016). TensorFlow. A system for large-scale machine learning.","https://arxiv.org/abs/1605.08695"),
 ("Neil et al. (2017). Delta networks for optimized recurrent network computation.","https://proceedings.mlr.press/v70/neil17a.html"),
 ("Wu, Li & Mitra (2023). InkStream. Incremental GNN inference on streaming graphs.","https://arxiv.org/abs/2309.11071"),
 ("Sharir & Anandkumar (2023). Incrementally-computable neural networks.","https://arxiv.org/abs/2307.14988"),
 ("Yang & Liu (2026). FlashLoop, v2. Lazy updates in looped transformers.","https://arxiv.org/abs/2609.29812v2"),
 ("Ding et al. (2026). LoopDAS. Delta-guided activation sparsity in looped language models.","https://arxiv.org/abs/2612.15005"),
 ("Zhang et al. (2017). Cavs. A vertex-centric programming interface for dynamic neural networks.","https://arxiv.org/abs/1712.04048")]
for i,(label,url) in enumerate(refs,1):
    y-=13.5
    assert pdf.stringWidth(label,'Helvetica',9.05)<span-28
    txt(x,y,f'[{i}]',8.8,'Helvetica-Bold',slate)
    txt(x+25,y,label,9.05,'Helvetica',jade)
    pdf.linkURL(url,(x+24,y-3,b,y+9),relative=0)
    y-=2
close()
pdf.save()
