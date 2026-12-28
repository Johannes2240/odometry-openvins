#!/usr/bin/env bash
# usage: sweep_serial.sh accuracy|timing|count
# accuracy: 6 values x 7 start times (0 to 3 s in 0.5 s steps, all before take-off) = 42 runs, up to 10 at once.
#           Starting later than about 3.5 s leaves too little standstill for OpenVINS to initialise.
# timing:   4 interleaved rounds over the first 50 s, one run at a time, so a slow spell hits every value.
# count:    logs how many points are really tracked per camera.
# Finished runs are kept, so the script can be stopped and resumed.
cd "$(dirname "$0")"; source env.sh; VALUES="20 50 100 200 300 400"
if [ "$1" = accuracy ]; then
  i=0; for s in 0.0 0.5 1.0 1.5 2.0 2.5 3.0; do for n in $VALUES; do i=$((i+1)); t=s${s/./}
    grep -aq SERIAL $WS/runs_serial/n${n}_$t/node.log 2>/dev/null || echo "$n $t $s $((40+i))"; done; done | xargs -P 10 -L 1 bash run_serial.sh
elif [ "$1" = timing ]; then
  for k in 1 2 3 4; do for n in $VALUES; do STOP=50.0 bash run_serial.sh $n time$k 0.0 39; done; done
else
  i=0; for n in $VALUES; do i=$((i+1)); COUNT=1 bash run_serial.sh $n count 0.0 $((40+i)) & done; wait
fi
