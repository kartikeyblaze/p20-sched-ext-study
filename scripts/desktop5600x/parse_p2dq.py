#!/usr/bin/env python3
import csv
import os
import re
import sys

label = sys.argv[1]
results = "/home/kartikey/Documents/p20/results_5600x"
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
fio_json = path + ".fio.json"
if os.path.exists(fio_json):
    import json
    data = json.load(open(fio_json))
    # Sum per-job read IOPS from the last (aggregate) job entry when present.
    jobs = [j for j in data.get("jobs", []) if "read" in j]
    if jobs:
        iops = sum(float(j["read"].get("iops", 0)) for j in jobs)
else:
    fio_path = path + ".fio"
    if os.path.exists(fio_path):
        ft = open(fio_path, errors="replace").read()
        matches = re.findall(r"read:\s*IOPS=([\d.]+)([kKmM]?)", ft)
        if matches:
            val, suffix = matches[-1]
            mult = {"k": 1e3, "m": 1e6}.get(suffix.lower(), 1.0)
            iops = float(val) * mult
perf_path = path + ".perf"
mig = cs = cm = 0
if os.path.exists(perf_path):
    pt = open(perf_path, errors="replace").read()
    for name in ("context-switches", "cpu-migrations"):
        m = re.search(r"([\d,]+)\s+" + name + r"\b", pt)
        val = int(m.group(1).replace(",", "")) if m else 0
        if name == "context-switches": cs = val
        else: mig = val
    # Hybrid Intel CPUs split cache-misses into cpu_atom/ and cpu_core/ events.
    hybrid = re.findall(r"([\d,]+)\s+cpu_(?:atom|core)/cache-misses/", pt)
    if hybrid:
        cm = sum(int(v.replace(",", "")) for v in hybrid)
    else:
        m = re.search(r"([\d,]+)\s+cache-misses\b", pt)
        cm = int(m.group(1).replace(",", "")) if m else 0
scheduler = label.split("_")[1]
tokens = label.split("_")
if "tuned" in tokens or "deadline" in tokens:
    config = "--deadline"
elif "interactive" in tokens:
    config = "interactive"
elif "eas" in tokens:
    config = "eas"
elif "virtllc" in tokens and "safe" in tokens:
    config = "virt-llc-4-8"
elif "virtllc" in tokens:
    config = "virt-llc"
else:
    config = "default"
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
