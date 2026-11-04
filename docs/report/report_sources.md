# Nguồn của FINAL_REPORT — refactor 06/10/2026

Nội dung: `docs/report/final_report_content.md`. Đầu ra: `FINAL_REPORT.docx`,
`FINAL_REPORT.pdf`. Chỉ biên tập báo cáo; không chạy lại benchmark hoặc demo.

| Chương | Nguồn được đối chiếu trực tiếp |
|---|---|
| 1 — Giới thiệu | Phạm vi project, `CMakeLists.txt`, baseline và OpenMP transform |
| 2 — Thuật toán và parallelism | `src/aes/aes128.cpp`, `src/crypto/aes_ctr.cpp`, `src/crypto/aes_ctr_openmp.cpp`, NIST [1–2] |
| 3 — OpenMP và correctness | `src/crypto/aes_ctr_openmp.cpp`, `include/aes/aes128.hpp`, `tests/`, hồ sơ kiểm thử hiện có, OpenMP [3], Intel [4–5] |
| 4 — Hiệu năng | `apps/benchmark.cpp`, raw/summary CSV, hồ sơ build, `hardware_verification.txt`, biểu đồ và `results/tables/`, Intel [6] |
| 5 — RGB và kết luận | `apps/rgb_image_demo.cpp`, `data/input/test.png`, `results/demo/`, kết quả Chương 3–4 |

## Dữ liệu và hình

300 measured samples, 30 configurations; V0 dedicated sequential và V1 tại
1/2/4/8/16 thread; năm size 1/4/16/64/256 MiB; 2 warm-up và 10 measured runs.
Bảng 4.2 lấy minimum mean runtime trong các cấu hình OpenMP cho từng size,
không lấy minimum của raw samples. Throughput là mean của throughput từng run.

- Raw CSV SHA-256: `915bbc26303860db0e5ae70dbd594eb53100ec8d33b7e0679dbdff53dd5eef19`.
- Summary CSV SHA-256: `62dbb1d34680fc549c6bbf8a2c5338cd6fb1126f41c918918e38c42088d0b2ed`.
- Hình 2.1: `docs/report/assets/openmp_block_distribution.png` (mô hình minh họa, không phải profiling).
- Hình 4.1–4.4: `results/figures/{runtime,speedup,efficiency,throughput}_vs_threads.png`.
- Hình 5.1: `results/demo/rgb_demo_comparison.png`, dùng trực tiếp composite hiện có.

Tất cả hình có sẵn được bảo toàn; các hình loại khỏi report vẫn nằm trong project.
Manifest `backups/2026-10-06_before_refactor/protected_artifacts.json` bảo vệ
81 tệp mã nguồn, kiểm thử, dữ liệu, ảnh, artifact và script explainer bằng SHA-256.

## Tài liệu tham khảo trong report

1. NIST FIPS 197-upd1: https://doi.org/10.6028/NIST.FIPS.197-upd1
2. NIST SP 800-38A: https://doi.org/10.6028/NIST.SP.800-38A
3. OpenMP API 4.5: https://www.openmp.org/wp-content/uploads/openmp-4.5.pdf
4. Intel Worksharing Using OpenMP: https://www.intel.com/content/www/us/en/docs/dpcpp-cpp-compiler/developer-guide-reference/2025-0/worksharing-using-openmp.html
5. Intel OpenMP Imbalance and Scheduling Overhead: https://www.intel.com/content/www/us/en/docs/vtune-profiler/cookbook/2024-1/openmp-imbalance-and-scheduling-overhead.html
6. Intel i5-13400F specification: https://www.intel.com/content/www/us/en/products/sku/230501/intel-core-i513400f-processor-20m-cache-up-to-4-60-ghz/specifications.html

Nguồn [3] quy định static không chunk chia iteration thành các chunk xấp xỉ bằng
nhau, tối đa một chunk/thread; kích thước chính xác phụ thuộc implementation.
[4–5] chỉ hỗ trợ cách diễn giải load balance và runtime overhead. Project không
có VTune, affinity hay P/E-core isolation measurements; không gán số liệu profiling
của tài liệu Intel cho kết quả project.

## Hardware correction and provenance (2026-10-05)

Final report hardware description corrected to Intel Core i5-13400F based on
user-confirmed experimental machine. Local `lscpu` and `/proc/cpuinfo` independently
report the same model, one socket, 10 physical cores and 16 online logical CPUs.
`lscpu -e=CPU,SOCKET,CORE,MAXMHZ` shows six cores with two logical CPUs each and
four with one, consistent with Intel's 6 P-core/4 E-core specification. Local cache
reports are L1d 416 KiB, L1i 448 KiB, L2 9.5 MiB and L3 20 MiB; advertised local
limits are 800–4600 MHz, with 3300 MHz maxima on the four single-thread cores.
These frequency limits are not frequencies measured during benchmark samples.
Full command output is saved in `docs/report/hardware_verification.txt`.

Intel's specification was checked on 2026-10-05:
<https://www.intel.com/content/www/us/en/products/sku/230501/intel-core-i513400f-processor-20m-cache-up-to-4-60-ghz/specifications.html>.

The original `benchmarks/raw/benchmark_metadata.json` contains the previous
incorrect CPU label. It is intentionally retained byte-for-byte as a historical
artifact; the corrected model is in the report and this provenance record.
No CPU-label edit was made to raw experimental metadata, CSV values, figure data
or demo results. Do not use the old metadata model label for new report builds.
No benchmark was rerun.

Compiler/CMake/OpenMP versions and Release flags refer to the original experiment,
verified against both saved build records and benchmark metadata. The present
inspection host identifies as Ubuntu 26.04.1 LTS but has no callable `g++` or
`cmake`; that current OS release is not substituted for the historical experiment's
unversioned Ubuntu Linux description.

