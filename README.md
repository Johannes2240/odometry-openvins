# Odometry from papers to real data

Combination 20: OpenVINS (paper 8) and VINS-Fusion (paper 9). OpenVINS is replicated on EuRoC V1_01_easy with stereo cameras and an IMU.

| Path | Content |
|---|---|
| `Odometry_Report.pdf` | the report, with the additional analysis in Appendix B |
| `rviz_recording.mp4` | the released OpenVINS ROS 2 node in RViz, in real time (green: estimate, white: ground truth) |
| `part3_odometry/` | replication: scripts, RViz configuration, diagnostic nodes, results |
| `part6_odometry/` | setup, serial bag runner, and the analysis of the number of tracked features |
| `report/` | text of the report and the script that builds the PDF |

## Reproduce

Needs Ubuntu 22.04 (WSL2 works) with ROS 2 Humble, about 12 GB of memory and 6 GB of disk. No sudo.

```bash
bash part6_odometry/scripts/setup.sh               # libraries, OpenVINS, dataset, build (into ~/odom_ws)
bash part3_odometry/scripts/demo_rviz.sh released  # watch a run in RViz (needs the serial runs, see below)
```

`demo_rviz.sh` uses one serial run to place the ground truth in the same frame, so run
`bash part6_odometry/scripts/sweep_serial.sh accuracy` first. All other steps are in
[part3_odometry/README.md](part3_odometry/README.md) and [part6_odometry/README.md](part6_odometry/README.md).

OpenVINS commit `69488123ed9362dd44b6f28e7f4680abbff1442b` (30 November 2025), ROS 2 Humble, evo 1.38.0.
The released `euroc_mav` configuration is used without changes, except for logging and the parameter studied in Appendix B.
