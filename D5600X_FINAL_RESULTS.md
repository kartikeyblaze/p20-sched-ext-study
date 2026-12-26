# P20 third-machine results — AMD Ryzen 5 5600X (2026-12-23/24)

## 1. Baseline, machine, and protocol

**Baseline wording:** "EEVDF as shipped in linux-cachyos 7.3.9-1 (CachyOS patch
set, Clang LTO + AutoFDO + Propeller)." Not vanilla EEVDF; not the
`7.3.5-2-cachyos` build used on machines 1 and 2. `scx_eevdf` is a separate
framework-matched control.

| Item | Value |
|---|---|
| Machine | AMD Ryzen 5 5600X desktop (third P20 machine) |
| Architecture | `x86_64`, AuthenticAMD family 25 / model 33 / stepping 2 (Zen 3 "Vermeer"), microcode `0xa201213` |
| CPU layout | 6 cores / 12 threads, SMT 2, **1 NUMA node, 1× 32 MiB L3 shared by CPUs 0-11 (single CCX)**; SMT pairs (0,6),(1,7),(2,8),(3,9),(4,10),(5,11) |
| Kernel | `7.3.9-1-cachyos` (`CONFIG_HZ=1000`, `CONFIG_PREEMPT=y`, `CONFIG_SCHED_CLASS_EXT=y`, no `nohz_full`) |
| Scheduler version | `scx-scheds 1.1.5` (bpfland/rusty/p2dq/lavd/eevdf `1.1.5`, cosmos `1.1.8`) — previous machines used `1.1.4` |
| GUI | Hyprland kept running throughout (same as machine 1) |
| Governor / power | `performance` on all 12 CPUs; desktop (no battery, no `platform_profile`) |
| `perf_event_paranoid` | `-1` (reset to `2` by a reboot mid-campaign; restored and verified before continuing) |
| GPU | AMD Navi 21, RX 6800 XT (`radeonsi`, Mesa 26.3.2); no NVIDIA/NVML/nvcc |
| RAM / storage | 31 GiB, `/` on NVMe, `/tmp` tmpfs |
| Repeats | 1 discarded warm-up + 5 or 10 repeats per case; median and range reported |
| Stats | `--stats 5` captured for every scheduler lifetime in `results_5600x/*.stats` |
| Load gate | 1-minute load average <= ~0.4 before every batch; verified by `scripts_5600x/preflight.sh` and `wait_gate.sh` |

Environment differences from machines 1 (Ryzen 5 3600, 2× L3, kernel 7.3.5-2)
and 2 (Core 5 210H hybrid, 1× L3, kernel 7.3.5-2): single CCX on a newer
Zen 3 core, newer kernel and scheduler version with removed flags, AMD GPU.
All new data is isolated in `results_5600x/` with prefix `d5600x_`; existing
laptop/desktop CSVs, `final_results/`, and `paper/` were not modified.

## 2. Headline findings

| Goal | Best observed | Comparison | Caveat |
|---|---|---|---|
| Lowest wake tail at 12 hogs | `scx_lavd` default **13 µs** | kernel EEVDF **1912 µs**, bpfland **209 µs**, `scx_eevdf` **3916 µs** | lavd also doubles RPS (191→330) at ~6% hog cost; bpfland stable, not bimodal |
| Lowest wake tail at 24 hogs | `scx_lavd` default **11 µs** | kernel EEVDF **3212 µs**, bpfland **5896 µs**, `scx_eevdf` **5640 µs** | **New bpfland 1.1.5 overload regression**, absent on both earlier machines |
| Overload mechanism | bpfland `--no-preempt`: p99 **2996 µs** | bpfland default 5896 µs, `--no-vtime-borrowing` 6136 µs, `-m all` 4424 µs | `--no-preempt` destroys p50 (8→1001 µs) and RPS (229→105) |
| Short-slice EEVDF control | 100 µs slice wake p99 **859 µs** | default 1912 µs, 500 µs 1622, 1000 µs 3044 | RPS 191→104 and request p99 12560→42820; no slice reproduces lavd/bpfland |
| Rusty uniform / imbalanced / oversubscribed | null | EEVDF 12771 events/s, trimmed normalized Jain 1.0000 vs rusty 12789, 1.0000 | 86× perf migrations on uniform, ~95× on 24-task oversubscribed burst; `--no-load-balance` changes nothing |
| Best p2dq config (tmpfs fio) | `--deadline`: request p99 **10450 µs**, fio **323k**, RPS **245** | default 12750 / 293k / 234; EEVDF 16420 / 362k / 253 | wake p99 2002 µs > EEVDF 1622 µs; tmpfs fio measured RAM, see corrected NVMe control in §3.4 |
| Energy (RAPL `energy-pkg`) | all schedulers ~328–329 J vs EEVDF 329.3 J | lavd 328.3–328.5, p2dq 328.1–328.3, cosmos 329.1 | neutral; `energy-cores` absent on this CPU |
| Reference-paper controls | NPB BT.A identical across all schedulers; ping-pong p2dq best | EEVDF `perf bench` 1.653 µs/op vs p2dq 1.054, lavd 1.452, cosmos 2.719, rusty 3.878 | no 4-rank sched_ext penalty (single CCX), unlike machine 1 |
| GPU (glmark2 + 12 hogs) | **cosmos −79 to −82% FPS** | EEVDF 5517 FPS vs cosmos 967 FPS (`-g`: 947) | `gpu_dispatches=0`; per-thread diagnosis: render-thread CPU 7.61→2.18 s, GPU busy 10.1→5.0% |

There is no universal winner; lavd default dominates this machine's latency
and interactive throughput, while cosmos is a severe negative here.

## 3. Detailed results

### 3.1 Foreground schbench load sweep

Medians (ranges) over 5 or 10 repeats; `schbench -m 1 -t 2 -r 30` with
0/6/12/24 `stress-ng --cpu 1` hogs.

| Config | Hogs | Wake p99 µs | Wake p99.9 µs | Req p99 µs | RPS | Hog bogo/s |
|---|---:|---:|---:|---:|---:|---:|
| kernel EEVDF | 0 | 4 (4-5) | 50 | 4008 | 512 | — |
| kernel EEVDF | 6 | 5 (5-5) | 6 | 6296 | 409 | 11966 |
| kernel EEVDF | 12 | 1912 (1782-2260) | 2496 | 12560 | 191 | 18184 |
| kernel EEVDF | 24 | 3212 (3212-3212) | 3520 | 41856 | 128 | 18338 |
| `scx_eevdf` default | 0 | 5 (5-6) | 14 | 4012 | 512 | — |
| `scx_eevdf` default | 6 | 8 (8-8) | 10 | 6296 | 407 | 11977 |
| `scx_eevdf` default | 12 | 3916 (2860-5384) | 5640 | 19104 | 175 | 18222 |
| `scx_eevdf` default | 24 | 5640 (5640-5640) | 5688 | 14512 | 179 | 18150 |
| `scx_bpfland` default | 0 | 5 (5-5) | 6 | 3960 | 517 | — |
| `scx_bpfland` default | 6 | 6 (6-6) | 22 | 7320 | 383 | 11988 |
| `scx_bpfland` default | 12 | 209 (138-305) | 754 | 8304 | 368 | 16824 |
| `scx_bpfland` default | 24 | **5896 (3716-8240)** | 6496 | 46912 | 229 | 17667 |
| `scx_lavd` default | 0 | 10 (8-11) | 187 | 4012 | 515 | — |
| `scx_lavd` default | 6 | 9 (9-10) | 102 | 7272 | 444 | 11550 |
| `scx_lavd` default | 12 | **13 (13-14)** | 200 | 9232 | 330 | 17090 |
| `scx_lavd` default | 24 | **11 (11-11)** | 65 | 10060 | 319 | 17140 |
| `scx_lavd`, pinned `0-5` | 12 | 14 (14-15) | 57 | 10190 | 309 | 17280 |
| `scx_lavd`, pinned `0-5` | 24 | 11 (11-11) | 55 | 10830 | 307 | 17270 |
| kernel EEVDF, pinned `0-5` | 12 | 1626 (1606-1994) | 2492 | 23070 | 157 | 18240 |
| kernel EEVDF, pinned `0-5` | 24 | 3212 (3212-3228) | 4280 | 62020 | 83 | 18520 |

EEVDF vs bpfland exact Mann-Whitney (n=10 each): 6 hogs p=1.08e-5
(5→6 µs), 12 hogs p=1.08e-5 (1912→209 µs, bootstrap ratio 0.111
[0.086,0.133], Cliff's delta 1.0), 24 hogs p=1.08e-5 (3212→5896 µs,
ratio 1.836 [1.222,1.968], Cliff's delta -1.0). Unlike machines 1/2, the
12-hog bpfland tail is stable (no 9/999 µs bimodality) but the 24-hog tail
reverses sign. `scx_eevdf`'s 24-hog 5640 µs plateau matches the laptop's
5624/5640 µs, confirming a consistent framework penalty. EEVDF's 24-hog
p99 (3212 µs = 2× p90 1606 µs) and `scx_eevdf`'s (5640 ≈ 2× 2828) show a
quantized bucket plateau; report p99.9 and the second latency tool too.

### 3.2 D1 short-slice EEVDF control (12 hogs, 10 repeats)

| Foreground slice | Wake p99 µs | Wake p99.9 µs | Req p99 µs | RPS | Hog bogo/s |
|---|---:|---:|---:|---:|---:|
| EEVDF default | 1912 (1782-2260) | 2496 | 12560 | 191 | 18184 |
| 100 µs | **859 (697-921)** | 1058 | 42820 | 104 | 18500 |
| 500 µs | 1622 (1610-1634) | 1828 | 39740 | 107 | 18620 |
| 1000 µs | 3044 (3044-3060) | 3208 | 27650 | 110 | 18650 |

100 µs lowers wake p99 (unlike the laptop) but every short slice roughly
halves RPS and more than doubles request p99; none reproduces lavd's 13 µs
or bpfland's 209 µs.

### 3.3 Rusty: throughput and fairness

| Case | n | sysbench events/s | Jain index | Perf cpu-migrations | Context switches |
|---|---:|---:|---:|---:|---:|
| kernel EEVDF | 5 | 12771 | 0.9999 | 70 | 11080 |
| `scx_rusty` default | 5 | 12789 | 1.0000 | **6029 (~86×)** | 12250 |
| `scx_rusty --no-load-balance` | 5 | 12789 | 1.0000 | 6109 | 12500 |

Imbalanced workload (4×30 s matrixprod + 4×15 s prime + 4×8 s fft, 10 repeats;
fairness from `/proc/<pid>/schedstat` CPU time). Raw CPU-time Jain (~0.767) is
set by the workload design (ideal 0.7875 for 12 tasks each getting one full CPU
for its duration); the corrected metric below normalizes CPU time by each
task's observed lifetime:

| Case | Jain (trimmed CPU / lifetime) | Hog bogo/s | Perf cpu-migrations |
|---|---:|---:|---:|
| kernel EEVDF | 1.0000 | 22090 | 391 |
| `scx_rusty` default | 1.0000 | 20460 | 3316 |
| `scx_rusty --no-load-balance` | 1.0000 | 20030 | 3305 |

The earlier ~0.952 value was a sampling artifact (line-index vs seconds and
fixed startup/teardown offsets). With correct per-second sample boundaries and
the first/last two seconds trimmed, every CPU-burning worker receives 1.000 core
whenever runnable, so Jain on CPU time / runnable lifetime is **1.0000** for
EEVDF, rusty, and rusty `--no-load-balance` in both the 12-task and the
24-task/12-CPU oversubscribed burst (8×30 s matrixprod, 8×15 s prime, 8×8 s
fft; 10 repeats). Because the staggered 24-task design has a well-defined 0.5 fair share only
during its first 8 s, an **equal-duration oversubscribed test** was added:
24 identical 15 s `matrixprod` tasks on 12 CPUs (fair share 0.5, ideal
slowdown 2.0×; 5 repeats each). EEVDF: normalized-share Jain **0.9990**
(0.9936–0.9997), 0.493 allocated core, median slowdown **2.18×**, 451
migrations; `scx_rusty`: Jain **0.9998** (0.9994–0.9999), 0.496 core,
**2.16×** slowdown, 83,686 migrations (~186×). No meaningful fairness or
slowdown benefit despite 186× migration churn. Perf migrations
rise 784 → 74316 (~95×) and cache misses fall 7% with no fairness gain.
Stats show a single `DOM[00] mask=fff` and internal `mig=0` in all intervals
even in default mode, so perf cpu-migrations is not a clean counter of rusty's
own balancer here.

### 3.4 p2dq: mixed compile + fio + schbench (5 repeats)

| Case | Wake p99 µs | Wake p99.9 µs | Req p99 µs | RPS | fio IOPS | Cache misses | Migrations |
|---|---:|---:|---:|---:|---:|---:|---:|
| kernel EEVDF | 1622 | 1658 | 16420 | 253 | 362k | 15.31B | 40640 |
| `scx_p2dq` default | 1994 | 3004 | 12750 | 234 | 293k | 15.96B | 251900 |
| `scx_p2dq --deadline` | 2002 | 2772 | **10450** | 245 | 323k | 15.87B | 260500 |

**Corrected disk-fio control (5 repeats, NVMe file + JSON output):** the table
above used `/tmp`, which is tmpfs, so its fio IOPS measured RAM rather than
disk. With the fio file on NVMe:

| Case | Wake p99 µs | Req p99 µs | RPS | fio IOPS | Migrations |
|---|---:|---:|---:|---:|---:|
| kernel EEVDF | 1306 | 11410 | 318.5 | **55280** | 157000 |
| `scx_p2dq` default | 2476 | 13140 | 263.6 | 14650 | 447900 |
| `scx_p2dq --deadline` | 1550 | **8976** | 302.3 | 15350 | 533000 |

Real disk I/O reveals ~72% fio loss under both p2dq configs, invisible in the
tmpfs runs; `--deadline` rescues wake/request/RPS relative to default.
| `scx_p2dq -r 50 --wakeup-preemption -y` | 1990 | 2996 | 12528 | 235 | 295k | 15.97B | 253391 |

Default p2dq is mildly negative on wake/fio but improves request p99 and
`perf bench` ping-pong; `--deadline` is the best p2dq config on request p99,
RPS and fio without improving wake p99. Interactive flags equal default.
1.1.5 removed `--enable-eas` and `--virt-llc-enabled`, so those laptop
variants do not exist on this build.

### 3.5 lavd: policy and energy

| Configuration | 12-hog wake p99 µs | 12-hog RPS | RAPL `energy-pkg` J (10) |
|---|---:|---:|---:|
| kernel EEVDF | 1912 | 191 | 329.3 |
| `scx_lavd` default | **13 (13-14)** | 330 | 328.5 |
| `scx_lavd --performance` | 12 (11-13) | 324 | 328.3 |
| `scx_lavd --powersave` | 13 (12-14) | 322 | 328.3 |
| `scx_lavd --no-core-compaction` | 13 (11-14) | 323 | — |
| `scx_lavd --no-preemption` | 12 (12-14) | 323 | — |
| `scx_lavd --balanced --cpu-pref-order 0-5,6-11` | 12 (11-13) | 324 | — |
| `scx_lavd` foreground pinned `0-5` | 14 (14-15) | 309 | — |

None of the policy flags changes the outcome on this homogeneous single-L3
CPU; lavd's large gain is its default policy. Pinning the foreground to 6
CPUs gives no wake gain and ~6% lower RPS, contrasting with the laptop's
P-core-pinned placement interaction. Energy differences are within noise
(~0.2–1.0 J over 30 s).

### 3.6 Cosmos / AMD GPU (glmark2 jellyfish, 1280×720 offscreen, 12 hogs)

| Case | FPS | Frame time ms | `perf bench` idle µs/op | RAPL `energy-pkg` J |
|---|---:|---:|---:|---:|
| kernel EEVDF | 5517 (5468-5533) | 0.181 | 1.653 | 329.3 |
| `scx_cosmos` generic | **967 (938-989)** | 1.034 | 2.719 | 329.1 |
| `scx_cosmos -g` (1 run) | 947 | 1.057 | — | — |

Verified from raw `.glmark.csv`: generic cosmos reduces glmark2 throughput by
82% under CPU contention on RX 6800 XT / Mesa 26.3.2. `ev_dispatches=0` and
`gpu_dispatches=0` throughout both generic and `-g` runs (no NVML on AMD), so
this is generic cosmos policy, not a GPU-awareness effect. A 3-repeat
per-thread CPU-time diagnosis (12 hogs) gives:

| Metric | EEVDF | `scx_cosmos` |
|---|---:|---:|
| glmark2 FPS | 5438 (5424–5509) | 1151 (1142–1292) |
| glmark2 thread CPU time | 7.61 s | 2.18 s (−71%) |
| threads seen | 11 | 14 |
| mean AMD GPU busy | 10.1% | 5.0% |
| CPU time per frame (20 s scene) | 0.070 ms | 0.095 ms (+35%) |

The earlier 1.40 → 1.89 ms figure mistakenly treated FPS as total
frames (a 1 s window). Cosmos's general placement/policy gives the render
threads ~3× less CPU and halves GPU utilization, with `gpu_dispatches=0` and
`overload_events=0`.
CUDA frame-time and Nsight studies are not applicable.

### 3.7 Reference-paper controls (5 repeats)

| Benchmark | EEVDF | bpfland | rusty | p2dq default | p2dq --deadline | lavd | cosmos |
|---|---:|---:|---:|---:|---:|---:|---:|
| `perf bench sched pipe` idle, µs/op | 1.653 | — | 3.878 | **1.070** | 1.054 | 1.452 | 2.719 |
| `perf bench sched pipe` +12 hogs, µs/op | 4.315 | — | — | — | — | — | — |
| NPB BT.A 4 ranks, Mop/s | 14533 | — | 14520 | 14530 | 14540 | — | 14536 |
| NPB BT.A 9 ranks, Mop/s | 24700 | — | 24680 | 24720 | 24690 | — | 24681 |

The single-CCX topology removes the ~40% 4-rank sched_ext slowdown seen on
the dual-CCX 3600 desktop; all schedulers match EEVDF on NPB. Ping-pong
ranks p2dq > lavd > EEVDF > cosmos > rusty.

### 3.8 bpfland 24-hog regression diagnosis and `runqlat` cross-check

Diagnostic at 24 hogs (5 repeats each; all fresh stats):

| bpfland 1.1.5 config | Wake p50 µs | Wake p90 µs | Wake p99 µs | RPS |
|---|---:|---:|---:|---:|
| default | 8 | 9 | 5896 (3716-8240) | 229 |
| `--no-preempt` | 1001 | 2002 | **2996 (2996-2996)** | 105 |
| `--no-vtime-borrowing` | 2042 | 4076 | 6136 (4152-6456) | 95 |
| `-m all` | 8 | 9 (9-2292) | 4424 (3812-6472) | 234 |
| kernel EEVDF (control) | 826 | 1606 | 3212 | 128 |

Default bpfland's 24-hog stats show `borrowed ~4800–5000`, `preempts
~4700–4900`, `moved ~800–1300`, `direct: 0`. Disabling preemption removes the
tail but collapses interactive responsiveness and throughput; disabling vtime
borrowing or using `-m all` does not fix it. Mechanism: excessive preemption
under overload, not domain placement or vtime borrowing.

Overlapping second-tool cross-check at 12 hogs (user `sudo runqlat 1` for 240 s,
5 overlapping schbench repeats):

| Tool / metric | EEVDF | bpfland |
|---|---:|---:|
| schbench wake p99 µs | 1958 (1790-2084) | **286 (190-314)** |
| schbench wake p99.9 µs | 2476-2548 | 783-931 |
| runqlat events | 502724 | 825362 |
| runqlat bucketed p50 / p90 / p99 | 128-255 / 1024-2047 / 2048-4095 µs | 32-63 / 512-1023 / 1024-2047 µs |
| runqlat share >=1024 µs | 37.04% | **1.85%** |

### 3.9 Administrator baselines and microsecond `bpftrace` trace

EEVDF with `nice -n 19` or `SCHED_IDLE` hogs (10 repeats, 12 hogs) gives wake
p99 1610 µs for both (vs EEVDF default 1912), RPS 178 / 285 (vs 191), and hog
bogo 17870 / 17130 (vs 18184) — neither reproduces bpfland (209 µs) or lavd
(13 µs).

With `sched_schedstats=1`, TID-filtered `bpftrace` (`sched_wakeup`→`sched_switch`,
32 s overlapping one 40 s sweep) plus per-TID `/proc/<tid>/schedstat` `run_delay`
(field 2, sampled every 0.2 s) separate the main, message, and two worker
threads. RPS and request p99 lead the headline because they moved consistently:

| Case | worker wake ≥500 µs | worker p99 bucket µs | `run_delay`/0.2 s | schbench p99 µs | RPS / req p99 µs |
|---|---:|---|---:|---:|---:|
| EEVDF 12 hogs | 86.8–88.2% | 2048–4095 | 104.1 ms | 2006 | 191 / 19104 |
| EEVDF 24 hogs | 69.6–72.6% | 2048–4095 | 109.9 ms | 3212 | 122 / 43712 |
| bpfland 12 hogs | 0.26–0.38% | 4–15 | 2.5 ms | 382 | 368 / 8688 |
| bpfland 24 hogs | 0.10% | 4–7 | 74.4 ms | 4092 | 242 / 41920 |
| lavd 12 hogs | 23.2–23.7% | 1024–2047 | 25.1 ms | 16 | 325 / 9968 |
| lavd 24 hogs | 24.5–24.6% | 2048–4095 | 27.3 ms | 17 | 321 / 10060 |

EEVDF agrees across tools. bpfland 12 hogs is confirmed low-latency by all tools;
at 24 hogs fresh wakeups stay 4–7 µs but `run_delay` rises 2.5 → 74.4 ms per
0.2 s, consistent with re-enqueue/preemption waits and the schbench overload
regression. lavd cuts worker `run_delay` ~4× versus EEVDF and raises RPS +73%/
+149%, but ~24% of worker wakeups still exceed 500 µs, so its 16/17 µs schbench
p99 is not the whole wakeup distribution.

## 4. Exclusions and limitations

- `scx_bpfland --disable-smt`, `scx_p2dq --enable-eas`,
  `scx_p2dq --virt-llc-enabled`: removed in `scx-scheds 1.1.5`; not runnable.
- Virtual-LLC partitioning: single shared L3; unsafe/unstable on machine 2,
  excluded here as well.
- CUDA, `nvidia-smi dmon`, NVML GPU-awareness, Nsight: AMD GPU, no CUDA/NVML.
- RAPL `power/energy-cores/`: absent on this CPU; only `power/energy-pkg/`
  measured (`power_core/energy-core/` exists but was not used, to keep the
  energy metric consistent across all configs).
- fio target file was in `/tmp` (tmpfs) in the original mixed-workload runs;
  corrected NVMe + JSON runs are reported in §3.4 for EEVDF and both p2dq
  configs.
- Tickless / `nohz_full`: no `nohz_full` and GUI kept as a design choice.
- One reboot mid-campaign reset `perf_event_paranoid` to 2; restored to -1
  and verified with RAPL `perf stat` before resuming (no perf-based batch ran
  at paranoid 2 after the failed energy warm-up, which was discarded).
- Absolute glmark2 FPS and RAPL joules are machine-specific; compare relative
  deltas within this machine only.

## 5. Selection guidance (third machine)

1. **Interactive wake latency and throughput at saturation:** `scx_lavd`
   default (13 µs at 12 hogs, 11 µs at 24 hogs, RPS 330/319, ~328.5 J).
   No lavd flag or foreground pinning improves on it.
2. **bpfland:** good at 12 hogs (209 µs, stable, RPS 368) but **do not
   select for >12-hog overload on 1.1.5/7.3.9**: 24-hog wake p99 5896 µs
   vs EEVDF 3212 µs, driven by preemption pressure. `--no-preempt` fixes the
   p99 but collapses p50 and RPS.
3. **Mixed compile + fio:** kernel EEVDF still has the best wake p99 and fio
   IOPS; among p2dq configs, `--deadline` is best for request p99/RPS/fio, but
   on genuine NVMe disk I/O both p2dq configs lose ~72% of fio IOPS.
4. **Uniform or imbalanced batch:** kernel EEVDF suffices; rusty adds ~86×
   migrations with no throughput/fairness gain.
5. **GPU under CPU contention:** avoid `scx_cosmos` on this AMD/Mesa stack
   (−82% glmark2 FPS); `-g` is inert.
6. **Framework control:** `scx_eevdf` is ~2×/1.75× worse than kernel EEVDF
   at 12/24 hogs, consistent with the laptop's framework penalty.

## 6. Artifacts

- `notes_5600x.md` — full experiment log, preflights, and resume queue
- `results_5600x/` — 525 raw result rows across 8 summary CSVs, per-run logs,
  `.stats`, `.perf`, `.stress`, `.fio.json`, `.glmark.csv`, `runqlat_*.txt`,
  `bpftrace_*.txt`, `*.threads`
- `results_5600x/consolidated_5600x.csv` and `results_5600x/SUMMARY.md`
- `scripts_5600x/` — adapted scripts (`preflight.sh`, `wait_gate.sh`,
  `run_*`, `parse_*`, `compare_runs.py`, `report_summary.py`, `consolidate.py`,
  `normalized_jain.py`, `interleaved_plan.py`, `run_bpftrace_case.sh`,
  `parse_bpftrace.py`, `run_glmark_diag.sh`, `parse_glmark_threads.py`)
- `tools/bpftrace_wakeup.bt` — microsecond wakeup-to-run tracing script
- Cross-machine reports: `FINAL_REPORT.md`, `LAPTOP_FINAL_RESULTS.md`
