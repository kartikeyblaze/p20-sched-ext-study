# P20 laptop handoff notes

## 0. Purpose

You are the opencode instance on the **laptop** (Intel Core 5 210H). Continue the P20
study: sched_ext schedulers vs. the EEVDF baseline — tail latency, throughput,
fairness. The desktop campaign is complete; these notes tell you exactly what to
run here and how to mirror the desktop protocol so results are comparable.

The user toggles schedulers with `sudo` in their own terminal (sudo needs a
password). You run the benchmark scripts and collect/parse results. Do not attempt
`sudo` yourself.

Baseline wording for the paper: "EEVDF as shipped in linux-cachyos 7.3.5-2
(CachyOS patch set, Clang LTO + AutoFDO + Propeller)." Never call it vanilla EEVDF.

## 1. Machine facts to verify (do not assume)

| Item | Expected from earlier notes | Verify with |
|---|---|---|
| CPU | Intel Core 5 210H, hybrid P/E, 12 logical CPUs | `lscpu \| grep -E 'Model name\|CPU(s)\|Thread\|Core'`, `lscpu -e` |
| Kernel | 7.3.5-2-cachyos | `uname -r` |
| Base scheduler | EEVDF, no BORE/BMQ | `sysctl kernel.sched_bore`, `zgrep -E 'CONFIG_SCHED_(BORE\|BMQ\|ALT)' /proc/config.gz` |
| sched_ext at baseline | disabled | `cat /sys/kernel/sched_ext/state` |
| Governor | performance on all 12 CPUs | `cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor \| sort \| uniq -c` |
| AC power | yes; battery Charging/Full | `grep -H . /sys/class/power_supply/*/online`, `cat /sys/class/power_supply/BAT*/status` |
| Platform profile | unrecorded; set performance if available | `cat /sys/firmware/acpi/platform_profile` |
| GPU | unknown; may be iGPU only | `lspci \| grep -Ei 'VGA\|3D\|display'`, `nvidia-smi -L` |
| Background | warp-svc (VPN), niri compositor, noctalia, vicinae helpers | `ps -eo pid,pcpu,comm --sort=-pcpu \| head -8` |
| Quiet check | load average near 0 | `uptime` |

Past laptop pilot (12-worker EEVDF, GUI): wake p50 3 µs, p90 17 µs, p99 1362 µs,
p99.9 1610 µs, average RPS 2484. Earlier load-average spike (~1.0) was resolved
(0.01, 0.05, 0.02) — if it returns, find the process before starting.

## 2. Preflight — run these and paste the output

```bash
uname -r
cat /sys/kernel/sched_ext/state
cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort | uniq -c
grep -H . /sys/class/power_supply/*/online
cat /sys/class/power_supply/BAT*/status
cat /sys/firmware/acpi/platform_profile
lscpu -e
lspci | grep -Ei 'VGA|3D|display'
uptime
ps -eo pid,pcpu,comm --sort=-pcpu | head -8
```

Do not start any test until the governor is `12 performance`, the machine is on
AC with the battery Charging/Full, sched_ext is `disabled`, and the 1-minute load
average is below ~0.2.

## 3. Tooling and setup

```bash
sudo pacman -S --needed scx-scheds stress-ng cpupower sysstat bpftrace sysbench fio rt-tests bcc-tools glmark2
sudo sysctl kernel.perf_event_paranoid=-1
```

Copy the desktop `scripts/` and `tools/` directories into `~/p20/` on this machine.

**Critical adaptation:** the batch scripts hardcode the label prefix `desktop_`.
Change it to `laptop_` in:
`run_batch.sh`, `run_rusty_batch.sh`, `run_p2dq_batch.sh`,
`run_p2dq_tuned_batch.sh`, `run_cosmos_batch.sh`.

The per-run scripts use `$HOME/p20`, and the parsers derive the scheduler name
from the label (`label.split("_")[1]`), so they need no changes. `parse_sweep.py`
skips labels containing `warmup`; keep that behaviour.

For the P-core-pinned lavd runs, add a `config` column to `parse_sweep.py` so the
pinned and unpinned variants are distinguishable in `sweep_summary.csv`:
set `config = "pinned" if "pinned" in name else "default"` and add it to the row
dict and field list.

Check for CUDA before planning GPU work: `command -v nvcc` (desktop had it at
`/opt/cuda/bin/nvcc`; the laptop may not).

## 4. Environment rules

- Keep the GUI (Hyprland/niri style desktop is a stated design choice), but close
  browsers and chat/file-manager apps. Leave the VPN daemon and compositor running.
- Keep the same environment for every baseline and scheduler run; never mix TTY
  and GUI within one comparison.
- Wait ~2 minutes after login, then check `uptime` before each batch.
- Do not touch mouse/keyboard during a run.
- Every case: one warm-up run (discarded), then 5 repeats, median + spread.
- Record scheduler, kernel, ops string, governor and power state with each run —
  the scripts already write the header line.
- Alternate schedulers where practical (baseline → scheduler → baseline → …) to
  spread drift. Do not run all of one scheduler first if avoidable.
- The user starts/stops schedulers. After each scheduler, confirm:
  `cat /sys/kernel/sched_ext/state` back to `disabled` before the next baseline.

## 5. Run matrix

| Order | Scheduler | Script | Workload | Main metric |
|---|---|---|---|---|
| 1 | EEVDF | `scripts/run_batch.sh eevdf` | schbench foreground + 0/6/12/24 stress-ng hogs | wake p99 |
| 1 | bpfland | `sudo scx_bpfland`, then `scripts/run_batch.sh bpfland` | same | wake p99, hog bogo-ops/s |
| 2 | EEVDF | `scripts/run_rusty_batch.sh eevdf` | sysbench 12-thread + 12 per-core hogs | events/s, Jain's index |
| 2 | rusty | `sudo scx_rusty`, then `scripts/run_rusty_batch.sh rusty` | same | events/s, migrations |
| 3 | EEVDF | `scripts/run_p2dq_batch.sh eevdf` | compile + fio + schbench | wake p99 |
| 3 | p2dq default | `sudo scx_p2dq`, then `scripts/run_p2dq_batch.sh p2dq` | same | wake p99 |
| 3 | p2dq tuned | `sudo scx_p2dq --deadline`, then `scripts/run_p2dq_tuned_batch.sh` | same | wake p99 |
| 4 | EEVDF + lavd | `sudo scx_lavd`, then a sweep batch labelled `laptop_lavd_*` | same sweep | wake p99 |
| 4 | lavd pinned | `taskset -c <P-core list>` on the schbench foreground | same, pinned | wake p99, pinned vs floating |
| 5 | GPU (conditional) | see §7 | CUDA + glmark2 under 12 hogs | frame p99, FPS |

Hybrid-specific note: `scx_lavd` is the P/E-aware scheduler and only makes sense
on this machine. Do one unpinned sweep and one P-core-pinned run; report both.

## 6. Scheduler control

Two terminals: one for `sudo scx_*` (user runs it, Ctrl+C to stop), one for scripts.
After starting, verify:

```bash
cat /sys/kernel/sched_ext/state          # enabled
cat /sys/kernel/sched_ext/root/ops       # e.g. bpfland_1.1.4_x86_64_unknown_linux_gnu
```

The ops string is versioned. The scripts handle it via `pgrep -x "scx_${ops%%_*}"`,
which correctly finds `scx_bpfland`, `scx_rusty`, etc. Do not use
`pgrep -x 'scx_.*' | head -1` — on the desktop that picked `scx_loader` instead of
the scheduler and produced a bogus overhead measurement.

## 7. GPU decision tree

- If `lspci` shows a discrete NVIDIA GPU and `nvidia-smi -L` works:
  run `sudo scx_cosmos -g` and use both GPU workloads exactly as on the desktop:
  - CUDA: compile `tools/cosmos_gpu.cu` with nvcc, then `scripts/run_cosmos_batch.sh <sched> cuda`.
  - glmark2: `scripts/run_cosmos_batch.sh <sched> glmark` (jellyfish, 1280x720 offscreen, 20 s).
- If only integrated graphics: **skip cosmos**, record the reason in notes, and do
  not put laptop GPU numbers in the same chart as desktop GPU numbers.
- `cosmos -g` uses NVML process utilisation; the GPU workload must register GPU
  use (both CUDA and glmark2 jellyfish did on the desktop, ~80% SM).

## 8. Pitfalls already hit on the desktop

- schbench writes results to stderr; all scripts redirect `2>&1`. Keep it.
- `updatedb` can occupy a core for ~30 s after package installs; wait for
  `pgrep -x updatedb` to clear and for load average to decay before starting.
- `perf stat -a` needs `kernel.perf_event_paranoid=-1`; at 1 or 2 the counter
  files contain only a header and migrations silently parse as 0.
- Load average decays slowly after a 24-hog run; 1-minute values stay high for a
  minute or two. Check live CPU with `ps -eo pid,pcpu,comm --sort=-pcpu | head`.
- Do not interpret `sched delay` from schbench's final line (often 0); use the
  percentile blocks.
- Old failed run files contain only a header; parsers skip them because they have
  no `Wakeup Latencies` block. Archive them rather than deleting blindly.

## 9. Outputs and paste-back format

Expected CSVs in `results/`: `sweep_summary.csv`, `rusty_summary.csv`,
`p2dq_summary.csv`, `cosmos_summary.csv` (if GPU exists). Keep the same column
schema as the desktop — do not rename fields.

After each batch, paste back to the desktop opencode:

```
environment: GUI, governor=performance(all), AC=yes, battery=Charging, platform_profile=<value>, kernel=<version>
<scheduler>/<workload>: median <metric> (<min-max>) vs EEVDF <median> (<min-max>)
any errors or deviations from this file
```

Append all findings, surprises and deviations to `~/p20/notes.md` on the laptop.

## 10. Desktop reference results (comparison targets)

| Scheduler | Workload | Metric | EEVDF | Scheduler | Verdict |
|---|---|---|---|---|---|
| bpfland | schbench + 12/24 hogs | wake p99 | 1814 / 3220 µs | 1005 / 1007 µs | positive at saturation |
| rusty | 12-thread uniform batch | events/s | 4575 | 4578 | null (37× migrations) |
| p2dq default | mixed compile+fio+schbench | wake p99 | 1630 µs | 10160 µs | negative |
| p2dq `--deadline` | same | wake p99 | 1630 µs | 2904 µs | improved, still negative |
| cosmos `-g` | CUDA + 12 hogs | frame p99 | 14.11 ms | 9.74 ms | positive |
| cosmos `-g` | glmark2 jellyfish | FPS | 20870 | 22847 | positive |
| tickless | HPC quiet loop | tick rate | n/a | n/a | excluded (no `nohz_full`) |

Frame negative results as **boundary conditions** (workload/config mismatch),
not as "scheduler X is bad". Mechanism evidence matters: migration counts,
hog throughput cost, scheduler CPU overhead.
