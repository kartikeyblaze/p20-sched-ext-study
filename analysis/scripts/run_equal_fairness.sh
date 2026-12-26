#!/usr/bin/env bash
# Equal-duration oversubscribed fairness workload: 24 identical single-CPU
# stress-ng matrixprod tasks (15 s) on 12 CPUs -> fair share 0.5 CPU/task.
# usage: run_equal_fairness.sh <label>
set -euo pipefail
label=$1
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops tasks=24 dur=15 fair_share=0.5" > "$out"

perf stat -a -e context-switches,cpu-migrations,cache-misses \
  -o "${out}.perf" sleep 15 >/dev/null 2>&1 &
perfpid=$!
pids=()
for i in $(seq 1 24); do
  stress-ng --cpu 1 --cpu-method matrixprod --timeout 15s --metrics-brief > "${out}.hog${i}" 2>&1 &
  pids+=("$!")
done
sleep 0.3
workers=()
for pid in "${pids[@]}"; do
  workers+=("$pid")
  for child in $(pgrep -P "$pid" || true); do workers+=("$child"); done
done
: > "${out}.schedstat"
for _ in $(seq 1 15); do
  for pid in "${workers[@]}"; do
    if [ -r "/proc/$pid/schedstat" ]; then
      read -r cpu_ns run_delay_ns pcount < "/proc/$pid/schedstat" || continue
      printf '%s %s %s\n' "$pid" "$cpu_ns" "$run_delay_ns" >> "${out}.schedstat"
    fi
  done
  sleep 1
done
wait "$perfpid" || true
for pid in "${pids[@]}"; do wait "$pid" || true; done
echo "===== $label ====="
head -n 1 "$out"
grep -E 'cpu-migrations|cache-misses' "${out}.perf" | tail -2
