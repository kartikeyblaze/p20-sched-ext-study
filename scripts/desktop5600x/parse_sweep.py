#!/usr/bin/env python3
import csv
import glob
import os
import re

results = "/home/kartikey/Documents/p20/results_5600x"
rows = []
for path in sorted(glob.glob(os.path.join(results, "*.txt"))):
    name = os.path.basename(path)[:-4]
    if name.startswith("pilot_") or name.startswith("d5600x_eevdf_loaded") or name.startswith("d5600x_bpfland_loaded"):
        continue
    if "warmup" in name:
        continue
    text = open(path, errors="replace").read()
    header = {}
    m = re.search(r"^# (.*?) kernel=(\S+) sched_ext=(\S+) ops=(\S+) hogs=(\d+) repeat=(\d+)", text, re.M)
    if not m:
        continue
    header["date"] = m.group(1)
    header["kernel"] = m.group(2)
    header["sched_ext"] = m.group(3)
    header["ops"] = m.group(4)
    hogs = int(m.group(5))
    repeat = int(m.group(6))
    m = re.search(r"elapsed_s=(\d+) scx_utime_ticks=(\d+) scx_stime_ticks=(\d+)", text)
    elapsed, scx_u, scx_s = (int(m.group(i)) for i in (1, 2, 3)) if m else (0, 0, 0)
    blocks = text.split("Wakeup Latencies percentiles")
    if len(blocks) < 2:
        continue
    last = blocks[-1]
    wake = last.split("Request Latencies percentiles")[0]
    rest = last.split("Request Latencies percentiles")[-1]
    req = rest.split("RPS percentiles")[0]
    def pct(section, label):
        m = re.search(re.escape(label) + r":\s*(\d+)", section)
        return int(m.group(1)) if m else 0
    m = re.search(r"average rps:\s*([\d.]+)", last)
    avg_rps = float(m.group(1)) if m else 0.0
    bogo = ""
    stress_path = path + ".stress"
    if os.path.exists(stress_path):
        s = open(stress_path, errors="replace").read()
        for line in s.splitlines():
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
                    bogo = f"{nums[4]:.0f}"
                    break
    scheduler = name.split("_")[1]
    if scheduler in ("eevdfhybrid", "eevdfext"):
        scheduler = "eevdf"
    config = "default"
    if "eevdfext" in name or "scxeevdf" in name:
        config = "scx-eevdf"
    elif "nopreempt" in name:
        config = "no-preemption"
    elif "novtime" in name:
        config = "no-vtime-borrowing"
    elif "mall" in name:
        config = "all-domains"
    elif "slice800" in name:
        config = "slice-800us"
    elif "nice19" in name:
        config = "hogs-nice19"
    elif "schedidle" in name:
        config = "hogs-SCHED_IDLE"
    if "pinned" in name:
        config = "pinned"
    elif "perf" in name:
        config = "performance"
    elif "nocomp" in name:
        config = "no-core-compaction"
    elif "powersave" in name:
        config = "powersave"
    elif "nosmt" in name:
        config = "no-smt"
    elif "interactive" in name:
        config = "interactive"
    elif "eas" in name:
        config = "eas"
    elif "virtllc" in name:
        config = "virt-llc"
    elif "cpuorder" in name:
        config = "cpu-order"
    elif "slice1000" in name:
        config = "short-slice-1000us"
    elif "slice500" in name:
        config = "short-slice-500us"
    elif "slice100" in name:
        config = "short-slice-100us"
    elif "nopreempt" in name:
        config = "no-preemption"
    elif "hybrid" in name:
        config = "hybrid-capacity"
    rows.append({
        "run": name, "scheduler": scheduler, "config": config, "kernel": header["kernel"],
        "sched_ext_state": header["sched_ext"], "hogs": hogs, "repeat": repeat,
        "wake_p50_us": pct(wake, "50.0th"), "wake_p90_us": pct(wake, "90.0th"),
        "wake_p99_us": pct(wake, "99.0th"), "wake_p99_9_us": pct(wake, "99.9th"),
        "req_p99_us": pct(req, "99.0th"), "avg_rps": f"{avg_rps:.2f}",
        "hog_bogo_ops_s": bogo, "elapsed_s": elapsed,
        "scx_cpu_pct": f"{(scx_u + scx_s) / 100.0 / elapsed * 100.0:.2f}" if elapsed else "",
    })

fields = ["run", "scheduler", "config", "kernel", "sched_ext_state", "hogs", "repeat",
          "wake_p50_us", "wake_p90_us", "wake_p99_us", "wake_p99_9_us",
          "req_p99_us", "avg_rps", "hog_bogo_ops_s", "elapsed_s", "scx_cpu_pct"]
with open(os.path.join(results, "sweep_summary.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print(f"wrote {len(rows)} rows to sweep_summary.csv")
