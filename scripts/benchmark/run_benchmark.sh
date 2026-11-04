#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "${script_dir}/../.." && pwd)"
build_dir="${project_root}/build"
raw_csv="${project_root}/benchmarks/raw/aes_benchmark_raw.csv"
metadata_json="${project_root}/benchmarks/raw/benchmark_metadata.json"
summary_csv="${project_root}/benchmarks/summary/aes_benchmark_summary.csv"
validation_txt="${project_root}/benchmarks/summary/dataset_validation.txt"
warmup_runs="${WARMUP_RUNS:-2}"
measured_runs="${MEASURED_RUNS:-10}"

cmake -S "${project_root}" -B "${build_dir}" -DCMAKE_BUILD_TYPE=Release
cmake --build "${build_dir}" -j
ctest --test-dir "${build_dir}" --output-on-failure

cd "${project_root}"
"${build_dir}/aes_benchmark" \
    --warmup "${warmup_runs}" \
    --runs "${measured_runs}" \
    --output "${raw_csv}" \
    --metadata "${metadata_json}"

python3 "${script_dir}/summarize_benchmark.py" \
    --raw "${raw_csv}" \
    --output "${summary_csv}" \
    --validation-output "${validation_txt}" \
    --runs "${measured_runs}"
