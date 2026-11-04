# Nguồn sử dụng cho báo cáo cuối kỳ

Tệp này ghi lại nguồn dữ liệu, mã nguồn, hình và tài liệu tham khảo đã được dùng
để xây dựng `Final_Report_AES_OpenMP.docx` và `Final_Report_AES_OpenMP.pdf`.
Báo cáo không sử dụng hình tải từ Internet.

## 1. Nguồn nội bộ theo chương

| Phần báo cáo | Nguồn chính trong kho dự án |
|---|---|
| Chương 1 — Giới thiệu và tổng quan | `README.md`, `CMakeLists.txt`, kiến trúc trong `src/`, `include/`, `apps/` |
| Chương 2 — AES-CTR và thiết kế thuật toán | `docs/design/aes_ctr_sequential.md`, `include/aes/aes128.hpp`, `src/aes/aes128.cpp`, `src/crypto/aes_ctr.cpp`, `src/image/rgb_image.cpp` |
| Chương 3 — OpenMP và hiện thực | `docs/design/parallelization_analysis.md`, `docs/design/aes_ctr_openmp.md`, `src/crypto/aes_ctr_openmp.cpp`, `tests/`, các hồ sơ kiểm thử milestone |
| Chương 4 — Phương pháp và phân tích hiệu năng | `docs/experiments/benchmark_methodology.md`, `docs/experiments/performance_analysis.md`, CSV raw/summary, `build/CMakeCache.txt`, `build/CMakeFiles/3.28.3/CMakeCXXCompiler.cmake`, `results/tables/`, `results/figures/` |
| Chương 5 — Demo RGB, kết luận và hướng phát triển | `data/input/test.png`, `apps/rgb_image_demo.cpp`, `docs/design/rgb_image_demo.md`, `results/demo/`, tổng hợp kết quả Chương 3–4 |

## 2. Dữ liệu thực nghiệm được đối chiếu

- Dữ liệu thô: `benchmarks/raw/aes_benchmark_raw.csv`, gồm 300 mẫu thuộc 30
  cấu hình. SHA-256:
  `915bbc26303860db0e5ae70dbd594eb53100ec8d33b7e0679dbdff53dd5eef19`.
- Bảng tổng hợp: `benchmarks/summary/aes_benchmark_summary.csv`. SHA-256:
  `62dbb1d34680fc549c6bbf8a2c5338cd6fb1126f41c918918e38c42088d0b2ed`.
- Tổng hợp SHA-256 của chín biểu đồ hiệu năng theo thứ tự tên tệp:
  `71823a8e3ac005de80fc15e602274bf26cb51fc5da642c7b666988fbbd7de2ed`.
- Ảnh đầu vào: `data/input/test.png`, kích thước 1086 × 1448, RGB 8 bit.
- Kết quả demo và số liệu xác minh: `results/demo/rgb_demo_summary.md`,
  `results/demo/thread_verification.txt`, `results/demo/rgb_demo_metrics.txt`.

## 3. Hình trong báo cáo

### Hình dựng riêng cho báo cáo

Các hình sau được tạo từ kiến trúc và dữ liệu của chính dự án bằng
`scripts/report/create_report_diagrams.py`:

1. `docs/report/assets/aes_round_structure.png`;
2. `docs/report/assets/ctr_parallel_workflow.png`;
3. `docs/report/assets/system_architecture.png`;
4. `docs/report/assets/rgb_aes_mapping.png`;
5. `docs/report/assets/openmp_block_distribution.png`;
6. `docs/report/assets/benchmark_pipeline.png`;
Bản thu nhỏ `docs/report/assets/rgb_demo_comparison_report.png` được bảo toàn nhưng không nhúng vào báo cáo sửa đổi; báo cáo dùng trực tiếp `results/demo/rgb_demo_comparison.png`.

### Hình kết quả có sẵn của dự án

- Chín biểu đồ trong `results/figures/` được sinh từ dữ liệu benchmark của dự án.
- `results/demo/rgb_demo_comparison.png` và `results/demo/rgb_histograms.png` được sinh từ các bộ đệm RGB của demo.

Tổng cộng báo cáo dùng 17 hình; tất cả đều là sản phẩm của dự án, không có hình
bên ngoài cần giấy phép hoặc ghi công tác giả khác.

## 4. Tài liệu tham khảo bên ngoài

1. National Institute of Standards and Technology, *Advanced Encryption
   Standard (AES)*, FIPS PUB 197-upd1, 2023. DOI:
   <https://doi.org/10.6028/NIST.FIPS.197-upd1>.
2. M. Dworkin, *Recommendation for Block Cipher Modes of Operation: Methods
   and Techniques*, NIST SP 800-38A, 2001. DOI:
   <https://doi.org/10.6028/NIST.SP.800-38A>.
3. OpenMP Architecture Review Board, *OpenMP Application Programming
   Interface, Version 4.5*, 2015:
   <https://www.openmp.org/wp-content/uploads/openmp-4.5.pdf>.
4. Intel, *Intel Core i5-13400F Processor Specifications*:
   <https://www.intel.com/content/www/us/en/products/sku/230501/intel-core-i513400f-processor-20m-cache-up-to-4-60-ghz/specifications.html>.
5. G. M. Amdahl, “Validity of the Single Processor Approach to Achieving Large
   Scale Computing Capabilities,” 1967. DOI:
   <https://doi.org/10.1145/1465482.1465560>.
6. Free Software Foundation, *GNU Offloading and Multi Processing — GCC 13.3.0
   Documentation*, 2024:
   <https://gcc.gnu.org/onlinedocs/gcc-13.3.0/libgomp.pdf>.

## 5. Tệp tạo báo cáo

- Nội dung gốc: `docs/report/final_report_content.md`.
- Trình dựng DOCX/PDF: `scripts/report/generate_final_report.py`.
- Trình dựng sơ đồ: `scripts/report/create_report_diagrams.py`.


## 6. Hardware correction and provenance (2026-10-05)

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

## 7. Revision artifacts and backup

- Original DOCX/PDF, source and edited supporting documents:
  `docs/report/backups/2026-10-05_before_revision/`.
- Pre-edit SHA-256 manifest for 46 protected experimental/image artifacts:
  `docs/report/backups/2026-10-05_before_revision/artifact_sha256_before.json`.
- Detailed editorial change report: `docs/report/report_revision_summary.md`.
- Validation results: `docs/report/report_validation.json`.
- The auxiliary visual explainer's CPU caption is corrected too; its existing
  narrative and numerical results are retained.
