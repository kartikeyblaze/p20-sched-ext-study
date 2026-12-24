#!/usr/bin/env bash
# glmark2 jellyfish under 12 CPU hogs, with AMD gpu_busy_percent sampling.
# usage: run_glmark5600x.sh <label>
set -euo pipefail
label=$1
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops mode=glmark" > "$out"
stress-ng --cpu 12 --timeout 40s >/dev/null 2>&1 &
hog=$!
gpu_busy=/sys/class/drm/card1/device/gpu_busy_percent
: > "${out}.dmon"
sampler_running=1
(
  for _ in $(seq 1 36); do
    if [ -r "$gpu_busy" ]; then
      printf 'AMD gpu_busy_percent=%s\n' "$(cat "$gpu_busy")" >> "${out}.dmon"
    fi
    sleep 1
  done
) &
dmon=$!
sleep 5
glmark2 --off-screen -b jellyfish:duration=20 --size 1280x720 \
  --results-file "${out}.glmark.csv" >> "$out" 2>&1
wait "$hog"
wait "$dmon" || true
grep -q . "${out}.glmark.csv" || { echo "ERROR: no glmark results in $out"; exit 1; }
if [[ "$label" != *warmup* ]]; then
  python3 /home/kartikey/Documents/p20/scripts_5600x/parse_cosmos.py "$label" glmark
fi
