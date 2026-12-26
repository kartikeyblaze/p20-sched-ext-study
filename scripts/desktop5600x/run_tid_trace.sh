#!/usr/bin/env bash
# TID-filtered bpftrace wakeup-to-run capture plus per-TID /proc/<tid>/schedstat
# run_delay sampling during one schbench foreground run.
# usage: run_tid_trace.sh <label> <eevdf|bpfland|lavd> <hogs>
set -euo pipefail
label=$1
sched=$2
hogs=$3
dir=/home/kartikey/Documents/p20/scripts_5600x
res=/home/kartikey/Documents/p20/results_5600x
bt=/tmp/opencode/tid_${label}.bt

spid=""
if [ "$sched" != eevdf ]; then
  sudo -n "/usr/bin/scx_${sched}" --stats 5 > "${res}/tid_${label}.stats" 2>&1 &
  spid=$!
  sleep 3
fi
"$dir/wait_gate.sh"

stress-ng --cpu "$hogs" --timeout 40s >/dev/null 2>&1 &
hog=$!
sleep 5
schbench -m 1 -t 2 -r 30 > "${res}/tid_${label}_schbench.txt" 2>&1 &
gpid=$!

# Wait for all schbench threads to appear and order them by starttime.
for _ in $(seq 1 100); do
  n=$(find "/proc/$gpid/task" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)
  [ "$n" -ge 4 ] && break
  sleep 0.02
done
tids=()
while read -r tid starttime; do
  tids+=("$tid")
done < <(for t in /proc/$gpid/task/*; do
  [ -d "$t" ] || continue
  tid=$(basename "$t")
  st=$(awk '{print $22}' "$t/stat" 2>/dev/null || echo 0)
  printf '%s %s\n' "$tid" "$st"
done | sort -k2 -n)

printf '%s\n' "# TIDs ordered by starttime (main, message, worker1, worker2):" > "${res}/tid_${label}.tids"
i=0
for t in "${tids[@]}"; do
  printf 'role=T%d tid=%s\n' "$i" "$t" >> "${res}/tid_${label}.tids"
  i=$((i+1))
done
cat "${res}/tid_${label}.tids"

# Generate TID-filtered bpftrace program.
filter=$(printf 'args->pid == %s || ' "${tids[@]}")
filter=${filter% \|\| }
cat > "$bt" <<EOF
BEGIN { printf("TID-filtered schbench wakeup-to-run (us)\\n"); }
tracepoint:sched:sched_wakeup
/$filter/
{ @wake[args->pid] = nsecs; }
tracepoint:sched:sched_switch
/@wake[args->next_pid]/
{
  \$us = ((uint64)(nsecs - @wake[args->next_pid])) / 1000;
  @lat_us[args->next_pid] = hist(\$us);
  @count[args->next_pid]++;
  delete(@wake[args->next_pid]);
}
interval:s:32 { exit(); }
EOF
sudo -n /usr/bin/bpftrace "$bt" > "${res}/bpftrace_tid_${label}.txt" 2>&1 &
bpid=$!

# Sample per-TID run_delay (3rd schedstat field, ns) every 0.2 s.
: > "${res}/tid_${label}.rundelay"
for _ in $(seq 1 150); do
  [ -d "/proc/$gpid/task" ] || break
  ts=$(date +%s.%N)
  for t in "${tids[@]}"; do
    if [ -r "/proc/$t/schedstat" ]; then
      read -r cpu_ns run_delay_ns pcount < "/proc/$t/schedstat" || true
      printf '%s %s %s %s\n' "$ts" "$t" "${cpu_ns:-0}" "${run_delay_ns:-0}" >> "${res}/tid_${label}.rundelay"
    fi
  done
  sleep 0.2
done || true

wait "$gpid" || true
wait "$hog" || true
wait "$bpid" || true
if [ -n "$spid" ]; then
  sudo -n /usr/bin/pkill -x "scx_${sched}" || true
  wait "$spid" || true
fi
echo "===== $label ($sched, $hogs hogs) ====="
tail -6 "${res}/tid_${label}_schbench.txt"
