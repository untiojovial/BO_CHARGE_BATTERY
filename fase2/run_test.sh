#!/usr/bin/env bash
# Phase 2 test: verifies the frozen code, then runs the confirmatory and exploratory conditions.
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c fase2/FROZEN_CODE.sha256
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.
PY=${PYTHON:-python3}
[ -s results/fase2/structure_test.json ] || $PY -m fase2.structure --temps 10 40 --stretch 1.15 1.3 1.6 2.0 \
    --out results/fase2/structure_test.json 2>&1 | grep -v -i warn
[ -s results/fase2/loop_test.json ] || $PY -m fase2.closed_loop --temps 10 40 --stretch 1.3 1.6 --seeds 0 1 2 3 \
    --out results/fase2/loop_test.json 2>&1 | grep -v -i warn
[ -s results/fase2/structure_thermal.json ] || $PY -m fase2.structure --temps 25 --thermal lumped --max-rate 3 \
    --stretch 1.15 1.3 1.6 2.0 --out results/fase2/structure_thermal.json 2>&1 | grep -v -i warn
$PY -m fase2.report > /dev/null
echo "phase 2 test finished"
