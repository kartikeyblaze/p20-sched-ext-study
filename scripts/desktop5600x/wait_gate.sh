#!/usr/bin/env bash
# Wait for the P20 load gate: 1-minute load average <= threshold, no bench procs.
# usage: [GATE=0.4] [MAX_WAIT_S=900] wait_gate.sh
set -euo pipefail
gate=${GATE:-0.4}
max_wait=${MAX_WAIT_S:-900}
start=$(date +%s)
while true; do
  now=$(date +%s)
  load1=$(awk '{print $1}' /proc/loadavg)
  # Match process names only, so this script's own command line never self-matches.
  busy=$(pgrep -x 'schbench|stress-ng|stress-ng-cpu|sysbench|fio|runqlat|glmark2|mpiexec|perf' || true)
  printf '%s 1min=%s gate=%s busy=%s\n' "$(date -Is)" "$load1" "$gate" "${busy:+yes}"
  if awk -v l="$load1" -v g="$gate" 'BEGIN{exit !(l <= g)}' && [ -z "$busy" ]; then
    echo "gate clean"
    exit 0
  fi
  if [ $((now - start)) -ge "$max_wait" ]; then
    echo "WARNING: gate not reached within ${max_wait}s" >&2
    exit 1
  fi
  sleep 20
done
