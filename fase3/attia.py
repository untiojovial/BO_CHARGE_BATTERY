"""Phase 3d: the separable damage model on real cells (Attia et al., Nature 2020).

Data (public repository chueh-ermon/battery-fast-charging-optimization, pinned
commit; downloaded, verified by SHA-256 and not redistributed here):
  training  early-predicted cycle lives of the 4 closed-loop rounds
            (data/pred/0-3.csv: C1, C2, C3, C4, predicted life; one row per cell)
  test      observed cycle lives of the 9 validation protocols, 5 cells each
            (figures/fig4/final_results.csv)
  reference the closed-loop estimates of the authors for every protocol
            (figures/SI/cycle life table/oed_estimated_cycle_lives.csv)

Every protocol charges 0 -> 80 % SOC in 10 min in four 20 % windows at C1..C4
(C4 fixed by the time), then identically to 100 %.  A123 LFP/graphite 18650,
1.1 Ah, 30 C chamber.

Model (this paper, with constant damage per cycle): cycles to end of life
L = Q_eol / D, so 1/L = beta + sum_k c_k I_k^(p-1), with beta, c_k >= 0 and one
p.  Fitted by non-negative relative least squares on 1/L, p by grid search.
Six parameters.

Baselines fitted on the same training data:
  gp     Gaussian process on (C1, C2, C3) for log L, squared-exponential ARD
         kernel, hyperparameters by marginal likelihood on a grid (the usual
         BO surrogate);
  quad   ridge regression of log L on a full quadratic in (C1, C2, C3), penalty
         by leave-one-protocol-out cross-validation;
  attia  the published closed-loop estimates.

Outcomes: Spearman and Pearson correlation of each prediction with the mean
observed life of the 9 validation protocols (exact one-sided permutation
p-value for Spearman); leave-one-protocol-out log error on the training data;
the water-filling protocol of the fitted model within the bounds of the
protocol space, and its predicted life.

Usage: python -m fase3.attia --out results/fase3/attia.json
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import urllib.request
from pathlib import Path

import numpy as np
from scipy.optimize import minimize, nnls
from scipy.stats import pearsonr, spearmanr

REPO = "https://raw.githubusercontent.com/chueh-ermon/battery-fast-charging-optimization"
COMMIT = "0068fd0136bcd65884f5cd94b2b967c1ba73a668"
FILES = {
    "pred0": "data/pred/0.csv", "pred1": "data/pred/1.csv", "pred2": "data/pred/2.csv",
    "pred3": "data/pred/3.csv", "final": "figures/fig4/final_results.csv",
    "early_val": "figures/fig4/predictions.csv",
    "oed": "figures/SI/cycle life table/oed_estimated_cycle_lives.csv",
}
SHA256: dict[str, str] = {  # recorded with --record-hashes before the analysis was frozen
    "pred0": "e41d06b9a8257980caa94544fbca72045156e877f76ef76c9a504859fd3cae44",
    "pred1": "d6f41e17178197a6024ecaefcf047d380813368d87dae4642b77d668a88e897f",
    "pred2": "3ca94af1c2949040c6e657138deac10ee6ac129a086e0863e6694ea0f599c5fc",
    "pred3": "b81597a06e64d0d4142e4b5c53e59a98b51350c643321911e4a97760e71ad831",
    "final": "94359f14e0066e1464e0e06d0ed3c4ceaccc8ea779b2fd492509cea02a22e5bb",
    "early_val": "544957e68d00e268985474385f8c62555dff4e1b024fa599168181ba576b348b",
    "oed": "a2a3cff1b741d9cefb4a1cfab8a14420eb328542c544b3bb76bec336a0bc5430",
}
CACHE = Path("data/external/attia2020")
BOUNDS = [(3.6, 8.0), (3.6, 7.0), (3.6, 5.6), (0.1, 4.81)]
TOTAL_INV = 5.0 / 6.0   # sum_k 1/I_k for 0 -> 80 % in 10 min (0.2 / I_k hours each)


def fetch(record: bool = False) -> dict[str, Path]:
    CACHE.mkdir(parents=True, exist_ok=True)
    paths = {}
    for key, rel in FILES.items():
        path = CACHE / rel.replace("/", "__")
        if not path.exists():
            url = f"{REPO}/{COMMIT}/{rel.replace(' ', '%20')}"
            path.write_bytes(urllib.request.urlopen(url, timeout=60).read())
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if record:
            SHA256[key] = digest
        elif SHA256.get(key) != digest:
            raise SystemExit(f"hash mismatch for {rel}")
        paths[key] = path
    return paths


def _rows(path: Path, skip_header: bool):
    lines = path.read_text(encoding="utf-8-sig").strip().splitlines()
    return [ln.split(",") for ln in (lines[1:] if skip_header else lines)]


def load(paths):
    train = []
    for key in ("pred0", "pred1", "pred2", "pred3"):
        for r in _rows(paths[key], skip_header=False):
            if len(r) >= 5 and r[4].strip():
                train.append([float(v) for v in r[:5]])
    train = np.array(train)
    final = []
    for r in _rows(paths["final"], skip_header=True):
        c = [float(v) for v in r[:3]]
        lives = [float(v) for v in r[3:] if v.strip()]
        final.append((c, lives))
    early = {}
    for r in _rows(paths["early_val"], skip_header=True):
        early[tuple(float(v) for v in r[:3])] = [float(v) for v in r[3:] if v.strip()]
    oed = {}
    for r in _rows(paths["oed"], skip_header=False):
        oed[tuple(round(float(v), 1) for v in r[1:4])] = float(r[5])
    return train, final, early, oed


def c4_of(c):
    c = np.atleast_2d(c)
    return 1.0 / (TOTAL_INV - (1 / c[:, 0] + 1 / c[:, 1] + 1 / c[:, 2]))


# ---------------------------------------------------------------- separable model
def fit_separable(I, life, alphas=np.linspace(0.05, 5.0, 100)):
    y = 1.0 / life
    best = None
    for alpha in alphas:
        X = np.column_stack([np.ones(len(y)), I ** alpha]) / y[:, None]
        coef, _ = nnls(X, np.ones(len(y)))
        sse = float(np.sum((X @ coef - 1) ** 2))
        if best is None or sse < best[0]:
            best = (sse, alpha, coef)
    sse, alpha, coef = best
    return {"p": float(alpha + 1), "beta": float(coef[0]), "c": coef[1:].tolist(), "sse": sse}


def predict_separable(fit, I):
    return 1.0 / (fit["beta"] + np.atleast_2d(I) ** (fit["p"] - 1) @ np.asarray(fit["c"]))


def waterfill_protocol(fit):
    """argmin sum_k c_k I_k^(p-1) s.t. sum_k 1/I_k = TOTAL_INV and the bounds (convex in s = 1/I)."""
    c, alpha = np.asarray(fit["c"]), fit["p"] - 1
    sb = [(1 / hi, 1 / lo) for lo, hi in BOUNDS]
    s0 = np.full(4, TOTAL_INV / 4)
    res = minimize(lambda s: float(c @ s ** (-alpha)), s0, method="SLSQP", bounds=sb,
                   constraints=[{"type": "eq", "fun": lambda s: s.sum() - TOTAL_INV}],
                   options={"ftol": 1e-14, "maxiter": 500})
    return 1.0 / res.x


# ---------------------------------------------------------------- baselines
def _se_ard(x, y, length):
    return np.exp(-0.5 * (((x[:, None, :] - y[None, :, :]) / length) ** 2).sum(-1))


def fit_gp(x, logl):
    mu, sd = logl.mean(), logl.std()
    z = (logl - mu) / sd
    best = None
    for length in itertools.product((0.5, 1.0, 2.0, 4.0, 8.0), repeat=x.shape[1]):
        length = np.array(length)
        for noise in (0.05, 0.1, 0.2, 0.5, 1.0):
            K = _se_ard(x, x, length) + noise * np.eye(len(x))
            L = np.linalg.cholesky(K)
            a = np.linalg.solve(L.T, np.linalg.solve(L, z))
            ev = -0.5 * z @ a - np.log(np.diag(L)).sum()
            if best is None or ev > best[0]:
                best = (ev, length, a)
    _, length, a = best
    return lambda xs: np.exp(mu + sd * (_se_ard(np.atleast_2d(xs), x, length) @ a))


def _quad(x):
    x = np.atleast_2d(x)
    cols = [np.ones(len(x))] + [x[:, i] for i in range(3)]
    cols += [x[:, i] * x[:, j] for i in range(3) for j in range(i, 3)]
    return np.column_stack(cols)


def fit_quad(x, logl, groups):
    X = _quad(x)
    mx, sx = X[:, 1:].mean(0), X[:, 1:].std(0)

    def solve(lam, idx):
        Z = np.column_stack([np.ones(len(idx)), (X[idx, 1:] - mx) / sx])
        P = lam * np.eye(Z.shape[1])
        P[0, 0] = 0
        return np.linalg.solve(Z.T @ Z + P, Z.T @ logl[idx])

    def pred(w, xs):
        Z = _quad(xs)
        return np.column_stack([np.ones(len(Z)), (Z[:, 1:] - mx) / sx]) @ w

    best = None
    for lam in (0.01, 0.1, 1.0, 10.0, 100.0):
        err = 0.0
        for g in np.unique(groups):
            tr = np.flatnonzero(groups != g)
            te = np.flatnonzero(groups == g)
            err += float(np.sum((pred(solve(lam, tr), x[te]) - logl[te]) ** 2))
        if best is None or err < best[0]:
            best = (err, lam)
    w = solve(best[1], np.arange(len(x)))
    return lambda xs: np.exp(pred(w, xs))


def lopo_error(fitter, x, life, groups):
    """Leave-one-protocol-out RMSE of log life on the training data."""
    err = []
    for g in np.unique(groups):
        tr, te = groups != g, groups == g
        model = fitter(x[tr], life[tr], groups[tr])
        err.extend(np.log(model(x[te])) - np.log(life[te]))
    return float(np.sqrt(np.mean(np.square(err))))


def perm_p_spearman(pred, obs):
    """Exact one-sided permutation p-value of Spearman's rho (n <= 9)."""
    rho = spearmanr(pred, obs).statistic
    count = total = 0
    for perm in itertools.permutations(range(len(obs))):
        total += 1
        count += spearmanr(pred, np.asarray(obs)[list(perm)]).statistic >= rho - 1e-12
    return float(count / total)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("results/fase3/attia.json"))
    ap.add_argument("--record-hashes", action="store_true")
    args = ap.parse_args()
    paths = fetch(record=args.record_hashes)
    if args.record_hashes:
        print(json.dumps(SHA256, indent=1))
        return
    train, final, early, oed = load(paths)
    I = train[:, :4]
    life = train[:, 4]
    x3 = train[:, :3]
    groups = np.unique(np.round(x3, 2), axis=0, return_inverse=True)[1].ravel()

    sep = fit_separable(I, life)
    fitters = {
        "separable": lambda x, l, g: (lambda f: (lambda xs: predict_separable(
            f, np.column_stack([np.atleast_2d(xs), c4_of(xs)]))))(
            fit_separable(np.column_stack([x, c4_of(x)]), l)),
        "gp": lambda x, l, g: fit_gp(x, np.log(l)),
        "quad": lambda x, l, g: fit_quad(x, np.log(l), g),
    }
    models = {k: f(x3, life, groups) for k, f in fitters.items()}

    val_c = np.array([c for c, _ in final])
    obs = np.array([np.mean(l) for _, l in final])
    preds = {k: m(val_c) for k, m in models.items()}
    preds["attia"] = np.array([oed.get(tuple(round(v, 1) for v in c), np.nan) for c in val_c])
    early_mean = np.array([np.mean(early[tuple(c)]) for c in val_c])

    out = {"n_train_cells": int(len(life)), "n_train_protocols": int(groups.max() + 1),
           "separable_fit": sep, "validation": []}
    for c, (cc, lives) in zip(val_c, final):
        out["validation"].append({"C": c.tolist(), "C4": float(c4_of(c)[0]), "obs_mean": float(np.mean(lives)),
                                  "obs_sd": float(np.std(lives, ddof=1)), "obs": lives,
                                  "early_mean": float(early_mean[len(out["validation"])])}
                                 | {f"pred_{k}": float(v[len(out["validation"])]) for k, v in preds.items()})
    out["metrics"] = {}
    for k, v in preds.items():
        ok = np.isfinite(v)
        out["metrics"][k] = {
            "spearman": float(spearmanr(v[ok], obs[ok]).statistic),
            "pearson": float(pearsonr(v[ok], obs[ok]).statistic),
            "n": int(ok.sum()),
            "perm_p": perm_p_spearman(v[ok], obs[ok]) if ok.sum() == len(obs) else None,
            "lopo_rmse_log": lopo_error(fitters[k], x3, life, groups) if k in fitters else None,
        }
    wf = waterfill_protocol(sep)
    out["waterfill"] = {"I": wf.tolist(), "pred_life": float(predict_separable(sep, wf)[0]),
                        "pred_best_validation": float(np.max(preds["separable"])),
                        "pred_attia_top": float(predict_separable(
                            sep, np.array([4.8, 5.2, 5.2, float(c4_of([4.8, 5.2, 5.2])[0])]))[0])}
    sd_within = float(np.sqrt(np.mean([np.var(l, ddof=1) for _, l in final])))
    top = np.sort(obs)[-5:]
    out["spread"] = {"within_protocol_sd": sd_within, "top5_range": [float(top.min()), float(top.max())],
                     "all_range": [float(obs.min()), float(obs.max())]}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out["metrics"], indent=1))
    print("separable:", {k: sep[k] for k in ("p", "beta", "c")})
    print("waterfill:", out["waterfill"])


if __name__ == "__main__":
    main()
