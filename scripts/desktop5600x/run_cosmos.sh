#!/usr/bin/env bash
set -euo pipefail
label=$1
mode=$2
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops mode=$mode" > "$out"
stress-ng --cpu 12 --timeout 40s >/dev/null 2>&1 &
hog=$!
nvidia-smi dmon -d 1 -s u -o DT -c 36 > "${out}.dmon" 2>&1 &
dmon=$!
sleep 5
if [ "$mode" = cuda ]; then
  /home/kartikey/Documents/p20/tools/cosmos_gpu 4500 > "${out}.frames" 2> "${out}.cuda.err"
else
  glmark2 --off-screen -b jellyfish:duration=20 --size 1280x720 \
    --results-file "${out}.glmark.csv" >> "$out" 2>&1
fi
wait "$hog"
wait "$dmon" || true
grep -q . "${out}.dmon" || { echo "ERROR: no dmon data in $out"; exit 1; }
if [[ "$label" != *warmup* ]]; then python3 /home/kartikey/Documents/p20/scripts_5600x/parse_cosmos.py "$label" "$mode"; fi
