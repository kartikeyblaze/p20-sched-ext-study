# P20 third-machine notes — AMD Ryzen 5 5600X desktop

Study: `sched_ext` schedulers vs CachyOS EEVDF — tail latency, throughput, fairness.
This is a **third machine** (distinct from the Ryzen 5 3600 desktop and Core 5 210H
laptop in `FINAL_REPORT.md`). All new data is kept in `results_5600x/` with the
label prefix `d5600x_` so existing laptop/desktop CSVs, `final_results/`, and
`paper/` remain untouched.

Baseline wording for any write-up: "EEVDF as shipped in linux-cachyos 7.3.9-1
(CachyOS patch set, Clang LTO + AutoFDO + Propeller)." Never call it vanilla
EEVDF. Kernel differs from the 7.3.5-2-cachyos used on machines 1 and 2.

## Environment (verified 2026-12-23, 11:05 IST)

| Item | Value |
|---|---|
| CPU | AMD Ryzen 5 5600X, 6 cores / 12 threads, SMT 2 |
| Architecture | `x86_64`, AuthenticAMD family 25 / model 33 / stepping 2 (Zen 3 "Vermeer"), microcode `0xa201213`; `CONFIG_X86_64=y`, `CONFIG_SCHED_CLASS_EXT=y`; all `scx-*` binaries `x86_64-unknown-linux-gnu` (re-verified 2026-12-24 on resume) |
| L3 | **1 instance, 32 MiB, shared by CPUs 0-11** (single CCX) |
| SMT siblings | (0,6), (1,7), (2,8), (3,9), (4,10), (5,11) |
| Kernel | `7.3.9-1-cachyos` (previous machines: `7.3.5-2-cachyos`) |
| Kernel config | `CONFIG_HZ=1000`, `CONFIG_PREEMPT=y`, `CONFIG_SCHED_CLASS_EXT=y`, no `nohz_full` |
| `sched_ext` at baseline | `disabled`, no `scx_*` process |
| Governor | `performance` on all 12 CPUs |
| `perf_event_paranoid` | `-1` |
| GUI | Hyprland (kept running, same as machine 1) |
| RAM / storage | 31 GiB, `/` on NVMe (`nvme0n1p2`), `/tmp` tmpfs 16 GiB |
| GPU | AMD Navi 21 (RX 6800/6800 XT / 6900 XT), `amdgpu`, `gpu_busy_percent` available; **no NVIDIA/NVML/nvcc** |
| Scheduler version | `scx-scheds 1.1.5` (bpfland/rusty/p2dq/lavd/eevdf `1.1.5`, cosmos `1.1.8`); previous machines used `1.1.4` |
| Benchmark tools | `schbench-git`, `sysbench`, `perf 7.3.9-1`, `rt-tests` (`runqlat`), `bcc-libbpf-tools`, `fio`, `stress-ng`, `glmark2` |
| Power | Desktop, no battery / `platform_profile` |
| Load gate | 1-minute load <= ~0.4; 5/15-minute values are context |
| Background | `opencode`, Hyprland, `nautilus`, `kitty`, `vicinae`, `noctalia`, `ananicy-cpp`, `tailscaled` |

### Known differences from machines 1 and 2 (not exact replication)

1. Single shared L3: topology matches the laptop's "one L3" property, not the
   3600 desktop's 2× L3 / two CCX. Dual-CCX/virtual-LLC ablations are N/A.
2. Kernel 7.3.9-1 instead of 7.3.5-2; `scx-*` 1.1.5/1.1.8 instead of 1.1.4.
   Flags removed since 1.1.4: `scx_bpfland --disable-smt`, `scx_p2dq --enable-eas`,
   `scx_p2dq --virt-llc-enabled`. Option sets were re-checked via `--help`.
3. AMD GPU: CUDA kernel loop, `nvidia-smi dmon`, NVML-based `scx_cosmos -g`
   detection, and Nsight Systems are not applicable. glmark2 jellyfish can be
   run with `scx_cosmos` generic policy; GPU busy sampling uses
   `/sys/class/drm/card*/device/gpu_busy_percent`.
4. RAPL: `power/energy-pkg/` available; `power/energy-cores/` absent.
5. `~/p20` did not exist initially; symlink `~/p20 -> /home/kartikey/Documents/p20`
   created so the original scripts' path assumptions resolve.

## Protocol and tooling

- Scripts in `scripts_5600x/` are adapted copies of `scripts/` pointing at
  `results_5600x/`, using label prefix `d5600x_`. Original scripts untouched.
- User starts/stops every scheduler with `sudo`; the assistant performs
  preflight checks and runs benchmarks/parsers. No `sudo` is used by the agent.
- Standard preflight before every batch: kernel, `sched_ext` state/ops,
  scheduler process + args + fresh `--stats 5` log, `perf_event_paranoid`,
  all 12 governors, `uptime` (1-min gate), stray benchmark processes.
- Workloads (mirroring machines 1 and 2):
  - **Sweep:** `schbench -m 1 -t 2 -r 30` with 0/6/12/24 `stress-ng --cpu 1`
    hogs; 1 discarded warm-up + 10 repeats (Tier A used 5, Tier B 10).
  - **Rusty uniform:** `sysbench cpu --threads=12 --cpu-max-prime=20000 --time=20`
    + 12 single-CPU stress-ng hogs (Jain's index) + `perf stat` counters.
  - **Rusty imbalanced:** 12 single-CPU stress-ng hogs, 4×30 s matrixprod,
    4×15 s prime, 4×8 s fft; Jain's index from `/proc/<pid>/schedstat`
    CPU-time sampling, `perf stat` counters.
  - **p2dq mixed:** 12-way parallel gcc compile loop + 4-job fio randread
    (256 MB) + foreground schbench; `perf stat` context-switches,
    cpu-migrations, cache-misses.
  - **lavd / placement:** sweep with foreground pinned to a CPU subset via
    `taskset`, plus policy variants.
  - **cosmos / GPU:** glmark2 jellyfish 1280×720 offscreen 20 s under 12 hogs;
    CUDA part N/A.
  - **Reference-paper controls:** `perf bench sched pipe -l 1000000`, NPB-MPI BT.A.
  - **Tier B:** short-slice EEVDF (100/500/1000 µs, `tools/set_slice`),
    `runqlat` overlapping cross-check, RAPL energy.

## Experiment log

### Batch 0 — warm-up validation (11:07 IST)
`d5600x_eevdf_stat10_sweep_warmup`, 12 hogs, EEVDF (`sched_ext=disabled`):
wake p99 2076 µs, p99.9 2492 µs, request p99 11888 µs, RPS 192.87.
Output format matches `parse_sweep.py`.

### Batch 1 — EEVDF 10-repeat baseline sweep (11:09–11:34 IST)
`REPS=10 ./scripts_5600x/run_sweep_reps.sh eevdf_stat10 0 6 12 24`
Preflight: kernel 7.3.9-1-cachyos, `sched_ext=disabled`, performance ×12,
paranoid -1, 1-min load 0.15, no stray benchmark processes. 40 valid runs,
no errors. Median wake p99 (range), wake p99.9, request p99, RPS, hog bogo:

| Hogs | wake p99 µs (range) | wake p99.9 µs | req p99 µs | RPS | hog bogo/s |
|---:|---:|---:|---:|---:|---:|
| 0 | 4 (4-5) | 50 | 4008 | 512 | — |
| 6 | 5 (5-5) | 6 | 6296 | 409 | 11966 |
| 12 | 1912 (1782-2260) | 2496 | 12560 | 191 | 18184 |
| 24 | 3212 (3212-3212) | 3520 | 41856 | 128 | 18338 |

12-hog wake p99 is stable (no bimodal p50/p99 split like machines 1/2); the
24-hog p99 is exactly 3212 µs in all 10 runs (matching both other machines'
EEVDF 24-hog plateau of 3212/3220 µs). Load average right after the batch was
15.46 / 13.12 / 10.53; wait for the 1-minute gate before starting the next batch.

### Batch 2 — bpfland 10-repeat sweep (11:38–12:05 IST)
Preflight: `sched_ext=enabled`, `ops=bpfland_1.1.5`, process
`scx_bpfland --stats 5`, fresh `results_5600x/bpfland_stat10.stats` with live
counters, performance ×12, paranoid -1, gate clean at 1-min load 0.30
(11:38:34). 40 valid runs, no errors. Median wake p99 (range), p99.9,
request p99, RPS, hog bogo, scx CPU %:

| Hogs | wake p99 µs (range) | wake p99.9 | req p99 | RPS | hog bogo/s | scx% |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 5 (5-5) | 6 | 3960 | 517 | — | 0.00 |
| 6 | 6 (6-6) | 22 | 7320 | 383 | 11988 | 0.00 |
| 12 | **209 (138-305)** | 754 | 8304 | 368 | 16824 | 0.03 |
| 24 | **5896 (3716-8240)** | 6496 | 46912 | 229 | 17667 | 0.00 |

EEVDF vs bpfland exact Mann-Whitney / bootstrap median ratio:
- 6 hogs: 5 -> 6 µs, ratio 1.200 [1.200,1.200], p=1.08e-5 (near-neutral absolute cost)
- 12 hogs: 1912 -> 209 µs, ratio 0.111 [0.086,0.133], p=1.08e-5, Cliff's delta 1.0.
  Stable ~0.1-0.3 ms tail, **not** the bimodal 9/999 µs of machines 1/2.
- 24 hogs: 3212 -> **5896 µs**, ratio 1.836 [1.222,1.968], p=1.08e-5,
  Cliff's delta -1.0. **Major new negative boundary condition**: bpfland 1.1.5
  on this single-L3 CPU loses badly under 24-hog overload, while RPS still
  rises 128 -> 229. This reverses the 24-hog result on both earlier machines
  (1005 / 1007 µs). Needs runqlat cross-check and a 1.1.5-flag investigation
  (e.g. `--no-preempt`, `--no-vtime-borrowing`, `-s`) in Tier B.

Stats during the 24-hog overload show intervals with `borrowed ~4800-5000`,
`preempts ~4700-4900`, `moved ~800-1300`, `direct: 0`, consistent with heavy
borrowing/preemption pressure under overload.

### Batch 3 — `scx_eevdf` framework control (12:13–12:26 IST)
Preflight: `ops=eevdf_1.1.5_x86_64_unknown_linux_gnu`, process
`scx_eevdf --stats 5`, fresh stats (`slice 2800 us`, `tick 1000 us`,
`proxy execution off: not supported by the kernel`), performance ×12,
paranoid -1, gate clean at 1-min load 0.36. 20 valid runs (5 repeats × 4
hog levels), label `eevdfext_stat5`, `config=scx-eevdf` in `sweep_summary.csv`.

| Hogs | wake p99 µs (range) | wake p99.9 | req p99 | RPS | scx% |
|---:|---:|---:|---:|---:|---:|
| 0 | 5 (5-6) | 14 | 4012 | 512 | 0.03 |
| 6 | 8 (8-8) | 10 | 6296 | 407 | 0.00 |
| 12 | 3916 (2860-5384) | 5640 | 19104 | 175 | 0.03 |
| 24 | 5640 (5640-5640) | 5688 | 14512 | 179 | 0.00 |

At 12/24 hogs scx_eevdf is ~2.0x / 1.75x worse than kernel EEVDF. The 24-hog
5640 µs plateau matches the laptop's `scx_eevdf` result (5624/5640 µs), so the
framework-matched control is consistent across machines. Under 24 hogs
bpfland 1.1.5 (5896 µs) is slightly worse even than `scx_eevdf` here — a new
configuration/kernel-version boundary condition.

### Batch 4 — D1 short-slice EEVDF (12:30–13:00 IST)
`sched_ext=disabled`, 10 repeats at 12 hogs for each foreground slice via
`tools/set_slice`, plus the existing `eevdf_stat10` default control. All gates
passed before each batch. Median wake p99 / wake p99.9 / request p99 / RPS /
hog bogo:

| Slice | wake p99 µs (range) | p99.9 | req p99 | RPS | hog bogo/s |
|---|---:|---:|---:|---:|---:|
| EEVDF default | 1912 (1782-2260) | 2496 | 12560 | 191 | 18184 |
| 100 µs | **859 (697-921)** | 1058 | 42820 | 104 | 18500 |
| 500 µs | 1622 (1610-1634) | 1828 | 39740 | 107 | 18620 |
| 1000 µs | 3044 (3044-3060) | 3208 | 27650 | 110 | 18650 |

Unlike the laptop (where 100/1000 µs hurt wake latency), 100 µs lowers wake p99
here, but **all three short slices roughly halve RPS and more than double
request p99** while raising hog throughput ~2%. No short slice reproduces
bpfland's 209 µs wake tail without a large request/throughput penalty.

### Batch 5 — kernel EEVDF workload baselines (13:00–13:24 IST)
All `sched_ext=disabled`, performance ×12, paranoid -1, gated.
- Uniform rusty (`REPS=5`): sysbench 12771 events/s, hog bogo 19540,
  Jain 0.9999, context switches 11080, cpu-migrations 70.
- Imbalanced rusty (`REPS=10`, 4×30 s matrixprod + 4×15 s prime + 4×8 s fft):
  Jain on CPU time 0.7677 (0.767577-0.767839), migrations 391,
  context switches 18360, hog bogo 22090. Close to the laptop's 0.7675
  baseline, so the imbalanced design transfers to this machine.
- p2dq mixed (`REPS=5`): wake p99 1622 µs, wake p99.9 1658, request p99 16420,
  RPS 253, fio 362k IOPS, cache misses 15.31B, cpu-migrations 40640.

### Batch 6 — kernel EEVDF remaining baselines (13:31–13:54 IST)
First attempt failed at the energy warm-up because this CPU has
`power/energy-pkg/` and `power_core/energy-core/` but **not**
`power/energy-cores/` (perf stat exited before writing the `.perf` file).
Patched `scripts_5600x/run_energy.sh` to use `-e power/energy-pkg/` only and
reran cleanly. All gates passed.
- RAPL energy, mixed workload, 10 repeats: package energy **329.3 J**
  (328.99-329.63) over 30 s; wake p99 1622 µs, request p99 16130, RPS 256.6.
- `perf bench sched pipe -l 1000000`, 5 repeats: idle **1.653 µs/op**
  (1.616-1.747, 605k ops/s); with 12 hogs **4.315 µs/op** (4.234-4.575,
  232k ops/s).
- glmark2 jellyfish 1280×720 offscreen under 12 hogs, 5 repeats: **5517 FPS**
  (5468-5533), frame 0.181 ms. (Absolute FPS differs from the 3600 desktop's
  RTX 2070 Super setup; use relative deltas only.) No NVML/dmon on this AMD GPU,
  so `gpu_idle_samples` is 0; `/sys/class/drm/card1/device/gpu_busy_percent`
  is sampled instead.

### Batch 7 — `scx_rusty` default (14:03–14:26 IST)
Preflight: `ops=rusty_1.1.5`, process `scx_rusty --stats 5`, fresh
`rusty_default.stats` (`DOM[00] mask= fff`, single L3 domain, internal `mig=0`
in all intervals), performance ×12, paranoid -1, gate clean at 0.37.
- Uniform rusty (5 vs 5 EEVDF): sysbench 12789 vs 12771 events/s; Jain
  1.0000 vs 0.9999; hog bogo 19520 vs 19540; context switches 12250 vs 11080;
  perf cpu-migrations **6029 vs 70 (~86x)**.
- Imbalanced rusty (10 vs 10 EEVDF): Jain on CPU time 0.7678 vs 0.7677
  (no fairness gain); hog bogo 20460 vs 22090 (~7% lower);
  perf cpu-migrations 3316 vs 391 (~8.5x); context switches 19850 vs 18360;
  cache misses (r1) 70.9B vs 68.6B.
- `perf bench sched pipe` idle: 3.878 µs/op vs EEVDF 1.653 (~2.3x worse),
  matching the desktop's 3.94 vs 1.72 boundary condition.
- NPB BT.A (5 repeats): 4 ranks 14523 Mop/s (11.59 s); 9 ranks 24686 Mop/s
  (6.82 s). **Kernel EEVDF NPB baseline still needed** for comparison.
- Stats again show internal `mig=0` throughout even in default mode on a single
  L3, so perf cpu-migrations is not a clean counter of rusty's own balancer.

### Batch 8 — `scx_rusty --no-load-balance` (14:56–15:13 IST)
Preflight: `scx_rusty --no-load-balance --stats 5` active, fresh
`rusty_nolb.stats` (`DOM[00] mask= fff`, internal `mig=0`), performance ×12,
paranoid -1, gate clean at 0.14.
- Uniform (5): sysbench 12789 events/s (= default rusty, EEVDF 12771),
  Jain 1.0000, hog bogo 19540, perf cpu-migrations **6109** (default 6029,
  EEVDF 70) — no migration reduction, matching the laptop's clean rerun.
- Imbalanced (10): Jain on CPU time 0.7677 (= EEVDF; default rusty 0.7678),
  hog bogo 20030 (default 20460, EEVDF 22090), perf cpu-migrations 3305
  (default 3316, EEVDF 391).
- `perf bench sched pipe` idle: 4.003 µs/op (default rusty 3.878, EEVDF 1.653).
- Verdict: `--no-load-balance` changes neither perf migrations nor
  throughput/fairness on this single-L3 machine; same boundary condition as
  the laptop's clean rerun.

### Pause 15:13–23:31 IST
User paused for ~8 h. On resume, preflight at 23:31:01 caught rusty
unregistering 6 s before p2dq attached; re-checked at 23:31:14:
`ops=p2dq_1.1.5`, process `scx_p2dq --stats 5`, fresh
`p2dq_default.stats` (`Single LLC detected`, kernel energy model unavailable ->
frequency-based estimates), performance ×12, paranoid -1, 1-min load 0.21,
kernel and GUI unchanged. No benchmark was started during the transition.

### Batch 9 — `scx_p2dq` default (23:31–23:54 IST)
Preflight: `ops=p2dq_1.1.5`, process `scx_p2dq --stats 5`, fresh
`p2dq_default.stats` (`Single LLC detected`, kernel energy model unavailable ->
frequency-based estimates), performance ×12, paranoid -1, gate clean at 0.33.

| Workload | Metric | EEVDF | p2dq default |
|---|---|---:|---:|
| mixed (5) | wake p99 µs | 1622 | 1994 (1994-2002) |
| mixed | wake p99.9 µs | 1658 | 3004 |
| mixed | request p99 µs | 16420 | **12750** |
| mixed | RPS | 253 | 234 |
| mixed | fio IOPS | 362k | 293k (-19%) |
| mixed | cache misses | 15.31B | 15.96B (+4%) |
| mixed | cpu-migrations | 40640 | 251900 (~6.2x) |
| energy (10) | energy-pkg J | 329.3 | 328.1 (~neutral) |
| perf bench idle (5) | usecs/op | 1.653 | **1.070 (-35%)** |
| NPB BT.A 4 ranks (5) | Mop/s | pending | 14530 |
| NPB BT.A 9 ranks (5) | Mop/s | pending | 24686 |

Unlike the 3600 desktop's 6x wake-p99 regression under p2dq 1.1.4, this
single-L3 machine shows the laptop-like pattern (mild wake/fio penalty,
improved request p99, much better ping-pong).

### Batch 10 — `scx_p2dq --deadline` (00:03–00:27 IST, Dec 24)
Preflight: `scx_p2dq --deadline --stats 5`, fresh `p2dq_deadline.stats`,
performance ×12, paranoid -1, gate clean at 0.12.

| Workload | Metric | EEVDF | p2dq default | p2dq --deadline |
|---|---|---:|---:|---:|
| mixed (5) | wake p99 µs | 1622 | 1994 | 2002 (1998-2002) |
| mixed | wake p99.9 µs | 1658 | 3004 | 2772 |
| mixed | request p99 µs | 16420 | 12750 | **10450** |
| mixed | RPS | 253 | 234 | 245 |
| mixed | fio IOPS | 362k | 293k | 323k |
| mixed | cpu-migrations | 40640 | 251900 | 260500 |
| energy (10) | energy-pkg J | 329.3 | 328.1 | 328.3 |
| perf bench idle (5) | usecs/op | 1.653 | 1.070 | 1.054 |
| NPB 4/9 ranks (5) | Mop/s | pending | 14530 / 24686 | 14540 / 24690 |

`--deadline` remains the best p2dq config for request p99, RPS and fio, with
wake p99 essentially unchanged from default and still above kernel EEVDF —
matching the laptop's conclusion.

### Batch 11 — `scx_p2dq -r 50 --wakeup-preemption -y` (01:01–01:05 IST)
Fresh `p2dq_interactive.stats`, gate clean at 0.18, 5 mixed runs.
Median wake p99 1990 µs (1982-1998), p99.9 2996, request p99 12528, RPS 234.5,
fio 295k IOPS, cache misses 15.97B, cpu-migrations 253391 — effectively
identical to p2dq default (1994 / 3004 / 12750 / 233.8 / 293k / 15.96B /
251900), confirming the laptop's verdict that these flags add no benefit.

### Batch 12 — `scx_lavd` default (01:09–01:46 IST, paused mid-pinned-sweep)
Preflight: `lavd_1.1.5` (`Autopilot mode is enabled`, homogeneous machine ->
completion-time migration disabled, `Energy model won't be used for CPU
preference order`, pinned task slice mode 5000 us), fresh `lavd_default.stats`,
performance ×12, paranoid -1, gate clean at 0.37.

Full default sweep (5 repeats × 4 hog levels) median wake p99 / p99.9 /
request p99 / RPS / hog bogo vs kernel EEVDF (10 repeats):

| Hogs | EEVDF p99 | lavd p99 (range) | lavd p99.9 | lavd req p99 | lavd RPS | lavd bogo/s |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 4 | 10 (8-11) | 187 | 4012 | 515 | — |
| 6 | 5 | 9 (9-10) | 102 | 7272 | 444 | 11550 |
| 12 | 1912 | **13 (13-14)** | 200 | 9232 | 330 | 17090 |
| 24 | 3212 | **11 (11-11)** | 65 | 10060 | 319 | 17140 |

This is the strongest latency result on this machine so far: 12 hogs 1912 ->
13 µs and 24 hogs 3212 -> 11 µs, with RPS 191 -> 330 and 128 -> 319, at ~6%
lower hog throughput. Unlike bpfland 1.1.5, lavd 1.1.5 does **not** regress at
24 hogs.
- RAPL energy (10 vs 10 EEVDF): 328.5 J vs 329.3 J (neutral); wake p99 30.5 µs,
  request p99 8720, RPS 342.6.
- Pinned foreground (`PIN_CPUS=0-5`, one SMT thread per core): 3 complete repeats
  (r1-r3) at 4 hog levels. 12 hogs wake p99 17 (16-17), RPS 310; 24 hogs
  wake p99 14 (14-16), RPS 306 — slightly **worse** than unpinned lavd, so
  hard pinning to 6 CPUs does not reproduce the laptop's pinned gain here
  (no P/E asymmetry on this CPU). r4/h24 was interrupted and its partial
  files removed; `sweep_summary.csv` regenerated from 162 complete rows.

### Pause state — 01:47 IST 2026-12-24
User asked to save progress and resume tomorrow. Running chain was stopped by
SIGTERM; no benchmark/stress processes remain. State: `sched_ext=enabled`,
`ops=lavd_1.1.5`, process `scx_lavd --stats 5`, performance ×12,
`perf_event_paranoid=-1`, GUI running, load decaying from 18.95.
**User should stop `scx_lavd` before leaving** (or confirm it is stopped on
resume); baseline state for remaining kernel-EEVDF controls requires
`sched_ext=disabled`.

Completed batches: 0–12 (EEVDF 10-repeat sweep; bpfland 10-repeat sweep;
`scx_eevdf` 5-repeat; D1 short slices 100/500/1000 µs; EEVDF uniform/imbalanced
rusty, p2dq mixed, energy, perfbench idle+h12, glmark2; rusty default and
--no-load-balance uniform/imbalanced/perfbench/NPB; p2dq default, --deadline,
interactive mixed/energy/perfbench/NPB; lavd default full sweep, energy,
3/5 pinned repeats).

Resume queue, in order:
1. Verify environment/load gate; if `lavd` still active, finish the lavd phase
   first: rerun the pinned sweep cleanly (`PIN_CPUS=0-5 REPS=5
   ./scripts_5600x/run_pinned_batch.sh lavd`), plus lavd `perf bench` idle;
   then policy/energy variants with fresh stats each:
   `--performance` (energy + 12 hogs), `--powersave` (energy + 12 hogs),
   `--no-core-compaction` (12 hogs), `--no-preemption` (12 hogs), and
   `--balanced --cpu-pref-order 0-5,6-11` (12 hogs).
2. `scx_cosmos` generic (`--stats 5`): glmark2 (5) + energy (10); also test
   `-g` on AMD to document NVML behavior. CUDA/Nsight N/A.
3. Kernel EEVDF (`sched_ext=disabled`) pending controls: NPB BT.A 4/9 ranks
   (5 each), foreground-pinned sweep (`PIN_CPUS=0-5`, 12/24 hogs, 5), and
   `runqlat` overlapping baseline cross-check (needs user `sudo runqlat 1`).
4. `scx_bpfland` 24-hog regression investigation + `runqlat` overlapping
   cross-check: fresh stats with `--no-preempt`, `--no-vtime-borrowing`, and
   `-m all` at 24 hogs (5 repeats each), plus `runqlat 1` during default
   bpfland 12/24-hog sweep.
5. Rebuild consolidated `results_5600x/` summary tables/plots and update
   `FINAL_REPORT.md` / paper if the user wants a three-machine write-up.

### Resume 2026-12-24 11:05 IST — post-reboot preflight
Machine had rebooted during the pause: `sched_ext=disabled` (lavd stopped),
`perf_event_paranoid=2` (reset by reboot). User restored `-1`; verified RAPL
`perf stat -a -e power/energy-pkg/` working (25.81 J in 1 s), kernel
7.3.9-1-cachyos, performance ×12, GUI running, 1-min load 0.25.

### Batch 13 — kernel EEVDF NPB, pinned control, runqlat cross-check (11:06–11:35)
- NPB BT.A (5 repeats, Mop/s total): EEVDF **14533 / 24700** at 4/9 ranks;
  rusty default 14520 / 24680; p2dq default 14530 / 24720; p2dq --deadline
  14540 / 24690. All identical within noise — **no 4-rank sched_ext slowdown**
  here, unlike the dual-CCX 3600 desktop's ~40% penalty; supports the
  topology explanation.
- EEVDF foreground-pinned (`PIN_CPUS=0-5`, 5 repeats × 4 levels): 12 hogs
  wake p99 1626 (unpinned 1912), RPS 157 (unpinned 191); 24 hogs p99 3212
  (same), RPS 83 (unpinned 128). Pinning to 6 CPUs lowers throughput.
- `runqlat 1` overlapping cross-check (user sudo, 240 s; 5-repeat 12-hog
  `eevdf_xcheck` sweep): runqlat n=502724 events, bucketed p50 128-255 µs,
  p90 1024-2047, p99 2048-4095; 37.0% of events >=1024 µs, 33.0% in
  1024-2047. Overlapping schbench wake p99 median **1958 µs**
  (1790-2084), p99.9 2476-2548 — consistent with the ms-scale plateau.

### Batch 14 — lavd default pinned sweep + perf bench (11:39–11:57)
Fresh `lavd_default2.stats`, gate clean at 0.31, `PIN_CPUS=0-5` (one SMT
thread per core), 5 complete repeats × 4 hog levels:
| Hogs | lavd default p99 / RPS | lavd pinned p99 / RPS |
|---:|---:|---:|
| 0 | 10 / 515 | 10 / 513 |
| 6 | 9 / 444 | 10 / 461 |
| 12 | 13 / 330 | 14 (14-15) / 309 |
| 24 | 11 / 319 | 11 (11-11) / 307 |
Hard pinning gives no wake-p99 gain and ~6% lower RPS at saturation on this
homogeneous CPU (a clean contrast with the laptop's P/E placement effect).
`perf bench sched pipe` idle: 1.452 µs/op (EEVDF 1.653, p2dq 1.054).

### Batch 15 — `scx_lavd --performance` (12:10–12:26)
Fresh `lavd_perf.stats` (`performance: true`), gate clean at 0.05.
- RAPL energy (10): 328.3 J (lavd default 328.5, EEVDF 329.3); wake p99 39 µs,
  request p99 8944, RPS 338.6.
- 12-hog sweep (5): wake p99 12 µs (11-13), p99.9 188, request p99 9360,
  RPS 323.6, hog bogo 17120. Essentially equivalent to lavd default.

### Batch 16 — `scx_lavd --powersave` (12:59–13:14)
Fresh `lavd_powersave.stats` (`Powersave mode is enabled`, `powersave: true`),
gate clean at 0.31.
- RAPL energy (10): 328.3 J (= `--performance` 328.3, lavd default 328.5,
  EEVDF 329.3); wake p99 37.5 µs, request p99 8880, RPS 340.9.
- 12-hog sweep (5): wake p99 13 µs (12-14), RPS 321.8. No power or
  performance difference between lavd power modes, matching the laptop's
  energy result (OS governor stays `performance` throughout).

### Batch 17 — `scx_lavd --no-core-compaction` (14:20–14:24)
Fresh `lavd_nocomp.stats` (`no_core_compaction: true`), gate clean at 0.07.
12-hog sweep (5): wake p99 13 µs (11-14), request p99 9424, RPS 323.3 —
equivalent to default (13 µs, 330 RPS).

### Batch 18 — `scx_lavd --no-preemption` (14:29–14:33)
Fresh `lavd_nopreempt.stats` (`no_preemption: true`), gate clean at 0.38.
12-hog sweep (5): wake p99 12 µs (12-14), request p99 9456, RPS 322.9 —
equivalent to default; no latency gain, matching the laptop's clean rerun.

### Batch 19 — `scx_lavd --balanced --cpu-pref-order 0-5,6-11` (15:59–16:03)
Fresh `lavd_cpuorder.stats` (`balanced: true`, `cpu_pref_order: "0-5,6-11"`),
gate clean at 0.05. 12-hog sweep (5): wake p99 12 µs (11-13), request p99
9328, RPS 323.7. Equivalent to default — on this homogeneous single-L3 CPU
none of the lavd policy flags (performance, powersave, no-core-compaction,
no-preemption, cpu-pref-order) changes the outcome; lavd's large latency/RPS
gain is its default policy itself.

### Batch 20 — `scx_cosmos` generic (16:07–16:30)
Fresh `cosmos_default.stats` (`cosmos_1.1.8`, `NUMA nodes: 1`,
`Disabling NUMA optimizations`, `gpu_dispatches=0` throughout), gate clean
at 0.39.
- **glmark2 jellyfish under 12 hogs (5): 967 FPS (938-989), frame 1.034 ms
  vs EEVDF 5517 FPS (5468-5533), 0.181 ms — −82% FPS regression** on
  AMD Radeon RX 6800 XT / Mesa 26.3.2. Verified from raw `.glmark.csv`;
  not a parser artefact. Stats show `ev_dispatches=0` and `gpu_dispatches=0`
  throughout, so no GPU-aware dispatch path was active; the regression is
  generic cosmos policy on this AMD GPU stack, a strong negative boundary
  condition contrasting with the desktop's RTX 2070 Super cosmos gain.
- RAPL energy (10): 329.1 J (EEVDF 329.3) — neutral; wake p99 29.5 µs,
  request p99 8848, RPS 335 (similar to lavd).
- `perf bench sched pipe` idle: 2.719 µs/op (EEVDF 1.653; desktop cosmos
  2.89 vs 1.72, same ~1.6-1.7x boundary condition).
- NPB BT.A 4/9 ranks: 14536 / 24681 Mop/s (= EEVDF, no slowdown).

### Batch 21 — `scx_cosmos -g` AMD check (17:10)
Fresh `cosmos_gpu.stats`, `scx_cosmos -g --stats 5` started without error on
AMD, but `gpu_dispatches=0` in all 16 stat intervals (NVML unavailable, so
GPU-aware path inert). One glmark2 jellyfish verification run: 947 FPS,
frame 1.057 ms — same as generic cosmos (967 FPS, 1.034 ms), confirming `-g`
adds nothing here.

### Batch 22 — bpfland `runqlat` cross-check at 12 hogs (17:16–17:20)
User started `scx_bpfland --stats 5` and `timeout 240 sudo runqlat 1`
concurrently; 5-repeat 12-hog `bpfland_xcheck` sweep overlapped the capture.
Gate clean at 0.14.

| Tool / metric | EEVDF (`eevdf_xcheck`) | bpfland (`bpfland_xcheck`) |
|---|---:|---:|
| schbench wake p99 µs | 1958 (1790-2084) | **286 (190-314)** |
| schbench wake p99.9 µs | 2476-2548 | 783-931 |
| schbench RPS | 191 | 364 |
| runqlat events | 502724 | 825362 |
| runqlat p50/p90/p99 bucket | 128-255 / 1024-2047 / 2048-4095 | 32-63 / 512-1023 / 1024-2047 |
| runqlat share >=1024 µs | 37.04% | **1.85%** |

The independent tool strongly supports the stable 12-hog bpfland win; the
10-repeat 12-hog result (209 µs, range 138-305) is consistent with this
5-repeat check.

### Batch 23 — `scx_bpfland --no-preempt` at 24 hogs (17:34–17:38)
Fresh `bpfland_nopreempt.stats` (`preempts: 0` throughout), gate clean at 0.08.
Wake p50 1001 µs, p90 2002, p99 **2996 µs (all 5 identical)**, p99.9 3172,
request p99 59460, RPS 105, hog bogo 18440. Removes the 5896 µs overload tail
(slightly below EEVDF's 3212) but destroys interactive responsiveness
(p50 8 -> 1001 µs) and RPS (229 -> 105, below EEVDF's 128).

### Batch 24 — `scx_bpfland --no-vtime-borrowing` at 24 hogs (22:30–22:34)
Fresh `bpfland_novtime.stats` (`borrowed: 0`, `preempts ~600-770` in stats),
gate clean at 0.11. Wake p50 2042 (bimodal 5-2132), p90 4076,
p99 **6136 (4152-6456)**, request p99 71300, RPS 95. Worse than default
bpfland (5896 / 229) — vtime borrowing is not the cause of the regression.
Mechanism conclusion: overload regression comes from excessive preemption
(~4700-4900 per 5 s interval in default 24-hog stats), and neither disabling
borrowing nor domain selection explains it.

### Batch 25 — `scx_bpfland -m all` at 24 hogs (22:39–22:43)
Fresh `bpfland_mall.stats`, gate clean at 0.36. Wake p50 8 µs, p90 9 (9-2292),
p99 **4424 µs (3812-6472)**, p99.9 6552, RPS 234, hog bogo 17610 — same
overload regression as default (5896 µs), so primary-domain selection is not
the cause.

### Final consolidation — 2026-12-24
- All 25 batches complete (476 result rows; 240 sweep + 15 uniform rusty +
  20 p2dq + 30 imbalanced rusty + 70 energy + 40 perfbench + 50 NPB +
  11 cosmos).
- `scripts_5600x/consolidate.py` produced `results_5600x/consolidated_5600x.csv`
  and `results_5600x/SUMMARY.md`.
- Full third-machine write-up: `D5600X_FINAL_RESULTS.md`; concise cross-machine
  appendix added as section 8 of `FINAL_REPORT.md`.
- Current state: `sched_ext=enabled`, `ops=bpfland_1.1.5`
  (`scx_bpfland -m all --stats 5`), performance ×12, paranoid -1, GUI running.
  No benchmark processes. User can stop the scheduler at will.

### Full three-machine integration — 2026-12-24 23:24 IST
User chose full integration. Completed:
- Rewrote `FINAL_REPORT.md` as a true three-machine report (sections 1-7,
  all tables and plot references covering 3600 / 210H / 5600X).
- `scripts/analyze_three_machines.py` -> `final_results/consolidated_three_machines.csv`
  (667 metric rows) and 5 `three_machine_*.png` plots in `final_results/plots/`.
- Updated `paper/paper.tex` (three-machine setup table, abstract/intro,
  third-machine results subsection with `tab:third`, `fig:three`, `fig:gpu3`,
  updated selection table, threats/limitations/future work). Installed TeX
  packages on this machine, compiled `paper.pdf` with `latexmk -pdf`:
  **6 pages, 0 overfull boxes, 0 LaTeX errors** at that stage. Updated `paper/README.md`.

### Review-response measurements and paper fixes — 2026-12-25
Following the paper review, additional 5600X baselines and controls were run
(load-gated, `perf_event_paranoid=-1`):
- **Administrator hog-priority baselines (10 repeats, 12 hogs):** `nice -n 19`
  wake p99 1610 (1610-1610), RPS 178, hog bogo 17870; `SCHED_IDLE`
  wake p99 1610 (1610-1610), RPS 285, hog bogo 17130; EEVDF default
  1912 / 191 / 18184. Neither reproduces bpfland 209 µs or lavd 13 µs.
- **Oversubscribed imbalanced fairness (24 tasks on 12 CPUs, 10 repeats):**
  normalized Jain (CPU time / observed lifetime) EEVDF 0.953016
  (0.951757-0.956231) vs `scx_rusty` default 0.952435 (0.952382-0.952495);
  exact Mann-Whitney p=0.0015 (Cliff's δ=0.80 favoring EEVDF, absolute gap
  0.0006); perf migrations 784 -> 74316 (~95×), cache misses 89.5B -> 83.1B.
- **Corrected disk-fio mixed workload (NVMe file + JSON output, 5 repeats):**
  `/tmp` confirmed tmpfs by `findmnt -T /tmp`; patched `run_p2dq.sh` and
  `run_energy.sh` to use `results_5600x/p2dq_fiofile` + `--output-format=json`,
  and `parse_p2dq.py` to sum JSON read IOPS. EEVDF: wake p99 1306, req 11410,
  RPS 318.5, fio **55280** IOPS, migrations 157k. p2dq default: 2476 / 13140 /
  263.6 / **14650** / 447.9k. p2dq `--deadline`: 1550 / 8976 / 302.3 /
  **15350** / 533k. Real disk I/O reveals ~72% fio loss under p2dq, invisible
  in the earlier tmpfs runs (362k / 293k / 323k IOPS).
- **Paper/report review fixes:** two-mode bpfland reporting with Wilson interval,
  per-run plots, normalized Jain, NPB ranges table, qualified EAS energy claim,
  Cosmos raw-FPS figure, EEVDF-relative selection table, verified new
  references, real author emails, completed AI disclosure, setup facts table.
  `paper.pdf` recompiled: **8 pages, 0 overfull boxes, 0 LaTeX errors**.
- New helper scripts: `wait_gate.sh` fixed (`pgrep -x` avoids self-match),
  `run_nice_one.sh`, `run_nice_baseline.sh`, `run_imbalanced_oversub.sh`,
  `normalized_jain.py`, `interleaved_plan.py`, `tools/bpftrace_wakeup.bt`.
- **Narrow sudoers drop-in** `/etc/sudoers.d/p20-agent` (user-created, fish
  shell): NOPASSWD for `scx_*`, `pkill -x scx_*`, `bpftrace *`, enabling
  automated scheduler control and tracing by the agent.

### High-priority review follow-ups — 2026-12-25 afternoon
- **Cosmos −82% glmark2 diagnosis (3 repeats each, per-thread CPU time):**
  EEVDF 5438 FPS (5424-5509), glmark2 thread CPU time 7.61 s (7.60-7.62),
  11 threads, mean AMD GPU busy 10.1%, 1.40 ms CPU/frame; `scx_cosmos`
  1151 FPS (1142-1292), CPU time 2.18 s (2.17-2.44), 14 threads,
  GPU busy 5.0%, 1.89 ms CPU/frame; `gpu_dispatches=0` and
  `overload_events=0` throughout. Generic cosmos gives render threads ~3×
  less CPU and halves GPU utilization.
- **Microsecond `bpftrace` wakeup-to-run trace (5 cases, 45 s overlap):**
  EEVDF 12 hogs p99 [1024,2048) us (n=3285) vs schbench p99 1970;
  EEVDF 24 p99 [2048,4096) (n=1434) vs 3212; bpfland 12 p99 [4,8) (n=31883)
  vs 326; bpfland 24 p99 [4,8), p99.9 [8,16) (n=21548) vs schbench 3828;
  lavd 24 p99 [2048,4096) (n=28576) vs schbench 12. Scripts:
  `scripts_5600x/run_bpftrace_case.sh`, `parse_bpftrace.py`.
  Conclusion: ms-scale schbench plateaus are not direct kernel wakeup-to-run
  latency on bpfland/lavd; report with qualification.
- Paper/report updated with both findings; `paper.pdf` 8 pages, 0 overfull,
  0 LaTeX errors; pushed to `kartikeyblaze/p20-sched-ext-study`.

### Second-round review fixes — 2026-12-26
- **Figure 2 fixed**: `analyze_three_machines.py` `gpu_three()` now filters
  `mode=glmark` (previously medians mixed CUDA ~138 FPS with glmark ~22847 FPS,
  giving a spurious −98% bar). Corrected: +9.5% RTX 2070 Super, −82.0% RX 6800 XT.
- **Figure 1 fixed**: per-run scatter only, no median line connecting bimodal
  laptop bpfland points.
- **Hog cost corrected**: 5600X bpfland −7.5% at 12 hogs (18184→16824),
  −3.7% at 24 hogs; lavd −6.0% at 12 hogs (17090). Admin baseline table with
  request p99 added.
- **Fairness metric corrected**: `/proc/<tid>/schedstat` fields are CPU time,
  run_delay, pcount; earlier ~0.952 normalized Jain was a line-index-vs-seconds
  artifact. With trimmed windows and proper sample boundaries, normalized share
  is 1.0000 (Jain 1.0000) for EEVDF/rusty in 12- and 24-task designs.
- **glmark CPU/frame unit fixed**: 20 s scene → 0.070 vs 0.095 ms CPU/frame
  (+35%), not 1.40→1.89 ms.
- **TID-filtered `bpftrace` + real `run_delay`** (`sched_schedstats=1` enabled
  by user): `run_tid_trace.sh`, `parse_tid_trace.py`, `fairness_recompute.py`.
  Six cases (EEVDF/bpfland/lavd × 12/24 hogs) separate main/message/2 workers.
  Workers: EEVDF 70–88% of wakeups ≥500 µs, run_delay 104–110 ms/0.2 s;
  bpfland 12 0.26–0.38%, 2.5 ms; bpfland 24 0.10%, 74.4 ms (fresh wakeups
  4–7 µs but re-enqueue/preemption wait grows); lavd 23–25%, 25–27 ms
  (4× below EEVDF). Lead with RPS/request p99 and qualify schbench p99.
- Paper/report/AI disclosure updated (AI agent models named, no false "no other
  AI" claim), process language removed; `paper.pdf` 9 pages, 0 overfull/errors.
- **Item 8 (NPB placement):** `run_npb_placement.sh` + `--display-map` on 5600X:
  default `-np 4` binds ranks to SMT siblings L0/L6/L1/L7 (2 cores),
  `--bind-to core` gives full cores; EEVDF 14412 / 14406 Mop/s, bpfland 14407.
  3600 placement unavailable.
- **Item 10 (HRTICK/slice):** `CONFIG_SCHED_HRTICK=y`, `HRTICK` + `HRTICK_DL`
  active; `se.slice=100000` ns verified on all 4 schbench TIDs
  (`check_slice_apply.sh`) — control was applied correctly.
- **Item 11 (migration mechanism):** PID/TID-filtered `sched_migrate_task`
  (`run_migrate_trace.sh`) 372 (EEVDF) vs 18481 (rusty) ~50×, system-wide perf
  1320 vs 52321 ~40× — shared-queue dispatch on benchmark threads, not rusty's
  internal balancer (`mig=0`).
- **Equal-duration oversubscribed fairness test (closes item 5):** 24 identical
  15 s matrixprod tasks on 12 CPUs (fair share 0.5, ideal slowdown 2.0×;
  5 repeats each). EEVDF: Jain 0.9990 (0.9936–0.9997), 0.493 core, 2.18×
  slowdown, 451 migrations; rusty: Jain 0.9998 (0.9994–0.9999), 0.496 core,
  2.16× slowdown, 83686 migrations (~186×). Scripts:
  `run_equal_fairness.sh`, `parse_equal_fairness.py`. No meaningful fairness
  or slowdown benefit despite 186× churn.
- **Item 13 (interleaved energy):** first attempt had a `->` parser bug and was
  discarded; fixed `run_interleaved_energy.sh`, ran 2 randomized repeats × 4
  configs: EEVDF 320.12 J / RPS 321 / req 11200; p2dq default 321.54 / 266 /
  13200; p2dq --deadline 319.87 / 302 / 9040; lavd 321.63 / 347 / 8170. All
  energies within 0.55% — no scheduler energy advantage on 5600X.
