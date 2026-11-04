# Milestone 3 — OpenMP AES-CTR Encryption

## 1. Kết quả tổng quan

Milestone 3 đã hoàn thành việc triển khai V1 OpenMP AES-128-CTR riêng biệt,
trong khi giữ nguyên V0 tuần tự làm baseline chính thức.

```text
Milestone 3 — OpenMP AES-CTR Encryption: PASS
```

Phạm vi đã hoàn thành:

- thêm hàm AES-CTR OpenMP riêng;
- song song hóa outer loop theo AES-CTR block;
- sử dụng `schedule(static)`;
- hỗ trợ thread count truyền trực tiếp vào hàm;
- báo cáo requested và actual OpenMP team size;
- tạo CLI `aes_encrypt_omp`;
- so sánh byte-for-byte V0 và V1;
- kiểm tra nhiều kích thước và thread count;
- kiểm tra empty input, determinism và round trip;
- chạy manual `cmp` trên tệp 16 MiB;
- thực hiện sanity timing một lần; và
- rà soát race condition và build flags.

Không tạo benchmark framework, CSV, plot, speedup, efficiency hoặc kết luận
scalability trong milestone này. AES-NI, SIMD, GPU và video không được triển
khai.

## 2. Hai phiên bản hiện tại

```text
V0 — aes_ctr_encrypt_sequential()
     Dedicated sequential baseline

V1 — aes_ctr_encrypt_openmp()
     OpenMP block-level implementation
```

Hai phiên bản sử dụng chung:

- `AES128::encrypt_block()`;
- expanded AES-128 key;
- `make_counter()`;
- big-endian counter arithmetic;
- input/output semantics;
- partial final-block handling; và
- fixed development key/counter trong CLI.

V0 không liên kết OpenMP và không bị thay thế bởi V1.

## 3. OpenMP function

Chữ ký thực tế:

```cpp
int aes_ctr_encrypt_openmp(
    const std::vector<std::uint8_t>& input,
    std::vector<std::uint8_t>& output,
    const aes::AES128& aes,
    const CounterBlock& initial_counter,
    int thread_count);
```

Giá trị trả về là số thread thực tế trong OpenMP team. `thread_count <= 0` bị
từ chối bằng `std::invalid_argument`.

Function hỗ trợ input có độ dài bất kỳ, gồm `0` byte và final partial block.
`output` luôn được resize bằng `input.size()` trước parallel region.

## 4. OpenMP directives thực tế

```cpp
#pragma omp parallel num_threads(thread_count) default(none) \
    shared(input, output, aes, initial_counter, block_count, block_size, actual_team_size)
{
#pragma omp single
    actual_team_size = omp_get_num_threads();

#pragma omp for schedule(static)
    for (std::size_t block_index = 0;
         block_index < block_count;
         ++block_index) {
        // one independent AES-CTR block
    }
}
```

`single` ghi nhận team size một lần. `omp for schedule(static)` chỉ phân phối
outer `block_index` loop. Không có OpenMP directive trong AES rounds hoặc inner
XOR loop.

GCC 13.3 chấp nhận `std::size_t` làm canonical OpenMP loop index mà không có
warning, nên không cần chuyển sang kiểu signed hoặc narrowing conversion.

## 5. Phân rã công việc

Một OpenMP iteration tương ứng một AES-CTR block:

```text
Counter_i = Counter_0 + i
    ↓
Keystream_i = AES_K(Counter_i)
    ↓
Ciphertext_i = Plaintext_i XOR Keystream_i
```

Mỗi iteration xử lý tối đa 16 byte. Block cuối chỉ XOR số byte còn lại nên
không cần padding và độ dài output bằng input.

## 6. Shared/private classification

| Biến hoặc dữ liệu | Scope thực tế | Lý do |
|---|---|---|
| `input` | shared, read-only | Chỉ đọc các byte input |
| `output` | shared | Vector đã resize; mỗi block ghi vùng riêng |
| `aes` / expanded key | shared, read-only | `encrypt_block()` không sửa key |
| `initial_counter` | shared, read-only | Dùng để dựng counter độc lập |
| `block_count` | shared, read-only | Loop bound được tính trước |
| `block_size` | shared, read-only | Constant bằng 16 |
| `actual_team_size` | shared | Chỉ được ghi một lần trong `single` |
| `block_index` | private | OpenMP work-sharing loop variable |
| `offset` | private | Khai báo trong iteration |
| `bytes_in_block` | private | Khai báo trong iteration |
| `counter` | private | Counter local của iteration |
| `keystream` | private | AES output local của iteration |
| `byte_index` | private | Inner-loop variable |
| AES `state` và helper temporaries | private per call | Automatic local variables |

## 7. Thread-count control

Function dùng:

```cpp
num_threads(thread_count)
```

thay vì thay đổi cấu hình OpenMP toàn cục. Request tường minh này được dùng cho
parallel region cụ thể và thay thế giá trị `OMP_NUM_THREADS` tại vị trí đó. Tuy
nhiên, runtime vẫn có thể giảm team size do dynamic adjustment,
`OMP_THREAD_LIMIT`, nested parallelism hoặc giới hạn tài nguyên.

Team size thực tế được lấy bằng `omp_get_num_threads()` bên trong region và trả
về cho CLI.

Kết quả quan sát:

| Requested threads | Actual threads |
|---:|---:|
| 1 | 1 |
| 2 | 2 |
| 4 | 4 |
| 8 | 8 |
| 16 | 16 |

## 8. Các tệp được tạo

| Tệp | Vai trò |
|---|---|
| `include/crypto/aes_ctr_openmp.hpp` | API OpenMP AES-CTR |
| `src/crypto/aes_ctr_openmp.cpp` | OpenMP implementation |
| `apps/encrypt_omp.cpp` | CLI mã hóa OpenMP |
| `tests/aes_openmp_tests.cpp` | Correctness và thread-control tests |
| `docs/design/aes_ctr_openmp.md` | Tài liệu thiết kế chi tiết |
| `results/reports/milestone_3_report.md` | Báo cáo tổng hợp Milestone 3 |

## 9. Các tệp được sửa đổi

| Tệp | Thay đổi |
|---|---|
| `CMakeLists.txt` | Thêm library, CLI và test target OpenMP riêng |
| `README.md` | Thêm trạng thái, hướng dẫn và giới hạn Milestone 3 |
| `apps/main.cpp` | Cập nhật trạng thái project hiển thị |

Các tệp baseline sau không bị thay đổi:

```text
include/crypto/aes_ctr.hpp
src/crypto/aes_ctr.cpp
include/aes/aes128.hpp
src/aes/aes128.cpp
apps/encrypt_seq.cpp
tests/aes_tests.cpp
```

## 10. Correctness tests

CTest giữ nguyên test tuần tự và thêm một target OpenMP riêng.

Kích thước input được so sánh:

```text
0, 1, 15, 16, 17, 31, 32, 33, 256, 4096, 65536 byte
```

Thread count được kiểm tra cho mỗi kích thước:

```text
1, 2, 4, 8, 16
```

Kết quả:

| Kiểm thử | Kết quả |
|---|---|
| Existing sequential tests | PASS |
| Empty input | PASS |
| Sequential vs OpenMP byte comparison | PASS |
| Multiple thread outputs identical | PASS |
| OpenMP → OpenMP round trip | PASS |
| OpenMP → sequential round trip | PASS |
| Repeated-run determinism | PASS |
| Invalid thread-count rejection | PASS |
| Requested/actual team reporting | PASS |

Các NIST AES block, NIST AES-CTR, sequential edge-size, sequential round-trip và
big-endian counter tests từ Milestone 1 vẫn PASS.

## 11. Determinism

Với cùng input, key và counter:

```text
ciphertext_sequential
== ciphertext_openmp_1
== ciphertext_openmp_2
== ciphertext_openmp_4
== ciphertext_openmp_8
== ciphertext_openmp_16
```

Mỗi OpenMP configuration cũng được chạy lặp lại trong automated test và tạo
cùng ciphertext.

## 12. Manual file comparison

Một tệp nhị phân 16 MiB được tạo cục bộ trong `/tmp`. V0 tạo ciphertext chuẩn,
sau đó V1 được chạy với mọi thread count yêu cầu.

Kết quả `cmp`:

| So sánh | Kết quả |
|---|---|
| Sequential vs OpenMP 1 thread | PASS |
| Sequential vs OpenMP 2 threads | PASS |
| Sequential vs OpenMP 4 threads | PASS |
| Sequential vs OpenMP 8 threads | PASS |
| Sequential vs OpenMP 16 threads | PASS |

```text
Sequential vs OpenMP ciphertext: IDENTICAL
```

## 13. Sanity timing

> **NOT FORMAL BENCHMARK RESULTS**

Input cho sanity run:

```text
Data size:        16 MiB / 16,777,216 bytes
AES block count:  1,048,576
Runs:             one run per configuration
Timed region:     AES-CTR computation only
```

Số liệu thực tế quan sát được:

| Implementation | Requested | Actual | Time (ms) | Throughput (MiB/s) |
|---|---:|---:|---:|---:|
| Sequential V0 | — | — | 161.925344 | 98.811 |
| OpenMP V1 | 1 | 1 | 169.607018 | 94.336 |
| OpenMP V1 | 2 | 2 | 116.546323 | 137.284 |
| OpenMP V1 | 4 | 4 | 63.753031 | 250.968 |
| OpenMP V1 | 8 | 8 | 58.171227 | 275.050 |
| OpenMP V1 | 16 | 16 | 22.816668 | 701.242 |

Đây là single-run sanity check nhằm xác minh chương trình chạy, thread control
hoạt động và không có lỗi hiệu năng hiển nhiên. Chưa có warm-up, repetitions,
statistics hoặc kiểm soát nhiễu hệ thống, nên không dùng bảng này để kết luận
scalability, speedup, efficiency hay thread count tối ưu.

## 14. Race-condition review

| Câu hỏi | Kết luận |
|---|---|
| Shared mutable counter tồn tại? | NO |
| Output overlap tồn tại? | NO |
| Lock/critical/atomic cần thiết? | NO |
| Output resize trong parallel loop? | NO |
| `push_back()` trong parallel loop? | NO |
| Shared temporary AES buffer? | NO |
| Ghi vào input? | NO |

`make_counter(initial_counter, block_index)` tạo counter local trực tiếp. Mỗi
iteration ghi vùng:

```text
[16*i, min(16*i + 15, input.size() - 1)]
```

nên các vùng của hai block khác nhau không chồng lấn. AES expanded key chỉ đọc,
còn AES state nằm trên stack của từng lời gọi.

`single` chỉ dùng để ghi `actual_team_size` một lần trước work-sharing loop; hot
loop không chứa synchronization quanh encryption hoặc output writes.

## 15. Build graph và compiler flags

Các target chính:

```text
crypto_core       → sequential; không có OpenMP flags
crypto_core_omp   → OpenMP implementation; link crypto_core + OpenMP
aes_encrypt_seq   → sequential CLI
aes_encrypt_omp   → OpenMP CLI
aes_tests         → sequential correctness tests
aes_openmp_tests  → OpenMP correctness tests
```

Chỉ các target OpenMP và setup checker nhận `-fopenmp`. Build Release giữ:

```text
-O3 -DNDEBUG -std=c++17 -Wall -Wextra -Wpedantic
```

Không có:

```text
-march=native
-maes
AES-NI intrinsics
explicit SIMD AES
OpenSSL EVP AES
```

## 16. CLI usage

V0 tuần tự:

```bash
./build/aes_encrypt_seq input.bin seq.enc
```

V1 OpenMP:

```bash
./build/aes_encrypt_omp input.bin omp.enc 8
```

So sánh trực tiếp:

```bash
cmp seq.enc omp.enc
```

Hai CLI dùng cùng fixed development key/counter để hỗ trợ so sánh xác định.
Đây không phải cơ chế quản lý khóa an toàn cho dữ liệu thực tế.

## 17. Build và CTest

Các lệnh regression cuối cùng:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
ctest --test-dir build --output-on-failure
```

Kết quả:

```text
Configure: PASS
Build:     PASS
CTest:     PASS — 2/2 tests
Warnings:  none
```

## 18. Benchmark fairness

V0 và V1 thực hiện cùng logic cryptographic. V1 không cache keystream, không
thay AES implementation, không bỏ counter generation và không bỏ công việc mà
V0 thực hiện. Output allocation được tạo trước timing trong cả hai CLI, và file
I/O nằm ngoài vùng timing.

OpenMP một thread vẫn là V1 có runtime overhead, không được tự động xem là V0.
Formal speedup trong milestone sau phải tiếp tục dùng dedicated sequential
implementation làm baseline trừ khi methodology quy định khác rõ ràng.

## 19. Kết luận

OpenMP AES-128-CTR đã build và chạy đúng với block-level parallelism,
`schedule(static)` và thread count tường minh. Output giống byte-for-byte với
baseline tuần tự ở mọi kích thước và thread count được yêu cầu. Không phát hiện
race condition kiến trúc hoặc synchronization không cần thiết trong hot loop.

```text
Milestone 3 — OpenMP AES-CTR Encryption: PASS
```

Milestone tiếp theo:

```text
Milestone 4 — Benchmark Framework
```
