# Selective recomputation in a recurrent model

A line reads a register to find out which register to read next. A later correction can change both the answer and its source. A sleeping line that keeps listening to the old source can miss the correction.

**Can skipping a line save time?** If the next line needs its answer, skipping it can be wrong. If the answer gets overwritten before anyone reads it, even a correct update can waste work. The [original study](note.pdf) asks which lines may safely sleep. The [cost supplement](costs/supplement.pdf) measures what those decisions cost when a line also computes a vector.

[Preprint edition v1.1.1](https://github.com/Myles-Li/selective-recompute/releases/tag/v1.1.1) includes editable LaTeX and data checks for [the study](manuscript/BUILD.md) and [the supplement](costs/manuscript/BUILD.md). The measurements and proofs are unchanged.

## When does skipping a row pay?

We added real matrix operations to the same frozen program executor. A simple alternative updates every line after the first change. We gave it the same chance to reuse its previous results as the controller that watches individual sources.

| CPU comparison | Settings won in both runs |
|---|---:|
| Watch sources vs update the suffix, 64-dimensional recurrent vectors | 42 of 54 |
| Same comparison with both sides reusing the last result for each unchanged key | 9 of 54 |
| Trace backward from the final outputs vs either cached method, five rounds, widths 16, 32 and 64 | 81 of 81 against each |

The [cache proof](costs/Cross.lean) explains why the first advantage largely disappears. When a skipped row retains its entire input key and both schedules cache on that same key, they perform the costly projections at exactly the same rows and rounds. They can still spend different amounts of time finding those rows.

For five rounds, we can first work out where each line reads, then compute just the vectors needed by the final answers. This works because only the symbols determine the addresses. At full depth, one ordered pass is a stronger control. The experiments use synthetic inputs on a single CPU thread. They establish neither GPU performance nor a speedup for language models.

[Run the supplement](costs/README.md) · [Inspect paired results](costs/tables/summary.csv) · [See a missed change](costs/example.py) · [Original cost release v1.1.0](https://github.com/Myles-Li/selective-recompute/releases/tag/v1.1.0)

From a clone, run the following with Python 3.10 or newer. In the standalone supplement archive, start in the extracted folder and omit the first line.

```sh
cd costs
python -B verify.py
```

This checks the supplement manifest, rebuilds ten tables from the stored measurements and replays selected failures. The [native and Lean instructions](costs/README.md) cover compilation, fresh experiments and proof checking.

## Which lines may sleep?

The original study tests a small learned program executor without supplied dependency edges. **Two watched sources suffice when both reads pass a local test. Otherwise the row keeps running.** In a 96-line test program, changing two earlier symbols together flips a result even though changing either one alone has no effect. At that step, holding the result through all possible joint changes requires monitoring at least four sources. Four also suffice. The controller still reproduces the entire reference trajectory by declining to sleep. Even with fewer row updates, it has no consistent speed advantage over a contiguous suffix update. When enough rounds are available, one ordered pass is faster.

The note relates the experiment to existing certificates, watched literals, incremental computation and looped inference. The distinctive evidence is a trained-row counterexample with checked integer votes, paired interventions and measured costs for the same frozen operator. Our code does not train a general dependency predictor. The architecture supplies line boundaries, a name alphabet and a two-read option. Training supplies final symbols, either at every row or only on the last row. Data are synthetic.

[Read the paper](note.pdf) · [Check the proofs](Watch.lean) · [Inspect the measurements](tables/quality.csv) · [Reproduce the experiment](EXPERIMENT.md)

## Quick check for the original study

From the repository root, with Python 3.10 or newer, run

```sh
python -B study.py check
```

This uses the standard library, reads [evidence.zip](evidence.zip) into temporary storage, checks file hashes, recomputes the reported aggregate tables and verifies the four-source example against the integer lists in [Watch.lean](Watch.lean). Allow 200 MB of scratch space. Do not use Python optimization flags, which disable assertions. To inspect the failures in a persistent new folder, use `python -B study.py unpack records`. For the small exact example alone run `python -B witness.py records`.

To reconstruct the failure from the input text and learned weights with just the standard library, run

```sh
python -B exhaustive.py
```

This checks the first mismatching round, all 262,144 completions of the nine free symbols and all 286 three-source choices. The affected row is number 14 when counting from one. The source code and proof use index 13. In this case the stale execution happens to agree with the interpreter while the full network is wrong.

## Lean proofs

Use the version in [lean-toolchain](lean-toolchain), Lean 4.36.0 with Std. On Linux with Lean tools on PATH, run in this directory

```sh
export LEAN_PATH=.
lean -j1 -o Watch.olean Watch.lean
leanchecker -v Watch
```

The kernel replay uses the Lean kernel with imports. The [proof log](tables/check.log) lists 29 declarations and their axioms. No external verifier or peer review is implied.

| Note | Declarations under Watch | Scope |
|---|---|---|
| Proposition 1 | silent_iff, transport, replay, firstDefect | All finite horizons, exact changed bits, rows certified at their last evaluation or kept active |
| Proposition 2 | allVotes, noVotes, margin, uniqueWin, ceilingVote, leader, one, chain | A free voter may choose any class. Ties prefer smaller indices. Union preserves an adaptive read |
| Binary selector | two, necessary, fixed | Two local sources can be necessary, three for one fixed set |
| Proposition 3 | Row.control, Row.pinned, Row.sufficient, Row.necessaryPins, Row.liveChange | Integer instance at row 13, with arbitrary simultaneous replacements |
| Positive votes | subLe, thresh, collision, safety, pad, zeroBase, joint, ratio | Exact subset-sum equivalence and the weight inequality. No formal complexity-class claim |
| Ordered control | ordered | Strictly earlier dependencies and an ordered solution to the row equations |

The proofs start from mathematical votes and transition rules. The text parser, floating-point table construction, numerical source transfer, generated programs, C++ control flow and wall times have separate checks. The integer proof does not certify the continuous training network. [witness.py](witness.py) compares all five weight lists and the two input states with the Lean literals.

## Rebuild the experiment

Use Linux, Python 3.10+ and a C++17 compiler with GCC or Clang built-ins. The tested CPU build uses GCC 13.3.0 with `-O3 -std=c++17 -ffp-contract=off`. The driver accepts a compiler executable via `CXX`. Use fresh output paths and run the following commands in order.

```sh
python3 -B study.py predict rerun
python3 -B study.py bench rerun
python3 -B study.py aggregate rerun
```

Prediction rebuilds both native programs, runs the development grid and both test horizons, and checks the selected configurations and quality table. Benchmarking takes several minutes on a laptop. The output times should vary. The benchmark and prediction commands only require the Python standard library and the compiler. No GPU or internet access is needed. To compare second-run values, [replication](replication/) contains timing summaries from a separate build. The checksum file there identifies its generated CSVs. Only the original panel has archived raw clock samples. [initial.patch](initial.patch) captures the source used for the initial seven-block timing panel. On Linux, `patch -o initial.cpp engine.cpp < initial.patch` reconstructs that source. The current engine adds direct trajectory comparisons and a switch for inclusion in events.cpp. The eleven-block panel uses the current sources.

For an independent numerical check, install NumPy 2.3.2 in a separate Python 3.13 environment and run

```sh
python -B study.py audit independent
```

This regenerates raw inputs, replays the dense model in NumPy, reconstructs the paired tests and failure records, runs soft-state and position ablations and compares with the archived outputs. It can also audit a native rerun by replacing `independent` with `rerun`. The stored results used Windows x64 Python 3.13, with single-threaded CPU training in PyTorch 2.8.0+cpu. To retrain in a new folder use `python -B learn.py training-copy` with that PyTorch build and NumPy version. Preserve all seeds. Numerical libraries, compilers and hardware can affect learned weights or rounding. Frozen decimal parameter files are supplied for that reason. Retraining is separate from the default reproduction.

Use the supplied inputs and model files for the native benchmark. For the development-based split on the first page, run `python -B strata.py`. The subgroup was selected after seeing the results.

Build the PDF with `python -B paper.py rebuilt.pdf` using Python 3.11+ and Tectonic 0.17.0. For the supplement run `python -B costs/paper.py costs/rebuilt.pdf` from the repository root. Both commands verify the data behind the tables before compiling. See the [main LaTeX source](manuscript/paper.tex), [supplement LaTeX source](costs/manuscript/paper.tex) and [offline and PDF checks](manuscript/BUILD.md).

For the original rendering scripts see [v1.1.0](https://github.com/Myles-Li/selective-recompute/tree/v1.1.0). For protocols, column definitions and caveats see [EXPERIMENT.md](EXPERIMENT.md).

## Attribution and licenses

For the typeset edition, cite the relevant title below, Selective Recompute contributors, [v1.1.1](https://github.com/Myles-Li/selective-recompute/releases/tag/v1.1.1) and the applicable license.

The [cost supplement](costs/) is self-contained. Cite *When does skipping a row pay?*, Selective Recompute contributors, v1.1.0, and the [release](https://github.com/Myles-Li/selective-recompute/releases/tag/v1.1.0). Its original software and Lean sources use [MIT](costs/LICENSE). The note, prose, tables and original records where applicable use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [supplement credits and exceptions](costs/SCOPE.md) for attribution, modifications and third-party terms.

[Version 1.0](https://github.com/Myles-Li/selective-recompute/tree/v1.0.0). Original program and proof code and the code patch use the [MIT license](LICENSE). Original prose and tables, including the LaTeX manuscript content, use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Treat the synthetic data, model parameters and experimental records as CC BY 4.0 to the extent rights apply. Cite *When can a recurrent model safely skip a step?*, version 1.0, the artifact source or archive identifier, and the license. Indicate changes. Preserve the MIT notice with copies or substantial portions of software. See [SCOPE.md](SCOPE.md) for mixed files, exceptions and contributions. No license for external work is implied.
