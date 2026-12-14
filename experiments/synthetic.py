"""Synthetic study: learning a(q) + water-filling versus BO over multistep protocols.

Each task draws a damage law, a current limit and a charging time.  Every
method runs ``budget`` charging experiments (each a feasible protocol of
duration tau, measured with 5 % multiplicative noise) and then recommends one
protocol; the score is its true relative regret (D - D*) / D*.

Worlds
  spec      damage rate a(q) I^p exactly (the geocharge model is correct)
  misspec   + threshold plating b(q) (I - theta(q))_+^2 + a slow SEI-like term
            I^1.2 (the geocharge model is wrong)

Methods
  geo-kg    GP on a(q) with linear-functional observations, knowledge gradient
  geo-ts    same model, Thompson sampling (water-filling of a posterior draw)
  ms-bo     GP on log damage over 4-step CC protocols (Attia-style), EI
  ms-rand   random 4-step protocols, best observed
Regimes: tau / (fastest feasible time) uniform on [1.15, 1.6] (tight) or [1.6, 3.0] (slack).
References (use the true law, not available in practice)
  oracle-4step   best 4-step protocol
  uniform-slack  the current limit plus a constant extra time in every cell

Usage: python -m experiments.synthetic --tasks 40 --budget 16 --out results/synthetic.json
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from geocharge import DamageModel, waterfill, waterfill_convex
from geocharge.design import knowledge_gradient, recommend
from geocharge.model import features

N_CELLS = 40
WINDOWS = 4
NOISE = 0.05


class Task:
    def __init__(self, seed: int, world: str, regime: str = "tight"):
        rng = np.random.default_rng(seed)
        self.world = world
        self.h = np.full(N_CELLS, 1.0 / N_CELLS)
        self.q = (np.arange(N_CELLS) + 0.5) / N_CELLS
        q = self.q
        wiggle = sum(rng.normal(0, 0.15) * np.sin((j + 1) * np.pi * q + rng.uniform(0, 6))
                     for j in range(3))
        self.a = (rng.uniform(0.2, 1.0) + rng.uniform(0.5, 4) * np.exp(rng.uniform(4, 10) * (q - 1))
                  + rng.uniform(0, 0.6) * np.exp(-q / rng.uniform(0.05, 0.15))) * np.exp(wiggle)
        self.p = rng.uniform(1.4, 2.6)
        self.u = rng.uniform(3, 5) * (1 - rng.uniform(0.3, 0.6) * q)
        self.m = 1 / self.u
        # Same random draw in both regimes: tau / (fastest feasible time) is
        # uniform on [1.15, 1.6] ("tight") or on [1.6, 3.0] ("slack").
        u01 = rng.uniform()
        stretch = 1.15 + 0.45 * u01 if regime == "tight" else 1.6 + 1.4 * u01
        self.tau = float(self.h @ self.m) * stretch
        self.b = rng.uniform(1, 4) * np.exp(rng.uniform(2, 6) * (q - 1))
        self.theta = rng.uniform(1.0, 2.0) * (1 - 0.5 * q)
        self.sei = rng.uniform(0.1, 0.4)
        self.rng = np.random.default_rng(seed + 10**6)
        self.optimum = self._optimum()

    def psi(self, s):
        v = self.a * s ** (1 - self.p)
        if self.world == "misspec":
            v = v + self.b * np.where(s < 1 / self.theta, (1 - self.theta * s) ** 2 / s, 0.0)
            v = v + self.sei * s ** (-0.2)
        return v

    def slope(self, s):
        g = (self.p - 1) * self.a * s ** (-self.p)
        if self.world == "misspec":
            g = g + self.b * np.where(s < 1 / self.theta, 1 / s**2 - self.theta**2, 0.0)
            g = g + 0.2 * self.sei * s ** (-1.2)
        return g

    def damage(self, s):
        return float(self.h @ self.psi(np.asarray(s, float)))

    def measure(self, s):
        return self.damage(s) * float(np.exp(NOISE * self.rng.standard_normal()))

    def _optimum(self):
        if self.world == "spec":
            return waterfill(self.a, self.h, self.tau, self.p, self.m).damage
        return waterfill_convex(self.slope, self.psi, self.h, self.tau, self.m).damage

    def regret(self, s):
        return (self.damage(s) - self.optimum) / self.optimum


# ----- 4-step protocols ---------------------------------------------------------------

def window_index():
    return np.repeat(np.arange(WINDOWS), N_CELLS // WINDOWS)


def multistep(task: Task, fractions: np.ndarray) -> np.ndarray:
    """4-step CC protocol: each window at one current, slack split by ``fractions``."""
    idx = window_index()
    base = np.array([task.m[idx == w].max() for w in range(WINDOWS)])
    width = np.array([task.h[idx == w].sum() for w in range(WINDOWS)])
    slack = task.tau - float(base @ width)
    s_w = base + fractions * slack / width
    return s_w[idx]


def random_fractions(rng, n):
    return rng.dirichlet(np.ones(WINDOWS), size=n)


def oracle_multistep(task: Task) -> float:
    best = np.inf
    rng = np.random.default_rng(0)
    for start in random_fractions(rng, 12):
        z0 = np.log(start)
        res = minimize(lambda z: task.damage(multistep(task, np.exp(z) / np.exp(z).sum())), z0,
                       method="Nelder-Mead", options={"xatol": 1e-6, "fatol": 1e-12, "maxiter": 4000})
        best = min(best, res.fun)
    return (best - task.optimum) / task.optimum


def uniform_slack(task: Task) -> float:
    slack = task.tau - float(task.h @ task.m)
    return task.regret(task.m + slack)


# ----- a small GP for the multistep baseline -------------------------------------------

def matern52(x, y, length):
    d = np.sqrt(((x[:, None, :] - y[None, :, :]) ** 2).sum(-1)) / length
    return (1 + np.sqrt(5) * d + 5 * d**2 / 3) * np.exp(-np.sqrt(5) * d)


class SimpleGP:
    def fit(self, x, y):
        self.x, self.mu, self.sd = x, y.mean(), y.std() + 1e-12
        z = (y - self.mu) / self.sd
        best = None
        for length in (0.1, 0.2, 0.4, 0.8):
            for noise in (1e-4, 1e-2, 0.1):
                K = matern52(x, x, length) + noise * np.eye(len(x))
                L = np.linalg.cholesky(K)
                alpha = np.linalg.solve(L.T, np.linalg.solve(L, z))
                ev = -0.5 * z @ alpha - np.log(np.diag(L)).sum()
                if best is None or ev > best[0]:
                    best = (ev, length, L, alpha)
        _, self.length, self.L, self.alpha = best
        return self

    def predict(self, xs):
        k = matern52(xs, self.x, self.length)
        mean = k @ self.alpha
        v = np.linalg.solve(self.L, k.T)
        var = np.maximum(1 - (v**2).sum(0), 1e-12)
        return self.mu + self.sd * mean, self.sd * np.sqrt(var)


def expected_improvement(mean, sd, best):
    from scipy.stats import norm
    z = (best - mean) / sd
    return (best - mean) * norm.cdf(z) + sd * norm.pdf(z)


# ----- methods -------------------------------------------------------------------------

def initial_design(task: Task, n: int, seed: int):
    rng = np.random.default_rng(seed)
    fr = random_fractions(rng, n)
    return fr, [multistep(task, f) for f in fr]


def run_multistep(task: Task, budget: int, n0: int, seed: int, use_bo: bool):
    rng = np.random.default_rng(seed + 7)
    fr, protocols = initial_design(task, n0, seed)
    fr = list(fr)
    y = [task.measure(s) for s in protocols]
    while len(y) < budget:
        cand = random_fractions(rng, 500)
        if use_bo:
            gp = SimpleGP().fit(np.array(fr)[:, :3], np.log(y))
            mean, sd = gp.predict(cand[:, :3])
            pick = cand[int(np.argmax(expected_improvement(mean, sd, np.log(min(y)))))]
        else:
            pick = cand[0]
        fr.append(pick)
        y.append(task.measure(multistep(task, pick)))
    if use_bo:
        gp = SimpleGP().fit(np.array(fr)[:, :3], np.log(y))
        mean, _ = gp.predict(np.array(fr)[:, :3])
        best = fr[int(np.argmin(mean))]
    else:
        best = fr[int(np.argmin(y))]
    return task.regret(multistep(task, best))


def run_geo(task: Task, budget: int, n0: int, seed: int, rule: str):
    rng = np.random.default_rng(seed + 11)
    _, protocols = initial_design(task, n0, seed)
    model = DamageModel(task.q, task.h, rel_noise=NOISE)
    for s in protocols:
        model.add(s, task.measure(s))
    while len(model.y) < budget:
        model.fit()
        post = model.map
        if rule == "ts":
            a = np.maximum(post.sample(rng, 1)[0], 1e-9 * max(post.mean.max(), 1e-300))
            pick = waterfill(a, task.h, task.tau, post.p, task.m).s
        else:
            cands = [multistep(task, f) for f in random_fractions(rng, 40)]
            cands.append(recommend(model, task.tau, task.m).s)
            for a in post.sample(rng, 20):
                a = np.maximum(a, 1e-9 * max(post.mean.max(), 1e-300))
                cands.append(waterfill(a, task.h, task.tau, post.p, task.m).s)
            cands = np.array(cands)
            kg = knowledge_gradient(post, task.h, cands, task.tau, NOISE, task.m)
            pick = cands[int(np.argmax(kg))]
        model.add(pick, task.measure(pick))
    model.fit()
    rec = recommend(model, task.tau, task.m)
    return task.regret(rec.s), float(model.map.p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", type=int, default=40)
    ap.add_argument("--budget", type=int, default=16)
    ap.add_argument("--n0", type=int, default=4)
    ap.add_argument("--out", type=Path, default=Path("results/synthetic.json"))
    args = ap.parse_args()
    records = []
    t0 = time.time()
    for regime, world in [(r, w) for r in ("tight", "slack") for w in ("spec", "misspec")]:
        for i in range(args.tasks):
            seed = 1000 * i + 17
            rec = {"regime": regime, "world": world, "seed": seed}
            task = Task(seed, world, regime)
            rec["p_true"] = task.p
            rec["oracle-4step"] = oracle_multistep(task)
            rec["uniform-slack"] = uniform_slack(task)
            rec["ms-rand"] = run_multistep(Task(seed, world, regime), args.budget, args.n0, seed, False)
            rec["ms-bo"] = run_multistep(Task(seed, world, regime), args.budget, args.n0, seed, True)
            rec["geo-ts"], _ = run_geo(Task(seed, world, regime), args.budget, args.n0, seed, "ts")
            rec["geo-kg"], rec["p_map"] = run_geo(Task(seed, world, regime), args.budget, args.n0, seed, "kg")
            records.append(rec)
            print(regime, world, i, {k: round(v, 4) for k, v in rec.items() if isinstance(v, float)},
                  f"{time.time() - t0:.0f}s", flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"budget": args.budget, "n0": args.n0, "noise": NOISE,
                                    "records": records}, indent=1))


if __name__ == "__main__":
    main()
