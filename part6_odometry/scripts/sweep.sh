#!/usr/bin/env bash
# usage: sweep.sh accuracy|timing
# accuracy: 3 rounds at real-time rate; each round runs all 5 values side by side on separate
#           ROS domains, so every value sees the same CPU load in every round.
# timing:   one run at a time (2x playback), so nothing else competes for the CPU.
cd "$(dirname "$0")"; VALUES="50 100 200 300 400"
if [ "$1" = accuracy ]; then
  for r in r1 r2 r3; do d=40; for n in $VALUES; do d=$((d+1)); bash run_one.sh $n $r $d 1.0 & done; wait; done
else
  for n in $VALUES; do bash run_one.sh $n time 50 2.0; done
fi
