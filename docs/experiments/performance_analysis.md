# AES-CTR performance analysis

## 1. Objective

This document analyzes the validated Milestone 4 measurements for the V0
sequential and V1 OpenMP AES-128-CTR implementations. It reports the measured
runtime, speedup, parallel efficiency, throughput, and run-to-run variability.
It does not rerun or alter the benchmark data.

## 2. Dataset

The analysis reads the following existing artifacts:

- `benchmarks/raw/aes_benchmark_raw.csv`;
- `benchmarks/summary/aes_benchmark_summary.csv`;
- `benchmarks/summary/dataset_validation.txt`; and
- `benchmarks/raw/benchmark_metadata.json`.

The raw dataset contains 300 measured samples: 30 configurations with 10 runs
per configuration. It covers V0 at five data sizes and V1 at the same five
sizes with 1, 2, 4, 8, and 16 threads. The Milestone 4 validation status is
`PASS`. The raw CSV SHA-256 before and after analysis is
`915bbc26303860db0e5ae70dbd594eb53100ec8d33b7e0679dbdff53dd5eef19`.

The analysis script independently recalculated the mean, median, sample
standard deviation, minimum, maximum, mean and median throughput, speedup, and
parallel efficiency. Comparison with the existing summary passed; the largest
absolute difference was `5.00051555719e-10` and the largest relative difference
was `4.79442250631e-09`, both attributable to decimal serialization and within
the configured floating-point tolerance.

## 3. Experimental setup

The measurements were collected on an Intel Core i5-13400F with 10 physical
cores and 16 logical processors. This is a hybrid P-core/E-core processor.
Compilation used GCC 13.3.0, C++17, OpenMP 4.5, and a Release build with
`-O3 -DNDEBUG`. AES-NI, architecture-specific flags, SIMD, and GPU acceleration
were not enabled. The OpenMP implementation used `schedule(static)`.

The formal matrix used data sizes of 1, 4, 16, 64, and 256 MiB. Each
configuration had two unrecorded warm-up runs followed by ten measured runs.
`OMP_NUM_THREADS`, `OMP_PROC_BIND`, and `OMP_PLACES` were unset, and OpenMP
dynamic teams were disabled.

## 4. Timing methodology

Timing covers one AES-CTR transform call. It includes counter generation,
software AES block encryption, XOR work, and, for V1, OpenMP parallel-region
entry, work sharing, the implicit barrier, and exit. Input generation, key
expansion, correctness comparison, checksum work, console output, and file I/O
are outside the timed region.

The dedicated V0 mean at each size is the formal sequential baseline:

```text
S(p) = mean(T_seq) / mean(T_p)
E(p) = S(p) / p
```

V1 with one thread remains a separate measurement and is not substituted for
V0. Mean throughput is the arithmetic mean of per-run throughput values, so it
is not necessarily exactly `size / mean_time`, especially for noisy samples.

## 5. Runtime analysis

| Size | V0 (ms) | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 MiB | 10.135 | 10.616 | 5.327 | 2.849 | 2.891 | 3.373 |
| 4 MiB | 40.702 | 42.508 | 21.371 | 13.170 | 10.692 | 7.397 |
| 16 MiB | 162.452 | 169.772 | 85.041 | 46.601 | 41.246 | 28.599 |
| 64 MiB | 653.163 | 679.033 | 341.246 | 178.367 | 143.910 | 107.946 |
| 256 MiB | 2597.531 | 2719.261 | 1363.228 | 687.377 | 538.413 | 379.237 |

At 1 MiB, mean runtime falls through four threads, then rises slightly at eight
threads and more clearly at sixteen threads. The minimum observed mean is
therefore 2.849 ms at four threads. For 4–256 MiB, every tested increase in
thread count reduces the mean runtime, with sixteen threads producing the
lowest observed mean for those sizes.

## 6. Speedup analysis

| Size | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---:|---:|---:|---:|---:|---:|
| 1 MiB | 0.955 | 1.902 | 3.557 | 3.506 | 3.004 |
| 4 MiB | 0.958 | 1.905 | 3.090 | 3.807 | 5.502 |
| 16 MiB | 0.957 | 1.910 | 3.486 | 3.939 | 5.680 |
| 64 MiB | 0.962 | 1.914 | 3.662 | 4.539 | 6.051 |
| 256 MiB | 0.955 | 1.905 | 3.779 | 4.824 | 6.849 |

All five one-thread V1 configurations have speedup below one because OpenMP
one-thread time exceeds V0 time. No configuration has speedup greater than its
thread count; the measured scaling is sub-linear throughout. The largest
speedup is 6.849 for 256 MiB at sixteen threads. At sixteen threads, speedup
generally improves as the input grows, from 3.004 at 1 MiB to 6.849 at 256 MiB.

## 7. Parallel efficiency analysis

| Size | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---:|---:|---:|---:|---:|---:|
| 1 MiB | 95.47% | 95.12% | 88.93% | 43.83% | 18.78% |
| 4 MiB | 95.75% | 95.23% | 77.26% | 47.58% | 34.39% |
| 16 MiB | 95.69% | 95.51% | 87.15% | 49.23% | 35.50% |
| 64 MiB | 96.19% | 95.70% | 91.55% | 56.73% | 37.82% |
| 256 MiB | 95.52% | 95.27% | 94.47% | 60.31% | 42.81% |

Two-thread efficiency is consistently close to 95%. Efficiency declines at
higher thread counts even where total speedup continues to rise. For example,
256 MiB increases from speedup 4.824 at eight threads to 6.849 at sixteen, but
efficiency falls from 60.31% to 42.81%. This distinguishes useful additional
speedup from proportional scaling.

## 8. Throughput analysis

| Size | V0 | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 MiB | 98.675 | 94.201 | 187.717 | 351.890 | 348.885 | 357.204 |
| 4 MiB | 98.279 | 94.103 | 187.177 | 320.172 | 375.933 | 568.429 |
| 16 MiB | 98.491 | 94.244 | 188.145 | 348.404 | 388.198 | 575.515 |
| 64 MiB | 98.009 | 94.252 | 187.555 | 360.225 | 445.796 | 597.452 |
| 256 MiB | 98.555 | 94.144 | 187.798 | 372.585 | 476.173 | 675.723 |

All values are MiB/s. V0 remains near 98 MiB/s and OpenMP one-thread remains
near 94 MiB/s across sizes. The highest mean throughput is 675.723 MiB/s for
256 MiB at sixteen threads. A single raw sample reached 787.776 MiB/s, but that
sample is not presented as the representative configuration throughput.

At 1 MiB, sixteen threads has a slightly larger arithmetic mean of per-run
throughput than four threads even though four threads has the smaller mean
runtime. This is a consequence of high sixteen-thread variability and averaging
the reciprocal timing values; it is not evidence that sixteen threads has the
better representative runtime.

## 9. Effect of data size

The sequential and one-/two-thread throughput series are already stable over
the measured sizes, so fixed setup cost is not the only determinant of their
performance. High-thread scalability improves more visibly with size. At
sixteen threads, efficiency rises from 18.78% at 1 MiB to 42.81% at 256 MiB,
and speedup rises from 3.004 to 6.849. Larger workloads therefore make the
available parallel work more effective in this dataset, although sixteen-thread
efficiency remains below 50% at every size.

The small-input results are not uniformly poor: 1 MiB reaches 3.557 speedup at
four threads. However, it has non-monotonic scaling beyond four threads and its
sixteen-thread measurements are the least stable. At 4 MiB, sixteen threads
achieves 5.502 speedup, but the four- and sixteen-thread CV values are also
high, so individual results at this size require caution.

## 10. OpenMP one-thread overhead

| Size | V0 mean (ms) | OMP 1 mean (ms) | Overhead |
|---:|---:|---:|---:|
| 1 MiB | 10.135 | 10.616 | 4.749% |
| 4 MiB | 40.702 | 42.508 | 4.437% |
| 16 MiB | 162.452 | 169.772 | 4.506% |
| 64 MiB | 653.163 | 679.033 | 3.961% |
| 256 MiB | 2597.531 | 2719.261 | 4.686% |

V1 with one thread is slower than V0 at every size. The overhead stays within
3.961–4.749% and is not monotonically reduced by larger inputs; in particular,
it returns to 4.686% at 256 MiB. The data therefore does not support a claim
that this relative overhead consistently vanishes as size grows.

## 11. Measurement variability

The coefficient of variation is calculated as sample standard deviation divided
by mean runtime. Across all 30 configurations, the lowest CV is 0.104859% for
64 MiB with one OpenMP thread, while the highest is 34.987966% for 1 MiB with
sixteen threads. Other high-variability cases include 4 MiB/four threads
(26.792%), 4 MiB/sixteen threads (24.014%), 16 MiB/sixteen threads (16.630%),
and 16 MiB/four threads (14.011%).

At 256 MiB, CV ranges from 0.114% for V0 to 4.087% for eight threads, with the
sixteen-thread CV at 3.340%. Thus the largest data size is substantially more
stable than several small and medium high-thread configurations, although
variation still increases relative to its sequential run. No sample was
removed. The variation could reflect OS scheduling, frequency/turbo changes,
hybrid-core placement, background activity, or thermal state; those influences
were not independently measured and cannot be assigned as causes.

## 12. Scalability characteristics

Measured returns begin to diminish at different points by size. For 1 MiB they
diminish after four threads: eight and sixteen threads increase mean runtime.
For 4–256 MiB, runtime continues to improve through sixteen threads, but the
declining efficiency shows that each doubling contributes less than an ideal
doubling. The drop is particularly visible between four and eight threads and
between eight and sixteen threads. Larger inputs retain more useful work per
thread and show better high-thread efficiency, but none approaches linear
sixteen-thread scaling.

The best-observed table is descriptive only. Four threads gives the minimum
mean time for 1 MiB; sixteen threads gives the minimum mean for 4–256 MiB. The
experiment does not establish a universally optimal thread count for other
machines, system states, data sizes, or implementations.

## 13. Strong scaling

For each data size, the experiment holds the problem size fixed and increases
the thread count. It is therefore a strong-scaling-style experiment. Sweeping
five problem sizes shows how finite workload affects the strong-scaling curves,
but this is not weak scaling: work per thread was not deliberately kept
constant as the thread count changed.

## 14. Hardware considerations

The i5-13400F exposes 16 logical processors across 10 non-identical physical
cores. P-cores, E-cores, and simultaneous multithreading on P-cores can differ
in per-thread capacity. Because affinity and placement were not controlled or
recorded, a requested team does not imply 16 equivalent workers, and no anomaly
can be attributed to a specific core type. Hybrid scheduling is a plausible
influence on high-thread scaling and variability, not a measured explanation.

## 15. Amdahl's Law

Amdahl's Law provides the idealized bound

```text
S(p) = 1 / ((1 - f) + f/p)
```

for parallel fraction `f`. The observed sub-linear curves are qualitatively
consistent with a non-parallel component and overheads that grow in importance
as thread count rises. No value of `f` is fitted here because the actual system
also includes parallel-region cost, barriers, scheduling, cache and memory
effects, heterogeneous cores, frequency changes, and finite workloads. File I/O
is excluded, so these speedups describe encryption computation only.

## 16. Bottlenecks

Measured evidence:

- OpenMP one-thread time is 3.961–4.749% above V0.
- Speedup is sub-linear for every multi-thread configuration.
- Efficiency generally decreases as thread count grows.
- The 1 MiB runtime stops improving after four threads.
- Several high-thread configurations have substantially higher CV.

These observations are consistent with OpenMP team/region overhead, implicit
barrier and scheduling cost, cache or memory-system contention, hybrid-core and
SMT effects, frequency scaling, and finite work per thread. The benchmark did
not measure hardware counters, bandwidth, placement, power, or temperature, so
it cannot prove that any one of these is the dominant bottleneck.

## 17. Limitations

- P-cores and E-cores have unequal characteristics.
- Thread affinity and exact worker placement were not explicitly controlled.
- CPU frequency and turbo behavior were not fixed or recorded per run.
- Thermal state was not controlled.
- Background operating-system activity was not isolated.
- Configurations ran in a fixed, non-randomized order.
- Ten samples limit characterization of long-tailed system noise.
- Mean throughput averages per-run reciprocals, which matters for noisy data.
- Only one machine, compiler configuration, and OpenMP schedule were measured.
- File I/O and key expansion are outside the timed region.

## 18. Key findings

1. Independent recomputation verified all summary metrics against 300 raw
   samples, and the raw file remained byte-for-byte unchanged.
2. OpenMP one-thread overhead is positive at every size and ranges from 3.961%
   to 4.749% relative to the dedicated V0 baseline.
3. No measured configuration is superlinear; all scaling is sub-linear.
4. Two threads deliver about 1.90x speedup with about 95% efficiency at every
   tested size.
5. The 1 MiB case has its minimum mean runtime at four threads; adding eight or
   sixteen threads does not improve it.
6. The best observed sixteen-thread speedup improves from 3.004 at 1 MiB to
   6.849 at 256 MiB, showing better high-thread scalability for larger inputs.
7. The maximum mean throughput is 675.723 MiB/s at 256 MiB/sixteen threads.
8. High-thread measurements for some small and medium sizes are noisy; the
   maximum CV is 34.988% at 1 MiB/sixteen threads.
9. Even at 256 MiB, sixteen-thread efficiency is 42.81%, so additional threads
   improve total throughput while delivering diminishing proportional returns.

## 19. Conclusion

OpenMP block parallelism substantially improves AES-CTR compute throughput, and
larger inputs make high thread counts more effective. It does not scale linearly
on this platform. The dedicated sequential implementation remains the correct
baseline, OpenMP one-thread overhead is measurable, and the non-monotonic and
high-variability cases must remain visible. The results support strong-scaling
claims only for this measured environment and matrix.

Regenerate every derived table and figure, without rerunning the benchmark,
from the repository root:

```bash
./scripts/plotting/run_analysis.sh
```


Hardware description corrected on 2026-10-05 to Intel Core i5-13400F based on user confirmation and local lscpu/procfs verification (10 physical cores, 16 logical CPUs). Original benchmark metadata is preserved unchanged; benchmark values were not modified. See docs/report/report_sources.md.
