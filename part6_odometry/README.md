# Part 6: how the number of tracked features affects OpenVINS

Setting tested: `num_pts` (default 200), stereo + IMU, on EuRoC V1_01_easy.
The write-up is Appendix B of `../Odometry_Report.pdf`; the numbers behind it are in `results/`.

## Reproduce

Needs Ubuntu 22.04 (WSL2 works) with ROS 2 Humble, about 12 GB of memory and 6 GB of disk. No sudo.

```bash
bash scripts/setup.sh                       # code, libraries, dataset, build
bash scripts/sweep_serial.sh accuracy       # 42 runs, about 8 min on 20 threads
bash scripts/sweep_serial.sh count          # points really tracked per camera
bash scripts/sweep_serial.sh timing         # 24 short runs, one at a time; leave the computer idle
bash scripts/sweep.sh accuracy              # optional: 15 runs with the released live node

export PYTHONPATH=~/odom_ws/py
python3 scripts/evaluate.py ~/odom_ws runs results/live_node
python3 scripts/evaluate.py ~/odom_ws runs_serial results
python3 scripts/plot.py results
```

## Files

| Path | Content |
|---|---|
| `serial_runner/` | ROS 2 package that feeds the bag to unmodified OpenVINS in order |
| `scripts/` | setup, runs, evaluation and plots |
| `results/runs.csv` | errors of each of the 42 runs |
| `results/summary.csv` | mean and standard deviation per setting |
| `results/timing.csv` | time per frame in each timing run |
| `results/live_node/runs.csv` | errors of the 15 live-node runs |
| `results/trajectories/` | one example trajectory per setting and the ground truth (TUM format) |

OpenVINS commit: `69488123ed9362dd44b6f28e7f4680abbff1442b` (30 November 2025). evo 1.38.0.
