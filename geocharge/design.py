"""Sequential design: which charging experiment to run next, and when to stop.

The decision after the experiments is the Bayes protocol, minimizer of the
posterior expected damage.  Because the damage is linear in ``a``, that
expectation is again a sum of power laws and the minimizer is exact
(``waterfill_mixture``).  The optimal value ``V(a) = min_s D(s; a)`` is a
minimum of linear functions of ``a``, hence concave; this gives a
knowledge-gradient acquisition that is nonnegative by Jensen's inequality and
a posterior certificate of the regret of the chosen protocol.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from .model import DamageModel, Posterior, features
from .waterfill import Profile, waterfill, waterfill_mixture

_GH_X, _GH_W = np.polynomial.hermite_e.hermegauss(9)
_GH_W = _GH_W / _GH_W.sum()


def _positive(a: NDArray, floor: float = 1e-9) -> NDArray:
    return np.maximum(a, floor * max(float(np.max(a)), 1e-300))


def recommend(model: DamageModel, tau: float, s_min=None) -> Profile:
    """Bayes protocol: minimizer of the posterior expected damage."""
    coefs, powers = model.expected_damage_terms()
    return waterfill_mixture(coefs, powers, model.h, tau, s_min)


def knowledge_gradient(post: Posterior, h: NDArray, candidates: NDArray, tau: float,
                       noise_rel: float, s_min=None) -> NDArray:
    """Expected decrease of the optimal posterior-mean damage after one experiment.

    For candidate ``s``, the updated mean is ``mu + sigma_tilde z`` with
    ``z ~ N(0, 1)``; the value is ``V(mu) - E V(mu + sigma_tilde z)``, computed
    with Gauss-Hermite quadrature.  ``V`` is concave, so the value is >= 0.
    """
    mu, cov, p = post.mean, post.cov, post.p
    base = waterfill(_positive(mu), h, tau, p, s_min).damage
    W = features(candidates, h, p)
    values = np.empty(len(W))
    for i, w in enumerate(W):
        cw = cov @ w
        pred = float(w @ mu)
        var = float(w @ cw) + (noise_rel * max(pred, 0.0)) ** 2
        if var <= 0:
            values[i] = 0.0
            continue
        sigma = cw / np.sqrt(var)
        future = [waterfill(_positive(mu + x * sigma), h, tau, p, s_min).damage for x in _GH_X]
        values[i] = base - float(_GH_W @ np.array(future))
    return values


@dataclass(frozen=True)
class Certificate:
    """Posterior statements about the recommended protocol."""

    regret_mean: float  # E[D(s_hat; a) - D*(a)] / E[D*(a)]
    regret_q90: float  # 90 % posterior quantile of the relative regret
    prob_within: float  # P(relative regret <= eps)
    optimum_q05: float  # 5 % posterior quantile of D*(a): a credible lower bound
    optimum_q95: float
    damage_mean: float  # E[D(s_hat; a)] (exact: linear in a)
    damage_sd: float
    clipped: float  # fraction of posterior draws with some a_k <= 0


def certify(model: DamageModel, profile: Profile, tau: float, s_min=None, eps: float = 0.02,
            draws: int = 400, seed: int = 0) -> Certificate:
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(draws, model.weights)
    regrets, optima, damages, clipped = [], [], [], 0
    for post, count in zip(model.posteriors, counts):
        if count == 0:
            continue
        for a in post.sample(rng, count):
            clipped += int(np.any(a <= 0))
            a = _positive(a)
            opt = waterfill(a, model.h, tau, post.p, s_min).damage
            dmg = float(features(profile.s, model.h, post.p)[0] @ a)
            optima.append(opt)
            damages.append(dmg)
            regrets.append((dmg - opt) / opt)
    regrets, optima, damages = map(np.array, (regrets, optima, damages))
    return Certificate(
        regret_mean=float(regrets.mean()), regret_q90=float(np.quantile(regrets, 0.9)),
        prob_within=float(np.mean(regrets <= eps)),
        optimum_q05=float(np.quantile(optima, 0.05)), optimum_q95=float(np.quantile(optima, 0.95)),
        damage_mean=float(damages.mean()), damage_sd=float(damages.std()),
        clipped=clipped / max(len(regrets), 1))
