"""Phase 2a: is the water-filling + CV-clamp structure better at equal charging time?

For one condition (ambient temperature, thermal model, time budget):
  1. ten CC probe charges give psi(q, I) and the fit psi = b + a I^(p-1);
  2. tau_min is the time of CC-CV at the charger cap (the fastest admissible charge);
     the budget is tau = stretch * tau_min;
  3. every protocol family is executed with the CV clamp and matched to tau by
     bisection on one scale x (damage interpolated at exactly tau):
       cccv      CC at x C, then CV                     (industry standard)
       wf_cv     I_k = x * a_k^(-1/p), clamped           (geocharge structure)
       dec_cv    I_k = x * (1.5 - q_k), clamped          (decreasing heuristic)
       best4_cv  4 SOC windows at x * f_w, shape f found by Nelder-Mead on the DFN
  4. the damage of every wf_cv run is compared with the model prediction
     sum_k h_k b_k + sum_k a_k F_k(p) from the executed trace (additivity check).

Usage: python -m fase2.structure --temps 25 --stretch 1.15 1.3 1.6 2.0 --out results/fase2/structure_dev.json
"""

from __future__ import annotations

import argparse
import json
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from . import dfn


def _strip(match: dict) -> dict:
    out = {k: v for k, v in match.items() if not k.startswith("trace")}
    if "trace_fast" in match:
        out["rates_fast"] = np.round(match["trace_fast"]["planned"], 4).tolist() \
            if "planned" in match["trace_fast"] else None
    return out


def condition(args):
    temp_c, thermal, stretch, search_evals, max_rate = args
    t0 = time.time()
    cell = dfn.Cell(temp_c, thermal, max_rate)
    psi, reach = cell.probe()
    fit = dfn.fit_power_law(psi)
    a, b, p = fit["a"], fit["b"], fit["p"]
    fastest = cell.cccv(cell.max_rate)
    tau = stretch * fastest["time_h"]
    out = {"temp_c": temp_c, "thermal": thermal, "stretch": stretch, "max_rate": max_rate, "tau_min": tau * 60,
           "fastest_min": fastest["time_h"] * 60, "fit": {"p": p, "r2": fit["r2"],
           "a": a.tolist(), "b": b.tolist()}, "reach": reach.tolist()}

    out["cccv"] = _strip(dfn.match_time(lambda x: cell.cccv(x), tau, 0.2, cell.max_rate))

    shape_wf = a ** (-1.0 / p)
    shape_wf = shape_wf / shape_wf.mean()
    checks = []

    def run_wf(x):
        tr = cell.run(x * shape_wf)
        if tr["complete"]:
            pred = float(dfn.H @ b + a @ dfn.cell_features(tr, p))
            checks.append({"sim": tr["damage"], "pred": pred, "time_min": tr["time_h"] * 60})
        return tr

    out["wf_cv"] = _strip(dfn.match_time(run_wf, tau, 0.1, cell.max_rate))
    out["additivity_wf_cv"] = checks

    shape_dec = (1.5 - dfn.CENTERS) / (1.5 - dfn.CENTERS).mean()
    out["dec_cv"] = _strip(dfn.match_time(lambda x: cell.run(x * shape_dec), tau, 0.1,
                                          cell.max_rate))

    windows = np.minimum((np.arange(dfn.N_CELLS) * 4) // dfn.N_CELLS, 3)
    history = []

    def objective(z):
        f = np.exp(np.concatenate([[0.0], z]))[windows]
        f = f / f.mean()
        m = dfn.match_time(lambda x: cell.run(x * f), tau, 0.1, cell.max_rate, iters=8)
        val = m["damage"] if m["complete"] else 1e6
        history.append({"damage": val, "shape": np.exp(np.concatenate([[0.0], z])).tolist(),
                        "runs": m["runs"], "complete": m["complete"]})
        return val

    # Start from the decreasing heuristic restricted to 4 windows.
    z0 = np.log((1.5 - np.array([0.175, 0.325, 0.475, 0.625])) / 1.325)[1:]
    minimize(objective, z0, method="Nelder-Mead",
             options={"maxfev": search_evals, "xatol": 1e-3, "fatol": 1e-4})
    best = min(history, key=lambda h: h["damage"])
    out["best4_cv"] = {"damage": best["damage"], "complete": best["complete"],
                       "shape": best["shape"], "evals": len(history),
                       "runs": int(sum(h["runs"] for h in history))}
    out["dfn_calls"] = cell.calls
    out["seconds"] = time.time() - t0
    print(f"T={temp_c} {thermal} x{stretch} tau={tau*60:.1f}min  "
          + "  ".join(f"{k} {out[k].get('damage', float('nan')):.3f}"
                      for k in ("cccv", "wf_cv", "dec_cv", "best4_cv"))
          + f"  ({out['seconds']:.0f}s)", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--temps", type=float, nargs="+", default=[25.0])
    ap.add_argument("--thermal", default="isothermal")
    ap.add_argument("--stretch", type=float, nargs="+", default=[1.15, 1.3, 1.6, 2.0])
    ap.add_argument("--search-evals", type=int, default=25)
    ap.add_argument("--max-rate", type=float, default=dfn.MAX_RATE)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    jobs = [(t, args.thermal, s, args.search_evals, args.max_rate)
            for t in args.temps for s in args.stretch]
    with Pool(args.workers) as pool:
        results = pool.map(condition, jobs, chunksize=1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=1, default=float))


if __name__ == "__main__":
    main()
