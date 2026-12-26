#!/usr/bin/env python3
"""Recompute fairness with trimmed sample windows, fair share, and slowdown.

Sample boundaries are detected via the first parent PID in the matching .hog1
file; trim drops the first and last 2 one-second samples (removing startup and
teardown offsets). fair_share = 1.0 for 12 tasks / 12 CPUs, 0.5 for 24 / 12.

usage: fairness_recompute.py
"""
import glob
import re
import statistics as st
from pathlib import Path

RES = Path("/home/kartikey/Documents/p20/results_5600x")


def first_parent_pid(schedstat_path):
    hog1 = Path(str(schedstat_path).replace(".schedstat", ".hog1"))
    m = re.search(r"\[(\d+)\]", hog1.read_text(errors="replace"))
    return int(m.group(1)) if m else None


def analyze(path, trim=2):
    marker = first_parent_pid(path)
    sample = -1
    samples = {}
    for line in open(path, errors="replace"):
        p = line.split()
        if len(p) != 3:
            continue
        try:
            pid, u, s = int(p[0]), int(p[1]), int(p[2])
        except ValueError:
            continue
        if marker is not None and pid == marker:
            sample += 1
        samples.setdefault(pid, {})[sample] = (u + s) / 1e9
    per_task = {}
    for pid, d in samples.items():
        idx = sorted(k for k in d if k >= 0)
        if len(idx) <= 2 * trim + 1:
            continue
        window = idx[trim:len(idx) - trim]
        cpu_s = d[window[-1]] - d[window[0]]
        life_s = window[-1] - window[0]
        if life_s > 0 and cpu_s >= 0:
            per_task[pid] = (cpu_s, life_s)
    return per_task


def summarize(paths, fair_share, n_tasks, trim=2, label=""):
    per_run = []
    all_slowdown = []
    all_alloc = []
    for p in paths:
        pt = analyze(p, trim)
        if not pt:
            continue
        top = sorted(pt.items(), key=lambda x: -x[1][0])[:n_tasks]
        shares = [c / (fair_share * life) for _, (c, life) in top if life > 0]
        jain = sum(shares) ** 2 / (len(shares) * sum(x * x for x in shares))
        per_run.append(jain)
        all_slowdown.extend(1 / sh for sh in shares if sh > 0)
        all_alloc.extend(sh * fair_share for sh in shares)
    if not per_run:
        return
    ss = sorted(all_slowdown)
    print(f"{label}: n={len(per_run)} jain_share={st.median(per_run):.4f} "
          f"({min(per_run):.4f}-{max(per_run):.4f}) "
          f"median_slowdown={st.median(all_slowdown):.2f}x "
          f"p90_slowdown={ss[int(0.9*(len(ss)-1))]:.2f}x "
          f"median_alloc_cpu={st.median(all_alloc):.3f} core (fair={fair_share})")


for name, pat, fair in [
    ("12-task EEVDF", "d5600x_eevdf_imbal_r*.txt.schedstat", 1.0),
    ("12-task rusty", "d5600x_rusty_imbal_r*.txt.schedstat", 1.0),
    ("12-task rusty nolb", "d5600x_rusty_nolb_imbal_r*.txt.schedstat", 1.0),
    ("24-task EEVDF", "d5600x_eevdf_oversub_r*.txt.schedstat", 0.5),
    ("24-task rusty", "d5600x_rusty_oversub_r*.txt.schedstat", 0.5),
]:
    n = 24 if name.startswith("24-task") else 12
    summarize(sorted(glob.glob(str(RES / pat))), fair, n, label=name)
