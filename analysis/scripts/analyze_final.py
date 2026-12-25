#!/usr/bin/env python3
"""Cross-machine consolidation and plots for the P20 final results.

This reuses the summary/plot approach from
"Desktop project folder/scripts/analyze.py", adapted to the combined
`final_results/` folder. Clean-protocol reruns are preferred over original
runs when both exist.
"""

from pathlib import Path
import csv
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path("/home/kartikey/p20")
RESULTS = BASE / "final_results"
PLOTS = RESULTS / "plots"
PLOTS.mkdir(parents=True, exist_ok=True)

FILES = {
    "sweep": [
        ("laptop", "laptop_sweep_summary.csv"),
        ("desktop", "desktop_sweep_summary.csv"),
    ],
    "rusty": [
        ("laptop", "laptop_rusty_summary.csv"),
        ("desktop", "desktop_rusty_summary.csv"),
    ],
    "p2dq": [
        ("laptop", "laptop_p2dq_summary.csv"),
        ("desktop", "desktop_p2dq_summary.csv"),
    ],
    "cosmos": [("desktop", "cosmos_summary.csv")],
    "perfbench": [("desktop", "perfbench_summary.csv")],
    "npb": [("desktop", "npb_summary.csv")],
}

STUDY_KEYS = {
    "sweep": ["scheduler", "config", "hogs"],
    "rusty": ["scheduler", "config"],
    "p2dq": ["scheduler", "config"],
    "cosmos": ["scheduler", "config", "mode"],
    "perfbench": ["scheduler", "config", "hogs"],
    "npb": ["scheduler", "config", "ranks"],
}

STUDY_METRICS = {
    "sweep": ["wake_p50_us", "wake_p99_us", "wake_p99_9_us", "req_p99_us", "avg_rps", "hog_bogo_ops_s"],
    "rusty": ["sysbench_events_per_s", "jain_index", "cpu_migrations", "hog_total_bogo_ops_s"],
    "p2dq": ["wake_p99_us", "wake_p99_9_us", "req_p99_us", "avg_rps", "fio_read_iops", "cache_misses", "cpu_migrations"],
    "cosmos": ["frame_p50_ms", "frame_p99_ms", "fps"],
    "perfbench": ["usecs_per_op", "ops_per_sec"],
    "npb": ["time_s", "mops_total"],
}


def load(name, machine):
    rows = []
    with (RESULTS / name).open(newline="") as f:
        for row in csv.DictReader(f):
            row["machine"] = machine
            row["run_type"] = "rerun" if "rerun" in row.get("run", "") else "original"
            # Desktop parser stored fio's "488k" token as 488; normalize to raw IOPS.
            if "fio_read_iops" in row and row["fio_read_iops"]:
                value = float(row["fio_read_iops"])
                if 0 < value < 10000:
                    row["fio_read_iops"] = f"{value * 1000:.0f}"
            rows.append(row)
    return rows


def prefer_clean(rows, keys):
    """Prefer clean reruns, then 10-repeat stat10 batches, over original 5-repeat rows."""
    groups = {}
    for row in rows:
        groups.setdefault(tuple(row.get(k, "") for k in keys), []).append(row)
    out = []
    for group in groups.values():
        reruns = [r for r in group if r["run_type"] == "rerun"]
        if reruns:
            out.extend(reruns)
            continue
        stat10 = [r for r in group if "stat10" in r.get("run", "")]
        out.extend(stat10 if stat10 else group)
    return out


def median(rows, metric):
    vals = [float(r[metric]) for r in rows if r.get(metric, "") != ""]
    return st.median(vals) if vals else None


def selection_status(study, rec):
    if study == "p2dq" and rec.get("machine") == "laptop" and rec.get("config") == "virt-llc-4-8":
        return "excluded_boundary"
    if rec.get("config") == "long":
        return "perf_counters_invalid_throughput_usable"
    return "included"


def summarize(rows, keys, metrics, study):
    groups = {}
    for row in rows:
        key = (row["machine"],) + tuple(row.get(k, "") for k in keys)
        groups.setdefault(key, []).append(row)
    out = []
    for key, group in sorted(groups.items()):
        for metric in metrics:
            vals = [float(r[metric]) for r in group if r.get(metric, "") != ""]
            if not vals:
                continue
            rec = {
                "machine": key[0],
                "study": study,
                "run_type": group[0]["run_type"],
                "selection_status": "",
                "metric": metric,
                "n": len(vals),
                "median": f"{st.median(vals):.2f}",
                "min": f"{min(vals):.2f}",
                "max": f"{max(vals):.2f}",
            }
            for name, value in zip(keys, key[1:]):
                rec[name] = value
            rec["selection_status"] = selection_status(study, rec)
            out.append(rec)
    return out


raw = {study: [] for study in FILES}
for study, sources in FILES.items():
    for machine, name in sources:
        raw[study].extend(load(name, machine))

clean = {
    study: prefer_clean(rows, ["machine"] + STUDY_KEYS[study])
    for study, rows in raw.items()
}

# Boundary/raw rows are kept in consolidated_all.csv but omitted from the headline plots.
PLOT_EXCLUDE = {
    ("laptop", "p2dq", "p2dq", "virt-llc-4-8"),
    ("desktop", "rusty", "eevdf", "long"),
    ("desktop", "rusty", "rusty", "long"),
    ("desktop", "p2dq", "eevdf", "long"),
    ("desktop", "p2dq", "p2dq", "long"),
}
plot = {
    study: [r for r in rows
            if (r["machine"], study, r["scheduler"], r["config"]) not in PLOT_EXCLUDE]
    for study, rows in clean.items()
}

all_summary = []
for study, rows in clean.items():
    all_summary.extend(summarize(rows, STUDY_KEYS[study], STUDY_METRICS[study], study))

fields = ["machine", "study", "run_type", "selection_status", "scheduler", "config", "hogs", "mode", "ranks",
          "metric", "n", "median", "min", "max"]
with (RESULTS / "consolidated_all.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for row in sorted(all_summary, key=lambda r: (r["machine"], r["study"], r["scheduler"], r["config"], r["metric"])):
        w.writerow({k: row.get(k, "") for k in fields})


def save(name, build):
    fig = build()
    fig.tight_layout()
    fig.savefig(PLOTS / name, dpi=150, bbox_inches="tight")
    plt.close(fig)


def finish_axes(ax, title=None, yscale=None, rotation=35):
    if title:
        ax.set_title(title)
    if yscale:
        ax.set_yscale(yscale)
    ax.grid(alpha=0.3)
    ax.tick_params(axis="x", rotation=rotation, labelsize=8)
    return ax


def sweep_p99():
    """Per-run points plus medians; stat10 batches preferred over original 5-repeat rows."""
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    import numpy as np
    configs = [
        ("eevdf", "default", "EEVDF", "black"),
        ("bpfland", "default", "bpfland", "tab:blue"),
        ("lavd", "pinned", "lavd P-pinned", "tab:green"),
    ]
    for ax, machine in zip(axes, ["desktop", "laptop"]):
        for sched, cfg, label, color in configs:
            xs, ys, meds = [], [], []
            for h in (0, 6, 12, 24):
                vals = [float(r["wake_p99_us"]) for r in plot["sweep"]
                        if r["machine"] == machine and r["scheduler"] == sched
                        and r["config"] == cfg and int(r["hogs"]) == h
                        and r.get("wake_p99_us", "") != ""]
                if vals:
                    xs.extend([h] * len(vals)); ys.extend(vals)
                    meds.append((h, st.median(vals)))
            if xs:
                rng = np.random.default_rng(7)
                ax.scatter(np.array(xs) + rng.uniform(-0.22, 0.22, len(xs)), ys,
                           s=8, alpha=0.45, color=color, edgecolors="none")
                ax.plot([p[0] for p in meds], [p[1] for p in meds],
                        marker="o", markersize=5, color=color, label=label)
        finish_axes(ax, machine, yscale="symlog")
        ax.set_xlabel("background stress-ng CPU hogs")
        ax.set_ylabel("wakeup p99 (us)")
        ax.legend(fontsize=8)
    fig.suptitle("Foreground schbench wakeup p99 per run and medians — both machines")
    return fig


def sweep_p999():
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    for ax, machine in zip(axes, ["desktop", "laptop"]):
        for sched, cfg, label in [("eevdf", "default", "EEVDF"),
                                  ("bpfland", "default", "bpfland")]:
            xs, ys = [], []
            for h in (0, 6, 12, 24):
                group = [r for r in plot["sweep"]
                         if r["machine"] == machine and r["scheduler"] == sched
                         and r["config"] == cfg and int(r["hogs"]) == h]
                val = median(group, "wake_p99_9_us")
                if val is not None:
                    xs.append(h)
                    ys.append(val)
            ax.plot(xs, ys, marker="o", label=label)
        finish_axes(ax, machine, yscale="symlog")
        ax.set_xlabel("background stress-ng CPU hogs")
        ax.set_ylabel("wakeup p99.9 (us)")
        ax.legend()
    fig.suptitle("Foreground schbench wakeup p99.9 — EEVDF vs bpfland")
    return fig


def grouped_labels(rows):
    return [f'{r["machine"]}\n{r["scheduler"]}/{r["config"]}' for r in rows]


def rusty_panels():
    groups = []
    for machine in ["desktop", "laptop"]:
        for sched, cfg in sorted({(r["scheduler"], r["config"]) for r in plot["rusty"]
                                  if r["machine"] == machine}):
            groups.append([r for r in plot["rusty"] if r["machine"] == machine
                           and r["scheduler"] == sched and r["config"] == cfg])
    labels = grouped_labels([g[0] for g in groups])
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, metric, title in zip(
        axes,
        ["cpu_migrations", "jain_index"],
        ["perf CPU migrations per 20 s", "Jain's fairness index"],
    ):
        ax.bar(labels, [median(g, metric) for g in groups], color="tab:blue")
        finish_axes(ax, title)
    fig.suptitle("Rusty uniform saturated batch — topology and fairness")
    return fig


def p2dq_bars(metric, title, log=False):
    groups = []
    for machine in ["desktop", "laptop"]:
        for sched, cfg in sorted({(r["scheduler"], r["config"]) for r in plot["p2dq"]
                                  if r["machine"] == machine}):
            groups.append([r for r in plot["p2dq"] if r["machine"] == machine
                           and r["scheduler"] == sched and r["config"] == cfg])
    labels = grouped_labels([g[0] for g in groups])
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.bar(labels, [median(g, metric) for g in groups], color="tab:orange")
    finish_axes(ax, title, yscale="log" if log else None, rotation=40)
    return fig


def p2dq_tail():
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=False)
    for ax, metric in zip(axes, ["wake_p99_us", "req_p99_us"]):
        groups = []
        for machine in ["desktop", "laptop"]:
            for sched, cfg in sorted({(r["scheduler"], r["config"]) for r in plot["p2dq"]
                                      if r["machine"] == machine}):
                groups.append([r for r in plot["p2dq"] if r["machine"] == machine
                               and r["scheduler"] == sched and r["config"] == cfg])
        labels = grouped_labels([g[0] for g in groups])
        ax.bar(labels, [median(g, metric) for g in groups], color="tab:orange")
        finish_axes(ax, metric, yscale="log", rotation=40)
    fig.suptitle("p2dq mixed workload — latency tails (log scale)")
    return fig


def p2dq_throughput():
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, metric in zip(axes, ["avg_rps", "fio_read_iops"]):
        groups = []
        for machine in ["desktop", "laptop"]:
            for sched, cfg in sorted({(r["scheduler"], r["config"]) for r in plot["p2dq"]
                                      if r["machine"] == machine}):
                groups.append([r for r in plot["p2dq"] if r["machine"] == machine
                               and r["scheduler"] == sched and r["config"] == cfg])
        labels = grouped_labels([g[0] for g in groups])
        ax.bar(labels, [median(g, metric) for g in groups], color="tab:green")
        finish_axes(ax, metric, rotation=40)
    fig.suptitle("p2dq mixed workload — compile rate and fio IOPS")
    return fig


def lavd_laptop():
    rows = [r for r in plot["sweep"] if r["machine"] == "laptop"
            and r["scheduler"] == "lavd" and int(r["hogs"]) == 12]
    groups = []
    for cfg in sorted({r["config"] for r in rows}):
        groups.append([r for r in rows if r["config"] == cfg])
    labels = [g[0]["config"] for g in groups]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, metric, title in zip(axes, ["wake_p99_us", "avg_rps"],
                                 ["wake p99 at 12 hogs", "RPS at 12 hogs"]):
        ax.bar(labels, [median(g, metric) for g in groups], color="tab:purple")
        finish_axes(ax, title, rotation=40)
    fig.suptitle("Laptop lavd configuration study — P-core pinning is distinct")
    return fig


def cosmos_gpu():
    groups = []
    for cfg in ["default", "nogpu"]:
        for mode in ["cuda", "glmark"]:
            for sched in ["eevdf", "cosmos"]:
                if sched == "eevdf" and cfg != "default":
                    continue
                groups.append([r for r in plot["cosmos"] if r["scheduler"] == sched
                               and r["config"] == cfg and r["mode"] == mode])
    labels = [f'{g[0]["scheduler"]}/{g[0]["config"]}\n{g[0]["mode"]}' for g in groups]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, metric, title in zip(axes, ["frame_p99_ms", "fps"],
                                 ["frame p99 (ms)", "throughput (FPS / 1000 for glmark)"]):
        vals = [median(g, metric) for g in groups]
        if metric == "fps":
            vals = [v / 1000 for v in vals]
        ax.bar(labels, vals, color="tab:red")
        finish_axes(ax, title, rotation=40)
    fig.suptitle("Desktop Cosmos GPU study (only desktop has a discrete GPU)")
    return fig


def desktop_extras():
    npb_rows = plot["npb"]
    perf_rows = [r for r in plot["perfbench"] if int(r["hogs"]) == 0]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    for ax, ranks in zip(axes[:2], ["4", "9"]):
        groups = []
        for cfg in sorted({r["config"] for r in npb_rows if r["ranks"] == ranks}):
            groups.append([r for r in npb_rows if r["ranks"] == ranks and r["config"] == cfg])
        labels = [g[0]["config"] for g in groups]
        ax.bar(labels, [median(g, "mops_total") for g in groups], color="tab:brown")
        finish_axes(ax, f"NPB BT.A {ranks} ranks (Mop/s)", rotation=40)
    perf_groups = []
    for cfg in sorted({r["config"] for r in perf_rows}):
        perf_groups.append([r for r in perf_rows if r["config"] == cfg])
    axes[2].bar([g[0]["config"] for g in perf_groups],
                [median(g, "usecs_per_op") for g in perf_groups], color="tab:gray")
    finish_axes(axes[2], "perf sched pipe idle (usecs/op)", rotation=40)
    fig.suptitle("Desktop-only HPC / low-overhead controls")
    return fig


save("final_sweep_wakeup_p99.png", sweep_p99)
save("final_sweep_wakeup_p999.png", sweep_p999)
save("final_rusty_migrations_fairness.png", rusty_panels)
save("final_p2dq_latency.png", p2dq_tail)
save("final_p2dq_throughput.png", p2dq_throughput)
save("final_lavd_laptop_configs.png", lavd_laptop)
save("final_cosmos_desktop_gpu.png", cosmos_gpu)
save("final_desktop_npb.png", desktop_extras)

print(f"wrote consolidated_all.csv ({len(all_summary)} rows)")
print(f"wrote {len(list(PLOTS.glob('final_*.png')))} cross-machine plots to {PLOTS}")
