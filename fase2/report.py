"""Phase 2 report: hypotheses H1-H4 of PROTOCOLO_FASE2.md from the result files.

Usage: python -m fase2.report  (writes results/fase2/RESULTADOS_FASE2.md)
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

R = Path("results/fase2")


def rel(r, fam):
    e, c = r[fam], r["cccv"]
    if not (e.get("complete") and c.get("complete")):
        return float("nan")
    return 100 * (e["damage"] / c["damage"] - 1)


def structure_section(path: Path, title: str, confirmatory: bool) -> list[str]:
    rows = sorted(json.loads(path.read_text()), key=lambda r: (r["temp_c"], r["stretch"]))
    out = [f"## {title}", "",
           "| T (°C) | térmico | τ/τmín | τ (min) | CC-CV (mAh) | WF-CV | dec-CV | mejor 4-CV "
           "| WF-CV vs CC-CV | dec-CV vs CC-CV | mejor 4-CV vs CC-CV | T máx WF-CV (°C) |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        def d(f):
            return f"{r[f]['damage']:.2f}" if r[f].get("complete") else "no completa"
        out.append(f"| {r['temp_c']:.0f} | {r['thermal']} | {r['stretch']} | {r['tau_min']:.1f} | "
                   f"{d('cccv')} | **{d('wf_cv')}** | {d('dec_cv')} | {d('best4_cv')} | "
                   f"{rel(r, 'wf_cv'):+.2f} % | {rel(r, 'dec_cv'):+.2f} % | "
                   f"{rel(r, 'best4_cv'):+.2f} % | {r['wf_cv'].get('t_max', float('nan')):.1f} |")
    out.append("")
    h1 = [rel(r, "wf_cv") for r in rows if r["stretch"] in (1.3, 1.6, 2.0)]
    h2 = [rel(r, "wf_cv") for r in rows if r["stretch"] == 1.15]
    near = []
    by_cond = {}
    for r in rows:
        errs = [abs(c["pred"] - c["sim"]) / c["sim"] for c in r["additivity_wf_cv"]
                if "time_min" in c and abs(c["time_min"] / r["tau_min"] - 1) <= 0.10]
        by_cond.setdefault((r["temp_c"], r["thermal"]), []).extend(errs)
        near += errs
    wins = sum(v < 0 for v in h1)
    out += [f"* **H1** WF-CV < CC-CV con τ ∈ {{1,3; 1,6; 2,0}}: {wins} de {len(h1)} "
            f"(criterio: ≥ 5 de 6) → " + (("**se cumple**" if wins >= 5 else "**no se cumple**")
                                         if confirmatory else "exploratorio"),
            f"* **H2** WF-CV ≤ CC-CV con τ = 1,15: diferencias "
            + ", ".join(f"{v:+.2f} %" for v in h2) + " → "
            + (("**se cumple**" if all(v <= 0 for v in h2) else "**no se cumple**")
               if confirmatory else "exploratorio")]
    for cond, errs in sorted(by_cond.items()):
        med = 100 * np.median(errs) if errs else float("nan")
        out.append(f"* **H3** aditividad {cond[0]:.0f} °C {cond[1]}: mediana {med:.1f} % "
                   f"(n = {len(errs)}, cargas a ±10 % de τ) → "
                   + (("**se cumple**" if med < 5 else "**no se cumple**")
                      if confirmatory else "exploratorio"))
    out.append("")
    return out


def loop_section(path: Path, title: str, confirmatory: bool) -> list[str]:
    rows = json.loads(path.read_text())
    keys = sorted({(r["temp_c"], r["stretch"], r["seed"]) for r in rows})
    out = [f"## {title}", "",
           "| T (°C) | τ/τmín | semilla | geo-ts | ms-bo | ms-rand | mejor observado (cualquier método) |",
           "|---|---|---|---|---|---|---|"]
    diffs, rel_bo, rel_rand = [], [], []
    for k in keys:
        g = {r["method"]: r for r in rows if (r["temp_c"], r["stretch"], r["seed"]) == k}
        best_obs = min(r["best_true_observed"] for r in g.values() if r["best_true_observed"])
        out.append(f"| {k[0]:.0f} | {k[1]} | {k[2]} | **{g['geo-ts']['rec_damage']:.2f}** | "
                   f"{g['ms-bo']['rec_damage']:.2f} | {g['ms-rand']['rec_damage']:.2f} | {best_obs:.2f} |")
        diffs.append(g["ms-bo"]["rec_damage"] - g["geo-ts"]["rec_damage"])
        rel_bo.append(100 * (g["ms-bo"]["rec_damage"] / g["geo-ts"]["rec_damage"] - 1))
        rel_rand.append(100 * (g["ms-rand"]["rec_damage"] / g["geo-ts"]["rec_damage"] - 1))
    diffs = np.array(diffs)
    p = wilcoxon(diffs, alternative="greater").pvalue if np.any(diffs != 0) else 1.0
    out += ["", f"* **H4** geo-ts < ms-bo: gana en {int(np.sum(diffs > 0))} de {len(diffs)}; "
            f"mediana de (ms-bo / geo-ts − 1) = {np.median(rel_bo):+.2f} %; Wilcoxon unilateral "
            f"p = {p:.3g} → " + (("**se cumple**" if p < 0.05 else "**no se cumple**")
                                 if confirmatory else "exploratorio"),
            f"* Frente a ms-rand: mediana de (ms-rand / geo-ts − 1) = {np.median(rel_rand):+.2f} %",
            f"* Cargas solo de tiempo por ejecución (mediana): "
            f"{int(np.median([r['time_charges'] for r in rows]))}", ""]
    return out


def main():
    parts = ["# Fase 2 · Resultados", "",
             "Generado por `python -m fase2.report` a partir de `results/fase2/*.json`. "
             "Hipótesis en [fase2/PROTOCOLO_FASE2.md](../../fase2/PROTOCOLO_FASE2.md).", ""]
    sections = [("structure_test.json", "2a · Estructura, test (confirmatorio)", True, structure_section),
                ("loop_test.json", "2b · Lazo cerrado, test (confirmatorio)", True, loop_section),
                ("structure_thermal.json", "2a · Térmico concentrado, 25 °C, cargador 3C (exploratorio)",
                 False, structure_section),
                ("structure_dev.json", "2a · Desarrollo, 25 °C", False, structure_section),
                ("loop_dev.json", "2b · Desarrollo, 25 °C", False, loop_section)]
    for name, title, conf, fn in sections:
        if (R / name).exists():
            parts += fn(R / name, title, conf)
    (R / "RESULTADOS_FASE2.md").write_text("\n".join(parts) + "\n")
    print("\n".join(parts))


if __name__ == "__main__":
    main()
