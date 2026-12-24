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
blocks = text.split("Wakeup Latencies percentiles")
wake = blocks[-1].split("Request Latencies percentiles")[0]
rest = blocks[-1].split("Request Latencies percentiles")[-1]
req = rest.split("RPS percentiles")[0]
def pct(section, label):
    m = re.search(re.escape(label) + r":\s*(\d+)", section)
    return int(m.group(1)) if m else 0
m = re.search(r"average rps:\s*([\d.]+)", blocks[-1])
avg_rps = float(m.group(1)) if m else 0.0
iops = 0.0
fio_path = path + ".fio"
if os.path.exists(fio_path):
    ft = open(fio_path, errors="replace").read()
    m = re.search(r"read:\s*IOPS=([\d.]+)", ft)
    iops = float(m.group(1)) if m else 0.0
perf_path = path + ".perf"
mig = cs = cm = 0
if os.path.exists(perf_path):
    pt = open(perf_path, errors="replace").read()
    for name in ("context-switches", "cpu-migrations", "cache-misses"):
        m = re.search(r"([\d,]+)\s+" + name + r"\b", pt)
        val = int(m.group(1).replace(",", "")) if m else 0
        if name == "context-switches": cs = val
        elif name == "cpu-migrations": mig = val
        else: cm = val
scheduler = label.split("_")[1]
parts = label.split("_")
tags = {"mall", "nolb", "nogpu", "long", "tuned", "pinned", "perf"}
config = parts[2] if len(parts) > 3 and parts[2] in tags else "default"
if config == "tuned":
    config = "--deadline"
row = {
    "run": label, "scheduler": scheduler, "config": config, "kernel": kernel, "sched_ext_state": state,
    "wake_p99_us": pct(wake, "99.0th"), "wake_p99_9_us": pct(wake, "99.9th"),
    "req_p99_us": pct(req, "99.0th"), "avg_rps": f"{avg_rps:.2f}",
    "fio_read_iops": f"{iops:.0f}", "cache_misses": cm,
    "context_switches": cs, "cpu_migrations": mig,
}
summary = os.path.join(results, "p2dq_summary.csv")
exists = os.path.exists(summary)
with open(summary, "a", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(row))
    if not exists:
        w.writeheader()
    w.writerow(row)
print(f"{label}: p99={row['wake_p99_us']}us rps={avg_rps:.0f} fio={iops:.0f} cache-miss={cm} mig={mig}")
