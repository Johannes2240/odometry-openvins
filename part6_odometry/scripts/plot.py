#!/usr/bin/env python3
"""Figures and summary table for Appendix B.  usage: plot.py <results_dir>"""
import csv, sys
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = sys.argv[1]; INK, MUT, GRID, BLUE, ORANGE = "#191919", "#666666", "#e4e4e4", "#257de0", "#f47230"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": MUT, "xtick.color": MUT, "ytick.color": MUT,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .8, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left"})
rd = lambda f: list(csv.DictReader(open(f"{R}/{f}")))
rows, live, T = rd("runs.csv"), rd("live_node/runs.csv"), rd("timing.csv")
tm = {n: {k: np.median([float(t[k]) for t in T if int(t["num_pts"]) == n]) for k in T[0] if k not in ("run", "num_pts")} for n in {int(t["num_pts"]) for t in T}}
N = sorted({int(r["num_pts"]) for r in rows}); X = "num_pts (both cameras together)"
val = lambda rs, n, k: np.array([float(r[k]) for r in rs if int(r["num_pts"]) == n])

S = []
for n in N:
    d = dict(num_pts=n, per_camera=n // 2, runs=len(val(rows, n, "ate_m")))
    for k, s, name in (("ate_m", 100, "ate_cm"), ("ate_deg", 1, "ate_deg"), ("rpe1_m", 100, "rpe1_cm"), ("rpe8_m", 100, "rpe8_cm"), ("rpe8_deg", 1, "rpe8_deg")):
        v = val(rows, n, k) * s; d[name] = round(float(v.mean()), 2); d[name + "_sd"] = round(float(v.std(ddof=1)), 2)
    t = tm[n]; d.update(tracked_left=round(t["tracked_left"], 1), tracked_right=round(t["tracked_right"], 1), track_ms=round(float(t["track_ms"]), 2), update_ms=round(float(t["msckf_ms"]) + float(t["slam_ms"]), 2),
                        total_ms=round(float(t["total_ms"]), 2), p95_ms=round(float(t["p95_ms"]), 2), total_min=min(float(x["total_ms"]) for x in T if int(x["num_pts"]) == n), total_max=max(float(x["total_ms"]) for x in T if int(x["num_pts"]) == n)); S.append(d)
with open(f"{R}/summary.csv", "w", newline="") as f: w = csv.DictWriter(f, S[0]); w.writeheader(); w.writerows(S)
for d in S: print(d)

P = [n for n in N if n >= 50]   # at 20 the right camera tracks more points than at 50, so it is not part of the trend
fig, ax = plt.subplots(1, 3, figsize=(10, 3.2))
for a, k, title in ((ax[0], "ate_m", "ATE"), (ax[1], "rpe1_m", "RPE over 1 m")):
    a.plot(P, [val(rows, n, k).mean() * 100 for n in P], color=BLUE, lw=2, label="mean of 7 runs")
    for i, n in enumerate(P):
        v = val(rows, n, k) * 100; a.scatter([n] * len(v), v, s=26, color=BLUE, alpha=.45, linewidth=0, zorder=3, label="single run" if i == 0 else None)
    a.set(title=title, xlabel=X, ylabel="RMSE (cm)", xticks=P); a.set_ylim(0, max(val(rows, n, k).max() for n in P) * 108); a.legend(frameon=False, fontsize=8, loc="lower right")
a = ax[2]
for k, c, l in (("total_ms", BLUE, "whole update"), ("track_ms", ORANGE, "feature tracking")):
    a.plot(P, [d[k] for d in S if d["num_pts"] in P], "-o", color=c, lw=2, ms=6, mec="white", mew=1.2, label=l)
    for n in P:
        v = [float(t[k]) for t in T if int(t["num_pts"]) == n]; a.plot([n, n], [min(v), max(v)], color=c, lw=1.2, alpha=.7)
a.set(title="Processing time", xlabel=X, ylabel="mean per stereo frame (ms)", xticks=P); a.set_ylim(0); a.legend(frameon=False, fontsize=8, loc="upper left")
fig.tight_layout(w_pad=2); fig.savefig(f"{R}/fig_sweep.png", dpi=200)

# Released live node vs serial runner. Log axis because the live node diverged by metres.
fig, a = plt.subplots(figsize=(6.6, 2.9)); C = [50, 100, 200, 300, 400]
for off, rs, c, l in ((-.12, live, ORANGE, "released live node"), (.12, rows, BLUE, "serial runner")):
    for i, n in enumerate(C):
        v = val(rs, n, "ate_m"); a.scatter([i + off] * len(v), v, s=44, color=c, edgecolor="white", linewidth=1, zorder=3, label=l if i == 0 else None)
a.set_yscale("log"); a.set(xticks=range(5), xlabel=X, ylabel="ATE RMSE (m, log scale)"); a.set_xticklabels(C)
a.set_yticks([.03, .1, 1, 10, 100]); a.set_yticklabels(["0.03", "0.1", "1", "10", "100"]); a.minorticks_off(); a.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(f"{R}/fig_live_vs_serial.png", dpi=200)

L = lambda f: np.loadtxt(f"{R}/trajectories/{f}.tum"); gt = L("groundtruth")
fig, ax = plt.subplots(1, 3, figsize=(10, 3.7), sharex=True, sharey=True)
for a, n in zip(ax, (50, 200, 400)):
    t = L(f"n{n}_s00"); a.plot(t[:, 1], t[:, 2], color=BLUE, lw=2, label="OpenVINS"); a.plot(gt[:, 1], gt[:, 2], color=INK, lw=1, ls=(0, (4, 3)), label="ground truth")
    a.set(title=f"num_pts = {n}" + (" (default)" if n == 200 else ""), xlabel="x (m)"); a.set_aspect("equal")
ax[0].set_ylabel("y (m)"); ax[0].legend(frameon=False, fontsize=8, loc="upper left"); fig.tight_layout(); fig.savefig(f"{R}/fig_trajectory.png", dpi=200)
