#!/usr/bin/env bash
# Randomized interleaved energy campaign (item 13): within each repeat block,
# scheduler order is shuffled (seed 20261225). Uses scoped sudo -n to
# start/stop schedulers automatically.
# usage: run_interleaved_energy.sh [reps]
set -euo pipefail
reps=${1:-3}
dir=/home/kartikey/Documents/p20/scripts_5600x
res=/home/kartikey/Documents/p20/results_5600x

start_sched() {
  case "$1" in
    eevdf) sudo -n /usr/bin/pkill -x 'scx_.*' 2>/dev/null || true ;;
    p2dq_default) sudo -n /usr/bin/pkill -x 'scx_.*' 2>/dev/null || true
      sudo -n /usr/bin/scx_p2dq --stats 5 > "${res}/inter_p2dq_default.stats" 2>&1 & ;;
    p2dq_deadline) sudo -n /usr/bin/pkill -x 'scx_.*' 2>/dev/null || true
      sudo -n /usr/bin/scx_p2dq --deadline --stats 5 > "${res}/inter_p2dq_deadline.stats" 2>&1 & ;;
    lavd) sudo -n /usr/bin/pkill -x 'scx_.*' 2>/dev/null || true
      sudo -n /usr/bin/scx_lavd --stats 5 > "${res}/inter_lavd.stats" 2>&1 & ;;
    *) echo "unknown config: $1" >&2; exit 2 ;;
  esac
  sleep 3
}

mapfile -t orders < <("$dir/interleaved_plan.py" "$reps" eevdf p2dq_default p2dq_deadline lavd | sed 's/^repeat [0-9]*: //; s/ -> / /g')
for rep in $(seq 1 "$reps"); do
  order=${orders[$((rep-1))]}
  echo "=== repeat $rep order: $order ==="
  for cfg in $order; do
    start_sched "$cfg"
    "$dir/wait_gate.sh"
    tag="d5600x_inter_${cfg}_rep${rep}"
    "$dir/run_energy.sh" "${tag}_warmup" >/dev/null 2>&1
    "$dir/run_energy.sh" "${tag}" > "${res}/inter_${cfg}_rep${rep}_console.log" 2>&1
  done
done
python3 "$dir/parse_energy.py"
