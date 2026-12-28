#!/usr/bin/env bash
# Copies two OpenVINS files, inserts the switchable fixes, and builds the four diagnostic nodes (about 2 min).
H=$(cd "$(dirname "$0")" && pwd); source $H/../../part6_odometry/scripts/env.sh; D=$WS/deps/usr; OV=$WS/src/open_vins/ov_msckf; GEN=$WS/variants_src; mkdir -p $GEN
cp $OV/src/run_subscribe_msckf.cpp $GEN/
python3 - $OV/src/ros/ROS2Visualizer.cpp $GEN/ROS2Visualizer.cpp <<'P'
import sys
s = open(sys.argv[1]).read()
def sub(a, b):
    global s
    i = s.index("ROS2Visualizer::callback_inertial(const") if "thread" in a or "feed" in a else 0
    assert a in s[i:], a; s = s[:i] + s[i:].replace(a, b, 1)
s = s.replace('#include "ROS2Visualizer.h"', '#include "ros/ROS2Visualizer.h"', 1)
sub("(topic_imu, rclcpp::SensorDataQoS(),", "(topic_imu,\n#ifdef FIX_QUEUE\n rclcpp::QoS(2000).reliable(),\n#else\n rclcpp::SensorDataQoS(),\n#endif\n")
sub("  _app->feed_measurement_imu(message);", "  static double last_stamp = -1;\n  if (last_stamp > 0 && message.timestamp - last_stamp > 0.0075)\n    printf(\"[IMUGAP] %.4f lost %d\\n\", message.timestamp, (int)std::lround((message.timestamp - last_stamp) / 0.005) - 1);\n  last_stamp = message.timestamp;\n  _app->feed_measurement_imu(message);")
sub("std::thread thread([&] {", "std::thread thread(\n#ifdef FIX_COPY\n  [this, message]\n#else\n  [&]\n#endif\n  {")
open(sys.argv[2], "w").write(s)
P
diff $OV/src/ros/ROS2Visualizer.cpp $GEN/ROS2Visualizer.cpp
export CMAKE_PREFIX_PATH=$D:$CMAKE_PREFIX_PATH LIBRARY_PATH=$D/lib/x86_64-linux-gnu CPATH=$D/include:$D/include/suitesparse
cd $WS; ln -sfn "$H/../live_variants" src/ov_live_variants
MAKEFLAGS=-j3 colcon build --base-paths src --packages-select ov_live_variants --cmake-args -DCMAKE_BUILD_TYPE=Release -DOV=$OV -DGEN=$GEN -DCMAKE_LIBRARY_PATH=$D/lib/x86_64-linux-gnu -DCMAKE_INCLUDE_PATH=$D/include 2>&1 | grep -E "error|Error|undefined|Finished|Failed" | head -20
ls $WS/install/ov_live_variants/lib/ov_live_variants
