# Desktop Tier B plan (deferred until the desktop is available)

These experiments are **not run yet**. They are the desktop half of the review response.
The laptop equivalents are being executed first.

## Setup facts to collect before running

- RAM size and speed.
- Storage model and whether `/tmp/p2dq_fiofile` is on SSD/NVMe.
- BIOS version and CPU microcode.
- Boost/turbo state and SMT state.
- NVIDIA driver version and CUDA toolkit version.
- `CONFIG_HZ` and preemption model (from `/proc/config.gz` or `/boot/config-*`).
- L3 shared-CPU map:
  ```bash
  lscpu -e
  for d in /sys/devices/system/cpu/cpu*/cache/index3/shared_cpu_list; do
    echo "$d $(cat $d)"
  done
  ```

## D1. Short-slice EEVDF control

- No `scx_*` scheduler loaded.
- Use `tools/set_slice` and `scripts/run_slice_batch.sh` with slices 100/500/1000 µs.
- Loads: 6/12/24 hogs, warm-up + 10 repeats.
- Compare with EEVDF default and existing/repeated bpfland.

## D2. 10+ repeats and second latency tool

- 10 repeats for desktop sweep at 6/12/24 hogs (EEVDF vs bpfland) and p2dq default/`--deadline`.
- Run `runqlat` and/or `perf sched timehist` in parallel under root.
- Parse schbench sample counts; add bootstrap intervals, Mann-Whitney tests, effect sizes.
- Log frequency and temperature during each batch.

## D3. Imbalanced rusty test

- New workload with unequal task phases (long/short/bursty) or a parallel build.
- Runs: EEVDF, rusty default, rusty `--no-load-balance`.
- Fairness from `/proc/<pid>/schedstat` CPU time, not bogo-ops/s.
- Keep perf context-switch and migration counters; warm-up + 10 repeats.

## D4. Topology ablation

- Using the desktop L3 map, confine foreground and hogs to a single L3 domain with `taskset`/cpuset.
- Rerun p2dq default vs EEVDF, 10 repeats.
- If the desktop p2dq regression disappears, the dual-L3 explanation gains support.

## D5. Energy and GPU

- `perf stat -e power/energy-pkg/,power/energy-cores/,power/energy-gpu/,power/energy-psys/` for p2dq EAS/default and relevant lavd configs.
- Note that RAPL `energy-gpu` may not capture the NVIDIA dGPU; external meter needed for full-system energy.
- Describe existing `cosmos/nogpu` control; verify whether glmark `20870` is a score or FPS.
- Optional: Nsight Systems for GPU idle/sampling evidence.

## Order after desktop is available

1. Collect setup facts and L3 map.
2. D1 short-slice EEVDF.
3. D2 10-repeat campaign + second latency tool.
4. D3 imbalanced rusty.
5. D4 topology ablation.
6. D5 energy/GPU.
7. Rebuild figures and paper with all desktop results.
