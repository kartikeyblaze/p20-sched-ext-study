# Benchmark scripts

Scripts are grouped by machine because the original laptop and desktop 3600
versions hardcode `~/p20` paths and `laptop_`/`desktop_` label prefixes:

- `desktop3600/` — original Ryzen 5 3600 scripts, plus perfbench and NPB drivers
- `laptop210H/` — Core 5 210H scripts, plus short-slice, imbalanced rusty, and energy batches
- `desktop5600x/` — Ryzen 5 5600X adapted copies with `results_5600x/` and `d5600x_` labels, plus `preflight.sh`, `wait_gate.sh`, `report_summary.py`, `consolidate.py`, and an AMD glmark2 runner

Analysis/plotting scripts live in `../analysis/scripts/`.

All benchmark scripts assume the `~/p20` working layout (symlink `~/p20` to
this checkout if reproducing on a fresh machine) and require an operator to
start/stop each scheduler with `sudo`.
