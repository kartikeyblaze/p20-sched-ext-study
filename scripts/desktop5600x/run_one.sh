#!/usr/bin/env bash
# usage: run_one.sh <label>     e.g. run_one.sh laptop_eevdf_loaded_r1
set -euo pipefail
label=$1
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$(cat /sys/kernel/sched_ext/state) ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)" > "$out"
stress-ng --cpu 12 --timeout 40s >/dev/null 2>&1 &
hog=$!
sleep 5
schbench -m 1 -t 2 -r 30 >> "$out" 2>&1
wait "$hog"
grep -q "Wakeup Latencies" "$out" || { echo "ERROR: no schbench results in $out"; exit 1; }
echo
echo "===== $label ====="
head -n 1 "$out"
tail -n 19 "$out"
