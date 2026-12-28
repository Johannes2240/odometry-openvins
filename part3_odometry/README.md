# Part 3: running OpenVINS on EuRoC V1_01_easy

The write-up is in sections 4 to 6 of `../Odometry_Report.pdf`. `results/part3_runs.csv` has the errors of every run.
`../rviz_recording.mp4` shows the released ROS 2 node in RViz in real time (green: estimate, white: ground truth).

## Reproduce

Needs Ubuntu 22.04 (WSL2 works) with ROS 2 Humble, about 12 GB of memory and 6 GB of disk. No sudo.
The setup and serial runner are shared with `../part6_odometry`. Leave the computer idle during the runs, and close RViz.

```bash
bash ../part6_odometry/scripts/setup.sh                    # code, libraries, dataset, build
bash ../part6_odometry/scripts/sweep_serial.sh accuracy    # serial runs (8 min)
bash scripts/live10.sh; bash scripts/live10.sh solo        # released node, 10 + 3 runs (6 + 8 min)
bash scripts/make_variants.sh; bash scripts/run_variants.sh  # which fix matters (2 + 13 min)
bash scripts/run_2020.sh                                   # settings of 2020 (3 min)
bash scripts/evaluate_part3.sh                             # ATE, RPE, figure
bash scripts/demo_rviz.sh released                         # RViz; "fixed" uses the longer IMU queue
```

On Windows, `python scripts/record_rviz.py rviz_recording.mp4 released` runs the demo and records only the RViz window.

In the CSV, `live` is the released node, `live_solo` one run at a time, `live_rviz` with RViz open, `live_loaded` the
group disturbed by other programs, `variant_*` the diagnostic nodes, `serial` the serial reader and `set2020*` the old settings.
`ate_*` uses rigid alignment and `ate4_*` position and yaw alignment.

OpenVINS commit: `69488123ed9362dd44b6f28e7f4680abbff1442b` (30 November 2025). evo 1.38.0.
