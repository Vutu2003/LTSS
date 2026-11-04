# Kết quả chạy lại với waterfall.jpg

Hoàn tất: 2026-11-04T07:17:25.597647+07:00. Trạng thái: **PASS**.

- Ảnh gốc: `data/input/waterfall.jpg`, 1600 × 900, 1.440.000 pixel.
- PNG RGB trung gian: `data/input/waterfall_rgb.png`; giữ nguyên mọi byte RGB đã giải mã từ JPEG.
- Dữ liệu RGB: 4.320.000 byte, 270.000 khối AES.
- Build Release C++17 bằng GNU 15.2.0; thư mục `build-waterfall/`.
- Kiểm thử: 3/3 PASS (AES, OpenMP, ảnh RGB).
- Mã hóa/giải mã tệp JPEG: bản tuần tự và OpenMP khôi phục tệp gốc giống từng byte.
- Demo RGB: cả 1/2/4/8/16 luồng đều đạt; ciphertext giống nhau; 0 byte/pixel sai, MSE = 0.
- Demo cuối, 8 luồng: tuần tự 36.468 ms; mã hóa OpenMP 10.156 ms; giải mã OpenMP 9.460 ms. Đây là phép đo demo đơn lẻ.
- Benchmark chuẩn: 300 mẫu, 30 cấu hình, 2 warm-up và 10 lần đo/cấu hình; input tổng hợp 1/4/16/64/256 MiB độc lập với ảnh waterfall.
- Summary và phân tích được kiểm chứng; đã tạo lại 9 biểu đồ trong `results/figures/`.

## Tệp kết quả

- `results/demo/rgb_demo_comparison.png`: ảnh gốc / mã hóa / khôi phục.
- `results/demo/recovered_rgb.png`: ảnh RGB khôi phục.
- `results/demo/rgb_demo_summary.md`: chỉ số demo và SHA-256 RGB.
- `data/decrypted/waterfall_seq.jpg`, `data/decrypted/waterfall_omp.jpg`: JPEG khôi phục.
- `benchmarks/raw/aes_benchmark_raw.csv`: 300 mẫu mới.
- `benchmarks/summary/aes_benchmark_summary.csv`: thống kê 30 cấu hình.
- `results/tables/performance_summary.md`: phân tích hiệu năng mới.
- `results/runs/waterfall_20261104_071108/verification.json`: kiểm chứng độc lập và hash đầu ra.
- `results/runs/waterfall_20261104_071108/previous_outputs.tar.gz`: bản sao lưu kết quả trước khi chạy.

## Môi trường và phạm vi

Các công cụ còn thiếu được tải vào `/tmp/ltss2-python-deps` và `/tmp/ltss2-compiler`, không cài hệ thống. Script `results/runs/waterfall_20261104_071108/run_pipeline.sh` ghi lại các bước chạy và cần những công cụ này còn tồn tại.

Lượt chạy trong sandbox bị dừng ở 256 MiB (exit 143), nhưng tiến trình con còn ghi tiếp, làm CSV của lần thử lại bị ghi chồng. Bộ dữ liệu cuối cùng được đo lại đầy đủ ngoài sandbox vào tệp riêng, kiểm chứng đủ 300 mẫu rồi mới sao chép vào `benchmarks/`. `pipeline.log` giữ log lần đầu; `benchmark_final.log`, metadata benchmark và `verification.json` xác nhận lần hoàn tất.

Sau lần chạy project, `FINAL_REPORT.docx` và `FINAL_REPORT.pdf` đã được cập nhật ngày 04/11/2026 theo bộ dữ liệu mới: kết quả benchmark, đánh giá, kết luận và demo waterfall. Báo cáo giữ 25 trang; phần thuật toán và triển khai không liên quan được giữ nguyên. Xem `docs/report/report_build_summary.md` và `docs/report/report_validation.json` để đối chiếu.
