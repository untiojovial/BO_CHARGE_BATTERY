"""Gaussian-process model of the damage density a(q) from charging experiments.

An experiment charges a cell with a protocol ``s`` and measures the damage per
charge (capacity fade per cycle).  Under the model ``D = sum h a s^(1-p)`` the
measurement is a *linear functional* of ``a``:

    y = w(s)^T a + noise,      w(s)_k = h_k s_k^(1-p).

A Gaussian-process prior on ``a`` therefore stays conjugate: the posterior is
Gaussian in closed form, for every protocol shape, without fitting a surrogate
in protocol space.  The rate exponent ``p`` is unknown and handled by Bayesian
model averaging over a grid.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray


def features(protocols: ArrayLike, h: ArrayLike, p: float) -> NDArray:
    """Design matrix ``W[e, k] = h_k s_ek^(1-p)``."""
    s = np.atleast_2d(np.asarray(protocols, float))
    return np.asarray(h, float)[None, :] * s ** (1.0 - p)


def kernel(q: NDArray, scale: float, length: float, growth: float) -> NDArray:
    """Squared-exponential kernel with amplitude growing as exp(growth q).

    Damage densities rise by orders of magnitude towards full charge (plating),
    so the amplitude is modulated rather than stationary.
    """
    amp = scale * np.exp(growth * q)
    d = q[:, None] - q[None, :]
    return amp[:, None] * amp[None, :] * np.exp(-0.5 * (d / length) ** 2)


@dataclass
class Posterior:
    p: float
    mean: NDArray  # posterior mean of a on the cell centers
    cov: NDArray  # posterior covariance
    log_evidence: float
    hyper: tuple
    offset: float = 0.0  # posterior mean of the rate-independent damage (if modelled)

    def sample(self, rng: np.random.Generator, size: int) -> NDArray:
        vals, vecs = np.linalg.eigh(self.cov)
        root = vecs * np.sqrt(np.clip(vals, 0.0, None))
        return self.mean + rng.standard_normal((size, self.mean.size)) @ root.T


def _posterior(W, y, noise_var, prior_mean, K):
    S = W @ K @ W.T + np.diag(noise_var)
    L = np.linalg.cholesky(S)
    r = y - W @ prior_mean
    alpha = np.linalg.solve(L.T, np.linalg.solve(L, r))
    KW = K @ W.T
    V = np.linalg.solve(L, KW.T)
    mean = prior_mean + KW @ alpha
    cov = K - V.T @ V
    log_ev = -0.5 * r @ alpha - np.log(np.diag(L)).sum() - 0.5 * len(y) * np.log(2 * np.pi)
    return mean, 0.5 * (cov + cov.T), float(log_ev)


class DamageModel:
    """Bayesian model of a(q) with unknown exponent p.

    Hyperparameters (prior level, amplitude, length scale, growth) are chosen
    per ``p`` by maximizing the evidence over a small grid; the ``p`` grid is
    then weighted by its evidence.  Noise is multiplicative, as cell-to-cell
    variability is (relative standard deviation ``rel_noise``).
    """

    def __init__(self, q: ArrayLike, h: ArrayLike, p_grid=(1.25, 1.5, 1.75, 2.0, 2.5, 3.0),
                 rel_noise: float = 0.05, lengths=(0.08, 0.15, 0.3),
                 growths=(0.0, 3.0, 6.0, 9.0), offset: bool = False):
        self.offset = bool(offset)
        self.q = np.asarray(q, float)
        self.h = np.asarray(h, float)
        self.p_grid = tuple(float(p) for p in p_grid)
        self.rel_noise = float(rel_noise)
        self.lengths = tuple(lengths)
        self.growths = tuple(growths)
        self.protocols: list[NDArray] = []
        self.feature_rows: list[dict | None] = []
        self.y: list[float] = []
        self.posteriors: list[Posterior] = []
        self.weights = np.full(len(self.p_grid), 1.0 / len(self.p_grid))

    def add(self, protocol: ArrayLike | None, damage: float, rows: dict | None = None) -> None:
        """Record an experiment.

        ``rows`` optionally maps each p of the grid to the measured feature row
        (e.g. integrals of |I|^p over each SOC cell of an executed trace, when
        the current was not the planned one); otherwise the row is computed
        from the planned protocol."""
        if rows is None and protocol is None:
            raise ValueError("give a protocol or feature rows")
        self.protocols.append(None if protocol is None else np.asarray(protocol, float))
        self.feature_rows.append(rows)
        self.y.append(float(damage))

    def _design(self, p: float) -> NDArray:
        return np.array([rows[p] if rows is not None else features(s, self.h, p)[0]
                         for s, rows in zip(self.protocols, self.feature_rows)])

    def fit(self) -> "DamageModel":
        if not self.y:
            raise RuntimeError("no observations")
        y = np.asarray(self.y)
        noise_var = (self.rel_noise * np.abs(y)) ** 2 + 1e-18
        posts = []
        fracs = (0.02, 0.1, 0.5, 1.0, 2.0) if self.offset else (0.5, 1.0, 2.0)
        n = self.q.size
        for p in self.p_grid:
            W = self._design(p)
            # Level of a matching the data on average, used to scale the prior.
            level = max(float(np.mean(y / W.sum(axis=1))), 1e-12)
            if self.offset:  # unknown constant: rate-independent damage, broad prior
                W = np.column_stack([np.ones(len(y)), W])
            best = None
            for length, growth, frac in itertools.product(self.lengths, self.growths, fracs):
                norm = np.exp(growth * self.q).mean()
                K = kernel(self.q, frac * level / norm, length, growth)
                prior_mean = np.zeros(W.shape[1])
                if self.offset:
                    Kfull = np.zeros((n + 1, n + 1))
                    Kfull[0, 0] = (2.0 * float(np.max(np.abs(y)))) ** 2
                    Kfull[1:, 1:] = K
                    K = Kfull
                try:
                    mean, cov, ev = _posterior(W, y, noise_var, prior_mean, K)
                except np.linalg.LinAlgError:
                    continue
                if best is None or ev > best.log_evidence:
                    if self.offset:
                        best = Posterior(p, mean[1:], cov[1:, 1:], ev, (length, growth, frac),
                                         offset=float(mean[0]))
                    else:
                        best = Posterior(p, mean, cov, ev, (length, growth, frac))
            posts.append(best)
        self.posteriors = posts
        ev = np.array([post.log_evidence for post in posts])
        w = np.exp(ev - ev.max())
        self.weights = w / w.sum()
        return self

    @property
    def map(self) -> Posterior:
        return self.posteriors[int(np.argmax(self.weights))]

    def expected_damage_terms(self, floor: float = 1e-9):
        """Coefficients for ``waterfill_mixture``: E[D(s)] = sum_j sum_k h w_j mu_jk s^(1-p_j)."""
        coefs, powers = [], []
        for weight, post in zip(self.weights, self.posteriors):
            if weight < 1e-6:
                continue
            mu = np.maximum(post.mean, floor * max(post.mean.max(), 1e-300))
            coefs.append(weight * mu)
            powers.append(post.p)
        return np.array(coefs), np.array(powers)

    def predict(self, protocol: ArrayLike | None = None, rows: dict | None = None
                ) -> tuple[float, float]:
        """Posterior mean and standard deviation of the damage of a protocol (BMA).

        The variance of the offset is not included: it is common to every
        protocol and does not affect comparisons between them."""
        means, variances = [], []
        for post in self.posteriors:
            w = rows[post.p] if rows is not None else features(protocol, self.h, post.p)[0]
            means.append(w @ post.mean + post.offset)
            variances.append(w @ post.cov @ w)
        means, variances = np.array(means), np.array(variances)
        m = float(self.weights @ means)
        v = float(self.weights @ (variances + means**2) - m**2)
        return m, float(np.sqrt(max(v, 0.0)))
