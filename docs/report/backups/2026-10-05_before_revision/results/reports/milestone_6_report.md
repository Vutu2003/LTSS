# Milestone 6 — RGB Image Demonstration and End-to-End Validation

## A. Ảnh đầu vào

Ảnh thật được lấy trực tiếp từ `data/input/` và decode trước khi mã hóa:

| Thuộc tính | Giá trị thực tế |
|---|---:|
| Tệp nguồn | `data/input/test.png` |
| Định dạng nguồn | PNG |
| PNG layout | RGB, 8 bit/channel, non-interlaced |
| Chiều rộng | 1086 pixels |
| Chiều cao | 1448 pixels |
| Số channel sau decode | 3 |
| Tổng số pixel | 1.572.528 |
| Dung lượng RGB | 4.717.584 bytes |
| Số block AES | 294.849 |

Ảnh nguồn đã là RGB 8-bit nên không cần loại alpha, chuyển grayscale hoặc giải
palette. Module image vẫn kiểm tra rõ layout và luôn trả về đúng ba channel.

Số block được tính theo:

```text
ceil(4.717.584 / 16) = 294.849 blocks
```

## B. RGB layout

Buffer pixel được lưu row-major theo thứ tự xen kẽ:

```text
R0 G0 B0 R1 G1 B1 R2 G2 B2 ...
```

Mỗi pixel có đúng ba byte và invariant được kiểm tra trước khi mã hóa:

```text
pixels.size() == width × height × 3
4.717.584 == 1086 × 1448 × 3
```

AES nhận một byte stream thuần túy. Module AES không biết PNG, width, height,
row, pixel hay color channel.

## C. Xác minh Sequential/OpenMP

Script demo đã chạy ảnh thật với đầy đủ requested thread counts. Mỗi run tạo
ciphertext V0 Sequential riêng và so sánh trực tiếp byte-for-byte với V1:

| So sánh | Actual threads | Kết quả |
|---|---:|---|
| Sequential vs OpenMP 1 | 1 | PASS |
| Sequential vs OpenMP 2 | 2 | PASS |
| Sequential vs OpenMP 4 | 4 | PASS |
| Sequential vs OpenMP 8 | 8 | PASS |
| Sequential vs OpenMP 16 | 16 | PASS |

Các encrypted visualization tạm thời của năm cấu hình cũng giống nhau. Chỉ
một bộ output cuối cùng được lưu trong `results/demo/`.

```text
Sequential/OpenMP ciphertext equality: PASS
```

## D. Xác minh RGB recovery

Ciphertext được transform lần nữa bằng AES-CTR với cùng key và initial counter.
CTR dùng cùng phép XOR cho encryption và decryption, không cần AES inverse
rounds.

| Chỉ số | Kết quả |
|---|---:|
| Original RGB vs recovered RGB | PASS |
| Mismatched RGB bytes | 0 |
| Mismatched channel values | 0 |
| Mismatched pixels | 0 |
| MSE | 0 |
| PSNR | infinity |

Validation được thực hiện hai lần:

1. C++ so sánh trực tiếp original/recovered vectors trước khi ghi PNG;
2. Python mở lại ba PNG output, kiểm tra mode/dimensions và so sánh toàn bộ
   decoded RGB bytes.

Kết quả không dựa vào quan sát bằng mắt.

## E. SHA-256 của RGB buffers

Hash được tính trên decoded interleaved RGB buffers, không phải encoded PNG
container bytes:

| Buffer | SHA-256 |
|---|---|
| Original RGB | `61ec18501b6e71360705ea01db22928d1ae696466dd961bdad801b15d909bcee` |
| Ciphertext RGB | `3fd016dd276aa23b58d5ca7142a0c2f2da0fd21bad5259139e2714be90577694` |
| Recovered RGB | `61ec18501b6e71360705ea01db22928d1ae696466dd961bdad801b15d909bcee` |

```text
SHA256(original RGB) == SHA256(recovered RGB): PASS
SHA256(original RGB) != SHA256(ciphertext RGB): PASS
```

## F. Visual artifacts

Các artifact thực tế đã được tạo:

1. `results/demo/original_rgb.png`
2. `results/demo/encrypted_rgb.png`
3. `results/demo/recovered_rgb.png`
4. `results/demo/rgb_demo_comparison.png`
5. `results/demo/rgb_histograms.png`
6. `results/demo/rgb_demo_summary.md`
7. `results/tables/rgb_image_demo_summary.md`

Ba ảnh chính đều có layout:

```text
Original:  1086 × 1448 × 3
Encrypted: 1086 × 1448 × 3
Recovered: 1086 × 1448 × 3
```

`rgb_demo_comparison.png` đặt original, encrypted visualization và recovered
cạnh nhau với nhãn rõ ràng. `rgb_histograms.png` chỉ hỗ trợ trình bày sự khác
nhau về phân bố channel; histogram không chứng minh tính bảo mật.

## G. Ý nghĩa của ciphertext visualization

`encrypted_rgb.png` được tạo bằng cách diễn giải trực tiếp từng ba byte
ciphertext thành một pixel RGB:

```text
C0 C1 C2 → pixel 0
C3 C4 C5 → pixel 1
...
```

Không có normalization, rescale, histogram equalization, recolor, random noise
hoặc pixel shuffle. Ảnh này là visualization của raw AES ciphertext bytes,
không phải một PNG container đã được mã hóa.

Ciphertext visualization không còn bảo toàn cấu trúc không gian nhìn thấy của
ảnh gốc. Điều này chỉ có giá trị minh họa; correctness được thiết lập bởi NIST
vectors, ciphertext equality và exact recovery, không phải bởi hình thức
noise-like.

## H. Ánh xạ AES block

RGB byte stream có chu kỳ ba byte cho mỗi pixel, trong khi AES block có 16 byte:

```text
RGBRGBRGBRGBRGBR | GBRGBRGBRGBRGBRG | ...
<--- 16 bytes --> <--- 16 bytes -->
```

Vì 16 không chia hết cho 3, block boundary có thể nằm giữa các channel của một
pixel. Điều này hoàn toàn hợp lệ: AES-CTR xử lý byte stream và không yêu cầu
block phải thẳng hàng với pixel, row hoặc channel.

CTR giữ nguyên độ dài và hỗ trợ partial final block. Ảnh cụ thể này tình cờ có
dung lượng chia hết cho 16; implementation tổng quát vẫn hỗ trợ kích thước bất
kỳ mà không padding.

## I. OpenMP decomposition

Chiến lược song song không đổi so với Milestones 2–5:

```text
RGB byte buffer
    ↓
AES block 0, block 1, block 2, ...
    ↓ schedule(static)
OpenMP worker threads
```

OpenMP phân phối AES blocks, không phân phối image rows, pixels hoặc RGB
channels. Mỗi block tự tính `Counter_0 + block_index`, tạo keystream và chỉ ghi
vào output range riêng, do đó các thread count tạo ciphertext giống nhau.

## J. Demo timing

Final artifact run sử dụng tám requested và tám actual threads:

| Measurement | Giá trị |
|---|---:|
| Sequential AES encryption | 47.097028 ms |
| OpenMP AES encryption | 13.809579 ms |
| OpenMP AES decryption | 13.168783 ms |
| Sequential throughput | 95.527 MiB/s |
| OpenMP throughput | 325.791 MiB/s |

```text
DEMO TIMING — NOT FORMAL BENCHMARK RESULTS
```

Đây là một lần chạy phục vụ demonstration, không phải experiment có warm-up,
repetition và statistical analysis. Các số này không được thêm vào Milestone
4/5 CSV và không được dùng để đưa ra kết luận speedup chính thức mới.

## K. Giới hạn bảo mật

Demo tái sử dụng fixed development key và initial counter của dự án nhằm tạo
kết quả deterministic cho coursework. Đây không phải cơ chế key management an
toàn cho production.

```text
Không bao giờ tái sử dụng cùng AES-CTR key + counter/nonce sequence cho các
plaintext độc lập trong hệ thống thực tế.
```

Việc tái sử dụng sẽ làm lộ quan hệ XOR giữa các plaintext. Milestone này không
thay đổi key management vì phạm vi chỉ là demonstration và validation.

## L. Build regression

Các lệnh xác minh:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
ctest --test-dir build --output-on-failure
```

Kết quả:

```text
Configure: PASS
Build:     PASS
CTest:     PASS — 3/3 tests
```

CTest hiện gồm:

1. sequential AES correctness;
2. OpenMP AES correctness; và
3. RGB image correctness, PNG round trip và 1/2/4/8/16-thread verification.

Không có thay đổi đối với AES algorithm hoặc OpenMP algorithm.

Formal benchmark không được chạy lại. Các checksum trước và sau milestone vẫn
giữ nguyên:

```text
Raw benchmark CSV:
915bbc26303860db0e5ae70dbd594eb53100ec8d33b7e0679dbdff53dd5eef19

Summary benchmark CSV:
62dbb1d34680fc549c6bbf8a2c5338cd6fb1126f41c918918e38c42088d0b2ed
```

## M. Kết quả milestone

Các điều kiện hoàn thành:

- decode ảnh PNG thật thành RGB thành công;
- buffer đúng `width × height × 3`;
- V0/V1 ciphertext giống nhau với 1, 2, 4, 8 và 16 threads;
- ciphertext visualization được tạo trực tiếp từ AES output;
- recovered RGB byte-identical với original RGB;
- mismatched byte/pixel/channel đều bằng 0;
- MSE bằng 0 và original/recovered SHA-256 giống nhau;
- đủ visual/report artifacts; và
- toàn bộ regression tests PASS.

```text
Milestone 6 — RGB Image Demonstration and End-to-End Validation: PASS
```

## N. Milestone tiếp theo

```text
Milestone 7 — Extended Experiments / Optional Video
```
