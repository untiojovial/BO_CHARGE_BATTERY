"""Phase 3b: stronger black-box baselines for the closed loop of phase 2b.

Same Lab (time matching, 2 % multiplicative noise, budget 10, same 4 initial
random 4-window shapes per seed) as fase2/closed_loop.py.  New methods:

  ms-bo-ard  BO over the 3 log-ratios of a 4-window shape, Matern-5/2 GP with one
             length scale per dimension (ARD, chosen by marginal likelihood on a
             grid), expected improvement maximized over 5000 random candidates
             plus local perturbations of the 20 best; recommendation = evaluated
             shape with the lowest posterior mean.
  wf-bo      BO over a smooth 2-parameter family of 12-cell shapes
             f(q) = exp(t1 z + t2 z^2), z = (q - 0.4) / 0.3 in [-1, 1], t in [-2, 2]^2.
             The family contains the iso-damage shapes of a(q) = exp(k q + c q^2),
             so it gives black-box BO the same structural prior as geocharge;
             its 4 initial shapes are random points of the family.

The comparison is with geo-ts of results/fase2/loop_test.json (same seeds,
same Lab; geo-ts is deterministic given the seed).

Usage: python -m fase3.loop3 --temps 10 40 --stretch 1.3 1.6 --seeds 0 1 2 3 --out results/fase3/loop3_test.json
"""

from __future__ import annotations

import argparse
import itertools
import json
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.stats import norm

from fase2 import dfn
from fase2.closed_loop import WINDOWS, Lab, random_shape

Z = (dfn.CENTERS - 0.4) / 0.3


def _matern_ard(x, y, length):
    d = np.sqrt((((x[:, None, :] - y[None, :, :]) / length) ** 2).sum(-1))
    return (1 + np.sqrt(5) * d + 5 * d**2 / 3) * np.exp(-np.sqrt(5) * d)


def gp_ard(x, y, grid=(0.3, 0.7, 1.5, 3.0), noises=(1e-4, 1e-2, 0.1)):
    mu, sd = y.mean(), y.std() + 1e-12
    z = (y - mu) / sd
    best = None
    for length in itertools.product(grid, repeat=x.shape[1]):
        length = np.array(length)
        for noise in noises:
            K = _matern_ard(x, x, length) + noise * np.eye(len(x))
            L = np.linalg.cholesky(K)
            alpha = np.linalg.solve(L.T, np.linalg.solve(L, z))
            ev = -0.5 * z @ alpha - np.log(np.diag(L)).sum()
            if best is None or ev > best[0]:
                best = (ev, length, L, alpha)
    _, length, L, alpha = best

    def predict(xs):
        k = _matern_ard(xs, x, length)
        v = np.linalg.solve(L, k.T)
        return mu + sd * (k @ alpha), sd * np.sqrt(np.maximum(1 - (v**2).sum(0), 1e-12))

    return predict


def _ei_argmax(pred, best_y, cand):
    m, s = pred(cand)
    zz = (best_y - m) / s
    ei = (best_y - m) * norm.cdf(zz) + s * norm.pdf(zz)
    return cand[int(np.argmax(ei))], ei


def smooth_shape(t):
    f = np.exp(t[0] * Z + t[1] * Z**2)
    return f / f.mean()


def run_bo(lab, n0, budget, seed, method):
    rng = np.random.default_rng(seed + 99)
    init = np.random.default_rng(seed)
    X, Y, trail = [], [], []
    lo, hi = (np.log(1 / 3), np.log(3)) if method == "ms-bo-ard" else (-2.0, 2.0)
    dim = 3 if method == "ms-bo-ard" else 2
    while lab.measurements < budget:
        if lab.measurements < n0 or len(Y) < 2:
            src = init if lab.measurements < n0 else rng
            if method == "ms-bo-ard":
                shape = random_shape(src)
                x = np.log(shape[[0, 3, 6, 9]] / shape[0])[1:]
            else:
                x = src.uniform(lo, hi, dim)
                shape = smooth_shape(x)
        else:
            pred = gp_ard(np.array(X), np.log(Y))
            cand = rng.uniform(lo, hi, (5000, dim))
            m, _ = pred(np.array(X))
            top = np.array(X)[np.argsort(m)[:min(20, len(X))]]
            local = np.clip(np.repeat(top, 50, 0) + 0.15 * rng.standard_normal((len(top) * 50, dim)),
                            lo, hi)
            x, _ = _ei_argmax(pred, np.log(min(Y)), np.vstack([cand, local]))
            shape = (np.exp(np.concatenate([[0.0], x]))[WINDOWS] if method == "ms-bo-ard"
                     else smooth_shape(x))
        res = lab.execute(shape)
        if res is None:
            trail.append({"shape": np.asarray(shape).tolist(), "complete": False})
            lab.measurements += 1
            continue
        y = lab.measure(res)
        X.append(np.asarray(x, float))
        Y.append(y)
        trail.append({"shape": np.asarray(shape).tolist(), "y": y, "true": res["damage"]})
    pred = gp_ard(np.array(X), np.log(Y))
    k = int(np.argmin(pred(np.array(X))[0]))
    rec = (np.exp(np.concatenate([[0.0], X[k]]))[WINDOWS] if method == "ms-bo-ard"
           else smooth_shape(X[k]))
    return rec, trail


def job(args):
    temp_c, stretch, noise, seed, method, n0, budget = args
    t0 = time.time()
    lab = Lab(temp_c, "isothermal", stretch, noise, seed)
    rec, trail = run_bo(lab, n0, budget, seed, method)
    final = lab.execute(rec)
    out = {"temp_c": temp_c, "stretch": stretch, "noise": noise, "seed": seed, "method": method,
           "tau_min": lab.tau * 60, "rec_shape": np.asarray(rec).tolist(),
           "rec_damage": None if final is None else final["damage"],
           "best_true_observed": min((t["true"] for t in trail if "true" in t), default=None),
           "trail": trail, "time_charges": lab.time_charges, "seconds": time.time() - t0}
    print(f"T={temp_c} x{stretch} seed={seed} {method}: rec {out['rec_damage']} "
          f"({out['seconds']:.0f}s)", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--temps", type=float, nargs="+", default=[25.0])
    ap.add_argument("--stretch", type=float, nargs="+", default=[1.3, 1.6])
    ap.add_argument("--noise", type=float, default=0.02)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1])
    ap.add_argument("--methods", nargs="+", default=["ms-bo-ard", "wf-bo"])
    ap.add_argument("--n0", type=int, default=4)
    ap.add_argument("--budget", type=int, default=10)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    jobs = [(t, s, args.noise, sd, m, args.n0, args.budget)
            for t in args.temps for s in args.stretch for sd in args.seeds for m in args.methods]
    with Pool(args.workers) as pool:
        results = pool.map(job, jobs, chunksize=1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=1, default=float))


if __name__ == "__main__":
    main()
