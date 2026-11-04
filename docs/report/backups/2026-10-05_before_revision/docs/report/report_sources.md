# Nguồn sử dụng cho báo cáo cuối kỳ

Tệp này ghi lại nguồn dữ liệu, mã nguồn, hình và tài liệu tham khảo đã được dùng
để xây dựng `Final_Report_AES_OpenMP.docx` và `Final_Report_AES_OpenMP.pdf`.
Báo cáo không sử dụng hình tải từ Internet.

## 1. Nguồn nội bộ theo chương

| Phần báo cáo | Nguồn chính trong kho dự án |
|---|---|
| Chương 1 — Giới thiệu | `README.md`, các báo cáo Milestone 1–6 trong `results/reports/` |
| Chương 2 — Cơ sở lý thuyết | `docs/design/aes_ctr_sequential.md`, `include/aes/aes128.hpp`, `src/aes/aes128.cpp`, `include/crypto/aes_ctr.hpp`, `src/crypto/aes_ctr.cpp` |
| Chương 3 — Thiết kế hệ thống và thuật toán | mã nguồn trong `src/`, `include/`, `apps/`; cấu hình `CMakeLists.txt` |
| Chương 4 — Song song hóa bằng OpenMP | `docs/design/parallelization_analysis.md`, `src/crypto/aes_ctr_openmp.cpp`, `include/crypto/aes_ctr_openmp.hpp` |
| Chương 5 — Hiện thực và phương pháp thực nghiệm | `benchmarks/`, `tests/`, `docs/experiments/benchmark_methodology.md`, `docs/experiments/performance_analysis.md` |
| Chương 6 — Kết quả và phân tích hiệu năng | `benchmarks/raw/aes_benchmark_raw.csv`, `benchmarks/summary/aes_benchmark_summary.csv`, `results/tables/`, `results/figures/` |
| Chương 7 — Trình diễn ảnh RGB | `data/input/test.png`, `apps/rgb_image_demo.cpp`, `docs/design/rgb_image_demo.md`, `results/demo/` |
| Chương 8 — Kết luận | tổng hợp kết quả, giới hạn và hướng phát triển từ Chương 1–7 |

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
7. `docs/report/assets/rgb_demo_comparison_report.png`.

### Hình kết quả có sẵn của dự án

- Chín biểu đồ trong `results/figures/` được sinh từ dữ liệu benchmark của dự án.
- `results/demo/rgb_histograms.png` được sinh từ các bộ đệm RGB của demo.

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
4. Intel, *Intel Core i7-1360P Processor Specifications*:
   <https://www.intel.com/content/www/us/en/products/sku/232155/intel-core-i71360p-processor-18m-cache-up-to-5-00-ghz/specifications.html>.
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

