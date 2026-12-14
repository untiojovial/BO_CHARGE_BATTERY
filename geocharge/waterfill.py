"""Exact optimal charging profiles in the state-of-charge domain.

The charge window [0, 1] (normalized SOC) is split into cells of width ``h[k]``.
A protocol is described by ``s[k] = dt/dq`` (time spent per unit charge, the
reciprocal of the C-rate) in each cell.  With a damage rate ``a(q) |I|^p`` per
unit time, the damage of one charge and its duration are

    D(s) = sum_k h_k a_k s_k^(1-p),       T(s) = sum_k h_k s_k,

and the plating (or voltage/thermal) current limit ``I <= u(q)`` reads
``s_k >= m_k = 1/u_k``.  ``D`` is strictly convex in ``s`` for ``p > 1``; the
unique minimizer under ``T(s) = tau`` is the water-filling profile

    s_k = max(m_k, c * a_k^(1/p)),

with a single level ``c`` fixed by the time budget (see docs/teoria.md).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray


@dataclass(frozen=True)
class Profile:
    """An optimal charging profile and its certificate quantities."""

    s: NDArray  # time per unit charge in each cell (h per unit SOC)
    level: float  # water level c (power-law case) or nan (general case)
    multiplier: float  # lambda = -dD*/dtau, the marginal value of time
    damage: float  # D(s)
    free: NDArray  # cells where the current limit is not active

    @property
    def current(self) -> NDArray:
        """C-rate in each cell."""
        return 1.0 / self.s


def _as_positive(name: str, value: ArrayLike) -> NDArray:
    array = np.asarray(value, dtype=float)
    if array.ndim != 1 or array.size == 0 or not np.all(np.isfinite(array)):
        raise ValueError(f"{name} must be a non-empty finite vector")
    if np.any(array <= 0):
        raise ValueError(f"{name} must be strictly positive")
    return array


def _limits(s_min, n: int) -> NDArray:
    if s_min is None:
        return np.zeros(n)
    m = np.broadcast_to(np.asarray(s_min, dtype=float), (n,)).copy()
    if np.any(m < 0) or not np.all(np.isfinite(m)):
        raise ValueError("s_min must be finite and nonnegative")
    return m


def damage(s: ArrayLike, a: ArrayLike, h: ArrayLike, p: float) -> float:
    """Damage ``sum h a s^(1-p)`` of a protocol."""
    s, a, h = np.asarray(s, float), np.asarray(a, float), np.asarray(h, float)
    return float(np.sum(h * a * s ** (1.0 - p)))


def duration(s: ArrayLike, h: ArrayLike) -> float:
    """Charging time ``sum h s``."""
    return float(np.sum(np.asarray(h, float) * np.asarray(s, float)))


def holder_bound(a: ArrayLike, h: ArrayLike, tau: float, p: float) -> float:
    """Lower bound ``Lambda^p / tau^(p-1)`` valid for every protocol of duration tau.

    ``Lambda = sum h a^(1/p)`` is the thermodynamic length of the damage metric
    (the Riemannian length of ``a dq^2`` when ``p = 2``).  The bound is attained
    exactly when no current limit is active.
    """
    a, h = _as_positive("a", a), _as_positive("h", h)
    if p <= 1 or tau <= 0:
        raise ValueError("p must exceed 1 and tau must be positive")
    length = float(np.sum(h * a ** (1.0 / p)))
    return length**p / tau ** (p - 1.0)


def waterfill(a: ArrayLike, h: ArrayLike, tau: float, p: float, s_min=None) -> Profile:
    """Exact minimizer of ``D`` subject to ``T(s) = tau`` and ``s >= s_min``.

    Runs in O(n log n): ``T`` is piecewise linear in the level ``c`` with
    breakpoints ``m_k / a_k^(1/p)``, so the level is found by a sweep.
    """
    a, h = _as_positive("a", a), _as_positive("h", h)
    if a.shape != h.shape:
        raise ValueError("a and h must have the same length")
    if p <= 1:
        raise ValueError("p must exceed 1")
    m = _limits(s_min, a.size)
    floor = float(np.sum(h * m))
    if tau < floor * (1 - 1e-12):
        raise ValueError(f"infeasible: the current limits need at least {floor:.6g} h")

    b = a ** (1.0 / p)
    breaks = m / b  # cell k is free (limit inactive) when c > breaks[k]
    order = np.argsort(breaks)
    hb = h[order] * b[order]
    hm = h[order] * m[order]
    # Cells order[:j] free, order[j:] clamped: T(c) = c * sum(hb[:j]) + sum(hm[j:]).
    free_weight = np.concatenate(([0.0], np.cumsum(hb)))
    clamped_time = np.concatenate((np.cumsum(hm[::-1])[::-1], [0.0]))
    level = None
    for j in range(1, a.size + 1):
        c = (tau - clamped_time[j]) / free_weight[j]
        low = breaks[order[j - 1]]
        high = breaks[order[j]] if j < a.size else np.inf
        if low <= c <= high:
            level = c
            break
    if level is None or level <= 0:  # tau equals the floor: every cell clamped
        s = m.copy()
        level = float(breaks.min())
    else:
        s = np.maximum(m, level * b)
    free = level * b >= m
    multiplier = (p - 1.0) * level ** (-p)
    return Profile(s=s, level=float(level), multiplier=float(multiplier),
                   damage=damage(s, a, h, p), free=free)


def pareto_front(a: ArrayLike, h: ArrayLike, p: float, taus: ArrayLike, s_min=None) -> NDArray:
    """Minimal damage ``D*(tau)`` for each charging time (convex, decreasing)."""
    return np.array([waterfill(a, h, t, p, s_min).damage for t in np.asarray(taus, float)])


def waterfill_convex(slope, value, h: ArrayLike, tau: float, s_min=None,
                     tol: float = 1e-12) -> Profile:
    """Minimizer of a separable convex cost ``sum_k h_k psi_k(s_k)`` under ``T(s) = tau``.

    ``slope(s)`` must return ``-psi_k'(s_k)`` for a vector ``s`` (positive,
    nonincreasing in each ``s_k`` and tending to 0), and ``value(s)`` the vector
    ``psi_k(s_k)``.  The KKT condition ``-psi_k'(s_k) = lambda`` on free cells is
    solved by nested bisection; the outer variable is the multiplier ``lambda``.
    """
    h = _as_positive("h", h)
    m = _limits(s_min, h.size)
    if tau < float(np.sum(h * m)) * (1 - 1e-12):
        raise ValueError("infeasible time budget")

    def cells(lam):
        lo = np.full(h.size, 1e-12)
        hi = np.ones(h.size)
        while np.any(slope(hi) > lam):
            hi = np.where(slope(hi) > lam, hi * 2, hi)
        for _ in range(200):
            mid = np.sqrt(lo * hi)
            big = slope(mid) > lam
            lo, hi = np.where(big, mid, lo), np.where(big, hi, mid)
            if np.all(hi / lo < 1 + tol):
                break
        return np.maximum(m, np.sqrt(lo * hi))

    # T(lambda) decreases from +inf (lambda -> 0) to sum(h m) (lambda -> inf).
    lo, hi = 1.0, 1.0
    while duration(cells(hi), h) > tau:
        hi *= 1e3
    while duration(cells(lo), h) < tau:
        lo /= 1e3
    for _ in range(400):
        mid = np.exp(0.5 * (np.log(lo) + np.log(hi)))
        if duration(cells(mid), h) > tau:
            lo = mid
        else:
            hi = mid
        if hi / lo < 1 + tol:
            break
    lam = float(np.sqrt(lo * hi))
    s = cells(lam)
    # Exact time: distribute the residual over free cells (bisection tolerance only).
    free = s > m * (1 + 1e-9)
    if np.any(free):
        s[free] *= (tau - np.sum(h[~free] * s[~free])) / np.sum(h[free] * s[free])
    total = float(np.sum(h * value(s)))
    return Profile(s=s, level=float("nan"), multiplier=lam, damage=total, free=free)


def waterfill_mixture(coefs: ArrayLike, powers: ArrayLike, h: ArrayLike, tau: float,
                      s_min=None) -> Profile:
    """Minimizer for a sum of power laws ``psi_k(s) = sum_j coefs[j,k] s^(1-powers[j])``.

    Covers several damage mechanisms with different rate exponents (plating,
    SEI, Joule loss with p = 2) and posterior mixtures over an unknown ``p``.
    """
    coefs = np.atleast_2d(np.asarray(coefs, float))
    powers = np.asarray(powers, float).reshape(-1)
    h = _as_positive("h", h)
    if coefs.shape != (powers.size, h.size):
        raise ValueError("coefs must have shape (len(powers), len(h))")
    if np.any(coefs < 0) or np.any(powers <= 1):
        raise ValueError("coefs must be nonnegative and powers must exceed 1")
    if np.any(coefs.sum(axis=0) <= 0):
        raise ValueError("every cell needs a positive damage coefficient")
    pw = powers[:, None]

    def slope(s):
        return np.sum((pw - 1) * coefs * s[None, :] ** (-pw), axis=0)

    def value(s):
        return np.sum(coefs * s[None, :] ** (1 - pw), axis=0)

    return waterfill_convex(slope, value, h, tau, s_min)
