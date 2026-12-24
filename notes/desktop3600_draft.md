# P20 draft — sched_ext schedulers vs EEVDF (desktop results, preliminary)

## Objective

Compare sched_ext schedulers with the CachyOS EEVDF baseline across tail latency,
throughput and fairness, and derive an interpretable workload-to-scheduler decision
table. The reference paper (Koneru et al., ICCES 2025) concluded that scheduler
performance is highly workload-dependent; this study makes that conclusion
actionable with more schedulers, load levels, two machines and repeated trials.

## Method

- Machine: AMD Ryzen 5 3600, 6 cores / 12 threads, two L3 domains (cores 0-2 and
  3-5). Kernel 7.3.5-2-cachyos, all 12 CPUs on `performance`, GUI session kept
  constant, idle 1-minute load below ~0.2 before each batch.
- Baseline: "EEVDF as shipped in linux-cachyos 7.3.5-2 (CachyOS patch set, Clang
  LTO + AutoFDO + Propeller)". sched_ext disabled.
- Repeats: one discarded warm-up plus 5 measured runs per case; medians and
  min-max ranges reported. perf_event_paranoid=-1 for perf counters (note: it
  reset to 2 after a reboot, invalidating counters in the 60 s runs — their
  throughput values remain usable).
- Workloads: schbench wakeup latency with 0/6/12/24 stress-ng CPU hogs; sysbench
  12-thread batch plus 12 per-core hogs (Jain's index); mixed compile + fio +
  schbench; CUDA kernel loop and glmark2 jellyfish under 12 CPU hogs;
  `perf bench sched pipe -l 1000000` and NPB-MPI BT.A (4 and 9 ranks).
- Schedulers/configs: EEVDF; bpfland default and `-m all`; rusty default and
  `--no-load-balance`; p2dq default and `--deadline`; cosmos `-g` and default.
  New launches included `--stats 5`, saved in `results/*.stats`.

## Results

### Wakeup latency vs background load (schbench, median p99 in us)

| Hogs | EEVDF | bpfland default | bpfland -m all |
|---|---|---|---|
| 0 | 5 | 9 | 9 |
| 6 | 7 | 10 | 10 |
| 12 | 1814 | 1005 | 1005 |
| 24 | 3220 | 1007 | 1007 |

bpfland cuts p99 by 45% at saturation and 69% under overload, but is slightly
worse when the system is not saturated. `-m all` is identical to default here.

### Throughput and fairness

| Case | EEVDF | rusty default | rusty --no-load-balance |
|---|---|---|---|
| sysbench events/s | 4575 | 4578 | 4559 |
| Jain's index | 0.9999 | 0.9998 | 0.9999 |
| migrations / 20 s | 384 | 16031 | 0 |

Rusty's balancer adds ~40x migrations with no throughput or fairness gain.
Extending runs from 20 s to 60 s raised migrations to ~49k with still no gain.

### Controls

- cosmos without `-g` matches cosmos `-g` on CUDA frame p99 (9.53 vs 9.72 ms)
  and glmark FPS (22887 vs 22847). Stats show `gpu_dispatches=0` even during a
  CUDA workload, so GPU-aware mode was inert; the gain over EEVDF (14.11 ms,
  20870 FPS) comes from generic cosmos policy.
- bpfland `-m all` reproduces default p99 at every load level; primary-domain
  selection is not the source of the schbench gain.
- rusty `--no-load-balance` reproduces default throughput; migrations are the
  only difference.

### Direct comparison to the reference paper

| Benchmark | EEVDF | bpfland | rusty | p2dq | cosmos |
|---|---|---|---|---|---|
| perf bench pipe, usecs/op (idle) | 1.72 | 4.07 | 3.94 | 1.58 | 2.90 |
| NPB BT.A 4 ranks, Mop/s | 18139 | 11026 | 11062 | 11069 | 11046 |
| NPB BT.A 9 ranks, Mop/s | 19654 | 19689 | 19616 | 19743 | 19696 |

Two strong boundary conditions: (1) bpfland and rusty are ~2.3x worse than
EEVDF on the paper's ping-pong benchmark even though bpfland wins on schbench;
(2) every default sched_ext configuration is ~40% slower than EEVDF on 4-rank
NPB but matches it at 9 ranks. bpfland `-m all` restores EEVDF-level 4-rank NPB
throughput (18220 Mop/s), so the effect is a default-config placement issue on
the two-CCX topology rather than an inherent overhead.

### Mixed workload (p2dq)

Default p2dq wake p99 was 10160 us vs EEVDF 1630 us; `--deadline` reduced it to
2904 us but still above EEVDF, while RPS rose slightly above baseline (277 vs
269). Longer 60 s runs improved p99 to ~8200 us. Config sensitivity is large.

## Discussion

Negative results are reported as **boundary conditions**, not scheduler defects:
- uniform batch gives rusty nothing to balance (null result, mechanism shown by
  migrations);
- p2dq's default policy penalises a low-rate interactive task among batch and
  I/O work; `--deadline` partially recovers it;
- the paper's ping-pong benchmark rewards a different policy than schbench.

Mechanism evidence comes from scheduler counters (`--stats 5`), perf migration
counts, hog bogo-ops/s (cost to background work: ~4% under bpfland), and the
scheduler's own CPU time (negligible, 1 tick per 40 s).

## Limitations

Single desktop machine, one kernel build, GUI environment, synthetic foreground;
absolute perf-bench and NPB numbers are not comparable with the reference paper's
i5-2400/CFS machine. Laptop (hybrid Core 5 210H) campaign and cross-machine
comparison are still pending.

## Decision table (desktop-only, preliminary)

| Workload class | Recommendation | Evidence |
|---|---|---|
| Interactive wakeups under saturation | bpfland | p99 -45% to -69% |
| Uniform CPU batch | EEVDF | rusty null, 40x migrations |
| Low-rank MPI throughput | EEVDF, or bpfland `-m all` | default sched_ext -40% |
| Mixed compile + I/O + interactive | EEVDF; p2dq `--deadline` only with trade-off | p99 1630 -> 10160 -> 2904 us |
| GPU task under CPU contention | cosmos (generic, not GPU-aware) | frame p99 14.11 -> 9.7 ms |
| Tight ping-pong / soft RT | EEVDF or p2dq | perf bench 1.72 / 1.58 vs 4.07 us |
| HPC isolated compute | tickless (untested here) | no nohz_full, GUI noise |
