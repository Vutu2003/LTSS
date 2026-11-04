# Tổng hợp quá trình dựng báo cáo sửa đổi

Báo cáo đã được biên tập từ 8 chương / 44 trang thành 5 chương / 39 trang.
CPU thống nhất là Intel Core i5-13400F; bảng topology cục bộ xác nhận
10 lõi vật lý và 16 bộ xử lý logic. Giá trị benchmark, CSV và metadata gốc được
bảo toàn. Chi tiết thay đổi nằm trong report_revision_summary.md.

## Đầu ra

| Hạng mục | Kết quả |
|---|---|
| DOCX | Final_Report_AES_OpenMP.docx |
| PDF | Final_Report_AES_OpenMP.pdf |
| Tổng trang | 39 |
| Chương chính | 5; mỗi chương 4 mục |
| Hình | 17 (đủ 9 biểu đồ hiệu năng) |
| Bảng | 16 (14 bảng theo chương, 2 bảng đầu báo cáo) |
| Tài liệu tham khảo | 6 |

## Định dạng

A4, lề trái 3,5 cm; phải 2,0 cm; trên/dưới 2,2 cm. Nội dung khai báo Times
New Roman 13 pt, căn đều, giãn dòng 1,3; Heading 1 16 pt đậm, Heading 2
14 pt đậm, Heading 3 13 pt đậm. Máy dựng thiếu Times New Roman nên PDF vẫn
sử dụng Liberation Serif thay thế như bản gốc. TOC tự động có mục 11 pt;
danh mục hình/bảng lấy số trang thực từ hai lượt dựng và được kiểm tra khi xuất.

Các bảng ngắn được giữ nguyên trong trang để tránh chia đôi hàng. Đã xử lý
trang trắng sau TOC và bảo toàn xuống dòng của đoạn mã OpenMP. Trang bìa giữ
các placeholder trường, khoa, học viên, mã học viên, lớp, giảng viên và địa điểm.
Số trang Ả Rập hiển thị từ trang 2; bìa không có header/footer.

## Kiểm tra

| Kiểm tra | Kết quả |
|---|---|
| DOCX/PDF cùng nguồn và phiên bản | PASS |
| TOC tự động và trang của 26 mục | PASS |
| Trang của 17 hình / 14 bảng trong danh mục | PASS |
| Tham chiếu hình/bảng bị hỏng | 0 |
| Chuỗi i7/1360P trong nguồn, DOCX, PDF | 0 / 0 / 0 |
| Bảng DOCX khớp nguồn Markdown | PASS |
| 143 ô benchmark khớp CSV summary | PASS |
| 13 bảng nội dung giữ nguyên giá trị | PASS |
| 300 mẫu / 30 cấu hình được đối chiếu | PASS |
| Thay đổi 46 artifact được bảo vệ bằng SHA-256 | 0 |
| Khôi phục decoded RGB | PASS; byte/pixel sai 0; MSE 0; PSNR infinity |
| DOCX ZIP hợp lệ | PASS |
| Trang trắng | 0 |
| Chữ tràn lề ngang | 0 |
| Kiểm tra trực quan toàn bộ 39 trang | PASS |

Đã kết xuất và xem lần lượt mọi trang của PDF, gồm bìa, TOC, các danh mục,
mở đầu năm chương, tất cả bảng/biểu đồ, demo RGB và tài liệu tham khảo.
Không thấy hình/bảng bị cắt, chú thích rời hình hoặc tiêu đề đơn độc cuối trang.
Các biểu đồ được giữ ở tỷ lệ hiển thị của bản gốc và có diễn giải gần hình.

## Bảo toàn và truy xuất nguồn

Bản gốc được lưu ở docs/report/backups/2026-10-05_before_revision/.
Metadata thô cố ý giữ nhãn CPU cũ; ghi chú sửa nhãn nằm trong report_sources.md,
ngoài báo cáo học thuật. Không chạy lại benchmark hoặc thay số liệu thực nghiệm.
report_validation.json ghi kết quả xác minh tự động; hardware_verification.txt
lưu lscpu, bảng topology, /proc/cpuinfo và /etc/os-release của lần kiểm tra.

## Dựng và xác minh

```bash
/usr/bin/python3 scripts/report/generate_final_report.py
python3 scripts/report/validate_final_report.py
```

Các sơ đồ và biểu đồ hiện có được dùng trực tiếp; không cần sinh lại.
Trình dựng xuất vào tệp tạm và chỉ thay cặp đầu ra sau khi hai lượt dựng có
cùng số trang chú thích. Công cụ kiểm tra chỉ đọc dữ liệu, không gọi benchmark.
