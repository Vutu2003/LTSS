# Milestone 1 — Sequential AES-CTR Encryption

## 1. Kết quả tổng quan

Milestone 1 đã hoàn thành việc xây dựng phiên bản mã hóa AES-128-CTR tuần tự
làm baseline cho các milestone song song hóa sau này.

```text
Milestone 1 — Sequential AES-CTR Encryption: PASS
```

Phạm vi đã hoàn thành:

- cài đặt AES-128 block cipher trong dự án;
- key expansion AES-128;
- AES-CTR tuần tự cho dữ liệu có độ dài bất kỳ;
- sinh counter độc lập theo chỉ số block;
- đọc và ghi tệp nhị phân;
- chương trình dòng lệnh `aes_encrypt_seq`;
- kiểm thử bằng vector chuẩn NIST;
- kiểm thử các kích thước biên và round trip; và
- phép đo hiệu năng tuần tự ban đầu.

OpenMP AES, AES-NI, SIMD và benchmark đa luồng chưa được triển khai trong
milestone này.

## 2. Kiến trúc

Luồng xử lý tệp:

```text
File bytes
    ↓
AES-CTR sequential
    ↓
Encrypted bytes
```

Xử lý block CTR thứ `i`:

```text
Counter_i = Counter_0 + i
    ↓
AES-128
    ↓
Keystream_i
    ↓
XOR Plaintext_i
    ↓
Ciphertext_i
```

AES và CTR được tách thành các module riêng. AES chỉ mã hóa một block 16 byte,
trong khi CTR chịu trách nhiệm sinh counter và XOR keystream với dữ liệu vào.

## 3. Lựa chọn triển khai AES

AES-128 được cài đặt trực tiếp trong dự án theo NIST FIPS 197. Không sử dụng
OpenSSL EVP hoặc mã AES của bên thứ ba, nhờ đó các bước key expansion,
SubBytes, ShiftRows, MixColumns và AddRoundKey vẫn dễ quan sát và giải thích.

Thông số chính:

| Thuộc tính | Giá trị |
|---|---:|
| Kích thước block | 128 bit / 16 byte |
| Kích thước key | 128 bit / 16 byte |
| Số round | 10 |
| Expanded key | 176 byte / 11 round keys |
| Thứ tự byte counter | Big-endian |

Key schedule được tính một lần khi tạo đối tượng `AES128`. Hàm
`encrypt_block()` là hàm `const`, chỉ đọc expanded key và sử dụng state cục bộ;
không có trạng thái mã hóa toàn cục có thể thay đổi.

## 4. Thiết kế CTR tuần tự

Counter của mỗi block được tính trực tiếp bằng:

```text
Counter_i = Counter_0 + block_index
```

Counter được xem là số nguyên 128-bit big-endian, trong đó byte 15 là byte ít
quan trọng nhất. Phép cộng truyền carry từ byte 15 về byte 0 và wrap theo
modulo `2^128`.

Thiết kế không sử dụng một counter toàn cục được tăng tuần tự. Vì vậy, mỗi block
có thể được tính độc lập trong phiên bản OpenMP tương lai.

CTR không cần padding. Với block cuối không đủ 16 byte, chương trình chỉ XOR số
byte thực tế với phần đầu tương ứng của keystream. Do đó:

```text
ciphertext.size() == plaintext.size()
```

## 5. Các tệp quan trọng

| Tệp | Vai trò |
|---|---|
| `include/aes/aes128.hpp` | Giao diện AES-128 |
| `src/aes/aes128.cpp` | Key expansion và AES block encryption |
| `include/crypto/aes_ctr.hpp` | Giao diện counter và CTR tuần tự |
| `src/crypto/aes_ctr.cpp` | Sinh counter và AES-CTR transform |
| `include/utils/binary_file.hpp` | Giao diện I/O nhị phân |
| `src/utils/binary_file.cpp` | Đọc và ghi tệp nhị phân |
| `apps/encrypt_seq.cpp` | CLI mã hóa tuần tự và đo thời gian |
| `tests/aes_tests.cpp` | Các kiểm thử đúng đắn |
| `docs/design/aes_ctr_sequential.md` | Tài liệu thiết kế chi tiết |

## 6. Kiểm thử đúng đắn

Các vector known-answer AES và AES-CTR được lấy từ NIST SP 800-38A,
Appendices F.1.1 và F.5.1.

| Kiểm thử | Kết quả |
|---|---|
| AES block known-answer test | PASS |
| AES-CTR known-answer test | PASS |
| Edge-size tests | PASS |
| Round-trip test | PASS |
| Big-endian counter test | PASS |

Các kích thước được kiểm tra trong edge-size test:

```text
0, 1, 15, 16, 17, 31, 32, 33 byte
```

Mỗi trường hợp xác minh chương trình không lỗi, độ dài output bằng input và kết
quả có tính xác định.

Round trip được kiểm tra theo quy trình:

```text
Plaintext
    ↓ AES-CTR
Ciphertext
    ↓ AES-CTR với cùng key/counter
Recovered plaintext
```

Kết quả so sánh byte-for-byte:

```text
Round-trip verification: PASS
```

## 7. Phép đo tuần tự ban đầu

CLI được chạy trên một tệp nhị phân sinh cục bộ có kích thước 4.099 byte.
File I/O không nằm trong vùng đo; thời gian chỉ bao gồm phép biến đổi AES-CTR.

| Chỉ số | Giá trị quan sát |
|---|---:|
| Dung lượng dữ liệu | 4099 byte / 0.003909 MiB |
| Số block AES | 257 |
| Thời gian mã hóa | 0.127683 ms |
| Throughput | 30.616 MiB/s |

Đây chỉ là phép đo xác minh ban đầu trên dữ liệu rất nhỏ, không phải kết quả
benchmark chính thức và không được dùng để kết luận về hiệu năng tổng thể.

## 8. Build và CTest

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
CTest:     PASS — 1/1 test
Warnings:  none
```

Release build sử dụng C++17 với các cờ chính:

```text
-O3 -DNDEBUG -Wall -Wextra -Wpedantic
```

Target tuần tự không nhận `-fopenmp`. OpenMP chỉ được liên kết với chương trình
kiểm tra môi trường `aes_setup` trong milestone này.

## 9. CLI mã hóa tuần tự

Cách chạy:

```bash
./build/aes_encrypt_seq input_file encrypted_output_file
```

CLI thực hiện:

1. đọc toàn bộ input dưới dạng byte;
2. khởi tạo AES-128;
3. mã hóa bằng AES-CTR tuần tự;
4. ghi ciphertext;
5. in dung lượng, số block, thời gian mã hóa và throughput.

Key và counter hiện tại là các giá trị cố định phục vụ phát triển và kiểm thử
có tính xác định. Chúng không phải cơ chế quản lý khóa an toàn và không được sử
dụng để bảo vệ dữ liệu thực tế.

## 10. Mức độ sẵn sàng cho OpenMP

Các giá trị dự kiến là shared read-only:

- expanded AES key;
- input buffer; và
- initial counter.

Các giá trị dự kiến là private/per-iteration:

- block index và byte offset;
- counter block;
- AES state và keystream block;
- số byte trong block hiện tại; và
- các biến tạm trong vòng lặp.

Mỗi block ghi vào một vùng output riêng biệt. Không tồn tại phụ thuộc dữ liệu
giữa các block hoặc mutable counter dùng chung, phù hợp để phân tích và song
song hóa theo block trong milestone sau.

## 11. Nguồn tiêu chuẩn

- NIST FIPS 197 — Advanced Encryption Standard:  
  <https://doi.org/10.6028/NIST.FIPS.197-upd1>
- NIST SP 800-38A — Recommendation for Block Cipher Modes of Operation:  
  <https://doi.org/10.6028/NIST.SP.800-38A>

## 12. Kết luận

Phiên bản AES-128-CTR tuần tự đã build thành công, vượt qua toàn bộ kiểm thử
known-answer, kích thước biên và round trip. Kiến trúc hiện tại giữ AES block
encryption độc lập với CTR, không có global mutable state và sẵn sàng cho bước
phân tích song song hóa.

```text
Milestone 1 — Sequential AES-CTR Encryption: PASS
```

Milestone tiếp theo:

```text
Milestone 2 — Parallelization Analysis
```
