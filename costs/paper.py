"""Check the numerical tables and build the preprint in an isolated directory."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "manuscript"
REV = "f413f638b407af76074813f8f88a82a7a5a81e9d"
URL = f"https://raw.githubusercontent.com/JmlrOrg/jmlr-style-file/{REV}/jmlr2e.sty"
SHA = "a430a875d561235951800e4e21d2631e18ddf0b369646ec276f43ea5080f27c3"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=ROOT / "supplement.pdf")
    parser.add_argument("--style", type=Path, help="Use a local copy of the pinned jmlr2e.sty")
    parser.add_argument("--cached", action="store_true", help="Require local style and cached TeX resources")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without optimization so the data checks are enabled.")
    out = args.output.absolute()
    if out.suffix.lower() != ".pdf" or out.is_symlink():
        parser.error("Choose a regular PDF output path.")
    py = [sys.executable, "-B"]
    subprocess.run(py + [SRC / "values.py"], check=True)
    style = args.style or SRC / "jmlr2e.sty"
    if style.is_file():
        data = style.read_bytes()
    elif args.style or args.cached:
        parser.error(f"Provide --style with a local copy of {URL}")
    else:
        with urllib.request.urlopen(URL, timeout=60) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != SHA:
        parser.error("Wrong JMLR style. Verify the revision and LF line endings.")
    with tempfile.TemporaryDirectory(prefix="selective-paper-") as tmp:
        work = Path(tmp)
        for name in ["paper.tex", "values.tex", "build.py"]:
            shutil.copyfile(SRC / name, work / name)
        (work / "jmlr2e.sty").write_bytes(data)
        cmd = py + [work / "build.py", "--output", out]
        if args.cached:
            cmd.append("--cached")
        subprocess.run(cmd, env={**os.environ, "SOURCE_DATE_EPOCH": "1797984000"}, check=True)


if __name__ == "__main__":
    main()
