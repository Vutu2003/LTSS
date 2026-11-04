# Milestone 2 — Parallelization Analysis

## 1. Kết quả tổng quan

Milestone 2 đã hoàn thành phân tích chính thức khả năng song song hóa phiên bản
AES-128-CTR tuần tự hiện tại bằng OpenMP.

```text
Milestone 2 — Parallelization Analysis: PASS
```

Phạm vi đã hoàn thành:

- xác định chính xác hot loop cần song song hóa;
- chọn AES-CTR block làm đơn vị công việc độc lập;
- phân tích RAW, WAR, WAW và loop-carried dependency;
- phân loại shared/private theo biến thực tế trong mã;
- kiểm tra thread-safety của `AES128` và counter generation;
- chứng minh các vùng ghi output không chồng lấn;
- phân tích race condition và false sharing;
- đề xuất `schedule(static)` làm điểm bắt đầu;
- phân tích load balance, granularity và giới hạn scalability;
- áp dụng Amdahl's Law ở mức lý thuyết;
- định nghĩa tiêu chí đúng đắn và metric cho milestone sau; và
- chạy regression build/test cho baseline tuần tự.

Không có pragma OpenMP, executable song song, benchmark đa luồng, speedup,
efficiency, AES-NI hoặc thay đổi thuật toán nào được thêm trong milestone này.

## 2. Mã nguồn được phân tích

Phân tích dựa trực tiếp trên các tệp hiện tại:

| Tệp | Nội dung được kiểm tra |
|---|---|
| `include/aes/aes128.hpp` | Giao diện, `const` correctness và expanded key |
| `src/aes/aes128.cpp` | AES state, round loop và helper temporaries |
| `include/crypto/aes_ctr.hpp` | API CTR và counter |
| `src/crypto/aes_ctr.cpp` | Hot loop, counter derivation và output writes |
| `apps/encrypt_seq.cpp` | Phạm vi timing và vòng đời dữ liệu |
| `tests/aes_tests.cpp` | Baseline correctness hiện có |
| `CMakeLists.txt` | Phân tách target tuần tự và OpenMP support |

Tài liệu phân tích đầy đủ được tạo tại:

```text
docs/design/parallelization_analysis.md
```

## 3. Vòng lặp đích

Vòng lặp cần trở thành OpenMP work-sharing loop trong tương lai nằm trong
`aes_ctr_encrypt_sequential()`:

```cpp
for (std::size_t block_index = 0; block_index < block_count; ++block_index) {
    const std::size_t offset = block_index * block_size;
    const std::size_t bytes_in_block =
        std::min(block_size, input.size() - offset);
    const CounterBlock counter =
        make_counter(initial_counter, static_cast<std::uint64_t>(block_index));
    const aes::AES128::Block keystream = aes.encrypt_block(counter);

    for (std::size_t byte_index = 0; byte_index < bytes_in_block; ++byte_index) {
        output[offset + byte_index] = static_cast<std::uint8_t>(
            input[offset + byte_index] ^ keystream[byte_index]);
    }
}
```

Vòng `block_index` bên ngoài là cấp song song hóa. Vòng XOR tối đa 16 byte và
vòng 10 AES round không phải cấp OpenMP được đề xuất.

## 4. Đơn vị song song hóa

Một iteration xử lý một AES-CTR block:

```text
block_index
    ↓
offset = block_index * 16
    ↓
counter = initial_counter + block_index
    ↓
keystream = AES_K(counter)
    ↓
XOR tối đa 16 byte vào output range tương ứng
```

Mỗi block thực hiện một counter generation, một AES-128 block encryption và tối
đa 16 phép XOR.

## 5. Phân tích dependency

Với input có `N` byte, iteration `i` sở hữu:

```text
start_i = 16 * i
end_i   = min(start_i + 15, N - 1)
R_i     = [start_i, end_i]
```

Với `i < j`:

```text
end_i <= 16*i + 15 < 16*(i + 1) <= 16*j = start_j
```

Do đó `R_i` và `R_j` không chồng lấn. Block cuối không đủ 16 byte chỉ làm vùng
ghi nhỏ hơn nên vẫn thỏa mãn chứng minh.

| Dependency giữa các block | Kết luận | Giải thích |
|---|---|---|
| RAW — Read After Write | NO | Không iteration nào đọc output của iteration khác |
| WAR — Write After Read | NO | Dữ liệu shared được đọc nhưng không bị ghi trong loop |
| WAW — Write After Write | NO | Mỗi `block_index` ghi vào một byte range riêng |
| Loop-carried dependency | NO | Counter được suy ra trực tiếp từ initial counter và index |

Thứ tự chỉ số `0, 1, 2, ...` là thứ tự logic của counter và vị trí output, không
phải phụ thuộc dữ liệu. Block `i + 1` không sử dụng `counter_i`, keystream hoặc
ciphertext của block `i`.

## 6. Phân loại shared/private

| Biến hoặc dữ liệu thực tế | OpenMP scope dự kiến | Lý do |
|---|---|---|
| `input` | shared, read-only | Các thread chỉ đọc dữ liệu vào |
| `output` | shared | Container dùng chung, nhưng vùng byte ghi không chồng lấn |
| `aes` / `round_keys_` | shared, read-only | Expanded key không thay đổi khi encrypt |
| `initial_counter` | shared, read-only | Chỉ dùng để dựng counter riêng |
| `block_count` | shared, read-only | Loop bound được tính trước |
| `block_size` | compile-time constant | `AES128::block_size == 16` |
| `block_index` | private | Iteration variable |
| `offset` | private | Được suy ra từ iteration hiện tại |
| `bytes_in_block` | private | Số byte riêng của block hiện tại |
| `counter` | private | `CounterBlock` riêng của iteration |
| `keystream` | private | AES output riêng của iteration |
| `byte_index` | private | Chỉ số vòng XOR nội bộ |
| `state`, `round` trong AES | private per call | Automatic local variables |
| `carry`, `position`, `sum` trong `make_counter()` | private per call | Automatic local variables |
| `kSBox`, `kRoundConstants` | shared, read-only | Các bảng `constexpr` bất biến |

`output` không phải private. Đối tượng vector và backing storage được chia sẻ,
nhưng mỗi iteration chỉ sở hữu một vùng phần tử riêng. `output.resize()` phải
hoàn thành trước parallel loop và không thread nào được thay đổi metadata của
vector trong lúc xử lý.

## 7. Thread-safety của AES

`AES128` có một data member là `round_keys_`, một `std::array` 176 byte được
tính một lần trong constructor.

Kiểm tra implementation cho thấy:

- `encrypt_block()` là hàm `const noexcept`;
- `state` là bản sao local của input block;
- AES round index và các biến helper đều local cho mỗi lời gọi;
- `round_keys_` chỉ được đọc;
- `kSBox` và `kRoundConstants` là `constexpr` read-only;
- không có static mutable state; và
- không có global mutable cryptographic state.

Vì vậy, một đối tượng `AES128` đã khởi tạo có thể được nhiều thread dùng chung
cho các lời gọi `encrypt_block()` chỉ đọc, miễn là không thread nào đồng thời
gán lại hoặc hủy đối tượng đó.

## 8. Thread-safety của counter

`make_counter(initial_counter, block_index)` sao chép initial counter vào biến
`counter` local và cộng `block_index` theo big-endian. Các biến `carry`,
`position` và `sum` đều local cho lời gọi.

Thiết kế này cho phép tính trực tiếp bất kỳ counter nào, không phụ thuộc thứ tự
thực thi:

```text
Counter_i = Counter_0 + i
```

Phương án `shared_counter++` không được sử dụng vì sẽ tạo read-modify-write
race, đòi hỏi atomic/lock và đưa serialization không cần thiết vào hot loop.

## 9. Phân tích race condition

| Nguồn tiềm năng | Race? | Lý do |
|---|---:|---|
| AES expanded key | No | Read-only sau constructor |
| `input` bytes | No | Read-only |
| `output` metadata | No, theo thiết kế đề xuất | Resize trước parallel loop |
| `output` byte storage | No, nếu mỗi index chạy đúng một lần | Byte ranges không chồng lấn |
| `initial_counter` | No | Read-only |
| `counter` | No | Private per iteration |
| `keystream` | No | Private per iteration |
| AES internal state | No | Local per function call |
| `block_index` | No | OpenMP loop-private |

Các biến `offset`, `bytes_in_block`, `counter`, `keystream` và `byte_index` có
thể gây race nếu bị chuyển ra ngoài loop và vô tình trở thành shared. Resizing
`output`, sử dụng shared AES state hoặc shared mutable counter trong loop cũng
sẽ tạo race và phải được tránh.

Không cần mutex, atomic hay `critical` cho output nếu:

```text
mỗi block_index được thực thi đúng một lần
```

và ánh xạ tới một vùng output duy nhất.

## 10. False sharing

Máy hiện tại báo cache line L1 data 64 byte, trong khi một AES block tạo 16 byte
output. Bốn block liền kề có thể nằm trên cùng cache line. Nếu các block đó được
giao cho các thread khác nhau, cache line có thể phải di chuyển giữa cache của
các core dù các thread ghi những byte khác nhau.

False sharing là vấn đề hiệu năng, không phải lỗi đúng đắn. Không thêm padding
vào ciphertext và không thay đổi data layout trong milestone này.

Phân phối static theo vùng liên tục có thể giới hạn sharing chủ yếu tại biên
giữa các chunk. Phân phối xen kẽ như `schedule(static, 1)` hoặc dynamic quá mịn
có thể làm nhiều block lân cận thuộc các thread khác nhau hơn.

## 11. Đề xuất scheduling

Điểm khởi đầu được đề xuất:

```cpp
#pragma omp parallel for schedule(static)
```

Lý do:

- chi phí xử lý các full block gần như đồng đều;
- `block_count` đã biết trước;
- workload đều và dự đoán được;
- static scheduling có runtime overhead thấp; và
- contiguous chunks thuận lợi cho locality và có thể giảm cache-line movement.

Đây là giả thuyết thiết kế ban đầu, không phải kết luận tối ưu từ thực nghiệm.
Schedule policy phải được xác minh trong benchmark sau này nếu được chọn làm
biến thí nghiệm.

## 12. Phân phối block minh họa

```text
Input blocks:
B0 B1 B2 B3 B4 B5 B6 B7 B8 B9 B10 B11 B12 B13 B14 B15

Ví dụ khái niệm: 4 threads, static contiguous distribution

Thread 0: B0  B1  B2  B3
Thread 1: B4  B5  B6  B7
Thread 2: B8  B9  B10 B11
Thread 3: B12 B13 B14 B15
```

Phân phối thực tế còn phụ thuộc loop bounds, team size, runtime và tham số
scheduling.

## 13. Load balance và granularity

Mỗi full block thực hiện gần như cùng lượng công việc:

```text
counter generation
+ one AES-128 block encryption
+ 16 XOR operations
```

Block cuối không đầy đủ vẫn chạy một AES block encryption và chỉ giảm vài phép
XOR, nên tác động load balance là không đáng kể với input lớn.

Tuy nhiên, 16 byte là đơn vị công việc nhỏ. Chi phí tạo team, phân phối công
việc, loop bookkeeping và barrier có thể lớn so với useful work khi input nhỏ.
Vì vậy input nhỏ có thể chậm hơn khi chạy song song, còn input lớn cung cấp đủ
block để khấu hao overhead. Kích thước input phải là biến thực nghiệm trong
benchmark tương lai.

## 14. Scalability dự kiến

Không dự đoán speedup cụ thể hoặc thread count nhanh nhất. Các giới hạn cần đo:

- OpenMP thread creation và synchronization;
- scheduling/loop overhead;
- memory bandwidth;
- cache locality và false sharing;
- kích thước bài toán hữu hạn;
- tuần tự setup và allocation;
- key expansion nằm ngoài loop;
- counter-generation overhead;
- compiler behavior;
- thread affinity; và
- kiến trúc hybrid P-core/E-core.

Máy hiện tại:

```text
Intel Core i5-13400F
10 physical cores
16 logical processors
64-byte L1 data cache line
```

Các thread count dự kiến cho milestone benchmark sau:

```text
1, 2, 4, 8, 16
```

Không có giả định thread count nào sẽ nhanh nhất.

## 15. Amdahl's Law

```text
S(p) = 1 / ((1 - f) + f/p)
```

AES-CTR block processing có parallelizable fraction lớn, nhưng chương trình đầy
đủ còn file I/O, allocation, AES construction, key expansion, setup và output
writing. Các phần tuần tự này giới hạn whole-program speedup.

CLI hiện tại đặt file I/O, output allocation, AES construction/key expansion và
output writing ngoài vùng timing. Benchmark formal nên tiếp tục định nghĩa rõ
encryption-only timing; không gán một giá trị giả định cho `f`.

## 16. AES-NI và phần cứng

Baseline hiện tại là software AES và không bật `-maes`, AES-NI hoặc SIMD. Điều
này giữ computation của mỗi block quan sát được và giúp nghiên cứu trực tiếp
thread-level parallelism.

Một thí nghiệm AES-NI riêng trong tương lai có thể giảm mạnh chi phí tính toán
mỗi block, khiến memory bandwidth và OpenMP overhead chiếm tỷ trọng lớn hơn.
AES-NI phải là biến thực nghiệm tách biệt và chưa được triển khai ở đây.

## 17. Tiêu chí đúng đắn cho Milestone 3

Với cùng plaintext, AES key và initial counter:

```text
ciphertext_sequential == ciphertext_openmp
```

Kết quả phải giống byte-for-byte cho input rỗng, partial block, full block và
multi-block. Các NIST vector, edge-size test, big-endian counter test và
round-trip test hiện tại phải tiếp tục PASS.

## 18. Metric tương lai

```text
T_seq = thời gian dedicated sequential implementation
T_p   = thời gian OpenMP implementation với p threads

S(p) = T_seq / T_p
E(p) = S(p) / p
Throughput = Data Size / Encryption Time
```

Throughput sẽ dùng MiB/s. OpenMP chạy với một thread không tự động tương đương
baseline tuần tự vì vẫn có thể chứa runtime, scheduling và barrier overhead.
Baseline speedup chính thức vẫn là implementation tuần tự riêng biệt, trừ khi
methodology sau này định nghĩa khác một cách rõ ràng.

Milestone 2 không đo `T_p`, speedup, efficiency hoặc throughput song song.

## 19. Pseudocode OpenMP đề xuất

Pseudocode sau chỉ nằm trong tài liệu, chưa được thêm vào source:

```cpp
output.resize(input.size());

#pragma omp parallel for schedule(static)
for (std::size_t block_index = 0;
     block_index < block_count;
     ++block_index) {
    const std::size_t offset = block_index * block_size;
    const std::size_t bytes_in_block =
        std::min(block_size, input.size() - offset);
    const CounterBlock counter =
        make_counter(initial_counter,
                     static_cast<std::uint64_t>(block_index));
    const aes::AES128::Block keystream = aes.encrypt_block(counter);

    for (std::size_t byte_index = 0;
         byte_index < bytes_in_block;
         ++byte_index) {
        output[offset + byte_index] = static_cast<std::uint8_t>(
            input[offset + byte_index] ^ keystream[byte_index]);
    }
}
```

## 20. Tệp được tạo và sửa đổi

Tệp được tạo:

- `docs/design/parallelization_analysis.md`;
- `results/reports/milestone_2_report.md`.

Tệp mã nguồn được sửa đổi:

```text
Không có
```

Sequential AES-CTR baseline được giữ nguyên.

## 21. Regression check

Các lệnh đã chạy:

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
```

Các bài kiểm thử AES block, AES-CTR, edge sizes, round trip và big-endian
counter của Milestone 1 vẫn được giữ nguyên.

## 22. Kết luận

Outer loop theo `block_index` có thể song song hóa trực tiếp ở cấp AES-CTR
block. Không tồn tại RAW, WAR, WAW hoặc loop-carried dependency giữa các block.
Counter được tính độc lập, AES state là local và output ranges không chồng lấn.

Đề xuất khởi đầu cho Milestone 3 là block-level OpenMP với
`schedule(static)`, dữ liệu đầu vào/AES/counter/output container dùng chung và
các biến phát sinh theo iteration là private. Correctness phải được xác minh
trước khi bắt đầu benchmark.

```text
Milestone 2 — Parallelization Analysis: PASS
```

Milestone tiếp theo:

```text
Milestone 3 — OpenMP AES-CTR Encryption
```

Hardware description corrected on 2026-10-05 to Intel Core i5-13400F based on user confirmation and local lscpu/procfs verification (10 physical cores, 16 logical CPUs). Original benchmark metadata is preserved unchanged; benchmark values were not modified. See docs/report/report_sources.md.
