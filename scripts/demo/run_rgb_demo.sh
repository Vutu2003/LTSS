#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "${script_dir}/../.." && pwd)"
input_path="${1:-data/input/test.png}"
output_directory="${2:-results/demo}"
final_threads="${3:-8}"

cd "${project_root}"
if [[ ! -f "${input_path}" ]]; then
    printf 'RGB demo input does not exist: %s\n' "${input_path}" >&2
    exit 1
fi

cmake -S . -B build -DCMAKE_BUILD_TYPE=Release >/dev/null
cmake --build build --target aes_rgb_image_demo -j >/dev/null

demo_tmp_dir="$(mktemp -d "${TMPDIR:-/tmp}/ltss2-rgb-demo.XXXXXX")"
cleanup() {
    if [[ -n "${demo_tmp_dir:-}" && "${demo_tmp_dir}" == *ltss2-rgb-demo.* ]]; then
        rm -rf -- "${demo_tmp_dir}"
    fi
}
trap cleanup EXIT

verification_file="${demo_tmp_dir}/thread_verification.txt"
reference_cipher=""
for requested in 1 2 4 8 16; do
    run_directory="${demo_tmp_dir}/threads_${requested}"
    run_log="${demo_tmp_dir}/threads_${requested}.txt"
    ./build/aes_rgb_image_demo \
        "${input_path}" "${run_directory}" "${requested}" >"${run_log}"
    grep -Fq 'Sequential vs OpenMP ciphertext: PASS' "${run_log}"
    grep -Fq 'RGB pixel byte comparison: PASS' "${run_log}"
    actual="$(awk -F': ' '/Actual encryption threads:/ {print $2}' "${run_log}")"
    if [[ -z "${reference_cipher}" ]]; then
        reference_cipher="${run_directory}/encrypted_rgb.png"
    else
        cmp -- "${reference_cipher}" "${run_directory}/encrypted_rgb.png"
    fi
    printf 'requested=%s actual=%s status=PASS\n' \
        "${requested}" "${actual}" >>"${verification_file}"
done

mkdir -p "${output_directory}"
./build/aes_rgb_image_demo \
    "${input_path}" "${output_directory}" "${final_threads}" \
    >"${output_directory}/final_demo_run.txt"
cp "${verification_file}" "${output_directory}/thread_verification.txt"

matplotlib_config="${TMPDIR:-/tmp}/ltss2-rgb-demo-matplotlib"
mkdir -p "${matplotlib_config}"
export MPLCONFIGDIR="${matplotlib_config}"
python3 "${script_dir}/create_rgb_demo_artifacts.py" \
    --demo-dir "${output_directory}" \
    --metrics "${output_directory}/rgb_demo_metrics.txt" \
    --thread-verification "${output_directory}/thread_verification.txt" \
    --table-output results/tables/rgb_image_demo_summary.md

printf 'RGB image demonstration: PASS\n'
printf 'Input: %s\n' "${input_path}"
printf 'Output: %s\n' "${output_directory}"
printf 'Threads verified: 1, 2, 4, 8, 16\n'
