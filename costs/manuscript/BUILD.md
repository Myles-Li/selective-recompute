# Rebuild the preprint

[paper.tex](paper.tex) contains the English manuscript. [values.tex](values.tex) contains the generated table rows and the paired bar chart. Both are included so the typeset content can be inspected without running the experiment.

Use Python 3.11 or newer and Tectonic 0.17.0 on PATH. Run these commands from the directory containing [paper.py](../paper.py) and [supplement.pdf](../supplement.pdf). Only the last check needs the Python packages in requirements.txt.

~~~sh
python -m pip install -r manuscript/requirements.txt
python -B paper.py rebuilt.pdf
python -B manuscript/check_pdf.py rebuilt.pdf
~~~

The first build checks the saved rows against the CSV tables and records.zip, downloads the pinned style if missing and runs [build.py](build.py) in a temporary directory. Tectonic may fetch missing TeX components. The wrapper sets `SOURCE_DATE_EPOCH=1797984000`. Engine and TeX resource versions can affect binary identity. The release manifest records the published PDF digest. Compare the pages as well as the checker output. A PDF check cannot validate the mathematics.

## Style and offline use

The manuscript uses the preprint option of the [official JMLR style](https://github.com/JmlrOrg/jmlr-style-file/blob/f413f638b407af76074813f8f88a82a7a5a81e9d/jmlr2e.sty). This independent preprint carries no implication of submission, acceptance or endorsement. The style remains under its upstream terms and is not redistributed. The [MIT notice](STYLE-LICENSE) covers the local build and PDF checking helpers.

For an offline build, save the unmodified [jmlr2e.sty](https://raw.githubusercontent.com/JmlrOrg/jmlr-style-file/f413f638b407af76074813f8f88a82a7a5a81e9d/jmlr2e.sty) with LF line endings. Its SHA-256 is `a430a875d561235951800e4e21d2631e18ddf0b369646ec276f43ea5080f27c3`. With a populated Tectonic cache, run `python -B paper.py rebuilt.pdf --style /path/to/jmlr2e.sty --cached`. The wrapper also recognizes a local style beside paper.tex. Build and audit scripts use the same paths in the stand-alone distribution.

## Check the tables

Run `python -B manuscript/values.py` to check the generated rows without TeX or network access. To regenerate them after reviewing an intentional change, use `python -B manuscript/values.py --write`. That command replaces values.tex. It leaves the prose and the frozen checksums unchanged. Review those separately for any new edition.
