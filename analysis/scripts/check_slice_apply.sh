#!/usr/bin/env bash
# Verify that a 100 us custom slice is applied to every schbench TID by reading
# se.slice from /proc/<tid>/sched (item 10).
set -euo pipefail
slice=${1:-100}
res=/home/kartikey/Documents/p20/results_5600x
out=${res}/slice_verify_${slice}us.txt

stress-ng --cpu 12 --timeout 25s >/dev/null 2>&1 &
hog=$!
sleep 5
schbench -m 1 -t 2 -r 12 > "${res}/slice_verify_${slice}us_schbench.txt" 2>&1 &
gpid=$!
for _ in $(seq 1 100); do
  n=$(find "/proc/$gpid/task" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)
  [ "$n" -ge 4 ] && break
  sleep 0.02
done
for tid in /proc/$gpid/task/*; do
  /home/kartikey/Documents/p20/tools/set_slice "$(basename "$tid")" "$slice" || true
done
sleep 5
{
  echo "# $(date -Is) requested_slice_us=$slice"
  for tid in /proc/$gpid/task/*; do
    [ -d "$tid" ] || continue
    t=$(basename "$tid")
    sl=$(grep '^se.slice' "$tid/sched" 2>/dev/null | awk '{print $3}')
    printf 'tid=%s se_slice_ns=%s\n' "$t" "${sl:-NA}"
  done
} > "$out"
wait "$gpid" || true
wait "$hog" || true
cat "$out"
