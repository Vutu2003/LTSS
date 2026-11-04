#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "${script_dir}/../.." && pwd)"
matplotlib_config="${TMPDIR:-/tmp}/ltss2-matplotlib"

mkdir -p "${matplotlib_config}"
export MPLCONFIGDIR="${matplotlib_config}"

cd "${project_root}"
python3 "${script_dir}/analyze_performance.py" \
    --raw benchmarks/raw/aes_benchmark_raw.csv \
    --summary benchmarks/summary/aes_benchmark_summary.csv \
    --validation benchmarks/summary/dataset_validation.txt \
    --figures-dir results/figures \
    --tables-dir results/tables
