# Milestone 4 — Benchmark Framework

## 1. Kết quả tổng quan

Milestone 4 đã hoàn thành framework benchmark tái lập cho V0 Sequential và V1
OpenMP AES-128-CTR, đồng thời thực thi đầy đủ ma trận đo chính thức.

```text
Milestone 4 — Benchmark Framework: PASS
```

Kết quả chính:

- Release build và toàn bộ regression tests PASS;
- correctness V0/V1 được kiểm tra trước mỗi data size;
- đầy đủ 5 data sizes, 5 OpenMP thread counts;
- 2 warm-up và 10 measured runs cho mỗi configuration;
- 300 raw samples được ghi;
- 30 configuration summaries được tạo;
- metadata môi trường được ghi nhận;
- dataset validation PASS; và
- không có configuration thiếu, duplicate run hoặc giá trị timing không hợp lệ.

Milestone này chỉ thu thập, tổng hợp và xác minh dữ liệu. Chưa đưa ra kết luận
scalability, optimal thread count hoặc visualization cuối cùng.

## 2. Benchmark design

### Implementations

```text
V0 — aes_ctr_encrypt_sequential()
V1 — aes_ctr_encrypt_openmp()
```

V0 là baseline `T_seq`. OpenMP 1 thread được giữ là một configuration V1 riêng,
không thay thế V0.

### Data sizes

```text
1 MiB
4 MiB
16 MiB
64 MiB
256 MiB
```

### OpenMP thread counts

```text
1, 2, 4, 8, 16
```

### Repetitions

```text
Warm-up runs per configuration:  2
Measured runs per configuration: 10
```

Warm-up runs không được ghi vào raw CSV.

### Schedule

```text
schedule(static)
```

### Run order

Với mỗi data size:

```text
Sequential
OpenMP 1
OpenMP 2
OpenMP 4
OpenMP 8
OpenMP 16
```

## 3. Configuration matrix đã thực thi

| Data size | Sequential | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 MiB | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 4 MiB | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 16 MiB | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 64 MiB | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 256 MiB | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

Tổng cộng:

```text
5 sequential configurations
25 OpenMP configurations
30 total configurations
10 measured runs per configuration
300 measured samples
```

Không có data size hoặc thread count nào bị loại bỏ.

## 4. Input generation

Input được tạo hoàn toàn trong RAM bằng deterministic 32-bit linear
congruential generator với seed cố định, kết hợp cùng byte thấp của index:

```text
state_0 = 0x6d2b79f5
state_i = state_(i-1) * 1664525 + 1013904223  (mod 2^32)
byte_i  = high_byte(state_i) XOR low_byte(i)
```

Generator reset cùng seed cho mỗi data size. Input allocation và generation
nằm ngoài timed region. Benchmark không đọc image hoặc binary input từ disk.

## 5. Timing methodology

Timing sử dụng:

```cpp
std::chrono::steady_clock
```

### Bên trong timed region

- đúng một lời gọi AES-CTR transform;
- counter generation;
- AES-128 software block encryption;
- XOR input/keystream;
- với V1: parallel-region entry, team/runtime setup, work sharing, barrier và
  parallel-region exit.

### Bên ngoài timed region

- input generation và allocation;
- output/reference allocation;
- AES object construction và key expansion;
- correctness comparison;
- warm-up sample storage;
- checksum consumption;
- CSV/console output; và
- toàn bộ file I/O.

`output` được cấp phát đúng kích thước trước timing. Hai transform vẫn gọi
`resize(input.size())`, nhưng vì size/capacity đã đủ nên không reallocate. Chi
phí kiểm tra `resize()` vẫn nằm trong cả hai timing paths.

## 6. Correctness prerequisite

Trước khi đo mỗi data size, framework:

1. tạo một sequential reference ciphertext;
2. tạo OpenMP ciphertext với requested threads `1, 2, 4, 8, 16`;
3. so sánh byte-for-byte với reference; và
4. chỉ bắt đầu warm-up/measurement nếu tất cả giống nhau.

Kết quả:

| Data size | Sequential/OpenMP verification |
|---:|---|
| 1 MiB | PASS |
| 4 MiB | PASS |
| 16 MiB | PASS |
| 64 MiB | PASS |
| 256 MiB | PASS |

Không có performance sample nào được thu thập cho ciphertext sai.

## 7. Dead-code elimination protection

Sau mỗi transform và ngoài timed region, một số byte ciphertext được trộn vào
checksum accumulator. Accumulator được in và ghi vào metadata. Toàn bộ output
cũng được quan sát trong correctness comparisons trước measurements.

Không có checksum hoặc byte comparison tốn kém bên trong timed region.

## 8. Raw CSV

Đường dẫn:

```text
benchmarks/raw/aes_benchmark_raw.csv
```

Kích thước dataset:

```text
Data rows: 300
File lines including header: 301
```

Columns:

```text
implementation
data_size_bytes
data_size_mib
aes_blocks
threads_requested
threads_actual
run
time_ms
throughput_mib_s
```

V0 dùng quy ước:

```text
threads_requested = 0
threads_actual    = 0
```

để không ngụ ý sequential tương đương OpenMP một thread.

## 9. Summary CSV

Đường dẫn:

```text
benchmarks/summary/aes_benchmark_summary.csv
```

Kích thước:

```text
Configurations: 30
File lines including header: 31
Samples per configuration: 10
```

Statistics:

```text
count
mean_time_ms
median_time_ms
stddev_time_ms
min_time_ms
max_time_ms
mean_throughput_mib_s
median_throughput_mib_s
speedup_vs_seq
parallel_efficiency
```

Standard deviation là sample standard deviation với mẫu số `N - 1`. Không có
outlier nào bị tự động xóa; mọi measured sample hợp lệ được giữ lại.

Speedup dùng mean V0 cùng data size:

```text
S(p) = mean(T_seq) / mean(T_p)
```

Efficiency dùng actual team size:

```text
E(p) = S(p) / p_actual
```

Các trường này được tính để chuẩn bị cho Milestone 5, không được diễn giải
thành kết luận hiệu năng trong báo cáo hiện tại.

## 10. Dataset validation

Validation report:

```text
benchmarks/summary/dataset_validation.txt
```

Kết quả thực tế:

```text
status=PASS
expected_rows=300
actual_rows=300
expected_configurations=30
actual_configurations=30
measured_runs_per_configuration=10
missing_or_invalid_issue_count=0
duplicate_runs=0
invalid_times=0
invalid_throughput=0
```

Validator cũng kiểm tra:

- đủ run indices `1..10`;
- AES block count phù hợp data size;
- MiB/byte relationship chính xác;
- actual thread count hợp lệ và ổn định;
- throughput khớp công thức size/time; và
- không có implementation/configuration ngoài ma trận.

## 11. Metadata môi trường

Đường dẫn:

```text
benchmarks/raw/benchmark_metadata.json
```

Giá trị thực nghiệm (mô hình CPU đã được đối chiếu với người dùng và hệ thống cục bộ; metadata gốc được bảo toàn):

| Thuộc tính | Giá trị |
|---|---|
| Timestamp UTC | 2026-09-23T16:09:33Z |
| CPU | 13th Gen Intel Core i5-13400F |
| Logical processors | 16 |
| Compiler | GNU 13.3.0 |
| CMake | 3.28.3 |
| C++ standard | C++17 |
| OpenMP | 4.5 (`_OPENMP=201511`) |
| OpenMP max threads | 16 |
| OpenMP dynamic | false |
| OpenMP thread limit | 2147483647 |
| Build type | Release |
| Schedule | static |
| `OMP_NUM_THREADS` | unset |
| `OMP_PROC_BIND` | unset |
| `OMP_PLACES` | unset |

Compiler flags:

```text
-O3 -DNDEBUG -std=c++17 -Wall -Wextra -Wpedantic -fopenmp
```

Xác minh:

```text
-march=native:     NO
-maes:             NO
AES-NI intrinsics: NO
```

Affinity không được framework tự động thay đổi.

## 12. Kiểm tra thủ công raw data

Các hàng sau đã được kiểm tra trực tiếp:

| Configuration | Run | Time (ms) | Throughput (MiB/s) | Valid |
|---|---:|---:|---:|---|
| Sequential 1 MiB | 1 | 10.172620 | 98.303092 | PASS |
| OpenMP 1 MiB / 1 thread | 1 | 10.564018 | 94.660952 | PASS |
| OpenMP 16 MiB / 4 threads | 1 | 42.968227 | 372.368169 | PASS |
| Sequential 256 MiB | 1 | 2598.441823 | 98.520582 | PASS |
| OpenMP 256 MiB / 16 threads | 1 | 360.008255 | 711.094805 | PASS |

Tất cả đều có `time_ms > 0`, `throughput_mib_s > 0`, run index hợp lệ và actual
thread count hợp lệ.

## 13. Basic dataset range

Các khoảng quan sát trên toàn bộ 300 raw samples:

```text
Minimum measured time:       1.357004 ms
Maximum measured time:    2737.615050 ms
Minimum throughput:          93.185477 MiB/s
Maximum throughput:         787.775691 MiB/s
```

Đây chỉ là descriptive range để phát hiện giá trị hỏng hoặc sai đơn vị. Không
dùng các cực trị này để kết luận scalability hay cấu hình tối ưu.

## 14. Các tệp được tạo

| Tệp | Vai trò |
|---|---|
| `apps/benchmark.cpp` | Benchmark executor và metadata writer |
| `scripts/benchmark/run_benchmark.sh` | Fail-fast orchestration |
| `scripts/benchmark/summarize_benchmark.py` | Validation và summary statistics |
| `docs/experiments/benchmark_methodology.md` | Methodology tái lập |
| `benchmarks/raw/aes_benchmark_raw.csv` | 300 raw measurements |
| `benchmarks/raw/benchmark_metadata.json` | Môi trường và configuration |
| `benchmarks/summary/aes_benchmark_summary.csv` | 30 configuration summaries |
| `benchmarks/summary/dataset_validation.txt` | Validation report |
| `results/reports/milestone_4_report.md` | Báo cáo Milestone 4 |

## 15. Các tệp được sửa đổi

| Tệp | Thay đổi |
|---|---|
| `CMakeLists.txt` | Thêm target `aes_benchmark` và build metadata |
| `.gitignore` | Cho phép theo dõi các artifact benchmark chuẩn |
| `README.md` | Hướng dẫn build, benchmark và tái tạo dữ liệu |
| `apps/main.cpp` | Cập nhật project status lên Milestone 4 |

AES, CTR tuần tự và CTR OpenMP không bị thay đổi.

## 16. Reproducibility

Lệnh duy nhất để tái tạo dataset:

```bash
./scripts/benchmark/run_benchmark.sh
```

Script dùng `set -euo pipefail` và dừng ngay nếu configure, build, CTest,
benchmark hoặc summary/validation thất bại.

Thứ tự script:

```text
Configure Release
→ Build
→ CTest
→ aes_benchmark
→ summarize_benchmark.py
→ dataset validation
```

Các giá trị mặc định `2` warm-up và `10` measured runs có thể được override qua
`WARMUP_RUNS` và `MEASURED_RUNS`, nhưng dataset chính thức này sử dụng mặc định.

## 17. Regression và build status

```text
Configure: PASS
Build:     PASS
CTest:     PASS — 2/2 tests
Warnings:  none
```

Correctness trong benchmark:

```text
Sequential/OpenMP verification before benchmark: PASS
```

## 18. Known limitations

- Background OS activity có thể ảnh hưởng từng sample.
- Hybrid P-core/E-core scheduling không được cố định.
- CPU frequency scaling, turbo và thermal state không được kiểm soát.
- Thread affinity chưa được thiết lập tường minh.
- Cache state chịu ảnh hưởng của warm-up và configuration trước đó.
- Run order cố định thay vì randomized.
- V1 tạo parallel region mới cho mỗi transform.

Những yếu tố này được ghi nhận để xem xét trong Milestone 5. Không tự động xóa
outlier hoặc chạy affinity experiments ở Milestone 4.

## 19. Kết luận

Benchmark executable hoạt động, correctness tests vẫn PASS, warm-up và repeated
measurements đã được thực thi đầy đủ. Raw CSV, metadata, summary CSV và
validation report đều được tạo từ số đo thực tế. Dataset đầy đủ và hợp lệ để
chuyển sang giai đoạn phân tích.

```text
Milestone 4 — Benchmark Framework: PASS
```

Milestone tiếp theo:

```text
Milestone 5 — Performance Analysis and Visualization
```

Hardware description corrected on 2026-10-05 to Intel Core i5-13400F based on user confirmation and local lscpu/procfs verification (10 physical cores, 16 logical CPUs). Original benchmark metadata is preserved unchanged; benchmark values were not modified. See docs/report/report_sources.md.
