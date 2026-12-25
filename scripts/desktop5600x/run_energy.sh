#!/usr/bin/env bash
# Mixed compile+fio+schbench workload with RAPL energy counters.
# usage: run_energy.sh <label>
set -euo pipefail
label=$1
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops" > "$out"

fio --name=randread --rw=randread --bs=4k --ioengine=libaio --direct=1 \
  --numjobs=4 --size=256M --runtime=35 --time_based \
  --filename=/home/kartikey/Documents/p20/results_5600x/p2dq_energyfile \
  --output-format=json --output="${out}.fio.json" >/dev/null 2>&1 &
timeout 35s bash -c 'while true; do make -s -C /home/kartikey/Documents/p20/tools/p2dq_src -j12 all >/dev/null 2>&1; make -s -C /home/kartikey/Documents/p20/tools/p2dq_src clean >/dev/null 2>&1; done' &
perf stat -a -e power/energy-pkg/ \
  -o "${out}.perf" sleep 30 >/dev/null 2>&1 &
sleep 5
schbench -m 1 -t 2 -r 30 >> "$out" 2>&1
wait

grep -q "Wakeup Latencies" "$out" || { echo "ERROR: no schbench results in $out"; exit 1; }
echo
echo "===== $label ====="
head -n 1 "$out"
grep -E 'Joules|seconds time elapsed' "${out}.perf"
