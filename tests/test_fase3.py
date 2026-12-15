"""Tests of the phase-3 helpers that do not need a DFN simulation."""

import numpy as np
import pytest

pytest.importorskip("pybamm")
pytest.importorskip("cma")

from fase2 import dfn  # noqa: E402
from fase3 import attia, structure3  # noqa: E402
from fase3.loop3 import Z, smooth_shape  # noqa: E402


def test_fit_per_cell_recovers_exponents():
    rates = np.asarray(dfn.PROBE_RATES)
    p_true = np.linspace(2.0, 5.0, dfn.N_CELLS)
    a_true = np.linspace(1.0, 3.0, dfn.N_CELLS)
    psi = 0.5 + a_true[None, :] * rates[:, None] ** (p_true[None, :] - 1)
    fit = structure3.fit_per_cell(psi)
    assert np.allclose(fit["p"], p_true, atol=0.03)
    assert fit["r2"] > 0.9999


def test_wf_per_cell_shape_meets_kkt():
    a = np.linspace(1.0, 4.0, dfn.N_CELLS)
    p = np.linspace(2.0, 4.0, dfn.N_CELLS)
    tau = 0.5
    shape = structure3.wf_per_cell_shape(a, p, tau)
    assert np.isclose(shape.mean(), 1.0)
    # rescale to the time budget: rates r = shape * x with sum h / r = tau
    x = np.sum(dfn.H / shape) / tau
    s = 1.0 / (x * shape)
    lam = a * (p - 1) * s ** (-p)
    assert np.allclose(lam, lam[0], rtol=1e-6)


def test_single_p_shape_is_iso_damage_limit():
    a = np.linspace(1.0, 4.0, dfn.N_CELLS)
    p = np.full(dfn.N_CELLS, 3.0)
    shape = structure3.wf_per_cell_shape(a, p, 0.5)
    ref = a ** (-1 / 3.0)
    assert np.allclose(shape, ref / ref.mean(), rtol=1e-6)


def test_attia_separable_fit_recovers_parameters():
    rng = np.random.default_rng(0)
    c3 = rng.uniform([3.6, 3.6, 3.6], [8.0, 7.0, 5.6], (400, 3))
    c4 = attia.c4_of(c3)
    keep = (c4 > 0.1) & (c4 < 4.81)
    I = np.column_stack([c3[keep], c4[keep]])
    c_true = np.array([5e-6, 3e-6, 3e-6, 6e-6])
    life = 1.0 / (1e-4 + I ** 2.5 @ c_true)
    fit = attia.fit_separable(I, life, alphas=np.linspace(0.05, 5.0, 100))
    assert abs(fit["p"] - 3.5) < 0.06
    assert np.allclose(attia.predict_separable(fit, I), life, rtol=1e-3)


def test_attia_waterfill_is_feasible_and_iso_damage():
    fit = {"p": 3.0, "beta": 0.0, "c": [2.0, 1.0, 1.0, 2.0]}
    I = attia.waterfill_protocol(fit)
    assert np.isclose(np.sum(1 / I), attia.TOTAL_INV, rtol=1e-6)
    for (lo, hi), i in zip(attia.BOUNDS, I):
        assert lo - 1e-6 <= i <= hi + 1e-6
    rate = np.asarray(fit["c"]) * I ** fit["p"]   # damage rate per unit time
    free = [k for k, (lo, hi) in enumerate(attia.BOUNDS) if lo + 1e-3 < I[k] < hi - 1e-3]
    assert np.allclose(rate[free], rate[free][0], rtol=1e-3)


def test_c4_matches_attia_top_protocol():
    assert abs(attia.c4_of([4.8, 5.2, 5.2])[0] - 4.160) < 0.002


def test_smooth_shape_family():
    f = smooth_shape(np.array([-1.0, 0.0]))
    assert np.isclose(f.mean(), 1.0)
    assert np.all(np.diff(f) < 0)          # decreasing current for t1 < 0
    assert np.allclose(np.log(f) - np.log(f).mean(), -(Z - Z.mean()))
