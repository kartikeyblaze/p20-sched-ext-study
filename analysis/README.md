# Consolidated analysis outputs

- `consolidated_all.csv` — two-machine (`desktop3600`, `laptop210H`) median/range rows from `scripts/analyze_final.py`, with clean-rerun preference and `selection_status` (470 rows)
- `consolidated_three_machines.csv` — all three machines, median/min/max per metric (667 rows) from `scripts/analyze_three_machines.py`
- `consolidated_5600x.csv`, `SUMMARY_5600x.md` — third-machine raw-row consolidation and median/range summary
- `manifest.csv`, `COMBINED_FOLDER_README.md` — provenance of the original flat `final_results/` folder (its raw per-run files are stored once under `data/`)
- `plots/` — 8 two-machine figures and 5 three-machine (`three_machine_*.png`) figures
- `scripts/` — `analyze_final.py`, `analyze_three_machines.py`, `compare_runs.py` (exact Mann-Whitney, Cliff's delta, bootstrap median-ratio CIs), `analyze_desktop3600.py`, `report_summary.py`, `consolidate.py`

Regenerate the three-machine tables and plots from a checkout with:
`python3 analysis/scripts/analyze_three_machines.py` (requires `matplotlib`).
