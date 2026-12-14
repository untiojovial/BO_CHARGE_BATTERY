import numpy as np
import pytest
from scipy.optimize import minimize

from geocharge import (damage, duration, holder_bound, pareto_front, waterfill,
                       waterfill_convex, waterfill_mixture)


def instance(seed, n=30):
    rng = np.random.default_rng(seed)
    h = rng.uniform(0.5, 1.5, n)
    h /= h.sum()
    q = np.cumsum(h) - h / 2
    a = rng.uniform(0.2, 1.0) + rng.uniform(0.1, 3) * np.exp(rng.uniform(3, 10) * (q - 1))
    a *= np.exp(0.2 * rng.standard_normal(n))
    u = rng.uniform(2, 6) * (1 - rng.uniform(0, 0.7) * q)
    m = 1 / u
    p = rng.uniform(1.2, 3.0)
    tau = float(np.sum(h * m)) * rng.uniform(1.01, 2.5)
    return a, h, m, p, tau


def slsqp(a, h, m, p, tau):
    cons = {"type": "eq", "fun": lambda s: h @ s - tau, "jac": lambda s: h}
    res = minimize(lambda s: damage(s, a, h, p), np.maximum(m, tau) * 1.0,
                   jac=lambda s: h * a * (1 - p) * s ** (-p),
                   bounds=[(mk, None) for mk in m], constraints=[cons], method="SLSQP",
                   options={"maxiter": 1000, "ftol": 1e-14})
    return res


@pytest.mark.parametrize("seed", range(25))
def test_waterfill_matches_generic_solver(seed):
    a, h, m, p, tau = instance(seed)
    prof = waterfill(a, h, tau, p, m)
    assert duration(prof.s, h) == pytest.approx(tau, rel=1e-12)
    assert np.all(prof.s >= m * (1 - 1e-12))
    res = slsqp(a, h, m, p, tau)
    assert prof.damage <= res.fun * (1 + 1e-7)


@pytest.mark.parametrize("seed", range(25))
def test_no_feasible_protocol_beats_waterfill(seed):
    a, h, m, p, tau = instance(seed)
    prof = waterfill(a, h, tau, p, m)
    rng = np.random.default_rng(1000 + seed)
    slack = tau - h @ m
    for _ in range(300):
        extra = rng.dirichlet(np.full(h.size, 0.3)) * slack / h
        s = m + extra
        assert damage(s, a, h, p) >= prof.damage * (1 - 1e-12)


@pytest.mark.parametrize("seed", range(25))
def test_holder_bound_and_kkt(seed):
    a, h, m, p, tau = instance(seed)
    prof = waterfill(a, h, tau, p, m)
    bound = holder_bound(a, h, tau, p)
    assert bound <= prof.damage * (1 + 1e-12)
    # KKT: free cells have -psi' = lambda; clamped cells have -psi' <= lambda.
    slope = (p - 1) * a * prof.s ** (-p)
    assert np.allclose(slope[prof.free], prof.multiplier, rtol=1e-9)
    assert np.all(slope[~prof.free] <= prof.multiplier * (1 + 1e-9))
    # Without limits the bound is attained and the damage rate a I^p is constant.
    free = waterfill(a, h, tau, p)
    assert free.damage == pytest.approx(bound, rel=1e-12)
    rate = a * free.current ** p
    assert np.allclose(rate, rate[0], rtol=1e-10)


@pytest.mark.parametrize("seed", range(10))
def test_envelope_multiplier_is_marginal_value_of_time(seed):
    a, h, m, p, tau = instance(seed)
    d = 1e-6 * tau
    front = pareto_front(a, h, p, [tau - d, tau + d], m)
    derivative = (front[1] - front[0]) / (2 * d)
    assert -derivative == pytest.approx(waterfill(a, h, tau, p, m).multiplier, rel=1e-4)


def test_pareto_front_is_convex_and_decreasing():
    a, h, m, p, tau = instance(3)
    taus = np.linspace(h @ m * 1.001, 4 * h @ m, 60)
    front = pareto_front(a, h, p, taus, m)
    assert np.all(np.diff(front) < 0)
    assert np.all(np.diff(front, 2) >= -1e-12 * front.max())


@pytest.mark.parametrize("seed", range(10))
def test_mixture_reduces_to_power_law(seed):
    a, h, m, p, tau = instance(seed)
    exact = waterfill(a, h, tau, p, m)
    mix = waterfill_mixture(a[None, :], [p], h, tau, m)
    assert mix.damage == pytest.approx(exact.damage, rel=1e-9)
    assert np.allclose(mix.s, exact.s, rtol=1e-5)


@pytest.mark.parametrize("seed", range(10))
def test_mixture_two_mechanisms_against_slsqp(seed):
    a, h, m, p, tau = instance(seed)
    coefs = np.vstack([a, 0.3 * a[::-1]])
    powers = np.array([p, 2.0])
    prof = waterfill_mixture(coefs, powers, h, tau, m)

    def f(s):
        return float(np.sum(h * (coefs * s[None, :] ** (1 - powers[:, None])).sum(0)))

    cons = {"type": "eq", "fun": lambda s: h @ s - tau}
    res = minimize(f, np.full(h.size, tau), bounds=[(mk, None) for mk in m],
                   constraints=[cons], method="SLSQP", options={"maxiter": 1000, "ftol": 1e-14})
    assert prof.damage <= res.fun * (1 + 1e-7)


def test_threshold_plating_cost_is_handled():
    a, h, m, p, tau = instance(4)
    theta = 1.5 * np.ones(h.size)  # plating starts above 1.5 C

    def value(s):
        return a * s ** (1 - p) + 5 * np.where(s < 1 / theta, (1 - theta * s) ** 2 / s, 0.0)

    def slope(s):
        return (p - 1) * a * s ** (-p) + 5 * np.where(s < 1 / theta, 1 / s**2 - theta**2, 0.0)

    prof = waterfill_convex(slope, value, h, tau, m)
    cons = {"type": "eq", "fun": lambda s: h @ s - tau}
    res = minimize(lambda s: float(h @ value(s)), np.full(h.size, tau),
                   bounds=[(mk, None) for mk in m], constraints=[cons], method="SLSQP",
                   options={"maxiter": 2000, "ftol": 1e-14})
    assert prof.damage <= res.fun * (1 + 1e-7)


def test_infeasible_budget_rejected():
    a, h, m, p, tau = instance(0)
    with pytest.raises(ValueError):
        waterfill(a, h, 0.5 * h @ m, p, m)
    prof = waterfill(a, h, h @ m, p, m)
    assert np.allclose(prof.s, m)
