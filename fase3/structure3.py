"""Phase 3a: robustness of the phase-2a structure results.

For one condition (ambient temperature, degradation variant, time budget):
  1. ten CC probe charges give psi(q, I); two fits:
       single p   psi_k = b_k + a_k I^(p-1), one p for all cells (as in phase 2)
       per-cell p psi_k = b_k + a_k I^(p_k-1), one p_k per SOC cell
  2. protocol families, all with the CV clamp and matched to tau by bisection:
       cccv, wf_cv, dec_cv            as in phase 2a
       wf_pk_cv   water-filling of the per-cell fit at tau (not scale-invariant,
                  so the shape is computed at tau and the scale then matched)
       best4_cv   as in phase 2a (Nelder-Mead over 4 windows), if best4_evals > 0
       best12_cv  CMA-ES over the 12 cell rates (11 free log-ratios), started
                  from the best shape found so far, if fine_evals > 0: a proxy
                  for the optimum of the voltage-constrained control problem
                  within piecewise-constant protocols on the SOC grid.

Degradation variants (fase3/variants.py): okane (phase 2), slowplating
(plating kinetic constant / 10), steepplating (/ 10 and plating transfer
coefficient 0.9: damage strongly dependent on current).

Usage: python -m fase3.structure3 --variant okane --temps 10 40 --stretch 1.3 1.6 --fine-evals 300 --out ...
"""

from __future__ import annotations

import argparse
import json
import time
from multiprocessing import Pool
from pathlib import Path

import cma
import numpy as np
from scipy.optimize import minimize, nnls

from fase2 import dfn
from geocharge import waterfill_convex

from .variants import make_cell

WINDOWS = np.minimum((np.arange(dfn.N_CELLS) * 4) // dfn.N_CELLS, 3)


def fit_per_cell(psi: np.ndarray) -> dict:
    """psi_k(I) = b_k + a_k I^(p_k - 1) with NNLS per cell and exponent; same rules
    as dfn.fit_power_law for cells reached by fewer than three probe rates."""
    rates = np.asarray(dfn.PROBE_RATES)
    n = psi.shape[1]
    a, b, p = np.zeros(n), np.zeros(n), np.full(n, np.nan)
    sse_tot = 0.0
    counts = np.isfinite(psi).sum(axis=0)
    for k in range(n):
        ok = np.isfinite(psi[:, k])
        if ok.sum() < 3:
            continue
        best = None
        for alpha in np.linspace(0.2, 6.0, 291):
            X = np.column_stack([np.ones(ok.sum()), rates[ok] ** alpha])
            coef, _ = nnls(X, psi[ok, k])
            sse = float(np.sum((X @ coef - psi[ok, k]) ** 2))
            if best is None or sse < best[0]:
                best = (sse, alpha, coef)
        sse, alpha, coef = best
        b[k], a[k], p[k] = coef[0], coef[1], alpha + 1
        sse_tot += sse
    good = np.flatnonzero(counts >= 3)
    for k in np.flatnonzero(counts < 3):
        j = good[np.argmin(np.abs(good - k))]
        a[k], p[k] = a[j], p[j]
        X = np.column_stack([np.ones(np.isfinite(psi[:, k]).sum()),
                             rates[np.isfinite(psi[:, k])] ** (p[k] - 1)])
        if X.shape[0]:
            b[k] = max(float(np.mean(psi[np.isfinite(psi[:, k]), k] - a[k] * X[:, 1])), 0.0)
    a = np.maximum(a, 1e-6 * float(a.max()))
    ok = np.isfinite(psi)
    total = float(np.sum((psi[ok] - psi[ok].mean()) ** 2))
    return {"p": p, "a": a, "b": b, "r2": 1 - sse_tot / total}


def wf_per_cell_shape(a, p, tau_h):
    """Rates of the minimizer of sum_k h_k a_k s_k^(1-p_k) with sum_k h_k s_k = tau.

    Cells with p_k <= 1 (damage per unit charge not increasing with current) get
    an exponent of 1.05 so that the problem stays strictly convex."""
    pe = np.maximum(p, 1.05)

    def slope(s):
        return a * (pe - 1) * s ** (-pe)

    def value(s):
        return a * s ** (1 - pe)

    prof = waterfill_convex(slope, value, dfn.H, tau_h)
    rates = 1.0 / prof.s
    return rates / rates.mean()


def _strip(match: dict) -> dict:
    return {k: v for k, v in match.items() if not k.startswith("trace")}


def _match(cell, shape, tau, x_hint=None):
    """Match the scale of a shape to tau; a narrow bracket around a hint first."""
    run_at = lambda x: cell.run(x * shape)  # noqa: E731
    if x_hint is not None:
        lo, hi = x_hint / 1.25, min(x_hint * 1.25, cell.max_rate)
        if hi > lo:
            m = dfn.match_time(run_at, tau, lo, hi, iters=8)
            if m["complete"]:
                return m
    return dfn.match_time(run_at, tau, 0.1, cell.max_rate, iters=8)


def match_fast(cell, shape, tau, x0, tol=0.003, max_runs=7):
    """Secant search in (log x, log t) for time(x * shape) = tau, started at x0.

    Used inside the fine search only; the damage at tau is interpolated linearly
    in time between the two runs closest to tau (both within a few tol * tau).
    Returns None when it does not converge, and the caller falls back to
    dfn.match_time."""
    pts = []
    x = float(np.clip(x0, 0.1, cell.max_rate))
    for _ in range(max_runs):
        tr = cell.run(x * shape)
        if not tr["complete"]:
            return None
        pts.append((x, tr["time_h"], tr["damage"]))
        if len(pts) >= 2 and abs(tr["time_h"] - tau) <= 0.5 * tol * tau:
            break
        if len(pts) == 1:
            x_new = x * tr["time_h"] / tau
        else:
            (x1, t1, _), (x2, t2, _) = pts[-2], pts[-1]
            if abs(np.log(t2 / t1)) < 1e-9:
                return None
            slope = np.log(t2 / t1) / np.log(x2 / x1)
            x_new = x2 * np.exp(np.log(tau / t2) / slope)
        x_new = float(np.clip(x_new, 0.1, cell.max_rate))
        if abs(x_new - x) < 1e-9:
            return None
        x = x_new
    two = sorted(pts, key=lambda pt: abs(pt[1] - tau))[:2]
    (xa, ta, da), (xb, tb, db) = two
    if abs(ta - tau) > 2 * tol * tau or abs(tb - tau) > 6 * tol * tau or abs(ta - tb) < 1e-12:
        return None
    w = (tau - ta) / (tb - ta)
    return {"complete": True, "damage": float(da + w * (db - da)), "x": float(xa + w * (xb - xa)),
            "runs": len(pts)}


def condition(args):
    temp_c, variant, stretch, best4_evals, fine_evals, seed = args
    t0 = time.time()
    cell = make_cell(temp_c, variant)
    psi, reach = cell.probe()
    fit = dfn.fit_power_law(psi)
    fit_pk = fit_per_cell(psi)
    fastest = cell.cccv(cell.max_rate)
    tau = stretch * fastest["time_h"]
    out = {"temp_c": temp_c, "variant": variant, "stretch": stretch, "tau_min": tau * 60,
           "fastest_min": fastest["time_h"] * 60, "psi": np.where(np.isfinite(psi), psi, -1).tolist(),
           "fit": {"p": fit["p"], "r2": fit["r2"], "a": fit["a"].tolist(), "b": fit["b"].tolist()},
           "fit_pk": {"p": fit_pk["p"].tolist(), "r2": fit_pk["r2"], "a": fit_pk["a"].tolist(),
                      "b": fit_pk["b"].tolist()},
           "reach": reach.tolist()}
    shapes = {}
    out["cccv"] = _strip(dfn.match_time(lambda x: cell.cccv(x), tau, 0.2, cell.max_rate))

    shapes["wf_cv"] = fit["a"] ** (-1.0 / fit["p"])
    shapes["wf_cv"] /= shapes["wf_cv"].mean()
    shapes["dec_cv"] = (1.5 - dfn.CENTERS) / (1.5 - dfn.CENTERS).mean()
    try:
        shapes["wf_pk_cv"] = wf_per_cell_shape(fit_pk["a"], fit_pk["p"], tau)
    except Exception as exc:  # noqa: BLE001
        out["wf_pk_cv"] = {"complete": False, "reason": f"shape: {exc}"}
    for fam in ("wf_cv", "dec_cv", "wf_pk_cv"):
        if fam in shapes:
            m = _match(cell, shapes[fam], tau)
            out[fam] = _strip(m) | {"shape": shapes[fam].tolist()}

    if best4_evals > 0:
        history = []

        def objective4(z):
            f = np.exp(np.concatenate([[0.0], z]))[WINDOWS]
            f = f / f.mean()
            m = dfn.match_time(lambda x: cell.run(x * f), tau, 0.1, cell.max_rate, iters=8)
            val = m["damage"] if m["complete"] else 1e6
            history.append({"damage": val, "shape": f.tolist(), "runs": m["runs"],
                            "complete": m["complete"], "x": m.get("x")})
            return val

        z0 = np.log((1.5 - np.array([0.175, 0.325, 0.475, 0.625])) / 1.325)[1:]
        minimize(objective4, z0, method="Nelder-Mead",
                 options={"maxfev": best4_evals, "xatol": 1e-3, "fatol": 1e-4})
        best = min(history, key=lambda h: h["damage"])
        out["best4_cv"] = {"damage": best["damage"], "complete": best["complete"],
                           "shape": best["shape"], "x": best["x"], "evals": len(history),
                           "runs": int(sum(h["runs"] for h in history))}

    if fine_evals > 0:
        starts = [(out[f]["damage"], np.asarray(out[f]["shape"]), out[f].get("x"))
                  for f in ("wf_cv", "dec_cv", "wf_pk_cv", "best4_cv")
                  if f in out and out[f].get("complete")]
        d0, shape0, x0 = min(starts, key=lambda s: s[0])
        z0 = np.log(shape0 / shape0[0])[1:]
        state = {"x": x0, "runs": 0}
        history = []

        def objective12(z):
            f = np.exp(np.concatenate([[0.0], z]))
            f = f / f.mean()
            m = match_fast(cell, f, tau, state["x"]) if state["x"] else None
            if m is None:
                m = _match(cell, f, tau, state["x"])
            state["runs"] += m["runs"]
            if not m["complete"]:
                history.append({"damage": None})
                return 1e6
            history.append({"damage": m["damage"], "shape": f.tolist(), "x": m["x"]})
            if m["damage"] <= min(h["damage"] for h in history if h["damage"] is not None):
                state["x"] = m["x"]
            return m["damage"]

        objective12(z0)  # the starting shape is part of the search
        es = cma.CMAEvolutionStrategy(z0, 0.15, {"seed": seed + 1, "maxfevals": fine_evals - 1,
                                                 "bounds": [-2.5, 2.5], "verbose": -9})
        while not es.stop():
            zs = es.ask()
            es.tell(zs, [objective12(z) for z in zs])
        ok = [h for h in history if h["damage"] is not None]
        best = min(ok, key=lambda h: h["damage"])
        # re-evaluate the best shape with the same matching as the other families
        f_best = np.asarray(best["shape"])
        final = _match(cell, f_best, tau, best["x"])
        state["runs"] += final["runs"]
        out["best12_cv"] = {"damage": final.get("damage", best["damage"]),
                            "complete": final["complete"], "search_damage": best["damage"],
                            "shape": best["shape"], "x": final.get("x", best["x"]),
                            "evals": len(history), "runs": state["runs"],
                            "start_damage": d0,
                            "trajectory": np.minimum.accumulate(
                                [h["damage"] if h["damage"] is not None else np.inf
                                 for h in history]).tolist()}

    out["dfn_calls"] = cell.calls
    out["seconds"] = time.time() - t0
    fams = ("cccv", "wf_cv", "wf_pk_cv", "dec_cv", "best4_cv", "best12_cv")
    print(f"[{variant}] T={temp_c} x{stretch} tau={tau*60:.1f}min  "
          + "  ".join(f"{k} {out[k].get('damage', float('nan')):.3f}" for k in fams if k in out)
          + f"  ({out['seconds']:.0f}s)", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="okane")
    ap.add_argument("--temps", type=float, nargs="+", default=[25.0])
    ap.add_argument("--stretch", type=float, nargs="+", default=[1.15, 1.3, 1.6, 2.0])
    ap.add_argument("--best4-evals", type=int, default=25)
    ap.add_argument("--fine-evals", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    jobs = [(t, args.variant, s, args.best4_evals, args.fine_evals, args.seed)
            for t in args.temps for s in args.stretch]
    with Pool(args.workers) as pool:
        results = pool.map(condition, jobs, chunksize=1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=1, default=float))


if __name__ == "__main__":
    main()
