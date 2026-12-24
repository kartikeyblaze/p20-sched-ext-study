#!/usr/bin/env bash
# One schbench run with a requested EEVDF slice for foreground threads.
# usage: run_slice.sh <label> <slice_us> <hogs> <repeat>
set -euo pipefail
label=$1
slice_us=$2
hogs=$3
repeat=$4
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops hogs=$hogs repeat=$repeat slice_us=$slice_us" > "$out"

if [ "$hogs" -gt 0 ]; then
  stress-ng --cpu "$hogs" --timeout 40s --metrics-brief > "${out}.stress" 2>&1 &
  hog=$!
else
  hog=""
fi
sleep 5

schbench -m 1 -t 2 -r 30 >> "$out" 2>&1 &
spid=$!
# Wait briefly for schbench worker threads to appear, then request the slice.
for _ in $(seq 1 50); do
  nthreads=$(find "/proc/$spid/task" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)
  if [ "$nthreads" -ge 3 ]; then
    break
  fi
  sleep 0.02
done
for tid in /proc/$spid/task/*; do
  [ -d "$tid" ] || continue
  /home/kartikey/Documents/p20/tools/set_slice "$(basename "$tid")" "$slice_us" || true
done
wait "$spid" || true
if [ -n "$hog" ]; then wait "$hog"; fi

grep -q "Wakeup Latencies" "$out" || { echo "ERROR: no schbench results in $out"; exit 1; }
echo
echo "===== $label ====="
head -n 1 "$out"
tail -n 19 "$out"
