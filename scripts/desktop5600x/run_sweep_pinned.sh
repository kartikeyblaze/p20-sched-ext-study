#!/usr/bin/env bash
# Like run_sweep.sh, but pins the schbench foreground to P-cores (default 0-7).
# usage: run_sweep_pinned.sh <label> <hogs> <repeat>
set -euo pipefail
label=$1
hogs=$2
repeat=$3
pincpus=${PIN_CPUS:-0-7}
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops hogs=$hogs repeat=$repeat pin=$pincpus" > "$out"
scxpid=""
if [ "$state" = enabled ] && [ -n "$ops" ] && [ "$ops" != none ]; then
  scxpid=$(pgrep -x "scx_${ops%%_*}" | head -1 || true)
fi
if [ -n "$scxpid" ]; then
  read -r scx_u0 scx_s0 < <(cut -d' ' -f14,15 "/proc/$scxpid/stat")
else
  scx_u0=0; scx_s0=0
fi
start=$(date +%s)
if [ "$hogs" -gt 0 ]; then
  stress-ng --cpu "$hogs" --timeout 40s --metrics-brief > "${out}.stress" 2>&1 &
  hog=$!
else
  hog=""
fi
sleep 5
taskset -c "$pincpus" schbench -m 1 -t 2 -r 30 >> "$out" 2>&1
if [ -n "$hog" ]; then wait "$hog"; fi
end=$(date +%s)
if [ -n "$scxpid" ] && [ -r "/proc/$scxpid/stat" ]; then
  read -r scx_u1 scx_s1 < <(cut -d' ' -f14,15 "/proc/$scxpid/stat")
else
  scx_u1=$scx_u0; scx_s1=$scx_s0
fi
echo "# elapsed_s=$((end-start)) scx_utime_ticks=$((scx_u1-scx_u0)) scx_stime_ticks=$((scx_s1-scx_s0))" >> "$out"
grep -q "Wakeup Latencies" "$out" || { echo "ERROR: no schbench results in $out"; exit 1; }
echo
echo "===== $label ====="
head -n 1 "$out"
tail -n 19 "$out"
