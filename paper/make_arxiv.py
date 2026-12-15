"""arXiv package: paper/submission/arxiv_source.zip and paper/submission/arxiv_metadata.txt.

Run from the repository root after paper/make_submission.sh (which builds preprint.bbl):
    python3 paper/make_arxiv.py
arXiv compiles with pdflatex and does not run BibTeX, so the package carries main.bbl;
main.tex is the preprint (single spacing, no line numbers).
"""
import json
import re
import zipfile
from pathlib import Path

P = Path("paper")
OUT = P / "submission"
num = json.loads((P / "generated/numbers.json").read_text())
tex = (P / "main.tex").read_text()

# 1. sources: main.tex fixed to preprint mode, bibliography from the preprint build
main = "\\def\\SubmissionMode{0}\n" + tex
inputs = sorted(set(re.findall(r"\\input(?:table)?\{([^}]+)\}", tex)))
files = {"main.tex": main, "main.bbl": (P / "preprint.bbl").read_text()}
for name in inputs:
    files[name] = (P / name).read_text()
for sec in sorted((P / "sections").glob("*.tex")):
    body = sec.read_text()
    files[f"sections/{sec.name}"] = body
    for name in re.findall(r"\\input(?:table)?\{([^}]+)\}", body):
        files[name] = (P / name).read_text()
figs = sorted(set(re.findall(r"figures/[A-Za-z_]+\.pdf", tex + "".join(files.values()))))
zpath = OUT / "arxiv_source.zip"
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for name, body in files.items():
        z.writestr(name, body)
    for f in figs:
        z.write(P / f, f)

# 2. metadata: abstract with the numbers expanded, in arXiv's plain-TeX form
abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", tex, re.S).group(1).strip()
for k, v in sorted(num.items(), key=lambda kv: -len(kv[0])):
    abstract = abstract.replace("\\" + k + "{}", v).replace("\\" + k, v)
abstract = (abstract.replace("\\SI{10}{\\celsius}", "10$^\\circ$C").replace("\\,\\%", "%").replace("~", " ")
            .replace("--", "-").replace("\\,", " "))
abstract = re.sub(r"\s+", " ", abstract)
title = re.search(r"\\title\{(.*?)\}", tex, re.S).group(1).replace("--", "-")
import subprocess
pages = re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(P / "preprint.pdf")], capture_output=True,
                                                     text=True).stdout).group(1)
meta = f"""TITLE
{title}

AUTHORS
Eduardo P\\'erez Gonz\\'alez

ABSTRACT ({len(abstract)} characters; arXiv limit 1920)
{abstract}

COMMENTS
{pages} pages, {len(figs)} figures. Submitted to Applied Energy. Code, data, frozen protocols and Lean 4 proofs: https://github.com/untiojovial/BO_CHARGE_BATTERY

PRIMARY CATEGORY
eess.SY (Systems and Control)

CROSS-LISTS
math.OC (Optimization and Control); physics.app-ph (Applied Physics); cs.LG (Machine Learning)

MSC CLASS
49K15, 90C25, 62F15

LICENSE
arXiv.org perpetual, non-exclusive license (keeps the copyright with you; compatible with a later transfer to Elsevier)
"""
(OUT / "arxiv_metadata.txt").write_text(meta)
print(meta)
print("wrote", zpath, "with", len(files), "text files and", len(figs), "figures")
