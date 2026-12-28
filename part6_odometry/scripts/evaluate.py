#!/usr/bin/env python3
"""ATE, RPE and per-frame time.  usage: evaluate.py <ws> <runs_dir_name> <results_dir>"""
import csv, glob, os, re, sys, copy
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
from evo.core import metrics, sync
from evo.core.trajectory import PoseTrajectory3D
from evo.core.units import Unit
from evo.tools import file_interface

ws, rd, out = sys.argv[1:4]
GT = f"{ws}/src/open_vins/ov_data/euroc_mav/V1_01_easy.txt"
g = np.loadtxt(GT)

def load(run):
    """OpenVINS writes q_GtoI in JPL order; the same four numbers are the Hamilton q_ItoG (x y z w)."""
    rows = [l.split()[:8] for l in open(f"{run}/est.txt") if l[0] != "#"]
    d = np.array([r for r in rows if len(r) == 8], float)
    return d[np.r_[True, np.diff(d[:, 0]) > 0]]

def gt_at(t):
    p = np.column_stack([np.interp(t, g[:, 0], g[:, k]) for k in (1, 2, 3)])
    return p, Slerp(g[:, 0], Rotation.from_quat(g[:, 4:8]))(t).as_quat()

def traj(t, p, q): return PoseTrajectory3D(p, np.roll(q, 1, axis=1), t)

runs = sorted(r for r in glob.glob(f"{ws}/{rd}/n*_[rs][0-9]*") if os.path.exists(f"{r}/est.txt") and os.path.getsize(f"{r}/est.txt") > 1000)
data = {r: load(r) for r in runs}
# Same time window for every run, so an early or late filter start cannot bias the comparison.
t0 = max([g[0, 0]] + [d[0, 0] for d in data.values()]); t1 = min([g[-1, 0]] + [d[-1, 0] for d in data.values()])
print(f"{len(runs)} runs, common window {t1-t0:.1f} s")

rows = []
os.makedirs(f"{out}/trajectories", exist_ok=True)
for r in runs:
    d = data[r]; d = d[(d[:, 0] >= t0) & (d[:, 0] <= t1)]
    ref = traj(d[:, 0], *gt_at(d[:, 0])); est = traj(d[:, 0], d[:, 5:8], d[:, 1:5])
    est.align(ref, correct_scale=False)
    def m(metric): metric.process_data((ref, est)); return metric.get_statistic(metrics.StatisticsType.rmse)
    R = metrics.PoseRelation
    n, tag = re.match(r"n(\d+)_(.*)", os.path.basename(r)).groups()
    tm = np.loadtxt(f"{r}/timing.txt", delimiter=",", comments="#")
    rows.append(dict(num_pts=int(n), run=tag, frames=len(tm), start_s=round(float(data[r][0, 0]-g[0, 0]), 2),
        length_m=ref.path_length,
        ate_m=m(metrics.APE(R.translation_part)), ate_deg=m(metrics.APE(R.rotation_angle_deg)),
        rpe1_m=m(metrics.RPE(R.translation_part, 1.0, Unit.meters, all_pairs=True)),
        rpe1_deg=m(metrics.RPE(R.rotation_angle_deg, 1.0, Unit.meters, all_pairs=True)),
        rpe8_m=m(metrics.RPE(R.translation_part, 8.0, Unit.meters, all_pairs=True)),
        rpe8_deg=m(metrics.RPE(R.rotation_angle_deg, 8.0, Unit.meters, all_pairs=True))))
    if r.endswith("_s00"):  # one example per value keeps the repository small
        file_interface.write_tum_trajectory_file(f"{out}/trajectories/{os.path.basename(r)}.tum", est)
file_interface.write_tum_trajectory_file(f"{out}/trajectories/groundtruth.tum", ref)
with open(f"{out}/runs.csv", "w", newline="") as f:
    w = csv.DictWriter(f, rows[0]); w.writeheader()
    w.writerows([{k: round(v, 5) if isinstance(v, float) else v for k, v in x.items()} for x in rows])
for x in rows: print({k: round(v, 4) if isinstance(v, float) else v for k, v in x.items()})

# Timing comes only from the solo runs (time1..time4), never from runs sharing the CPU.
T = []
for r in sorted(glob.glob(f"{ws}/{rd}/n*_time[0-9]"), key=lambda s: (int(re.search(r"n(\d+)_", s)[1]), s)):
    a = np.loadtxt(f"{r}/timing.txt", delimiter=",", comments="#")[100:] * 1e3
    c = f"{r.rsplit('_', 1)[0]}_count/counts.txt"; c = np.loadtxt(c).mean(axis=0) if os.path.exists(c) else (np.nan, np.nan)
    T.append(dict(num_pts=int(re.search(r"n(\d+)_", r)[1]), run=r.rsplit("_", 1)[1], frames=len(a), track_ms=a[:, 1].mean(), msckf_ms=a[:, 3].mean(),
                  slam_ms=(a[:, 4]+a[:, 5]).mean(), total_ms=a[:, -1].mean(), p95_ms=np.percentile(a[:, -1], 95), tracked_left=c[0], tracked_right=c[1]))
if T:
    with open(f"{out}/timing.csv", "w", newline="") as f:
        w = csv.DictWriter(f, T[0]); w.writeheader()
        w.writerows([{k: round(float(v), 3) if isinstance(v, float) else v for k, v in x.items()} for x in T])
    for x in T: print({k: round(float(v), 2) if isinstance(v, float) else v for k, v in x.items()})
