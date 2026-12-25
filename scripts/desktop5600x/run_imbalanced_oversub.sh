#!/usr/bin/env bash
# Oversubscribed imbalanced workload: 24 single-CPU stress-ng tasks
# (8x30 s matrixprod, 8x15 s prime, 8x8 s fft) on 12 CPUs, with per-PID
# /proc/<pid>/schedstat CPU-time sampling and perf counters.
# usage: run_imbalanced_oversub.sh <label>
set -euo pipefail
label=$1
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops oversub=24" > "$out"

perf stat -a -e context-switches,cpu-migrations,cache-misses \
  -o "${out}.perf" sleep 30 >/dev/null 2>&1 &
perfpid=$!

pids=()
for i in $(seq 1 8); do
  stress-ng --cpu 1 --cpu-method matrixprod --timeout 30s --metrics-brief > "${out}.hog${i}" 2>&1 &
  pids+=("$!")
done
for i in $(seq 9 16); do
  stress-ng --cpu 1 --cpu-method prime --timeout 15s --metrics-brief > "${out}.hog${i}" 2>&1 &
  pids+=("$!")
done
for i in $(seq 17 24); do
  stress-ng --cpu 1 --cpu-method fft --timeout 8s --metrics-brief > "${out}.hog${i}" 2>&1 &
  pids+=("$!")
done

sleep 0.5
workers=()
for pid in "${pids[@]}"; do
  workers+=("$pid")
  for child in $(pgrep -P "$pid" || true); do workers+=("$child"); done
done

: > "${out}.schedstat"
for _ in $(seq 1 30); do
  for pid in "${workers[@]}"; do
    if [ -r "/proc/$pid/schedstat" ] && read -r u s _ < "/proc/$pid/schedstat" 2>/dev/null; then
      printf '%s %s %s\n' "$pid" "$u" "$s" >> "${out}.schedstat"
    fi
  done
  sleep 1
done

wait "$perfpid" || true
for pid in "${pids[@]}"; do wait "$pid" || true; done
echo "===== $label ====="
head -n 1 "$out"
grep -E 'context-switches|cpu-migrations|cache-misses' "${out}.perf" | tail -4
