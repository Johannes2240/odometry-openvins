#!/usr/bin/env bash
# Real-time runs of the released ROS 2 node with the default configuration. Close RViz and leave the computer idle:
# under extra load the node loses the trajectory (see the report, problem 7).
# usage: live10.sh [batch|solo]   batch: 10 runs, 5 at a time on separate ROS domains (6 min); solo: 3 runs one by one (8 min)
P6=$(cd "$(dirname "$0")/../../part6_odometry/scripts" && pwd)
if [ "$1" = solo ]; then export RUNS=runs_live_solo; for r in 1 2 3; do bash $P6/run_one.sh 200 r$r 56 1.0; done; exit; fi
export RUNS=runs_live10
for b in ${BATCHES:-"6,7,8,9,10 11,12,13,14,15"}; do for r in ${b//,/ }; do bash $P6/run_one.sh 200 r$r $((40+r)) 1.0 & done; wait; done
