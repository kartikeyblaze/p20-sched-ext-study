#!/usr/bin/env bash
# Imbalanced rusty workload: 12 single-CPU hog groups with different methods.
# usage: run_imbalanced_rusty.sh <label>
set -euo pipefail
label=$1
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops" > "$out"

perf stat -a -e context-switches,cpu-migrations,cache-misses \
  -o "${out}.perf" sleep 30 >/dev/null 2>&1 &
perfpid=$!

methods=(matrixprod matrixprod matrixprod matrixprod
         prime prime prime prime
         fft fft fft fft)
durations=(30 30 30 30 15 15 15 15 8 8 8 8)
pids=()
for i in "${!methods[@]}"; do
  stress-ng --cpu 1 --cpu-method "${methods[$i]}" --timeout "${durations[$i]}s" \
    --metrics-brief > "${out}.hog$((i+1))" 2>&1 &
  pids+=("$!")
done

sleep 0.5
workers=()
for pid in "${pids[@]}"; do
  workers+=("$pid")
  for child in $(pgrep -P "$pid" || true); do
    workers+=("$child")
  done
done

: > "${out}.schedstat"
for _ in $(seq 1 30); do
  for pid in "${workers[@]}"; do
    if read -r u s _ < "/proc/$pid/schedstat" 2>/dev/null; then
      printf '%s %s %s\n' "$pid" "$u" "$s" >> "${out}.schedstat"
    fi
  done
  sleep 1
done

wait "$perfpid" || true
for pid in "${pids[@]}"; do wait "$pid" || true; done

grep -q . "${out}.perf" || { echo "ERROR: no perf output in $out"; exit 1; }
echo
echo "===== $label ====="
head -n 1 "$out"
grep -E 'events per second|context-switches|cpu-migrations|cache-misses' "${out}.perf" | tail -5
