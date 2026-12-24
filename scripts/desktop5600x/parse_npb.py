#!/usr/bin/env python3
import csv
import os
import re
import sys

label, ranks = sys.argv[1], sys.argv[2]
results = "/home/kartikey/Documents/p20/results_5600x"
path = os.path.join(results, label + ".txt")
text = open(path, errors="replace").read()
m = re.search(r"^# (.*?) kernel=(\S+) sched_ext=(\S+) ops=(\S+) ranks=(\d+)", text, re.M)
date, kernel, state, ops = m.group(1), m.group(2), m.group(3), m.group(4)
def val(pattern):
    m = re.search(pattern, text)
    return m.group(1) if m else ""
time_s = val(r"Time in seconds\s*=\s*([\d.]+)")
mops = val(r"Mop/s total\s*=\s*([\d.]+)")
mops_proc = val(r"Mop/s/process\s*=\s*([\d.]+)")
verify = val(r"Verification\s*=\s*(\S+)")
scheduler = label.split("_")[1]
parts = label.split("_")
tags = {"mall", "nolb", "nogpu", "long", "tuned", "pinned", "perf",
        "deadline", "interactive", "powersave", "nopreempt", "autopilot"}
config = parts[2] if len(parts) > 3 and parts[2] in tags else "default"
row = {
    "run": label, "scheduler": scheduler, "config": config, "ranks": ranks,
    "kernel": kernel, "sched_ext_state": state, "time_s": time_s,
    "mops_total": mops, "mops_per_process": mops_proc, "verification": verify,
}
summary = os.path.join(results, "npb_summary.csv")
exists = os.path.exists(summary) and os.path.getsize(summary) > 0
with open(summary, "a", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(row))
    if not exists:
        w.writeheader()
    w.writerow(row)
print(f"{label}: time={time_s}s mops={mops} verify={verify}")
