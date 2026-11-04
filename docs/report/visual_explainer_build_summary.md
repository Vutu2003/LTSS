# Tổng hợp quá trình dựng tài liệu giải thích trực quan

## Đầu ra

| Hạng mục | Giá trị |
|---|---|
| DOCX | `Project_Visual_Explanation_AES_OpenMP.docx` |
| PDF | `Project_Visual_Explanation_AES_OpenMP.pdf` |
| Số trang | 10 |
| Số hình | 10 |
| Số bảng nội dung | 9 |
| Khổ giấy | A4, hướng dọc |
| Ngôn ngữ chính | Tiếng Việt |

## Đoạn mã nguồn được sử dụng

- Vòng lặp AES-CTR tuần tự và `make_counter()`:
  `src/crypto/aes_ctr.cpp`.
- Vùng song song `default(none)`, `num_threads(thread_count)` và
  `#pragma omp for schedule(static)`: `src/crypto/aes_ctr_openmp.cpp`.
- Thông số block/key/round và `encrypt_block()`:
  `include/aes/aes128.hpp`, `src/aes/aes128.cpp`.
- Pipeline ảnh, phép so sánh RGB, MSE và PSNR:
  `apps/rgb_image_demo.cpp`.

Các đoạn mã trong tài liệu được rút gọn để minh họa nhưng giữ nguyên tên biến,
thứ tự thao tác và OpenMP directive của hiện thực thật.

## Hiện vật dự án được sử dụng

- `data/input/test.png`.
- `benchmarks/summary/aes_benchmark_summary.csv`.
- `benchmarks/raw/benchmark_metadata.json`.
- `results/figures/speedup_vs_threads.png`.
- `results/demo/original_rgb.png`.
- `results/demo/encrypted_rgb.png`.
- `results/demo/recovered_rgb.png`.
- `results/demo/rgb_demo_comparison.png`.
- `results/demo/rgb_demo_summary.md`.
- `results/demo/thread_verification.txt`.
- `docs/design/aes_ctr_sequential.md`.
- `docs/design/aes_ctr_openmp.md`.
- `docs/design/parallelization_analysis.md`.
- `docs/design/rgb_image_demo.md`.
- `docs/experiments/benchmark_methodology.md`.
- `docs/experiments/performance_analysis.md`.

## Hình dựng riêng

Sáu sơ đồ trong `docs/report/visual_assets/` được tạo bởi
`scripts/report/create_visual_explainer_diagrams.py`; năm sơ đồ được nhúng vào
tài liệu, còn `shared_private_memory.png` là hiện vật hỗ trợ. Tài liệu còn tái sử
dụng ba sơ đồ trong `docs/report/assets/`, ảnh so sánh RGB của dự án và biểu đồ
speedup chính thức.

Không sử dụng hình bên ngoài hoặc hình tải từ Internet.

## Nguồn tiêu chuẩn

- NIST FIPS 197-upd1 — Advanced Encryption Standard.
- NIST SP 800-38A — Recommendation for Block Cipher Modes of Operation.
- OpenMP Application Programming Interface 4.5.

## Kiểm tra đầu ra

| Kiểm tra | Kết quả |
|---|---|
| PDF nằm trong giới hạn 8–12 trang | PASS — 10 trang |
| DOCX là gói ZIP hợp lệ | PASS |
| PDF A4, đọc được và không mã hóa | PASS |
| Mỗi trang có nội dung, không có trang trắng | PASS |
| Hình và bảng không bị cắt | PASS |
| Code và sơ đồ đọc được | PASS |
| Ảnh gốc, ciphertext và ảnh khôi phục hiển thị | PASS |
| Ký tự tiếng Việt | PASS |
| Các số liệu benchmark khớp summary CSV | PASS |
| Các số liệu demo RGB khớp hiện vật dự án | PASS |

DOCX khai báo Times New Roman theo yêu cầu. Môi trường xuất PDF không cài phông
này nên LibreOffice dùng Liberation Serif tương thích số đo khi kết xuất PDF.

## Cách dựng lại

```bash
python3 scripts/report/create_visual_explainer_diagrams.py
/usr/bin/python3 scripts/report/generate_visual_explainer.py
```

## Hardware correction — 2026-10-05

The CPU caption in Figure 10 was corrected to Intel Core i5-13400F. Both DOCX and PDF were rebuilt (10 pages), retaining all existing numerical results and figures. Neither output contains the previous incorrect CPU label. Original versions are backed up with the final-report revision.
