#!/usr/bin/env python3
"""Extract percentile buckets from bpftrace hist() output (including [0] and [1] buckets).

usage: parse_bpftrace.py <bpftrace_output.txt>
"""
import re
import sys


def val(s):
    s = s.strip()
    if s.endswith("K"):
        return int(float(s[:-1]) * 1024)
    if s.endswith("M"):
        return int(float(s[:-1]) * 1024 * 1024)
    return int(s)


text = open(sys.argv[1], errors="replace").read()
buckets = []
for lo, hi, count in re.findall(r"(?m)^\s*\[(\d+[KM]?)(?:,\s*(\d+[KM]?))?\)\s+(\d+)\s+\|", text):
    buckets.append((val(lo), val(hi) if hi else val(lo) + 1, int(count)))
if not buckets:
    sys.exit("no hist() buckets found")
n = sum(c for _, _, c in buckets)
print(f"file={sys.argv[1]} samples={n} buckets={len(buckets)}")
cum = 0
for p in (0.5, 0.9, 0.99, 0.999):
    cum = 0
    for lo, hi, c in buckets:
        cum += c
        if cum / n >= p:
            print(f"  p{p*100:g}: [{lo}, {hi}) us  cum={100*cum/n:.2f}%")
            break
top = sorted(buckets, key=lambda x: -x[2])[:5]
print("  top buckets:", [(f"{lo}-{hi-1}", c, f"{100*c/n:.1f}%") for lo, hi, c in top])
