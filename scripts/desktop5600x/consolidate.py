#!/usr/bin/env python3
"""Consolidate results_5600x CSVs into consolidated_5600x.csv and SUMMARY.md."""
from pathlib import Path
import csv
import statistics as st

res = Path("/home/kartikey/Documents/p20/results_5600x")
sources = ["sweep_summary.csv", "rusty_summary.csv", "p2dq_summary.csv",
           "rusty_imbalanced_summary.csv", "energy_summary.csv",
           "perfbench_summary.csv", "npb_summary.csv", "cosmos_summary.csv"]

all_rows = []
for fn in sources:
    p = res / fn
    if p.exists():
        for r in csv.DictReader(open(p)):
            r["source"] = fn
            all_rows.append(r)

id_fields = ["source", "run", "scheduler", "config", "kernel", "sched_ext_state",
             "hogs", "repeat", "ranks", "mode"]
metric_fields = []
for r in all_rows:
    for k in r:
        if k not in id_fields and k not in metric_fields:
            metric_fields.append(k)

out = res / "consolidated_5600x.csv"
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=id_fields + metric_fields, extrasaction="ignore")
    w.writeheader()
    w.writerows(all_rows)

# Human-readable medians (ranges) grouped by source and config.
skip = {"wake_p50_us", "wake_p90_us", "frame_p50_ms", "frame_p99_9_ms",
        "sysbench_total_time_s", "total_time_s", "elapsed_s", "hog_count",
        "verification", "scx_cpu_pct"}
lines = ["# Ryzen 5 5600X third-machine results summary", "",
         f"Total result rows: {len(all_rows)} from {len(sources)} CSVs.", ""]
for fn in sources:
    rows = [r for r in all_rows if r["source"] == fn]
    if not rows:
        continue
    lines += [f"## {fn} ({len(rows)} rows)", ""]
    groups = {}
    for r in rows:
        key = (r.get("scheduler", ""), r.get("config", ""), r.get("hogs", ""),
               r.get("ranks", ""), r.get("mode", ""))
        groups.setdefault(key, []).append(r)
    for key, g in sorted(groups.items()):
        label = ", ".join(f"{k}={v}" for k, v in
                          zip(("sched", "cfg", "hogs", "ranks", "mode"), key) if v)
        lines.append(f"### {label} (n={len(g)})")
        parts = []
        for k in metric_fields:
            if k in skip:
                continue
            vals = []
            for r in g:
                try:
                    vals.append(float(r.get(k, "")))
                except (ValueError, TypeError):
                    pass
            if vals:
                parts.append(f"{k}: {st.median(vals):.4g} ({min(vals):g}-{max(vals):g})")
        lines.append("  " + "; ".join(parts))
        lines.append("")
(res / "SUMMARY.md").write_text("\n".join(lines) + "\n")
print(f"wrote {out.name} ({len(all_rows)} rows) and SUMMARY.md")
