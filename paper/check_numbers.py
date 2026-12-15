"""Check that the numbers in the paper match the result files.

1. Recomputes every macro with make_macros and compares it with
   paper/generated/numbers.json as committed (stale numbers fail).
2. Fails if any macro is still "[pending]".
3. Lists numeric literals written directly in the .tex sources next to a
   percent sign, mAh, C-rate or degree, so that each can be checked by hand
   against the results (they should be design constants, not results).
Run from the repository root: python paper/check_numbers.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

committed = json.loads(Path("paper/generated/numbers.json").read_text())
subprocess.run([sys.executable, "paper/make_macros.py"], check=True, capture_output=True)
fresh = json.loads(Path("paper/generated/numbers.json").read_text())

bad = [k for k in fresh if committed.get(k) != fresh[k]]
pending = [k for k, v in fresh.items() if v == "[pending]"]
for k in bad:
    print(f"STALE {k}: committed {committed.get(k)!r} -> recomputed {fresh[k]!r}")
for k in pending:
    print(f"PENDING {k}")

pattern = re.compile(r"(?<![\\\w{])(\d+(?:\.\d+)?)\s*(?:\\,)?\s*(\\%|mAh|C\b|\\SI|\{?\\celsius)")
sources = [Path("paper/main.tex")] + sorted(Path("paper/sections").glob("*.tex"))
print("\nLiterals to review by hand (should be design constants):")
for src in sources:
    for i, line in enumerate(src.read_text().splitlines(), 1):
        for m in pattern.finditer(line):
            print(f"  {src}:{i}: {m.group(0)}")

if bad or pending:
    sys.exit(1)
print("\nAll macros are up to date.")
