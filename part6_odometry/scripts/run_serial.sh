#!/usr/bin/env bash
# usage: run_serial.sh <num_pts> <tag> <bag_start_s> <ros_domain_id>   (COUNT=1 logs tracked points; STOP=50.0 stops after 50 s of data)
N=$1; TAG=$2; START=$3; export ROS_DOMAIN_ID=$4
source "$(dirname "$0")/env.sh"
OUT=$WS/runs_serial/n${N}_${TAG}; mkdir -p $OUT; rm -f $OUT/*
CFG=$WS/install/ov_msckf/share/ov_msckf/config/euroc_mav/estimator_config.yaml
$WS/install/ov_serial_runner/lib/ov_serial_runner/run_serial --ros-args \
  -p config_path:=$CFG -p path_bag:=$WS/data/V1_01_easy -p bag_start:=$START \
  ${STOP:+-p bag_stop:=$STOP} ${COUNT:+-p count_path:=$OUT/counts.txt} -p verbosity:=INFO -p use_stereo:=true -p max_cameras:=2 -p num_pts:=$N \
  -p save_total_state:=true -p filepath_est:=$OUT/est.txt -p filepath_std:=$OUT/std.txt \
  -p record_timing_information:=true -p record_timing_filepath:=$OUT/timing.txt > $OUT/node.log 2>&1
echo "n=$N $TAG exit=$? $(grep -a -o 'SERIAL.*' $OUT/node.log) frames=$(grep -vc '^#' $OUT/timing.txt)"
