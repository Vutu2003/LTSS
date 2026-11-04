# Tổng hợp quá trình dựng báo cáo

## 1. Kết quả đầu ra

| Hạng mục | Kết quả |
|---|---:|
| Tệp DOCX | `Final_Report_AES_OpenMP.docx` |
| Tệp PDF | `Final_Report_AES_OpenMP.pdf` |
| Khổ giấy | A4 |
| Tổng số trang PDF | 44 |
| Số chương nội dung | 8 |
| Số hình | 17 |
| Số bảng | 17 |
| Số tài liệu tham khảo | 6 |
| Số từ trong nguồn nội dung Markdown | 8.913 |

Trong 17 bảng có 15 bảng đánh số theo chương và 2 bảng ở phần đầu báo cáo
(thông tin đề tài; ký hiệu và từ viết tắt).

## 2. Kiểm tra định dạng

| Tiêu chí | Trạng thái | Ghi chú |
|---|---|---|
| Khổ A4, hướng dọc | ĐẠT | PDF: 595,304 × 841,890 pt |
| Lề trang | ĐẠT | trái 3,5 cm; phải 2,0 cm; trên/dưới 2,2 cm |
| Phông nội dung | ĐẠT CÓ GHI CHÚ | DOCX khai báo Times New Roman 13 pt; máy dựng không cài Times New Roman nên PDF dùng Liberation Serif tương thích số đo |
| Căn đoạn và giãn dòng | ĐẠT | căn đều hai lề; giãn dòng 1,3 |
| Đánh số trang | ĐẠT | chữ số Ả Rập ở chân trang |
| Mục lục | ĐẠT | trường mục lục tự động của Writer/Word, đã cập nhật khi xuất |
| Danh mục hình và bảng | ĐẠT | số trang lấy từ lượt dựng đầu và kiểm tra lại ở lượt dựng cuối |
| Chú thích hình/bảng | ĐẠT | thống nhất theo chương, đặt sát đối tượng |
| Header/footer | ĐẠT | không có trên bìa; có từ phần nội dung trước báo cáo |
| Công thức và mã giả | ĐẠT | được trình bày tách biệt, không tràn lề |

## 3. Kiểm tra nội dung và tính toàn vẹn

| Kiểm tra | Kết quả |
|---|---|
| DOCX là gói ZIP hợp lệ | ĐẠT — không có lỗi tệp nén |
| PDF đọc được, không mã hóa | ĐẠT |
| PDF đúng giới hạn 40–45 trang | ĐẠT — 44 trang |
| Đủ tám chương theo cấu trúc khái niệm | ĐẠT |
| Hình/bảng bị thiếu hoặc tham chiếu hỏng | KHÔNG |
| Dữ liệu benchmark thô bị sửa | KHÔNG |
| Hash dữ liệu benchmark khớp hồ sơ phân tích | ĐẠT |
| Kết quả ảnh gốc và ảnh khôi phục khớp | ĐẠT |
| Nội dung TODO/TBD/INSERT còn sót | KHÔNG |
| Placeholder còn lại | CÓ — có chủ đích, xem mục 5 |

## 4. Kiểm tra trực quan

PDF đã được kết xuất thành ảnh và kiểm tra các trang đại diện cho bìa, mục lục,
danh mục hình/bảng, danh mục ký hiệu, trang mở đầu Chương 1, bảng/biểu đồ hiệu
năng, trang mở đầu Chương 7, Chương 8 và tài liệu tham khảo. Không phát hiện
hình bị méo, chữ vượt lề, bảng mất cột, chú thích tách khỏi hình hoặc trang trắng
ngoài ý muốn.

## 5. Placeholder cần người dùng điền

Các trường sau được giữ nguyên vì kho dự án không có nguồn xác thực:

- `[TÊN TRƯỜNG / CƠ SỞ ĐÀO TẠO]`;
- `[KHOA / VIỆN / BỘ MÔN]`;
- `[HỌ VÀ TÊN HỌC VIÊN]`;
- `[MÃ HỌC VIÊN]`;
- `[LỚP]`;
- `[GIẢNG VIÊN]`;
- `[ĐỊA ĐIỂM]`.

Sau khi điền các trường này trong DOCX, nên cập nhật lại mục lục và xuất PDF
một lần nữa để bảo đảm số trang không thay đổi.

## 6. Cách dựng lại

```bash
/usr/bin/python3 scripts/report/create_report_diagrams.py
/usr/bin/python3 scripts/report/generate_final_report.py
```

Trình dựng chạy hai lượt: lượt đầu xác định trang thật của từng chú thích; lượt
thứ hai chèn số trang vào danh mục hình/bảng rồi xuất DOCX và PDF chính thức.

