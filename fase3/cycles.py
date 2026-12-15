"""Phase 3c: does the ranking by single-charge damage survive repeated cycling?

For one condition (temperature, time budget) the four phase-2a families (CC-CV,
WF-CV, decreasing-CV, best 4-window-CV) are matched to tau on a fresh cell, as
in phase 2a.  Each protocol, with its rates now fixed, is then cycled:

    discharge at 1C to the voltage V_bottom of the fresh cell at Q0 = 10 % SOC
    with a CV phase at V_bottom down to C/20, rest 10 min, charge with the protocol (CV clamp) by a charge of
    (Q1 - Q0) x nominal capacity, rest 10 min.

The degradation state (lithium inventory, SEI, plated lithium) carries over
from cycle to cycle, so the feedback of ageing on plating is included.  The
outcome is the number of cycles to a loss of 20 % of the nominal capacity to
plating + SEI (linear interpolation between cycles), and the mean charging
time per cycle (the rates are fixed, so the time drifts as the cell ages).

Usage: python -m fase3.cycles --temps 10 40 --stretch 1.3 1.6 --out results/fase3/cycles_test.json
"""

from __future__ import annotations

import argparse
import json
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pybamm

from fase2 import dfn

from .variants import make_cell

WINDOWS = np.minimum((np.arange(dfn.N_CELLS) * 4) // dfn.N_CELLS, 3)
LOSS_TARGET = 0.20   # fraction of nominal capacity (end of life at 80 %)
MAX_CYCLES = 300


def _families(structure_row):
    a, p = np.asarray(structure_row["fit"]["a"]), structure_row["fit"]["p"]
    wf = a ** (-1.0 / p)
    dec = 1.5 - dfn.CENTERS
    b4 = np.asarray(structure_row["best4_cv"]["shape"], float)
    b4 = b4[WINDOWS] if b4.size == 4 else b4
    return {"wf_cv": wf / wf.mean(), "dec_cv": dec / dec.mean(), "best4_cv": b4 / b4.mean()}


def _charge_steps(cell, rates, dc0):
    """Charge steps of a protocol (None = CC-CV at rates[0]) from discharge capacity dc0."""
    steps = []
    if np.ndim(rates) == 0:
        target = (dfn.Q1 - dfn.Q0) * cell.capacity - dc0
        steps.append(pybamm.step.current(-float(rates) * cell.capacity, duration=24 * 3600,
                                         termination=[f"{dfn.V_MAX} V", dfn._throughput(target)]))
        steps.append(pybamm.step.voltage(dfn.V_MAX, duration=24 * 3600,
                                         termination=[dfn._throughput(target), "C/200"]))
        return steps
    for k, rate in enumerate(rates):
        target = (dfn.EDGES[k + 1] - dfn.Q0) * cell.capacity - dc0
        steps.append(pybamm.step.current(-float(rate) * cell.capacity, duration=24 * 3600,
                                         termination=[f"{dfn.V_MAX} V", dfn._throughput(target)]))
        steps.append(pybamm.step.voltage(dfn.V_MAX, duration=24 * 3600,
                                         termination=[dfn._throughput(target), "C/200"]))
    return steps


def cycle_protocol(cell, rates, v_bottom):
    """Cycle until the loss target or MAX_CYCLES; returns per-cycle loss and charge time."""
    loss_target = LOSS_TARGET * cell.capacity * 1e3
    sol, losses, times = None, [], []
    for n in range(MAX_CYCLES):
        dc0 = 0.0 if sol is None else float(sol["Discharge capacity [A.h]"].entries[-1])
        steps = _charge_steps(cell, rates, dc0) + [pybamm.step.rest(600)]
        sim = pybamm.Simulation(cell.model, parameter_values=cell.pv,
                                experiment=pybamm.Experiment(steps))
        if sol is None:
            sol = sim.solve(initial_soc=dfn.Q0)
            t_start = 0.0
        else:
            t_start = float(sol["Time [s]"].entries[-1])
            sol = sim.solve(starting_solution=sol)
        t = sol["Time [s]"].entries
        cur = sol["Current [A]"].entries
        charging = (t > t_start) & (cur < -1e-6)
        times.append(float((t[charging].max() - t_start) / 60) if charging.any() else np.nan)
        loss = float(sum(sol[v].entries[-1] for v in dfn.LOSS_VARS) * 1e3)
        losses.append(loss)
        if loss >= loss_target:
            break
        dis = [pybamm.step.current(cell.capacity, duration=24 * 3600,
                                   termination=[f"{v_bottom} V"]),
               pybamm.step.voltage(v_bottom, duration=24 * 3600, termination=["C/20"]),
               pybamm.step.rest(600)]
        sim = pybamm.Simulation(cell.model, parameter_values=cell.pv,
                                experiment=pybamm.Experiment(dis))
        sol = sim.solve(starting_solution=sol)
        # keep memory bounded: only the last state is needed from here on
        sol = sol.last_state if hasattr(sol, "last_state") else sol
    losses = np.array(losses)
    if losses[-1] >= loss_target:
        k = int(np.argmax(losses >= loss_target))
        prev = losses[k - 1] if k > 0 else 0.0
        life = k + (loss_target - prev) / (losses[k] - prev)
    else:
        life = float("nan")
    return {"cycles_to_target": float(life), "loss_per_cycle": np.diff(np.r_[0, losses]).tolist(),
            "charge_min": times, "n_cycles": len(losses)}


def condition(args):
    temp_c, stretch, row = args
    t0 = time.time()
    cell = make_cell(temp_c, "okane")
    fastest = cell.cccv(cell.max_rate)
    tau = stretch * fastest["time_h"]
    # voltage of the fresh cell at Q0 after a rest: the bottom of every cycle
    rest = pybamm.Simulation(cell.model, parameter_values=cell.pv,
                             experiment=pybamm.Experiment([pybamm.step.rest(60)]))
    v_bottom = float(rest.solve(initial_soc=dfn.Q0)["Terminal voltage [V]"].entries[-1])
    out = {"temp_c": temp_c, "stretch": stretch, "tau_min": tau * 60, "v_bottom": v_bottom}
    m = dfn.match_time(lambda x: cell.cccv(x), tau, 0.2, cell.max_rate)
    plans = {"cccv": (m, float(m["x"]) if m["complete"] else None)}
    for fam, shape in _families(row).items():
        m = dfn.match_time(lambda x, s=shape: cell.run(x * s), tau, 0.1, cell.max_rate)
        plans[fam] = (m, np.minimum(m["x"] * shape, cell.max_rate) if m["complete"] else None)
    for fam, (m, rates) in plans.items():
        if rates is None:
            out[fam] = {"complete": False}
            continue
        res = cycle_protocol(cell, rates, v_bottom)
        out[fam] = {"complete": True, "single_damage": m["damage"],
                    "rates": np.atleast_1d(rates).tolist()} | res
    out["seconds"] = time.time() - t0
    print(f"T={temp_c} x{stretch}: " + "  ".join(
        f"{f} {out[f].get('single_damage', float('nan')):.2f}/{out[f].get('cycles_to_target', float('nan')):.1f}"
        for f in ("cccv", "wf_cv", "dec_cv", "best4_cv")) + f"  ({out['seconds']:.0f}s)", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--structure", type=Path, default=Path("results/fase2/structure_test.json"))
    ap.add_argument("--temps", type=float, nargs="+", default=[10.0, 40.0])
    ap.add_argument("--stretch", type=float, nargs="+", default=[1.3, 1.6])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    rows = json.loads(args.structure.read_text())
    jobs = []
    for t in args.temps:
        for s in args.stretch:
            row = next(r for r in rows if r["temp_c"] == t and abs(r["stretch"] - s) < 1e-9)
            jobs.append((t, s, row))
    with Pool(args.workers) as pool:
        results = pool.map(condition, jobs, chunksize=1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=1, default=float))


if __name__ == "__main__":
    main()
