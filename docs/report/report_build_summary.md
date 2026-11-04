# Cập nhật FINAL_REPORT theo dữ liệu waterfall — 04/11/2026

Đã xuất lại `FINAL_REPORT.docx` và `FINAL_REPORT.pdf` từ nguồn `docs/report/final_report_content.md`. Bản cuối giữ 25 trang A4, 5 chương, 6 hình, 4 bảng và 6 tài liệu tham khảo; mục lục tự động có 27 mục đúng trang.

Các phần thay đổi: kết quả và đánh giá Chương 4; dữ liệu ảnh, hình so sánh, kiểm chứng recovery và kết luận Chương 5; thông tin nguồn ảnh và môi trường đo ở các đoạn liên quan. Dùng 300 mẫu/30 cấu hình đã hoàn tất ngày 04/11/2026, GNU 15.2.0 và CMake 4.4.4. Không chạy lại benchmark trong lần biên tập này.

Kết quả cập nhật: OMP16 có mean runtime thấp nhất ở cả năm size; speedup cao nhất 6,650× ở 16 MiB/16 thread; mean throughput cao nhất 805,381 MiB/s ở 64 MiB/16 thread. Phân tích giữ cả sai khác OMP1/V0 âm nhẹ tại 16 MiB, tỷ số speedup hơi vượt tuyến tính tại OMP2/16 MiB và các cấu hình CV cao; không quy kết nguyên nhân phần cứng khi thiếu profiling.

Ảnh `data/input/waterfall.jpg`: 1600 × 900, 1.440.000 pixel, 4.320.000 byte RGB, 270.000 khối CTR. Mô tả rõ bước JPEG → PNG RGB trung gian; hash decoded RGB mới; 0 byte/pixel sai, MSE 0. Tách biệt benchmark input tổng hợp với demo ảnh và kiểm chứng khôi phục tệp JPEG. Hình so sánh trong báo cáo dùng ảnh thật ở độ phân giải gốc, chỉ thêm nhãn dễ đọc; pixel ba panel được đối chiếu với artifact gốc.

Giữ nguyên Chương 2, mục 3.1–3.3, mục tiêu/phạm vi, hướng phát triển và tài liệu tham khảo; cấu trúc tiêu đề và mã minh họa không đổi. Định dạng giữ Times New Roman 13 pt, heading 16/14/13 pt, lề trái 3,5 cm, phải 2 cm, A4; header trống, footer chỉ số trang. PDF nhúng Times New Roman regular/bold/italic như bản gốc. Font được nạp tạm qua `FONTCONFIG_FILE=/tmp/ltss-waterfall-fonts/fontconfig.conf` khi dựng.

Kiểm tra đạt: 15 ô bảng benchmark, 13 metrics thảo luận và các giá trị headline khớp dữ liệu; 300 mẫu raw/30 cấu hình được kiểm chứng lại các thống kê (sai số tối đa 5e-10); không còn ảnh test.png, kích thước, hash, phiên bản compiler hoặc headline của dữ liệu cũ trong nguồn/DOCX/PDF. 66 artifact của source code, input, benchmark, demo và figures/tables giữ nguyên. Kiểm tra khôi phục decoded RGB và JPEG nguyên tệp đều đạt.

Đã xem toàn bộ 25 trang dưới dạng overview và kiểm tra chi tiết các trang bảng/kết quả, hình waterfall, recovery và kết luận; không trang trắng, tràn ngang, bảng/hình bị cắt hoặc caption rời hình. Hình waterfall có nhãn rõ, mục 5.2 bắt đầu trọn vẹn ở trang 23.

Bản trước cập nhật và diff nguồn: `docs/report/backups/2026-11-04_before_waterfall_update_071945/`. Trình dựng: `scripts/report/generate_final_report.py`; trình kiểm chứng: `scripts/report/validate_final_report.py`; kết quả: `docs/report/report_validation.json`.
