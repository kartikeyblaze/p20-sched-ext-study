#!/usr/bin/env python3
"""Parse imbalanced rusty runs into rusty_imbalanced_summary.csv."""
from pathlib import Path
import csv
import statistics as st

results = Path("/home/kartikey/Documents/p20/results_5600x")
rows = []
for path in sorted(results.glob("*_imbal*.txt")):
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
    if "nolb" in name:
        config = "no-load-balance"
    elif "imbal" in name:
        config = "imbalanced"

    perf_text = (path.with_suffix(path.suffix + ".perf")).read_text(errors="replace")
    import re
    perf = {}
    for key in ["context-switches", "cpu-migrations"]:
        m = re.search(r"([\d,]+)\s+" + key, perf_text)
        perf[key] = int(m.group(1).replace(",", "")) if m else ""
    cache = 0
    for m in re.finditer(r"([\d,]+)\s+cpu_(?:atom|core)/cache-misses/", perf_text):
        cache += int(m.group(1).replace(",", ""))
    perf["cache-misses"] = cache or ""

    sched = {}
    sched_path = path.with_suffix(path.suffix + ".schedstat")
    if sched_path.exists():
        for line in sched_path.read_text(errors="replace").splitlines():
            parts = line.split()
            if len(parts) != 3:
                continue
            try:
                pid, u, s = int(parts[0]), int(parts[1]), int(parts[2])
            except ValueError:
                continue
            if pid not in sched:
                sched[pid] = [u + s, u + s, 1]
            else:
                sched[pid][0] = min(sched[pid][0], u + s)
                sched[pid][1] = max(sched[pid][1], u + s)
                sched[pid][2] += 1
    cpu_times = [v[1] - v[0] for v in sched.values() if v[2] > 2 and v[1] > v[0]]
    if cpu_times:
        jain = sum(cpu_times) ** 2 / (len(cpu_times) * sum(t * t for t in cpu_times))
    else:
        jain = ""

    bogo = []
    for hog in sorted(results.glob(path.name + ".hog*")):
        for line in hog.read_text(errors="replace").splitlines():
            parts = line.split()
            if "cpu" not in parts:
                continue
            idx = parts.index("cpu")
            nums = []
            for tok in parts[idx + 1:]:
                try:
                    nums.append(float(tok))
                except ValueError:
                    break
            if len(nums) >= 5:
                bogo.append(nums[4])
                break

    rows.append({
        "run": name,
        "scheduler": scheduler,
        "config": config,
        "kernel": header.get("kernel", ""),
        "sched_ext_state": header.get("sched_ext", ""),
        "sysbench_events_per_s": "",
        "jain_cpu_time": f"{jain:.6f}" if jain != "" else "",
        "cpu_migrations": perf.get("cpu-migrations", ""),
        "context_switches": perf.get("context-switches", ""),
        "cache_misses": perf.get("cache-misses", ""),
        "hog_total_bogo_ops_s": f"{sum(bogo):.0f}" if bogo else "",
        "hog_count": len(bogo) or len(cpu_times),
    })

fields = ["run", "scheduler", "config", "kernel", "sched_ext_state",
          "sysbench_events_per_s", "jain_cpu_time", "cpu_migrations",
          "context_switches", "cache_misses", "hog_total_bogo_ops_s", "hog_count"]
out = results / "rusty_imbalanced_summary.csv"
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print(f"wrote {len(rows)} rows to {out.name}")
