#!/usr/bin/env bash
# Shows OpenVINS running on V1_01_easy in RViz, in real time (about 2.5 minutes). Green = estimate, white = ground truth.
# usage: demo_rviz.sh [released|fixed]   released = the authors' node; fixed = same node with a longer IMU queue (make_variants.sh first)
HERE=$(cd "$(dirname "$0")" && pwd); source $HERE/../../part6_odometry/scripts/env.sh; export ROS_DOMAIN_ID=30; MODE=${1:-released}
NODE=$WS/install/ov_msckf/lib/ov_msckf/run_subscribe_msckf; [ $MODE = fixed ] && NODE=$WS/install/ov_live_variants/lib/ov_live_variants/live_queue
OUT=$WS/runs_rviz/$MODE; mkdir -p $OUT; CFG=$WS/install/ov_msckf/share/ov_msckf/config/euroc_mav/estimator_config.yaml; GT=$WS/runs_rviz/gt_aligned.csv
[ -f $GT ] || python3 $HERE/make_aligned_gt.py $WS/src/open_vins/ov_data/euroc_mav/V1_01_easy.csv $WS/runs_serial/n200_s00/est.txt $GT
trap 'kill $RV $OV 2>/dev/null; sleep 1; kill -9 $OV $RV 2>/dev/null' EXIT
rviz2 -d $HERE/part3.rviz > $OUT/rviz.log 2>&1 & RV=$!
stdbuf -oL $NODE --ros-args -r __ns:=/ov_msckf -p config_path:=$CFG -p verbosity:=INFO \
  -p use_stereo:=true -p max_cameras:=2 -p path_gt:=$GT -p save_total_state:=true -p filepath_est:=$OUT/est.txt -p filepath_std:=$OUT/std.txt > $OUT/node.log 2>&1 & OV=$!
echo "RViz is opening ($MODE node). Playback starts in 8 seconds."; sleep 8
ros2 bag play $WS/data/V1_01_easy --read-ahead-queue-size 2000 > $OUT/play.log 2>&1
echo "Finished. The final trajectory stays in RViz. Press Ctrl+C here to close it."; [ -n "$HOLD" ] && sleep $HOLD || wait $RV
