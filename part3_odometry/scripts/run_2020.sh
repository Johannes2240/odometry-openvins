#!/usr/bin/env bash
# Current OpenVINS code with the EuRoC stereo settings the authors shipped around the paper (serial runner, 7 start times each):
#   feb = commit 4e0bd81 (4 Feb 2020, pgeneva_eth.launch), jun = commit e643bb2 (1 Jun 2020, pgeneva_serial_eth.launch)
# In 2020 num_pts counted per camera; the current code divides it by the number of cameras, so the old values are doubled here.
source "$(dirname "$0")/../../part6_odometry/scripts/env.sh"
CFG=$WS/install/ov_msckf/share/ov_msckf/config/euroc_mav/estimator_config.yaml; i=0
for v in feb jun; do [ $v = feb ] && { N=400; R=GLOBAL_3D; } || { N=300; R=ANCHORED_FULL_INVERSE_DEPTH; }
for s in 0.0 0.5 1.0 1.5 2.0 2.5 3.0; do O=$WS/runs_2020/${v}_s${s/./}; mkdir -p $O; i=$((i+1))
 ROS_DOMAIN_ID=$((60+i)) $WS/install/ov_serial_runner/lib/ov_serial_runner/run_serial --ros-args -p config_path:=$CFG -p path_bag:=$WS/data/V1_01_easy -p bag_start:=$s \
  -p verbosity:=DEBUG -p use_stereo:=true -p max_cameras:=2 -p num_pts:=$N -p fast_threshold:=15 -p grid_x:=5 -p grid_y:=3 -p max_slam:=50 -p max_msckf_in_update:=999 \
  -p feat_rep_slam:=$R -p dt_slam_delay:=5.0 -p init_window_time:=0.75 \
  -p save_total_state:=true -p filepath_est:=$O/est.txt -p filepath_std:=$O/std.txt > $O/node.log 2>&1 &
 [ $((i % 5)) = 0 ] && wait
done; done; wait; wc -l $WS/runs_2020/*/est.txt
