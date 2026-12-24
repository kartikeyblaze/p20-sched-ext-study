#!/usr/bin/env bash
set -euo pipefail
label=$1
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops" > "$out"
sysbench cpu --threads=12 --cpu-max-prime=20000 --time=20 run >> "$out" 2>&1
perf stat -a -e context-switches,cpu-migrations -o "${out}.perf" sleep 20 >/dev/null 2>&1 &
perfpid=$!
for i in $(seq 1 12); do
  stress-ng --cpu 1 --timeout 20s --metrics-brief > "${out}.hog${i}" 2>&1 &
done
wait "$perfpid" || true
wait
grep -q "events per second" "$out" || { echo "ERROR: no sysbench results in $out"; exit 1; }
if [[ "$label" != *warmup* ]]; then python3 /home/kartikey/Documents/p20/scripts_5600x/parse_rusty.py "$label"; fi
