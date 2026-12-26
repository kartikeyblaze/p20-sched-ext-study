#!/usr/bin/env bash
# NPB BT.A with per-rank CPU placement sampling.
# usage: run_npb_placement.sh <label> <ranks> <default|bind-to-core>
set -euo pipefail
label=$1
ranks=$2
mode=$3
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops ranks=$ranks mode=$mode" > "$out"

bind=()
if [ "$mode" = bind-to-core ]; then bind=(--bind-to core); fi
mpiexec --use-hwthread-cpus --display-map "${bind[@]}" -np "$ranks" \
  "/home/kartikey/Documents/p20/Desktop project folder/tools/NPB3.3.1/NPB3.3-MPI/bin/bt.A.$ranks" \
  >> "$out" 2>&1 &
mpid=$!
: > "${out}.placement"
while kill -0 "$mpid" 2>/dev/null; do
  ps -eo pid,psr,args | grep -E '[b]t\.A\.' >> "${out}.placement" || true
  sleep 0.2
done
wait "$mpid"
grep -q 'Verification' "$out" || { echo "ERROR: no NPB results in $out"; exit 1; }
echo "===== $label ====="
grep -E 'Data for this job|Mop/s total|Verification    ' "$out" | tail -8
