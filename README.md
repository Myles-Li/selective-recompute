# Selective recomputation in a recurrent model

A line reads a register to find out which register to read next. A later correction can change both the answer and its source. A sleeping line that keeps listening to the old source can miss the correction.

This repository tests a small learned program executor without supplied dependency edges. **Two watched sources suffice when both reads pass a local test. Otherwise the row keeps running.** In a 96-line test program, changing two earlier symbols together flips a result even though changing either one alone has no effect. At that step, holding the result through all possible joint changes requires monitoring at least four sources. Four also suffice. The controller still reproduces the entire reference trajectory by declining to sleep. Even with fewer row updates, it has no consistent speed advantage over a contiguous suffix update. When enough rounds are available, one ordered pass is faster.

The note relates the experiment to existing certificates, watched literals, incremental computation and looped inference. The distinctive evidence is a trained-row counterexample with checked integer votes, paired interventions and measured costs for the same frozen operator. Our code does not train a general dependency predictor. The architecture supplies line boundaries, a name alphabet and a two-read option. Training supplies final symbols, either at every row or only on the last row. Data are synthetic.

[Read the paper](note.pdf) · [Check the proofs](Watch.lean) · [Inspect the measurements](tables/quality.csv) · [Reproduce the experiment](EXPERIMENT.md)

## Quick check

From this directory, with Python 3.10 or newer, run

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

Build the PDF with `python -B paper.py rebuilt.pdf` using ReportLab 4.4.9. The English source is in [paper.py](paper.py). For protocols, column definitions and caveats see [EXPERIMENT.md](EXPERIMENT.md).

## Attribution and licenses

[Version 1.0](https://github.com/Myles-Li/selective-recompute/tree/v1.0.0). Original program and proof code and the code patch use the [MIT license](LICENSE). Original prose and tables, including the paper content in paper.py, use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Treat the synthetic data, model parameters and experimental records as CC BY 4.0 to the extent rights apply. Cite *When can a recurrent model safely skip a step?*, version 1.0, the artifact source or archive identifier, and the license. Indicate changes. Preserve the MIT notice with copies or substantial portions of software. See [SCOPE.md](SCOPE.md) for mixed files, exceptions and contributions. No license for external work is implied.
