"""Every number quoted in the paper, computed from the result files.

Writes paper/generated/macros.tex (\\newcommand per number) and
paper/generated/numbers.json (the same values, for check_numbers.py).
Run from the repository root: python paper/make_macros.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

OUT = Path("paper/generated")
NUM: dict[str, str] = {}


def put(name: str, value, fmt: str = "{:.1f}"):
    NUM[name] = fmt.format(value) if not isinstance(value, str) else value


def synthetic():
    d = json.loads(Path("results/synthetic.json").read_text())
    recs = d["records"]
    put("SynBudget", d["budget"], "{:d}")
    put("SynNoise", 100 * d["noise"], "{:.0f}")
    put("SynTasks", len([r for r in recs if r["regime"] == "tight" and r["world"] == "spec"]), "{:d}")
    geo, msbo, oracle, wins, pvals = [], [], [], [], []
    rows = []
    for regime in ("tight", "slack"):
        for world in ("spec", "misspec"):
            rs = [r for r in recs if r["regime"] == regime and r["world"] == world]
            g = np.array([r["geo-kg"] for r in rs])
            b = np.array([r["ms-bo"] for r in rs])
            geo.append(100 * np.median(g))
            msbo.append(100 * np.median(b))
            oracle.append(100 * np.median([r["oracle-4step"] for r in rs]))
            wins.append(100 * np.mean(g < b))
            pvals.append(wilcoxon(g, b).pvalue)
            rows.append((regime, world, rs))
    put("SynGeoLo", min(geo)); put("SynGeoHi", max(geo))
    put("SynMsboLo", min(msbo)); put("SynMsboHi", max(msbo))
    put("SynOracleLo", min(oracle)); put("SynOracleHi", max(oracle))
    put("SynWinLo", min(wins), "{:.0f}"); put("SynWinHi", max(wins), "{:.0f}")
    put("SynPmax", max(pvals), "{:.0e}")
    # Table rows: median (mean) per method.
    keys = ["geo-kg", "geo-ts", "ms-bo", "ms-rand", "uniform-slack", "oracle-4step"]
    lines = []
    for regime, world, rs in rows:
        cells = []
        for k in keys:
            v = 100 * np.array([r[k] for r in rs])
            cells.append(f"{np.median(v):.2f}")
        g = np.array([r["geo-kg"] for r in rs]); b = np.array([r["ms-bo"] for r in rs])
        label = {"tight": "Tight", "slack": "Slack"}[regime] + " & " + \
            {"spec": "correct", "misspec": "misspecified"}[world]
        lines.append(label + " & " + " & ".join(cells) +
                     f" & {100 * np.mean(g < b):.0f}\\,\\% \\\\")
    (OUT / "table_synthetic.tex").write_text("\n".join(lines) + "\n")


def pilot():
    runs = json.loads(Path("results/pybamm_pilot.json").read_text())
    errs = [abs(c["pred"] - c["sim"]) / c["sim"] for r in runs for c in r["additivity"]]
    put("PilotAddErr", 100 * np.median(errs))
    put("PilotAddMax", 100 * max(errs))
    put("PilotAddN", len(errs), "{:d}")
    ps = [r["p"] for r in runs]
    put("PilotPLo", min(ps), "{:.1f}"); put("PilotPHi", max(ps), "{:.1f}")
    put("PilotRtwoMin", min(r["fit_r2"] for r in runs), "{:.3f}")
    gains, cases, wins, dec_better = [], 0, 0, 0
    tight_loss = []
    for r in runs:
        for b in r["budgets"]:
            wf, cv, dec = b["waterfill"], b["cccv"], b["decreasing"]
            if b["stretch"] == 1.1:
                if wf.get("complete") and cv.get("complete"):
                    tight_loss.append(100 * (wf["damage"] / cv["damage"] - 1))
                continue
            if wf.get("complete") and cv.get("complete"):
                cases += 1
                g = 100 * (1 - wf["damage"] / cv["damage"])
                gains.append(g)
                wins += g > 0
                if dec.get("complete") and dec["damage"] < wf["damage"]:
                    dec_better += 1
    put("PilotCases", cases, "{:d}"); put("PilotWins", wins, "{:d}")
    put("PilotGainLo", min(g for g in gains if g > 0)); put("PilotGainHi", max(gains))
    put("PilotDecBetter", dec_better, "{:d}")
    put("PilotTightLossLo", min(tight_loss)); put("PilotTightLossHi", max(tight_loss))


def structure():
    path = Path("results/fase2/structure_test.json")
    if not path.exists():
        put("StructHeadline", "[pending]")
        return
    rows = json.loads(path.read_text())
    rel = {}
    for r in rows:
        for fam in ("wf_cv", "dec_cv", "best4_cv"):
            if r[fam].get("complete") and r["cccv"].get("complete"):
                rel[(r["temp_c"], r["stretch"], fam)] = 100 * (r[fam]["damage"] / r["cccv"]["damage"] - 1)
    h1 = [rel[(r["temp_c"], r["stretch"], "wf_cv")] for r in rows
          if r["stretch"] in (1.3, 1.6, 2.0) and (r["temp_c"], r["stretch"], "wf_cv") in rel]
    h2 = [rel[(r["temp_c"], r["stretch"], "wf_cv")] for r in rows
          if r["stretch"] == 1.15 and (r["temp_c"], r["stretch"], "wf_cv") in rel]
    put("StructHOneWins", sum(v < 0 for v in h1), "{:d}")
    put("StructHOneN", len(h1), "{:d}")
    put("StructGainMax", -min(h1)); put("StructLossMax", max(h1))
    # Attempt 1 (crashed at 40 C, see deviation 1): its 10 C rows, parsed from the log.
    import re
    att = []
    for line in Path("results/fase2/test_attempt1_failed.txt").read_text().splitlines():
        m = re.match(r"T=10\.0 .* cccv ([\d.]+)\s+wf_cv ([\d.]+)", line)
        if m:
            att.append(100 * (1 - float(m.group(2)) / float(m.group(1))))
    put("StructAttemptLo", min(att)); put("StructAttemptHi", max(att))
    now10 = [-rel[(10.0, s_, "wf_cv")] for s_ in (1.15, 1.3, 1.6, 2.0)]
    put("StructTenLo", min(now10)); put("StructTenHi", max(now10))
    put("StructHTwoWorst", -max(h2)); put("StructHTwoBest", -min(h2))
    for temp, name in ((10.0, "StructAddTen"), (40.0, "StructAddForty")):
        errs = [abs(c["pred"] - c["sim"]) / c["sim"] for r in rows if r["temp_c"] == temp
                for c in r["additivity_wf_cv"] if abs(c["time_min"] / r["tau_min"] - 1) <= 0.10]
        put(name, 100 * np.median(errs))
    best4 = [rel[(r["temp_c"], r["stretch"], "best4_cv")] - rel[(r["temp_c"], r["stretch"], "wf_cv")]
             for r in rows if (r["temp_c"], r["stretch"], "best4_cv") in rel
             and (r["temp_c"], r["stretch"], "wf_cv") in rel]
    dec = [rel[(r["temp_c"], r["stretch"], "dec_cv")] - rel[(r["temp_c"], r["stretch"], "wf_cv")]
           for r in rows if (r["temp_c"], r["stretch"], "dec_cv") in rel
           and (r["temp_c"], r["stretch"], "wf_cv") in rel]
    put("StructBestFourBetter", sum(v < 0 for v in best4), "{:d}")
    spread = max(100 * (max(r[f]["damage"] for f in ("wf_cv", "dec_cv", "best4_cv"))
                        / min(r[f]["damage"] for f in ("wf_cv", "dec_cv", "best4_cv")) - 1)
                 for r in rows)
    put("StructShapeSpread", spread)
    best_gain = [100 * (1 - min(r[f]["damage"] for f in ("wf_cv", "dec_cv", "best4_cv"))
                        / r["cccv"]["damage"]) for r in rows]
    put("StructBestGainLo", min(best_gain)); put("StructBestGainHi", max(best_gain))
    time_eff = []
    for temp in (10.0, 40.0):
        rs = sorted([r for r in rows if r["temp_c"] == temp], key=lambda r: r["stretch"])
        time_eff.append(100 * (1 - rs[-1]["cccv"]["damage"] / rs[0]["cccv"]["damage"]))
    put("StructTimeEffLo", min(time_eff), "{:.0f}"); put("StructTimeEffHi", max(time_eff), "{:.0f}")
    ratio = [r10["cccv"]["damage"] / r40["cccv"]["damage"] for r10 in rows for r40 in rows
             if r10["temp_c"] == 10.0 and r40["temp_c"] == 40.0 and r10["stretch"] == r40["stretch"]]
    put("StructTempRatioLo", min(ratio)); put("StructTempRatioHi", max(ratio))
    put("StructDecBetter", sum(v < 0 for v in dec), "{:d}")
    put("StructN", len(rows), "{:d}")
    put("StructBestFourRuns", int(np.median([r["best4_cv"]["runs"] for r in rows])), "{:d}")
    hold = sum(v < 0 for v in h1) >= 5 and all(v <= 0 for v in h2)
    put("StructHeadline", "reduced the damage of a time-matched CC-CV charge in "
        f"{sum(v < 0 for v in h1)} of {len(h1)} preregistered comparisons"
        if hold else
        f"did not meet the preregistered criterion against time-matched CC-CV "
        f"({sum(v < 0 for v in h1)} of {len(h1)} comparisons)")
    lines = []
    for r in sorted(rows, key=lambda r: (r["temp_c"], r["stretch"])):
        def cell(f):
            e = r[f]
            return f"{e['damage']:.2f}" if e.get("complete") else "--"
        lines.append(f"{r['temp_c']:.0f} & {r['stretch']:.2f} & {r['tau_min']:.1f} & {cell('cccv')} & "
                     f"\\textbf{{{cell('wf_cv')}}} & {cell('dec_cv')} & {cell('best4_cv')} \\\\")
    (OUT / "table_structure.tex").write_text("\n".join(lines) + "\n")


def loop():
    path = Path("results/fase2/loop_test.json")
    if not path.exists():
        return
    rows = json.loads(path.read_text())
    keys = sorted({(r["temp_c"], r["stretch"], r["seed"]) for r in rows})
    diffs, rel = [], []
    for k in keys:
        g = {r["method"]: r for r in rows if (r["temp_c"], r["stretch"], r["seed"]) == k}
        diffs.append(g["ms-bo"]["rec_damage"] - g["geo-ts"]["rec_damage"])
        rel.append(100 * (g["ms-bo"]["rec_damage"] / g["geo-ts"]["rec_damage"] - 1))
    diffs = np.array(diffs)
    p = wilcoxon(diffs, alternative="greater").pvalue
    put("LoopN", len(keys), "{:d}")
    put("LoopWins", int(np.sum(diffs > 0)), "{:d}")
    put("LoopMedRel", float(np.median(rel)))
    put("LoopP", f"\\num{{{p:.1e}}}" if p < 0.01 else f"{p:.2f}")
    put("LoopVerdict", "confirmed" if p < 0.05 else "not confirmed")
    rand = []
    for k in keys:
        g = {r["method"]: r for r in rows if (r["temp_c"], r["stretch"], r["seed"]) == k}
        rand.append(100 * (g["ms-rand"]["rec_damage"] / g["geo-ts"]["rec_damage"] - 1))
    put("LoopRandMedRel", float(np.median(rand)))
    # percentile bootstrap of the median paired relative difference (post hoc, descriptive)
    boot = np.random.default_rng(0).choice(np.asarray(rel), (10000, len(rel)))
    lo, hi = np.percentile(np.median(boot, axis=1), [2.5, 97.5])
    put("LoopCILo", float(lo)); put("LoopCIHi", float(hi))
    put("LoopTimeCharges", int(np.median([r["time_charges"] for r in rows])), "{:d}")
    put("LoopBOMax", float(np.max(rel)))
    # geo-ts against the best true damage observed by any method in the same run
    gap = []
    for k in keys:
        g = {r["method"]: r for r in rows if (r["temp_c"], r["stretch"], r["seed"]) == k}
        best = min(r["best_true_observed"] for r in g.values())
        gap.append(100 * (g["geo-ts"]["rec_damage"] / best - 1))
    put("LoopGapObsMed", float(np.median(gap)))
    put("LoopGapObsMax", float(np.max(gap)))
    # geo-ts against the best of the four 2a families (which used many more DFN charges)
    spath = Path("results/fase2/structure_test.json")
    if spath.exists():
        best2a = {}
        for s in json.loads(spath.read_text()):
            best2a[(s["temp_c"], s["stretch"])] = min(
                s[f]["damage"] for f in ("cccv", "wf_cv", "dec_cv", "best4_cv") if s[f].get("complete"))
        gs = []
        for k in keys:
            g = {r["method"]: r for r in rows if (r["temp_c"], r["stretch"], r["seed"]) == k}
            gs.append(100 * (g["geo-ts"]["rec_damage"] / best2a[k[:2]] - 1))
        put("LoopGapStructMed", float(np.median(gs)))
        put("LoopGapStructMax", float(np.max(gs)))


def thermal():
    """Exploratory 2a condition: 25 C, lumped thermal model, 3C charger."""
    path = Path("results/fase2/structure_thermal.json")
    if not path.exists():
        return
    rows = sorted(json.loads(path.read_text()), key=lambda r: r["stretch"])
    put("ThermRtwo", max(r["fit"]["r2"] for r in rows), "{:.2f}")
    floor = [sum(a <= 1e-5 * max(r["fit"]["a"]) for a in r["fit"]["a"]) for r in rows]
    put("ThermFloorCells", max(floor), "{:d}")
    put("ThermCells", len(rows[0]["fit"]["a"]), "{:d}")
    put("ThermWFComplete", sum(bool(r["wf_cv"].get("complete")) for r in rows), "{:d}")
    put("ThermN", len(rows), "{:d}")
    best = [100 * (1 - r["best4_cv"]["damage"] / r["cccv"]["damage"]) for r in rows]
    dec = [100 * (1 - r["dec_cv"]["damage"] / r["cccv"]["damage"]) for r in rows]
    put("ThermBestLo", min(best)); put("ThermBestHi", max(best))
    put("ThermDecLo", min(dec)); put("ThermDecHi", max(dec))
    put("ThermTimeRise", 100 * (rows[-1]["cccv"]["damage"] / rows[0]["cccv"]["damage"] - 1), "{:.0f}")
    tm = [r["cccv"]["t_max"] for r in rows]
    put("ThermTmaxLo", min(tm), "{:.0f}"); put("ThermTmaxHi", max(tm), "{:.0f}")


def attia():
    """Phase 3d: the separable model on the public data of Attia et al. (2020)."""
    path = Path("results/fase3/attia.json")
    if not path.exists():
        return
    d = json.loads(path.read_text())
    m = d["metrics"]
    put("AttiaCells", d["n_train_cells"], "{:d}")
    put("AttiaProtocols", d["n_train_protocols"], "{:d}")
    put("AttiaP", d["separable_fit"]["p"], "{:.1f}")
    put("AttiaRho", m["separable"]["spearman"], "{:.2f}")
    put("AttiaPearson", m["separable"]["pearson"], "{:.2f}")
    pp = m["separable"]["perm_p"]
    put("AttiaPermP", pp, "{:.3f}")
    for k, name in (("gp", "GP"), ("quad", "Quad"), ("attia", "CLO")):
        put(f"AttiaRho{name}", m[k]["spearman"], "{:.2f}")
        put(f"AttiaPearson{name}", m[k]["pearson"], "{:.2f}")
    for k, name in (("separable", "Sep"), ("gp", "GP"), ("quad", "Quad")):
        put(f"AttiaLopo{name}", m[k]["lopo_rmse_log"], "{:.3f}")
    wf = d["waterfill"]
    put("AttiaWF", "--".join(f"{c:.2f}" for c in wf["I"]))
    put("AttiaWFLife", wf["pred_life"], "{:.0f}")
    put("AttiaTopLife", wf["pred_attia_top"], "{:.0f}")
    put("AttiaWFGain", 100 * (wf["pred_life"] / wf["pred_attia_top"] - 1), "{:.1f}")
    s = d["spread"]
    put("AttiaSD", s["within_protocol_sd"], "{:.0f}")
    put("AttiaSDRel", 100 * s["within_protocol_sd"] / s["top5_range"][1], "{:.0f}")
    put("AttiaTopLo", s["top5_range"][0], "{:.0f}")
    put("AttiaTopHi", s["top5_range"][1], "{:.0f}")
    put("AttiaAllLo", s["all_range"][0], "{:.0f}")
    put("AttiaWorstLoss", 100 * (1 - s["all_range"][0] / s["all_range"][1]), "{:.0f}")
    put("AttiaTopSpread", 100 * (s["top5_range"][1] / s["top5_range"][0] - 1), "{:.0f}")
    beta = d["separable_fit"]["beta"]
    put("AttiaBetaZero", "zero" if beta == 0 else f"{beta:.2e}")


PENDING = ["StructHOneWins", "StructHOneN", "StructGainMax", "StructLossMax", "StructHTwoWorst",
           "StructHTwoBest", "StructAddTen", "StructAddForty", "StructBestFourBetter",
           "StructAttemptLo", "StructAttemptHi", "StructTenLo", "StructTenHi", "StructShapeSpread", "StructBestGainLo", "StructBestGainHi",
           "StructTimeEffLo", "StructTimeEffHi", "StructTempRatioLo", "StructTempRatioHi",
           "StructDecBetter", "StructN", "StructBestFourRuns", "LoopN", "LoopWins", "LoopMedRel",
           "LoopP", "LoopVerdict", "LoopRandMedRel", "LoopTimeCharges", "LoopBOMax",
           "LoopGapObsMed", "LoopGapObsMax", "LoopCILo", "LoopCIHi", "LoopGapStructMed", "LoopGapStructMax",
           "ThermRtwo", "ThermFloorCells", "ThermCells", "ThermWFComplete", "ThermN", "ThermBestLo",
           "ThermBestHi", "ThermDecLo", "ThermDecHi", "ThermTimeRise", "ThermTmaxLo", "ThermTmaxHi"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in PENDING:
        NUM[name] = "[pending]"
    synthetic()
    pilot()
    structure()
    loop()
    thermal()
    attia()
    tex = "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(NUM.items()))
    (OUT / "macros.tex").write_text(tex + "\n")
    (OUT / "numbers.json").write_text(json.dumps(NUM, indent=1))
    print(json.dumps(NUM, indent=1))


if __name__ == "__main__":
    main()
