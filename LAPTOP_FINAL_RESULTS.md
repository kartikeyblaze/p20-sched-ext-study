# P20 laptop final results — 2026-11-28

## 1. Baseline, machine, and protocol

**Baseline definition:** EEVDF as shipped in linux-cachyos 7.3.5-2 (CachyOS patch set, Clang LTO + AutoFDO + Propeller). In the tables this is shortened to **kernel EEVDF**. `scx_eevdf` is a separate framework-matched control, not the baseline.

| Item | Value |
|---|---|
| Machine | Intel Core 5 210H laptop, 8 cores / 12 threads |
| CPU layout | P-cores `0-7`, E-cores `8-11`, one shared 12 MiB L3 |
| Kernel | `7.3.5-2-cachyos` throughout |
| Scheduler version | `1.1.4 x86_64-unknown-linux-gnu` for all tested `scx_*` schedulers |
| GUI | niri running throughout; browsers/chat/file managers closed; VPN/compositor left running |
| CPU frequency governor | `performance` on all 12 CPUs throughout |
| Platform profile | `performance` throughout |
| `perf_event_paranoid` | `-1` throughout |
| Power | AC/mains (`ADP1`) online throughout. Early notes record battery `Charging`; final post-suspend reruns record `Full`. Governor/profile were unchanged. |
| Repetitions | One discarded warm-up + 5 repeats per case; median and range reported |
| Stats | `--stats 5` captured for the whole scheduler lifetime from experiment 2 onward; experiment 1 has no stats file (documented deviation) |
| Load gate | After the 2026-11-28 user instruction, the assistant checks `uptime` immediately after scheduler activation; 1-minute load <= ~0.4 is the gate, 5/15-minute values are context only |

Workloads:

- **Sweep:** foreground `schbench -m 1 -t 2 -r 30` with 0/6/12/24 `stress-ng --cpu 1` hogs.
- **Rusty:** `sysbench cpu --threads=12 --cpu-max-prime=20000 --time=20`, 12 single-CPU `stress-ng` hogs, and `perf stat -a -e context-switches,cpu-migrations`; fairness by Jain's index.
- **p2dq mixed:** 12-way parallel gcc compile loop + 4-job fio randread (256 MB file) + foreground `schbench`.
- **lavd placement:** same sweep, with an additional foreground pinned to P-cores via `taskset -c 0-7`.

Primary data: `results/sweep_summary.csv`, `results/rusty_summary.csv`, `results/p2dq_summary.csv`. Excluded virtual-LLC rows are archived in `results/p2dq_virtllc_invalid.csv`. Full experiment log: `notes.md`.

---

## 2. Headline findings

| Goal | Best observed result | Comparison | Caveat |
|---|---|---|---|
| Lowest wake tail at 12 hogs | `scx_bpfland` default: **9 µs** | kernel EEVDF **1794 µs** | At 6 hogs bpfland is worse: **164 µs** vs EEVDF **10 µs**. Treat as saturation-specific. |
| Lowest wake tail at 24 hogs | `scx_bpfland` default: **1003 µs** | kernel EEVDF **3212 µs** | p99.9 is ~1007 µs; this is a large but still bimodal tail. |
| Best lavd wake tail | lavd with foreground P-pinned: **999 µs** at 12 hogs, **2996 µs** at 24 | lavd unpinned **2046 / 3364 µs** | Placement-driven interaction, not a lavd power-mode or core-preference flag. |
| Best p2dq request/I/O config | `scx_p2dq --deadline`: request p99 **9584 µs**, RPS **260**, fio **707k** IOPS | p2dq default **11984 µs**, **239**, **609k** | Wake p99 is not improved: **2022 µs** vs default **2006 µs**. |
| Fairness on uniform saturated batch | `scx_rusty` Jain **0.9998** | kernel EEVDF **0.9935** | No throughput gain; rusty adds ~21x perf migrations. |
| Framework control | `scx_eevdf` wake p99 **2932 / 5624 µs** at 12/24 hogs | kernel EEVDF **1794 / 3212 µs** | Reflects both the sched_ext dispatch path and implementation differences, not framework overhead alone. |

There is no single universal winner. Tail latency, throughput, I/O, and fairness rank differently across workloads and load levels.

---

## 3. Detailed results

### 3.1 Sweep: foreground schbench under 0/6/12/24 hogs

All values are medians over 5 repeats; parentheses show the observed range.

| Config | Hogs | Wake p99 µs, median (range) | RPS median | Hog bogo ops/s median |
|---|---:|---:|---:|---:|
| kernel EEVDF | 0 | 108 (106-109) | 1006 | — |
| kernel EEVDF | 6 | 10 (10-11) | 552 | 10691 |
| kernel EEVDF | 12 | 1794 (1754-1806) | 170 | 16198 |
| kernel EEVDF | 24 | 3212 (3212-3220) | 154 | 16358 |
| kernel EEVDF, foreground P-pinned | 0 | 100 (99-106) | 1008 | — |
| kernel EEVDF, foreground P-pinned | 6 | 6 (6-7) | 457 | 10631 |
| kernel EEVDF, foreground P-pinned | 12 | 1754 (1718-1794) | 158 | 16129 |
| kernel EEVDF, foreground P-pinned | 24 | 3212 (3204-3212) | 164 | 16263 |
| scx_eevdf default | 0 | 98 (93-102) | 999 | — |
| scx_eevdf default | 6 | 11 (10-11) | 443 | 11039 |
| scx_eevdf default | 12 | 2932 (2900-3044) | 194 | 16219 |
| scx_eevdf default | 24 | 5624 (2988-5640) | 187 | 16304 |
| scx_eevdf --asym-capacity --smt-whole-core | 12 | 2932 (2836-3044) | 192 | 16287 |
| scx_eevdf --asym-capacity --smt-whole-core | 24 | 5640 (4664-5656) | 162 | 16452 |
| scx_bpfland default | 0 | 98 (96-101) | 979 | — |
| scx_bpfland default | 6 | 164 (162-165) | 493 | 10538 |
| scx_bpfland default | 12 | 9 (8-11) | 340 | 15714 |
| scx_bpfland default | 24 | 1003 (1003-1003) | 231 | 15961 |
| scx_bpfland --disable-smt (original) | 6 | 154 (149-156) | 530 | 10678 |
| scx_bpfland --disable-smt (original) | 12 | 12 (9-1001) | 334 | 15933 |
| scx_bpfland --disable-smt (clean rerun) | 6 | 156 (154-158) | 550 | 10544 |
| scx_bpfland --disable-smt (clean rerun) | 12 | 18 (8-997) | 339 | 15834 |
| scx_lavd default | 0 | 119 (115-126) | 789 | — |
| scx_lavd default | 6 | 93 (14-106) | 625 | 10248 |
| scx_lavd default | 12 | 2046 (2002-2260) | 349 | 15662 |
| scx_lavd default | 24 | 3364 (3004-3748) | 307 | 15780 |
| scx_lavd, foreground P-pinned | 0 | 117 (114-118) | 1000 | — |
| scx_lavd, foreground P-pinned | 6 | 14 (12-36) | 607 | 10315 |
| scx_lavd, foreground P-pinned | 12 | 999 (999-1001) | 356 | 15606 |
| scx_lavd, foreground P-pinned | 24 | 2996 (2996-3004) | 316 | 15687 |
| scx_lavd --performance | 0 | 111 (105-114) | 999 | — |
| scx_lavd --performance | 6 | 140 (110-161) | 590 | 10455 |
| scx_lavd --performance | 12 | 2006 (2002-2292) | 349 | 15676 |
| scx_lavd --performance | 24 | 3644 (3084-3804) | 304 | 15834 |
| scx_lavd --no-core-compaction | 0 | 112 (108-116) | 815 | — |
| scx_lavd --no-core-compaction | 6 | 140 (30-143) | 581 | 10347 |
| scx_lavd --no-core-compaction | 12 | 2002 (2002-2006) | 342 | 15679 |
| scx_lavd --no-core-compaction | 24 | 3564 (3004-3756) | 307 | 15774 |
| scx_lavd --powersave | 12 | 2006 (2002-2006) | 346 | 15844 |
| scx_lavd --balanced --cpu-pref-order 0-7,8-11 | 12 | 2002 (2002-2006) | 345 | 15816 |
| scx_lavd --no-preemption (original, high load) | 12 | 2006 (2006-2010) | 337 | 15074 |
| scx_lavd --no-preemption (clean rerun) | 12 | 2006 (2002-2006) | 352 | 15811 |

Sweep notes:

- Median wake p99.9, kernel EEVDF / bpfland: 142/141 µs at 0 hogs, 270/198 at 6, 2340/370 at 12, 3964/1007 at 24. At 12 hogs bpfland's p99.9 is bimodal (36-1003 µs), so the 9 µs median should not be reported alone.
- Kernel EEVDF's 12-hog wake p50 is bimodal (3 µs in 3 runs, ~600 µs in 2 runs).
- P-core pinning alone is nearly neutral for kernel EEVDF at saturation (1794 -> 1754 at 12 hogs; 3212 -> 3212 at 24). The lavd pinned gain is therefore a scheduler x placement interaction.
- `scx_eevdf` with `--asym-capacity --smt-whole-core` does not close the framework-control tail gap. Experiment 1 has no `.stats` file because the stats-capture rule was added afterwards.
- lavd powersave, explicit CPU preference order, and no-preemption all land at ~2002-2046 µs at 12 hogs; none reproduces the pinned result.

### 3.2 Rusty: throughput and fairness

| Case | n | sysbench events/s | Hog bogo ops/s | Jain index | Context switches | Perf CPU migrations |
|---|---:|---:|---:|---:|---:|---:|
| kernel EEVDF | 5 | 9304 (9298-9308) | 17291 (17235-17391) | 0.9935 (0.9932-0.9938) | 16259 (13977-19103) | 292 (241-360) |
| scx_rusty default | 5 | 9278 (9232-9295) | 17344 (17313-17384) | 0.9998 (0.9995-0.9998) | 13485 (13016-13956) | 6228 (6119-6579) |
| scx_rusty --no-load-balance, original high-load run | 5 | 9300 (9274-9322) | 17479 (17201-17506) | 0.9996 (0.9996-0.9998) | 10626 (9148-13947) | 4322 (4079-5255) |
| scx_rusty --no-load-balance, clean rerun | 5 | 9152 (9029-9304) | 17397 (17279-17474) | 0.9997 (0.9996-0.9999) | 13963 (12295-14391) | 6465 (6016-7221) |

Rusty notes:

- Near-perfect fairness but no throughput benefit on a uniform, saturated 12-thread batch; hog progress is unchanged within noise.
- `--no-load-balance` definitively disables rusty's own balancer: internal `mig=0` in every stats interval and a single `DOM[00] mask=fff`. The earlier apparent 31% reduction in perf migrations was a high-load artifact and did not reproduce under the clean low-load gate.
- This machine has one shared L3, unlike the desktop's two L3 domains, so rusty's domain load balancing has little opportunity to help. Report as a boundary condition, not a scheduler failure.

### 3.3 p2dq: mixed compile + fio + schbench

| Case | n | Wake p99 µs | Wake p99.9 µs | Request p99 µs | RPS | fio IOPS | Cache misses | Context switches | CPU migrations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| kernel EEVDF | 5 | 1878 (1782-1942) | 3220 (2948-3236) | 19040 (18976-19168) | 227 (225-228) | 776k (762-796) | 5.16B (5.15-5.17) | 544477 (539070-547769) | 42108 (41873-42413) |
| scx_p2dq default | 5 | 2006 (2006-2010) | 3004 (2908-3020) | 11984 (11824-12208) | 239 (234-241) | 609k (602-614) | 6.00B (5.99-6.01) | 346584 (344655-348766) | 221754 (221002-223417) |
| scx_p2dq --deadline | 5 | 2022 (2018-2124) | 2996 (2988-3012) | 9584 (9456-9936) | 260 (260-261) | 707k (701-713) | 5.64B (5.58-5.65) | 376054 (374402-379679) | 249492 (248809-251735) |
| scx_p2dq interactive, original | 5 | 2006 (2002-2006) | 3004 (2996-3116) | 12080 (12080-12208) | 236 (236-237) | 601k (599-606) | 6.04B (6.03-6.04) | 317862 (317056-319958) | 214847 (214233-215319) |
| scx_p2dq interactive, clean rerun | 5 | 2006 (2006-2010) | 3004 (2996-3180) | 12016 (11984-12272) | 237 (236-238) | 603k (600-613) | 6.00B (5.97-6.00) | 318348 (317726-321033) | 216517 (215955-217245) |
| scx_p2dq --enable-eas, original | 5 | 2108 (2014-2692) | 3132 (2980-4044) | 12304 (12016-12784) | 234 (228-237) | 612k (602-620) | 5.53B (5.40-5.69) | 300289 (289941-312146) | 198294 (187310-205644) |
| scx_p2dq --enable-eas, clean rerun | 5 | 2014 (2010-2042) | 3036 (2940-3436) | 11920 (11888-12432) | 236 (235-237) | 617k (609-618) | 5.62B (5.53-5.72) | 312130 (304954-313084) | 204269 (200167-206905) |
| scx_p2dq virtual-LLC 2x4, boundary only | 5 | 4456 (150-6216) | 6184 (192-9008) | 17056 (3708-21984) | 220 (125-875) | 668k (354-1197) | 3.62B (2.01-5.38) | 225518 (189242-335498) | 85888 (52988-127932) |

p2dq notes:

- Default p2dq leaves wake p99 nearly unchanged but costs ~22% fio IOPS, ~16% more cache misses, and ~5.3x migrations versus kernel EEVDF.
- `--deadline` is the best p2dq configuration for request p99, RPS, and fio, but does not improve wake p99. It is the p2dq config to select when I/O/throughput matter more than wake latency.
- Interactive ratio 50 + sticky + wakeup preemption is equivalent to default; stats show `wake prev=0` throughout and mostly same-queue DSQ placement.
- EAS reduces cache misses and migrations, but the clean rerun shows no wake/request latency or RPS gain. No kernel energy model is available, so EAS uses frequency-based estimates. The original 2108 µs wake p99 was a load/order artifact and did not reproduce.
- Virtual-LLC partitioning is excluded from selection; see section 4.

### 3.4 lavd placement and policy controls

At 12 hogs, the clean picture is:

| lavd configuration | Wake p99 µs | RPS | Hog bogo ops/s | Interpretation |
|---|---:|---:|---:|---|
| default | 2046 (2002-2260) | 349 | 15662 | Reference lavd result |
| --performance | 2006 (2002-2292) | 349 | 15676 | Effectively same as default |
| --no-core-compaction | 2002 (2002-2006) | 342 | 15679 | Effectively same as default |
| --powersave | 2006 (2002-2006) | 346 | 15844 | Scheduler policy flag only; OS governor remains performance |
| --balanced --cpu-pref-order 0-7,8-11 | 2002 (2002-2006) | 345 | 15816 | Explicit P-first preference does not reproduce pinning |
| --no-preemption, clean rerun | 2006 (2002-2006) | 352 | 15811 | No latency gain; no clean throughput penalty |
| foreground P-pinned | **999 (999-1001)** | 356 | 15606 | Clear placement interaction |

Controls that isolate the pinned result:

- P-core pinning kernel EEVDF: 1794 -> 1754 µs at 12 hogs and 3212 -> 3212 at 24; pinning alone is nearly neutral at saturation.
- `scx_eevdf`: 2932 / 5624 µs at 12/24 hogs versus kernel EEVDF 1794 / 3212; the sched_ext control is measurably penalised.
- The original 337 RPS / 15074 hog-bogo result for `--no-preemption` came from a high-load run; the clean rerun is 352 / 15811. The flag is active in opts, but stats still report preemption events, so it is a policy change, not zero preemption.

---

## 4. Excluded, unsafe, and intentionally absent results

| Item | Status | Reason |
|---|---|---|
| `scx_p2dq --virt-llc-enabled true --virt-llc=2-8` (4 virtual LLCs x 2 cores) | **Excluded**, archived in `results/p2dq_virtllc_invalid.csv` | Kernel watchdog disabled the scheduler: `runnable task stall`; `localsearch-3[50043] failed to run for 25.299s on CPU 8`. Unsafe on this single-L3 hybrid laptop. |
| `scx_p2dq --virt-llc-enabled true --virt-llc=4-8` (2 virtual LLCs x 4 cores) | **Excluded from selection**, retained as boundary data | No stall, but wake p99 4456 µs with huge spread (150-6216), RPS 220 (125-875). Cache/migration reductions come with unusable queueing swings. |
| Cosmos / GPU scheduler | Skipped | Intel iGPU only; no NVIDIA GPU, NVML, or nvcc. |
| Tickless / `nohz_full` study | Excluded | No `nohz_full` configuration and GUI (niri) is part of the controlled environment. |
| Addition 1 stats file | Known deviation | `scx_eevdf --asym-capacity --smt-whole-core` predates the `--stats 5` rule; no stats log exists. |
| Stage 1-4 baselines | Legacy-protocol reference data | Predate the 1-minute load-average gate. Not re-run wholesale; clean reruns were done only for the five option cases listed below. |

---

## 5. Clean-protocol reruns and what changed

After the user added the load-average rule, five cases were rerun with fresh stats, distinct `_rerun` labels, and a 1-minute load gate.

| Case | Original conclusion | Clean rerun conclusion | Change? |
|---|---|---|---|
| rusty --no-load-balance | 9300 events/s, migrations 4322 vs default 6228; appeared to cut churn | 9152 events/s, migrations 6465 vs default 6228 | **Changed.** Migration reduction was a high-load artifact; no clean benefit. |
| bpfland --disable-smt | 6 hog p99 154 µs, 12 hog bimodal with two ~1 ms outliers | 6 hog p99 156 µs, 12 hog still bimodal with one ~997 µs outlier | Confirmed. Mid-load gain holds; saturation tail instability persists. |
| p2dq interactive | Same as default, worse than --deadline | Same as default, worse than --deadline | Confirmed. |
| p2dq --enable-eas | Wake p99 2108 µs, lower cache/migration churn | Wake p99 2014 µs, lower churn persists | Partly changed. Tail penalty did not reproduce; overall verdict unchanged. |
| lavd --no-preemption | Provisional: p99 2006, RPS 337, hog bogo 15074 | p99 2006, RPS 352, hog bogo 15811 | Changed. Throughput penalty was a high-load artifact; no latency gain either way. |

Clean cases kept as-is: `eevdfhybrid` and `lavd_cpuorder`. Strict-audit-only cases not rerun: `lavd_powersave` and `p2dq_virtllc_safe` (the latter is already excluded from selection). Legacy protocol: Stage 1-4 baselines.

Post-suspend environment note: the `ucsi-source-psy-USBC000:*` entries were UCSI USB-PD source objects, not a second charger. Only `ADP1` (mains) was ever connected; earlier UCSI "online" state was stale after suspend/resume. Final preflight confirmed `ADP1 online=1`, battery `100% / Full`, `power_now=0`, governor/profile/paranoid unchanged.

---

## 6. Selection guidance

- **Wake latency under sustained saturation:** `scx_bpfland` default is the strongest result at 12 and 24 hogs, but it is clearly negative at 6 hogs and has a bimodal p99.9. Select only if the workload lives at saturation.
- **Low tail latency with throughput, if foreground placement is controllable:** lavd with foreground pinned to `0-7` gives 999 µs at 12 hogs and 2996 µs at 24 while keeping RPS high. This is a placement interaction, not a flag-only effect.
- **Mixed compile + fio workload:** `scx_p2dq --deadline` is the best p2dq option for request p99, RPS, and fio; kernel EEVDF still has the lowest wake p99 and highest fio IOPS in that workload.
- **Uniform saturated batch / fairness:** kernel EEVDF and `scx_rusty` have essentially the same throughput; rusty improves Jain's index but adds large migration churn. No reason to select rusty purely for throughput here.
- **Do not select:** virtual-LLC partitioning (unsafe or unstable), lavd policy flags as a substitute for P-core placement, or `scx_eevdf` hybrid-capacity flags as a closer framework match.

Negative and null results are boundary conditions caused by topology, placement, and workload shape, not scheduler failures. Mechanism evidence comes from stats logs, perf migrations/context switches, fio IOPS, cache misses, hog bogo throughput, and negligible scx userspace overhead.

---

## 7. Artifacts

- Cross-machine report: `FINAL_REPORT.md`
- Experiment log: `notes.md`
- Laptop handoff notes: `laptop_nodes.md`
- Combined laptop + desktop copy: `final_results/` (see `final_results/README.md` and `final_results/manifest.csv`)
- Parsed data:
  - `results/sweep_summary.csv`
  - `results/rusty_summary.csv`
  - `results/p2dq_summary.csv`
  - `results/p2dq_virtllc_invalid.csv` (excluded)
- Scheduler stats logs: `results/*.stats`
- Batch console logs: `results/*_console.log`
- Scripts: `scripts/run_short_batch.sh`, `scripts/run_labeled_rusty_batch.sh`, `scripts/run_p2dq_batch.sh`, `scripts/parse_sweep.py`, `scripts/parse_rusty.py`, `scripts/parse_p2dq.py`
- Saved help snapshots: `tools/help/`
