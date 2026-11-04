# AES-CTR performance summary

All values are derived from the immutable Milestone 4 raw dataset. V0 is the
dedicated sequential baseline. These tables describe this benchmark dataset;
they do not establish a universally optimal configuration.

## Mean runtime (ms)

| Size | V0 | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---|---|---|---|---|---|---|
| 1 MiB | 7.893 | 8.795 | 4.581 | 3.067 | 2.451 | 2.125 |
| 4 MiB | 33.962 | 36.051 | 17.675 | 10.802 | 10.741 | 6.449 |
| 16 MiB | 136.292 | 134.230 | 67.273 | 34.517 | 30.987 | 20.496 |
| 64 MiB | 494.300 | 553.628 | 273.374 | 138.438 | 105.284 | 79.533 |
| 256 MiB | 1969.844 | 2258.323 | 1192.612 | 602.999 | 438.565 | 331.550 |

## Speedup versus V0

| Size | V0 | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---|---|---|---|---|---|---|
| 1 MiB | 1.000 | 0.897 | 1.723 | 2.573 | 3.220 | 3.715 |
| 4 MiB | 1.000 | 0.942 | 1.922 | 3.144 | 3.162 | 5.266 |
| 16 MiB | 1.000 | 1.015 | 2.026 | 3.949 | 4.398 | 6.650 |
| 64 MiB | 1.000 | 0.893 | 1.808 | 3.571 | 4.695 | 6.215 |
| 256 MiB | 1.000 | 0.872 | 1.652 | 3.267 | 4.492 | 5.941 |

## Parallel efficiency

| Size | V0 | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---|---|---|---|---|---|---|
| 1 MiB | 100.00% | 89.74% | 86.15% | 64.33% | 40.25% | 23.22% |
| 4 MiB | 100.00% | 94.21% | 96.08% | 78.60% | 39.52% | 32.91% |
| 16 MiB | 100.00% | 101.54% | 101.30% | 98.71% | 54.98% | 41.56% |
| 64 MiB | 100.00% | 89.28% | 90.41% | 89.26% | 58.69% | 38.84% |
| 256 MiB | 100.00% | 87.23% | 82.59% | 81.67% | 56.14% | 37.13% |

## Mean throughput (MiB/s)

| Size | V0 | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---|---|---|---|---|---|---|
| 1 MiB | 126.803 | 114.046 | 218.806 | 357.401 | 409.516 | 478.257 |
| 4 MiB | 117.811 | 111.047 | 226.709 | 383.843 | 381.758 | 645.875 |
| 16 MiB | 117.868 | 119.204 | 237.859 | 463.552 | 522.226 | 782.625 |
| 64 MiB | 129.479 | 115.715 | 234.312 | 462.366 | 607.882 | 805.381 |
| 256 MiB | 129.961 | 113.616 | 214.697 | 424.558 | 583.920 | 776.414 |

## OpenMP one-thread overhead

| Size | Overhead vs V0 |
|---|---|
| 1 MiB | 11.434% |
| 4 MiB | 6.150% |
| 16 MiB | -1.512% |
| 64 MiB | 12.002% |
| 256 MiB | 14.645% |

## Best observed configuration by size

| Size | Min-runtime config | Mean ms | Max-throughput config | Mean MiB/s | Max-speedup config | Speedup |
|---|---|---|---|---|---|---|
| 1 MiB | openmp / 16 threads | 2.125 | openmp / 16 threads | 478.257 | openmp / 16 threads | 3.715 |
| 4 MiB | openmp / 16 threads | 6.449 | openmp / 16 threads | 645.875 | openmp / 16 threads | 5.266 |
| 16 MiB | openmp / 16 threads | 20.496 | openmp / 16 threads | 782.625 | openmp / 16 threads | 6.650 |
| 64 MiB | openmp / 16 threads | 79.533 | openmp / 16 threads | 805.381 | openmp / 16 threads | 6.215 |
| 256 MiB | openmp / 16 threads | 331.550 | openmp / 16 threads | 776.414 | openmp / 16 threads | 5.941 |

## Measurement variability extremes

- Lowest CV: openmp, 64 MiB,
  8 thread(s): 0.209519%.
- Highest CV: openmp, 1 MiB,
  4 thread(s): 33.782482%.
