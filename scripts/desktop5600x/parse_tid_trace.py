#!/usr/bin/env python3
"""Parse TID-filtered bpftrace histogram and per-TID schedstat run_delay logs.

usage: parse_tid_trace.py <label>
"""
import re
import statistics as st
import sys
from pathlib import Path

res = Path("/home/kartikey/Documents/p20/results_5600x")
label = sys.argv[1]
tids = {}
for line in (res / f"tid_{label}.tids").read_text().splitlines():
    m = re.match(r"role=(\w+) tid=(\d+)", line)
    if m:
        tids[m.group(2)] = m.group(1)


def val(s):
    s = s.strip()
    if s.endswith("K"):
        return int(float(s[:-1]) * 1024)
    if s.endswith("M"):
        return int(float(s[:-1]) * 1024 * 1024)
    return int(s)


text = (res / f"bpftrace_tid_{label}.txt").read_text(errors="replace")
print(f"=== {label} bpftrace (TID-filtered wakeup-to-run) ===")
for chunk in re.split(r"(?=@lat_us\[)", text):
    m = re.match(r"@lat_us\[(\d+)\]", chunk)
    if not m:
        continue
    tid = m.group(1)
    buckets = [(val(lo), val(hi) if hi else val(lo) + 1, int(c))
               for lo, hi, c in re.findall(r"(?m)^\s*\[(\d+[KM]?)(?:,\s*(\d+[KM]?))?\)\s+(\d+)\s+\|", chunk)]
    if not buckets:
        continue
    n = sum(c for _, _, c in buckets)
    pcts = []
    for p in (0.5, 0.9, 0.99, 0.999):
        cum = 0
        for lo, hi, c in buckets:
            cum += c
            if cum / n >= p:
                pcts.append(f"[{lo},{hi})")
                break
    gt500 = sum(c for lo, _, c in buckets if lo >= 500) / n * 100
    print(f"  {tids.get(tid,'?')} tid={tid}: n={n} p50/p90/p99/p99.9={pcts} share>=500us={gt500:.2f}%")

print(f"=== {label} schedstat run_delay (per TID deltas, us) ===")
first, prev = {}, {}
deltas = {}
for line in (res / f"tid_{label}.rundelay").read_text().splitlines():
    p = line.split()
    if len(p) != 4:
        continue
    t, tid, u, d = float(p[0]), p[1], int(p[2]), int(p[3])  # u=cpu_ns, d=run_delay_ns
    if tid not in prev:
        first[tid] = (u, d)
        prev[tid] = (t, u, d)
        deltas[tid] = []
        continue
    if t > prev[tid][0] and d >= prev[tid][2]:
        deltas[tid].append((d - prev[tid][2]) / 1000.0)  # ns -> us
    prev[tid] = (t, u, d)

for tid, vals in sorted(deltas.items(), key=lambda x: tids.get(x[0], "")):
    if not vals:
        continue
    vals_s = sorted(vals)
    p99 = vals_s[int(0.99 * (len(vals_s) - 1))]
    gt500 = sum(1 for v in vals if v >= 500) / len(vals) * 100
    total = (prev[tid][2] - first[tid][1]) / 1000.0
    print(f"  {tids.get(tid,'?')} tid={tid}: n={len(vals)} p50={st.median(vals):.1f}us p99={p99:.1f}us "
          f"total_run_delay={total/1000:.1f}ms share>=500us={gt500:.1f}%")
