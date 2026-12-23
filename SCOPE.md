# Reuse and attribution

The following terms describe the original study at the repository root. For the v1.1.0 cost supplement, see [costs/SCOPE.md](costs/SCOPE.md) and its [MIT notice](costs/LICENSE). The updated repository documentation follows the same division between software and prose.

The work is titled *When can a recurrent model safely skip a step?* This is version 1.0 of the Selective Recompute artifact. Project-level attribution is used throughout. OpenAI Codex assisted with the research design, generated code and proofs, formalization, experiments, checks and writing. The problem and project direction came from the AI4Math research effort. The references at the end of the paper credit the relevant prior work. No external author is presented as endorsing these results.

## Software

The [MIT notice](LICENSE) applies to the original implementation in all top-level Python, C++ and Lean files, the build instructions and command snippets as software, the toolchain selector and initial.patch. The original rendering code in v1.0.0 is included in that grant. Keep the notice with copies or substantial portions.

## Paper, text and original records

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) applies to original text, tables, drawings and captions in note.pdf and the manuscript sources, and to the Markdown prose. It also applies, where rights exist, to the synthetic input strings in input/, learned parameters in models/, schedule choices in config/, recorded results in tables/ and replication/, and the equivalent material and numeric run records inside evidence.zip. Attribution may use the project contributors, title, version, source location or original archive identifier, license link and a statement of modifications. No personal name is required by this artifact. Hashes identify particular files. No exclusive rights are asserted in facts, formulas, individual numbers or generic tool output.

## Third parties

No third-party training corpora, checkpoints, paper reproductions, standalone font files, executables or library distributions are included. The external papers and repository links remain under their respective terms. Lean and its standard library, Python, GCC, NumPy, PyTorch, ReportLab for the historical renderer and PDF readers are separately installed tools. Their own notices and terms continue to govern them. Standard license text and incidental compiler diagnostics are outside the original-content grants. No rights are asserted over the upstream tools or earlier private pilot materials, which are excluded. The grants apply only to material the project may license.

## Preprint edition v1.1.1

The English [manuscript](manuscript/paper.tex), generated [table content](manuscript/values.tex), figures and PDF retain the original CC BY 4.0 terms. The project MIT notice covers the new build wrapper and table generator. The [helper notice](manuscript/STYLE-LICENSE) covers build.py and check_pdf.py. OpenAI Codex assisted with the conversion and checks. This edition changes typesetting and references to sections and tables. The research claims and recorded results are unchanged.

The official JMLR style is a separate dependency. Its authors retain their rights. The [build instructions](manuscript/BUILD.md) pin the upstream file and digest. TeX packages, Tectonic, checking libraries and the font subsets embedded in the PDF remain subject to their respective terms. No license to third-party material is granted here.
