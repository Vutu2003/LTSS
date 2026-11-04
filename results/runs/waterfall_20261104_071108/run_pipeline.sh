#!/usr/bin/env bash
set -euo pipefail

run_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "${run_dir}/../../.." && pwd)"
cd "${project_root}"
export PYTHONPATH="/tmp/ltss2-python-deps${PYTHONPATH:+:${PYTHONPATH}}"
export PATH="/tmp/ltss2-python-deps/bin:/tmp/ltss2-compiler/root/usr/bin:${PATH}"
export MPLCONFIGDIR=/tmp/ltss2-waterfall-matplotlib
mkdir -p "${MPLCONFIGDIR}"
exec > >(tee "${run_dir}/pipeline.log") 2>&1

cmake -S . -B build-waterfall -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_CXX_COMPILER=/tmp/ltss2-compiler/root/usr/bin/x86_64-linux-gnu-g++-15
cmake --build build-waterfall -j 8
ctest --test-dir build-waterfall --output-on-failure
./build-waterfall/aes_setup

# Verify the original JPEG container through the generic binary-file CLIs.
./build-waterfall/aes_encrypt_seq data/input/waterfall.jpg data/encrypted/waterfall_seq.bin
./build-waterfall/aes_encrypt_omp data/input/waterfall.jpg data/encrypted/waterfall_omp.bin 8
cmp data/encrypted/waterfall_seq.bin data/encrypted/waterfall_omp.bin
./build-waterfall/aes_encrypt_seq data/encrypted/waterfall_seq.bin data/decrypted/waterfall_seq.jpg
./build-waterfall/aes_encrypt_omp data/encrypted/waterfall_omp.bin data/decrypted/waterfall_omp.jpg 8
cmp data/input/waterfall.jpg data/decrypted/waterfall_seq.jpg
cmp data/input/waterfall.jpg data/decrypted/waterfall_omp.jpg
printf 'JPEG container round-trip: PASS (sequential and OpenMP)\n'

# Decode JPEG once to PNG RGB; provenance and pixel equivalence are recorded
# in input_provenance.json. The C++ image module reads this lossless PNG.
reference_cipher=""
verification="${run_dir}/thread_verification.txt"
: > "${verification}"
for requested in 1 2 4 8 16; do
    output="${run_dir}/threads_${requested}"
    ./build-waterfall/aes_rgb_image_demo data/input/waterfall_rgb.png "${output}" "${requested}" \
        > "${run_dir}/threads_${requested}.txt"
    grep -Fq 'Sequential vs OpenMP ciphertext: PASS' "${run_dir}/threads_${requested}.txt"
    grep -Fq 'RGB pixel byte comparison: PASS' "${run_dir}/threads_${requested}.txt"
    actual="$(awk -F': ' '/Actual encryption threads:/ {print $2}' "${run_dir}/threads_${requested}.txt")"
    if [[ -z "${reference_cipher}" ]]; then
        reference_cipher="${output}/encrypted_rgb.png"
    else
        cmp "${reference_cipher}" "${output}/encrypted_rgb.png"
    fi
    printf 'requested=%s actual=%s status=PASS\n' "${requested}" "${actual}" | tee -a "${verification}"
done
./build-waterfall/aes_rgb_image_demo data/input/waterfall_rgb.png results/demo 8 \
    > results/demo/final_demo_run.txt
cp "${verification}" results/demo/thread_verification.txt
cp "${run_dir}/input_provenance.json" results/demo/input_provenance.json
python3 scripts/demo/create_rgb_demo_artifacts.py \
    --demo-dir results/demo --metrics results/demo/rgb_demo_metrics.txt \
    --thread-verification results/demo/thread_verification.txt \
    --table-output results/tables/rgb_image_demo_summary.md

# The standard performance matrix uses synthetic data independently of the image.
stdbuf -oL ./build-waterfall/aes_benchmark --warmup 2 --runs 10 \
    --output "${run_dir}/aes_benchmark_raw.csv" \
    --metadata "${run_dir}/benchmark_metadata.json"
python3 scripts/benchmark/summarize_benchmark.py \
    --raw "${run_dir}/aes_benchmark_raw.csv" \
    --output "${run_dir}/aes_benchmark_summary.csv" \
    --validation-output "${run_dir}/dataset_validation.txt" --runs 10
cp "${run_dir}/aes_benchmark_raw.csv" benchmarks/raw/aes_benchmark_raw.csv
cp "${run_dir}/benchmark_metadata.json" benchmarks/raw/benchmark_metadata.json
cp "${run_dir}/aes_benchmark_summary.csv" benchmarks/summary/aes_benchmark_summary.csv
cp "${run_dir}/dataset_validation.txt" benchmarks/summary/dataset_validation.txt
bash scripts/plotting/run_analysis.sh
printf 'Waterfall pipeline: PASS\n'
