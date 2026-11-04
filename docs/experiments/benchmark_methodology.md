# AES-CTR benchmark methodology

## 1. Objective

The benchmark compares the dedicated sequential AES-128-CTR implementation
(V0) with the OpenMP block-level implementation (V1). Milestone 4 collects and
validates reproducible measurements; interpretation and visualization are
reserved for Milestone 5.

## 2. Experimental platform

The initial dataset is collected on:

```text
CPU:             13th Gen Intel Core i5-13400F
Physical cores:  10
Logical CPUs:    16
Architecture:    hybrid P-core / E-core
Operating system: Ubuntu Linux
Compiler:        GCC/G++ 13.3
C++ standard:    C++17
OpenMP:          4.5
Build:           Release (-O3 -DNDEBUG)
```

Exact runtime settings, detected tool versions, compiler flags, OpenMP limits,
and environment variables are recorded in
`benchmarks/raw/benchmark_metadata.json` for every formal run.

## 3. Implementations

- **V0 Sequential:** `aes_ctr_encrypt_sequential()`; dedicated baseline used
  for `T_seq`.
- **V1 OpenMP:** `aes_ctr_encrypt_openmp()`; one AES-CTR block per work-sharing
  iteration with `schedule(static)` and an explicit requested thread count.

Both implementations use the same software `AES128::encrypt_block()`, expanded
key, `make_counter()`, input, initial counter, and output semantics. OpenMP with
one thread is not substituted for V0.

## 4. Deterministic input generation

Input is generated in memory before timing. A fixed-state 32-bit linear
congruential generator is combined with the low byte of the element index:

```text
state_0 = 0x6d2b79f5
state_i = state_(i-1) * 1664525 + 1013904223  (mod 2^32)
byte_i  = high_byte(state_i) XOR low_byte(i)
```

The generator resets to the same seed for every data size. No random generation
or file I/O occurs in the timed region.

## 5. Configuration matrix

Data sizes:

```text
1, 4, 16, 64, 256 MiB
```

OpenMP requested thread counts:

```text
1, 2, 4, 8, 16
```

For each size, the run order is:

```text
V0 Sequential
V1 OpenMP 1
V1 OpenMP 2
V1 OpenMP 4
V1 OpenMP 8
V1 OpenMP 16
```

This produces 30 configurations. Each configuration uses two warm-up runs and
ten measured runs by default, for 300 raw measured samples. Warm-ups are not
written to the raw CSV.

## 6. Correctness prerequisite

Before timing any configuration for a data size, the benchmark:

1. computes a V0 reference ciphertext;
2. computes V1 ciphertext with requested counts 1, 2, 4, 8, and 16;
3. compares each V1 output byte-for-byte against V0; and
4. stops immediately if any mismatch occurs.

The project CTest suite must also pass before the benchmark executable is run.

## 7. Warm-up

Every V0 and V1 configuration executes two complete warm-up transforms before
measurement. Warm-ups exercise the same implementation and output buffer as the
measured runs. They may reduce first-run effects but cannot remove all OS,
frequency, cache, or thermal variation.

## 8. Timing boundary

Timing uses `std::chrono::steady_clock`.

Inside the timed region:

- one call to the selected AES-CTR transform;
- all counter generation, software AES block work, and byte XOR operations;
- for V1, parallel-region entry, team/runtime setup, work sharing, the implicit
  barrier, and parallel-region exit.

Outside the timed region:

- deterministic input generation and input allocation;
- output/reference allocation;
- AES object construction and key expansion;
- correctness comparison;
- warm-up timing storage;
- checksum consumption;
- CSV and console output; and
- all file I/O.

Both encryption functions call `output.resize(input.size())`. The benchmark
pre-sizes `output`, so repeated resize calls keep the same size/capacity and do
not reallocate. The call overhead itself remains inside both timing paths.

## 9. Preventing dead-code elimination

After every transform, outside timing, the benchmark consumes selected
ciphertext bytes into a checksum accumulator. The accumulator is printed and
stored in metadata. Correctness comparison also observes complete ciphertexts
before measurements. No expensive checksum is calculated inside timing.

## 10. Raw measurements

`benchmarks/raw/aes_benchmark_raw.csv` stores one row per measured run:

```text
implementation,data_size_bytes,data_size_mib,aes_blocks,
threads_requested,threads_actual,run,time_ms,throughput_mib_s
```

V0 uses `threads_requested=0` and `threads_actual=0`, explicitly distinguishing
it from V1 with one OpenMP thread. Raw samples are not filtered and outliers are
not removed automatically.

## 11. Metrics and statistics

Throughput:

```text
Throughput = data_size_mib / (time_ms / 1000)
```

For every configuration, the summary contains sample count, mean, median,
sample standard deviation (`N-1`), minimum, and maximum time, plus mean and
median throughput.

Speedup uses the dedicated V0 mean for the same size:

```text
S(p) = mean(T_seq) / mean(T_p)
```

Efficiency uses the actual OpenMP team size:

```text
E(p) = S(p) / p_actual
```

V0 summary rows use speedup and efficiency values of `1.0`. These calculated
columns prepare the dataset for later analysis; Milestone 4 does not interpret
their scaling behavior.

## 12. Dataset validation

The summarizer requires:

- exactly 300 rows with default settings;
- all 30 expected configurations;
- ten unique run indices per configuration;
- no duplicate samples;
- finite, positive time and throughput;
- valid data-size and AES-block relationships;
- valid requested/actual thread counts;
- a stable actual team size within each configuration; and
- throughput consistent with size and time units.

Any failure prevents summary generation and makes the orchestration script exit
non-zero. Validation results are written to
`benchmarks/summary/dataset_validation.txt`.

## 13. System and runtime conditions

The benchmark records:

- CPU model and logical processor count;
- compiler and CMake versions;
- OpenMP version, maximum threads, dynamic setting, and thread limit;
- `OMP_NUM_THREADS`, `OMP_PROC_BIND`, and `OMP_PLACES` if defined;
- build type and compiler flags;
- schedule, sizes, run counts, and thread counts; and
- absence/presence of `-march=native`, `-maes`, and AES-NI intrinsics.

The framework does not change affinity or runtime environment variables.

## 14. Known limitations

- Background OS processes can disturb individual samples.
- The hybrid P-core/E-core scheduler can place threads differently across runs.
- CPU frequency scaling and turbo behavior are not fixed.
- Thermal state is not controlled.
- Thread affinity is recorded when configured but is not explicitly controlled.
- Cache state is influenced by warm-ups and by preceding configurations.
- Configuration order is fixed rather than randomized.
- The OpenMP implementation creates a fresh parallel region per transform.

These limitations must be considered during Milestone 5 analysis. No final
performance conclusion is made here.

## 15. Reproduction

From the repository root:

```bash
./scripts/benchmark/run_benchmark.sh
```

The script configures a Release build, builds, runs CTest, executes the complete
benchmark, validates the raw dataset, and generates the summary CSV. Optional
run-count overrides are available through `WARMUP_RUNS` and `MEASURED_RUNS`,
but the formal dataset uses the defaults `2` and `10`.

Hardware description corrected on 2026-10-05 to Intel Core i5-13400F based on user confirmation and local lscpu/procfs verification (10 physical cores, 16 logical CPUs). Original benchmark metadata is preserved unchanged; benchmark values were not modified. See docs/report/report_sources.md.
