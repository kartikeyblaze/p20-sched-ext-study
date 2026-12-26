#!/usr/bin/env python3
"""Parse equal-duration 24-task/12-CPU oversubscribed fairness runs.

Fair share = 0.5 CPU per task; ideal slowdown = 2.0x for a 15 s task.
Trims first and last 2 one-second samples (sample boundaries detected via the
first parent PID in .hog1).
"""
import glob
import re
import statistics as st
from pathlib import Path

RES = Path("/home/kartikey/Documents/p20/results_5600x")


def analyze(path, trim=2):
    hog1 = Path(str(path).replace(".schedstat", ".hog1"))
    marker = int(re.search(r"\[(\d+)\]", hog1.read_text(errors="replace")).group(1))
    sample = -1
    data = {}
    for line in open(path, errors="replace"):
        p = line.split()
        if len(p) != 3:
            continue
        try:
            pid, cpu_ns, delay_ns = map(int, p)
        except ValueError:
            continue
        if pid == marker:
            sample += 1
        if sample >= 0:
            data.setdefault(pid, {})[sample] = cpu_ns / 1e9
    # Keep the 24 CPU-burning worker PIDs (parents have near-zero CPU).
    results = []
    for pid, d in data.items():
        idx = sorted(d)
        if len(idx) <= 2 * trim + 1:
            continue
        w = idx[trim:len(idx) - trim]
        cpu_s = d[w[-1]] - d[w[0]]
        life = w[-1] - w[0]
        cpu_full = d[idx[-1]] - d[idx[0]]
        if life > 0:
            results.append((cpu_s, life, cpu_full, pid))
    top = sorted(results, reverse=True)[:24]
    return top


def summarize(pattern, label):
    jains, slows, shares, migrations = [], [], [], []
    for p in [Path(x) for x in sorted(glob.glob(str(RES / pattern)))]:
        if "warmup" in p.name:
            continue
        top = analyze(p)
        if len(top) < 20:
            continue
        sh = [c / (0.5 * life) for c, life, _, _ in top]
        sl = [15.0 / cf for _, _, cf, _ in top if cf > 0]
        jains.append(sum(sh) ** 2 / (len(sh) * sum(x * x for x in sh)))
        slows.extend(sl)
        shares.extend(sh)
        mp = Path(str(p).replace(".schedstat", ".perf"))
        m = re.search(r"([\d,]+)\s+cpu-migrations", mp.read_text(errors="replace"))
        if m:
            migrations.append(int(m.group(1).replace(",", "")))
    ss = sorted(slows)
    print(f"{label}: n={len(jains)} jain_share={st.median(jains):.4f} "
          f"({min(jains):.4f}-{max(jains):.4f}) "
          f"median_slowdown={st.median(slows):.2f}x "
          f"p90_slowdown={ss[int(0.9*(len(ss)-1))]:.2f}x "
          f"median_alloc_cpu={st.median([s*0.5 for s in shares]):.3f} core (fair=0.5) "
          f"cpu_migrations={st.median(migrations) if migrations else None}")


summarize("d5600x_eevdf_eqfair_r*.txt.schedstat", "EEVDF 24x15s")
summarize("d5600x_rusty_eqfair_r*.txt.schedstat", "rusty 24x15s")
