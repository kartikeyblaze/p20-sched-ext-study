# P20: sched_ext schedulers vs. CachyOS EEVDF — a three-machine study

Empirical comparison of Linux `sched_ext` BPF schedulers (`bpfland`, `rusty`,
`p2dq`, `lavd`, `cosmos`, `scx_eevdf`) against EEVDF as shipped in
`linux-cachyos`, across tail latency, throughput, fairness, energy, and GPU
behavior.

## Main reports

- **[FINAL_REPORT.md](FINAL_REPORT.md)** — three-machine final report (all tables, plots, exclusions, selection guidance)
- **[D5600X_FINAL_RESULTS.md](D5600X_FINAL_RESULTS.md)** — detailed third-machine (Ryzen 5 5600X) results
- **[LAPTOP_FINAL_RESULTS.md](LAPTOP_FINAL_RESULTS.md)** — detailed laptop (Core 5 210H) results
- **[paper/paper.tex](paper/paper.tex)** / **[paper/paper.pdf](paper/paper.pdf)** — research paper draft (6 pages)
- **[notes/](notes/)** — full experiment logs, handoff notes, and preliminary drafts
- **[analysis/](analysis/)** — consolidated CSVs and plots; see [analysis/README.md](analysis/README.md)

## Machines

| Machine | CPU / topology | Kernel | `scx-*` version | GPU / GUI |
|---|---|---|---|---|
| `desktop3600` | Ryzen 5 3600 (Zen 2), 6c/12t, 2× L3 (2 CCX) | `7.3.5-2-cachyos` | 1.1.4 | RTX 2070 Super (NVML/nvcc), Hyprland |
| `laptop210H` | Core 5 210H (hybrid 4P+4E), 12t, 1× L3 12 MiB | `7.3.5-2-cachyos` | 1.1.4 | Intel iGPU only, niri |
| `desktop5600x` | Ryzen 5 5600X (Zen 3), 6c/12t, 1× L3 32 MiB (1 CCX) | `7.3.9-1-cachyos` | 1.1.5 (cosmos 1.1.8) | RX 6800 XT (AMD/Mesa, no NVML), Hyprland |

Baseline throughout: "EEVDF as shipped in linux-cachyos (CachyOS patch set,
Clang LTO + AutoFDO + Propeller)"; never vanilla upstream EEVDF. `scx_eevdf` is
a separate framework-matched control.

## Headline findings

- **bpfland** lowers 12-hog wake p99 on all three machines (1814→1005,
  1794→9/506 bimodal, 1912→209 µs), but on `desktop5600x` with `bpfland 1.1.5`
  it **regresses at 24 hogs** (3212→5896 µs) due to excessive preemption under
  overload; `--no-preempt` restores p99 but collapses p50 and RPS.
- **lavd** is the strongest result on the single-CCX 5600X (13/11 µs at
  12/24 hogs, ~2× RPS), and with foreground P-core pinning on the hybrid laptop
  (999 µs at 12 hogs) — a scheduler×placement interaction.
- **rusty** gives no throughput or fairness benefit on uniform or imbalanced
  batches on any machine, while adding ~21–86× perf CPU migrations.
- **p2dq `--deadline`** is the best p2dq configuration for request p99, RPS,
  and fio on all three machines; default p2dq's severe wake regression is
  specific to the dual-CCX desktop. `scx_eevdf` carries a consistent ~2×
  saturation penalty.
- **Cosmos** improves CUDA frame p99 and glmark2 on the RTX 2070 Super via
  generic policy (`gpu_dispatches=0`), but cuts glmark2 by 82% on the AMD
  RX 6800 XT stack.
- No universal winner: results are boundary conditions of topology, placement,
  kernel/scheduler version, and workload shape.

## Repository layout

```
FINAL_REPORT.md, D5600X_FINAL_RESULTS.md, LAPTOP_FINAL_RESULTS.md,
DESKTOP_TIER_B_PLAN.md   Reports and plans
notes/                   Full experiment logs and handoff notes
paper/                   LaTeX source, compiled PDF, build README
references/              Reference paper PDF (pi-boot)
analysis/                Consolidated CSVs, plots, analysis scripts
  scripts/               analyze_final.py, analyze_three_machines.py, compare_runs.py, ...
  plots/                 Two-machine and three-machine figures
data/                    Raw per-run results, one directory per machine
  desktop3600/
  laptop210H/
  desktop5600x/
scripts/                 Benchmark orchestration scripts, one directory per machine
  desktop3600/
  laptop210H/
  desktop5600x/
tools/                   Source tools (set_slice.c, cosmos_gpu.cu, p2dq_src, NPB tarball, --help snapshots)
```

`final_results/` from the working copy contained a flat duplicate of the
`desktop3600` and `laptop210H` raw results; those duplicates were omitted here
so each raw measurement lives in exactly one `data/<machine>/` directory. The
original file inventory and SHA-256 checksums are preserved in
[analysis/manifest.csv](analysis/manifest.csv).

## Reproducing

1. Kernel with `CONFIG_SCHED_CLASS_EXT=y` (CachyOS `linux-cachyos`, or Linux
   >= 6.12 with the config options listed in the paper), `scx-scheds` and
   `scx-tools`, plus `schbench`, `stress-ng`, `sysbench`, `fio`, `perf`,
   `runqlat`, `glmark2`, and MPI + gfortran for NPB.
2. Set `performance` governor on all CPUs and `kernel.perf_event_paranoid=-1`.
   Keep the same GUI/desktop environment for baseline and scheduler runs.
3. The operator starts/stops schedulers with `sudo` (e.g.
   `sudo scx_bpfland --stats 5 > results/bpfland.stats 2>&1`), verifying
   `/sys/kernel/sched_ext/state` and `/sys/kernel/sched_ext/root/ops`.
4. Run the machine-specific batch scripts in `scripts/<machine>/`, with one
   discarded warm-up and 5 or 10 repeats; gate each batch on 1-minute load
   average <= ~0.4 (see `scripts/desktop5600x/preflight.sh` and `wait_gate.sh`).
5. Regenerate consolidated tables and plots with
   `analysis/scripts/analyze_three_machines.py` and rebuild the paper from
   `paper/` with `latexmk -pdf paper.tex`.

See [notes/](notes/) for exact per-batch commands, timestamps, preflight
checks, deviations, and excluded/unstable configurations.
