"""Phase 3c, post hoc (not preregistered): cycling at equal charging time in every cycle.

In the frozen study (fase3/cycles.py) the rates of each protocol are fixed on
the fresh cell; as the cell ages, the charging time grows by a different amount
for each family (CC-CV the most), so the comparison is no longer at equal time.
Here the scale of each protocol is re-matched to tau in every cycle, as a
charger with a time target would do: from the state at the bottom of the cycle,
a secant search on log(scale) runs candidate charges until the time is within
0.3 % of tau, and the charge closest to tau is kept.  Everything else (bottom
voltage, rests, discharge with CV, 20 % loss target) is as in fase3/cycles.py.

Usage: python -m fase3.cycles_matched --temps 10 40 --stretch 1.3 1.6 --out results/fase3/cycles_matched.json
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

from .cycles import LOSS_TARGET, MAX_CYCLES, _charge_steps, _families
from .variants import make_cell


def _loss(sol):
    return float(sum(sol[v].entries[-1] for v in dfn.LOSS_VARS) * 1e3)


def _charge(cell, state, shape, x, start_soc=None):
    """One charge from ``state`` (or from a fresh cell at Q0) with rates x * shape."""
    dc0 = 0.0 if state is None else float(state["Discharge capacity [A.h]"].entries[-1])
    rates = np.float64(min(x, cell.max_rate)) if shape is None else np.minimum(x * shape, cell.max_rate)
    # charge and the 600 s rest in one experiment, as in fase3/cycles.py: a rest (or a discharge)
    # started as a separate experiment from the end of a CV step can be rejected by PyBaMM as
    # infeasible ("Event exceeded in initial conditions"), which leaves the cell at the top
    steps = _charge_steps(cell, rates, dc0) + [pybamm.step.rest(600)]
    sim = pybamm.Simulation(cell.model, parameter_values=cell.pv, experiment=pybamm.Experiment(steps))
    sol = sim.solve(initial_soc=dfn.Q0) if state is None else sim.solve(starting_solution=state)
    t = sol["Time [s]"].entries
    t_start = 0.0 if state is None else float(state["Time [s]"].entries[-1])
    charging = (t > t_start) & (sol["Current [A]"].entries < -1e-6)
    t_h = float((t[charging].max() - t_start) / 3600.0) if charging.any() else 0.0
    q_end = -(float(sol["Discharge capacity [A.h]"].entries.min()) - dc0) / cell.capacity
    complete = q_end >= (dfn.Q1 - dfn.Q0) - 1e-5
    return sol, t_h, complete


def _matched_charge(cell, state, shape, x0, tau, tol=0.003, max_runs=8):
    pts, bad = [], []
    x = float(np.clip(x0, 0.1, cell.max_rate))
    for _ in range(max_runs):
        sol, t_h, ok = _charge(cell, state, shape, x)
        if not ok:
            bad.append((abs(t_h - tau), x, t_h, sol))
            x *= 0.9
            continue
        pts.append((abs(t_h - tau), x, t_h, sol))
        if abs(t_h - tau) <= tol * tau:
            break
        if len(pts) == 1:
            x_new = x * t_h / tau
        else:
            (_, x1, t1, _), (_, x2, t2, _) = pts[-2], pts[-1]
            if abs(np.log(t2 / t1)) < 1e-9:
                break
            slope = np.log(t2 / t1) / np.log(x2 / x1)
            x_new = x2 * np.exp(np.log(tau / t2) / slope)
        x_new = float(np.clip(x_new, 0.1, cell.max_rate))
        if abs(x_new - x) < 1e-9:
            break
        x = x_new
    if not pts:   # the aged cell cannot reach Q1 below V_MAX any more: keep the closest charge
        err, x, t_h, sol = min(bad, key=lambda p: p[0])
        return sol, x, t_h, len(bad), False
    err, x, t_h, sol = min(pts, key=lambda p: p[0])
    return sol, x, t_h, len(pts) + len(bad), True


def cycle_matched(cell, shape, x0, tau, v_bottom):
    loss_target = LOSS_TARGET * cell.capacity * 1e3
    state, losses, times, scales, runs, incomplete = None, [], [], [], 0, 0
    x = x0
    for _ in range(MAX_CYCLES):
        sol, x, t_h, n, ok = _matched_charge(cell, state, shape, x, tau)
        runs += n
        incomplete += int(not ok)
        times.append(t_h * 60)
        scales.append(x)
        losses.append(_loss(sol))
        if losses[-1] >= loss_target:
            break
        dis = [pybamm.step.current(cell.capacity, duration=24 * 3600, termination=[f"{v_bottom} V"]),
               pybamm.step.voltage(v_bottom, duration=24 * 3600, termination=["C/20"]),
               pybamm.step.rest(600)]
        sim = pybamm.Simulation(cell.model, parameter_values=cell.pv, experiment=pybamm.Experiment(dis))
        dsol = sim.solve(starting_solution=sol)
        dc_end = float(dsol["Discharge capacity [A.h]"].entries[-1])
        if dc_end <= float(sol["Discharge capacity [A.h]"].entries[-1]) + 1e-3:
            raise RuntimeError(f"discharge did not run: {dsol.termination}")
        state = dsol.last_state
    losses = np.array(losses)
    if losses[-1] >= loss_target:
        k = int(np.argmax(losses >= loss_target))
        prev = losses[k - 1] if k > 0 else 0.0
        life = k + (loss_target - prev) / (losses[k] - prev)
    else:
        life = float("nan")
    return {"cycles_to_target": float(life), "loss_per_cycle": np.diff(np.r_[0, losses]).tolist(),
            "charge_min": times, "scale": scales, "runs": runs, "n_cycles": len(losses),
            "incomplete_charges": incomplete}


def condition(args):
    temp_c, stretch, row = args
    t0 = time.time()
    cell = make_cell(temp_c, "okane")
    tau = stretch * cell.cccv(cell.max_rate)["time_h"]
    rest = pybamm.Simulation(cell.model, parameter_values=cell.pv,
                             experiment=pybamm.Experiment([pybamm.step.rest(60)]))
    v_bottom = float(rest.solve(initial_soc=dfn.Q0)["Terminal voltage [V]"].entries[-1])
    out = {"temp_c": temp_c, "stretch": stretch, "tau_min": tau * 60, "v_bottom": v_bottom}
    plans = {"cccv": (None, 0.5 * cell.max_rate)}
    for fam, shape in _families(row).items():
        plans[fam] = (shape, 2.0)
    for fam, (shape, x0) in plans.items():
        out[fam] = cycle_matched(cell, shape, x0, tau, v_bottom)
    out["seconds"] = time.time() - t0
    print(f"[matched] T={temp_c} x{stretch}: " + "  ".join(
        f"{f} {out[f]['cycles_to_target']:.2f}" for f in plans) + f"  ({out['seconds']:.0f}s)", flush=True)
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
    jobs = [(t, s, next(r for r in rows if r["temp_c"] == t and abs(r["stretch"] - s) < 1e-9))
            for t in args.temps for s in args.stretch]
    with Pool(args.workers) as pool:
        results = pool.map(condition, jobs, chunksize=1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=1, default=float))


if __name__ == "__main__":
    main()
