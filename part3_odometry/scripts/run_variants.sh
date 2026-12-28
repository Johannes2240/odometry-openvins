#!/usr/bin/env bash
# Five rounds; each round plays V1_01_easy in real time to the four diagnostic nodes at once (about 13 min in total).
source "$(dirname "$0")/../../part6_odometry/scripts/env.sh"; CFG=$WS/install/ov_msckf/share/ov_msckf/config/euroc_mav/estimator_config.yaml
one() { local O=$WS/runs_variants/$1_r$2; mkdir -p $O; rm -f $O/*; export ROS_DOMAIN_ID=$3
  stdbuf -oL $WS/install/ov_live_variants/lib/ov_live_variants/live_$1 --ros-args -r __ns:=/ov_msckf -p config_path:=$CFG -p verbosity:=INFO -p use_stereo:=true -p max_cameras:=2 \
    -p save_total_state:=true -p filepath_est:=$O/est.txt -p filepath_std:=$O/std.txt > $O/node.log 2>&1 & local P=$!
  sleep 3; ros2 bag play $WS/data/V1_01_easy --read-ahead-queue-size 1000 > $O/play.log 2>&1; sleep 2; kill -INT $P 2>/dev/null; sleep 2; kill -9 $P 2>/dev/null; }
for r in ${ROUNDS:-1 2 3 4 5}; do d=70; for v in base queue copy both; do d=$((d+1)); one $v $r $d & done; wait; echo "round $r done"; done 2>/dev/null
