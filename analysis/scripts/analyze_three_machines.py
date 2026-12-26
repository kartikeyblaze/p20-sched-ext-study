#!/usr/bin/env python3
"""Three-machine consolidation and plots (3600 desktop, 210H laptop, 5600X desktop).

Reads the original two-machine result CSVs in final_results/ and the third-machine
CSVs in results_5600x/. Writes final_results/consolidated_three_machines.csv and
three_machine_*.png plots in final_results/plots/.
"""
from pathlib import Path
import csv
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path("/home/kartikey/p20")
OLD = BASE / "final_results"
NEW = BASE / "results_5600x"
PLOTS = OLD / "plots"

FILES = {
    "sweep": [("desktop3600", OLD / "desktop_sweep_summary.csv"),
              ("laptop210H", OLD / "laptop_sweep_summary.csv"),
              ("desktop5600X", NEW / "sweep_summary.csv")],
    "rusty": [("desktop3600", OLD / "desktop_rusty_summary.csv"),
              ("laptop210H", OLD / "laptop_rusty_summary.csv"),
              ("desktop5600X", NEW / "rusty_summary.csv")],
    "imbal": [("laptop210H", OLD / "rusty_imbalanced_summary.csv"),
              ("desktop5600X", NEW / "rusty_imbalanced_summary.csv")],
    "p2dq": [("desktop3600", OLD / "desktop_p2dq_summary.csv"),
             ("laptop210H", OLD / "laptop_p2dq_summary.csv"),
             ("desktop5600X", NEW / "p2dq_summary.csv")],
    "energy": [("laptop210H", OLD / "energy_summary.csv"),
               ("desktop5600X", NEW / "energy_summary.csv")],
    "cosmos": [("desktop3600", OLD / "cosmos_summary.csv"),
               ("desktop5600X", NEW / "cosmos_summary.csv")],
    "perfbench": [("desktop3600", OLD / "perfbench_summary.csv"),
                  ("desktop5600X", NEW / "perfbench_summary.csv")],
    "npb": [("desktop3600", OLD / "npb_summary.csv"),
            ("desktop5600X", NEW / "npb_summary.csv")],
}

KEYS = {
    "sweep": ["scheduler", "config", "hogs"],
    "rusty": ["scheduler", "config"],
    "imbal": ["scheduler", "config"],
    "p2dq": ["scheduler", "config"],
    "energy": ["scheduler", "config"],
    "cosmos": ["scheduler", "config", "mode"],
    "perfbench": ["scheduler", "config", "hogs"],
    "npb": ["scheduler", "config", "ranks"],
}
METRICS = {
    "sweep": ["wake_p99_us", "wake_p99_9_us", "req_p99_us", "avg_rps", "hog_bogo_ops_s"],
    "rusty": ["sysbench_events_per_s", "jain_index", "cpu_migrations", "hog_total_bogo_ops_s"],
    "imbal": ["jain_cpu_time", "cpu_migrations", "hog_total_bogo_ops_s"],
    "p2dq": ["wake_p99_us", "req_p99_us", "avg_rps", "fio_read_iops", "cpu_migrations"],
    "energy": ["energy_pkg_J", "wake_p99_us", "req_p99_us", "avg_rps"],
    "cosmos": ["frame_p99_ms", "fps"],
    "perfbench": ["usecs_per_op"],
    "npb": ["mops_total"],
}
MACHINES = ["desktop3600", "laptop210H", "desktop5600X"]


def load(path, machine):
    if not path.exists():
        return []
    rows = []
    for r in csv.DictReader(open(path)):
        r["machine"] = machine
        r["run_type"] = "rerun" if "rerun" in r.get("run", "") else "original"
        if "fio_read_iops" in r and r["fio_read_iops"]:
            v = float(r["fio_read_iops"])
            if 0 < v < 10000:
                r["fio_read_iops"] = f"{v * 1000:.0f}"
        rows.append(r)
    return rows


def prefer_clean(rows, keys):
    """Prefer clean reruns, then 10-repeat stat10 batches, over original 5-repeat rows."""
    groups = {}
    for r in rows:
        groups.setdefault(tuple(r.get(k, "") for k in keys), []).append(r)
    out = []
    for g in groups.values():
        reruns = [r for r in g if r["run_type"] == "rerun"]
        if reruns:
            out.extend(reruns)
            continue
        stat10 = [r for r in g if "stat10" in r.get("run", "")]
        out.extend(stat10 if stat10 else g)
    return out


def med(rows, metric):
    vals = [float(r[metric]) for r in rows if r.get(metric, "") != ""]
    return st.median(vals) if vals else None


raw = {s: sum((load(p, m) for m, p in sources), []) for s, sources in FILES.items()}
clean = {s: prefer_clean(rows, ["machine"] + KEYS[s]) for s, rows in raw.items()}

# Write three-machine consolidated medians (compatible schema with consolidated_all.csv).
fields = ["machine", "study", "run_type", "scheduler", "config", "hogs", "mode",
          "ranks", "metric", "n", "median", "min", "max"]
summary = []
for study, rows in clean.items():
    groups = {}
    for r in rows:
        groups.setdefault((r["machine"],) + tuple(r.get(k, "") for k in KEYS[study]), []).append(r)
    for key, g in sorted(groups.items()):
        for metric in METRICS[study]:
            vals = [float(r[metric]) for r in g if r.get(metric, "") != ""]
            if not vals:
                continue
            rec = {"machine": key[0], "study": study, "run_type": g[0]["run_type"],
                   "metric": metric, "n": len(vals),
                   "median": f"{st.median(vals):.2f}",
                   "min": f"{min(vals):.2f}", "max": f"{max(vals):.2f}"}
            rec.update(dict(zip(KEYS[study], key[1:])))
            summary.append(rec)
with (OLD / "consolidated_three_machines.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in summary:
        w.writerow({k: r.get(k, "") for k in fields})


def save(name, build):
    fig = build()
    fig.tight_layout()
    fig.savefig(PLOTS / name, dpi=150, bbox_inches="tight")
    plt.close(fig)


def axes_style(ax, title, log=False, rot=30):
    ax.set_title(title, fontsize=10)
    if log:
        ax.set_yscale("symlog" if "wake" in title.lower() or "p99" in title.lower() else "log")
    ax.grid(alpha=0.3)
    ax.tick_params(axis="x", rotation=rot, labelsize=8)
    return ax


def get(study, machine, sched, cfg, hogs=None, metric="wake_p99_us"):
    rows = [r for r in clean[study] if r["machine"] == machine
            and r["scheduler"] == sched and r["config"] == cfg
            and (hogs is None or r.get("hogs") == str(hogs))]
    return med(rows, metric)


def three_sweep():
    """Per-run points only; no line connecting bimodal medians."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)
    import numpy as np
    series = [("eevdf", "default", "kernel EEVDF", "black"),
              ("bpfland", "default", "bpfland", "tab:blue"),
              ("lavd", "default", "lavd default", "tab:green"),
              ("eevdf", "scx-eevdf", "scx_eevdf", "tab:red")]
    for ax, m in zip(axes, MACHINES):
        for sched, cfg, label, color in series:
            xs, ys = [], []
            for h in (0, 6, 12, 24):
                vals = [float(r["wake_p99_us"]) for r in clean["sweep"]
                        if r["machine"] == m and r["scheduler"] == sched
                        and r["config"] == cfg and r.get("hogs") == str(h)
                        and r.get("wake_p99_us", "") != ""]
                if vals:
                    xs.extend([h] * len(vals))
                    ys.extend(vals)
            if xs:
                rng = np.random.default_rng(7)
                ax.scatter(np.array(xs) + rng.uniform(-0.22, 0.22, len(xs)), ys,
                           s=14, alpha=0.75, color=color, edgecolors="none",
                           label=label)
        axes_style(ax, m, log=True)
        ax.set_xlabel("stress-ng CPU hogs")
        ax.set_ylabel("schbench wake p99 (us)")
        ax.legend(fontsize=7)
    fig.suptitle("Per-run schbench wake p99 across three machines (no median lines)")
    return fig


def overload_bars():
    fig, ax = plt.subplots(figsize=(10, 4.5))
    import numpy as np
    x = np.arange(3)
    width = 0.2
    series = [("eevdf", "default", "kernel EEVDF", "black"),
              ("bpfland", "default", "bpfland default", "tab:blue"),
              ("eevdf", "scx-eevdf", "scx_eevdf", "tab:red"),
              ("lavd", "default", "lavd default", "tab:green")]
    for i, (sched, cfg, label, color) in enumerate(series):
        vals = [get("sweep", m, sched, cfg, 24) or 0 for m in MACHINES]
        ax.bar(x + (i - 1.5) * width, vals, width, label=label, color=color)
    ax.set_yscale("symlog")
    ax.set_xticks(x); ax.set_xticklabels(MACHINES)
    ax.set_ylabel("24-hog wake p99 (us)")
    ax.set_title("24-hog overload: bpfland 1.1.5 regresses on the single-CCX 5600X")
    ax.grid(alpha=0.3); ax.legend(fontsize=8)
    return fig


def p2dq_three():
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    import numpy as np
    x = np.arange(3); width = 0.25
    for ax, metric in zip(axes, ["wake_p99_us", "req_p99_us"]):
        for i, (sched, cfg, label, color) in enumerate([
            ("eevdf", "default", "kernel EEVDF", "black"),
            ("p2dq", "default", "p2dq default", "tab:orange"),
            ("p2dq", "--deadline", "p2dq --deadline", "tab:red")]):
            vals = [get("p2dq", m, sched, cfg, metric=metric) or 0 for m in MACHINES]
            ax.bar(x + (i - 1) * width, vals, width, label=label, color=color)
        ax.set_yscale("log")
        ax.set_xticks(x); ax.set_xticklabels(MACHINES)
        ax.set_title(metric)
        ax.grid(alpha=0.3); ax.legend(fontsize=8)
    fig.suptitle("p2dq mixed workload across three machines")
    return fig


def rusty_three():
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    import numpy as np
    x = np.arange(3); width = 0.25
    for ax, metric, log in zip(axes, ["cpu_migrations", "jain_index"], [True, False]):
        for i, (sched, cfg, label, color) in enumerate([
            ("eevdf", "default", "kernel EEVDF", "black"),
            ("rusty", "default", "rusty default", "tab:blue"),
            ("rusty", "nolb", "rusty --no-load-balance", "tab:cyan")]):
            vals = [get("rusty", m, sched, cfg, metric=metric) or 0 for m in MACHINES]
            ax.bar(x + (i - 1) * width, vals, width, label=label, color=color)
        if log:
            ax.set_yscale("log")
        ax.set_xticks(x); ax.set_xticklabels(MACHINES)
        ax.set_title(metric)
        ax.grid(alpha=0.3); ax.legend(fontsize=8)
    fig.suptitle("Rusty uniform batch: null throughput/fairness, high migration churn")
    return fig


def gpu_three():
    fig, ax = plt.subplots(figsize=(7, 4.5))
    import numpy as np
    labels, vals = [], []
    for m in ["desktop3600", "desktop5600X"]:
        base_rows = [r for r in clean["cosmos"] if r["machine"] == m
                     and r["scheduler"] == "eevdf" and r.get("mode") == "glmark"]
        cos_rows = [r for r in clean["cosmos"] if r["machine"] == m
                    and r["scheduler"] == "cosmos" and r.get("config") == "default"
                    and r.get("mode") == "glmark"]
        base = med(base_rows, "fps")
        cos = med(cos_rows, "fps")
        if base and cos:
            labels.append(m)
            vals.append(100 * (cos / base - 1))
    ax.bar(labels, vals, color=["tab:green" if v >= 0 else "tab:red" for v in vals])
    ax.axhline(0, color="black", linewidth=0.8)
    for x, v in zip(range(len(vals)), vals):
        ax.text(x, v + (2 if v >= 0 else -4), f"{v:+.1f}%", ha="center",
                fontsize=9, color="black")
    ax.set_ylabel("Cosmos glmark2 FPS change vs EEVDF (%)")
    ax.set_title("Cosmos glmark2 FPS change: RTX 2070 Super desktop vs RX 6800 XT desktop")
    ax.grid(alpha=0.3)
    return fig


save("three_machine_sweep_wake_p99.png", three_sweep)
save("three_machine_overload_bars.png", overload_bars)
save("three_machine_p2dq_latency.png", p2dq_three)
save("three_machine_rusty_migrations.png", rusty_three)
save("three_machine_cosmos_gpu.png", gpu_three)
print(f"wrote consolidated_three_machines.csv ({len(summary)} rows) and 5 plots")
