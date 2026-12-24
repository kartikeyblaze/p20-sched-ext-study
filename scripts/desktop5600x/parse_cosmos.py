#!/usr/bin/env python3
import csv
import os
import re
import statistics as st
import sys

label, mode = sys.argv[1], sys.argv[2]
results = "/home/kartikey/Documents/p20/results_5600x"
path = os.path.join(results, label + ".txt")
text = open(path, errors="replace").read()
m = re.search(r"^# (.*?) kernel=(\S+) sched_ext=(\S+) ops=(\S+) mode=(\S+)", text, re.M)
date, kernel, state, ops = m.group(1), m.group(2), m.group(3), m.group(4)
frame_p50 = frame_p99 = frame_p99_9 = fps = 0.0
if mode == "cuda":
    fp = path + ".frames"
    vals = [float(x) for x in open(fp) if x.strip()]
    if vals:
        vals.sort()
        frame_p50 = st.median(vals)
        frame_p99 = vals[int(0.99 * (len(vals) - 1))]
        frame_p99_9 = vals[int(0.999 * (len(vals) - 1))]
        fps = 1000.0 / (sum(vals) / len(vals))
else:
    gp = path + ".glmark.csv"
    if os.path.exists(gp):
        for line in open(gp, errors="replace"):
            parts = next(csv.reader([line]))
            if len(parts) > 3 and parts[0].startswith("[jellyfish]"):
                fps = float(parts[1])
                frame_p99 = float(parts[2])
                frame_p50 = frame_p99
idle = total = 0
dp = path + ".dmon"
for line in (open(dp, errors="replace") if os.path.exists(dp) else []):
    parts = line.split()
    if len(parts) >= 5 and parts[0].startswith("2026"):
        total += 1
        if int(parts[3]) < 5:
            idle += 1
scheduler = label.split("_")[1]
config = "default" if "nogpu" not in label else "noflag"
row = {
    "run": label, "mode": mode, "scheduler": scheduler, "kernel": kernel,
    "sched_ext_state": state, "frame_p50_ms": f"{frame_p50:.3f}",
    "frame_p99_ms": f"{frame_p99:.3f}", "frame_p99_9_ms": f"{frame_p99_9:.3f}",
    "fps": f"{fps:.1f}", "gpu_idle_samples": idle, "gpu_samples": total,
        "config": config,
}
summary = os.path.join(results, "cosmos_summary.csv")
exists = os.path.exists(summary)
with open(summary, "a", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(row))
    if not exists:
        w.writeheader()
    w.writerow(row)
print(f"{label}: p50={frame_p50:.2f}ms p99={frame_p99:.2f}ms fps={fps:.0f} idle={idle}/{total}")
