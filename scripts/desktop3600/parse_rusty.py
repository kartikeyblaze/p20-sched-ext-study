#!/usr/bin/env python3
import csv
import os
import re
import sys

label = sys.argv[1]
results = os.path.expanduser("~/p20/results")
path = os.path.join(results, label + ".txt")
text = open(path, errors="replace").read()
m = re.search(r"^# (.*?) kernel=(\S+) sched_ext=(\S+) ops=(\S+)", text, re.M)
date, kernel, state, ops = m.group(1), m.group(2), m.group(3), m.group(4)
m = re.search(r"events per second:\s*([\d.]+)", text)
eps = float(m.group(1)) if m else 0.0
m = re.search(r"total time:\s*([\d.]+)s", text)
total_time = float(m.group(1)) if m else 0.0
hogs = []
for i in range(1, 13):
    p = os.path.join(results, label + ".txt.hog" + str(i))
    if not os.path.exists(p):
        continue
    for line in open(p, errors="replace"):
        parts = line.split()
        if "cpu" in parts:
            idx = parts.index("cpu")
            nums = []
            for tok in parts[idx + 1:]:
                try:
                    nums.append(float(tok))
                except ValueError:
                    break
            if len(nums) >= 5:
                hogs.append(nums[4])
                break
total_bogo = sum(hogs)
jain = (total_bogo ** 2) / (len(hogs) * sum(x * x for x in hogs)) if hogs else 0.0
perf_path = path + ".perf"
cs = mig = 0
if os.path.exists(perf_path):
    pt = open(perf_path, errors="replace").read()
    m = re.search(r"([\d,]+)\s+context-switches", pt)
    cs = int(m.group(1).replace(",", "")) if m else 0
    m = re.search(r"([\d,]+)\s+cpu-migrations", pt)
    mig = int(m.group(1).replace(",", "")) if m else 0
scheduler = label.split("_")[1]
parts = label.split("_")
tags = {"mall", "nolb", "nogpu", "long", "tuned", "pinned", "perf"}
config = parts[2] if len(parts) > 3 and parts[2] in tags else "default"
row = {
    "run": label, "scheduler": scheduler, "config": config, "kernel": kernel, "sched_ext_state": state,
    "sysbench_events_per_s": f"{eps:.1f}", "sysbench_total_time_s": f"{total_time:.2f}",
    "hog_total_bogo_ops_s": f"{total_bogo:.0f}", "jain_index": f"{jain:.4f}",
    "context_switches": cs, "cpu_migrations": mig, "hog_count": len(hogs),
}
summary = os.path.join(results, "rusty_summary.csv")
exists = os.path.exists(summary)
with open(summary, "a", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(row))
    if not exists:
        w.writeheader()
    w.writerow(row)
print(f"{label}: events/s={eps:.0f} time={total_time:.1f}s jain={jain:.4f} mig={mig}")
