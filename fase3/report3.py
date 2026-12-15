"""Phase 3 report: tables and verdicts of fase3/PROTOCOLO_FASE3.md from results/fase3/*.json.

Usage: python -m fase3.report3
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import kendalltau, wilcoxon

R = Path("results/fase3")
FAMS = ("cccv", "wf_cv", "wf_pk_cv", "dec_cv", "best4_cv", "best12_cv")
NAMES = {"cccv": "CC-CV", "wf_cv": "WF-CV", "wf_pk_cv": "WF-pk-CV", "dec_cv": "dec-CV",
         "best4_cv": "mejor-4-CV", "best12_cv": "mejor-12-CV"}


def _load(name):
    path = R / name
    return json.loads(path.read_text()) if path.exists() else None


def _dmg(r, f):
    e = r.get(f)
    return e["damage"] if e and e.get("complete") else np.nan


def verdict(ok, test):
    return ("**se cumple**" if ok else "**no se cumple**") if test else "exploratorio"


def structure_table(rows, lines):
    fams = [f for f in FAMS if any(f in r for r in rows)]
    lines.append("| variante | T (°C) | τ/τmín | τ (min) | " + " | ".join(NAMES[f] for f in fams)
                 + " | WF-CV vs CC-CV | p (un p) | R² (un p) | R² (p por tramo) |")
    lines.append("|" + "---|" * (8 + len(fams)))
    for r in sorted(rows, key=lambda r: (r["variant"], r["temp_c"], r["stretch"])):
        d = {f: _dmg(r, f) for f in fams}
        best = np.nanmin(list(d.values()))
        cells = [("**%.3f**" if v == best else "%.3f") % v if np.isfinite(v) else "no completa"
                 for v in d.values()]
        rel = 100 * (d["wf_cv"] / d["cccv"] - 1)
        lines.append(f"| {r['variant']} | {r['temp_c']:.0f} | {r['stretch']} | {r['tau_min']:.1f} | "
                     + " | ".join(cells) + f" | {rel:+.2f} % | {r['fit']['p']:.2f} | "
                     f"{r['fit']['r2']:.3f} | {r['fit_pk']['r2']:.3f} |")


def main():
    lines = ["# Fase 3 · Resultados", "",
             "Generado por `python -m fase3.report3`. Hipótesis en "
             "[fase3/PROTOCOLO_FASE3.md](../../fase3/PROTOCOLO_FASE3.md).", ""]

    fine, pk, var = _load("fine_test.json"), _load("pk_test.json"), _load("variants_test.json")
    if fine:
        lines += ["## 3a-fino · margen de la forma (OKane2022)", ""]
        structure_table(fine, lines)
        gains, wf_gap = [], []
        for r in fine:
            others = [_dmg(r, f) for f in FAMS[:-1]]
            gains.append(100 * (1 - _dmg(r, "best12_cv") / np.nanmin(others)))
            wf_gap.append(100 * (_dmg(r, "wf_cv") / _dmg(r, "best12_cv") - 1))
        gains = np.array(gains)
        ok = int(np.sum(np.isfinite(gains) & (gains < 1.0)))
        lines += ["", f"* **H5** mejora de mejor-12-CV sobre la mejor otra familia: "
                  + ", ".join(f"{g:.2f} %" for g in gains)
                  + f" → < 1 % en {ok} de {len(gains)} (criterio ≥ 3 de 4) → {verdict(ok >= 3, True)}",
                  "* WF-CV respecto a mejor-12-CV: " + ", ".join(f"+{g:.2f} %" for g in wf_gap),
                  "* Evaluaciones de la búsqueda fina (mediana): "
                  f"{int(np.median([r['best12_cv']['evals'] for r in fine]))}; cargas DFN (mediana): "
                  f"{int(np.median([r['best12_cv']['runs'] for r in fine]))}", ""]
    if var:
        lines += ["## 3a-variantes · otras parametrizaciones del *plating*", ""]
        structure_table(var, lines)
        lines.append("")
        for v, h in (("slowplating", "H6a"), ("steepplating", "H6b")):
            rs = [r for r in var if r["variant"] == v and r["stretch"] >= 1.3]
            wins = sum(_dmg(r, "wf_cv") < _dmg(r, "cccv") for r in rs)
            lines.append(f"* **{h}** ({v}) WF-CV < CC-CV con τ ≥ 1,3: {wins} de {len(rs)} "
                         f"(criterio ≥ 5 de 6) → {verdict(wins >= 5, True)}")
            spread = [100 * (np.nanmax([_dmg(r, f) for f in ('wf_cv', 'dec_cv', 'best4_cv')])
                             / np.nanmin([_dmg(r, f) for f in ('wf_cv', 'dec_cv', 'best4_cv')]) - 1)
                      for r in var if r["variant"] == v]
            gain = [100 * (1 - np.nanmin([_dmg(r, f) for f in FAMS if f != 'cccv' and f in r])
                           / _dmg(r, "cccv")) for r in var if r["variant"] == v]
            lines.append(f"  * dispersión entre WF-CV, dec-CV y mejor-4-CV: hasta {np.nanmax(spread):.1f} %; "
                         f"mejor forma frente a CC-CV: {np.nanmin(gain):.1f}–{np.nanmax(gain):.1f} %")
        lines.append("")
    pk_rows = [r for r in (fine or []) + (pk or []) + (var or []) if "wf_pk_cv" in r]
    if pk_rows:
        better = sum(_dmg(r, "wf_pk_cv") < _dmg(r, "wf_cv") for r in pk_rows)
        rel = [100 * (_dmg(r, "wf_pk_cv") / _dmg(r, "wf_cv") - 1) for r in pk_rows]
        lines += [f"* **H7** WF-pk-CV < WF-CV en {better} de {len(pk_rows)} condiciones "
                  f"(criterio ≥ 16 de 24); mediana {np.nanmedian(rel):+.2f} % → "
                  f"{verdict(better >= 16 and len(pk_rows) == 24, True)}", ""]
        if pk:
            lines += ["### WF-pk-CV en las condiciones restantes de la fase 2", ""]
            structure_table(pk, lines)
            lines.append("")

    loop = _load("loop3_test.json")
    if loop:
        geo = {(r["temp_c"], r["stretch"], r["seed"]): r["rec_damage"]
               for r in json.loads(Path("results/fase2/loop_test.json").read_text())
               if r["method"] == "geo-ts"}
        lines += ["## 3b · rivales más fuertes en el lazo cerrado", "",
                  "| T (°C) | τ/τmín | semilla | geo-ts (fase 2) | ms-bo-ard | wf-bo |",
                  "|---|---|---|---|---|---|"]
        keys = sorted(geo)
        by = {(r["temp_c"], r["stretch"], r["seed"], r["method"]): r["rec_damage"] for r in loop}
        for k in keys:
            lines.append(f"| {k[0]:.0f} | {k[1]} | {k[2]} | {geo[k]:.2f} | "
                         f"{by.get(k + ('ms-bo-ard',), np.nan):.2f} | {by.get(k + ('wf-bo',), np.nan):.2f} |")
        lines.append("")
        for m, h in (("ms-bo-ard", "H8"), ("wf-bo", "H9")):
            ks = [k for k in keys if (k + (m,)) in by]
            other = np.array([by[k + (m,)] if by[k + (m,)] is not None else np.inf for k in ks])
            g = np.array([geo[k] for k in ks])
            diff = other - g
            p = wilcoxon(np.where(np.isfinite(diff), diff, 1e6), alternative="greater").pvalue
            rel = 100 * (other / g - 1)
            lines.append(f"* **{h}** geo-ts < {m}: gana en {int(np.sum(diff > 0))} de {len(ks)}; "
                         f"mediana de ({m} / geo-ts − 1) = {np.median(rel):+.2f} %; Wilcoxon unilateral "
                         f"p = {p:.2g} → {verdict(p < 0.05, True)}")
        lines.append("")

    cyc = _load("cycles_test.json")
    if cyc:
        lines += ["## 3c · de una carga a la vida útil (20 % de pérdida)", "",
                  "| T (°C) | τ/τmín | familia | daño de una carga (mAh) | ciclos hasta 20 % | "
                  "vida vs CC-CV | daño vs CC-CV | tiempo de carga medio (min) |",
                  "|---|---|---|---|---|---|---|---|"]
        taus = []
        for r in sorted(cyc, key=lambda r: (r["temp_c"], r["stretch"])):
            fams = [f for f in ("cccv", "wf_cv", "dec_cv", "best4_cv") if r[f].get("complete")]
            d = np.array([r[f]["single_damage"] for f in fams])
            life = np.array([r[f]["cycles_to_target"] for f in fams])
            for f, di, li in zip(fams, d, life):
                lines.append(f"| {r['temp_c']:.0f} | {r['stretch']} | {NAMES[f]} | {di:.2f} | {li:.1f} | "
                             f"{100 * (li / r['cccv']['cycles_to_target'] - 1):+.1f} % | "
                             f"{100 * (di / r['cccv']['single_damage'] - 1):+.1f} % | "
                             f"{np.nanmean(r[f]['charge_min']):.1f} |")
            taus.append(kendalltau(d, 1 / life).statistic)
        m = float(np.nanmean(taus))
        lines += ["", f"* **H10** τ de Kendall por condición: " + ", ".join(f"{t:.2f}" for t in taus)
                  + f"; media {m:.2f} (criterio ≥ 0,5) → {verdict(m >= 0.5, True)}", ""]

    att = _load("attia.json")
    if att:
        mt = att["metrics"]
        lines += ["## 3d · celdas reales (Attia et al. 2020)", "",
                  f"Entrenamiento: {att['n_train_cells']} celdas, {att['n_train_protocols']} protocolos "
                  f"(predicciones tempranas). Modelo separable: p = {att['separable_fit']['p']:.2f}.", "",
                  "| protocolo (C1-C2-C3-C4) | vida observada (media ± DE) | separable | gp | quad | Attia (CLO) |",
                  "|---|---|---|---|---|---|"]
        for v in att["validation"]:
            lines.append(f"| {'-'.join(f'{c:g}' for c in v['C'])}-{v['C4']:.2f} | {v['obs_mean']:.0f} ± "
                         f"{v['obs_sd']:.0f} | {v['pred_separable']:.0f} | {v['pred_gp']:.0f} | "
                         f"{v['pred_quad']:.0f} | {v['pred_attia']:.0f} |")
        lines += ["", "| modelo | ρ Spearman | r Pearson | p permutación | RMSE log (LOPO, entrenamiento) |",
                  "|---|---|---|---|---|"]
        for k, v in mt.items():
            lopo = f"{v['lopo_rmse_log']:.3f}" if v["lopo_rmse_log"] is not None else "—"
            pp = f"{v['perm_p']:.3g}" if v["perm_p"] is not None else "—"
            lines.append(f"| {k} | {v['spearman']:.2f} | {v['pearson']:.2f} | {pp} | {lopo} |")
        s = mt["separable"]
        lines += ["", f"* **HA** ρ = {s['spearman']:.2f}, p = {s['perm_p']:.3g} → "
                  f"{verdict(s['spearman'] > 0 and s['perm_p'] < 0.05, True)}",
                  f"* Water-filling del modelo ajustado: {'-'.join(f'{c:.2f}' for c in att['waterfill']['I'])} C, "
                  f"vida predicha {att['waterfill']['pred_life']:.0f} (mejor protocolo de validación según el modelo: "
                  f"{att['waterfill']['pred_best_validation']:.0f}; mejor de Attia 4,8-5,2-5,2-4,16: "
                  f"{att['waterfill']['pred_attia_top']:.0f})",
                  f"* DE entre celdas del mismo protocolo: {att['spread']['within_protocol_sd']:.0f} ciclos; "
                  f"rango de las medias de los 5 mejores: {att['spread']['top5_range'][0]:.0f}–"
                  f"{att['spread']['top5_range'][1]:.0f}; de los 9: {att['spread']['all_range'][0]:.0f}–"
                  f"{att['spread']['all_range'][1]:.0f}", ""]

    out = R / "RESULTADOS_FASE3.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
