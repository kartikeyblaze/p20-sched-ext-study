#!/usr/bin/env python3
"""Print median (range) summaries for results_5600x CSVs, grouped by label prefix.

usage: report_summary.py <csv_name> [run_prefix ...]
"""
import csv
import statistics as st
import sys
from pathlib import Path

res = Path("/home/kartikey/Documents/p20/results_5600x")
csv_name, prefixes = sys.argv[1], sys.argv[2:]
rows = list(csv.DictReader(open(res / csv_name)))
if prefixes:
    rows = [r for r in rows if any(r["run"].startswith(p) for p in prefixes)]
groups = {}
for r in rows:
    key = (r.get("scheduler", ""), r.get("config", ""), r.get("hogs", ""), r.get("ranks", ""), r.get("mode", ""))
    groups.setdefault(key, []).append(r)

for key, g in sorted(groups.items()):
    label = " ".join(f"{k}={v}" for k, v in zip(("sched", "cfg", "hogs", "ranks", "mode"), key) if v)
    print(f"[{label}] n={len(g)}")
    numeric = [k for k in g[0] if k not in ("run", "scheduler", "config", "kernel", "sched_ext_state", "hogs", "repeat", "ranks", "mode")]
    parts = []
    for k in numeric:
        vals = []
        for r in g:
            try:
                vals.append(float(r[k]))
            except (ValueError, TypeError):
                pass
        if vals:
            parts.append(f"{k}={st.median(vals):.4g} ({min(vals):g}-{max(vals):g})")
    print("  " + "; ".join(parts))
