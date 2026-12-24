#!/usr/bin/env python3
import csv
import os
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RESULTS = os.path.expanduser("~/p20/results")
PLOTS = os.path.join(RESULTS, "plots")
os.makedirs(PLOTS, exist_ok=True)


def load(name):
    return list(csv.DictReader(open(os.path.join(RESULTS, name))))


def summary(rows, keys, metrics, label):
    out = []
    groups = {}
    for row in rows:
        key = tuple(row.get(k, "") for k in keys)
        groups.setdefault(key, []).append(row)
    for key, group in sorted(groups.items()):
        for metric in metrics:
            vals = [float(r[metric]) for r in group if r.get(metric, "") != ""]
            if not vals:
                continue
            out.append({
                "study": label,
                **{k: v for k, v in zip(keys, key)},
                "metric": metric,
                "n": len(vals),
                "median": f"{st.median(vals):.2f}",
                "min": f"{min(vals):.2f}",
                "max": f"{max(vals):.2f}",
            })
    return out


sweep = load("sweep_summary.csv")
rusty = load("rusty_summary.csv")
p2dq = load("p2dq_summary.csv")
cosmos = load("cosmos_summary.csv")
perf = load("perfbench_summary.csv")
npb = load("npb_summary.csv")

allrows = []
allrows += summary(sweep, ["scheduler", "config", "hogs"],
                   ["wake_p50_us", "wake_p99_us", "wake_p99_9_us", "req_p99_us", "avg_rps", "hog_bogo_ops_s"], "sweep")
allrows += summary(rusty, ["scheduler", "config"],
                   ["sysbench_events_per_s", "jain_index", "cpu_migrations", "hog_total_bogo_ops_s"], "rusty")
allrows += summary(p2dq, ["scheduler", "config"],
                   ["wake_p99_us", "req_p99_us", "avg_rps", "fio_read_iops", "cpu_migrations"], "p2dq")
allrows += summary(cosmos, ["scheduler", "config", "mode"],
                   ["frame_p50_ms", "frame_p99_ms", "fps"], "cosmos")
allrows += summary(perf, ["scheduler", "config", "hogs"],
                   ["usecs_per_op", "ops_per_sec"], "perfbench")
allrows += summary(npb, ["scheduler", "config", "ranks"],
                   ["time_s", "mops_total"], "npb")

fields = ["study", "scheduler", "config", "hogs", "mode", "ranks", "metric", "n", "median", "min", "max"]
with open(os.path.join(RESULTS, "consolidated.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for row in allrows:
        w.writerow({k: row.get(k, "") for k in fields})


def write_plot(name, fn):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    fn(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS, name), dpi=150)
    plt.close(fig)


def line_sweep(ax):
    for (sched, cfg), color in [(("eevdf", "default"), "black"),
                                (("bpfland", "default"), "tab:blue"),
                                (("bpfland", "mall"), "tab:cyan")]:
        xs, ys = [], []
        for h in (0, 6, 12, 24):
            vals = [float(r["wake_p99_us"]) for r in sweep
                    if r["scheduler"] == sched and r["config"] == cfg and int(r["hogs"]) == h]
            if vals:
                xs.append(h)
                ys.append(st.median(vals))
        ax.plot(xs, ys, marker="o", color=color, label=f"{sched}/{cfg}")
    ax.set_xlabel("background stress-ng CPU hogs")
    ax.set_ylabel("wakeup p99 (us)")
    ax.set_title("bpfland load sweep (desktop)")
    ax.set_yscale("symlog")
    ax.legend()
    ax.grid(alpha=0.3)


write_plot("sweep_wakeup_p99.png", line_sweep)


def bar_metric(ax, rows, keys, metric, title):
    data = {}
    for r in rows:
        label = "/".join(r[k] for k in keys)
        if r.get(metric, "") != "":
            data.setdefault(label, []).append(float(r[metric]))
    labels = sorted(data)
    vals = [st.median(data[k]) for k in labels]
    ax.bar(labels, vals, color="tab:blue")
    ax.set_ylabel(metric)
    ax.set_title(title)
    ax.tick_params(axis="x", rotation=35)
    ax.grid(axis="y", alpha=0.3)


write_plot("perfbench_pingpong.png",
           lambda ax: bar_metric(ax, [r for r in perf if r["hogs"] == "0"],
                                 ["scheduler", "config"], "usecs_per_op",
                                 "perf bench sched pipe, 1M ops (idle)"))
write_plot("npb_bt4.png",
           lambda ax: bar_metric(ax, [r for r in npb if r["ranks"] == "4"],
                                 ["scheduler", "config"], "mops_total",
                                 "NPB-MPI BT.A, 4 ranks (Mop/s)"))
write_plot("npb_bt9.png",
           lambda ax: bar_metric(ax, [r for r in npb if r["ranks"] == "9"],
                                 ["scheduler", "config"], "mops_total",
                                 "NPB-MPI BT.A, 9 ranks (Mop/s)"))
write_plot("rusty_migrations.png",
           lambda ax: bar_metric(ax, rusty, ["scheduler", "config"],
                                 "cpu_migrations", "migrations per run"))
write_plot("cosmos_gpu_frames.png",
           lambda ax: bar_metric(ax, [r for r in cosmos if r["mode"] == "cuda"],
                                 ["scheduler", "config"], "frame_p99_ms",
                                 "CUDA frame p99 under CPU load"))

print(f"wrote consolidated.csv ({len(allrows)} rows) and {len(os.listdir(PLOTS))} plots")
