#!/usr/bin/env bash
# usage: run_one.sh <num_pts> <tag> <ros_domain_id> [play_rate]
# Plays V1_01_easy through OpenVINS (stereo + IMU) and saves the state and per-frame timing.
N=$1; TAG=$2; export ROS_DOMAIN_ID=$3; RATE=${4:-1.0}
source "$(dirname "$0")/env.sh"
OUT=$WS/${RUNS:-runs}/n${N}_${TAG}; mkdir -p $OUT; rm -f $OUT/*
CFG=$(ros2 pkg prefix ov_msckf)/share/ov_msckf/config/euroc_mav/estimator_config.yaml
$(ros2 pkg prefix ov_msckf)/lib/ov_msckf/run_subscribe_msckf --ros-args -r __ns:=/ov_msckf \
  -p config_path:=$CFG -p verbosity:=INFO -p use_stereo:=true -p max_cameras:=2 \
  -p num_pts:=$N \
  -p save_total_state:=true -p filepath_est:=$OUT/est.txt -p filepath_std:=$OUT/std.txt \
  -p record_timing_information:=true -p record_timing_filepath:=$OUT/timing.txt > $OUT/node.log 2>&1 &
PID=$!
sleep 3
ros2 bag play $WS/data/V1_01_easy --rate $RATE --read-ahead-queue-size 2000 > $OUT/play.log 2>&1
sleep 2; kill -INT $PID; for i in 1 2 3 4 5 6; do kill -0 $PID 2>/dev/null || break; sleep 1; done; kill -9 $PID 2>/dev/null
echo "n=$N $TAG frames=$(grep -vc '^#' $OUT/timing.txt) states=$(grep -vc '^#' $OUT/est.txt)"
