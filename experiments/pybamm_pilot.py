"""Pilot with a physics model: DFN (PyBaMM) with irreversible lithium plating and SEI.

Questions
  Q1  Is the damage of one charge additive over SOC, D = sum_k h_k psi_k(I_k),
      with psi_k measured from constant-current charges (no memory)?
  Q2  Is psi_k(I) convex in s = 1/I, as water-filling requires, and how close is
      it to a power law b_k + a_k I^(p-1)?
  Q3  At equal charging time (a multiple of the fastest time the voltage limit allows)
      and counting only charges that reach 70 % SOC below 4.2 V, does the water-filling protocol computed from
      constant-current probes beat CC, a decreasing multistep heuristic and the
      best 4-step protocol found by direct search on the DFN?

Damage = capacity lost to plating + SEI on the negative electrode [mAh], for one
charge from 10 % to 70 % SOC of an LG M50 cell (parameter set OKane2022).

Usage: python -m experiments.pybamm_pilot --temps 10 25 --out results/pybamm_pilot.json
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pybamm
from scipy.optimize import minimize

from geocharge import waterfill_convex

Q0, Q1 = 0.10, 0.70
N_CELLS = 12
EDGES = np.linspace(Q0, Q1, N_CELLS + 1)
H = np.diff(EDGES)
CENTERS = 0.5 * (EDGES[:-1] + EDGES[1:])
PROBE_RATES = (0.5, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0)
V_MAX = 4.2
LOSS_VARS = ("Loss of capacity to negative lithium plating [A.h]",
             "Loss of capacity to negative SEI [A.h]")


class Cell:
    def __init__(self, temp_c: float, thermal: str = "isothermal"):
        self.pv = pybamm.ParameterValues("OKane2022")
        kelvin = 273.15 + temp_c
        self.pv.update({"Ambient temperature [K]": kelvin, "Initial temperature [K]": kelvin})
        self.capacity = float(self.pv["Nominal cell capacity [A.h]"])
        self.model = pybamm.lithium_ion.DFN(options={
            "lithium plating": "irreversible", "SEI": "solvent-diffusion limited",
            "thermal": thermal})
        self.calls = 0

    def charge(self, rates, durations_s):
        """Charge from 10 % SOC with piecewise-constant C-rates; returns a trace."""
        steps = [pybamm.step.current(-r * self.capacity, duration=float(d),
                                     termination=f"{V_MAX + 1e-3} V")
                 for r, d in zip(rates, durations_s) if d > 0]
        sim = pybamm.Simulation(self.model, parameter_values=self.pv,
                                experiment=pybamm.Experiment(steps))
        sol = sim.solve(initial_soc=Q0)
        self.calls += 1
        t = sol["Time [s]"].entries
        throughput = -sol["Discharge capacity [A.h]"].entries
        loss = sum(sol[v].entries for v in LOSS_VARS) * 1e3  # mAh
        volt = sol["Terminal voltage [V]"].entries
        q = Q0 + (throughput - throughput[0]) / self.capacity
        return {"t": t, "q": q, "loss": loss - loss[0], "v": volt,
                "complete": bool(q[-1] >= Q1 - 1e-4) and float(volt.max()) <= V_MAX + 1e-6}

    def protocol(self, s):
        """Run a SOC-domain protocol s (hours per unit SOC in each cell)."""
        rates = 1.0 / np.asarray(s)
        durations = H * np.asarray(s) * 3600.0
        trace = self.charge(rates, durations)
        return float(trace["loss"][-1]), trace["complete"], float(trace["v"].max())

    def cccv(self, rate):
        """CC at ``rate`` until V_MAX, then CV at V_MAX until SOC reaches Q1.

        Returns (damage at Q1, time to Q1 [h]); the CV step is cut at Q1 by
        interpolating the trace."""
        steps = [pybamm.step.current(-rate * self.capacity, termination=f"{V_MAX} V"),
                 pybamm.step.voltage(V_MAX, duration=4 * 3600, termination="C/50")]
        sim = pybamm.Simulation(self.model, parameter_values=self.pv,
                                experiment=pybamm.Experiment(steps))
        sol = sim.solve(initial_soc=Q0)
        self.calls += 1
        t = sol["Time [s]"].entries
        throughput = -sol["Discharge capacity [A.h]"].entries
        loss = sum(sol[v].entries for v in LOSS_VARS) * 1e3
        q = Q0 + (throughput - throughput[0]) / self.capacity
        if q[-1] < Q1 - 1e-6:
            return float("nan"), float("inf")
        i = int(np.argmax(q >= Q1))
        w = (Q1 - q[i - 1]) / (q[i] - q[i - 1])
        dmg = loss[i - 1] + w * (loss[i] - loss[i - 1]) - loss[0]
        time_h = (t[i - 1] + w * (t[i] - t[i - 1]) - t[0]) / 3600
        return float(dmg), float(time_h)

    def cccv_matched(self, tau):
        """CC-CV whose time to Q1 equals tau (bisection on the CC rate)."""
        lo, hi = 0.1, 8.0
        if self.cccv(hi)[1] > tau:
            return {"damage": float("nan"), "complete": False, "rate": hi}
        for _ in range(14):
            mid = 0.5 * (lo + hi)
            _, t = self.cccv(mid)
            lo, hi = (mid, hi) if t > tau else (lo, mid)
        dmg, t = self.cccv(hi)
        return {"damage": dmg, "complete": True, "rate": hi, "time_min": t * 60}


def probe(cell: Cell):
    """Constant-current charges: damage density psi(q, I) and the voltage limit."""
    psi = np.full((len(PROBE_RATES), N_CELLS), np.nan)
    reach = np.zeros(N_CELLS)  # highest rate that stays below V_MAX through each cell
    for i, rate in enumerate(PROBE_RATES):
        tr = cell.charge([rate], [(Q1 - Q0) / rate * 3600.0])
        loss_at_edges = np.interp(EDGES, tr["q"], tr["loss"], right=np.nan)
        ok = EDGES[1:] <= tr["q"][-1] + 1e-9
        psi[i, ok] = (np.diff(loss_at_edges) / H)[ok]  # mAh per unit SOC
        reach[ok] = np.maximum(reach[ok], rate)
    return psi, reach


def fit_cells(psi):
    """Fit psi_k(I) = b_k + a_k I^alpha with one exponent alpha = p - 1 for all cells.

    ``b_k`` is damage per unit charge that does not depend on the rate; it adds
    the same constant to every protocol and does not change the optimum.  The
    remaining term is exactly the geocharge model a(q) I^p per unit time.
    """
    rates = np.asarray(PROBE_RATES)
    best = None
    for alpha in np.linspace(0.2, 6.0, 581):
        a, b, sse = np.zeros(N_CELLS), np.zeros(N_CELLS), 0.0
        for k in range(N_CELLS):
            ok = np.isfinite(psi[:, k])
            X = np.column_stack([np.ones(ok.sum()), rates[ok] ** alpha])
            coef, *_ = np.linalg.lstsq(X, psi[ok, k], rcond=None)
            if coef[0] < 0:  # b >= 0
                coef = np.array([0.0, (X[:, 1] @ psi[ok, k]) / (X[:, 1] @ X[:, 1])])
            b[k], a[k] = coef
            sse += float(np.sum((X @ coef - psi[ok, k]) ** 2))
        if best is None or sse < best[0]:
            best = (sse, alpha, a.copy(), b.copy())
    sse, alpha, a, b = best
    ok = np.isfinite(psi)
    total = float(np.sum((psi[ok] - psi[ok].mean()) ** 2))
    # Per-cell exponent where at least 4 rates reach the cell (diagnostic only).
    local = []
    for k in range(N_CELLS):
        m = np.isfinite(psi[:, k])
        if m.sum() < 4:
            local.append(None)
            continue
        errs = []
        for al in np.linspace(0.2, 6.0, 291):
            X = np.column_stack([np.ones(m.sum()), rates[m] ** al])
            coef, *_ = np.linalg.lstsq(X, psi[m, k], rcond=None)
            errs.append((float(np.sum((X @ coef - psi[m, k]) ** 2)), al))
        local.append(min(errs)[1])
    return {"alpha": float(alpha), "a": a, "b": b, "r2": 1 - sse / total, "local_alpha": local}


def surrogate(fit):
    a, b, alpha = fit["a"], fit["b"], fit["alpha"]

    def value(s):
        return b + a * s ** (-alpha)

    def slope(s):
        return alpha * a * s ** (-alpha - 1)

    return value, slope


def safe_waterfill(cell, value, slope, tau, s_floor, max_repairs=8):
    """Water-filling with closed-loop repair of the voltage limit.

    The limit u(q) estimated from CC charges is not exact for a varying current.
    When a charge trips V_MAX at SOC q, the rate of the cell containing q is
    lowered by 15 % (its floor raised) and the profile is recomputed.  Every
    attempt is one more simulated charge and is counted."""
    floor = s_floor.copy()
    for attempt in range(max_repairs + 1):
        if H @ floor > tau:
            return None, attempt
        wf = waterfill_convex(slope, value, H, tau, floor)
        trace = cell.charge(1.0 / wf.s, H * wf.s * 3600.0)
        if trace["complete"]:
            return (wf, float(trace["loss"][-1]), float(trace["v"].max())), attempt + 1
        k = int(np.clip(np.searchsorted(EDGES, trace["q"][-1]) - 1, 0, N_CELLS - 1))
        floor[k] = max(floor[k], wf.s[k] * 1.15)
    return None, max_repairs + 1


def predicted(value, s):
    return float(np.sum(H * value(np.asarray(s))))


def multistep_s(fractions, s_floor, tau):
    """4-step protocol in SOC-domain form with given split of the slack."""
    idx = np.minimum((np.arange(N_CELLS) * 4) // N_CELLS, 3)
    base = np.array([s_floor[idx == w].max() for w in range(4)])
    width = np.array([H[idx == w].sum() for w in range(4)])
    slack = tau - base @ width
    return (base + fractions * slack / width)[idx]


def run(temp_c: float, tau_rates, search_evals: int, seed: int, thermal: str):
    cell = Cell(temp_c, thermal)
    t0 = time.time()
    psi, reach = probe(cell)
    fit = fit_cells(psi)
    value, slope = surrogate(fit)
    if np.any(reach <= 0):
        raise RuntimeError("some SOC cell is not reachable below the voltage limit")
    s_floor = 1.0 / reach
    floor = float(H @ s_floor)
    out = {"temp_c": temp_c, "thermal": thermal, "psi": psi.tolist(), "reach": reach.tolist(),
           "p": fit["alpha"] + 1, "a": fit["a"].tolist(), "b": fit["b"].tolist(),
           "fit_r2": fit["r2"], "local_p": [None if x is None else x + 1 for x in fit["local_alpha"]],
           "fastest_min": floor * 60, "budgets": []}

    # Q1: additivity on random protocols (random 14-step, random 4-step).
    rng = np.random.default_rng(seed)
    checks = []
    for _ in range(12):
        tau = floor * rng.uniform(1.05, 2.5)
        extra = rng.dirichlet(np.full(N_CELLS, 0.5)) * (tau - H @ s_floor) / H
        s = s_floor + extra
        sim, ok, _ = cell.protocol(s)
        if ok:
            checks.append({"pred": predicted(value, s), "sim": sim})
    out["additivity"] = checks

    for stretch in tau_rates:
        tau = floor * stretch  # hours
        avg_rate = (Q1 - Q0) / tau
        entry = {"stretch": stretch, "avg_rate": avg_rate, "tau_min": tau * 60}
        found, sims = safe_waterfill(cell, value, slope, tau, s_floor)
        if found is None:
            entry["waterfill"] = {"damage": float("nan"), "complete": False, "sims": sims}
        else:
            wf, dmg, vmax = found
            entry["waterfill"] = {"damage": dmg, "complete": True, "vmax": vmax, "sims": sims,
                                  "rates": (1 / wf.s).tolist(), "predicted": predicted(value, wf.s)}
        entry["rate_independent"] = float(H @ fit["b"])
        cc = np.full(N_CELLS, tau / (Q1 - Q0))
        entry["cc"] = dict(zip(("damage", "complete", "vmax"), cell.protocol(cc)))
        entry["cccv"] = cell.cccv_matched(tau)
        # Decreasing heuristic: rates proportional to (1.5 - q), rescaled to tau.
        shape = 1.0 / (1.5 - CENTERS)
        dec = shape * tau / (H @ shape)
        dec = np.maximum(dec, s_floor)
        dec *= tau / (H @ dec)
        entry["decreasing"] = dict(zip(("damage", "complete", "vmax"), cell.protocol(dec)))
        # Best 4-step by direct search on the DFN (budget search_evals).
        history = []

        def objective(z):
            fr = np.exp(z) / np.exp(z).sum()
            s = multistep_s(fr, s_floor, tau)
            dmg, ok, vmax = cell.protocol(s)
            val = dmg if ok else dmg * 10 + 1e3
            history.append((val, fr.tolist(), ok))
            return val

        minimize(objective, np.zeros(4), method="Nelder-Mead",
                 options={"maxfev": search_evals, "initial_simplex": None})
        best = min(history)
        entry["best4_search"] = {"damage": best[0], "fractions": best[1], "complete": best[2],
                                 "evals": len(history)}
        out["budgets"].append(entry)
        def show(key):
            e = entry[key]
            return f"{e['damage']:.2f}" + ("" if e["complete"] else "(incompleta)")
        print(f"T={temp_c} x{stretch} avg {avg_rate:.2f}C  WF {show('waterfill')}"
              f"  CC-CV {show('cccv')}  CC {show('cc')}  DEC {show('decreasing')}"
              f"  4step* {show('best4_search')} mAh  ({time.time() - t0:.0f}s)", flush=True)
    out["dfn_calls"] = cell.calls
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--temps", type=float, nargs="+", default=[10.0, 25.0])
    ap.add_argument("--stretch", type=float, nargs="+", default=[1.1, 1.3, 1.6, 2.0],
                    help="charging time as a multiple of the fastest feasible time")
    ap.add_argument("--search-evals", type=int, default=60)
    ap.add_argument("--thermal", default="isothermal")
    ap.add_argument("--out", type=Path, default=Path("results/pybamm_pilot.json"))
    args = ap.parse_args()
    pybamm.set_logging_level("ERROR")
    results = [run(t, args.stretch, args.search_evals, 0, args.thermal) for t in args.temps]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
