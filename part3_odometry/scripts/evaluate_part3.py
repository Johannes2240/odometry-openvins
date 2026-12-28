#!/usr/bin/env python3
"""Part 3: ATE and RPE of all runs on V1_01_easy (live node, serial runner, 2020 settings), and the trajectory figures.
usage: evaluate_part3.py <ws> <results_dir>"""
import csv, glob, os, re, sys
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.spatial.transform import Rotation as Rot, Slerp
from evo.core import metrics
from evo.core.trajectory import PoseTrajectory3D
from evo.core.units import Unit
ws, out = sys.argv[1:3]; g = np.loadtxt(f"{ws}/src/open_vins/ov_data/euroc_mav/V1_01_easy.txt")
R = metrics.PoseRelation; rms = metrics.StatisticsType.rmse

def load(f):
    d = np.array([l.split()[:8] for l in open(f) if l[0] != "#" and len(l.split()) > 8], float)
    return d[(d[:, 0] >= g[0, 0]) & (d[:, 0] <= g[-1, 0]) & np.r_[True, np.diff(d[:, 0]) > 0]]
def traj(t, p, q): return PoseTrajectory3D(p, np.roll(q, 1, axis=1), t)
def posyaw(d, P):
    """Position + yaw alignment (4 degrees of freedom), the default of OpenVINS's own evaluation tool ov_eval."""
    E = d[:, 5:8]; a, b = E - E.mean(0), P - P.mean(0)
    r = Rot.from_euler("z", np.arctan2((a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0]).sum(), (a[:, 0]*b[:, 0]+a[:, 1]*b[:, 1]).sum()))
    return traj(d[:, 0], r.apply(a) + P.mean(0), (r * Rot.from_quat(d[:, 1:5])).as_quat())
def stat(m, ref, est): m.process_data((ref, est)); return m.get_statistic(rms)

rows, keep = [], {}
files = [("live", f) for f in glob.glob(f"{ws}/runs_live10/n200_r*/est.txt")] + [("serial", f) for f in glob.glob(f"{ws}/runs_serial/n200_s[0-3][0-9]/est.txt")]
files += [("live_solo", f) for f in glob.glob(f"{ws}/runs_live_solo/n200_r*/est.txt")] + [("live_loaded", f) for f in glob.glob(f"{ws}/runs_live_loaded/n200_r*/est.txt")]
files += [("live_rviz", f) for f in glob.glob(f"{ws}/runs_rviz/released*/est.txt")]
files += [("set2020" + v, f) for v in ("feb", "jun") for f in glob.glob(f"{ws}/runs_2020/{v}_s*/est.txt")]
files += [("variant_" + v, f) for v in ("base", "queue", "copy", "both") for f in glob.glob(f"{ws}/runs_variants/{v}_r*/est.txt")]
for mode, f in sorted(files):
    d = load(f); P = np.column_stack([np.interp(d[:, 0], g[:, 0], g[:, k]) for k in (1, 2, 3)])
    ref = traj(d[:, 0], P, Slerp(g[:, 0], Rot.from_quat(g[:, 4:8]))(d[:, 0]).as_quat())
    e6 = traj(d[:, 0], d[:, 5:8], d[:, 1:5]); e6.align(ref); e4 = posyaw(d, P); run = os.path.basename(os.path.dirname(f)).split("_")[-1]
    log = open(os.path.dirname(f) + "/node.log", errors="ignore").read()
    lost = [int(n) for n in re.findall(r"\[IMUGAP\] [\d.]+ lost (\d+)", log)] if mode.startswith("variant") else None
    x = dict(mode=mode, run=run, poses=len(d), imu_lost="" if lost is None else sum(lost), ate_m=stat(metrics.APE(R.translation_part), ref, e6), ate_deg=stat(metrics.APE(R.rotation_angle_deg), ref, e6),
             ate4_m=stat(metrics.APE(R.translation_part), ref, e4), ate4_deg=stat(metrics.APE(R.rotation_angle_deg), ref, e4))
    for L in (1, 8, 16, 24, 32, 40, 48):
        x[f"rpe{L}_m"] = stat(metrics.RPE(R.translation_part, float(L), Unit.meters, all_pairs=True), ref, e6)
        x[f"rpe{L}_deg"] = stat(metrics.RPE(R.rotation_angle_deg, float(L), Unit.meters, all_pairs=True), ref, e6)
    rows.append(x); keep[(mode, run)] = (ref, e6, x["ate_m"])
os.makedirs(out, exist_ok=True)
with open(f"{out}/part3_runs.csv", "w", newline="") as f:
    w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows([{k: round(float(v), 5) if isinstance(v, float) else v for k, v in x.items()} for x in rows])
for mode in ("live", "live_solo", "live_rviz", "live_loaded", "serial", "set2020feb", "set2020jun", "variant_base", "variant_queue", "variant_copy", "variant_both"):
    S = [x for x in rows if x["mode"] == mode]
    if not S: continue
    print(mode, len(S), {k: "%.4f+-%.4f" % (np.mean([x[k] for x in S]), np.std([x[k] for x in S], ddof=1)) for k in S[0] if k not in ("mode", "run", "poses", "imu_lost")} if len(S) > 1 else S[0])
    print("   sorted ate_m", sorted(round(x["ate_m"], 3) for x in S), "\n   range ate_m", min(x["ate_m"] for x in S), max(x["ate_m"] for x in S), "poses", {x["poses"] for x in S}, "imu lost", [x["imu_lost"] for x in S])

# Figure: the released-node run with the median ATE, and a run with the longer IMU queue, against ground truth
L = sorted([(v[2], k) for k, v in keep.items() if k[0] == "live"]); med = L[(len(L)-1)//2][1]; print("plotted", med)
INK, MUT, GRID = "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": MUT, "xtick.color": MUT, "ytick.color": MUT, "text.color": INK, "axes.grid": True,
    "grid.color": GRID, "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left"})
fig, ax = plt.subplots(1, 3, figsize=(9.8, 3.7), gridspec_kw=dict(width_ratios=[1, 1, 1.45]))
for i, (key, name, col) in enumerate([(med, "Released node", "#257de0"), (("variant_queue", "r1"), "Longer IMU queue", "#d9601a")]):
    ref, est, a = keep[key]; A, B, t = est.positions_xyz, ref.positions_xyz, est.timestamps - est.timestamps[0]
    ax[i].plot(A[:, 0], A[:, 1], color=col, lw=1.8, label="estimate"); ax[i].plot(B[:, 0], B[:, 1], color=INK, lw=.9, ls=(0, (4, 3)), label="ground truth")
    ax[i].set(title=name, xlabel="x (m)", ylabel="y (m)" if i == 0 else "", ylim=(-2.7, 4.3)); ax[i].set_aspect("equal"); ax[i].legend(frameon=False, fontsize=7.5, loc="upper left")
    ax[2].plot(t, 100*np.linalg.norm(A-B, axis=1), color=col, lw=1.5, label=f"{name} (ATE {100*a:.1f} cm)")
ax[2].set(title="Position error over time", xlabel="time after initialisation (s)", ylabel="error (cm)", xlim=(0, t[-1])); ax[2].set_ylim(0, ax[2].get_ylim()[1]*1.2); ax[2].legend(frameon=False, fontsize=7.5, loc="upper left")
fig.tight_layout(); fig.savefig(f"{out}/fig_part3_trajectory.png", dpi=200)
