"""Figures of the paper from the result files (python paper/make_figures.py from the repo root)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np

from geocharge import holder_bound, pareto_front, waterfill

OUT = Path("paper/figures")
BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "lines.linewidth": 2,
    "legend.frameon": False, "savefig.bbox": "tight", "pdf.fonttype": 42})


def example_instance():
    n = 120
    h = np.full(n, 1.0 / n)
    q = (np.arange(n) + 0.5) / n
    a = 0.3 + np.exp(8 * (q - 0.85))
    u = 4.0 - 2.5 * q
    return h, q, a, u, 1.8


def fig_waterfill():
    h, q, a, u, p = example_instance()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.7))
    ax1.plot(q, u, color=MUTED, lw=1.2, ls="--")
    ax1.text(0.02, u[2] + 0.12, "current limit $u(q)$", color=MUTED, fontsize=8)
    floor = float(h @ (1 / u))
    for tau, color, label in [(1.15 * floor, ORANGE, r"$\tau=1.15\,\tau_{\min}$"),
                              (1.6 * floor, BLUE, r"$\tau=1.6\,\tau_{\min}$"),
                              (3.0 * floor, AQUA, r"$\tau=3\,\tau_{\min}$")]:
        prof = waterfill(a, h, tau, p, 1 / u)
        ax1.plot(q, prof.current, color=color, label=label)
    ax1.set_xlabel("state of charge $q$")
    ax1.set_ylabel("C-rate $I^\\star(q)$")
    ax1.legend(fontsize=8, loc="upper right")
    ax1.set_title("(a) optimal profiles: min of limit and iso-damage", fontsize=9, loc="left")
    taus = np.linspace(floor * 1.001, 4 * floor, 120)
    front = pareto_front(a, h, p, taus, 1 / u)
    bound = [holder_bound(a, h, t, p) for t in taus]
    ax2.plot(taus / floor, front, color=BLUE, label=r"$D^\star(\tau)$ (water-filling)")
    ax2.plot(taus / floor, bound, color=MUTED, ls="--", lw=1.2,
             label=r"$\Lambda^p/\tau^{p-1}$ (bound)")
    cc = [float(np.sum(h * a * (1 / t) ** (p - 1))) if (1 / t <= u).all() else np.nan
          for t in taus]
    ax2.plot(taus / floor, cc, color=ORANGE, label="constant current")
    ax2.set_xlabel(r"charging time $\tau/\tau_{\min}$")
    ax2.set_ylabel("damage per charge (a.u.)")
    ax2.legend(fontsize=8)
    ax2.set_title("(b) time--damage frontier", fontsize=9, loc="left")
    fig.savefig(OUT / "waterfill.pdf")
    plt.close(fig)


def fig_synthetic():
    data = json.loads(Path("results/synthetic.json").read_text())["records"]
    methods = [("geo-kg", "geocharge KG", BLUE), ("geo-ts", "geocharge TS", AQUA),
               ("ms-bo", "BO 4-step", ORANGE), ("ms-rand", "random 4-step", VIOLET),
               ("oracle-4step", "best 4-step*", MUTED)]
    panels = [("tight", "spec"), ("tight", "misspec"), ("slack", "spec"), ("slack", "misspec")]
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.6), sharey=True)
    for ax, (regime, world) in zip(axes, panels):
        rs = [r for r in data if r["regime"] == regime and r["world"] == world]
        for i, (key, label, color) in enumerate(methods):
            v = 100 * np.array([r[key] for r in rs])
            jitter = np.random.default_rng(i).uniform(-0.18, 0.18, v.size)
            ax.scatter(i + jitter, v, s=9, color=color, alpha=0.55, linewidths=0)
            ax.plot([i - 0.3, i + 0.3], [np.median(v)] * 2, color=INK, lw=1.6)
        ax.set_yscale("log")
        ax.set_xticks(range(len(methods)))
        ax.set_xticklabels([m[1] for m in methods], rotation=60, ha="right", fontsize=7)
        ax.set_title(f"{regime}, {'model correct' if world == 'spec' else 'misspecified'}",
                     fontsize=8)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("regret of recommendation (%)")
    fig.savefig(OUT / "synthetic.pdf")
    plt.close(fig)


def fig_pilot():
    runs = json.loads(Path("results/pybamm_pilot.json").read_text())
    run = next(r for r in runs if r["temp_c"] == 25.0)
    psi = np.array(run["psi"], dtype=float)
    rates = np.array([0.5, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0])
    a, b, p = np.array(run["a"]), np.array(run["b"]), run["p"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.7))
    centers = np.linspace(0.125, 0.675, 12)
    for k, color in zip((0, 4, 8), (BLUE, ORANGE, AQUA)):
        ok = np.isfinite(psi[:, k])
        ax1.plot(rates[ok], psi[ok, k], "o", color=color, ms=4)
        grid = np.linspace(rates[ok].min(), rates[ok].max(), 50)
        ax1.plot(grid, b[k] + a[k] * grid ** (p - 1), color=color, lw=1.4,
                 label=f"SOC {100 * centers[k]:.0f} %")
    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_xticks([0.5, 1, 2, 5])
    ax1.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g"))
    ax1.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax1.set_xlabel("C-rate")
    ax1.set_ylabel(r"$\psi$ (mAh per unit SOC)")
    ax1.legend(fontsize=8)
    ax1.set_title(f"(a) DFN, 25 °C: fit $b+aI^{{p-1}}$, p={p:.2f}", fontsize=9, loc="left")
    for r, color in zip(runs, (BLUE, ORANGE, AQUA)):
        pts = r["additivity"]
        ax2.plot([c["sim"] for c in pts], [c["pred"] for c in pts], "o", color=color, ms=4,
                 label=f"{r['temp_c']:.0f} °C")
    lim = [min(min(c["sim"] for c in r["additivity"]) for r in runs) * 0.95,
           max(max(c["sim"] for c in r["additivity"]) for r in runs) * 1.05]
    ax2.plot(lim, lim, color=MUTED, lw=1, ls="--")
    ax2.set_xlabel("DFN damage, random protocol (mAh)")
    ax2.set_ylabel("additive prediction (mAh)")
    ax2.legend(fontsize=8)
    ax2.set_title("(b) additivity over SOC", fontsize=9, loc="left")
    fig.savefig(OUT / "pilot.pdf")
    plt.close(fig)


def fig_structure():
    path = Path("results/fase2/structure_test.json")
    if not path.exists():
        return
    rows = json.loads(path.read_text())
    extra = Path("results/fase2/structure_thermal.json")
    if extra.exists():
        rows += json.loads(extra.read_text())
    conds = sorted({(r["temp_c"], r["thermal"]) for r in rows}, key=lambda c: (c[1] != "isothermal", c[0]))
    fig, axes = plt.subplots(1, len(conds), figsize=(2.5 * len(conds), 2.6), sharey=True)
    axes = np.atleast_1d(axes)
    fams = [("wf_cv", "WF-CV", BLUE), ("dec_cv", "decreasing-CV", AQUA),
            ("best4_cv", "best 4-step-CV", VIOLET)]
    for ax, (temp, thermal) in zip(axes, conds):
        rs = sorted([r for r in rows if r["temp_c"] == temp and r["thermal"] == thermal],
                    key=lambda r: r["stretch"])
        x = [r["stretch"] for r in rs]
        for key, label, color in fams:
            y = [100 * (r[key]["damage"] / r["cccv"]["damage"] - 1)
                 if r[key].get("complete") and r["cccv"].get("complete") else np.nan for r in rs]
            ax.plot(x, y, "o-", color=color, label=label, ms=4)
        ax.axhline(0, color=MUTED, lw=1, ls="--")
        ax.set_xlabel(r"$\tau/\tau_{\min}$")
        title = f"{temp:.0f} °C, {thermal}"
        if thermal != "isothermal":
            title += ", 3C (exploratory)"
            ax.text(0.5, 0.94, "WF-CV: did not complete", transform=ax.transAxes, ha="center",
                    fontsize=7, color=BLUE)
        ax.set_title(title, fontsize=9)
    axes[0].set_ylabel("damage vs CC-CV at equal time (%)")
    axes[0].legend(fontsize=7)
    fig.savefig(OUT / "structure.pdf")
    plt.close(fig)


def fig_loop():
    path = Path("results/fase2/loop_test.json")
    if not path.exists():
        return
    rows = json.loads(path.read_text())
    keys = sorted({(r["temp_c"], r["stretch"], r["seed"]) for r in rows})
    fig, ax = plt.subplots(figsize=(3.6, 2.7))
    for method, color, off in (("ms-bo", ORANGE, -0.15), ("ms-rand", VIOLET, 0.15)):
        diffs = []
        for k in keys:
            g = [r for r in rows if (r["temp_c"], r["stretch"], r["seed"]) == k]
            geo = next(r for r in g if r["method"] == "geo-ts")["rec_damage"]
            other = next(r for r in g if r["method"] == method)["rec_damage"]
            diffs.append(100 * (other / geo - 1))
        diffs = np.array(diffs)
        temps = np.array([k[0] for k in keys])
        jitter = np.random.default_rng(1).uniform(-0.08, 0.08, diffs.size)
        for temp, marker in zip(sorted(set(temps)), ("o", "s", "^")):
            sel = temps == temp
            ax.scatter(np.full(sel.sum(), 1 + off) + jitter[sel], diffs[sel], s=16, color=color,
                       alpha=0.75, linewidths=0, marker=marker,
                       label=f"{temp:.0f} °C" if method == "ms-bo" else None)
        ax.plot([1 + off - 0.1, 1 + off + 0.1], [np.median(diffs)] * 2, color=INK, lw=1.6)
    ax.axhline(0, color=MUTED, lw=1, ls="--")
    ax.set_xticks([0.85, 1.15])
    ax.set_xticklabels(["BO 4-step", "random 4-step"])
    ax.set_xlim(0.6, 1.4)
    ax.set_ylabel("damage of recommendation\nrelative to geocharge (%)")
    ax.grid(axis="x", visible=False)
    leg = ax.legend(fontsize=7, loc="upper left")
    for h in leg.legend_handles:
        h.set_color(MUTED)
    fig.savefig(OUT / "loop.pdf")
    plt.close(fig)


def fig_attia():
    path = Path("results/fase3/attia.json")
    if not path.exists():
        return
    d = json.loads(path.read_text())
    v = d["validation"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.8))
    pred = np.array([r["pred_separable"] for r in v])
    obs = np.array([r["obs_mean"] for r in v])
    sd = np.array([r["obs_sd"] for r in v])
    ax1.errorbar(pred, obs, yerr=sd, fmt="o", color=BLUE, ms=4, ecolor=GRID, elinewidth=2, capsize=0)
    for r, x, y in zip(v, pred, obs):
        if r["C"][0] >= 8.0 or r["C"][0] <= 3.6:
            ax1.annotate("-".join(f"{c:g}" for c in r["C"]), (x, y), fontsize=6, color=MUTED,
                         xytext=(4, -3), textcoords="offset points")
    ax1.set_xlabel("predicted life (separable model, cycles)")
    ax1.set_ylabel("observed life (mean ± SD, cycles)")
    m = d["metrics"]["separable"]
    ax1.set_title(f"(a) 9 validation protocols, Spearman {m['spearman']:.2f}", fontsize=9, loc="left")
    windows = np.arange(4)
    wf = np.array(d["waterfill"]["I"])
    top = np.array([4.8, 5.2, 5.2, 0.2 / (1 / 6 - 0.2 / 4.8 - 0.4 / 5.2)])
    cc = np.full(4, 4.8)
    for k, (prof, label, color) in enumerate(((cc, "constant 4.8C", MUTED),
                                              (top, "best of Attia et al.", ORANGE),
                                              (wf, "water-filling of fitted model", BLUE))):
        ax2.bar(windows + (k - 1) * 0.26, prof, width=0.26, color=color, label=label)
    ax2.set_xticks(windows)
    ax2.set_xticklabels(["0–20", "20–40", "40–60", "60–80"])
    ax2.set_xlabel("SOC window (%)")
    ax2.set_ylabel("C-rate")
    ax2.set_ylim(0, 8.2)
    ax2.legend(fontsize=7, loc="upper left", frameon=False)
    ax2.set_title("(b) 0→80 % in 10 min", fontsize=9, loc="left")
    fig.savefig(OUT / "attia.pdf")
    plt.close(fig)


def fig_cycles():
    path = Path("results/fase3/cycles_test.json")
    if not path.exists():
        return
    cyc = sorted(json.loads(path.read_text()), key=lambda r: (r["temp_c"], r["stretch"]))
    mpath = Path("results/fase3/cycles_matched.json")
    mat = {(r["temp_c"], r["stretch"]): r for r in json.loads(mpath.read_text())} if mpath.exists() else {}
    fams = (("wf_cv", "WF-CV", BLUE), ("dec_cv", "dec-CV", AQUA), ("best4_cv", "best-4-CV", VIOLET))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.8), gridspec_kw={"width_ratios": [1, 1.3], "wspace": 0.38})
    r = cyc[0]
    for f, label, color in (("cccv", "CC-CV", ORANGE), ("wf_cv", "WF-CV", BLUE)):
        t = np.array(r[f]["charge_min"])
        ax1.plot(np.arange(1, len(t) + 1), t, color=color, marker="o", ms=3, label=label)
    ax1.set_xlabel("cycle")
    ax1.set_ylabel("charge time (min)")
    ax1.legend(fontsize=8, loc="upper left")
    ax1.set_title(f"(a) rates fixed at cycle 1, {r['temp_c']:.0f} °C, "
                  f"$\\tau={r['stretch']}\\,\\tau_{{\\min}}$", fontsize=9, loc="left")
    x = np.arange(len(cyc))
    w = 0.13
    for k, (f, label, color) in enumerate(fams):
        fixed = [100 * (c[f]["cycles_to_target"] / c["cccv"]["cycles_to_target"] - 1) for c in cyc]
        ax2.bar(x + (k - 2.5) * w, fixed, width=w, color=color, alpha=0.4)
        m = [mat.get((c["temp_c"], c["stretch"])) for c in cyc]
        matched = [100 * (mm[f]["cycles_to_target"] / mm["cccv"]["cycles_to_target"] - 1) if mm else np.nan
                   for mm in m]
        ax2.bar(x + (k + 0.5) * w, matched, width=w, color=color, label=label)
    ax2.axhline(0, color=MUTED, lw=0.8)
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"{c['temp_c']:.0f} °C\n×{c['stretch']}" for c in cyc])
    ax2.set_ylabel("cycles to 20 % loss\nvs CC-CV (%)")
    ax2.legend(fontsize=7, loc="lower left", ncol=3)
    ax2.set_title("(b) life vs CC-CV; pale: rates fixed, solid: time matched", fontsize=8, loc="left")
    lo = min(ax2.get_ylim()[0], -2.2)
    ax2.set_ylim(lo, 1.8)
    fig.savefig(OUT / "cycles.pdf")
    plt.close(fig)


def fig_fine():
    path = Path("results/fase3/fine_test.json")
    if not path.exists():
        return
    rows = sorted(json.loads(path.read_text()), key=lambda r: (r["temp_c"], r["stretch"]))
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.6))
    ax1, ax2 = axes
    colors = [BLUE, AQUA, ORANGE, VIOLET]
    for r, color in zip(rows, colors):
        b = r["best12_cv"]
        traj = np.array(b["trajectory"], dtype=float)
        ref = r["cccv"]["damage"]
        ax1.plot(np.arange(1, len(traj) + 1), 100 * (1 - traj / ref), color=color,
                 label=f"{r['temp_c']:.0f} °C, ×{r['stretch']}")
        ax1.axhline(100 * (1 - r["wf_cv"]["damage"] / ref), color=color, ls=":", lw=1)
    ax1.set_xlabel("CMA-ES evaluation")
    ax1.set_ylabel("damage below CC-CV (%)")
    ax1.legend(fontsize=7, loc="lower right")
    ax1.set_title("(a) 12-cell search (dotted: WF-CV)", fontsize=9, loc="left")
    soc = 12.5 + 5.0 * np.arange(12)
    for r, color in zip(rows, colors):
        for f, ls in (("wf_cv", ":"), ("best12_cv", "-")):
            s = np.asarray(r[f].get("shape", []), dtype=float)
            if s.size == 12:
                ax2.step(soc, s / np.median(s), where="mid", color=color, ls=ls, lw=1.4)
    ax2.set_xlabel("SOC (%)")
    ax2.set_ylabel("current / median current")
    ax2.set_ylim(0, 2.4)
    ax2.set_title("(b) shapes: WF-CV dotted, best-12 solid", fontsize=9, loc="left")
    fig.savefig(OUT / "fine.pdf")
    plt.close(fig)


def fig_graphical_abstract():
    """Graphical abstract for Applied Energy (min. 1328 x 531 px, read at 13 x 5 cm)."""
    path = Path("results/fase3/attia.json")
    if not path.exists():
        return
    d = json.loads(path.read_text())
    fig = plt.figure(figsize=(13.28 / 2.0, 5.31 / 2.0))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.25, 1.0, 1.0], wspace=0.38)
    ax0 = fig.add_subplot(gs[0]); ax0.axis("off")
    lines = [(0.98, "Charge in the SOC domain", 9, INK, "bold"),
             (0.84, r"$s(q)=1/I(q)$:  $\min_s \int a(q)\,s^{1-p}dq$", 8.5, INK, "normal"),
             (0.73, r"s.t. $\int s\,dq=\tau$,  $s\geq 1/u(q)$", 8, MUTED, "normal"),
             (0.58, "convex, closed-form optimum", 8.5, INK, "normal"),
             (0.47, r"$I^\star=\min\{u,\ a^{-1/p}/c\}$", 8.5, BLUE, "normal"),
             (0.36, r"bound $D\geq\Lambda^p/\tau^{p-1}$ (Lean 4)", 8, INK, "normal"),
             (0.20, "Learn $a(q)$ by Bayesian inference:", 8, INK, "bold"),
             (0.09, "beats 3 BO baselines, 16/16 DFN runs each", 8, INK, "normal")]
    for y, txt, fs, col, wt in lines:
        ax0.text(0.0, y, txt, fontsize=fs, color=col, weight=wt, va="top", transform=ax0.transAxes)
    h, q, a, u, p = example_instance()
    floor = float(h @ (1 / u))
    ax1 = fig.add_subplot(gs[1])
    ax1.plot(q, u, color=MUTED, lw=1.0, ls="--")
    prof = waterfill(a, h, 1.6 * floor, p, 1 / u)
    ax1.plot(q, prof.current, color=BLUE, lw=2.2)
    ax1.fill_between(q, 0, prof.current, color=BLUE, alpha=0.12)
    ax1.text(0.03, u[3] + 0.15, "limit $u(q)$", fontsize=7.5, color=MUTED)
    ax1.text(0.05, 0.25, r"$I^\star(q)$", fontsize=9, color=BLUE)
    ax1.set_xlabel("state of charge $q$", fontsize=8)
    ax1.set_ylabel("C-rate", fontsize=8)
    ax1.set_title("Water-filling optimum", fontsize=9, weight="bold", loc="left")
    ax1.tick_params(labelsize=7)
    ax1.set_ylim(0, 4.4)
    ax2 = fig.add_subplot(gs[2])
    wf = np.array(d["waterfill"]["I"])
    top = np.array([4.8, 5.2, 5.2, 0.2 / (1 / 6 - 0.2 / 4.8 - 0.4 / 5.2)])
    xw = np.arange(4)
    ax2.bar(xw - 0.19, top, width=0.38, color=ORANGE, label="best of closed-loop search")
    ax2.bar(xw + 0.19, wf, width=0.38, color=BLUE, label="closed form, fitted")
    ax2.set_xticks(xw); ax2.set_xticklabels(["0–20", "20–40", "40–60", "60–80"], fontsize=7)
    ax2.set_xlabel("SOC window (%), 185 real cells", fontsize=8)
    ax2.set_ylabel("C-rate", fontsize=8)
    ax2.set_ylim(0, 8.3)
    ax2.tick_params(labelsize=7)
    m = d["metrics"]["separable"]
    ax2.legend(fontsize=6.5, loc="upper left")
    ax2.set_title(f"Real cells: rank \u03c1 = {m['spearman']:.2f}", fontsize=9, weight="bold", loc="left")
    fig.subplots_adjust(left=0.02, right=0.995, bottom=0.19, top=0.88)
    fig.savefig(OUT / "graphical_abstract.pdf", bbox_inches=None)
    fig.savefig(Path("paper/submission/graphical_abstract.png"), dpi=400, bbox_inches=None)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fig_graphical_abstract()
    fig_cycles()
    fig_fine()
    fig_waterfill()
    fig_synthetic()
    fig_pilot()
    fig_structure()
    fig_loop()
    fig_attia()


if __name__ == "__main__":
    main()
