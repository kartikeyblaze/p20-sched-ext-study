# P20 experiment notes

Study: sched_ext schedulers vs EEVDF baseline — tail latency, throughput, fairness.
Baseline description for the paper: "EEVDF as shipped in linux-cachyos 7.3.5-2
(CachyOS patch set, Clang LTO + AutoFDO + Propeller)." Not vanilla EEVDF.

## Desktop (this machine)

- machine: desktop
- CPU: AMD Ryzen 5 3600, 6 cores / 12 threads, 2x L3 (32 MiB total, 2 instances)
- kernel: 7.3.5-2-cachyos (linux-cachyos)
- base scheduler: EEVDF (no BORE, no BMQ)
- sched_ext state at baseline: disabled
- governor: performance (all 12 CPUs verified)
- check date: 2026-11-23
- environment: GUI (Hyprland) terminal, GUI stopped = no, governor = performance, AC = N/A (desktop)
- background services: coolercontrold (fan control, keep running), Hyprland, bpftune, opencode

## Laptop (Core 5 210H)

- machine: laptop (hybrid P/E cores — confirm CPU map with lscpu -e)
- kernel: 7.3.5-2-cachyos (linux-cachyos)
- base scheduler: EEVDF (no BORE, no BMQ)
- sched_ext state at baseline: disabled
- governor: performance (set on CPU 4; confirm all 12 CPUs)
- AC power: yes (online outputs 1 1 0; confirm battery status = Charging/Full)
- platform_profile: unrecorded (check /sys/firmware/acpi/platform_profile)
- check date: 2026-11-23
- background services: warp-svc (VPN), niri compositor, desktop helpers

## Method (per chat)

- Hypothesis: under CPU load, bpfland gives lower p99 wakeup latency than EEVDF;
  may finish batch work slightly slower.
- Workload: 12 stress-ng CPU hogs + schbench with 1 message thread / 2 workers
  (interactive foreground). Fixed script: scripts/run_one.sh.
- Loaded test run matrix: 2 schedulers x 3 load levels x 5 repeats x 60 s.
  Warm up before each run; alternate baseline and bpfland; save kernel, version, flags.
- Pilot runs (GUI terminal, 12 workers, no external hog) are labelled separately and
  are NOT the loaded comparison.
- GUI is a stated design choice: baseline and bpfland must run in the same environment.

## Desktop loaded test — completed 2026-11-23

- 5 runs per scheduler: EEVDF r1-r5, bpfland r1-r5 (scripts/run_one.sh).
- Run order (not strictly alternating): EEVDF r1,r2 -> bpfland r1,r2 ->
  EEVDF r3 -> bpfland r3,r4 -> EEVDF r4,r5 -> bpfland r5.
- Environment: GUI (Hyprland), performance governor on all 12 CPUs, AC N/A.
- Parsed per-run metrics: results/summary.csv; raw output: results/*.txt.
- Median wakeup p99: EEVDF 1790 us (range 1690-1922), bpfland 1005 us (all 5 identical).
- Median wakeup p99.9: EEVDF 2652 us, bpfland 1007 us.
- Median request p99: EEVDF 21728 us, bpfland 11056 us.
- Median RPS: EEVDF 164.5, bpfland 300.7.
- Caveat: EEVDF wakeup p50 is bimodal (4 us in r1/r2, 443/555 us in r3/r5);
  two baselines were run with unusual background activity. Report the spread.

## Desktop loaded sweep — completed 2026-11-26

- 4 load levels (0/6/12/24 stress-ng hogs) x 5 repeats x 2 schedulers = 40 runs.
- Foreground: schbench -m 1 -t 2 -r 30 (2 interactive workers).
- Cost metrics: stress-ng --metrics-brief (hog bogo-ops/s), /proc/<scx pid>/stat delta.
- Scripts: scripts/run_batch.sh, scripts/run_sweep.sh, scripts/parse_sweep.py.
  Parsed data: results/sweep_summary.csv. Environment: GUI, load average ~0.27 at start.
- Median wake p99 (us), EEVDF / bpfland: idle 5 / 9; 6 hogs 7 / 10;
  12 hogs 1814 / 1005; 24 hogs 3220 / 1007.
- Median wake p99.9 (us), EEVDF / bpfland: idle 12 / 21; 6 hogs 51 / 31;
  12 hogs 2596 / 1009; 24 hogs 3612 / 1011.
- Median RPS, EEVDF / bpfland: 602 / 602; 404 / 451; 171 / 300; 149 / 223.
- Hog throughput cost: 9811 / 9183 (6 hogs), 15027 / 14434 (12), 15215 / 14665 (24)
  bogo-ops/s — about 4% lower under bpfland at saturation.
- scx_bpfland userspace overhead: 1 tick (10 ms) over a 40 s run — negligible.
- Key finding: the benefit appears only at/above saturation (>=12 runnable hogs).
  Idle and 6-hog cases are neutral to slightly worse on p99. This sweep supersedes
  the single-point 2026-11-23 test as the headline result.
- scx_tickless excluded: nohz_full is absent from /proc/cmdline and a GUI desktop
  cannot provide the isolated, quiet environment an OS-jitter study requires.

## Desktop throughput/fairness study (scx_rusty) — completed 2026-11-26

- Workload: sysbench cpu --threads=12 --cpu-max-prime=20000 --time=20 (throughput),
  then 12 separate stress-ng --cpu 1 processes (per-task bogo-ops/s -> Jain's index).
  perf stat -a -e context-switches,cpu-migrations (kernel.perf_event_paranoid=-1).
- 5 repeats per scheduler, warm-up discarded. Data: results/rusty_summary.csv.
- Median sysbench events/s: EEVDF 4575, rusty 4578 (no difference).
- Median Jain's index: EEVDF 0.9999, rusty 0.9998 (both near-perfect, no difference).
- Median cpu-migrations per 20 s: EEVDF 428, rusty 16031 (~37x more).
- Conclusion: on a uniform, saturated 12-thread batch workload rusty adds balancing
  work without improving throughput or fairness. Its design needs an imbalanced
  workload across the two L3 domains to show a benefit; report this as a null result
  rather than forcing a positive one.

## Desktop mixed workload (scx_p2dq) — completed 2026-11-26

- Workload: 12-way parallel gcc compile loop + 4-job fio randread (256 MB file)
  + schbench -m 1 -t 2 -r 30 as the foreground latency task.
- 5 repeats per scheduler, warm-up discarded. Data: results/p2dq_summary.csv.
- Default flags (no tuning). perf_event_paranoid=-1 for cache/migration counters.
- Median wake p99: EEVDF 1630 us, p2dq 10160 us (6x worse).
- Median RPS: EEVDF 269, p2dq 256. fio read IOPS: EEVDF 488, p2dq 427.
- Median cache misses: EEVDF 8.27e9, p2dq 8.33e9 (no change).
- Median cpu-migrations: EEVDF 40344, p2dq 123705 (~3x more).
- Conclusion: default p2dq badly penalises the low-rate interactive task in this
  mixed workload; likely needs its --deadline or -a/--interactive-ratio knobs.
  Report as a negative default-configuration result unless a tuned variant is run.

### p2dq tuned variant (--deadline) — completed 2026-11-26

- Same workload, 5 repeats, `sudo scx_p2dq --deadline`. Data: results/p2dq_summary.csv
  (config column distinguishes default from --deadline).
- Median wake p99: 2904 us (vs 10160 default, 1630 EEVDF) — 3.5x better than
  default but still 1.8x worse than EEVDF.
- Median RPS: 277 (vs 256 default, 269 EEVDF) — slightly above baseline.
- Median fio IOPS: 445 (vs 427 default, 488 EEVDF).
- Median cpu-migrations: ~185k (vs 124k default, 40k EEVDF).
- Conclusion: --deadline rescues much of the interactive latency but does not beat
  EEVDF; the default-vs-tuned gap is itself a useful configuration-sensitivity result.

## Desktop GPU study (scx_cosmos -g) — completed 2026-11-26

- Two GPU workloads under 12 stress-ng CPU hogs, 5 repeats each, warm-up discarded.
  Data: results/cosmos_summary.csv. Scheduler: `sudo scx_cosmos -g` (NVML process
  utilisation detection, RTX 2070 Super, driver 620.73.04).
- Workload 1: compiled CUDA kernel loop (`tools/cosmos_gpu.cu`, 16 MB H2D/D2H
  copies + elementwise kernel, ~1500 frames) with per-frame wall-time capture.
  Median frame p50: EEVDF 6.67 ms, cosmos 6.82 ms.
  Median frame p99: EEVDF 14.11 ms, cosmos 9.74 ms (-31%). FPS unchanged (~137).
- Workload 2: glmark2 2023.01 jellyfish, 1280x720 offscreen, 20 s scene.
  Median FPS: EEVDF 20870, cosmos 22847 (+9.5%). Frame time 0.05 -> 0.04 ms.
- GPU idle samples: ~1/36 in both schedulers and both workloads (no idle-gap change).
- Conclusion: cosmos's GPU-aware placement cuts the CUDA frame-time tail under CPU
  contention without raising throughput, and slightly improves glmark2 throughput.
  This is the cleanest positive GPU result alongside the bpfland latency sweep.

## Desktop campaign summary (2026-11-26)

| Scheduler | Workload | Main metric | EEVDF | Scheduler | Verdict |
|---|---|---|---|---|---|
| bpfland | schbench + 12/24 hogs | wake p99 | 1814 / 3220 us | 1005 / 1007 us | positive at saturation |
| rusty | 12-thread uniform batch | sysbench events/s | 4575 | 4578 | null (37x migrations) |
| p2dq default | mixed compile+fio+schbench | wake p99 | 1630 us | 10160 us | negative |
| p2dq --deadline | same | wake p99 | 1630 us | 2904 us | improved, still negative |
| cosmos -g | CUDA + 12 hogs | frame p99 | 14.11 ms | 9.74 ms | positive |
| cosmos -g | glmark2 jellyfish | FPS | 20870 | 22847 | positive |
| tickless | HPC quiet loop | tick rate | n/a | n/a | excluded (no nohz_full) |

All runs: same kernel (7.3.5-2-cachyos), performance governor, GUI environment,
5 repeats, median reported, warm-up discarded. perf_event_paranoid=-1 for counters.

## Extension phase — 2026-11-27

Motivation from help-page sanity check: four missing controls (cosmos without -g,
rusty --no-load-balance, bpfland -m all, lavd --performance), no scheduler-internal
stats, and no direct comparison to the reference paper (Koneru et al., ICCES 2025,
which used perf bench sched pipe and NPB-MPI BT Class A against a CFS baseline).

### Tooling changes
- Batch scripts accept an optional tag argument; labels encode the config
  (e.g. `desktop_bpfland_mall_sweep_h12_r1`). Parsers now write a `config` column.
- Repaired `rusty_summary.csv` (lost header during a previous truncation) and
  regenerated `p2dq_summary.csv` (the `--deadline` rows had been dropped).
  All four original summaries now carry `config`; counts: sweep 40, rusty 10,
  p2dq 15, cosmos 20.
- New scripts: `run_perfbench.sh`/`parse_perfbench.py` (`perf bench sched pipe
  -l 1000000`, matching the paper), `run_npb.sh`/`parse_npb.py` (NPB-MPI BT.A).
- `run_rusty.sh` and `run_p2dq.sh` accept `DUR=60` for long variants; batch
  scripts set it automatically when the tag is `long`.
- NPB 3.3-MPI built from `tools/NPB3.3.1/` with mpif77/gfortran and
  `-fallow-argument-mismatch` in `config/make.def`. BT requires a square rank
  count, so binaries were built for 4 ranks (paper-like) and 9 ranks (closest
  practical to 12 logical CPUs). 12 ranks is rejected by setparams.
- All new scheduler launches are being started with `--stats 5`; stats go to
  the operator's terminal and should be redirected into `results/*.stats`.

### New baselines collected
- perf bench sched pipe (1M ops, idle): median 1.72 usecs/op, ~582k ops/sec.
  Paper's CFS value was 11.895 usecs/op on a 4-thread i5-2400 — absolute values
  are not comparable, but the relative scheduler comparison is.
- NPB BT.A, 4 ranks: median 9.28 s, 18098 Mop/s total, verification SUCCESSFUL.
  Paper reported 1209.78 Mops/s (different machine/compiler) — compare relative
  scheduler deltas only.

### Control 1: cosmos without -g — completed 2026-11-27

- `sudo scx_cosmos --stats 5 > results/cosmos_nogpu.stats`, same CUDA + glmark2
  workloads under 12 CPU hogs, 5 repeats each.
- Median CUDA frame p99: 9.53 ms (with -g: 9.74 ms; EEVDF: 14.11 ms).
- Median glmark FPS: 22887 (with -g: 22847; EEVDF: 20870).
- Stats show `gpu_dispatches=0` in the no-gpu runs, as expected.
- **Important correction:** the earlier "GPU-aware" interpretation was wrong.
  Generic cosmos scheduling produces essentially the same improvement as
  cosmos -g. The gain over EEVDF comes from cosmos's general policy, not from
  GPU-awareness on these workloads. Report it that way.

### Control 2: rusty --no-load-balance — completed 2026-11-27

- `sudo scx_rusty --no-load-balance --stats 5`, same 12-thread uniform workload,
  5 repeats. Stats show DOM[00]/DOM[01] load imbalance near zero.
- Median events/s: 4559 (no LB) vs 4578 (default rusty) vs 4575 (EEVDF).
- Median cpu-migrations: 0 (no LB) vs 16031 (default rusty) vs 428 (EEVDF).
- Median Jain's index: 0.9999 vs 0.9998 vs 0.9999.
- Confirms the high migration count is balancing work with no throughput or
  fairness payoff on an already-balanced uniform workload.

### Control 3: bpfland -m all — completed 2026-11-27

- `sudo scx_bpfland -m all --stats 5`, full 4-level sweep, 5 repeats.
- Median wake p99 identical to default (`auto`) at every load level:
  0 hogs 9 µs, 6 hogs 10 µs, 12 hogs 1005 µs, 24 hogs 1007 µs.
- Conclusion: the bpfland gain is not caused by primary-domain CPU selection;
  it comes from the interactive-vs-batch task classification.
- Paper-alignment results under this config: `perf bench sched pipe` idle 4.08
  usecs/op (EEVDF 1.72 — bpfland is 2.4x worse on tight ping-pong), loaded with
  12 hogs 7.35 usecs/op. NPB BT.A 4 ranks ~18219 Mop/s (EEVDF 18098), 9 ranks
  ~19702 Mop/s (EEVDF pending). The ping-pong result is an important boundary
  condition: the scheduler that wins on schbench loses on the paper's benchmark.

- Default bpfland (auto domain) paper-alignment results: perf bench idle 4.07
  usecs/op (same as -m all), NPB BT.A 4 ranks 15.26 s / 11020 Mop/s — **40%
  slower than EEVDF (9.28 s / 18098) and than bpfland -m all (9.24 s / 18219)**.
  NPB 9 ranks ~19685 Mop/s, same as EEVDF/mall. The primary-domain setting
  therefore matters for low-rank MPI throughput even though it did not affect
  schbench latency. This reverses the earlier "domain selection is irrelevant"
  conclusion from the sweep alone.

- Rusty default paper-alignment: perf bench idle 3.92 usecs/op (EEVDF 1.72);
  NPB BT.A 4 ranks 15.24 s / 11040 Mop/s (40% slower than EEVDF, like bpfland
  default); 9 ranks ~19620 Mop/s (same as EEVDF). 60 s variant: events/s ~4565
  with ~50k migrations and Jain ~1.0 — tripling the balance cycles still gives
  no throughput or fairness benefit. The 4-rank MPI slowdown appears to be a
  general default-config sched_ext effect, not specific to one scheduler.
- rusty `--no-load-balance`: perf bench 3.95 usecs/op, NPB 4 ranks 15.20 s /
  11066 Mop/s — identical to default rusty. The 4-rank slowdown is therefore
  not caused by load balancing; it is a default dispatch/locality effect.

- p2dq default paper-alignment: perf bench idle 1.58 usecs/op (noisy 1.29-1.81,
  close to EEVDF 1.72), NPB 4 ranks 15.20 s / 11068 Mop/s, 9 ranks ~19730
  Mop/s (slightly above EEVDF). 60 s mixed workload: p99 ~8200 us (vs 10160 at
  30 s, still far above EEVDF's 1630 us), migrations ~265k.
- **Cross-scheduler finding:** default bpfland, rusty and p2dq are all ~40%
  slower than EEVDF on 4-rank NPB but match EEVDF at 9 ranks. This points to a
  shared low-rank placement effect on the 2x-CCX topology, not a scheduler-
  specific bug; bpfland `-m all` is the one configuration that avoids it.
- p2dq `--deadline`: perf bench 1.61-2.79 usecs/op (noisy), NPB 4 ranks
  ~11026 Mop/s — same as default; the deadline flag only affects latency
  paths, not MPI throughput.

- cosmos -g paper-alignment: perf bench idle 2.89 usecs/op, NPB 4 ranks ~11040
  Mop/s, 9 ranks ~19707 Mop/s — same 4-rank slowdown as other sched_ext defaults.
- **GPU-awareness verified inert:** `results/cosmos_gpu2.stats` shows
  `gpu_dispatches=0` throughout a full CUDA workload under `-g` (and in the
  no-gpu control). NVML-based detection never produced a GPU dispatch, which
  explains why `-g` and no-`-g` results are identical. The earlier
  "GPU-aware" interpretation must be dropped from the report.

### Analysis artifacts — 2026-11-27

- `scripts/analyze.py` -> `results/consolidated.csv` (180 median/range rows)
  and 6 plots in `results/plots/` (sweep, perf bench, NPB 4/9, migrations,
  cosmos frames). matplotlib 3.11.2 available.
- `results/draft.md` contains the preliminary desktop-only write-up with
  method, results tables, boundary-condition discussion, limitations and a
  preliminary decision table. Await laptop results to make it cross-machine.
- Note: perfbench labels were repaired (`_perfh0`/`_perfh12` suffixes) after
  discovering that idle and loaded runs overwrote each other; the CSV now has
  50 rows with distinct configs. EEVDF idle was re-run after the fix.
- Note: `kernel.perf_event_paranoid` resets to 2 on reboot; reapply `-1`
  before any perf-based run. The 60 s long-run counters are invalid for this
  reason; their throughput and p99 values are still usable.
