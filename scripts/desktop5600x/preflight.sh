#!/usr/bin/env bash
# Standard preflight before every P20 batch on the Ryzen 5 5600X machine.
# Set EXPECT_OPS to the expected ops prefix (or "disabled" for EEVDF baseline).
set -u
echo "=== $(date -Is) ==="
printf 'kernel: %s\n' "$(uname -r)"
printf 'sched_ext/state: %s\n' "$(cat /sys/kernel/sched_ext/state)"
printf 'sched_ext/root/ops: %s\n' "$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)"
printf 'governors: '; cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort | uniq -c | tr '\n' ' '; echo
printf 'perf_event_paranoid: %s\n' "$(cat /proc/sys/kernel/perf_event_paranoid)"
printf 'uptime: '; uptime
printf 'scx processes: '; pgrep -a '^scx_' | tr '\n' ';' || true; echo
printf 'bench processes: '; pgrep -a 'schbench|stress-ng|sysbench|fio|runqlat|perf stat|glmark2|mpiexec' | tr '\n' ';' || true; echo
printf 'GUI: '; pgrep -x Hyprland >/dev/null && echo running || echo NOT_RUNNING
if [ -n "${EXPECT_OPS:-}" ]; then
  state=$(cat /sys/kernel/sched_ext/state)
  ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
  if [ "$EXPECT_OPS" = disabled ]; then
    [ "$state" = disabled ] || echo "WARNING: expected sched_ext=disabled"
  else
    [ "$state" = enabled ] || echo "WARNING: expected sched_ext=enabled"
    [[ "$ops" == "${EXPECT_OPS}"* ]] || echo "WARNING: expected ops prefix ${EXPECT_OPS}, got ${ops}"
  fi
  echo "expected ops check: $EXPECT_OPS"
fi
