#!/usr/bin/env python3
"""Compute normalized Jain index (CPU time / observed task lifetime) from schedstat logs.

usage: normalized_jain.py <glob-pattern>
Example: normalized_jain.py 'results_5600x/*_imbal*.txt.schedstat'
"""
import glob
import statistics as st
import sys


def normalized_jain(path):
    data = {}
    for i, line in enumerate(open(path, errors="replace")):
        p = line.split()
        if len(p) != 3:
            continue
        try:
            pid, u, s = int(p[0]), int(p[1]), int(p[2])
        except ValueError:
            continue
        r = data.setdefault(pid, {"first": i, "last": i, "min": u + s, "max": u + s})
        r["last"] = i
        r["max"] = max(r["max"], u + s)
        r["min"] = min(r["min"], u + s)
    vals = []
    for r in data.values():
        lifetime = r["last"] - r["first"] + 1  # seconds sampled
        cpu_s = (r["max"] - r["min"]) / 1e9
        if lifetime >= 3 and cpu_s > 0:
            vals.append(cpu_s / lifetime)
    if not vals:
        return None, 0
    j = sum(vals) ** 2 / (len(vals) * sum(v * v for v in vals))
    return j, len(vals)


groups = {}
for path in sorted(glob.glob(sys.argv[1])):
    if "warmup" in path:
        continue
    j, n = normalized_jain(path)
    if j is not None:
        key = path.rsplit("_r", 1)[0]
        groups.setdefault(key, []).append((j, n))

for key, vals in sorted(groups.items()):
    js = [v[0] for v in vals]
    print(f"{key}: n={len(js)} median={st.median(js):.6f} range=({min(js):.6f}-{max(js):.6f}) tasks={vals[0][1]}")
