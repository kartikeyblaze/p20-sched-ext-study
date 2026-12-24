#!/usr/bin/env bash
set -euo pipefail
label=$1
hogs=${2:-0}
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops hogs=$hogs" > "$out"
if [ "$hogs" -gt 0 ]; then
  stress-ng --cpu "$hogs" --timeout 40s >/dev/null 2>&1 &
  hog=$!
  sleep 5
fi
perf bench sched pipe -l 1000000 >> "$out" 2>&1
if [ "$hogs" -gt 0 ]; then wait "$hog"; fi
grep -q "usecs/op" "$out" || { echo "ERROR: no perf bench results in $out"; exit 1; }
if [[ "$label" != *warmup* ]]; then python3 /home/kartikey/Documents/p20/scripts_5600x/parse_perfbench.py "$label"; fi
