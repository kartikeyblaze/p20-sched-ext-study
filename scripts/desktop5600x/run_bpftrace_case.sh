#!/usr/bin/env bash
# One overlapping bpftrace microsecond wakeup-to-run capture + schbench run.
# usage: run_bpftrace_case.sh <label> <eevdf|bpfland|lavd> <hogs>
set -euo pipefail
label=$1
sched=$2
hogs=$3
dir=/home/kartikey/Documents/p20/scripts_5600x
res=/home/kartikey/Documents/p20/results_5600x

spid=""
if [ "$sched" != eevdf ]; then
  sudo -n "/usr/bin/scx_${sched}" --stats 5 > "${res}/bpf_${label}.stats" 2>&1 &
  spid=$!
  sleep 3
fi
"$dir/wait_gate.sh"
sudo -n /usr/bin/bpftrace "$dir/../tools/bpftrace_wakeup.bt" 45 > "${res}/bpftrace_${label}.txt" 2>&1 &
bpid=$!
sleep 1
"$dir/run_sweep.sh" "d5600x_bpf_${label}_sweep_h${hogs}_r1" "$hogs" 1 > "${res}/bpf_${label}_console.log" 2>&1
wait "$bpid" || true
if [ -n "$spid" ]; then
  sudo -n /usr/bin/pkill -x "scx_${sched}" || true
  wait "$spid" || true
fi
echo "===== $label ($sched, $hogs hogs) ====="
grep -E 'wake_p99_us|99.0th:' "${res}/sweep_summary.csv" | tail -1 || true
tail -5 "${res}/bpftrace_${label}.txt"
