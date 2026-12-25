#!/usr/bin/env python3
"""Summarize per-thread CPU time sampled during glmark2 diagnostic runs.

usage: parse_glmark_threads.py <label-prefix>
"""
import glob
import statistics as st
import sys
from pathlib import Path

res = Path("/home/kartikey/Documents/p20/results_5600x")
prefix = sys.argv[1]
paths = sorted(res.glob(prefix + "*.txt.threads"))
rows = []
for p in paths:
    first, last = {}, {}
    for line in p.read_text().splitlines():
        parts = line.split()
        if len(parts) != 4:
            continue
        t, tid, u, s = float(parts[0]), parts[1], int(parts[2]), int(parts[3])
        key = (tid, u + s)
        if tid not in first or t < first[tid][0]:
            first[tid] = (t, u + s)
        if tid not in last or t > last[tid][0]:
            last[tid] = (t, u + s)
    deltas = {tid: max(0, last[tid][1] - first[tid][1]) * 0.01 for tid in first}
    rows.append((p.name.replace(".txt.threads", ""), sum(deltas.values()), len(deltas), deltas))

if not rows:
    sys.exit("no thread files found")
for name, total, nthreads, deltas in rows:
    top = sorted(deltas.items(), key=lambda x: -x[1])[:3]
    print(f"{name}: total_cpu_s={total:.2f} threads_seen={nthreads} top3={[(t, round(v, 2)) for t, v in top]}")
if len(rows) > 1:
    print(f"MEDIAN total_cpu_s={st.median(r[1] for r in rows):.2f} ({(min(r[1] for r in rows)):.2f}-{max(r[1] for r in rows):.2f})")
