#!/usr/bin/env bash
# One schbench run with 12 hogs at nice -n 19 or SCHED_IDLE.
# usage: run_nice_one.sh <label> <nice19|schedidle> <hogs> <repeat>
set -euo pipefail
label=$1
mode=$2
hogs=$3
repeat=$4
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops hogs=$hogs repeat=$repeat hog_mode=$mode" > "$out"

if [ "$hogs" -gt 0 ]; then
  if [ "$mode" = nice19 ]; then
    nice -n 19 stress-ng --cpu "$hogs" --timeout 40s --metrics-brief > "${out}.stress" 2>&1 &
  elif [ "$mode" = schedidle ]; then
    chrt -i 0 stress-ng --cpu "$hogs" --timeout 40s --metrics-brief > "${out}.stress" 2>&1 &
  else
    echo "unknown mode: $mode" >&2; exit 2
  fi
  hog=$!
else
  hog=""
fi
sleep 5
schbench -m 1 -t 2 -r 30 >> "$out" 2>&1 || true
if [ -n "$hog" ]; then wait "$hog" || true; fi
grep -q "Wakeup Latencies" "$out" || { echo "ERROR: no schbench results in $out"; exit 1; }
echo
echo "===== $label ====="
head -n 1 "$out"
tail -n 12 "$out"
