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
                "| Tiempo (× mínimo) | min | C media | Water-filling (sim.) | CC-CV mismo tiempo | "
                "Decreciente | Mejor 4 escalones (búsqueda DFN) | CC | Reducción vs CC-CV: total / controlable |",
                "|---|---|---|---|---|---|---|---|---|"]
        for b in run["budgets"]:
            def cell(key):
                e = b[key]
                if not e.get("complete", False):
                    return "no completa"
                return fmt(e["damage"])
            evals = b["best4_search"]["evals"]
            wf, cv, base = b["waterfill"], b["cccv"], b.get("rate_independent")
            margin = 1.5  # mAh: controllable part only where it clearly exceeds fit error
            if (wf.get("complete") and cv.get("complete") and base is not None
                    and min(wf["damage"], cv["damage"]) > base + margin):
                red = f"{100 * (1 - wf['damage'] / cv['damage']):.1f} % / " \
                      f"{100 * (1 - (wf['damage'] - base) / (cv['damage'] - base)):.0f} %"
            else:
                red = "—"
            out.append(f"| ×{b['stretch']} | {b['tau_min']:.1f} | {b['avg_rate']:.2f} | "
                       f"**{cell('waterfill')}** ({wf.get('sims', 1)}) | {cell('cccv')} | "
                       f"{cell('decreasing')} | {cell('best4_search')} ({evals} sim.) | "
                       f"{cell('cc')} | {red} |")
        out.append("")
    out.append("Parte controlable = daño − Σ h·b, el daño que no depende de la corriente "
               "según el ajuste de las cargas CC (≈ 60, 31 y 20 mAh a 10, 25 y 40 °C). Es una "
               "extrapolación del ajuste: solo se muestra si ambos daños la superan en más de "
               "1,5 mAh; a 40 °C el término b llega a superar el daño simulado. Water-filling: se calcula con las 10 cargas CC "
               "de sondeo (comunes a todos los tiempos) y las simulaciones indicadas, que incluyen "
               "las reparaciones del límite de voltaje.")
    out.append("Daño = capacidad perdida por *plating* + SEI en una carga 10→70 % [mAh], "
               "celda LG M50 (5 Ah), DFN isotermo de PyBaMM con parámetros OKane2022.")
    return "\n".join(out)


INTERPRETATION = """## Lectura (exploratoria, 14 de diciembre de 2026)

**Sintético.** Con 16 experimentos, aprender a(q) y cargar con water-filling deja un regret
mediano de 1,2–2,0 %, frente a 3,9–4,6 % de la BO sobre protocolos de 4 escalones (gana en el
67–93 % de las tareas, Wilcoxon p ≤ 2·10⁻³), y se acerca al mejor protocolo de 4 escalones
posible conociendo la ley verdadera (1,1–1,4 %). Se mantiene cuando el modelo está mal
especificado (umbral de *plating* + término SEI). La BO de 4 escalones no supera a elegir el mejor
de 16 protocolos aleatorios con poca holgura; es un comparador honesto pero mejorable.

**DFN.**
1. *Aditividad sin memoria:* el daño de protocolos aleatorios se predice desde cargas CC con un
   error mediano del 3–4 % (máx. 9 %). El supuesto central se sostiene en el modelo isotermo.
2. *Ley de potencia:* ψ = b + a·I^(p−1) ajusta con R² ≥ 0,99, con p común de 3,8 a 4,9, pero el
   exponente por celda varía (2,4–7,0). Un p común es una aproximación.
3. *Comparación a igual tiempo:* con holgura (×1,3–×2,0), el water-filling daña menos que la CC-CV
   en 8 de 9 casos, pero por poco (0,3–2,5 % del daño total). Un perfil decreciente sencillo
   (I ∝ 1/(1,5 − q)) gana por décimas en 8 de 9: casi toda la ventaja sobre la CC-CV
   viene de la forma decreciente, y el error del modelo (3–4 %) es mayor que lo que queda por
   ganar. Con 60 simulaciones por tiempo, la búsqueda directa de 4 escalones solo
   lo mejora en 2 de 9 casos (por ≤ 0,3 mAh); el water-filling usa 10 cargas CC comunes.
4. *Sin holgura (×1,1)* manda el límite de voltaje. Aproximarlo por un límite de corriente u(q)
   medido con cargas CC falla: el water-filling no completa a 10 °C y pierde frente a la CC-CV
   a 25 y 40 °C (3,9–4,9 %). La fase CV de la CC-CV aprovecha el límite de voltaje mejor.
5. *Física:* en esta parametrización (OKane2022), la mayor parte del daño de una carga apenas
   depende de la forma del protocolo. La temperatura (×3,4 entre 10 y 40 °C al mismo múltiplo de tiempo) y el tiempo de carga
   (−17 % de 42 a 65 min a 10 °C) pesan mucho más que la forma.

**Qué implica.** La parte matemática está verificada (Lean) y la BO sobre a(q) es claramente más
eficiente que la BO en el espacio de protocolos cuando el modelo se cumple. En la física simulada,
el margen por la forma del protocolo es pequeño. El valor práctico estaría en (i) el límite de
voltaje como restricción de estado (fase de frontera, Pontriaguin) en lugar de u(q), (ii) la
temperatura como segundo estado, y (iii) la frontera tiempo–daño con su precio del tiempo λ, que
sí mueve el daño de forma sustancial.
"""


def main():
    parts = ["# Resultados", "",
             "Generado por `python -m experiments.summarize`.", "",
             "## Estudio sintético (`experiments/synthetic.py`)", "",
             synthetic(Path("results/synthetic.json"))]
    pilot_path = Path("results/pybamm_pilot.json")
    if pilot_path.exists():
        parts += ["", "## Piloto físico DFN (`experiments/pybamm_pilot.py`)", "", pilot(pilot_path)]
    parts += ["", INTERPRETATION]
    Path("results/RESULTADOS.md").write_text("\n".join(parts) + "\n")
    print("\n".join(parts))


if __name__ == "__main__":
    main()
