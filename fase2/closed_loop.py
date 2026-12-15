"""Phase 2b: closed-loop learning on the DFN with a budget of damage measurements.

The expensive observation in practice is the damage of a protocol (it needs
many cycles); the charging time of a protocol needs a single charge.  So each
method proposes a protocol *shape* (relative C-rates per SOC cell), its scale is
matched to the time budget tau by bisection (time-only charges, not counted),
and the damage at tau is measured with multiplicative noise; this costs one unit
of the budget.  All charges run with the CV clamp, so every protocol is
admissible.

Methods (same 4 initial random 4-window shapes):
  geo-ts   geocharge model y = beta + sum_k a_k F_k(p) + noise, F from the executed
           traces, GP on a(q), Bayesian averaging over p; Thompson sampling
           proposes the water-filling shape a^(-1/p) of a posterior draw; the
           final recommendation is the water-filling shape of the posterior mean.
  ms-bo    GP (Matern 5/2) on log damage over the 3 log-ratios of a 4-window
           shape, expected improvement over 2000 random candidates; final
           recommendation = evaluated shape with the lowest posterior mean.
  ms-rand  random 4-window shapes; final recommendation = best observed.

Score: noiseless damage at tau of the final recommendation.

Usage: python -m fase2.closed_loop --temps 25 --stretch 1.3 1.6 --seeds 0 1 2 --out results/fase2/loop_dev.json
"""

from __future__ import annotations

import argparse
import json
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.stats import norm

from geocharge import DamageModel, waterfill_mixture

from . import dfn

P_GRID = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 6.0)
WINDOWS = np.minimum((np.arange(dfn.N_CELLS) * 4) // dfn.N_CELLS, 3)


class Lab:
    """A DFN cell, a time budget and a noisy damage measurement."""

    def __init__(self, temp_c, thermal, stretch, noise, seed, max_rate=dfn.MAX_RATE):
        self.cell = dfn.Cell(temp_c, thermal, max_rate)
        self.tau = stretch * self.cell.cccv(self.cell.max_rate)["time_h"]
        self.noise = noise
        self.rng = np.random.default_rng(10_000 + seed)
        self.time_charges = 0
        self.measurements = 0

    def execute(self, shape):
        """Match the scale of ``shape`` to tau; returns the matched result with features."""
        shape = np.asarray(shape, float) / np.mean(shape)
        m = dfn.match_time(lambda x: self.cell.run(x * shape), self.tau, 0.1, self.cell.max_rate,
                           iters=8, tol=0.005)
        self.time_charges += m["runs"]
        if not m["complete"]:
            return None
        fast, slow = m["trace_fast"], m["trace_slow"]
        w = (slow["time_h"] - self.tau) / max(slow["time_h"] - fast["time_h"], 1e-12)
        rows = {p: (1 - w) * dfn.cell_features(slow, p) + w * dfn.cell_features(fast, p)
                for p in P_GRID}
        return {"damage": m["damage"], "rows": rows, "x": m["x"]}

    def measure(self, result):
        self.measurements += 1
        return result["damage"] * float(np.exp(self.noise * self.rng.standard_normal()))


def random_shape(rng):
    f = np.exp(rng.uniform(np.log(1 / 3), np.log(3), 4))
    return f[WINDOWS]


def wf_shape(coefs, powers):
    """Water-filling shape (no current floor; the CV clamp handles the voltage)."""
    prof = waterfill_mixture(coefs, powers, dfn.H, 1.0)
    rates = 1.0 / prof.s
    return rates / rates.mean()


def run_geo(lab, n0, budget, seed):
    rng = np.random.default_rng(seed + 77)
    model = DamageModel(dfn.CENTERS, dfn.H, p_grid=P_GRID, rel_noise=max(lab.noise, 0.005),
                        offset=True)
    init = np.random.default_rng(seed)
    trail = []
    while lab.measurements < budget:
        if lab.measurements < n0:
            shape = random_shape(init)
        else:
            model.fit()
            j = rng.choice(len(model.weights), p=model.weights)
            post = model.posteriors[j]
            a = np.maximum(post.sample(rng, 1)[0], 1e-6 * max(post.mean.max(), 1e-12))
            shape = wf_shape(a[None, :], [post.p])
        res = lab.execute(shape)
        if res is None:
            trail.append({"shape": shape.tolist(), "complete": False})
            lab.measurements += 1
            continue
        y = lab.measure(res)
        model.add(None, y, rows=res["rows"])
        trail.append({"shape": shape.tolist(), "y": y, "true": res["damage"]})
    model.fit()
    coefs, powers = model.expected_damage_terms(floor=1e-6)
    rec = wf_shape(coefs, powers)
    p_map = float(model.map.p)
    return rec, trail, {"p_map": p_map, "weights": model.weights.tolist()}


def _matern(x, y, length):
    d = np.sqrt(((x[:, None, :] - y[None, :, :]) ** 2).sum(-1)) / length
    return (1 + np.sqrt(5) * d + 5 * d**2 / 3) * np.exp(-np.sqrt(5) * d)


def _gp(x, y):
    mu, sd = y.mean(), y.std() + 1e-12
    z = (y - mu) / sd
    best = None
    for length in (0.25, 0.5, 1.0, 2.0):
        for noise in (1e-4, 1e-2, 0.1, 0.3):
            K = _matern(x, x, length) + noise * np.eye(len(x))
            L = np.linalg.cholesky(K)
            alpha = np.linalg.solve(L.T, np.linalg.solve(L, z))
            ev = -0.5 * z @ alpha - np.log(np.diag(L)).sum()
            if best is None or ev > best[0]:
                best = (ev, length, L, alpha)
    _, length, L, alpha = best

    def predict(xs):
        k = _matern(xs, x, length)
        v = np.linalg.solve(L, k.T)
        return mu + sd * (k @ alpha), sd * np.sqrt(np.maximum(1 - (v**2).sum(0), 1e-12))

    return predict


def run_ms(lab, n0, budget, seed, use_bo):
    rng = np.random.default_rng(seed + 99)
    init = np.random.default_rng(seed)
    X, Y, trail = [], [], []
    while lab.measurements < budget:
        if lab.measurements < n0 or not use_bo or len(Y) < 2:
            shape = random_shape(init if lab.measurements < n0 else rng)
        else:
            pred = _gp(np.array(X), np.log(Y))
            cand = rng.uniform(np.log(1 / 3), np.log(3), (2000, 3))
            m, s = pred(cand)
            best = np.log(min(Y))
            z = (best - m) / s
            ei = (best - m) * norm.cdf(z) + s * norm.pdf(z)
            c = cand[int(np.argmax(ei))]
            shape = np.exp(np.concatenate([[0.0], c]))[WINDOWS]
        res = lab.execute(shape)
        lab_x = np.log(shape[[0, 3, 6, 9]] / shape[0])[1:]
        if res is None:
            trail.append({"shape": shape.tolist(), "complete": False})
            lab.measurements += 1
            continue
        y = lab.measure(res)
        X.append(lab_x)
        Y.append(y)
        trail.append({"shape": shape.tolist(), "y": y, "true": res["damage"]})
    if use_bo:
        pred = _gp(np.array(X), np.log(Y))
        k = int(np.argmin(pred(np.array(X))[0]))
    else:
        k = int(np.argmin(Y))
    rec = np.exp(np.concatenate([[0.0], X[k]]))[WINDOWS]
    return rec, trail, {}


def job(args):
    temp_c, thermal, stretch, noise, seed, method, n0, budget, max_rate = args
    t0 = time.time()
    lab = Lab(temp_c, thermal, stretch, noise, seed, max_rate)
    if method == "geo-ts":
        rec, trail, info = run_geo(lab, n0, budget, seed)
    else:
        rec, trail, info = run_ms(lab, n0, budget, seed, use_bo=(method == "ms-bo"))
    final = lab.execute(rec)
    out = {"temp_c": temp_c, "thermal": thermal, "stretch": stretch, "noise": noise,
           "max_rate": max_rate,
           "seed": seed, "method": method, "tau_min": lab.tau * 60,
           "rec_shape": np.asarray(rec).tolist(),
           "rec_damage": None if final is None else final["damage"],
           "best_true_observed": min((t["true"] for t in trail if "true" in t), default=None),
           "trail": trail, "info": info, "time_charges": lab.time_charges,
           "seconds": time.time() - t0}
    print(f"T={temp_c} {thermal} x{stretch} noise={noise} seed={seed} {method}: "
          f"rec {out['rec_damage']}  ({out['seconds']:.0f}s)", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--temps", type=float, nargs="+", default=[25.0])
    ap.add_argument("--thermal", default="isothermal")
    ap.add_argument("--stretch", type=float, nargs="+", default=[1.3, 1.6])
    ap.add_argument("--noise", type=float, nargs="+", default=[0.02])
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--methods", nargs="+", default=["geo-ts", "ms-bo", "ms-rand"])
    ap.add_argument("--n0", type=int, default=4)
    ap.add_argument("--budget", type=int, default=10)
    ap.add_argument("--max-rate", type=float, default=dfn.MAX_RATE)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    jobs = [(t, args.thermal, s, nz, sd, m, args.n0, args.budget, args.max_rate)
            for t in args.temps for s in args.stretch for nz in args.noise
            for sd in args.seeds for m in args.methods]
    with Pool(args.workers) as pool:
        results = pool.map(job, jobs, chunksize=1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=1, default=float))


if __name__ == "__main__":
    main()
