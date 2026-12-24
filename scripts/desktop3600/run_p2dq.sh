#!/usr/bin/env bash
set -euo pipefail
label=$1
dur=${DUR:-30}
out=~/p20/results/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops" > "$out"
fio --name=randread --rw=randread --bs=4k --ioengine=libaio --direct=1 \
  --numjobs=4 --size=256M --runtime=$((dur + 5)) --time_based \
  --filename=/tmp/p2dq_fiofile --output="${out}.fio" >/dev/null 2>&1 &
timeout $((dur + 5))s bash -c 'while true; do make -s -C ~/p20/tools/p2dq_src -j12 all >/dev/null 2>&1; make -s -C ~/p20/tools/p2dq_src clean >/dev/null 2>&1; done' &
perf stat -a -e context-switches,cpu-migrations,cache-misses \
  -o "${out}.perf" sleep "$dur" >/dev/null 2>&1 &
sleep 5
schbench -m 1 -t 2 -r "$dur" >> "$out" 2>&1
wait
grep -q "Wakeup Latencies" "$out" || { echo "ERROR: no schbench results in $out"; exit 1; }
if [[ "$label" != *warmup* ]]; then python3 ~/p20/scripts/parse_p2dq.py "$label"; fi
