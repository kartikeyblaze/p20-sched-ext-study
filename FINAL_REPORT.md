# P20 sched_ext final cross-machine report — three machines (updated 2026-12-24)

## 1. Executive summary

Three machines ran the same general protocol, each on **EEVDF as shipped in
linux-cachyos** (CachyOS patch set, Clang LTO + AutoFDO + Propeller) as its
baseline; shortened below to **kernel EEVDF**. `scx_eevdf` is a separate
framework control, not the baseline. Machines 1 and 2 used `7.3.5-2-cachyos`
and `scx-scheds 1.1.4`; machine 3 used `7.3.9-1-cachyos` and `scx-scheds 1.1.5`
(cosmos `1.1.8`).

| Machine | CPU / topology | Kernel / scx | GPU / GUI |
|---|---|---|---|
| Desktop 1 (`desktop3600`) | Ryzen 5 3600, Zen 2, 6c/12t, **2× L3 (2 CCX)** | `7.3.5-2-cachyos` / `1.1.4` | RTX 2070 Super (NVML/nvcc), Hyprland |
| Laptop 2 (`laptop210H`) | Core 5 210H, hybrid 4P+4E, 12t, 1× L3 12 MiB | `7.3.5-2-cachyos` / `1.1.4` | Intel iGPU only, niri |
| Desktop 3 (`desktop5600X`) | Ryzen 5 5600X, Zen 3, 6c/12t, **1× L3 32 MiB (1 CCX)** | `7.3.9-1-cachyos` / `1.1.5` | RX 6800 XT (AMD/Mesa, no NVML), Hyprland |

| Finding | Desktop 3600 | Laptop 210H | Desktop 5600X | Verdict |
|---|---|---|---|---|
| bpfland wake p99 @12 hogs | 1814 → **1005 µs** | 1794 → **5/10 at 9–13 µs, 5/10 at ~999 µs** | 1912 → **209 µs** (stable) | Positive at 12 hogs on all three; laptop mode split 50/50 (Wilson 24%–76%) |
| bpfland wake p99 @24 hogs | 3220 → **1007 µs** | 3212 → **1003 µs** | 3212 → **5896 µs** | **New negative boundary condition** on 5600X/1.1.5 under overload |
| bpfland @6 hogs | 7 → 10 µs (neutral) | 10 → **154–164 µs** | 5 → 6 µs (near-neutral) | Mid-load regression is hybrid-specific |
| Best tail @12/24 hogs | bpfland 1005 / 1007 µs | bpfland 9 / 1003; lavd P-pinned **999 / 2996 µs** | **lavd default 13 / 11 µs** (RPS 330 / 319) | lavd default dominates the single-CCX desktop |
| `scx_eevdf` framework control | not run | 2932 / 5624 µs @12/24 | 3916 / **5640 µs** @12/24 | Consistent ~2×/1.75× framework penalty at saturation |
| rusty uniform / imbalanced | null, ~37× migrations | null, ~21× migrations | null, ~86× migrations; `--no-load-balance` neutral | No throughput/fairness benefit on any machine |
| p2dq default | wake p99 1630 → **10352 µs** | 1878 → 2006 µs (near-neutral wake) | 1622 → 1994 µs (near-neutral wake) | Severe regression is dual-CCX specific |
| p2dq `--deadline` | wake 2964; req 10896; RPS 278 | wake 2022; req **9584**; RPS 260 | wake 2002; req **10450**; RPS 245 | Best p2dq config on all three; wake still ≥ EEVDF |
| NPB BT.A 4 ranks | all default sched_ext ~40% slower; `-m all` restores EEVDF | not run | **no penalty** (all match EEVDF) | Dual-CCX low-rank placement effect, not framework overhead |
| GPU / cosmos | CUDA frame p99 14.11 → **9.72 ms**; glmark 20870 → **22847** | N/A (iGPU) | glmark 5517 → **967 FPS (−82%)** | Cosmos polarity depends on GPU/driver stack |
| RAPL energy | not measured | EAS 165.6 J vs p2dq default 194.1 J (−14.7%); no EEVDF laptop energy row | all schedulers ~328–329 J vs 329.3 J | No measured energy advantage over EEVDF; runs not interleaved, 30 s fixed windows |

There is no universal winner. Tail latency, throughput, I/O, fairness, energy,
GPU behavior, and low-rank MPI rank differently across topologies, kernel/version
combinations, and workload shapes.

---

## 2. Machines, protocol, and comparability

- **Repeats:** 1 discarded warm-up + 5 repeats (Tier A and most controls), or
  10 repeats (Tier B and 5600X headline sweeps); median + range reported.
- **Environment held fixed per comparison:** GUI kept running (Hyprland or
  niri), `performance` governor on all 12 CPUs, `perf_event_paranoid=-1` for
  perf counters, `--stats 5` captured for every operator-started scheduler
  lifetime, 1-minute load gate <= ~0.4 before every batch from the laptop
  clean-protocol rule onward, user starts/stops schedulers with `sudo`.
- **Workloads:** foreground `schbench -m 1 -t 2 -r 30` with 0/6/12/24
  `stress-ng --cpu 1` hogs; uniform 12-thread `sysbench` + 12 per-core hogs
  (Jain's index); imbalanced 12-hog rusty test (4×30 s matrixprod, 4×15 s
  prime, 4×8 s fft, Jain from `/proc/<pid>/schedstat` CPU time); mixed
  12-way gcc compile + 4-job fio randread (256 MB) + schbench; CUDA kernel loop
  and glmark2 jellyfish (device-dependent); `perf bench sched pipe -l 1000000`
  and NPB-MPI BT.A (4/9 ranks); RAPL energy; short-slice EEVDF (100/500/1000 µs);
  `runqlat` overlapping second latency tool.
- **Cross-machine rule:** compare only identical hog counts/workloads; kernel,
  scheduler version, GUI, topology, and GPU remain machine-specific.
- **Documented deviations:** laptop experiment 1 has no stats file (predates
  the rule); 5 intermediate laptop cases were rerun under the clean load gate;
  desktop 3600 `long` runs had invalid perf counters after a reboot reset
  `perf_event_paranoid` to 2 (their latency/throughput values remain usable);
  desktop 5600X had one reboot reset `paranoid` to 2 mid-campaign, restored and
  verified before resuming; 5600X measures `power/energy-pkg/` only
  (`energy-cores` absent on Zen 3).

## 3. Analysis artifacts

- Two-machine combined folder: `final_results/` (2749 original result files +
  README + manifest), `final_results/consolidated_all.csv` (470 rows),
  `scripts/analyze_final.py`, 8 two-machine plots in `final_results/plots/`.
- Third-machine folder: `results_5600x/` (476 result rows, raw logs, stats,
  perf/fio/stress/glmark/runqlat outputs), `results_5600x/consolidated_5600x.csv`,
  `results_5600x/SUMMARY.md`, `scripts_5600x/`, `notes_5600x.md`,
  `D5600X_FINAL_RESULTS.md`.
- **Three-machine consolidated data & plots:** `scripts/analyze_three_machines.py`
  → `final_results/consolidated_three_machines.csv` (667 metric rows) and 5
  plots `final_results/plots/three_machine_*.png`.

## 4. Results

### 4.1 Foreground schbench load sweep

Medians over 5 or 10 repeats; values are `kernel EEVDF / scx_bpfland default`.

| Machine | Hogs | Wake p99 µs | Wake p99.9 µs | RPS |
|---|---:|---:|---:|---:|
| Desktop 3600 | 0 | 5 / 9 | 12 / 21 | 602 / 602 |
| Desktop 3600 | 6 | 7 / 10 | 51 / 31 | 404 / 451 |
| Desktop 3600 | 12 | 1814 / **1005** | 2596 / 1009 | 171 / 300 |
| Desktop 3600 | 24 | 3220 / **1007** | 3612 / 1011 | 149 / 222 |
| Laptop 210H | 0 | 108 / 98 | 142 / 141 | 1006 / 979 |
| Laptop 210H | 6 | 10 / **164** | 270 / 198 | 552 / 493 |
| Laptop 210H | 12 | 1794 / **9** (10-rep EEVDF 1804; bpfland 5/10 at 9–13, 5/10 at 999) | 2340 / 370 | 170 / 340 |
| Laptop 210H | 24 | 3212 / **1003** | 3964 / 1007 | 154 / 231 |
| Desktop 5600X | 0 | 4 / 5 | 50 / 6 | 512 / 517 |
| Desktop 5600X | 6 | 5 / 6 | 6 / 22 | 409 / 383 |
| Desktop 5600X | 12 | 1912 / **209** | 2496 / 754 | 191 / 368 |
| Desktop 5600X | 24 | 3212 / **5896** | 3520 / 6496 | 128 / 229 |

![Three-machine sweep wake p99](final_results/plots/three_machine_sweep_wake_p99.png)

![24-hog overload bars](final_results/plots/three_machine_overload_bars.png)

Interpretation:

- At 12 hogs bpfland helps on all three machines; on the laptop the 10-repeat
  values split into two modes (5/10 at 9–13 µs, 5/10 at ~999 µs; low-mode
  fraction 0.50, 95% Wilson interval [0.237, 0.763]) and the interpolated
  median 506 µs is an interpolated value between modes, and all ten laptop runs
  have wake p99.9 = 1001–1005 µs (so every run has ≥0.1% of wakeups near 1 ms;
  a ~1% tail crossing the p99 boundary is consistent with the flip, but exact
  per-run tail shares were not saved). On the 5600X bpfland 12 hogs is stable
  (138–305 µs).
  `runqlat` independently confirms the 5600X 12-hog win: bucketed p99
  2048–4095 → 1024–2047 µs, share ≥1024 µs 37.0% → 1.85%, overlapping
  schbench 1958 → 286 µs.
- At 24 hogs the 3600 and 210H land on the same ~1 ms bpfland plateau, but
  `bpfland 1.1.5` on the 5600X regresses to 5896 µs (bootstrap ratio
  1.836 [1.222, 1.968], p=1.08e-5). Diagnostic 5-repeat runs show
  `--no-preempt` restores p99 to 2996 µs but collapses p50 (8→1001 µs) and RPS
  (229→105), whereas `--no-vtime-borrowing` (6136 µs) and `-m all` (4424 µs) do
  not fix it: excessive preemption under overload is the mechanism. Hog progress
  on the 5600X is 3.7% lower at 24 hogs (18338→17667) and **7.5% lower at the
  headline 12-hog point** (18184→16824); lavd costs 6.0% at 12 hogs (17090).
- `scx_eevdf` is ~2.0×/1.75× worse than kernel EEVDF at 12/24 hogs on the
  5600X (3916 / 5640 µs), matching the laptop's 2932 / 5624 µs.
- EEVDF's 24-hog wake p99 is a quantized plateau (3212 µs = 2× p90 1606 µs on
  the 5600X; 3212/3220 on the other two). Report p99.9 and a second latency
  tool, not only median p99.

### 4.2 D1 short-slice EEVDF control

12 hogs, 10 repeats, foreground `sched_setattr()` slices:

| Machine | Default | 100 µs | 500 µs | 1000 µs |
|---|---:|---:|---:|---:|
| Laptop 210H wake p99 µs | 1804 | 2260 | 1730 | 2002 |
| Laptop 210H RPS | 173 | 121 | 123 | 128 |
| Desktop 5600X wake p99 µs | 1912 | **859** | 1622 | 3044 |
| Desktop 5600X RPS | 191 | 104 | 107 | 110 |

No slice reproduces bpfland or lavd on either machine; all short slices
severely degrade request p99 and RPS. On the 5600X the control was verified:
`CONFIG_SCHED_HRTICK=y` with `HRTICK` active, and `se.slice=100000` ns on all
four schbench TIDs — so the RPS penalty is a real policy effect, not a missed
slice application. Two administrator baselines measured on
the 5600X (10 repeats at 12 hogs) also fail to reproduce the sched_ext gains:
`nice -n 19` and `SCHED_IDLE` hogs give wake p99 1610 µs both (vs EEVDF 1912),
RPS 178 / 285 (vs 191), and hog bogo 17870 / 17130 (vs 18184) — far from
bpfland's 209 µs or lavd's 13 µs.

| 5600X case (12 hogs, 10 reps) | Wake p99 µs | Req p99 µs | RPS | Hog bogo/s |
|---|---:|---:|---:|---:|
| kernel EEVDF | 1912 | 12560 | 191 | 18184 |
| `nice -n 19` hogs | 1610 | 21760 | 178 | 17870 (−1.7%) |
| `SCHED_IDLE` hogs | 1610 | 10220 | 285 | 17130 (−5.8%) |
| `scx_bpfland` | 209 | 8304 | 368 | 16824 (−7.5%) |
| `scx_lavd` | 13 | 9232 | 330 | 17090 (−6.0%) |

### 4.3 Rusty throughput and fairness

| Machine | Case | Events/s | Jain index | Perf migrations | Hog bogo/s |
|---|---|---:|---:|---:|---:|
| Desktop 3600 | kernel EEVDF | 4576 | 0.9999 | 384 | 15968 |
| Desktop 3600 | rusty default | 4578 | 0.9998 | 16031 (~42×) | 15911 |
| Desktop 3600 | rusty `--no-load-balance` | 4559 | 0.9999 | 0 | 15903 |
| Laptop 210H | kernel EEVDF | 9304 | 0.9935 | 292 | 17291 |
| Laptop 210H | rusty default | 9278 | 0.9998 | 6228 (~21×) | 17344 |
| Laptop 210H | rusty `--no-load-balance` clean rerun | 9152 | 0.9997 | 6465 | 17397 |
| Desktop 5600X | kernel EEVDF | 12771 | 0.9999 | 70 | 19540 |
| Desktop 5600X | rusty default | 12789 | 1.0000 | 6029 (~86×) | 19520 |
| Desktop 5600X | rusty `--no-load-balance` | 12789 | 1.0000 | 6109 | 19540 |

![Three-machine rusty migrations and fairness](final_results/plots/three_machine_rusty_migrations.png)

Imbalanced workload (4×30 s matrixprod + 4×15 s prime + 4×8 s fft, 10 repeats).
Jain computed on raw CPU time (~0.767) is set by the workload design
(ideal 0.7875 for 12 tasks getting one full CPU for their durations); the
corrected metric below normalizes CPU time by each task's observed lifetime:

| Machine / metric | EEVDF | rusty default | rusty `--no-load-balance` |
|---|---:|---:|---:|
| Laptop 210H, trimmed normalized Jain | 1.0000 | 1.0000 | 1.0000 |
| Desktop 5600X, trimmed normalized Jain | 1.0000 | 1.0000 | 1.0000 |

The earlier ~0.952 normalized index was a sampling artifact (line-index vs
seconds and fixed startup/teardown offsets). With proper per-second sample
boundaries and the first/last two seconds trimmed, every CPU-burning worker
receives 1.000 core whenever runnable, so Jain on CPU time / runnable lifetime
is **1.0000 for EEVDF, rusty, and rusty `--no-load-balance`** in both the
12-task and the 24-task/12-CPU oversubscribed burst on the 5600X (10 repeats).
In the staggered 24-task test the nominal fair share of 0.5 CPU applies only
during the first 8 s while all 24 tasks are runnable, so we added a properly
oversubscribed **equal-duration** test on the 5600X: 24 identical 15 s
`matrixprod` tasks on 12 CPUs (fair share 0.5 CPU/task, ideal slowdown 2.0×;
5 repeats each). EEVDF gives normalized-share Jain **0.9990** (0.9936–0.9997),
0.493 allocated core, median slowdown **2.18×**, and 451 perf migrations;
`scx_rusty` gives Jain **0.9998** (0.9994–0.9999), 0.496 core, **2.16×**
slowdown, and 83,686 migrations (~186×). The small differences are negligible
despite 186× migration churn — closing the fairness question under genuine
contention. Perf migrations
rise 784 → 74316 (~95×) and cache misses fall 7% with no fairness gain. A
PID/TID-filtered `sched_migrate_task` trace on the 5600X (12 hogs + schbench)
counts 372 migrations under EEVDF vs 18,481 under rusty (~50×), while
system-wide perf cpu-migrations is 1,320 vs 52,321 (~40×): most extra migrations
occur on the benchmark's own threads, consistent with shared-queue dispatch
rather than rusty's periodic balancer (`mig=0` in rusty stats). Uniform batches likewise give rusty no
throughput/fairness benefit on any machine. On the two single-L3 machines, `--no-load-balance` disables
rusty's internal balancer (`mig=0` in stats) but does not reduce total perf
migrations.

### 4.4 p2dq mixed compile + fio + schbench

| Machine | Case | Wake p99 µs | Request p99 µs | RPS | fio IOPS | Migrations |
|---|---|---:|---:|---:|---:|---:|
| Desktop 3600 | kernel EEVDF | 1630 | 15312 | 269 | 488k | 40344 |
| Desktop 3600 | p2dq default | 10352 | 20256 | 257 | 429k | 123705 |
| Desktop 3600 | p2dq `--deadline` | 2964 | 10896 | 278 | 445k | 186033 |
| Laptop 210H | kernel EEVDF | 1878 | 19040 | 227 | 776k | 42108 |
| Laptop 210H | p2dq default | 2006 | 11984 | 239 | 609k | 221754 |
| Laptop 210H | p2dq `--deadline` | 2022 | **9584** | 260 | 707k | 249492 |
| Desktop 5600X | kernel EEVDF | 1622 | 16420 | 253 | 362k | 40640 |
| Desktop 5600X | p2dq default | 1994 | 12750 | 234 | 293k | 251900 |
| Desktop 5600X | p2dq `--deadline` | 2002 | **10450** | 245 | 323k | 260500 |

![Three-machine p2dq latency](final_results/plots/three_machine_p2dq_latency.png)

Default p2dq's severe wake penalty is dual-CCX specific; `--deadline` is the
best p2dq config on request p99, RPS and fio on all three machines, but never
beats kernel EEVDF wake p99. Interactive flags (laptop/5600X) equal default.

**Corrected disk-fio control (5600X, 5 repeats, NVMe file + JSON):**
| Config | wake p99 µs | req p99 µs | RPS | fio IOPS | Migrations |
|---|---:|---:|---:|---:|---:|
| kernel EEVDF | 1306 | 11410 | 318.5 | **55280** | 157000 |
| p2dq default | 2476 | 13140 | 263.6 | 14650 | 447900 |
| p2dq `--deadline` | 1550 | **8976** | 302.3 | 15350 | 533000 |

Because the legacy fio file was in `/tmp` (tmpfs), earlier mixed-workload fio
IOPS measured RAM rather than disk (362k vs 55.3k for EEVDF). With real disk
I/O, p2dq default nearly doubles wake p99 and both p2dq configs lose ~72% of
fio IOPS; `--deadline` recovers wake/request/RPS relative to default but not
disk throughput. A randomized interleaved energy campaign (2 repeats, shuffled
scheduler order per repeat) confirms no scheduler energy advantage on the 5600X:
EEVDF 320.12 J, p2dq default 321.54 J, p2dq `--deadline` 319.87 J, lavd
321.63 J (all within 0.55%), while RPS/request p99 keep their ordering
(321/11200, 266/13200, 302/9040, 347/8170).
EAS (laptop, 1.1.4) reduces churn and package energy 194.1 → 165.6 J (−14.7%)
relative to p2dq default without latency/RPS gain, but no kernel-EEVDF energy
baseline was measured on the laptop and runs were not interleaved, so no energy
gain over EEVDF is claimed; `--enable-eas` was removed in 1.1.5.

### 4.5 Lavd placement, policy flags, and energy

| Machine / config | Wake p99 @12 hogs µs | RPS @12 hogs | RAPL pkg energy J |
|---|---:|---:|---:|
| Laptop EEVDF | 1794 (10-rep 1804) | 170 | — |
| Laptop lavd default | 2046 | 349 | — |
| Laptop lavd P-pinned `0-7` | **999** | 356 | — |
| Laptop EEVDF P-pinned control | 1754 | 158 | — |
| Laptop lavd performance / powersave energy | — | — | 194.9 / 194.4 (neutral) |
| Desktop 5600X EEVDF | 1912 | 191 | 329.3 |
| Desktop 5600X lavd default | **13** (@24: **11**) | 330 (@24: 319) | 328.5 |
| Desktop 5600X lavd `--performance` / `--powersave` | 12 / 13 | 324 / 322 | 328.3 / 328.3 |
| Desktop 5600X lavd `--no-core-compaction` / `--no-preemption` / `cpu-pref-order` | 13 / 12 / 12 | 323 / 323 / 324 | — |
| Desktop 5600X lavd pinned `0-5` | 14 (@24: 11) | 309 (@24: 307) | — |

On the hybrid laptop, hard P-core pinning yields a lavd×placement interaction
(2046 → 999 µs) that no lavd flag reproduces. On the homogeneous single-CCX
5600X, lavd's default policy alone gives 13/11 µs at 12/24 hogs with ~2× RPS,
and neither policy flags nor foreground pinning improve it. Energy is neutral
within ~1 J on the 5600X.

### 4.6 GPU studies and desktop-only controls

| Machine | Study | Case | Main metric | EEVDF | Scheduler |
|---|---|---|---|---:|---:|
| Desktop 3600 | CUDA under 12 hogs | cosmos `-g` | frame p99 ms | 14.11 | **9.72** |
| Desktop 3600 | glmark2 jellyfish | cosmos `-g` | FPS | 20870 | **22847** |
| Desktop 3600 | glmark2 / CUDA control | cosmos without `-g` | FPS / frame p99 | 20870 / 14.11 | 22887 / 9.53 |
| Desktop 5600X | glmark2 jellyfish under 12 hogs | cosmos / cosmos `-g` | FPS | 5517 | **967 / 947** (−82%) |
| Desktop 3600 | NPB BT.A 4 ranks | bpfland/mall | Mop/s | 18140 | 18220 |
| Desktop 3600 | NPB BT.A 9 ranks | p2dq default | Mop/s | 19650 | 19740 |
| Desktop 5600X | NPB BT.A 4 / 9 ranks | all schedulers | Mop/s | 14533 / 24700 | 14520–14540 / 24680–24720 (all equal) |
| Desktop 3600 | `perf bench sched pipe` idle | p2dq default | µs/op | 1.72 | 1.58 |
| Desktop 5600X | `perf bench sched pipe` idle | p2dq / lavd / cosmos / rusty | µs/op | 1.653 | **1.054** / 1.452 / 2.719 / 3.878 |

![Three-machine cosmos glmark2 delta](final_results/plots/three_machine_cosmos_gpu.png)

Cosmos's CUDA iteration-time and glmark2 gain on the RTX 2070 Super comes from
generic cosmos policy (`gpu_dispatches=0` even during CUDA; the no-`-g` control
is marginally faster), not GPU-aware detection; on the same glmark2 workload,
the AMD RX 6800 XT / Mesa 26.3.2 stack loses 82% of throughput under 12 CPU
hogs. A 3-repeat per-thread CPU-time diagnosis shows glmark2 thread CPU time
falls 7.61 → 2.18 s (−71%), observed threads rise 11 → 14, mean GPU busy falls
10.1% → 5.0%, and over the 20 s glmark2 scene CPU per rendered frame rises
0.070 → 0.095 ms (+35%), with `overload_events=0` and `gpu_dispatches=0` — a general cosmos
placement/policy interaction, not GPU-aware dispatch. NPB confirms that the ~40% 4-rank sched_ext penalty on the dual-CCX
desktop is a topology/placement effect, absent on the single-CCX 5600X. On the
5600X, `mpiexec --display-map` shows default `-np 4` binds ranks to SMT siblings
`L0,L6,L1,L7` (2 cores) while `--bind-to core` gives each rank a full core;
both give ~14410 Mop/s under EEVDF, and `bpfland` gives 14407, so no 4-rank
penalty appears on a single CCX. 3600 per-rank placement was not recorded.
Caveat: the fio target file was in `/tmp` (tmpfs), so the mixed workload did
not exercise disk storage.

### 4.7 Second latency tool (runqlat)

| Machine / scheduler | runqlat events | p50 bucket | p90 bucket | p99 bucket | share ≥1024 µs | overlapping schbench wake p99 |
|---|---:|---|---|---|---:|---:|
| Laptop EEVDF | 530838 | 31 µs | 2047 µs | 4095 µs | — | 1830 µs |
| Laptop bpfland | 542302 | 511 µs | 1023 µs | 2047 µs | — | 1001 (10–1001) µs |
| Desktop 5600X EEVDF | 502724 | 128–255 µs | 1024–2047 µs | 2048–4095 µs | 37.04% | 1958 µs |
| Desktop 5600X bpfland | 825362 | 32–63 µs | 512–1023 µs | 1024–2047 µs | 1.85% | 286 µs |

Both cross-checks support the direction of the schbench result and the ms-scale
bucket/plateau concern; runqlat includes all runnable tasks, so its absolute
buckets are not schbench-equivalent.

**TID-filtered microsecond `bpftrace` + `run_delay` (5600X, `sched_schedstats=1`,
32 s overlapping one 40 s sweep):** RPS and request p99 lead the headline because
they moved consistently. Worker-thread results (two workers per case):

| Case | worker wake ≥500 µs | worker p99 bucket µs | `run_delay`/0.2 s | schbench p99 µs | RPS / req p99 µs |
|---|---:|---|---:|---:|---:|
| EEVDF 12 hogs | 86.8–88.2% | 2048–4095 | 104.1 ms | 2006 | 191 / 19104 |
| EEVDF 24 hogs | 69.6–72.6% | 2048–4095 | 109.9 ms | 3212 | 122 / 43712 |
| bpfland 12 hogs | 0.26–0.38% | 4–15 | 2.5 ms | 382 | 368 / 8688 |
| bpfland 24 hogs | 0.10% | 4–7 | 74.4 ms | 4092 | 242 / 41920 |
| lavd 12 hogs | 23.2–23.7% | 1024–2047 | 25.1 ms | 16 | 325 / 9968 |
| lavd 24 hogs | 24.5–24.6% | 2048–4095 | 27.3 ms | 17 | 321 / 10060 |

`sched_wakeup`→`sched_switch` captures fresh sleep→runnable wakeups; the
independent `/proc/<tid>/schedstat` `run_delay` (field 2, ns) is an
interval-level runqueue-wait sum sampled every 0.2 s, including waits after
re-enqueue/preemption. EEVDF agrees across tools. bpfland at 12 hogs is
confirmed low-latency by all tools; at 24 hogs fresh wakeups stay 4–7 µs but
`run_delay` rises 2.5 → 74.4 ms per 0.2 s, matching the schbench overload
regression (real dispatch-path degradation, not fresh-wakeup latency). lavd
cuts worker `run_delay` ~4× versus EEVDF and raises RPS +73%/+149%, but ~24%
of worker wakeups still exceed 500 µs, so its 16/17 µs schbench p99 is not the
whole wakeup distribution.

## 5. Excluded and intentionally absent

- `scx_p2dq --virt-llc-enabled true --virt-llc=2-8`: unsafe; kernel watchdog
  disabled the scheduler (`runnable task stall`) on the laptop; archived in
  `results/p2dq_virtllc_invalid.csv`, not in headline tables.
- `scx_p2dq --virt-llc-enabled true --virt-llc=4-8`: runs but highly unstable
  (wake p99 4456 µs, RPS 125–875); `excluded_boundary`.
- `scx_bpfland --disable-smt`, `scx_p2dq --enable-eas`,
  `scx_p2dq --virt-llc-enabled`: removed in `scx-scheds 1.1.5` on desktop 5600X;
  not runnable there.
- Cosmos/CUDA/Nsight on laptop and desktop 5600X: iGPU / AMD GPU, no
  NVIDIA/NVML/nvcc.
- Tickless / `nohz_full`: absent from `/proc/cmdline` on all machines and GUI
  is part of the design.
- Desktop 3600 `long` configs: perf counters invalid due to `paranoid` reset;
  retained only for latency/throughput audit.

## 6. Selection guidance

1. **Wake-tail latency at saturation:** on the 3600 desktop and 210H laptop,
   `scx_bpfland` is the strongest 12/24-hog result (but bimodal at 12 hogs on
   the laptop and negative at 6 hogs there). On the 5600X, do **not** use
   bpfland 1.1.5 above saturation (24-hog regression); use `scx_lavd` default.
2. **Single-CCX homogeneous desktop (5600X):** `scx_lavd` default is the clear
   selection — 13/11 µs at 12/24 hogs, RPS 330/319, ~328.5 J, with no flag or
   pinning needed.
3. **Hybrid laptop with controllable foreground placement:** `scx_lavd`
   P-core-pinned (999 µs at 12 hogs vs **pinned EEVDF 1754 µs**; unpinned EEVDF
   1794, unpinned lavd 2046; RPS 356). The gain is a scheduler×placement
   interaction, not a lavd policy flag.
4. **Mixed compile + fio:** kernel EEVDF retains the best wake p99 and fio IOPS
   on all three. Among p2dq configs, `--deadline` is best relative to p2dq
   default, but versus kernel EEVDF its fio is −9% on the 3600 (445k vs 488k)
   and laptop (707k vs 776k), request p99 −50% on laptop (tmpfs) and −21% on
   5600X (NVMe), and wake +8%/+19%. On the corrected NVMe/disk-fio control,
   both p2dq configs lose ~72% of fio IOPS relative to EEVDF. On the hybrid laptop, p2dq
   EAS saves 14.7% package energy relative to p2dq default with no latency/RPS
   benefit; an EEVDF energy baseline on that laptop could not be collected
   because the machine is no longer available.
5. **Uniform / imbalanced batch and low-rank MPI:** kernel EEVDF suffices on
   all three; rusty adds up to 95× migration churn without throughput/fairness
   benefit. On the dual-CCX 3600 desktop, all default sched_ext configs lose
   ~39% at 4 NPB ranks while `-m all` restores EEVDF; single-CCX machines
   (5600X) show no 4-rank penalty.
6. **GPU workloads:** cosmos improves CUDA frame p99 and glmark2 on the RTX
   2070 Super desktop via generic policy, but cuts glmark2 by 82% on the AMD
   RX 6800 XT desktop; validate per GPU/driver stack.
7. **Do not select:** virtual-LLC partitioning, lavd policy flags as a
   substitute for P-core pinning on hybrid CPUs, `scx_eevdf` hybrid-capacity
   flags as a closer framework match, or bpfland 1.1.5 under heavy overload on
   single-CCX Zen 3.

Negative and null results are boundary conditions from topology, placement,
kernel/scheduler version, and workload shape, not universal scheduler failures.
Mechanism evidence is in the `--stats 5` logs, perf counters, fio IOPS, cache
misses, hog throughput, runqlat distributions, RAPL energy, and negligible scx
userspace overhead.

## 7. Detailed machine reports and artifacts

- `FINAL_REPORT.md` — this three-machine report
- `D5600X_FINAL_RESULTS.md`, `notes_5600x.md`, `results_5600x/` — third machine
- `LAPTOP_FINAL_RESULTS.md`, `notes.md`, `laptop_nodes.md`, `results/` — laptop
- `Desktop project folder/notes.md`, `Desktop project folder/results/draft.md` — desktop 3600
- `final_results/` — combined two-machine data, `consolidated_all.csv`,
  `consolidated_three_machines.csv`, `manifest.csv`, 8 two-machine + 5
  three-machine plots
- `scripts/analyze_final.py`, `scripts/analyze_three_machines.py`,
  `scripts/compare_runs.py`, `scripts_5600x/` — reproducible analysis
- `paper/paper.tex`, `paper/paper.pdf` — research paper draft
