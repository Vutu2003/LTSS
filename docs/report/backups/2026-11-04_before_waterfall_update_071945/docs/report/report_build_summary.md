# Kết quả dựng FINAL_REPORT — 06/10/2026

Bản trước refactor: 39 trang, 5 chương, 17 hình, 16 bảng. Bản cuối: 25 trang,
5 chương, 6 hình, 4 bảng, 6 tài liệu tham khảo; đáp ứng giới hạn tuyệt đối 30 trang.

Đầu ra ở root: `FINAL_REPORT.docx`, `FINAL_REPORT.pdf`.
Bản 39 trang và các tệp biên tập trước lần này được lưu trong
`docs/report/backups/2026-10-06_before_refactor/`.

A4; lề trái 3,5 cm, phải 2 cm, trên/dưới 2,2 cm. Body Times New Roman 13 pt,
căn đều, giãn dòng 1,3; headings 16/14/13 pt đậm. Code monospace 10 pt và bảng
11,5 pt. Times New Roman thật được nạp từ thư mục font tạm khi render và nhúng
vào PDF; chỉ ký hiệu toán không có trong font dùng glyph fallback. Không header;
footer chỉ trường PAGE, bìa không footer. Front matter chỉ bìa và TOC tự động.
Placeholder thông tin trường/học viên/giảng viên được giữ từ bản gốc.

Kiểm tra đạt: 27 TOC entries đúng trang; 6 hình và 4 bảng đánh số/tham chiếu đúng;
caption bảng phía trên và hình phía dưới; DOCX ZIP hợp lệ và bảng khớp nguồn;
15 ô benchmark và 13 số liệu discussion khớp CSV; 300 raw samples/30 configurations
khớp 9 metrics summary (sai số tối đa 5e-10); không có CPU sai trong nguồn/DOCX/PDF;
81 protected artifacts không đổi; decoded RGB khôi phục chính xác, MSE 0,
PSNR infinity, hash bằng nhau. Không chạy lại benchmark/tests ứng dụng.

Đã xem toàn bộ 25 trang PDF cùng các trang bảng và speedup ở độ phân giải đầy đủ:
không trang trắng, tràn lề ngang, hình/bảng bị cắt hoặc caption rời hình. Chương 4
chiếm 9 trang (13–21), giữ runtime, speedup, efficiency, throughput, overhead,
variance và diễn giải sub-linear scaling với giới hạn bằng chứng rõ ràng.

Trình dựng: `scripts/report/generate_final_report.py`; trình kiểm tra chỉ đọc:
`scripts/report/validate_final_report.py`; kết quả: `docs/report/report_validation.json`.
Xuất tệp tạm hai lượt, kiểm tra caption và giới hạn trang trước khi công bố cặp cuối.
Để render đúng Times New Roman, font này cần có trong môi trường/fontconfig;
phiên xuất cuối dùng `FONTCONFIG_FILE=/tmp/ltss-final-fonts/fontconfig.conf`.
Không sửa/export explanation report.
