#!/usr/bin/env python3
"""Compare two labelled sweep groups on one metric.

usage: compare_runs.py <csv> <hogs> <metric> <label-a> <label-b>
Example: compare_runs.py results/sweep_summary.csv 12 wake_p99_us eevdf_stat10 eevdf_slice100
"""
import csv
import itertools
import math
import random
import statistics as st
import sys

csv_path, hogs, metric, lab_a, lab_b = sys.argv[1:]
values = {}
for lab in (lab_a, lab_b):
    values[lab] = [
        float(r[metric]) for r in csv.DictReader(open(csv_path))
        if r["run"].startswith("laptop_" + lab + "_sweep")
        and r.get("hogs") == hogs and r.get(metric, "") != ""
    ]
    if not values[lab]:
        sys.exit(f"no rows for {lab}")

a, b = values[lab_a], values[lab_b]


def exact_mw(a, b):
    n1, n2 = len(a), len(b)
    tagged = sorted([(x, 0) for x in a] + [(x, 1) for x in b])
    ranks = [0] * len(tagged)
    i = 0
    while i < len(tagged):
        j = i
        while j + 1 < len(tagged) and tagged[j + 1][0] == tagged[i][0]:
            j += 1
        avg = (i + j + 2) / 2
        for k in range(i, j + 1):
            ranks[k] = avg
        i = j + 1
    r1 = sum(rr for rr, (_, g) in zip(ranks, tagged) if g == 0)
    u1 = r1 - n1 * (n1 + 1) / 2
    u = min(u1, n1 * n2 - u1)
    counts = {}
    for comb in itertools.combinations(range(1, n1 + n2 + 1), n1):
        uu = sum(comb) - n1 * (n1 + 1) / 2
        counts[uu] = counts.get(uu, 0) + 1
    p = min(1.0, 2 * sum(c for uu, c in counts.items() if uu <= u)
            / math.comb(n1 + n2, n1))
    return u, p, (2 * u1 / (n1 * n2)) - 1


u, p, delta = exact_mw(a, b)
random.seed(7)
ratios = []
for _ in range(20000):
    ratios.append(st.median(random.choices(b, k=len(b)))
                  / st.median(random.choices(a, k=len(a))))
ratios.sort()

print(f"{lab_a}: n={len(a)} median={st.median(a):.1f} "
      f"range=({min(a):.0f}-{max(a):.0f})")
print(f"{lab_b}: n={len(b)} median={st.median(b):.1f} "
      f"range=({min(b):.0f}-{max(b):.0f})")
print(f"median ratio b/a={st.median(ratios):.3f} "
      f"95% CI [{ratios[500]:.3f}, {ratios[19499]:.3f}]")
print(f"Mann-Whitney U={u:.0f} p={p:.4g} Cliff's delta={delta:.3f}")
