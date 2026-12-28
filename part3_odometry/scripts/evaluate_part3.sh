#!/usr/bin/env bash
H=$(cd "$(dirname "$0")" && pwd); export PYTHONPATH=~/odom_ws/py; python3 -W ignore $H/evaluate_part3.py ~/odom_ws $H/../results
