#!/usr/bin/env python3
"""Parse RAPL energy mixed-workload runs into energy_summary.csv."""
from pathlib import Path
import csv
import re

results = Path("/home/kartikey/Documents/p20/results_5600x")
rows = []
for path in sorted(set(results.glob("*_energy_*.txt")) | set(results.glob("d5600x_inter_*_rep*.txt"))):
    name = path.stem
    if "warmup" in name:
        continue
    text = path.read_text(errors="replace")
    header = {}
    for line in text.splitlines():
        if line.startswith("# "):
            for part in line[2:].split():
                if "=" in part:
                    k, v = part.split("=", 1)
                    header[k] = v
    ops = header.get("ops", "none")
    scheduler = "eevdf" if ops in ("none", "") else ops.split("_")[0]
    config = "default"
    for token, value in [
        ("eas", "eas"), ("powersave", "powersave"), ("perf", "performance"),
        ("deadline", "deadline"),
    ]:
        if token in name:
            config = value

    perf_text = (path.with_suffix(path.suffix + ".perf")).read_text(errors="replace")
    energy = {}
    for key in ["power/energy-pkg/"]:
        m = re.search(r"([\d.]+)\s+Joules\s+" + re.escape(key), perf_text)
        energy[key] = float(m.group(1)) if m else ""
    elapsed = re.search(r"([\d.]+)\s+seconds time elapsed", perf_text)
    elapsed_s = float(elapsed.group(1)) if elapsed else ""

    blocks = text.split("Wakeup Latencies percentiles")
    if len(blocks) < 2:
        continue
    last = blocks[-1]
    wake = last.split("Request Latencies percentiles")[0]
    req = last.split("Request Latencies percentiles")[-1].split("RPS percentiles")[0]

    def pct(section, label):
        m = re.search(re.escape(label) + r":\s*(\d+)", section)
        return int(m.group(1)) if m else ""

    m = re.search(r"average rps:\s*([\d.]+)", last)
    avg_rps = float(m.group(1)) if m else ""
    rows.append({
        "run": name,
        "scheduler": scheduler,
        "config": config,
        "kernel": header.get("kernel", ""),
        "sched_ext_state": header.get("sched_ext", ""),
        "wake_p99_us": pct(wake, "99.0th"),
        "req_p99_us": pct(req, "99.0th"),
        "avg_rps": avg_rps,
        "energy_pkg_J": energy.get("power/energy-pkg/", ""),
        "energy_cores_J": energy.get("power/energy-cores/", ""),
        "elapsed_s": elapsed_s,
    })

fields = ["run", "scheduler", "config", "kernel", "sched_ext_state",
          "wake_p99_us", "req_p99_us", "avg_rps",
          "energy_pkg_J", "energy_cores_J", "elapsed_s"]
out = results / "energy_summary.csv"
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print(f"wrote {len(rows)} rows to {out.name}")
