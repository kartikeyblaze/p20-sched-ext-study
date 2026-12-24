# Raw per-run results

One directory per machine:

- `desktop3600/` — Ryzen 5 3600, 2× L3, `7.3.5-2-cachyos`, `scx-*` 1.1.4
- `laptop210H/` — Core 5 210H, hybrid P/E, `7.3.5-2-cachyos`, `scx-*` 1.1.4
- `desktop5600x/` — Ryzen 5 5600X, 1× L3, `7.3.9-1-cachyos`, `scx-*` 1.1.5

Each contains per-run schbench/sysbench/fio/glmark/perf/runqlat outputs,
`--stats 5` scheduler logs, console logs, and per-machine `*_summary.csv`
files. See `../analysis/` for consolidated medians/ranges and plots, and
`../analysis/manifest.csv` for the original combined-folder checksum inventory.
