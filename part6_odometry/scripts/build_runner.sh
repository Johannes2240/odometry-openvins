#!/usr/bin/env bash
HERE=$(cd "$(dirname "$0")" && pwd); source $HERE/env.sh; D=$WS/deps/usr
export CMAKE_PREFIX_PATH=$D:$CMAKE_PREFIX_PATH LIBRARY_PATH=$D/lib/x86_64-linux-gnu CPATH=$D/include:$D/include/suitesparse
cd $WS; ln -sfn "$HERE/../serial_runner" src/ov_serial_runner
colcon build --base-paths src --packages-select ov_serial_runner --cmake-args -DCMAKE_BUILD_TYPE=Release -DCMAKE_LIBRARY_PATH=$D/lib/x86_64-linux-gnu -DCMAKE_INCLUDE_PATH=$D/include 2>&1 | grep -E "error|Error|undefined|Finished|Failed" | head -20
