# Experimental record

## Fixed task

The four names are a, b, c, d. Each line has an opcode with a name, a destination with a name and one to three irrelevant marker-name pairs. The order of all pairs is randomized. In [learn.py](learn.py) the model sees overlapping adjacent characters, including characters across pair boundaries. The destination and query pools compete over every pair of neighbors. They share the one-hot name alphabet. The training objective never supervises their alignment. A predefined gate allows zero, one or two reads. Neither the architecture nor the controller is a general program learner.

The instruction itself fixes the first query after encoding. On a two-read instruction, the network's first winner is a name used to query the earlier keys a second time. The row may therefore change which source has maximal weight. The branch score cache stores at most four second-query tables per row and is billed when built. The scalar c is trained except in the position-free condition, where its term is zero. It favors later positions. The position-free control removes that order signal. All variants see the strict causal mask. Position zero is forced to a literal on deployment. Training uses its own position to avoid a fully masked attention row. The soft diagnostic restores that training rule. The initial state is a everywhere.

A process that knows the register semantics can solve the programs in one pass. Our question concerns reproducing the trained computation, even when the network fails. A row can read the prefix during a real update. A sleeping row retains its output and its source indices. It receives one change bit per distinct watched source, with the watch already installed for changes made in the current wave. There is no prefix scan by sleeping rows in the limited policies. The runtime can stop when the whole state is unchanged. This stop is global and terminal. It cannot wake a row.

## Material and selection

Training uses independent banks seeded at 1466 + n and a shared batch sequence within each training seed. On later rows the probabilities of literal, direct and indirect reads are 0.17, 0.32 and 0.51. Files in models/ store 20 pooling scores, 30 gate weights and two gains in that order. Three modes times three seeds give nine trained checkpoints. Training a model and choosing a schedule are separate costs. The logged training intervals sum to about 147.5 seconds in the original run. They exclude optimizer setup, saving and import time. Scheduling methods reuse each frozen checkpoint and require no further training.

[data.py](data.py) uses seeds 70000 + 10n + kind for development and 90000 + 10n + kind for evaluation. Lengths are 24, 48 and 96. Templates 0, 1 and 2 use one, two and three distractions. Kinds 1 and 2 exclude the last write as the direct first operand and force an indirect final read. Kind 2 adds extra repeated writes. We tested 48 development and 192 evaluation programs per length and kind. Both horizons and all checkpoints reuse these programs. Repetitions in timing do not increase the independent program count.

[select_grid.py](select_grid.py) takes the best development policy with at most 1% whole-output disagreement by mean row count. With 144 shared requests this permits one error. When no setting qualifies, least disagreement takes priority. Then prefer less work, followed by the smaller setting. Each configurable policy receives four settings and all data. Exact policies selected one warm-up round. Whole-request time is measured separately. No wall-clock speed is inferred from this development proxy. A different optimization objective might select a different operating point.

The paired bank uses seed 121000 + n and kind 1. It changes a single literal and checks dependencies by searching backwards in the original text. No model predictions affect admission. See [audit.py](audit.py) for the eligibility and exhaustive single-source checks. The six pair counts in each pairs file measure whole-program accuracy, final accuracy, ordered source match, match plus final accuracy, exact local influence set plus final accuracy, and the conjunction of all three final-row criteria. Each pair must pass on both sides. The leading-weight extraction and intervention audit run outside inference. Later changes of score sharpness and gate precision in [diagnose.py](diagnose.py) are exploratory comparisons against a different model. The diagnostic `top` in diagnosis.csv takes a maximum instead of a weighted vote. The scheduler `top` in quality.csv keeps the original vote and only changes the watch.

## Schedules

Every row runs on the first wave. The warm-up setting w makes the first w waves dense unless global quiescence permits termination. All integer votes use the same tie order across schedules. Work counts reflect executed updates. There is no charge-free call to the full model in the timed controller.

| Label | Decision |
|---|---|
| dense, sweep | All T rounds, or full rounds until quiescence |
| ordered | A single in-place forward pass, only offered when T = n |
| prefix, suffix | Invalidate all rows strictly after the earliest change, via flags or a contiguous loop |
| union | Watch every possible majority leader after deduplication. Fall back to prefix notification for a weak head |
| cert | Listen to the current strict majority writer of each read. Stay active on failed certification |
| pair | If needed, test the two leaders together as in Proposition 2. A repeated index leaves room for an extra writer |
| top | Watch the current maximum per read without checking the margin |
| first, second | Keep only one of the two sources. For a direct read both keep its single source |
| near, cold, mass | Listen to the nearest two positions, the initial leading writers, or the top two by summed attention across possible reads |
| stop | Freeze permanently on stability after warm-up |
| nested | Retain the floor of 75% of the previous active set after warm-up, preferring changed rows then lower indices |
| fixed | Dense for ceil(T w / 4) steps |
| symbolic | Interpret the known register language instead of scoring the frozen network |

The nested control adapts the previous-set idea from FlashLoop v2, Section 4.1. It is a categorical model analogue. The upstream method uses continuous change scores and includes other cache mechanisms. No code or published speed claim is reused.

In events.cpp, push maintains subscriber bitmaps and updates only the active indices. A register change can signal multiple listeners with one mask union. Pull probes two flag positions per row, using sentinel flags for constant or uncertified rows. Static subscribes to all majority writers, with forced updates for weak heads. Its fallback differs from union. Thus a win over static alone does not settle the comparison with union or suffix. Force masks and state-change masks take effect on the next wave. All three are compared with the actual dense states on every round in check mode.

## Reading the evidence

- In [quality.csv](tables/quality.csv), use chosen = 1 for the development selection. Extra rows retain the one-round diagnostic. Lost and fixed count full-correct to wrong and full-wrong to correct. Changed counts all sequence mismatches, bits counts mismatching symbols. The three test kinds share the same weights. There are no test labels in the controller.
- Logical reads count neural heads on ordinary updates. Probes count distinct monitored edges per row and transition, or prefix flags. Notes count notified rows, wake counts previously sleeping rows activated, forced counts forced next activations, moves counts changed symbols and joint counts waves with at least two changed symbols. Switches and switchwake measure second-index changes from a preceding evaluation under cert or top, including after sleep. Weak counts updates using any non-majority read, before possible refinement. Fields not instrumented for a policy are zero. In particular, ordered only reports update counts and suffix only reports updates and reads. Diagnostic zeroes do not measure free execution.
- In [counts.csv](tables/counts.csv), branchChanges counts push subscription replacements including initial installs. Publishes counts symbols sent to subscriber masks. Both are zero placeholders for pull. Inspect raw test and event CSVs in the archive for per-request records. A dash in pred means the reference prediction suffices. Inputs and case indices recover failed programs.
- In [timing.csv](tables/timing.csv) the first panel records min, median, max and mean microseconds per request, a separate hot-loop median and paired ratios. Hot preparation is paid outside that diagnostic only. For each round, 96 programs run twice in a block and order is shuffled across policies. Discard repetition -1. The initial panel uses seven retained blocks and the specialized panel [dispatch.csv](tables/dispatch.csv) uses eleven. A ratio is baseline time divided by method time, computed per block then summarized by median. Win counts count strictly positive savings. Use medians across cells as descriptive summaries. The two panels have separate binary builds and clocks.
- The main timer starts from an in-memory vector of text lines and includes encoding, attention scores, weight conversion, branch preparation, scheduling, row evaluation and output checksum. Flags, activation decisions and synchronous buffer swaps are inside the loop. No GPU, batch parallelism, disk input, compiler time or host process startup is charged. Each frozen request pays for its own model tables. Parameters are already loaded. The hot diagnostic is not an additive breakdown. Probes, notifications and stored indices describe logic, not physical reads or a monetary price.
- The primary network object reserves 194,312 bytes in the tested build for all policies. It is a fixed-capacity array sized for 96 lines, distinct from peak resident memory. A push mask uses two 64-bit words per publisher plus work masks, change buffers and the previous branch id. Pull uses two indices per row and two flag buffers with sentinels. These implementations are for bounded CPU tests. Dense table construction is quadratic in length. Results say nothing about accelerator throughput.
- [replication](replication/) retains the second timing tables. This is implementation sensitivity, not an independent training population. The first and second measurements use the same panel. Entry checks for the dense path compare output vectors and rolling hashes with a separate integer implementation. Native check mode directly compares every round for notified policies. There is no claim of formal source-code verification.

## Post hoc split

Run `python -B strata.py` to recompute the exploratory split in Section 1 from the two recorded timing panels. Define the subgroup retrospectively by 144/144 full-depth correct programs at development length 24. Four of nine checkpoints qualify. Each contributes three lengths at two horizons. The pooled suffix-to-polling ratio is the median of 24 per-cell paired medians. For the other five models, polling wins 7/15 short cells and 1/15 long cells in each panel. The four qualifying checkpoints share the same two seeds across two supervision modes. These are repeated evaluations on synthetic inputs, with limited evidence of generalization. The runtime never uses this split. A deployment comparison would also have to meet a useful accuracy target.

Additional policy settings or other machine loads may reverse near ties. The evidence supports a bounded rule for exact reuse and a counterexample to an unsafe rule. It does not establish optimal average billing, reliable learning for every seed, or better general language reasoning.
