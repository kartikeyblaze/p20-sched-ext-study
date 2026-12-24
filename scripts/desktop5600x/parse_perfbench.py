#!/usr/bin/env python3
import csv
import os
import re
import sys

label = sys.argv[1]
results = "/home/kartikey/Documents/p20/results_5600x"
path = os.path.join(results, label + ".txt")
text = open(path, errors="replace").read()
m = re.search(r"^# (.*?) kernel=(\S+) sched_ext=(\S+) ops=(\S+) hogs=(\d+)", text, re.M)
date, kernel, state, ops, hogs = m.group(1), m.group(2), m.group(3), m.group(4), int(m.group(5))
m = re.search(r"Total time:\s*([\d.]+)\s*\[sec\]", text)
total = float(m.group(1)) if m else 0.0
m = re.search(r"([\d.]+)\s+usecs/op", text)
usecs = float(m.group(1)) if m else 0.0
m = re.search(r"([\d,]+)\s+ops/sec", text)
ops_sec = int(m.group(1).replace(",", "")) if m else 0
scheduler = label.split("_")[1]
parts = label.split("_")
tags = {"mall", "nolb", "nogpu", "long", "tuned", "pinned", "deadline",
        "interactive", "perf", "powersave", "nopreempt", "autopilot"}
config = parts[2] if len(parts) > 3 and parts[2] in tags else "default"
if config == "tuned":
    config = "--deadline"
row = {
    "run": label, "scheduler": scheduler, "config": config, "kernel": kernel,
    "sched_ext_state": state, "hogs": hogs, "total_time_s": f"{total:.3f}",
    "usecs_per_op": f"{usecs:.3f}", "ops_per_sec": ops_sec,
}
summary = os.path.join(results, "perfbench_summary.csv")
exists = os.path.exists(summary) and os.path.getsize(summary) > 0
with open(summary, "a", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(row))
    if not exists:
        w.writeheader()
    w.writerow(row)
print(f"{label}: {usecs:.2f} usecs/op, {ops_sec} ops/sec, hogs={hogs}")
