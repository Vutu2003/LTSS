# Parallel Image Encryption and Decryption using AES with OpenMP

## Objective

This graduate parallel-programming project studies thread-level OpenMP
parallelization of AES-based image encryption and decryption. It contains a
correct sequential baseline, a separate block-level OpenMP AES-CTR version, and
a reproducible framework for controlled performance measurement.

## Current implementation

The current implementation provides:

- a local, readable AES-128 block-encryption implementation;
- one-time AES-128 key expansion and 10 encryption rounds;
- deterministic sequential AES-CTR for arbitrary byte lengths;
- OpenMP AES-CTR using `schedule(static)`;
- explicit requested-thread control and actual team-size reporting;
- direct big-endian `Counter_0 + block_index` counter generation;
- generic binary file reading and writing;
- separate sequential and OpenMP file-encryption CLIs;
- NIST known-answer, edge-size, counter, round-trip, and parallel tests;
- byte-for-byte sequential/OpenMP verification;
- an in-memory benchmark with warm-up and repeated runs;
- raw CSV, environment metadata, and validated summary statistics;
- a fail-fast script that rebuilds, tests, benchmarks, and summarizes results;
- independently verified scalability and variability tables;
- nine publication-ready performance figures generated from the raw data;
- a lightweight PNG-to-RGB image module and end-to-end RGB demonstration; and
- exact sequential/OpenMP, pixel, MSE, and SHA-256 recovery validation.

AES processes 16-byte blocks with a 16-byte key. CTR encrypts each block by
encrypting its independently derived counter and XORing the resulting
keystream with the input. The final block uses only the required keystream
bytes, so no padding is added and output length always equals input length.

The Milestone 4 measurement dataset has been collected and validated. Milestone
5 independently verifies its statistics and analyzes runtime, speedup,
efficiency, throughput, OpenMP one-thread overhead, and measurement variability.
Milestone 6 additionally demonstrates the unchanged AES-CTR implementations on
a real decoded RGB image.

## Project layout

- `include/aes/`, `src/aes/`: AES-128 block cipher and expanded key.
- `include/crypto/`, `src/crypto/`: sequential/OpenMP CTR and counter generation.
- `include/utils/`, `src/utils/`: binary file input/output.
- `include/image/`, `src/image/`: lightweight PNG decoding/encoding and RGB data.
- `apps/`: setup checker, encryption/demo CLIs, and benchmark executable.
- `tests/`: sequential, OpenMP, and RGB-image correctness tests.
- `docs/design/`: algorithm and parallel design notes.
- `docs/experiments/`: reproducible experiment methodology.
- `benchmarks/raw/`: measured-run CSV and environment metadata.
- `benchmarks/summary/`: validated per-configuration statistics.
- `scripts/benchmark/`: benchmark orchestration and CSV summarization.
- `scripts/plotting/`: reproducible analysis and visualization scripts.
- `data/`: local input, encrypted, and decrypted files.
- `results/figures/`: generated performance figures.
- `results/demo/`: original, ciphertext-visualization, recovered, and comparison images.
- `results/tables/`: generated analysis tables and verification record.
- `results/reports/`: milestone engineering reports.
- `third_party/`: reserved for isolated dependencies; currently unused.

## Environment

- CPU: Intel Core i5-13400F (10 physical cores, 16 logical CPUs; locally verified)

- Ubuntu Linux
- C++17
- GCC/G++ 13.x
- CMake
- OpenMP 4.5

The sequential encryption library and executable do not link OpenMP. OpenMP is
linked only to parallel and benchmark targets plus the setup checker. No
architecture-specific, AES-NI, or SIMD compiler flags are enabled.

## Build and test

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
ctest --test-dir build --output-on-failure
```

CMake's standard Release configuration supplies `-O3 -DNDEBUG` with GCC.

## Encryption CLIs

Check the compiler and OpenMP environment:

```bash
./build/aes_setup
```

Encrypt a file with V0 sequential:

```bash
./build/aes_encrypt_seq data/input/example.bin data/encrypted/example.bin
```

Encrypt the same file with V1 OpenMP:

```bash
./build/aes_encrypt_omp \
  data/input/example.bin \
  data/encrypted/example_omp.bin \
  8
```

For identical input, key, and initial counter, both ciphertexts must be
byte-identical:

```bash
cmp data/encrypted/example.bin data/encrypted/example_omp.bin
```

Both CLIs report compute-only time and throughput. The OpenMP CLI additionally
reports requested and actual team size. File I/O is outside timing.

The CLIs intentionally use a fixed NIST example key and counter for deterministic
coursework verification. This is test/development-only key management and must
not be used to protect real data. Reusing a CTR key/counter pair is insecure.

## Benchmark framework

Regenerate the standard dataset from the repository root:

```bash
./scripts/benchmark/run_benchmark.sh
```

The script performs, in order:

1. Release configuration and build;
2. complete CTest regression;
3. the full in-memory benchmark matrix; and
4. raw-data validation and summary generation.

The default matrix uses data sizes `1, 4, 16, 64, 256 MiB`, OpenMP thread
counts `1, 2, 4, 8, 16`, two warm-ups, and ten measured runs per configuration.
It creates 300 raw samples across 30 configurations.

Generated outputs:

- `benchmarks/raw/aes_benchmark_raw.csv`: every measured run;
- `benchmarks/raw/benchmark_metadata.json`: platform, build, runtime, and
  methodology metadata;
- `benchmarks/summary/aes_benchmark_summary.csv`: descriptive statistics,
  speedup, and efficiency fields for later analysis; and
- `benchmarks/summary/dataset_validation.txt`: completeness and validity check.

Warm-up samples are not written to the raw CSV. Input generation, allocation,
key expansion, correctness comparison, checksum consumption, console output,
and file output are outside timing. OpenMP parallel-region overhead is inside
V1 timing. See `docs/experiments/benchmark_methodology.md` for the complete
methodology.

Run the executable or summarizer directly when needed:

```bash
./build/aes_benchmark \
  --warmup 2 \
  --runs 10 \
  --output benchmarks/raw/aes_benchmark_raw.csv \
  --metadata benchmarks/raw/benchmark_metadata.json

python3 scripts/benchmark/summarize_benchmark.py \
  --raw benchmarks/raw/aes_benchmark_raw.csv \
  --output benchmarks/summary/aes_benchmark_summary.csv \
  --validation-output benchmarks/summary/dataset_validation.txt \
  --runs 10
```

Raw samples are preserved without automatic outlier removal. Summary statistics
prepare the validated dataset for analysis.

## Performance analysis and visualization

Benchmark generation and analysis are intentionally separate workflows.

Regenerate benchmark measurements only when a new formal dataset is required:

```bash
./scripts/benchmark/run_benchmark.sh
```

Analyze the existing dataset without rerunning the benchmark:

```bash
./scripts/plotting/run_analysis.sh
```

The analysis command verifies the existing summary against all 300 raw samples,
checks that the raw CSV hash is unchanged, and writes:

- seven required runtime, speedup, efficiency, and throughput plots plus
  OpenMP-overhead and CV plots under `results/figures/`;
- scalability, variability, one-thread-overhead, and best-observed tables under
  `results/tables/`; and
- `results/tables/analysis_verification.txt` with reproducibility checks.

The detailed interpretation is in
`docs/experiments/performance_analysis.md`. V0 remains the formal speedup
baseline; OpenMP with one thread is analyzed separately. No raw sample is
smoothed or removed.

## RGB image demonstration

The demonstration uses `data/input/test.png`, decodes it to an interleaved
8-bit three-channel buffer, and encrypts those raw RGB bytes. It does not
encrypt the compressed PNG file structure.

Build and run one selected thread configuration directly:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
./build/aes_rgb_image_demo data/input/test.png results/demo 8
```

Run the complete 1/2/4/8/16-thread verification and create all presentation
artifacts with one command:

```bash
./scripts/demo/run_rgb_demo.sh data/input/test.png results/demo 8
```

The final artifacts include:

- `results/demo/original_rgb.png` — normalized decoded RGB source;
- `results/demo/encrypted_rgb.png` — AES ciphertext bytes interpreted directly
  as RGB values, not an encrypted PNG container;
- `results/demo/recovered_rgb.png` — reconstructed RGB after CTR decryption;
- `results/demo/rgb_demo_comparison.png` — labeled side-by-side presentation;
- `results/demo/rgb_histograms.png` — optional channel-distribution comparison;
- `results/demo/rgb_demo_summary.md`; and
- `results/tables/rgb_image_demo_summary.md`.

Correctness uses direct RGB-buffer comparison, pixel/channel mismatch counts,
MSE, and SHA-256 over decoded RGB bytes. Encoded PNG files are not required to
be byte-identical. See `docs/design/rgb_image_demo.md` for the mapping and
validation design.

Fixed key/counter values are for deterministic academic experiments only. A
real AES-CTR system must never reuse a key and counter/nonce sequence for
independent plaintexts.

## Web demo

A local page (Vietnamese UI) that compares the sequential and OpenMP versions
live on an uploaded image or video file, or on 1-256 MiB of generated data:

```bash
./web/run.sh              # then open http://127.0.0.1:8765
./web/run.sh --port 9000  # use another port
```

It needs only the C++ toolchain and Python 3. `apps/web_bench.cpp` times the
project's own AES-CTR functions, `web/server.py` relays the results, and
`web/static/` is the page. Live results show the median of the measured runs and
never modify the recorded benchmark dataset, which the page shows separately.

Side-by-side replay: the sequential version encrypts from top to bottom, while
each OpenMP thread encrypts its own band of the image.

![Replay of the sequential and 4-thread runs](docs/web_demo/replay.png)

Runtime and speedup for each thread count:

![Runtime and speedup charts](docs/web_demo/charts.png)

Correctness check: identical ciphertexts and exact recovery after decryption:

![Original, encrypted and decrypted image](docs/web_demo/correctness.png)

These screenshots show one live run on an Intel Core i5-1135G7 (4 cores, 8
threads) with the 4.1 MiB sample image. Results vary between runs and machines;
they are not part of the recorded benchmark dataset.

## Standards and test vectors

- [NIST FIPS 197: Advanced Encryption Standard](https://doi.org/10.6028/NIST.FIPS.197-upd1)
- [NIST SP 800-38A: Block Cipher Modes of Operation](https://doi.org/10.6028/NIST.SP.800-38A), Appendices F.1.1 and F.5.1

The AES and CTR implementations are project-owned code; no third-party crypto
implementation was imported.

## Current project status

**Milestone 6 — RGB Image Demonstration and End-to-End Validation**

V0 sequential remains the formal `T_seq` baseline. V1 OpenMP processes
independent AES-CTR blocks with `schedule(static)`. All summary metrics have
been independently verified, the raw data is unchanged, and the required
analysis tables and publication-ready figures are available. The measured
scaling is sub-linear; conclusions and limitations are documented without
claiming a universally optimal thread count. The real RGB demonstration also
passes sequential/OpenMP equivalence for 1, 2, 4, 8, and 16 threads and recovers
all original RGB bytes exactly.
