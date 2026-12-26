#!/usr/bin/env bash
# Count sched_migrate_task events for the benchmark's own PIDs/TIDs.
# usage: run_migrate_trace.sh <label> <eevdf|rusty>
set -euo pipefail
label=$1
sched=$2
dir=/home/kartikey/Documents/p20/scripts_5600x
res=/home/kartikey/Documents/p20/results_5600x
bt=/tmp/opencode/mig_${label}.bt

spid=""
if [ "$sched" != eevdf ]; then
  sudo -n "/usr/bin/scx_${sched}" --stats 5 > "${res}/mig_${label}.stats" 2>&1 &
  spid=$!
  sleep 3
fi
"$dir/wait_gate.sh"

# 12 CPU hogs plus foreground schbench; collect all their TIDs.
stress-ng --cpu 12 --timeout 30s --metrics-brief > "${res}/mig_${label}.stress" 2>&1 &
hog=$!
sleep 1
schbench -m 1 -t 2 -r 20 > "${res}/mig_${label}_schbench.txt" 2>&1 &
gpid=$!
perf stat -a -e cpu-migrations -o "${res}/mig_${label}.perf" sleep 30 >/dev/null 2>&1 &
ppid=$!

sleep 4
mapfile -t tids < <(pgrep -x 'stress-ng-cpu|schbench|stress-ng' || true)
filter=$(printf 'args->pid == %s || ' "${tids[@]}")
filter=${filter% \|\| }
cat > "$bt" <<EOF
BEGIN { printf("PID-filtered sched_migrate_task, %d TIDs\\n", ${#tids[@]}); }
tracepoint:sched:sched_migrate_task
/$filter/
{ @mig[args->pid]++; @total++; }
interval:s:28 { exit(); }
EOF
sudo -n /usr/bin/bpftrace "$bt" > "${res}/bpftrace_mig_${label}.txt" 2>&1 &
bpid=$!
wait "$gpid" || true
wait "$hog" || true
wait "$ppid" || true
wait "$bpid" || true
if [ -n "$spid" ]; then
  sudo -n /usr/bin/pkill -x "scx_${sched}" || true
  wait "$spid" || true
fi
echo "===== $label ($sched) ====="
grep -E '@total|PID-filtered' "${res}/bpftrace_mig_${label}.txt" | tail -3
grep 'cpu-migrations' "${res}/mig_${label}.perf" | tail -1
