#!/usr/bin/env bash
# Phase 3 test run.  Verifies the frozen code, then runs every part whose JSON is missing.
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c fase3/FROZEN_CODE.sha256
export PYTHONPATH=. OMP_NUM_THREADS=1
mkdir -p results/fase3
run() { local out=$1; shift; [ -f "$out" ] || "$@" --out "$out"; }
run results/fase3/attia.json        python3 -m fase3.attia
run results/fase3/cycles_test.json  python3 -m fase3.cycles --temps 10 40 --stretch 1.3 1.6
run results/fase3/pk_test.json      python3 -m fase3.structure3 --variant okane --temps 10 40 --stretch 1.15 2.0 --best4-evals 0
run results/fase3/loop3_test.json   python3 -m fase3.loop3 --temps 10 40 --stretch 1.3 1.6 --seeds 0 1 2 3
run results/fase3/fine_test.json    python3 -m fase3.structure3 --variant okane --temps 10 40 --stretch 1.3 1.6 --fine-evals 300
for v in slowplating steepplating; do
  run results/fase3/variants_${v}.json python3 -m fase3.structure3 --variant $v --temps 10 40 --stretch 1.15 1.3 1.6 2.0
done
python3 - <<'EOF'
import json
rows = []
for v in ("slowplating", "steepplating"):
    rows += json.load(open(f"results/fase3/variants_{v}.json"))
json.dump(rows, open("results/fase3/variants_test.json", "w"), indent=1)
EOF
python3 -m fase3.report3
echo "phase 3 test finished"
