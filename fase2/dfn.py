"""DFN engine for phase 2: protocols in the SOC domain with an optional CV clamp.

A protocol assigns a C-rate to each SOC cell of the window [Q0, Q1].  Each cell
is charged at its rate until the charge throughput reaches the cell's upper
edge.  With ``clamp=True`` a cell whose charge trips V_MAX continues at
constant voltage V_MAX until the edge, and the next cell starts again at its
own rate: the executed current is approximately min(planned, CV current),
the structure of an optimal protocol with the state constraint V <= V_MAX
(interior arcs at the planned current, boundary arcs at V = V_MAX).  Without
the clamp, a protocol that trips V_MAX is infeasible.

Damage = capacity lost to plating + SEI on the negative electrode [mAh] in one
charge from Q0 to Q1 of an LG M50 cell (PyBaMM parameter set OKane2022).
"""

from __future__ import annotations

import numpy as np
import pybamm
from scipy.optimize import nnls

Q0, Q1 = 0.10, 0.70
N_CELLS = 12
EDGES = np.linspace(Q0, Q1, N_CELLS + 1)
H = np.diff(EDGES)
CENTERS = 0.5 * (EDGES[:-1] + EDGES[1:])
PROBE_RATES = (0.5, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0)
V_MAX = 4.2
MAX_RATE = 6.0  # hard C-rate cap of the charger
LOSS_VARS = ("Loss of capacity to negative lithium plating [A.h]",
             "Loss of capacity to negative SEI [A.h]")

pybamm.set_logging_level("ERROR")


def _throughput(target_ah: float) -> pybamm.step.CustomTermination:
    # "Discharge capacity" is minus the charge throughput since the start.
    return pybamm.step.CustomTermination(
        f"throughput {target_ah:.6f} Ah",
        lambda v, target=target_ah: target + v["Discharge capacity [A.h]"])


class Cell:
    def __init__(self, temp_c: float, thermal: str = "isothermal", max_rate: float = MAX_RATE):
        self.temp_c = float(temp_c)
        self.thermal = thermal
        self.max_rate = float(max_rate)
        self.pv = pybamm.ParameterValues("OKane2022")
        kelvin = 273.15 + temp_c
        self.pv.update({"Ambient temperature [K]": kelvin, "Initial temperature [K]": kelvin})
        self.capacity = float(self.pv["Nominal cell capacity [A.h]"])
        self.model = pybamm.lithium_ion.DFN(options={
            "lithium plating": "irreversible", "SEI": "solvent-diffusion limited",
            "thermal": thermal})
        self.calls = 0

    # -- execution -------------------------------------------------------------------
    def _solve(self, steps):
        sim = pybamm.Simulation(self.model, parameter_values=self.pv,
                                experiment=pybamm.Experiment(steps))
        sol = sim.solve(initial_soc=Q0)
        self.calls += 1
        t = sol["Time [s]"].entries
        throughput = -sol["Discharge capacity [A.h]"].entries
        loss = sum(sol[v].entries for v in LOSS_VARS) * 1e3
        out = {"t_h": (t - t[0]) / 3600.0,
               "q": Q0 + (throughput - throughput[0]) / self.capacity,
               "loss": loss - loss[0],
               "v": sol["Terminal voltage [V]"].entries,
               "rate": -sol["Current [A]"].entries / self.capacity}
        try:
            out["temp"] = sol["X-averaged cell temperature [K]"].entries - 273.15
        except KeyError:
            out["temp"] = np.full_like(t, self.temp_c)
        return out

    def run(self, rates, clamp: bool = True) -> dict:
        """Charge Q0 -> Q1 with one C-rate per SOC cell; see the module docstring."""
        rates = np.minimum(np.asarray(rates, float), self.max_rate)
        steps = []
        for k, rate in enumerate(rates):
            target = (EDGES[k + 1] - Q0) * self.capacity
            vterm = f"{V_MAX} V" if clamp else f"{V_MAX + 1e-3} V"
            steps.append(pybamm.step.current(-rate * self.capacity, duration=24 * 3600,
                                             termination=[vterm, _throughput(target)]))
            if clamp:
                steps.append(pybamm.step.voltage(V_MAX, duration=24 * 3600,
                                                 termination=[_throughput(target), "C/200"]))
        tr = self._solve(steps)
        tr["complete"] = bool(tr["q"][-1] >= Q1 - 1e-5) and float(tr["v"].max()) <= V_MAX + 1e-6
        tr["damage"] = float(tr["loss"][-1])
        tr["time_h"] = float(tr["t_h"][-1])
        tr["t_max"] = float(np.max(tr["temp"]))
        tr["planned"] = rates
        return tr

    def cccv(self, rate: float) -> dict:
        """CC at ``rate`` until V_MAX, then CV until the throughput reaches Q1."""
        target = (Q1 - Q0) * self.capacity
        steps = [pybamm.step.current(-min(rate, self.max_rate) * self.capacity, duration=24 * 3600,
                                     termination=[f"{V_MAX} V", _throughput(target)]),
                 pybamm.step.voltage(V_MAX, duration=24 * 3600,
                                     termination=[_throughput(target), "C/200"])]
        tr = self._solve(steps)
        tr["complete"] = bool(tr["q"][-1] >= Q1 - 1e-5)
        tr["damage"] = float(tr["loss"][-1])
        tr["time_h"] = float(tr["t_h"][-1])
        tr["t_max"] = float(np.max(tr["temp"]))
        return tr

    def probe(self):
        """CC charges without clamp: damage density psi(q, I) and CC voltage reach."""
        psi = np.full((len(PROBE_RATES), N_CELLS), np.nan)
        reach = np.zeros(N_CELLS)
        for i, rate in enumerate(PROBE_RATES):
            tr = self.run(np.full(N_CELLS, rate), clamp=False)
            q_ok = tr["q"][-1] if tr["complete"] else tr["q"][np.argmax(tr["v"] > V_MAX)]
            loss_at = np.interp(EDGES, tr["q"], tr["loss"], right=np.nan)
            ok = EDGES[1:] <= q_ok + 1e-9
            psi[i, ok] = (np.diff(loss_at) / H)[ok]
            reach[ok] = np.maximum(reach[ok], rate)
        return psi, reach


def cell_features(trace: dict, p: float) -> np.ndarray:
    """Exact features of the damage model for an executed trace.

    Under damage rate a_k |I|^p in SOC cell k, the damage of a charge is
    sum_k a_k * F_k with F_k = integral over the time spent in cell k of |I|^p dt
    (I in C-rate, t in hours).  For a constant current, F_k = h_k I^(p-1).
    """
    t, q, rate = trace["t_h"], trace["q"], np.abs(trace["rate"])
    dt = np.diff(t)
    mid_q = 0.5 * (q[1:] + q[:-1])
    integrand = 0.5 * (rate[1:] ** p + rate[:-1] ** p) * dt
    idx = np.clip(np.searchsorted(EDGES, mid_q) - 1, 0, N_CELLS - 1)
    return np.bincount(idx, weights=integrand, minlength=N_CELLS)


def fit_power_law(psi: np.ndarray) -> dict:
    """psi_k(I) = b_k + a_k I^(p-1) with one exponent p for all cells (least squares)."""
    rates = np.asarray(PROBE_RATES)
    best = None
    for alpha in np.linspace(0.2, 6.0, 581):
        a, b, sse = np.zeros(N_CELLS), np.zeros(N_CELLS), 0.0
        for k in range(N_CELLS):
            ok = np.isfinite(psi[:, k])
            X = np.column_stack([np.ones(ok.sum()), rates[ok] ** alpha])
            # b, a >= 0 (deviation 1 of PROTOCOLO_FASE2.md: unconstrained least
            # squares gave a < 0 in a cell reached by only two probe rates).
            coef, _ = nnls(X, psi[ok, k])
            b[k], a[k] = coef
            sse += float(np.sum((X @ coef - psi[ok, k]) ** 2))
        if best is None or sse < best[0]:
            best = (sse, alpha, a.copy(), b.copy())
    sse, alpha, a, b = best
    ok = np.isfinite(psi)
    total = float(np.sum((psi[ok] - psi[ok].mean()) ** 2))
    # A cell reached by fewer than three probe rates does not identify its rate
    # dependence: it takes a_k of the nearest cell with at least three (deviation 1).
    counts = np.isfinite(psi).sum(axis=0)
    good = np.flatnonzero(counts >= 3)
    for k in np.flatnonzero(counts < 3):
        a[k] = a[good[np.argmin(np.abs(good - k))]]
    a = np.maximum(a, 1e-6 * float(a.max()))  # a_k = 0 would give an infinite current
    return {"p": float(alpha + 1), "a": a, "b": b, "r2": 1 - sse / total}


def match_time(run_at, tau_h: float, lo: float, hi: float, iters: int = 9, tol: float = 0.003):
    """Find the scale x with time(run_at(x)) = tau_h; larger x must charge faster.

    Returns a dict with the damage linearly interpolated in time between the two
    bracketing runs (both complete), the bracket and the number of runs.  The
    interpolation error is second order in the bracket width (< tol * tau)."""
    runs = 0
    slow, fast = run_at(lo), run_at(hi)
    runs += 2
    if not (slow["complete"] and fast["complete"]):
        return {"complete": False, "runs": runs, "reason": "bracket end incomplete"}
    if fast["time_h"] > tau_h:
        return {"complete": False, "runs": runs, "reason": "too slow even at the upper scale"}
    if slow["time_h"] < tau_h:
        return {"complete": False, "runs": runs, "reason": "too fast even at the lower scale"}
    x_slow, x_fast = lo, hi
    for _ in range(iters):
        if (slow["time_h"] - fast["time_h"]) <= tol * tau_h:
            break
        x = np.sqrt(x_slow * x_fast)
        tr = run_at(x)
        runs += 1
        if not tr["complete"]:
            return {"complete": False, "runs": runs, "reason": "incomplete inside bracket"}
        if tr["time_h"] > tau_h:
            slow, x_slow = tr, x
        else:
            fast, x_fast = tr, x
    w = (slow["time_h"] - tau_h) / max(slow["time_h"] - fast["time_h"], 1e-12)
    damage = (1 - w) * slow["damage"] + w * fast["damage"]
    t_max = max(slow.get("t_max", float("nan")), fast.get("t_max", float("nan")))
    return {"complete": True, "damage": float(damage), "runs": runs, "t_max": t_max,
            "x": float((1 - w) * x_slow + w * x_fast),
            "bracket_min": [fast["time_h"] * 60, slow["time_h"] * 60],
            "trace_fast": fast, "trace_slow": slow}
