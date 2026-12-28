#!/usr/bin/env bash
# One-time setup in ~/odom_ws on Ubuntu 22.04 with ROS 2 Humble. No sudo needed. Finished steps are skipped.
# Assumes Eigen, OpenCV and Boost development packages are installed (they come with ros-humble-desktop + ros-dev-tools).
set -e; HERE=$(cd "$(dirname "$0")" && pwd); export WS=${WS:-$HOME/odom_ws}; D=$WS/deps/usr
mkdir -p $WS/{src,debs,deps,data,log}; cd $WS

# 1. OpenVINS at the tested commit
if [ ! -d src/open_vins ]; then git clone -q https://github.com/rpng/open_vins.git src/open_vins; git -C src/open_vins checkout -q 69488123ed9362dd44b6f28e7f4680abbff1442b; fi

# 2. Ceres and pip, unpacked locally instead of installed
if [ ! -f $D/lib/cmake/Ceres/CeresConfig.cmake ]; then
  ( cd debs; apt-get download $(apt-get install --no-install-recommends --print-uris -y libceres-dev python3-pip | grep -oE "[a-z0-9.+-]+_[^ ']*\.deb " | sed 's/_.*//' | sort -u); for d in *.deb; do dpkg -x $d ../deps; done )
  # glog's CMake file and some links point at the system copy of libunwind: use the local one
  grep -rlE "/usr/lib/x86_64-linux-gnu/libunwind" deps --include=*.cmake | xargs -r sed -i "s#/usr/lib/x86_64-linux-gnu/libunwind#$D/lib/x86_64-linux-gnu/libunwind#g"
  for l in $(find deps -xtype l -name 'libunwind*.so'); do f=/usr/lib/x86_64-linux-gnu/$(basename $(readlink $l)); [ -e $f ] && ln -sfn $f $l; done
fi
[ -d py/evo ] || PYTHONPATH=$D/lib/python3/dist-packages python3 -m pip install -q --target $WS/py evo==1.38.0
touch py/COLCON_IGNORE deps/COLCON_IGNORE

# 3. Dataset: only V1_01_easy.bag (1.5 GB) out of ETH's 6 GB archive, then ROS 1 -> ROS 2
[ -f data/V1_01_easy.bag ] || { python3 $HERE/get_dataset.py data; rm -r data/parts; }
if [ ! -d data/V1_01_easy ]; then
  PYTHONPATH=$WS/py python3 py/bin/rosbags-convert --src data/V1_01_easy.bag --dst data/V1_01_easy --include-topic /cam0/image_raw /cam1/image_raw /imu0
  # the converter writes newer metadata than Humble can read
  sed -i -E "s/^( *)offered_qos_profiles: \[\]/\1offered_qos_profiles: ''/; s/^( *)version: [0-9]+/\1version: 5/; /type_description_hash/d; /RIHS01_/d; /^ *ros_distro/d; /^ *custom_data/d" data/V1_01_easy/metadata.yaml
fi

# 4. Build. Single files need up to 2.7 GB of memory, so keep the job count low (3 jobs for 12 GB).
source /opt/ros/humble/setup.bash
export CMAKE_PREFIX_PATH=$D:$CMAKE_PREFIX_PATH LIBRARY_PATH=$D/lib/x86_64-linux-gnu CPATH=$D/include:$D/include/suitesparse MAKEFLAGS=-j3
export LD_LIBRARY_PATH=$D/lib:$D/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
colcon build --base-paths src --packages-select ov_core ov_init ov_msckf --cmake-args -DCMAKE_BUILD_TYPE=Release -DCMAKE_LIBRARY_PATH=$D/lib/x86_64-linux-gnu -DCMAKE_INCLUDE_PATH=$D/include
bash $HERE/build_runner.sh
