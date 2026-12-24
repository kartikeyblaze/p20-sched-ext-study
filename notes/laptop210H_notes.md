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

## Laptop (Core 5 210H) — verified 2026-11-26

- machine: laptop (Intel Core 5 210H, hybrid P/E)
- CPU map: 8 cores / 12 threads, single L3 12 MiB (all CPUs share L3 instance 0).
  Verified with `lscpu -e`, `thread_siblings_list` and `cpuinfo_max_freq` on 2026-11-26.

  | Type | Physical core | Logical CPUs | Max freq |
  |---|---|---|---|
  | P (with SMT) | 0 | 0, 1 | 4.80 GHz |
  | P (with SMT) | 1 | 2, 3 | 4.80 GHz |
  | P (with SMT) | 2 | 4, 5 | 4.80 GHz |
  | P (with SMT) | 3 | 6, 7 | 4.80 GHz |
  | E (no SMT) | 4 | 8 | 3.60 GHz |
  | E (no SMT) | 5 | 9 | 3.60 GHz |
  | E (no SMT) | 6 | 10 | 3.60 GHz |
  | E (no SMT) | 7 | 11 | 3.60 GHz |

  Pinning plan: foreground-on-P = `taskset -c 0-7 ...` (default for lavd pinned runs,
  `PIN_CPUS` in `scripts/run_sweep_pinned.sh`); foreground-on-E = `taskset -c 8-11 ...`.
  Hogs can be confined with `taskset -c 8-11 stress-ng --cpu 4 ...` (E-cores) or
  `taskset -c 0-7 stress-ng --cpu 8 ...` (P-cores). Keep the pin set identical between
  baseline and scheduler runs. Because all CPUs share one L3, cache-domain effects
  do not confound pinned-vs-floating comparisons on this machine.
- kernel: 7.3.5-2-cachyos (linux-cachyos)
- base scheduler: EEVDF (no BORE, no BMQ)
- sched_ext state at baseline: disabled
- governor: performance (all 12 CPUs verified)
- AC power: yes (ADP1 online=1, battery Charging; two USB-C psy, one offline)
- platform_profile: performance (set 2026-11-26; options low-power, balanced, performance)
- GPU: Intel Raptor Lake-P iGPU only; no NVIDIA device, no nvcc -> cosmos study skipped
- environment: GUI (niri + alacritty), no TTY runs; keep this for every comparison
- perf_event_paranoid: -1 (set 2026-11-26 for rusty/p2dq migration counters)
- check date: 2026-11-26
- background services: warp-svc (VPN), niri compositor, noctalia, vicinae helpers,
  opencode (this agent, ~10% CPU combined) — load average ~0.27 at preflight
- packages: sysbench and fio installed 2026-11-26; glmark2/CUDA not needed (GPU stage skipped)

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

## Laptop bpfland sweep — completed 2026-11-26

- 4 load levels (0/6/12/24 stress-ng hogs) x 5 repeats x 2 schedulers = 40 runs,
  plus one discarded warm-up per scheduler. No failed runs.
- Foreground: `schbench -m 1 -t 2 -r 30`. Scripts: `scripts/run_batch.sh`,
  `scripts/run_sweep.sh`; parsed data: `results/sweep_summary.csv`.
- Environment: GUI (niri), governor=performance(all 12), AC=yes, battery=Charging,
  platform_profile=performance, kernel=7.3.5-2-cachyos.
- Median wake p99 (us), EEVDF / bpfland: 0 hogs 108 / 98; 6 hogs 10 / 164;
  12 hogs 1794 / 9; 24 hogs 3212 / 1003.
- Median wake p99.9 (us), EEVDF / bpfland: 142 / 141; 270 / 198; 2340 / 370;
  3964 / 1007.
- Median RPS, EEVDF / bpfland: 1006 / 979; 553 / 493; 170 / 340; 154 / 231.
- Hog throughput cost (bogo-ops/s), EEVDF / bpfland: 10691 / 10538 (6 hogs),
  16198 / 15714 (12), 16358 / 15961 (24) — about 2-3% lower under bpfland.
- scx_bpfland userspace overhead: <=1 tick (10 ms) per 40 s run — negligible.
- Findings: strong benefit at/above saturation (12 and 24 hogs), matching the
  desktop direction but larger in magnitude at 12 hogs (1794 -> 9 us). Unlike the
  desktop, the 6-hog case is clearly negative on this hybrid CPU (10 -> 164 us);
  treat as a boundary condition, likely P/E placement of the low-rate foreground.
  p99.9 at 12 hogs is bimodal (36-1003 us) — report the spread, not just median.
- EEVDF 12-hog wake p50 is bimodal (3 us in r2/r4/r5, ~600 us in r1/r3), same
  caveat as the desktop baseline.
- Cross-machine comparison is valid only at the same hog count; the two CPUs
  differ, but the 12/24-hog EEVDF tails are close (1794/3212 laptop vs
  1814/3220 desktop).

## Laptop rusty study — completed 2026-11-26

- Workload: `sysbench cpu --threads=12 --cpu-max-prime=20000 --time=20`, then
  12 separate `stress-ng --cpu 1` processes (per-task bogo-ops/s -> Jain's index).
  `perf stat -a -e context-switches,cpu-migrations` with perf_event_paranoid=-1.
- 5 repeats per scheduler, warm-up discarded. Data: `results/rusty_summary.csv`.
  No failed runs; perf counters populated (e.g. 299 EEVDF migrations in r1).
- Median sysbench events/s: EEVDF 9304 (9298-9309), rusty 9278 (9232-9295) — -0.3%.
- Median Jain's index: EEVDF 0.9935, rusty 0.9998 — both near-perfect.
- Median cpu-migrations per 20 s: EEVDF 292 (241-360), rusty 6228 (6119-6579)
  — about 21x more, mirroring the desktop's 37x pattern.
- Median context switches: EEVDF 16259, rusty 13485 (fewer under rusty).
- Median hog total bogo-ops/s: EEVDF 17291, rusty 17344 (no change).
- Conclusion: null result on a uniform, saturated 12-thread batch — rusty adds
  balancing work without improving throughput or fairness. Report as a boundary
  condition: its design needs an imbalanced workload across domains to help.
  Note this machine has a single L3, unlike the desktop's two L3 domains.

## Laptop mixed workload (scx_p2dq) — completed 2026-11-26

- Workload: 12-way parallel gcc compile loop + 4-job fio randread (256 MB file)
  + `schbench -m 1 -t 2 -r 30` foreground. 5 repeats per config, warm-up discarded.
  Data: `results/p2dq_summary.csv`. No failed runs.
- Parser fixes (this machine only): `scripts/parse_p2dq.py` now sums the split
  `cpu_atom/cache-misses/` and `cpu_core/cache-misses/` events (hybrid Intel CPU),
  and honours fio's `k`/`M` IOPS suffix using the aggregate (last `read:`) line.
  The EEVDF CSV was regenerated after the fix; earlier 0-cache-miss / 759-IOPS
  rows were parser artefacts, not lost measurements.
- Median wake p99 (us): EEVDF 1878, p2dq default 2006, p2dq --deadline 2022.
- Median request p99 (us): EEVDF 19040, default 11984, --deadline 9584.
- Median RPS: EEVDF 227.5, default 239.4, --deadline 260.2.
- Median fio IOPS: EEVDF 776000, default 609000, --deadline 707000.
- Median cache misses: EEVDF 5.16e9, default 6.00e9, --deadline 5.64e9.
- Median cpu-migrations: EEVDF 42108, default 221754, --deadline 249492.
- Findings: unlike the desktop (6x wake-p99 regression), the laptop's default
  p2dq leaves wake p99 nearly unchanged (+7%) but costs 22% fio IOPS, 16% more
  cache misses and 5.3x migrations. `--deadline` improves request p99, RPS and
  fio IOPS over default, but does not improve wake p99. Report both as
  configuration-sensitivity / topology-dependent boundary conditions.

## Laptop lavd study (P/E-aware) — completed 2026-11-26

- EEVDF baseline reused from the Stage 1 sweep (same protocol/kernel/environment).
- `sudo scx_lavd` default (autopilot). Two sweeps: unpinned foreground, and
  foreground pinned to P-cores with `taskset -c 0-7` (`scripts/run_lavd_pinned_batch.sh`).
  5 repeats x 4 hog levels per config plus a discarded warm-up; no failed runs.
  `config` column in `results/sweep_summary.csv` distinguishes `default`/`pinned`.
- Median wake p99 (us), EEVDF / lavd unpinned / lavd pinned:
  0 hogs 108 / 119 / 117; 6 hogs 10 / 93 / 14; 12 hogs 1794 / 2046 / 999;
  24 hogs 3212 / 3364 / 2996.
- Median RPS, EEVDF / unpinned / pinned: 1006 / 789 / 1001; 553 / 625 / 607;
  170 / 349 / 356; 154 / 307 / 316.
- Median wake p99.9 at 12 hogs: EEVDF 2340, unpinned 4004, pinned 2396.
  At 24 hogs all lavd runs report exactly 5000 us — likely a schbench tail cap
  under this load, so treat that one value as saturated rather than precise.
- Findings: unpinned lavd is slightly worse than EEVDF on wake p99 at saturation
  but roughly doubles RPS (170 -> 349 at 12 hogs). Pinning the foreground to
  P-cores improves lavd's wake p99 at 12/24 hogs (2046 -> 999, 3364 -> 2996)
  and its 6-hog case (93 -> 14), while keeping the throughput gain.
- Caveat resolved by the pinned EEVDF control below: P-core pinning by itself
  barely changes EEVDF's wake p99 (1794 -> 1754 at 12 hogs, 3212 -> 3212 at 24),
  so lavd's pinned-vs-unpinned gain is a scheduler x placement interaction,
  not an artefact of the taskset.

## Laptop campaign summary (2026-11-26)

All runs: kernel 7.3.5-2-cachyos, EEVDF baseline as shipped in linux-cachyos
(CachyOS patch set, Clang LTO + AutoFDO + Propeller), GUI (niri), governor
performance on all 12 CPUs, AC + battery Charging, platform_profile performance,
5 repeats per case, warm-up discarded, median reported.

| Scheduler | Workload | Main metric | EEVDF | Scheduler | Verdict |
|---|---|---|---|---|---|
| bpfland | schbench + 12/24 hogs | wake p99 | 1794 / 3212 us | 9 / 1003 us | positive at/above saturation; 6 hogs negative (10 -> 164 us) |
| rusty | 12-thread uniform batch | sysbench events/s | 9304 | 9278 | null; 21x migrations, no throughput/fairness gain |
| p2dq default | mixed compile+fio+schbench | wake p99 | 1878 us | 2006 us | near-neutral tail, -22% fio IOPS, 5.3x migrations |
| p2dq --deadline | same | wake p99 | 1878 us | 2022 us | improves req p99/RPS/fio over default, not wake p99 |
| lavd unpinned | schbench + hogs | wake p99 (12 hogs) | 1794 us | 2046 us | slightly worse tail, ~2x RPS |
| lavd pinned (P-cores) | same, foreground pinned | wake p99 (12 hogs) | 1794 us | 999 us | best tail; within-lavd gain vs 2046 unpinned |
| cosmos | GPU | frame p99 / FPS | n/a | n/a | skipped: iGPU only, no NVIDIA/nvcc |
| tickless | HPC quiet loop | tick rate | n/a | n/a | excluded: no nohz_full / GUI environment |

Frame negative/null results as boundary conditions, not as failures of a
scheduler. Mechanism evidence recorded: migration counts, hog throughput cost,
fio IOPS, cache misses, and negligible scx userspace overhead.

## P-core-pinned EEVDF control — completed 2026-11-26

- Added to isolate the effect of `taskset -c 0-7` from lavd's P/E policy.
  Same sweep protocol, 5 repeats x 4 hog levels, warm-up discarded, no failed
  runs. Generic script: `scripts/run_pinned_batch.sh eevdf`.
- Median wake p99 (us), EEVDF / EEVDF-pinned / lavd / lavd-pinned:
  0 hogs 108 / 100 / 119 / 117; 6 hogs 10 / 6 / 93 / 14;
  12 hogs 1794 / 1754 / 2046 / 999; 24 hogs 3212 / 3212 / 3364 / 2996.
- Median RPS, same order: 1006 / 1008 / 789 / 1000; 552 / 457 / 625 / 607;
  170 / 158 / 349 / 356; 154 / 164 / 307 / 316.
- Median wake p99.9 at 6 hogs: EEVDF 270, EEVDF-pinned 9, lavd 147, lavd-pinned
  154 — pinning removes the E-core tail spike for EEVDF at light load.
- Conclusion: pinning alone is essentially neutral for EEVDF's p99 at saturation
  (1794 -> 1754, 3212 -> 3212) and slightly reduces its RPS at 6/12 hogs.
  lavd's large pinned gain (2046 -> 999 at 12 hogs) is therefore a genuine
  scheduler x P-core-placement interaction, not a taskset artefact. At 6 hogs
  the EEVDF-pinned p99.9 improvement is a pure placement effect and should be
  reported separately from lavd's policy.

## scx_eevdf framework control — completed 2026-11-26

- `sudo scx_eevdf` (sched_ext implementation of EEVDF), same sweep protocol,
  5 repeats x 4 hog levels, warm-up discarded, no failed runs. Label `eevdfext`
  in `results/sweep_summary.csv` keeps it separate from the kernel-EEVDF baseline.
- Median wake p99 (us), kernel EEVDF / scx EEVDF: 0 hogs 108 / 98;
  6 hogs 10 / 11; 12 hogs 1794 / 2932; 24 hogs 3212 / 5624.
- Median RPS, kernel / scx: 1006 / 999; 552 / 443; 170 / 194; 154 / 187.
- Caveat: scx_eevdf is a separate implementation, so the gap reflects both the
  sched_ext dispatch path and implementation differences — not framework
  overhead alone. It is still a useful framework-matched reference point.
- Finding: under saturation scx_eevdf has a much worse wake tail than kernel
  EEVDF but slightly higher RPS. Therefore bpfland's 9 us at 12 hogs is a win
  against both baselines, and future scx-vs-scheduler claims should report both
  the kernel baseline and this framework-matched control.

## lavd configuration study — completed 2026-11-26

- Added `--performance` and `--no-core-compaction` variants to explain the
  pinned-vs-floating result. Same sweep protocol, 5 repeats x 4 hog levels,
  warm-up discarded, no failed runs. Labels `lavd_perf` / `lavd_nocomp`;
  `config` column values `performance` / `no-core-compaction`.
- Median wake p99 (us), default / --performance / --no-core-compaction / pinned:
  0 hogs 119 / 111 / 112 / 117; 6 hogs 93 / 140 / 140 / 14;
  12 hogs 2046 / 2006 / 2002 / 999; 24 hogs 3364 / 3644 / 3564 / 2996.
- Median RPS at 12 hogs: 349 / 349 / 342 / 356.
- Conclusion: neither power mode nor disabling core compaction reproduces the
  pinned result; both are essentially equivalent to default at saturation and
  slightly worse at 6 hogs. The large pinned gain (2046 -> 999 at 12 hogs) is
  driven by foreground placement on P-cores, not by lavd's power-mode flags.
  This strengthens the placement interpretation from the pinned EEVDF control.

## Help-driven additions — plan (2026-11-27)

All flags below were checked against `scx_<name> --help` (snapshots in
`tools/help/`, all schedulers version 1.1.4). Every experiment uses 5 repeats,
one discarded warm-up, and the same GUI/performance/AC environment as before.
Short sweeps use `scripts/run_short_batch.sh <label> <hogs...>`; the rusty
variant uses `scripts/run_labeled_rusty_batch.sh <label>` and the p2dq variant
reuses `scripts/run_p2dq_batch.sh <label>`. Parser config values were extended
for each label (`scripts/parse_sweep.py`, `parse_rusty.py`, `parse_p2dq.py`).

| # | Scheduler / flags | Label | Hogs | Metric | Status |
|---|---|---|---|---|---|
| 1 | `scx_eevdf --asym-capacity --smt-whole-core` | `eevdfhybrid` | 12, 24 | wake p99 | done — no improvement |
| 2 | `scx_rusty --no-load-balance` | `rusty_nolb` | n/a (rusty workload) | events/s, migrations | superseded by clean rerun — no LB churn reduction |
| 3 | `scx_bpfland --disable-smt` | `bpfland_nosmt` | 6, 12 | wake p99 | done — 6-hog gain, 12-hog bimodal |
| 4 | `scx_p2dq -r 50 --wakeup-preemption -y` | `p2dq_interactive` | mixed | wake p99, fio | done — no gain vs default |
| 5 | `scx_p2dq --enable-eas true` | `p2dq_eas` | mixed | wake p99, RPS | done — fewer migrations, no latency gain |
| 6 | `scx_p2dq --virt-llc-enabled true --virt-llc=2-8` | `p2dq_virtllc` | mixed | wake p99 | aborted — watchdog stall, rows excluded |
| 6b | `scx_p2dq --virt-llc-enabled true --virt-llc=4-8` | `p2dq_virtllc_safe` | mixed | wake p99 | done — no stall, but highly unstable |
| 7 | `scx_lavd --powersave` | `lavd_powersave` | 12 | wake p99, RPS | done — equivalent to default |
| 8 | `scx_lavd --balanced --cpu-pref-order 0-7,8-11` | `lavd_cpuorder` | 12 | wake p99, RPS | done — equivalent to default |
| 9 | `scx_lavd --no-preemption` | `lavd_nopreempt` | 12 | wake p99 | superseded by clean rerun — no latency change |
| 10 | `--stats 5` on every future scheduler launch | per experiment | n/a | internal mechanism counters | in progress (see below) |

Notes on choices: `--cpu-pref-order` is only active when core compaction is
enabled, hence pairing it with `--balanced`. `--enable-eas` requires PELT,
which is enabled by default. `--autopower` follows the active platform profile
(performance), so it would duplicate the existing `--performance` result and
is skipped. Results will be documented here as they arrive, then consolidated
once all experiments are complete.

### Stats capture — refined after checking desktop notes

The desktop extension notes (`Desktop project folder/notes.md`, lines 171-253)
show that `--stats 5` is most useful when attached to the scheduler process for
the whole experiment and redirected to a file, e.g.
`sudo scx_rusty --no-load-balance --stats 5 > results/rusty_nolb.stats 2>&1`.
Those logs supplied the mechanism evidence that corrected several desktop
interpretations:

- `rusty_nolb2.stats`: `mig=0`, near-zero `DOM[00]/DOM[01] imbal`, no
  throughput/fairness gain — high migration counts are balancing an already
  balanced workload.
- `bpfland_mall.stats`: direct/dispatch counters show the interactive-vs-batch
  classification (`d` versus `s` dispatch paths), not primary-domain selection,
  explaining the schbench win.
- `p2dq_default2.stats`: DSQ same/migrate and llc/node migration counters show
  where queueing and cross-domain work happen.
- `cosmos_gpu2.stats`: `gpu_dispatches=0` throughout, which overturned the
  earlier "GPU-aware" claim.

Therefore, from experiment 2 onward, every operator-started scheduler includes
`--stats 5` and redirects output to `results/<label>.stats`. Experiment 1 was
started before this refinement and has no stats file; that is recorded as a
protocol deviation rather than silently ignored.

### Addition 1 result (eevdfhybrid) — done 2026-11-27

- 10 valid runs (12/24 hogs x 5), no errors. Median wake p99:
  12 hogs 2932 us (2836-3044), 24 hogs 5640 us (4664-5656).
- Compare default `scx_eevdf`: 2932 / 5624 us; kernel EEVDF: 1794 / 3212 us.
- Parser now records these as `scheduler=eevdf, config=hybrid-capacity`
  rather than a separate scheduler label. Experiment 1 predates the
  stats-capture refinement, so there is no `.stats` file for it.
- Verdict: hybrid capacity flags do **not** close the sched_ext EEVDF tail gap.
  The scx baseline remains a valid but penalised framework reference.

### Addition 2 result (rusty_nolb) — done 2026-11-27

- 5 valid runs, no errors, with `--stats 5` captured in
  `results/rusty_nolb.stats` for the whole scheduler lifetime.
- Median sysbench events/s: 9300 (9274-9322) vs rusty default 9278
  (9232-9295) and kernel EEVDF 9304 (9298-9308). Within noise.
- Median Jain's index: 0.9996 vs rusty default 0.9998; both far above
  kernel EEVDF 0.9935. No fairness payoff from load balancing.
- Median perf cpu-migrations: 4322 (4079-5255) vs rusty default 6228
  (6119-6579), a ~31% reduction, but **not zero** as on the desktop.
- Internal stats are decisive: `mig=0` in all 56 intervals and
  `NODE[00]/DOM[00] imbal=0.00` throughout. Startup also shows a single
  `DOM[00] mask=fff` (all 12 CPUs) rather than split desktop domains.
- Interpretation: `--no-load-balance` does disable rusty's own balancing
  (internal `mig=0`, single domain, zero imbalance). The residual perf
  cpu-migrations come from other placement/wakeup paths on the hybrid
  P/E topology, not from rusty's periodic load balancer. This refines the
  desktop conclusion: perf cpu-migrations is not a pure LB counter here.
- Hog total bogo ops/s: 17480 vs 17340 default (+0.8%), so the reduced
  migration churn costs no throughput. **Superseded by the clean rerun below;
  the lower perf-migration count was a high-load artifact.**

### Addition 3 result (bpfland_nosmt) — done 2026-11-27

- 10 valid runs, no errors, with `--stats 5` in `results/bpfland_nosmt.stats`.
  Startup confirms `SMT off`, primary domain `0xfff`, no sibling list.
- Wake p99 at 6 hogs: 154 us (149-156) vs bpfland default 164 (162-165),
  ~6% better; RPS 530 vs 493 (+7.5%).
- Wake p99 at 12 hogs: median 12 us but **bimodal**: 9/12/9 us in three runs
  and 1001/999 us in two runs. Default bpfland was stable at 9 us (8-11).
  RPS 334 vs 340 (-1.8%).
- Stats show both dispatch paths remain active (`d` and `s` in 91/100
  intervals, median `d=1327`, `s=855`), so the interactive-vs-batch
  classification is unchanged; SMT disabling affects placement, not that
  mechanism.
- Verdict: disabling SMT gives a small mid-load gain but introduces tail
  instability at saturation. Do not report it as an unconditional win; the
  median hides two ~1 ms outliers. Confirmed by the clean rerun below.

### Addition 4 result (p2dq_interactive) — done 2026-11-27

- 5 valid runs, no errors, stats in `results/p2dq_interactive.stats`.
- Median wake p99 2006 us (2002-2006), identical to p2dq default 2006;
  request p99 12080 vs 11984 us, RPS 236 vs 239, fio 601k vs 609k IOPS.
- Migrations 214847 vs 221754 default (-3%); cache misses 6.04B vs 6.00B
  (+0.7%). All deltas are within or near run-to-run spread.
- The `--deadline` variant remains the best p2dq config on request p99
  (9584 us), RPS (260), and fio (707k), though wake p99 is unchanged.
- Stats: 50 intervals. `wake prev` stays 0 throughout and `enq llc` rises
  under load (e.g. 1123 in the last interval), so sticky/wake-preemption
  flags are not producing wake-previous placement here. DSQ stays mostly
  same-queue (`6500/182` in the last interval).
- Verdict: interactive ratio 50 + sticky + wakeup preemption adds no
  benefit over default p2dq and is worse than `--deadline` on the I/O-side
  metrics. Confirmed by clean rerun below.

### Addition 5 result (p2dq_eas) — done 2026-11-27

- 5 valid runs, no errors, stats in `results/p2dq_eas.stats`. Startup warns
  that no kernel energy model is available, so EAS uses frequency-based
  estimates.
- Median wake p99 2108 us (2014-2692) vs p2dq default 2006; request p99
  12304 vs 11984 us; RPS 234 vs 239. One run at 2692 us widens the spread.
- fio IOPS 612k vs 609k (unchanged). Cache misses 5.53B vs 6.00B (-8%)
  and migrations 198294 vs 221754 (-11%).
- EAS counters over 52 intervals: little total 8018, big total 10677,
  fallback total 10677 (fallback equals big in this build/output). Energy
  placement is active but trades some tail latency/RPS for lower migration
  and cache-miss counts.
- Verdict: EAS reduces churn but does not improve latency or throughput on
  this machine; the reason is partly that it runs on estimated, not real,
  energy costs. Confirmed by the clean rerun below, except that the original
  2108 us wake p99 did not reproduce under low load.

### Help-page correction before addition 6

`--virt-llc=2-8` only configures the partition size range. The p2dq help also
has `--virt-llc-enabled <bool>` (default `false`), so a launch with only
`--virt-llc=2-8` still reports `Single LLC detected - disabling multi-LLC
optimizations`. The first attempt was stopped before any benchmark ran; the
valid command is
`sudo scx_p2dq --virt-llc-enabled true --virt-llc=2-8 --stats 5`.

### Addition 6 aborted (p2dq_virtllc) — 2026-11-27

- With `--virt-llc-enabled true`, topology reported `split 1 LLC(s) into 4
  virtual LLCs with 2 cores each`. Despite that, p2dq also logged
  `Single LLC detected - disabling multi-LLC optimizations`; the two messages
  conflict, so the exact active path is uncertain.
- The batch produced wildly variable numbers (wake p99 31-14992 us,
  RPS 49-908, fio 184k-1400k IOPS). Sample counts collapsed in r3 and r5
  (566 and 563 samples vs 5631-9135 in the other runs), an early sign of
  starvation.
- At 20:05:53 the kernel watchdog disabled the scheduler:
  `sched_ext: p2dq_1.1.4... disabled (runnable task stall)`,
  `localsearch-3[50043] failed to run for 25.299s on CPU 8`. Stats end with
  `SCX_EV_DISPATCH_KEEP_LAST=68728`, `SCX_EV_BYPASS_DURATION=12706519`,
  and `SCX_EV_ENQ_SKIP_MIGRATION_DISABLED=3`.
- r5 (finished 20:06:03) straddled the watchdog disable, so its header
  `sched_ext=enabled` is misleading. All five rows are excluded from
  `p2dq_summary.csv` and archived in `results/p2dq_virtllc_invalid.csv`.
- Verdict: aggressive 4x2-core virtual-LLC partitioning is unsafe on this
  single-L3 hybrid laptop. This is a boundary/safety result, not a performance
  result; do not include it in median tables.

### Addition 6b result (p2dq_virtllc_safe) — done 2026-11-27

- 5 valid runs, no watchdog stall, scheduler still enabled afterwards.
  Topology split the LLC into 2 virtual LLCs of 4 cores each. Stats end
  normally (80 intervals, `wake prev` median 0, last DSQ `5647/165`).
- Results are highly unstable rather than better: wake p99 median 4456 us
  (150-6216) vs default 2006; request p99 17056 vs 11984 us; RPS 220
  (125-875) vs 239; fio 668k (354k-1197k) vs 609k.
- Cache misses 3.62B vs 6.00B (-40%) and migrations 85888 vs 221754 (-61%),
  but those "improvements" come with wild queueing swings, not usable
  latency/throughput gains. Sample counts vary 8803 vs 1259-3196, tracking
  the RPS collapse in the slow runs.
- Parser label was corrected to `config=virt-llc-4-8` for these rows so they
  cannot be confused with the excluded 4x2 config.
- Verdict: virtual-LLC partitioning on a single shared L3 is not useful here.
  The 4x2 form is unsafe; the 4-core form runs but produces unacceptable
  variance. Recommend excluding both from scheduler selection, retaining
  them only as topology boundary results.

### Addition 7 result (lavd_powersave) — done 2026-11-27

- 5 valid runs, no errors, stats in `results/lavd_powersave.stats`. Startup
  confirms `Powersave mode is enabled` and `Energy model won't be used for
  CPU preference order`; the internal table shows 100% powersave mode and
  ~26% cross-migrations at saturation.
- Wake p99 2006 us (2002-2006) vs lavd default 2046 (2002-2260) and
  `--performance` 2006. RPS 346 vs 349/349; hog bogo 15844 vs 15662/15676.
- Verdict: scheduler-side powersave mode does not reproduce the pinned
  result and is effectively equivalent to default/performance here. The OS
  governor remains `performance` in all cases, so this is a policy flag,
  not a CPU-frequency change.

### Preflight after suspend — 2026-11-28 (before addition 8)

User asked to re-verify environment after several s2idle suspend/resume cycles
(last resume 11:54:39 IST; lavd started 11:55:04 IST).

Identical to previous runs: kernel `7.3.5-2-cachyos`, `perf_event_paranoid=-1`,
governor `performance` on all 12 CPUs, platform profile `performance`,
`sched_ext` enabled with `lavd_1.1.4` and args
`--balanced --cpu-pref-order 0-7,8-11 --stats 5`,
`cpu_pref_order: "0-7,8-11"` confirmed in stats, 12 CPUs, niri running,
load average ~0.6, thermal zones ~20-58 C, max freq 4.8 GHz on P / 3.6 GHz
on E. Results CSVs intact.

Differences from the earlier campaign: battery is now **85% Charging** with
only `ADP1` online; the earlier baseline had battery **Full** with `ADP1` and
one USBC source online. Several suspend/resume cycles occurred. No scheduler-
relevant sysctl or governor drift was found. User chose to **wait for a
matching power state**; no benchmark was run. On resume of this experiment,
re-verify all items above and restart lavd with a fresh
`results/lavd_cpuorder.stats` so stats align with the measured batch.

Second preflight (12:18 IST): battery capacity is 100% but status is still
`Charging`, and only `ADP1` is online; both USBC sources are offline. The
earlier baseline was status `Full` with `ADP1` + `USBC000:001` online. Kernel,
governor, profile, paranoid, scheduler process/args, `cpu_pref_order`, niri,
load and thermals all still match. No benchmark was run.

Correction after user clarification: only the mains charger has ever been
connected. `ADP1` (`type=Mains`) is that charger. The
`ucsi-source-psy-USBC000:*` entries are USB Power Delivery "source" objects
from the laptop's UCSI controller, i.e. power advertised on USB-C ports by a
dock/monitor/hub/USB-C charger; they are not the AC adapter. Kernel logs show
`ucsi_acpi ... ucsi_handle_connector_change: GET_CONNECTOR_STATUS failed (-110)`
and `failed to re-enable notifications (-110)` after each resume, so the
earlier `USBC000:001 online=1` was likely stale UCSI state, not a real second
power source. The source-combination check is therefore relaxed: require only
`ADP1 online=1` plus battery `Full`. Current remaining blocker is
`BAT0/status=Charging` at 100%; wait for `Full`, then rerun preflight and
restart lavd with a fresh stats file.

Final preflight (12:44 IST): `ADP1 online=1`, `BAT0 capacity=100`,
`BAT0 status=Full`, `power_now=0`; kernel, paranoid `-1`, all 12 governors
`performance`, platform profile `performance`, load ~0.03-0.09 all match.
`sched_ext` is currently `disabled` (lavd was stopped), so the scheduler must
be relaunched with a fresh `lavd_cpuorder.stats` before benchmark 8.

### Addition 8 result (lavd_cpuorder) — done 2026-11-28

- 5 valid runs, no errors, fresh stats after the final preflight. Startup
  confirms `balanced: true` and `cpu_pref_order: "0-7,8-11"`.
- Wake p99 2002 us (2002-2006) vs default 2046, performance 2006,
  powersave 2006, no-core-compaction 2002. RPS 345 vs 342-349; hog bogo
  15816 vs 15662-15844.
- Verdict: explicit P-core-first preference under balanced mode does not
  reproduce the pinned result (999 us). Together with additions 7 and the
  earlier power-mode control, this confirms the pinned gain comes from hard
  foreground placement on P-cores, not from lavd's placement policy flags.

### Protocol caveat — load average checks

Uptime/load average was checked at the original preflight, experiment 1, the
rusty switch, and the final post-resume preflight, but **not before every
intermediate scheduler switch**. In those cases I verified state/ops/process,
fresh stats, `perf_event_paranoid`, all 12 governors, platform profile, power
state, and low-activity assumptions, but did not record `uptime`.

One concrete value worth retaining: at the rusty switch (19:01:16) load
average was `0.12 / 1.02 / 3.04`, higher than the `0.36 / 0.10 / 0.10` seen
at experiment 1 and `0.03 / 0.04 / 0.09` at the final preflight. The 15-minute
value likely reflects the just-finished prior batch. I am adding `uptime` to
the standard pre-switch checklist for all remaining work and will flag the
rusty comparison with this caveat during consolidation.

### Protocol rule (user instruction, 2026-11-28)

Before **every** benchmark batch, record `uptime` alongside the existing checks
(kernel, `sched_ext` state/ops, process args, fresh stats, `perf_event_paranoid`,
all 12 governors, platform profile, power source/battery, GUI/niri, results
CSVs). The assistant checks `uptime` itself immediately after the user
confirms the scheduler is active; the user does not need to report it. If the
1-minute load average is materially above the established idle baseline
(~0.1-0.4), wait for it to settle before starting. **Only the 1-minute value
is the gate**; 5- and 15-minute values are recorded as context but do not
block a run. This rule applies to all remaining and any repeated runs.

Re-run triage for perfect consistency (based on recorded enable/disable times):

- **Must re-run:** `rusty_nolb` (explicit 1-min load 1.02 / 15-min 3.04),
  `bpfland_nosmt`, `p2dq_interactive`, `p2dq_eas`, `lavd_nopreempt` — all
  started within seconds/minutes of the previous batch with no load check.
- **Re-run only for a strict audit trail:** `lavd_powersave` (no load check,
  but ~55 min idle before launch makes low load likely) and
  `p2dq_virtllc_safe` (no load check after a watchdog crash; already excluded
  from selection, so only relevant if reported as boundary data).
- **Clean / keep:** `eevdfhybrid` (load 0.36/0.10/0.10) and `lavd_cpuorder`
  (final preflight 0.03/0.04/0.09).
- The original Stage 1-4 baselines predate this rule; repeating the whole
  campaign would be needed for literally identical protocol. Recommend
  flagging them as legacy-protocol reference data rather than re-running all
  of them unless the final report requires it.

### Addition 9 provisional result (lavd_nopreempt) — 2026-11-28

- 5 valid runs, no errors, stats confirm `no_preemption: true`.
- Wake p99 2006 us (2006-2010), RPS 337, hog bogo 15074. Compared with
  default/performance/cpu-order (2002-2046 us, RPS 345-349, hog bogo
  15662-15816), disabling preemption gives no latency gain and costs ~3-4%
  throughput and hog progress.
- **Provisional only:** no pre-run load check, and post-run load was
  `13.08 / 10.23 / 5.49`. Marked for re-run under the new protocol.
  **Superseded by the clean rerun below; the throughput/hog loss was a
  high-load artifact.**

### Re-run queue (must-rerun cases, in order)

All use fresh stats files and distinct result labels so original rows are
preserved. Assistant checks `uptime` itself after each scheduler start and
waits for 1-minute load <= ~0.4 before launching the batch.

1. `sudo scx_rusty --no-load-balance --stats 5 > results/rusty_nolb_rerun.stats 2>&1`
   -> `run_labeled_rusty_batch.sh rusty_nolb_rerun`
2. `sudo scx_bpfland --disable-smt --stats 5 > results/bpfland_nosmt_rerun.stats 2>&1`
   -> `run_short_batch.sh bpfland_nosmt_rerun 6 12`
3. `sudo scx_p2dq -r 50 --wakeup-preemption -y --stats 5 > results/p2dq_interactive_rerun.stats 2>&1`
   -> `run_p2dq_batch.sh p2dq_interactive_rerun`
4. `sudo scx_p2dq --enable-eas true --stats 5 > results/p2dq_eas_rerun.stats 2>&1`
   -> `run_p2dq_batch.sh p2dq_eas_rerun`
5. `sudo scx_lavd --no-preemption --stats 5 > results/lavd_nopreempt_rerun.stats 2>&1`
   -> `run_short_batch.sh lavd_nopreempt_rerun 12`

Conditional / strict-audit only: `lavd_powersave` and `p2dq_virtllc_safe`.
Clean / keep: `eevdfhybrid`, `lavd_cpuorder`. Legacy protocol: Stage 1-4
baselines.

Precheck 13:04 IST before rerun 1: 1-min load **0.16** (clean), 5-min 3.02,
15-min 3.73; no benchmark/stress processes; scheduler still
`scx_lavd --no-preemption`; power/env all match. User corrected the gate to
1-minute load only; the 5/15-minute values are context. Continued waiting
because the 1-minute value was still above ~0.4 (0.43 at 13:07, 0.68 at
13:16). At 13:21:34 the 1-minute load reached **0.19**, so the gate is clean
and rerun 1 may start; 5/15-minute values (0.52/1.52) remain context only.

Rerun 1 precheck (13:26:39): 1-min load **0.13**, no bench processes,
`scx_rusty --no-load-balance --stats 5` active with fresh stats, single
`DOM[00] mask=fff`, all env values matching. Batch launched under label
`rusty_nolb_rerun`.

### Rerun 1 result (rusty_nolb_rerun) — clean protocol

- 5 valid runs, no errors, fresh stats. Internal `mig=0` in all 54 intervals
  again, so rusty's load balancer is definitely disabled.
- Median events/s **9152** (9029-9304) vs original no-LB 9300, rusty default
  9278, kernel EEVDF 9304. About 1.4% below default under clean load.
- Median perf cpu-migrations **6465** (6016-7221) vs original no-LB 4322 and
  rusty default 6228. The earlier apparent 31% reduction did **not**
  reproduce; clean no-LB is essentially the same as default.
- Jain 0.9997 vs default 0.9998; hog bogo 17400 vs 17340 default. Fairness
  and hog progress unchanged.
- Revised verdict: `--no-load-balance` disables rusty's own balancer
  (internal `mig=0`) but does not reduce total perf migrations or improve
  throughput/fairness on this hybrid laptop. The original migration reduction
  was caused by the elevated-load precondition. Desktop result remains valid
  for that machine.

Load gate after rerun 1: waited automatically (1-min values 11.68 -> 2.80 ->
1.09 -> 0.40); clean at 13:34:25. Ready for rerun 2.

Rerun 2 precheck (13:36:42): 1-min load **0.33**, no bench processes,
`scx_bpfland --disable-smt --stats 5` active, startup confirms `SMT off`,
fresh stats, all env values matching. Batch launched under label
`bpfland_nosmt_rerun` for 6 and 12 hogs.

### Rerun 2 result (bpfland_nosmt_rerun) — clean protocol

- 10 valid runs, no errors, fresh stats (109 intervals, `d` median 2891,
  `s` median 382, `s>0` in 90 intervals).
- 6 hogs: wake p99 **156 us** (154-158) vs original 154, default 164;
  RPS **550** vs original 530, default 493. Mid-load gain reproduced.
- 12 hogs: wake p99 median **18 us**, raw values `20/9/8/18/997` — still
  bimodal with one ~1 ms outlier (original had two). RPS 339 vs default 340.
- Verdict: original conclusion stands under clean load. SMT-off helps at
  6 hogs but does not reliably remove saturation tails.

Load gate after rerun 2: waited automatically (1-min 10.97 -> 3.05 -> 1.26
-> 0.46 -> 0.30); clean at 13:48:30. Ready for rerun 3.

Rerun 3 precheck (13:52:40): 1-min load **0.23**, no bench processes,
`scx_p2dq -r 50 --wakeup-preemption -y --stats 5` active with fresh stats,
all env values matching. Batch launched under label
`p2dq_interactive_rerun`.

### Rerun 3 result (p2dq_interactive_rerun) — clean protocol

- 5 valid runs, no errors, fresh stats (49 intervals, `wake prev` still 0
  throughout, last `enq llc=852`).
- Wake p99 2006 us (2006-2010), identical to default and original
  interactive; request p99 12016 vs default 11984; RPS 237 vs 239;
  fio 603k vs 609k; migrations 216517 vs 221754 default.
- Verdict: unchanged from original. Interactive ratio/sticky/wakeup
  preemption remains equivalent to default and worse than `--deadline`.

Load gate after rerun 3: waited automatically (1-min 18.54 -> 5.51 -> 2.32
-> 1.27 -> 0.46 -> 0.34); clean at 14:01:44. Ready for rerun 4.

Rerun 4 precheck (14:09:51): 1-min load **0.02**, no bench processes,
`scx_p2dq --enable-eas true --stats 5` active with fresh stats and live
`EAS little/big/fallback` counters, all env values matching. Batch launched
under label `p2dq_eas_rerun`.

### Rerun 4 result (p2dq_eas_rerun) — clean protocol

- 5 valid runs, no errors, fresh stats (51 intervals; `EAS little` total 9813,
  `big` 12362, `fallback` 12362 — the emitted big/fallback equality is the
  same output quirk seen originally).
- Wake p99 **2014 us** (2010-2042) vs original EAS 2108 and default 2006;
  request p99 11920 vs default 11984; RPS 236 vs 239. The original tail
  penalty was load/order-sensitive and did not reproduce.
- fio 617k vs default 609k; cache misses 5.62B vs default 6.00B (-6.3%);
  migrations 204269 vs 221754 (-7.9%). The churn reduction reproduces.
- Verdict: unchanged overall — EAS lowers cache/migration churn but gives no
  wake/request latency or RPS gain under clean low load either.

Load gate after rerun 4: waited automatically (1-min 16.67 -> 4.09 -> 1.98
-> 0.76 -> 0.36); clean at 14:18:16. Ready for rerun 5.

Rerun 5 precheck (14:22:38): 1-min load **0.22**, no bench processes,
`scx_lavd --no-preemption --stats 5` active with fresh stats (`no_preemption:
true`), all env values matching. Batch launched under label
`lavd_nopreempt_rerun`.

### Rerun 5 result (lavd_nopreempt_rerun) — clean protocol

- 5 valid runs, no errors, fresh stats with `no_preemption: true`. The stats
  table still reports `# PREEMPT` events, so the flag is a policy change, not
  a literal zero-preemption mode.
- Wake p99 **2006 us** (2002-2006) vs default 2046, performance 2006,
  powersave 2006, cpu-order 2002. No latency gain.
- RPS **352** (351-353) vs default 349; hog bogo **15811** (15703-15854) vs
  default 15662. The original 337/15074 penalty was a high-load artifact;
  clean no-preemption is neutral-to-slightly-better on throughput.
- Verdict: supersedes the provisional result. `--no-preemption` does not
  improve wake tail latency; it also does not cost throughput under clean
  low-load conditions. Still far from the pinned foreground result (999 us).
- Post-run load was `12.34 / 8.39 / 6.22`; no further benchmark is planned.

### Final consolidation — 2026-11-28

All laptop results, including the five clean-protocol reruns and the excluded
virtual-LLC boundary cases, are consolidated in `LAPTOP_FINAL_RESULTS.md`. It
records the exact baseline wording, hardware/GUI/governor/power/paranoid
protocol, stats coverage and deviations, median/range tables for every
workload, rerun-driven verdict changes, exclusions, and selection guidance.

### Combined results folder — 2026-11-28

Created `/home/kartikey/p20/final_results/` as a flat copy of both result
folders: 957 laptop files + 917 desktop files = 1874 result files, plus
`README.md` and `manifest.csv` (1876 files total). The four colliding basenames
(`sweep_summary.csv`, `rusty_summary.csv`, `p2dq_summary.csv`,
`rusty_nolb.stats`) were copied as `laptop_*` / `desktop_*`; all other names are
unchanged. Originals were not modified. Verified: 0 duplicate basenames, all
1874 source/destination SHA-256 pairs match after stopping the still-active
lavd scheduler that was appending to `lavd_nopreempt_rerun.stats`.

### Cross-machine analysis — 2026-11-28

Created `scripts/analyze_final.py`, adapted from the existing desktop
`Desktop project folder/scripts/analyze.py` (same summary/median/plot approach,
redirected to `final_results/`). It prefers clean laptop reruns over originals,
normalizes desktop fio `k` IOPS to raw IOPS, and marks boundary rows in
`selection_status`. Outputs: `final_results/consolidated_all.csv` (470 rows:
441 included, 22 long-run perf-counter-invalid, 7 virtual-LLC boundary) and 8
plots in `final_results/plots/`.

Final cross-machine write-up is `FINAL_REPORT.md`, covering both machines,
all workloads, exclusions, and selection guidance. The detailed laptop-only
report remains `LAPTOP_FINAL_RESULTS.md`.

### Research paper first draft — 2026-12-05

Created `paper/paper.tex`, a generic IEEE-like LaTeX draft targeted at 4--6 pages.
After reviewing `Reference-pi-boot.pdf`, the front matter was restyled to match
it: one-column centered title with subtitle, five authors in a 3+2 grid with
per-author affiliation and placeholder email, narrow centered abstract,
Contents starting on page 1, running headers, and a two-column body from
page 2. Numeric content is unchanged. References are real web
sources on sched\_ext, EEVDF, schedulers, tools, and fairness. Numeric claims
were cross-checked against `FINAL_REPORT.md` and the combined CSVs. The TeX
toolchain was subsequently available, so `paper.pdf` was compiled successfully
(first at 6 pages, then at 5 pages after the reference-style front-matter
revision). After the user installed
`texlive-binextra`, `latexmk -pdf paper.tex` was verified and reproduced the
5-page PDF. A follow-up tweak increased the vertical space between the two author
rows and extended the running-header rule to the full page width while keeping
the header text at the margins. On Arch/CachyOS, `latexmk` is not a standalone
package; it is provided by `texlive-binextra`. `paper/README.md` records the
package names and compile commands. A later revision changed the left running
header to `Sched_ext schedulers vs EEVDF`, removed the right header, and fixed
all Overfull hbox warnings (including the 3.1 GPU-study item) by shortening
option strings and setting `\emergencystretch=3em` with `\tolerance=1500`,
replacing the earlier forced line breaks that produced ugly word spacing. The
compiled PDF remains 5 pages with 0 overfull boxes.

### Tier B laptop preflight failure — 2026-12-08

Before starting the short-slice EEVDF campaign, the 1-minute load gate was clean
(0.21) and no scheduler or benchmark process was running, but the environment
no longer matched the earlier campaign: governor was `powersave` on all 12 CPUs,
platform profile was `balanced`, and `perf_event_paranoid` was `2` (earlier:
`performance`, `performance`, `-1`). No Tier B benchmark was started. Awaiting
restoration of the original governor/profile/paranoid before proceeding.

Preflight passed at 22:22:27 after the user restored the three settings:
1-min load **0.23**, no scheduler/benchmark processes, `sched_ext=disabled`,
`ADP1 online`, battery `Full`, governor `performance` x12, profile `performance`,
paranoid `-1`. Started the first laptop Tier B batch: 10 repeats at 12 hogs for
EEVDF default plus short slices 100/500/1000 us using `tools/set_slice`. Labels
`eevdf_stat10`, `eevdf_slice100`, `eevdf_slice500`, `eevdf_slice1000`.

The default batch completed (10 valid runs). The 100 us batch stopped after
r6 because schbench printed `Failed to parse /proc/.../schedstat` and returned
non-zero, although the run output was complete. `run_slice.sh` was changed to
tolerate that schbench exit status; `run_slice_batch.sh` gained `START_REP`.
After the load gate settled again (0.17 at 22:39), the 100 us batch resumed at
r7, followed by the full 500 and 1000 us batches.

### Tier B laptop short-slice EEVDF result — 2026-12-08

All four groups have 10 valid runs at 12 hogs. Median wake p99 (range):
EEVDF default 1804 us (1766-1834), 100 us 2260 (2228-2308),
500 us 1730 (1662-2116), 1000 us 2002 (1918-2172).
Bootstrap median-ratio vs default: 100 us 1.248 [1.225,1.270],
500 us 0.961 [0.932,1.100], 1000 us 1.112 [1.094,1.150].
Exact Mann-Whitney p: 100 us 1.08e-5, 500 us 0.48, 1000 us 1.08e-5;
Cliff's delta -1.0, 0.2, -1.0 respectively. Request p99 and RPS are much worse
for all short slices (e.g. 100 us request p99 39232 vs 18752, RPS 121 vs 173).
Verdict: tuning EEVDF foreground slices does not reproduce bpfland's 9 us tail;
100 and 1000 us actively hurt wake latency, 500 us is wake-neutral but hurts
request latency and throughput. This strengthens the bpfland result, but the
bpfland side still needs the planned 10-repeat confirmation.

Added `scripts/compare_runs.py` for exact Mann-Whitney, Cliff's delta, and
bootstrap median-ratio intervals. Regenerated p2dq plots after fixing the
scheduler/config group-by bug.

Bpfland 10-repeat precheck at 23:10:02: 1-min load **0.39**, no bench
processes, `sched_ext=enabled`, `ops=bpfland_1.1.4`, process
`scx_bpfland --stats 5`, fresh stats file, environment matching (`performance`
x12, profile `performance`, paranoid `-1`, AC online, battery Full). Started
`bpfland_stat10` batch at 12 hogs.

### Bpfland 10-repeat result at 12 hogs — 2026-12-08

Raw wake p99 values: `9, 9, 999, 999, 9, 999, 999, 13, 10, 999`. Median
**506 us** (9-999), not the earlier 9 us; 6/10 runs are near the ~1 ms bucket.
p99.9 is 1003 us (1001-1005). Request p99 10336 vs EEVDF default 18752;
RPS 336 vs 173; hog bogo 15876 vs EEVDF 16243 (~2.3% lower); scx CPU overhead
reported as 0.0%. Exact Mann-Whitney vs EEVDF default: U=0, p=1.08e-5,
Cliff's delta 1.0 (all bpfland runs beat all EEVDF runs), but bootstrap median
ratio 0.280 with CI [0.005, 0.557] because of the bimodality. This is a material
correction to the earlier headline: bpfland still beats EEVDF at 12 hogs, but
the wake tail is bimodal around a ~1 ms resolution/bucket effect. The paper
must report both modes and use the second latency tool and sample counts.

After the load gate settled again (0.24 at 23:22), continued with bpfland
10-repeat batches at 6 and 24 hogs under the same `bpfland_stat10` label.

Bpfland 10-repeat results at 6/24 hogs: 6-hog wake p99 median 154 us
(153-157), RPS 494, p99.9 183; stable. 24-hog wake p99 is exactly **1003 us in
all 10 runs**, p99.9 1005-1007, RPS 225, hog bogo 16198 — a pure bucket/resolution
plateau, consistent with the review's concern. Need clean EEVDF 10-repeat
controls at 6 and 24 hogs before comparing; old 5-run baselines remain as
legacy-protocol reference data.

### Pause state — 23:42 IST 2026-12-08

User asked to stop for the day and resume tomorrow. No further benchmark was
started. Current state at pause: `sched_ext=disabled`, no `scx_*` process, no
benchmark/stress processes; load average `0.59 / 5.97 / 9.41`; governor
`performance` x12, platform profile `performance`, `perf_event_paranoid=-1`,
AC online, battery `Full`.

Completed so far in Tier B on the laptop:
- EEVDF default + 100/500/1000 us short slices, 10 repeats at 12 hogs.
- bpfland, 10 repeats at 6/12/24 hogs (`bpfland_stat10`).

Pending tomorrow, in order:
1. Recheck uptime/environment. Since `sched_ext` is already disabled, run clean
   EEVDF 10-repeat controls at 6 and 24 hogs:
   `REPS=10 ./scripts/run_sweep_reps.sh eevdf_stat10 6 24`.
2. Compare EEVDF vs bpfland at all three load levels with bootstrap CIs and
   exact Mann-Whitney tests.
3. Second latency tool cross-check (`runqlat` / `perf sched timehist`) — needs
   user-run sudo.
4. Imbalanced rusty workload, then laptop C-state/energy/GPU checks where
   applicable.
5. Desktop experiments remain untouched; see `DESKTOP_TIER_B_PLAN.md`.

### Resume 2026-12-09

At 18:57 battery was 100% but `Charging`; waited for the matching state. The
user interrupted the wait and asked to continue twice; by 19:27 the battery was
`Full` with `power_now=0`, so the state matched. Precheck at 19:27:10: load
**0.36**, `sched_ext=disabled`, no scheduler/benchmark processes, governor
`performance` x12, profile `performance`, paranoid `-1`, AC online, battery Full.
Started `REPS=10 ./scripts/run_sweep_reps.sh eevdf_stat10 6 24`.

Clean 10-repeat EEVDF vs bpfland comparison (wake p99 median, range):

| hogs | EEVDF | bpfland | bootstrap ratio CI | p | interpretation |
|---:|---:|---:|---:|---:|---|
| 6 | 10 (10-13) | 154 (153-157) | 14.0-15.5x | 1.08e-5 | clear regression |
| 12 | 1804 (1766-1834) | 506 (9-999) | 0.005-0.557x | 1.08e-5 | win but bimodal |
| 24 | 3212 (3204-3212) | 1003 (1003-1003) | 0.312-0.313x | 1.08e-5 | win but bucket plateau |

Request p99/RPS at 6/12/24: EEVDF 4952/18752/25600 and 543/173/163;
bpfland 5408/10336/15168 and 494/336/225. Hog progress cost is ~1.3%, 2.3%,
1.7% respectively. The paper must replace the unconditional bpfland claim with
this load-dependent trade-off and report the 12-hog bimodality and 24-hog bucket.

Prepared the imbalanced rusty workload: `scripts/run_imbalanced_rusty.sh`,
`scripts/run_imbalanced_batch.sh`, `scripts/parse_imbalanced_rusty.py`, with
12 single-CPU stress-ng tasks using fixed methods matrixprod/prime/fft (4 each),
perf counters, and per-PID `/proc/<pid>/schedstat` CPU-time sampling for Jain's
index. A warm-up and r1 EEVDF run validated the scripts; parser now sums split
Intel cache-miss counters and stress-ng bogo-ops. After the load gate settled
(0.18 at 19:52), EEVDF imbalanced r2-r10 were started under `eevdf_imbal`.

The first imbalanced design used equal 30 s runtimes with different stress-ng
methods, which produced Jain=1.0 on CPU time — the methods differ in work done,
not CPU share. The workload was changed to mixed runtimes: 4x30 s matrixprod,
4x15 s prime, 4x8 s fft. The schedstat sampler also had to include stress-ng
worker children, not just parent PIDs; otherwise CPU time did not advance.
Validation run now gives Jain 0.768, confirming real CPU-time imbalance. The
earlier equal-runtime rows were discarded; EEVDF r1 was rerun with the fixed
workload and r2-r10 are being rerun under `eevdf_imbal`.
Next: ask the user to start rusty and remount tracefs for the perf/runqlat
cross-check.

Fixed-workload EEVDF imbalanced baseline: 10 valid runs, Jain on CPU time
0.7675 (0.7675-0.7678), perf migrations 1114 (970-4795), context switches
25520, cache misses 35.6M, hog bogo 22570. The workload is now genuinely
imbalanced and stable across repeats.

Rusty imbalanced precheck at 20:28:00: 1-min load **0.40**, no bench processes,
`sched_ext=enabled`, `ops=rusty_1.1.4`, process `scx_rusty --stats 5`, fresh
stats with single `DOM[00] mask=fff`, tracefs mode now 755, environment matching
(performance x12, profile performance, paranoid -1, AC online, battery Full).
Started `REPS=10 ./scripts/run_imbalanced_batch.sh rusty_imbal`.

Imbalanced rusty result (10 vs 10): Jain on CPU time 0.7677 vs EEVDF 0.7675
(p=0.075, no meaningful fairness gain), hog bogo 21880 vs 22570 (p=0.089,
slightly worse), perf migrations 4877 vs 1114 (p=1.3e-4, ~4.4x more),
cache misses 30.8M vs 35.6M (p=0.0089, lower). Internal rusty stats still show
`mig=0` in all intervals with this build even in default mode, so perf
migrations are not a clean counter of rusty's own load balancer here. The
imbalanced workload does not produce a rusty benefit on the hybrid laptop.

Rusty no-LB precheck at 20:41:47: 1-min load **0.21**, no bench processes,
`sched_ext=enabled`, `ops=rusty_1.1.4`, process
`scx_rusty --no-load-balance --stats 5`, fresh stats, environment matching.
Started `REPS=10 ./scripts/run_imbalanced_batch.sh rusty_imbal_nolb`.

Imbalanced rusty no-LB result (10 vs 10 EEVDF): Jain 0.7676 vs 0.7675
(p=0.63), hog bogo 22450 vs 22570 (p=0.22), perf migrations 5393 vs 1114
(p=2.2e-5), cache misses 31.9M vs 35.6M (p=0.015). Internal stats still show
`mig=0` in all 98 intervals even in default rusty, so perf migrations remain
non-diagnostic for rusty's own balancer on this build. Neither rusty variant
improves fairness or throughput on the imbalanced laptop workload.

Second latency-tool cross-check is still pending. `perf sched record` still
fails because trace event files are mode 640 root:root despite tracefs remount;
runqlat also needs root. This requires the user to run the tool with sudo during
a benchmark (or grant broader trace access).

After the user ran `sudo chmod -R a+r /sys/kernel/tracing/events/sched` and
stopped rusty, `perf sched record` succeeded but `perf sched timehist` reported
`incompatible file format`, so the cross-check moved to `runqlat`. EEVDF
cross-check completed at 21:10 with overlapping `runqlat 1` capture:
schbench wake p99 1830 us (1818-1854), p99.9 2540; runqlat captured 530,838
events, bucketed p99 ~4095 us, with 33% of events in the 1024-2047 us bucket.
This supports an ms-scale latency plateau, though runqlat includes all tasks.

### Pause state — 21:18 IST 2026-12-09

User asked to stop here and continue later. No further benchmark was started.
Current state at pause: `sched_ext=disabled`, no `scx_*` process, no `runqlat`
process, no benchmark/stress processes; load `0.17 / 1.81 / 2.58`; governor
`performance` x12, profile `performance`, paranoid `-1`, AC online, battery
`Full`. Files present: `results/runqlat_eevdf.txt`; no
`results/runqlat_bpfland.txt` or `results/bpfland_xcheck.stats` yet.

Pending in order:
1. User starts `timeout 240 sudo runqlat 1 > ~/p20/results/runqlat_bpfland.txt`
   and `sudo scx_bpfland --stats 5 > ~/p20/results/bpfland_xcheck.stats 2>&1`;
   then run the overlapping 5-repeat bpfland sweep under `bpfland_xcheck`.
2. Compare runqlat buckets with schbench p99/p99.9 for EEVDF and bpfland.
3. Laptop C-state, RAPL energy, and GPU reanalysis where applicable.
4. Rebuild the paper with all Tier A fixes plus the new laptop results.
5. Desktop experiments remain deferred; see `DESKTOP_TIER_B_PLAN.md`.

### Resume 2026-12-11 — bpfland runqlat cross-check

Rechecked at 18:22/18:23: load gate clean (0.14), `sched_ext=disabled`,
environment matching. Asked user to start `runqlat` and bpfland; verified at
19:56:28: load 0.22, `runqlat 1` running, `scx_bpfland --stats 5` active with
fresh `bpfland_xcheck.stats`, environment matching. Launched overlapping
5-repeat 12-hog sweep under `bpfland_xcheck`.

Second-tool cross-check result: EEVDF runqlat n=530838, bucketed p50 31 us,
p90 2047, p99 4095, p99.9 16383; bpfland runqlat n=542302, p50 511, p90 1023,
p99 2047, p99.9 8191. Both show ms-scale buckets, but bpfland shifts the bulk
from EEVDF's 1024-2047 us bucket (33.3%) to 512-1023 us (40.4%). Overlapping
schbench: EEVDF wake p99 1830 us (1818-1854), bpfland 1001 us (10-1001), again
bimodal. The independent tool supports the direction and the ~1 ms bucket
concern. RAPL energy counters (`power/energy-pkg/`, `energy-cores/`) work here
without sudo; C-state limiting needs a reboot with `intel_idle.max_cstate=1`
because `/sys/module/intel_idle/parameters/max_cstate` is read-only.

User chose energy measurements before C-state work. Prepared `scripts/run_energy.sh`,
`scripts/run_energy_batch.sh`, `scripts/parse_energy.py` to run the mixed
compile+fio+schbench workload with RAPL `power/energy-pkg/` and `energy-cores/`.
Precheck at 20:15:50: load 0.22, p2dq active with fresh
`p2dq_energy_default.stats`, environment matching. Started 10-repeat batch
under `p2dq_energy_default`.

p2dq default energy baseline (10 runs): wake p99 2348 us, request p99 13070,
RPS 225, package energy 194.1 J, core energy 938.9 J over 30 s. Load rose to
19.31 after the batch; waiting for the gate before the EAS control.

EAS precheck on 2026-12-16 at 14:34/14:40: user asked to verify the environment
after the multi-day gap. `sched_ext=enabled`, `ops=p2dq_1.1.4`, process
`scx_p2dq --enable-eas true --stats 5`, fresh stats with live
`EAS little/big/fallback 2/0/0`; load started at 1.68 and was gated down to 0.29.
Governor `performance` x12, profile `performance`, paranoid `-1`, AC online,
battery 100%/Full, no benchmark processes, RAPL counter working. Started
`REPS=10 ./scripts/run_energy_batch.sh p2dq_energy_eas`.

p2dq EAS energy result (10 vs 10): package energy **165.6 J vs 194.1 J**
(-14.7%, p=1.08e-5), core energy **920 J vs 938.9 J** (-2.0%, p=1.08e-5),
wake p99 2452 vs 2348 us (p=0.22), request p99 13040 vs 13070 (p=0.80),
RPS 223 vs 225 (p=0.063). This is a real energy gain even though EAS uses
frequency-based estimates and gives no latency/throughput benefit on this
workload. The paper must report energy rather than claiming only churn reduction.

Lavd performance energy precheck at 15:02:52: load 0.26, `scx_lavd --performance`
active with fresh stats (`performance: true`), environment matching. Started
10-repeat batch under `lavd_energy_perf`.

Lavd performance energy baseline: wake p99 2006 us, request p99 8416, RPS 364,
package energy 194.9 J, core energy 951.1 J. Waiting for load gate before
`--powersave`.

Lavd powersave precheck at 16:01/16:03: `scx_lavd --powersave --stats 5` active
with fresh stats (`Powersave mode is enabled`), load gated to 0.26, environment
matching. Started 10-repeat batch under `lavd_energy_powersave`.

Lavd powersave vs performance (10 vs 10): package energy 194.4 vs 194.9 J
(p=0.48), core energy 950.4 vs 951.1 J (p=0.075), wake p99 2010 vs 2006 us
(p=0.39), request p99 8464 vs 8416 (p=0.91), RPS 363 vs 364 (p=0.14). No
meaningful power or performance difference, consistent with the earlier
scheduler-flag result. Energy work is complete; C-state and GPU reanalysis
remain before the paper rebuild.

### Paper rebuild — 2026-12-16

User chose to rebuild the paper now and defer C-state/GPU. `paper/paper.tex` was
rewritten with all Tier A review fixes: Introduction instead of Project
Definition, Index Terms, no TOC, centered title/subtitle and 3+2 author grid,
contributions list, benchmark definitions, run-order/protocol caveats, gated vs
ungated data, h/w setup, enabling steps, updated abstract, selection table,
exclusion discussion, related work (ASA, ghOSt, Wasted Cores), threats to
validity, limitations, future work, and AI disclosure naming OpenCode (Hy4
flash Free) at roughly 70/30 scripting/measurements vs editing. New results
included: ten-repeat sweep and bimodality, short-slice EEVDF, imbalanced rusty,
runqlat cross-check, p2dq EAS energy, lavd power-mode energy, and desktop GPU
`nogpu` control. Fixed the p2dq plot group-by bug and regenerated all plots.
Compiled with `latexmk -pdf paper.tex`: 5 pages, 0 overfull boxes, no LaTeX
errors.

The combined `final_results/` folder was refreshed: 2749 result files, with the
original four collision names still handled by `laptop_*`/`desktop_*` prefixes;
manifest and README updated. Desktop Tier B remains in `DESKTOP_TIER_B_PLAN.md`;
C-state and Nsight/GPU work are documented as limitations/future work.


