#!/usr/bin/env python3
"""Rotate (yaw) and shift the ground truth into OpenVINS's start frame, only so RViz can draw both paths together.
usage: make_aligned_gt.py <gt.csv> <est.txt> <out.csv>"""
import sys, numpy as np
from scipy.spatial.transform import Rotation as Rot
g = np.loadtxt(sys.argv[1], delimiter=",", comments="#"); raw = [l.split(",")[0] for l in open(sys.argv[1]) if l[0] != "#"]
e = np.array([l.split()[:8] for l in open(sys.argv[2]) if l[0] != "#" and len(l.split()) > 8], float)
t = g[:, 0] * 1e-9; m = (e[:, 0] > t[0]) & (e[:, 0] < t[-1]); E = e[m, 5:8]; P = np.column_stack([np.interp(e[m, 0], t, g[:, k]) for k in (1, 2, 3)])
a, b = P - P.mean(0), E - E.mean(0)
yaw = np.arctan2((a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0]).sum(), (a[:, 0]*b[:, 0] + a[:, 1]*b[:, 1]).sum()); R = Rot.from_euler("z", yaw)
g[:, 1:4] = R.apply(g[:, 1:4] - P.mean(0)) + E.mean(0); g[:, 8:11] = R.apply(g[:, 8:11])
q = (R * Rot.from_quat(g[:, [5, 6, 7, 4]])).as_quat(); g[:, 4:8] = q[:, [3, 0, 1, 2]]
with open(sys.argv[3], "w") as f:
    f.write("#time(ns),px,py,pz,qw,qx,qy,qz,vx,vy,vz,bwx,bwy,bwz,bax,bay,baz\n")
    for r, x in zip(raw, g): f.write(r + "," + ",".join(f"{v:.7g}" for v in x[1:]) + "\n")
print("yaw", np.degrees(yaw), "rmse", np.sqrt((((R.apply(P - P.mean(0)) + E.mean(0)) - E)**2).sum(1).mean()))
