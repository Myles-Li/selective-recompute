# When does skipping a row pay?

One line tells a program where the next line should look. A correction may move that address. Tracking two sources can save many row updates, yet the alternative can use exactly the same expensive matrix operations. This happens when **both schedules reuse the last result whenever the same conservative key recurs on the next wave**.

This supplement to [Selective Recompute v1.0.0](https://github.com/Myles-Li/selective-recompute/tree/v1.0.0) compares that cache with simpler scheduling and a final-output plan. The update includes a real float32 matrix product. In one workload it can be delayed. In another it supplies vectors to later steps. No delays or empty arithmetic loops are added. These are CPU experiments with synthetic data and frozen, learned four-symbol routing. Nothing here demonstrates more accurate inference or a general speedup for language models.

[Technical note](supplement.pdf) · [LaTeX](manuscript/paper.tex) · [Build instructions](manuscript/BUILD.md) · [Paired results](tables/summary.csv) · [Failures](tables/breakdown.csv) · [Proof extensions](Cross.lean) · [Source and license scope](SCOPE.md)

## Results in context

- The historical 67.37 ns per update is the median break-even price **among 49 cells saving work**. It assumes a constant added price and unchanged overhead. The other five cells save no updates. The median with all 54 cells, counting five infinite thresholds, is 80.14 ns. See [thresholds](tables/thresholds.csv).
- Readout evaluates a projection on every active update. The eager certificate schedule beats eager suffix in both runs in 42 of 54 cells at width 64. It never beats deferred suffix in both runs at any measured positive width. The deferred controller is suitable when only final arrays are requested.
- Carry lets the source vector affect future vectors. At width 64, polling beats suffix in both runs in 42/54 cells before adding the same cache and 9/54 after adding it. Projection counts coincide with the cache. The result concerns these implementations and these inputs.
- When only five-round final outputs are needed, building the scalar dependency graph first and computing just the required vectors wins in both runs against each cache in all 81 cells across widths 16, 32 and 64. This uses the fact that the vectors never change a routing decision. Full depth instead allows the one-pass ordered control.
- With explicit AVX2 at readout width 16, repeated certificate wins against eager suffix drop from 39 to 26. In Carry at width 64, replicating weights or grouping four row projections gives cached polling 10 repeated wins in 54 cells per layout. Neither layout has a cell with a repeated ratio of at least 1.05 for cached polling against cached suffix. The layout tests change memory access and opportunities for reuse. They do not measure DRAM bandwidth or concurrent request batching.
- At width 16 a deliberately unsafe controller both wakes and stops using symbols alone. The symbols match throughout all 31,104 evaluations. The vectors diverge in 28,491 trajectories and disagree at the end in 23,513. Stopping and notification are separately ablated. These counts pool repeated measurements of shared test programs across models and horizons.

## Verify without a compiler

From the package root use Python 3.10 or newer, with assertions enabled. The supplied files include the raw clocks. The following command verifies the manifest, rebuilds all ten CSV tables in temporary storage and reconstructs selected failures independently from raw inputs and parameters.

```sh
python -B verify.py
```

For just the small stale-vector example and the exceptional cancellations, run `python -B example.py`. To keep the tables use `python -B analyze.py` with a fresh `rebuilt/` directory. The quick check uses the Python standard library only. Allow 400 MB free for temporary data and the native tests. Numerical and timing reproducibility are separate.

## Rebuild the native programs

Use Linux x86-64 with AVX2, Python 3.10+ and GCC. We used GCC 13.3.0, C++17, `-O3 -mavx2 -ffp-contract=off`, one process and one virtual CPU at a time for timing. `CXX` can specify another compiler executable. Different floating-point libraries, randomization libraries and compilers may affect the results or audit ordering. All native commands expect the supplied, verified input files.

```sh
python3 -B run.py sample demo
python3 -B run.py audit study
python3 -B run.py timing study
```

- Sample builds the two main programs and an AVX2 diagnostic. It checks a long-program example panel and the five-round demand control against the archived audits.
- Audit uses an empty destination and runs all untimed comparisons. It includes the full width-16, nine-checkpoint, three-length, two-horizon comparison and the additional failure ablations. The full demand audit uses the three widths at five rounds. For other widths and layouts the synchronous tests use the timing subset.
- Timing consumes that audit directory. It runs both seeds in separately compiled programs, verifies checksums and regenerates summary tables from your clocks. Allow tens of minutes. For both steps in a fresh directory use `python3 -B run.py all experiment`. On Linux, prefix that command with `taskset -c 4` if CPU 4 is available and matches your intended affinity. Wall-clock samples are expected to vary.

The archived blocks were coordinated on a shared host, with formal timing serialized against other scheduled timing and GPU-heavy work. Light work and other CPU activity could continue. The replications use byte-identical rebuilt executables with different block orders. They do not constitute independent model training or hardware replication.

## Where the numbers come from

The consumer requests all final symbols and vectors. Only symbols control routing. Checkpoint loading and generation of the fixed embedding and matrix banks precede the clock. Each request starts from in-memory character lines. Encoding, score computation, all newly required branch tables, controller setup and operation, all executed matrix work, intermediate buffers and final checksumming are timed. Compilation, launch, disk I/O and training are outside the clock. No ground-truth labels or timing hints are supplied.

Each timing cell uses templates 0, 1 and 2 with IDs 0 through 31, each executed twice. Rep -1 warms up. For each of seven remaining blocks, the same requests are run for every method in randomized method order. The original and new paired comparisons each exclude warm-up. A win requires the median of paired method time minus control time to be strictly negative. Speedup divides control time by method time per block, then takes medians within cells and across cells. The two builds are reported separately. The 1.05 ratio and 90% process-time diagnostics are descriptive sensitivity checks. There was no selection of a winning cell for the headline counts.

| File or label | Meaning |
|---|---|
| [archive.csv](archive.csv) | Original v1.0.0 cert and suffix blocks, with twice the sum of matching per-request update counts. To check provenance, copy the package to a scratch directory and run `python -B archive.py /path/to/v1/evidence.zip` there. The script checks the original archive digest and regenerates both the extract and the historical thresholds. |
| [records.zip](records.zip) | New raw CSVs. raw1 has the per-program audits, combinations and run 1 clocks. raw2 has run 2 clocks. The two clock panels use the same audit data. |
| [cells](tables/cells.csv), [summary](tables/summary.csv) | Method and control, elapsed microseconds per request, paired gap in ns per block, ratios and wins. Clean excludes pairs in which either CPU time is less than 90% of wall time. A filtered cell needs at least four remaining pairs per run. |
| [counts](tables/counts.csv) | Visits, projections, batches or singleton calls and vector-only changes, summed for 192 requests. Only projections and checksums are instrumented for demand. It executes all five scalar rounds. Zero in an uninstrumented column means unreported. |
| [crossings](tables/crossings.csv), [flips](tables/flips.csv), [repeat](tables/repeat.csv) | Suffix-derived price at each positive readout width and extrapolations from the historical and new zero-width gaps. Negative estimated prices are kept. Repeat uses -1 if no tested width qualifies. A reversal records a win in both runs followed by zero wins at a larger tested width. |
| [layout](tables/layout.csv) | Same-schedule ratios between separate timing blocks. Bank changes the weight working set. Pack groups four simultaneous active projections, with a scalar row loop for leftovers and ordered. SIMD is an extra explicit AVX2 readout control. These ratios are not paired by repetition across builds or layouts. |
| [unsafe](tables/unsafe.csv), [breakdown](tables/breakdown.csv) | First and final divergence counts. Raw first_bad and *_any fields give one-based first failing waves or zero. Program positions, templates and IDs start at zero. |

### Schedule names

In [work.cpp](work.cpp), emit uses the v1 loop bodies from [engine.cpp](engine.cpp). [adapt.py](adapt.py) makes their row method replaceable. Cert uses the generic certificate scheduler and poll is the two-flag implementation. Late and latepoll produce terminal vectors after the suffix and polling symbol passes. Carry, bank and pack use the vector recurrence. Reuse caches projections on the suffix schedule. Smart uses that cache with polling. Sweep updates all rows until quiescence. Ordered computes each row once and is eligible only at full depth. The deliberately unsafe variant is excluded from timings. [ablate.py](ablate.py) isolates missed notifications from premature stopping.

[demand.cpp](demand.cpp) runs an additional panel with five rounds. It retains the scalar computation, builds recipes, marks the dependencies of the final outputs and projects only those vectors. It remeasures four controls in the same binary. The printed checksum covers every output element but can collide. Untimed audit code compares components directly with a dense two-buffer reference that executes full integer votes and scalar dot products. That reference shares encoding and the weight tables. [example.py](example.py) bypasses the C++ implementation on the selected cases. Audits use exact float value equality, including equality of signed zeros.

## Lean verification

Use Lean 4.36.0 with Std. Only the original [Watch.lean](Watch.lean) is imported by [Cross.lean](Cross.lean).

```sh
export LEAN_PATH=.
lean -j1 -o Watch.olean Watch.lean
lean -j1 -o Cross.olean Cross.lean
leanchecker -v Watch
leanchecker -v Cross
```

The [base log](proofs/base.log) covers 29 original declarations. The [supplement log](proofs/proof.log) covers 21 new declarations and kernel replay. The proofs concern deterministic mathematical rules and explicit assumptions.

| Claim | Declarations in Cross |
|---|---|
| Proposition 1, shifted middle and strict break-even in integer units | shift, difference, crossing, tied, noGain |
| Whole-key support from one or two reads | liftVote, literal, direct, indirect, currentKey, key_eq |
| Proposition 2, replay and identical calls for two whole-key caches | keyReplay, hit, sameWork, Plan.ready, Plan.idle, Plan.exactState, Plan.lockstep, outputOnly |
| Symbol projection and marked parent evaluation | projected, marked |

The marked-parent result assumes earlier parents, closure of the marked set and correct evaluation rules. The proof does not verify C++, construction of the recipe graph, floating-point compilation, the clock, the data files or the external publications. No independent peer review is implied.

## Paper and attribution

Rebuild the [paper](supplement.pdf) with `python -B paper.py rebuilt.pdf` using Python 3.11+ and Tectonic 0.17.0 from this directory. The wrapper checks the data behind the tables and chart before compiling. The [preprint edition](https://github.com/Myles-Li/selective-recompute/releases/tag/v1.1.1) retains the results, proofs and data from [v1.1.0](https://github.com/Myles-Li/selective-recompute/releases/tag/v1.1.0). Cite *When does skipping a row pay?*, Selective Recompute contributors, version 1.1.1 and the artifact location or digest. Original software and Lean source use the [MIT notice](LICENSE). Prose and tables, including the LaTeX manuscript content, use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as do original records to the extent rights apply. Indicate modifications and retain applicable notices. See [credits, scope and third-party exclusions](SCOPE.md).
