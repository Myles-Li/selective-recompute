"""Build the English note with ReportLab 4.4.9. No external fonts or assets."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.colors import HexColor as C
from xml.sax.saxutils import escape
import sys
ink=C('#132933'); muted=C('#405965'); green=C('#006962'); rust=C('#973F22')
line=C('#AECAC7'); pale=C('#EAF3F1')
W,H=595,842; x=51; width=W-2*x
pdf=Canvas(sys.argv[1] if len(sys.argv)>1 else 'note.pdf',pagesize=(W,H),invariant=1)
pdf.setTitle('When can a recurrent model safely skip a step?')
pdf.setAuthor('')
pdf.setCreator('ReportLab')
pdf.setSubject('Certificates for adaptive reads and the cost of replay')
def put(a,b,s,size=10,f='Helvetica',color=ink,right=False):
    pdf.setFillColor(color);pdf.setFont(f,size)
    if right:pdf.drawRightString(a,b,s)
    else:pdf.drawString(a,b,s)
def rule(h):
    pdf.setStrokeColor(line);pdf.setLineWidth(.55);pdf.line(x,h,W-x,h)
def page(i,section,title):
    global y,num
    num=i
    put(x,H-38,'RECURRENT INFERENCE    /    RESEARCH NOTE',8.5,'Helvetica-Bold',green)
    put(W-x,H-38,section.upper(),8.5,'Helvetica-Bold',muted,True)
    rule(H-50)
    rule(49)
    put(x,32,'Selective recomputation     /     1.0',8.5,'Helvetica',muted)
    put(W-x,32,str(i)+'   /   8',8.5,'Helvetica-Bold',green,True)
    y=H-83
    put(x,y,title,21,'Times-Bold')
    assert pdf.stringWidth(title,'Times-Bold',21)<=width
    y-=17
def end():
    print(num,round(y-52,1),'pt remaining')
    if y<53:raise ValueError('overflow')
    pdf.showPage()
def para(s,small=False):
    global y
    sz=10 if small else 11.3
    sty=ParagraphStyle('body',fontName='Helvetica' if small else 'Times-Roman',fontSize=sz,
        leading=13.5 if small else 15.2,textColor=muted if small else ink)
    t=Paragraph(escape(s),sty)
    _,h=t.wrap(width,800)
    t.drawOn(pdf,x,y-h)
    y-=h+8
def sub(s):
    global y
    y-=15
    put(x,y,s,11,'Helvetica-Bold',green)
    y-=8
def eq(s):
    global y
    y-=18
    put(x+15,y,s,11.8,'Times-Italic',rust)
    assert pdf.stringWidth(s,'Times-Italic',11.8)<=width-18
    y-=11
def table(headers,rows,widths,highlight=()):
    global y
    y-=2
    assert sum(widths)==width
    for j,row in enumerate([headers]+rows):
        ht=20 if not j else 18
        y-=ht
        if j==0 or j in highlight:
            pdf.setFillColor(ink if not j else pale)
            pdf.rect(x,y,width,ht,fill=1,stroke=0)
        a=x
        for k,(v,w) in enumerate(zip(row,widths)):
            f='Helvetica-Bold' if not j or j in highlight else 'Helvetica'
            size=9.1 if j else 8.6
            assert pdf.stringWidth(str(v),f,size)<=w-10,(v,w)
            put(a+w-6 if k else a+6,y+6,str(v),size,f,
                C('#FFFFFF') if not j else (green if j in highlight else ink),k>0)
            a+=w
        if j:rule(y)
    y-=10
def cite(i,who,title,url):
    global y
    s=str(i)+'.  '+who+'    '+title
    sz=min(9.55,width/pdf.stringWidth(s,'Helvetica',1))
    assert sz>=8.3
    y-=11
    put(x,y,s,sz,'Helvetica',green)
    pdf.linkURL(url,(x,y-3,x+width,y+10),relative=0,thickness=0)
    y-=7


def figure():
    global y
    labels=['Read through a','Second address','Returned value','Watch set']
    pos=[x+1,x+127,x+257,x+371]
    y-=11
    for xx,label in zip(pos,labels):put(xx,y,label,9,'Helvetica-Bold',muted)
    for j,(state,addr,value,watch) in enumerate([('Before','c','b','a, c'),('After correction','d','a','a, d')]):
        y-=30
        color=green if j else ink
        for xx,label in zip(pos,[state,addr,value,watch]):
            put(xx,y,label,10.2,'Helvetica-Bold' if j else 'Helvetica',color)
        for xx in [x+95,x+210]:
            pdf.setStrokeColor(color);pdf.setLineWidth(1)
            pdf.line(xx,y+4,xx+16,y+4)
            pdf.line(xx+11,y+7,xx+16,y+4)
            pdf.line(xx+11,y+1,xx+16,y+4)
    y-=13
    rule(y)
    y-=14

page(1,'Overview','When can a recurrent model safely skip a step?')
para('A program reads a register and uses its value as the name of the next register to read. An early guess can send the second read to the wrong place. Once the guess changes, a sleeping instruction must wake up, read the new location and start listening to it. A failed notification can leave a consistent-looking but obsolete answer.')
sub('Abstract')
para('We study this failure in a finite-state recurrent model trained on shuffled text instructions. The model receives no dependence edges. A controller records at most two source indices when a local certificate succeeds. Otherwise it keeps the row active. We prove that this schedule reproduces every synchronous state, even under simultaneous changes. At one observed failure, the minimum number of watches for unconditional local reuse is exactly four. The bound concerns all joint replacements of that row’s inputs.')
para('The benefit depends on the comparison. In 31,104 model-program-horizon combinations, exact replay preserved both successful and failed predictions. For one final-answer model on 96-line programs, the controller made 122,297 updates against 493,363 for exact prefix invalidation. In a first implementation it still took more time. Specialized notification loops changed several rankings, and one ordered pass was faster in every long-horizon timing cell. We find no general speed advantage.')
para('One exploratory split matters. Four checkpoints got every 24-line development program right at full depth. Specialized two-source polling beat suffix execution in all 24 cells for that group in each of two measurements. The median suffix-to-polling ratios were 1.024 and 1.022. Yet at five rounds the same checkpoints solved only 87 of 2,304 evaluations on 96-line programs. We chose this split after seeing the results. These small timing differences leave the practical value uncertain.',True)
sub('A small example')
para('Suppose a contains c, c contains b and d contains a. An indirect read through a returns b. If a is corrected to d, the answer becomes a. Watching only c misses the correction. Watching a and c works for exact lookups, provided the next evaluation replaces c with d. For weighted reads even a writer with little weight can participate in a decisive group.')
figure()
sub('What this note adds')
para('The tools come from decision-tree certificates [1], change propagation [2] and watched supports [3]. We connect them to a learned two-read operator, extract a lower bound from a failed inference, formalize the reasoning, and test useful work against total time. We also specialize a known subset-sum obstruction [4] to strictly positive votes with an input-dependent second query.')
para('The task is synthetic. The architecture supplies name features, instruction boundaries and a two-hop computation. An external scheduler examines learned reads. Correctness relative to the model leaves its task errors intact. The experiment gives no evidence for automatic recovery of arbitrary dependence graphs.',True)
end()

page(2,'Model','A text program with changing addresses')
para('A program has n lines and four registers named a through d. Each line writes one symbol. The first four lines initialize the registers in random order. Later lines can set a literal, copy a register or dereference a register twice. All reads see the latest earlier write. This semantics generates labels and supplies a separate interpreter baseline.')
table(['Raw fragment','Meaning'],[['>b','Write register b'],['=c','Return the symbol c'],['?a','Return the contents of a'],['@a','Read a, then read the register it names'],['.d  or  _d','Ignore this pair']],[104,389])
para('A valid line such as “.d@a>b” is a shuffled string of fragments, with one destination and one operation. The network receives a flat sequence of characters per line. It has no parser that separates the operands. Marker characters, a known alphabet and line boundaries are informative. Names share a fixed four-dimensional one-hot code. Other characters map to zero.')
sub('Learned decisions')
para('For each of two pools, score every adjacent pair by a learned scalar for its first character. Normalize over all pairs with softmax and average the name code of the second character. This gives key K and query Q. A sum of learned three-vectors over characters chooses zero, one or two reads. The zero-read answer is the largest coordinate of Q. The first row always uses zero reads at deployment.')
eq('score(i, j, q) = beta (q · K[j]) + c j / n,     0 <= j < i.')
para('For each row, subtract the maximum score, exponentiate, multiply by 2^20, round half up and clamp below at one. The resulting positive integers weight a plurality vote over the previous round’s symbols. Ties select the smallest symbol. Query Q gives the first vote. For a second read the one-hot code of the first winner becomes the query. The effective address can thus change without any change to the instruction text. Table construction uses binary64. At n <= 96 each tally fits in a signed 32-bit integer.')
sub('What is frozen')
para('Training uses a differentiable mixture of the three paths, real-valued states and a mixture over second queries. Deployment discretizes the gate, intermediate winner and output. The reference uses the deployed rule at every position and every round. The soft network is a separate diagnostic. At inference the only variable shared across rounds at each row is one symbol. The sequence length is known at entry.')
sub('Cost and information')
para('The scheduler knows the horizon and the fixed parameters. It may use the current read weights when the row runs. While asleep the row supplies its last symbol. It cannot see future inputs, the true register graph, the full reference or an unmonitored prefix. Each watch carries only a changed bit. The runtime may terminate the whole request if no symbol changed. This global stop sends no new state to any row.')
end()

page(3,'Correctness','A contract for sleeping rows')
para('Write X[t] for all row states before update t, starting at the all-a vector. A fixed map F has one component f per row. The full trajectory is X[t+1] = F(X[t]). A set S certifies f at x when every y agreeing with x on S has f(y) = f(x). This is the standard certificate definition [1]. A row that can only hold its value in silence is safe against all such replacements exactly under this condition.')
sub('Proposition 1. Synchronous replay')
para('Run every row at t = 0. An evaluated row may install a certificate computed at its current input, or decline and remain active. The row must execute again at t+1 if any newly watched symbol changes from t to t+1. A sleeping row retains its state and the same watch. Extra executions are allowed. Under these rules every state equals the full synchronous state, for any number of rounds.')
para('Proof. After an evaluation the stored output is correct at that input. Between evaluations, silence leaves the input fixed on the watch set, even if other symbols change together. The same certificate remains valid because every completion still agrees with the original input on that set. Induction gives the full next-state equation at every row, then equality of trajectories. Installing the watch after processing the current wave of changes would leave a gap.')
sub('Proposition 2. A checkable one-read test')
para('Let K(c) be the weight of watched votes of class c. Let U be the total unwatched weight. With smaller indices winning ties, winner a survives all completions exactly when, for every rival b,')
eq('K(a) >= K(b) + U + 1[b < a].')
para('Proof. For rival b, giving it every free vote is both feasible and worst for a. Test the inequality for each b. In particular a writer with strictly more than half the total weight determines a read by itself.')
sub('Two reads')
para('Certify the first winner, then the second winner for that first result. Their union is sufficient because the second query stays fixed. This test may reject a safe final output if several queries all give that output. The basic controller uses one strict majority writer per read. The refined variant tests both chosen indices together using Proposition 2. Aliases count once. With a spare slot it tries the next heaviest source of an uncertified head. If certification fails the row stays active until a later check succeeds or the state stops changing globally.')
para('The guarantee has zero full-state error. It gives no worst-case saving. Keeping every row active is permitted. An uncertified heuristic can first depart only at a transition where its held value disagrees with the full update at a still-matching state.',True)
sub('Why update the watch itself?')
para('Take three independent bits with the first choosing between the other two. The selector and current data bit always suffice. At (0, 0, 1), separately flipping either watched bit changes the answer. Any watch fixed for every input must also include the other data bit, by considering selector one. This familiar decision-tree example separates a two-source dynamic watch from a fixed watch of three. It does not establish a timing advantage.')
end()

page(4,'Limits','What a small watch can miss')
sub('An observed row needs four watches')
para('Consider zero-based row 13 in line43, length 96, template 1, test program 98. The unsafe rule watches the largest-weight index of each current read. It last evaluated this row at t = 2 and first failed at t = 4. The states below give the 13 earlier symbols, encoded as 0 to 3.')
eq('old = 2333313030020,       new = 2333313333322.')
para('Using zero-based source indices, the first head puts 1,048,576 on source 6 and only 1,095 elsewhere, so both states route to head 3. The strongest source there is 11. Watching 6 and 11 misses the change of result from 2 to 3. None of the actual changes at positions 7, 9, 10 and 12 has this effect alone. Changing 9 and 10 together suffices.')
table(['Second vote at old input','8','9','10','11','Rest'],[
['Symbol','3','0','0','2','mixed'],['Weight','66,661','224,488','807,924','1,048,576','40']],[162,58,64,66,78,65])
para('Proposition 3. The minimum local certificate size is four. For necessity, separately set 6, 8 or 11 to zero. Each substitution changes the output. Hence all three indices must be watched. The joint substitution at 9 and 10 forces a fourth. For sufficiency watch 6, 8, 9 and 11. In the second vote, class 2 has 1,048,576 and the largest rival can reach only 224,488 + 807,963. Proposition 2 applies. This lower bound allows arbitrary simultaneous symbol replacements, including ones unreachable on the given program.')
para('In fact the stale run answers this entire program correctly. The full model makes errors and differs at six positions. Both facts are reproduced by witness.py. A trajectory mismatch and an error against ground truth answer different questions.',True)
sub('Two positive votes can encode a subset-sum test')
para('For positive integer weights with total W, write s for the sum on free one-bits. Pin two votes, a one of weight M + W + 1 and a zero of weight M + 2k, with M positive. A strict majority returns one exactly when s >= k. First use k = t for a positive target. If that vote is one, use k = t + 1 for the second vote. Otherwise use k = 0. The output is zero exactly at s = t. From all free bits zero, the two pins certify the output if and only if no subset sums to t.')
para('This realizes the subset-sum test of Bassan et al. [4] using only positive votes, changing just one pinned weight. Taking M >= 2(t+1)B bounds its largest-to-smallest ratio by 1 + 1/B for positive B. Adding a free vote W + 1 and raising the target by W + 1 preserves solvability and makes every single flip harmless. This construction uses variable bit width and is separate from the fixed scale of 2^20 in our tests.')
para('To see the last claim, any subset meeting the raised target must include the added vote because the original total is too small. Removing that vote recovers the original target. A single free vote cannot meet the raised target. Thus screening every one-position intervention can miss the only failure mode. A polynomial-size witness to failure is simply the changed vector. We use the reduction as a limitation on general verification, without claiming a new complexity classification.',True)
end()

page(5,'Experiment','How much of the address is learned?')
para('We train nine 52-parameter networks on the same synthetic banks. Each mode uses seeds 17, 31 and 43. Adam takes 900 steps at learning rate 0.065 with 96 samples per step. Each stage draws with replacement from 8,192 programs of length 6, 9 or 12 for 220, 260 and 420 steps. Training uses n - 3 iterations. No edge, trace of intermediate rounds or stopping label enters training.')
para('Line supervises the final symbol of every row. Last supervises only the last row. Flat has line supervision with the position term removed. Each training line has one distraction. We test at three unseen lengths, with one, two or three distractions. The latter templates exclude the preceding destination from the first query and end with indirection. The last template adds repeated overwrites. Each cell below uses 192 programs per template, or 576 shared programs per length.')
sub('Entire programs correct out of 576 at T = n')
table(['Weights','24','48','96','Soft 96','Pairs 24','Pairs 48','Pairs 96'],[
['Line 17',91,14,0,0,0,0,0],['Line 31',576,576,284,155,189,192,146],
['Line 43',576,576,555,233,188,192,189],['Last 17',87,12,0,0,0,0,0],
['Last 31',576,576,319,171,192,192,148],['Last 43',576,576,493,197,192,192,180],
['Flat 17',79,10,0,0,0,0,0],['Flat 31',119,20,1,3,0,0,0],['Flat 43',120,20,2,3,0,0,0]],
[93,46,46,46,65,65,66,66],[6])
para('Soft 96 restores the differentiable architecture, evaluated in binary64. Pairs use a separate denominator of 192 pairs per length. A highlighted checkpoint illustrates the costs on page 7. All seeds are included in the comparisons.',True)
sub('A paired test for indirect reads')
para('Use the first 192 qualifying programs from a fresh bank of 8,192 at each length. Change one earlier literal that determines the final pointer. Require two distinct data writers, distinct from the pointer writer, unchanged data values and different final answers. Selection uses program semantics alone. On both sides require the right last answer, the right ordered pair of maximum-weight writers, and exactly those two writers to be locally influential. We try every alternative symbol at every earlier row with all other states held fixed.')
para('This tests direct effects at the converged state. The probe is external and never controls replay. With final-only training two seeds pass all pairs at length 48, while the third passes none. Removing the position term from the four high-performing frozen models leaves each with only one correct program at length 96. Multiplying the score differences by eight in a post hoc diagnostic gives 357, 573, 382 and 529 correct in table order. That changes the model and still leaves errors.')
end()

page(6,'Controls','Exactness, accuracy and work')
para('Each checkpoint and program is evaluated for five rounds and for n rounds. Every scheduler sees the same model and initial state. Development uses 144 separate programs per length. We allow one through four initial full rounds for each configurable notification policy. Choose the fewest row evaluations among schedules with at most 1% empirical full-output disagreement. If none qualifies, minimize disagreement first. Break ties by work, then shorter warm-up. This is selection on development data, with no statistical guarantee on the test distribution.')
sub('Long horizon, 15,552 evaluations on 1,728 shared programs')
table(['Schedule','Correct','Differ','Lost','Regained','Updates'],[
['Dense',6834,0,0,0,'62,705,664'],['Stop on stability',1482,11640,5360,8,'3,350,031'],
['Nested',1741,11280,5101,8,'4,292,106'],['Fixed initial sources',2393,10148,4454,13,'3,558,045'],
['Static mass',2774,8427,4066,6,'3,718,747'],['Dynamic maxima',6681,5473,225,72,'3,250,100'],
['Certified',6834,0,0,0,'3,369,914'],['Refined',6834,0,0,0,'3,263,270'],
['All routes',6834,0,0,0,'3,211,274'],['Prefix / suffix',6834,0,0,0,'5,398,233'],
['Fixed depth',6834,3,0,0,'23,058,432'],['Ordered',6834,0,0,0,'870,912']],
[145,62,64,58,70,94],[7,12])
para('Differ counts any disagreement with dense. Lost and regained compare entire-program correctness against the interpreter. The two errors can cancel in total accuracy. More than two million next-row activations in Certified were forced by failed checks. The method does not always save work over listening to all potential routes.',True)
sub('What the alternatives do')
para('Stop freezes an unchanged row permanently. Nested keeps the most changed three quarters of the previous active set, rounding down with index tie breaks. It approximates the nested selection idea [5,6]. Static mass ranks writers by the sum of normalized head weights. All routes takes the union of up to five majority writers, reverting to prefix invalidation on weak heads. Prefix updates every row after the earliest changed index. Suffix implements that same rule as one contiguous loop. Fixed depth uses one to four quarters of the horizon, rounded up.')
para('At T = 5 the dense model answers 2,074 programs correctly. Certified preserves all predictions with 2,324,634 updates against 3,638,742 for prefix. Dynamic maxima disagree on 5,513 runs. For T >= n there is a stronger alternative. A row depends only on earlier rows. Row zero settles after one update and induction fixes row i by update i+1. A single left-to-right pass therefore gives the final result. It cannot in general reproduce an earlier snapshot.')
end()

page(7,'Cost','Where the saved work goes')
para('A request starts with text already in memory and ends with a consumed output vector. The clock covers learned parsing, scoring, integer conversion, cached branch construction, notifications, book-keeping and synchronization. Files, training and scoring against labels are outside the clock. One CPU thread ran C++17 on an i9-13900HX under WSL2, with GCC 13.3, -O3 and floating-point contraction disabled. Each timing panel repeats the first 32 programs per template twice. Timings reuse material and are descriptive.')
sub('Last 43 at n = T = 96')
table(['Policy','Updates','Request (us)','Range (us)','Hot loop (us)'],[
['Dense','5,308,416','161.14','157.15 to 164.16','49.15'],
['Stop at fixed point','780,384','120.49','118.73 to 122.53','11.78'],
['Prefix','493,363','119.63','119.08 to 126.28','11.93'],
['Suffix','493,363','116.84','115.66 to 123.21','7.78'],
['All routes','161,282','177.85','174.39 to 180.72','18.28'],
['Certified','122,297','120.79','120.14 to 125.16','12.77'],
['Refined','122,023','121.82','120.49 to 127.86','13.55'],
['Ordered','55,296','85.59','83.05 to 89.54','1.09'],
['Interpreter','n/a','4.42','4.29 to 4.69','n/a']],[114,81,96,112,90],[6,8])
para('Updates total all 576 programs. Times are microseconds per request on the smaller panel, with median and range over seven randomized blocks after warm-up. Hot timing excludes construction and precomputes all branches. It is a different protocol. The interpreter knows the language and solves the task directly.',True)
para('Certified made 873,594 logical change checks, received 63,539 row notifications and woke 37,450 sleeping rows. In 16,605 wake-ups the selected second writer changed. Weak reads forced another 3,462 next-row activations. Contiguous suffix execution needs no subscription table. Neural runs share a fixed-capacity 194,312-byte network object, with lazy fills. The event loop also needs its own arrays. Two indices per row describe the watch budget, not total storage.')
sub('Does specializing the dispatch loop reverse the result?')
para('After the first timing pass we tried a bitmap of subscribers per source and a specialized loop polling two change flags per row. Both use the same majority condition. For each checkpoint and length we take the median ratio of suffix time to method time over eleven randomized blocks. A ratio above one favors the method. There are 27 cells per horizon.')
table(['Method','T = 5 wins','Median ratio','T = n wins','Median ratio'],[
['Bitmap push','13 / 27','0.999','12 / 27','0.962'],
['Two probes','19 / 27','1.019','13 / 27','0.981']],[111,93,96,95,98])
para('A rebuild gives 11 and 10 wins for push, 19 and 13 for polling, with respective median ratios of 0.999, 0.962, 1.017 and 0.992. Both schemes trail ordered evaluation in all 27 long-horizon cells in both runs. The development split on page 1 is post hoc. We make no prediction for language models.',True)
end()

page(8,'Context','Prior work and reproducibility')
para('Certificate complexity [1] explains why a joint change can evade a test based on single flips. Self-adjusting computation [2] and watched literals [3] already propagate changes or maintain supports. In particular, the Element constraint in [3] involves indirect indexing. Our proof adapts this idea to exact synchronous rounds with a learned plurality operator. The hardness mechanism in [4, Appendix J] already tests an equality with two perceptrons. We encode that test with positive weights and a conditional second vote.')
para('FlashLoop [5] and SwiftLoop [6] select progressively smaller active sets. Recurrent cache replay [7], vision updates [8,9], adaptive revision [10] and channel deltas [11] give other ways to reuse computation. Our nested schedule is a controlled analogue, without their trained models, specialized kernels or system claims. Asynchronous graph updates [12] ask a distinct order-invariance question. Here every activation is aligned to the next synchronous wave.')
para('Dynamic slicing [13] records execution dependence. CodeFlow [14] and ND-Slicer [15] learn from control flow or dynamic traces. Variable binding [16] and recurrent pointers [17] also precede this experiment. Our evidence concerns a specific text interface and an external reuse policy. It leaves open reliable unsupervised discovery in general models, continuous-state error control and a net benefit at useful scale.')
sub('Primary sources   /   linked entries')

cite(1,"Kopparty (2020).","Boolean Function Complexity Measures, lecture 3.","https://www.math.toronto.edu/swastik/courses/rutgers/topics-S20/lec3.pdf")
cite(2,"Acar, Blume & Donham (2011).","A Consistent Semantics of Self-Adjusting Computation.","https://arxiv.org/abs/1106.0478")
cite(3,"Gent, Jefferson & Miguel (2006).","Watched Literals for Constraint Propagation in Minion.","https://sites.cs.st-andrews.ac.uk/people/ipg1/papers/CP06WatchedLiteralsPublishedVersion.pdf")
cite(4,"Bassan et al. (2025).","What makes an Ensemble (Un) Interpretable? Appendix J, Lemma J.2.","https://arxiv.org/pdf/2506.08216#page=35")
cite(5,"Yang & Liu (2026).","FlashLoop, v2, Section 4.1 and Appendix D.","https://arxiv.org/html/2609.29812v2")
cite(6,"Zhao, Wan & Chen (2026).","SwiftLoop, selective refinement in looped Transformers.","https://arxiv.org/pdf/2611.31481")
cite(7,"Licakova et al. (2026).","Architectures and KV Replay for Depth-Recurrent Language Models.","https://arxiv.org/html/2611.19446v1")
cite(8,"Dutson, Li & Gupta (2023).","Eventful Transformers, token gates and buffers.","https://arxiv.org/abs/2308.13494")
cite(9,"Lee et al. (2026).","HotSwap-VLM, dynamic visual token reactivation.","https://arxiv.org/html/2612.24366v1")
cite(10,"Kahardipraja, Madureira & Schlangen (2023).","TAPIR, adaptive revision.","https://arxiv.org/abs/2305.10845")
cite(11,"Ding et al. (2026).","LoopDAS, delta-guided activation sparsity.","https://arxiv.org/pdf/2612.15005")
cite(12,"Dudzik et al. (2024).","Asynchronous Algorithmic Alignment With Cocycles, Proposition 3.1.","https://proceedings.mlr.press/v231/dudzik24a.html")
cite(13,"Agrawal & Horgan (1990).","Dynamic Program Slicing.","https://www.cs.purdue.edu/homes/xyzhang/fall07/Papers/p246-agrawal.pdf")
cite(14,"Le et al. (2024).","CodeFlow, program behavior prediction with dynamic dependencies.","https://arxiv.org/abs/2408.02816")
cite(15,"Yadavally, Li & Nguyen (2024).","Predictive Program Slicing via Execution Knowledge-Guided Dynamic Dependence Learning.","https://aashishyadavally.github.io/assets/pdf/pub-fse2024.pdf")
cite(16,"Wu, Geiger & Milliere (2025).","How Do Transformers Learn Variable Binding in Symbolic Programs?","https://proceedings.mlr.press/v267/wu25j.html")
cite(17,"Wang, Chang & Hahn (2026).","PoFormer, recurrent pointer addressing for length generalization.","https://arxiv.org/pdf/2612.19518")
sub('Artifact and disclosure')
para('Watch.lean checks the propositions and the integer witness using Lean 4.36.0. The neural execution, timing and transfer of recorded weights into the theorem have separate tests. Run python -B study.py check for the archive and see the README for the full experiment. OpenAI Codex assisted with design, implementation, proofs, review and drafting. All data are synthetic. These are internal replications, without external peer review.',True)
end()
pdf.save()
