# Shared environment. Everything lives in ~/odom_ws; nothing needs sudo.
export WS=${WS:-$HOME/odom_ws}
source /opt/ros/humble/setup.bash
source $WS/install/setup.bash
export LD_LIBRARY_PATH=$WS/deps/usr/lib:$WS/deps/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
export ROS_LOCALHOST_ONLY=1
