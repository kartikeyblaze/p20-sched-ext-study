# Tools and sources

- `set_slice.c` — `sched_setattr()` helper used for short-slice EEVDF controls
  (`gcc -O2 -o set_slice set_slice.c`)
- `cosmos_gpu.cu` — CUDA frame-time workload used on the RTX 2070 Super desktop
  (`nvcc -O2 -o cosmos_gpu cosmos_gpu.cu -lcudart`)
- `p2dq_src/` — C compile tree used as the 12-way background build load for the
  mixed p2dq workload (`make -j12 all` / `make clean`); compiled `.o` binaries are
  excluded
- `NPB3.3.1.tar.gz` — NAS Parallel Benchmarks 3.3 source used for BT.A 4/9-rank
  controls; build MPI binaries with `mpif77`/`gfortran` and
  `-fallow-argument-mismatch` in `config/make.def`
- `help/` — saved `scx_<scheduler> --help` snapshots for scheduler version 1.1.4

Compiled executables and prebuilt benchmark binaries are intentionally not
checked in.
