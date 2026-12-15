#!/usr/bin/env bash
# Builds the Applied Energy submission package in paper/submission/:
#   manuscript.pdf (double spaced, line numbers), preprint.pdf (single spaced, for arXiv), arxiv_source.zip,
#   arxiv_metadata.txt,
#   latex_source.zip (flat sources the Elsevier system compiles), graphical_abstract.png.
# Run from the repository root: bash paper/make_submission.sh
set -euo pipefail
python3 paper/make_macros.py > /dev/null
PYTHONPATH=. python3 paper/make_figures.py
python3 paper/check_numbers.py > /dev/null
cd paper
latexmk -pdf -interaction=nonstopmode -silent main.tex > /dev/null
latexmk -pdf -interaction=nonstopmode -silent preprint.tex > /dev/null
cp main.pdf submission/manuscript.pdf
cp preprint.pdf submission/preprint.pdf
rm -f submission/latex_source.zip
zip -q -r submission/latex_source.zip main.tex main.bbl references.bib sections generated/macros.tex generated/table_structure.tex generated/table_synthetic.tex \
    $(grep -ho 'figures/[a-z_]*\.pdf' main.tex sections/*.tex | sort -u)
echo "submission package in paper/submission/"; ls -la submission
cd .. && python3 paper/make_arxiv.py > /dev/null && echo "arXiv package: paper/submission/arxiv_source.zip"
