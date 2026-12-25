#!/usr/bin/env bash
# glmark2 jellyfish under 12 CPU hogs with per-thread CPU-time sampling.
# usage: run_glmark_diag.sh <label>
set -euo pipefail
label=$1
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops mode=glmark" > "$out"

stress-ng --cpu 12 --timeout 40s >/dev/null 2>&1 &
hog=$!
: > "${out}.dmon"
sampler_running=1
(
  for _ in $(seq 1 40); do
    if [ -r /sys/class/drm/card1/device/gpu_busy_percent ]; then
      printf 'AMD gpu_busy_percent=%s\n' "$(cat /sys/class/drm/card1/device/gpu_busy_percent)" >> "${out}.dmon"
    fi
    sleep 1
  done
) &
dmon=$!
sleep 5

glmark2 --off-screen -b jellyfish:duration=20 --size 1280x720 \
  --results-file "${out}.glmark.csv" >> "$out" 2>&1 &
gpid=$!

# Sample per-thread CPU time (utime+stime ticks, 10 ms/tick on HZ=1000).
: > "${out}.threads"
for _ in $(seq 1 200); do
  [ -d "/proc/$gpid/task" ] || break
  if [ -d "/proc/$gpid/task" ]; then
    for tid in /proc/$gpid/task/*; do
      t=$(basename "$tid")
      if line=$(cat "$tid/stat" 2>/dev/null); then
        rest=${line##*) }
        read -r -a fields <<< "$rest"
        printf '%.2f %s %s %s\n' "$(date +%s.%N)" "$t" "${fields[11]}" "${fields[12]}" >> "${out}.threads"
      fi
    done
  fi
  sleep 0.2
done || true
wait "$gpid" || true
wait "$hog" || true
wait "$dmon" || true

grep -q . "${out}.glmark.csv" || { echo "ERROR: no glmark results in $out"; exit 1; }
python3 /home/kartikey/Documents/p20/scripts_5600x/parse_cosmos.py "$label" glmark
