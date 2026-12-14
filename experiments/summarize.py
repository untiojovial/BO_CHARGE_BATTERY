"""Tables of results/RESULTADOS.md from the JSON outputs of both studies."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

METHODS = [("geo-kg", "geocharge + KG"), ("geo-ts", "geocharge + Thompson"),
           ("ms-bo", "BO 4 escalones (EI)"), ("ms-rand", "4 escalones aleatorios"),
           ("uniform-slack", "límite + holgura uniforme (sin aprender)"), ("oracle-4step", "mejor 4 escalones*")]


def fmt(x, nd=2):
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{nd}f}"


def synthetic(path: Path) -> str:
    data = json.loads(path.read_text())
    recs = data["records"]
    lines = [f"Presupuesto {data['budget']} experimentos ({data['n0']} iniciales comunes), "
             f"ruido multiplicativo {int(100 * data['noise'])} %. Regret relativo del protocolo "
             "recomendado, en %. * = referencia que usa la ley verdadera.", ""]
    head = "| Régimen | Mundo | n | " + " | ".join(name for _, name in METHODS) + \
        " | KG mejor que BO-4 (pareado) | p Wilcoxon |"
    lines += [head, "|" + "---|" * (len(METHODS) + 5)]
    for regime in ("tight", "slack"):
        for world in ("spec", "misspec"):
            rs = [r for r in recs if r["regime"] == regime and r["world"] == world]
            cells = []
            for key, _ in METHODS:
                v = 100 * np.array([r[key] for r in rs])
                cells.append(f"{np.median(v):.2f} ({v.mean():.2f})")
            kg = np.array([r["geo-kg"] for r in rs])
            bo = np.array([r["ms-bo"] for r in rs])
            pval = wilcoxon(kg, bo).pvalue
            lines.append(f"| {regime} | {world} | {len(rs)} | " + " | ".join(cells) +
                         f" | {np.mean(kg < bo):.0%} | {pval:.1e} |")
    lines += ["", "Celdas: mediana (media)."]
    return "\n".join(lines)


def pilot(path: Path) -> str:
    runs = json.loads(path.read_text())
    out = []
    for run in runs:
        local = [round(x, 2) for x in run["local_p"] if x is not None]
        add = run["additivity"]
        err = [abs(c["pred"] - c["sim"]) / c["sim"] for c in add]
        out += [f"**{run['temp_c']:.0f} °C** · ajuste ψ = b + a·I^(p−1) con p común = "
                f"{run['p']:.2f} (R² = {run['fit_r2']:.4f}; p por celda {min(local)}–{max(local)}). "
                f"Aditividad en {len(add)} protocolos aleatorios: error relativo mediano "
                f"{100 * np.median(err):.1f} % (máx. {100 * max(err):.1f} %). "
                f"Tiempo mínimo factible {run['fastest_min']:.1f} min.", "",
                "| Tiempo (× mínimo) | min | C media | Water-filling | CC-CV mismo tiempo | "
                "Decreciente | Mejor 4 escalones (búsqueda DFN) | CC |",
                "|---|---|---|---|---|---|---|---|"]
        for b in run["budgets"]:
            def cell(key):
                e = b[key]
                if not e.get("complete", False):
                    return "no completa"
                return fmt(e["damage"])
            evals = b["best4_search"]["evals"]
            out.append(f"| ×{b['stretch']} | {b['tau_min']:.1f} | {b['avg_rate']:.2f} | "
                       f"**{cell('waterfill')}** | {cell('cccv')} | {cell('decreasing')} | "
                       f"{cell('best4_search')} ({evals} sim.) | {cell('cc')} |")
        out.append("")
    out.append("Daño = capacidad perdida por *plating* + SEI en una carga 10→70 % [mAh], "
               "celda LG M50 (5 Ah), DFN isotermo de PyBaMM con parámetros OKane2022.")
    return "\n".join(out)


def main():
    parts = ["# Resultados", "",
             "Generado por `python -m experiments.summarize`.", "",
             "## Estudio sintético (`experiments/synthetic.py`)", "",
             synthetic(Path("results/synthetic.json"))]
    pilot_path = Path("results/pybamm_pilot.json")
    if pilot_path.exists():
        parts += ["", "## Piloto físico DFN (`experiments/pybamm_pilot.py`)", "", pilot(pilot_path)]
    Path("results/RESULTADOS.md").write_text("\n".join(parts) + "\n")
    print("\n".join(parts))


if __name__ == "__main__":
    main()
