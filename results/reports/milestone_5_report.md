# Milestone 5 — Performance Analysis and Visualization

## A. Xác minh dataset

Milestone 5 phân tích trực tiếp dataset chính thức đã được tạo ở Milestone 4.
Benchmark không được chạy lại và raw measurement không bị thay đổi.

| Thuộc tính | Kết quả |
|---|---:|
| Raw measurements | 300 |
| Summary configurations | 30 |
| Measured runs/configuration | 10 |
| Milestone 4 dataset validation | PASS |
| Recalculation vs summary CSV | PASS |
| Sai khác tuyệt đối lớn nhất | `5.00051555719e-10` |
| Sai khác tương đối lớn nhất | `4.79442250631e-09` |

Các metric được tính lại độc lập từ raw CSV gồm mean, median, sample standard
deviation, minimum, maximum, mean/median throughput, speedup và efficiency. Sai
khác cực nhỏ ở trên đến từ biểu diễn số thập phân và nằm trong tolerance.

SHA-256 của raw CSV trước và sau analysis:

```text
915bbc26303860db0e5ae70dbd594eb53100ec8d33b7e0679dbdff53dd5eef19
```

Kết quả:

```text
Raw dataset unchanged: PASS
Summary verification:  PASS
```

V0 dedicated sequential tiếp tục là baseline chính thức. OpenMP một thread là
một configuration V1 riêng và không được dùng thay `T_seq`.

## B. Kết quả runtime chính

Mean runtime, đơn vị milliseconds:

| Data size | V0 | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 MiB | 10.135 | 10.616 | 5.327 | 2.849 | 2.891 | 3.373 |
| 4 MiB | 40.702 | 42.508 | 21.371 | 13.170 | 10.692 | 7.397 |
| 16 MiB | 162.452 | 169.772 | 85.041 | 46.601 | 41.246 | 28.599 |
| 64 MiB | 653.163 | 679.033 | 341.246 | 178.367 | 143.910 | 107.946 |
| 256 MiB | 2597.531 | 2719.261 | 1363.228 | 687.377 | 538.413 | 379.237 |

Với 1 MiB, runtime giảm đến bốn thread rồi tăng nhẹ ở tám thread và tăng rõ
hơn ở mười sáu thread. Với 4–256 MiB, mean runtime tiếp tục giảm đến mười sáu
thread trong phạm vi cấu hình đã đo.

## C. Kết quả speedup chính

Speedup dùng mean V0 cùng data size:

```text
S(p) = mean(T_seq) / mean(T_p)
```

| Data size | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---:|---:|---:|---:|---:|---:|
| 1 MiB | 0.955 | 1.902 | 3.557 | 3.506 | 3.004 |
| 4 MiB | 0.958 | 1.905 | 3.090 | 3.807 | 5.502 |
| 16 MiB | 0.957 | 1.910 | 3.486 | 3.939 | 5.680 |
| 64 MiB | 0.962 | 1.914 | 3.662 | 4.539 | 6.051 |
| 256 MiB | 0.955 | 1.905 | 3.779 | 4.824 | 6.849 |

Có đúng năm configuration speedup nhỏ hơn 1: toàn bộ OpenMP một thread. Không
có speedup lớn hơn thread count; không quan sát superlinear speedup.

## D. Kết quả parallel efficiency chính

Efficiency được tính bằng:

```text
E(p) = S(p) / p
```

| Data size | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---:|---:|---:|---:|---:|---:|
| 1 MiB | 95.47% | 95.12% | 88.93% | 43.83% | 18.78% |
| 4 MiB | 95.75% | 95.23% | 77.26% | 47.58% | 34.39% |
| 16 MiB | 95.69% | 95.51% | 87.15% | 49.23% | 35.50% |
| 64 MiB | 96.19% | 95.70% | 91.55% | 56.73% | 37.82% |
| 256 MiB | 95.52% | 95.27% | 94.47% | 60.31% | 42.81% |

Hai thread giữ efficiency xấp xỉ 95% ở mọi kích thước. Efficiency giảm rõ ở
tám và mười sáu thread. Ví dụ, 256 MiB tăng speedup từ 4.824 lên 6.849 khi tăng
từ 8 lên 16 thread, nhưng efficiency giảm từ 60.31% xuống 42.81%.

## E. Kết quả throughput chính

Mean throughput, đơn vị MiB/s:

| Data size | V0 | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 MiB | 98.675 | 94.201 | 187.717 | 351.890 | 348.885 | 357.204 |
| 4 MiB | 98.279 | 94.103 | 187.177 | 320.172 | 375.933 | 568.429 |
| 16 MiB | 98.491 | 94.244 | 188.145 | 348.404 | 388.198 | 575.515 |
| 64 MiB | 98.009 | 94.252 | 187.555 | 360.225 | 445.796 | 597.452 |
| 256 MiB | 98.555 | 94.144 | 187.798 | 372.585 | 476.173 | 675.723 |

V0 ổn định quanh 98 MiB/s; OpenMP một thread quanh 94 MiB/s. Mean throughput
lớn nhất là 675.723 MiB/s tại 256 MiB/16 thread. Raw throughput lớn nhất của
một sample riêng lẻ là 787.776 MiB/s, không được dùng thay giá trị mean.

Với 1 MiB, OMP 16 có mean per-run throughput nhỉnh hơn OMP 4 dù OMP 4 có mean
runtime thấp hơn. Đây là hệ quả của variability lớn và việc mean throughput là
trung bình của các giá trị nghịch đảo thời gian, không phải bằng chính xác data
size chia mean runtime.

## F. OpenMP một thread overhead

```text
overhead = (T_omp1 - T_seq) / T_seq × 100%
```

| Data size | V0 mean (ms) | OMP 1 mean (ms) | Overhead |
|---:|---:|---:|---:|
| 1 MiB | 10.135 | 10.616 | 4.749% |
| 4 MiB | 40.702 | 42.508 | 4.437% |
| 16 MiB | 162.452 | 169.772 | 4.506% |
| 64 MiB | 653.163 | 679.033 | 3.961% |
| 256 MiB | 2597.531 | 2719.261 | 4.686% |

OpenMP một thread chậm hơn V0 ở mọi data size. Overhead nằm trong khoảng
3.961–4.749% và không giảm đơn điệu theo kích thước; dataset không hỗ trợ kết
luận rằng relative overhead liên tục trở nên không đáng kể khi input tăng.

## G. Độ biến thiên

Coefficient of variation:

```text
CV = sample standard deviation / mean runtime × 100%
```

| Cực trị | Configuration | CV |
|---|---|---:|
| Thấp nhất | OpenMP, 64 MiB, 1 thread | 0.104859% |
| Cao nhất | OpenMP, 1 MiB, 16 threads | 34.987966% |

Các configuration có variability đáng chú ý khác:

| Configuration | CV |
|---|---:|
| OpenMP, 4 MiB, 4 threads | 26.792% |
| OpenMP, 4 MiB, 16 threads | 24.014% |
| OpenMP, 16 MiB, 16 threads | 16.630% |
| OpenMP, 16 MiB, 4 threads | 14.011% |
| OpenMP, 1 MiB, 8 threads | 10.433% |

Không có outlier nào bị xóa. Ở 256 MiB, CV nằm trong 0.114–4.087%, ổn định
hơn rõ rệt so với một số configuration nhỏ và trung bình ở thread count cao.
Variability có thể liên quan đến OS scheduling, frequency/turbo, hybrid-core
placement, background activity hoặc thermal state, nhưng benchmark không đo
trực tiếp các yếu tố này nên không gán nguyên nhân chắc chắn.

## H. Các figure đã tạo

Tất cả figure được xuất PNG ở 300 DPI với axis label, đơn vị, legend và grid:

1. `results/figures/runtime_vs_threads.png`
2. `results/figures/speedup_vs_threads.png`
3. `results/figures/efficiency_vs_threads.png`
4. `results/figures/throughput_vs_threads.png`
5. `results/figures/runtime_vs_data_size.png`
6. `results/figures/speedup_vs_data_size.png`
7. `results/figures/throughput_vs_data_size.png`
8. `results/figures/openmp_1thread_overhead.png`
9. `results/figures/variability_cv.png`

Runtime-versus-threads sử dụng error bar mean ± sample standard deviation.
Speedup-versus-threads có ideal linear reference nhưng không ngụ ý scaling lý
tưởng phải đạt được trong thực tế. Figure data-size sử dụng log2 x-axis và được
ghi nhãn rõ.

## I. Các bảng và artifact phân tích đã tạo

- `results/tables/scalability_summary.csv`
- `results/tables/measurement_variability.csv`
- `results/tables/openmp_1thread_overhead.csv`
- `results/tables/best_observed_by_size.csv`
- `results/tables/performance_summary.md`
- `results/tables/analysis_verification.txt`
- `docs/experiments/performance_analysis.md`
- `scripts/plotting/analyze_performance.py`
- `scripts/plotting/run_analysis.sh`

Chạy lại toàn bộ analysis mà không chạy benchmark:

```bash
./scripts/plotting/run_analysis.sh
```

## J. Các phát hiện chính

1. Toàn bộ 300 raw sample và 30 configuration được xác minh; raw SHA-256 không
   đổi sau analysis.
2. OpenMP một thread tạo overhead 3.961–4.749% so với V0 dedicated sequential.
3. Hai thread đạt khoảng 1.90x speedup và khoảng 95% efficiency ở mọi data size.
4. Mọi multi-thread speedup đều sub-linear; không có superlinear result.
5. 1 MiB đạt minimum mean runtime ở bốn thread; tám và mười sáu thread không
   cải thiện runtime này.
6. Ở mười sáu thread, speedup tăng từ 3.004 tại 1 MiB lên 6.849 tại 256 MiB,
   cho thấy input lớn sử dụng high thread count hiệu quả hơn.
7. Mean throughput lớn nhất là 675.723 MiB/s ở 256 MiB/16 threads.
8. Efficiency vẫn giảm khi thread count cao: tại 256 MiB, 16-thread efficiency
   chỉ là 42.81% dù speedup tuyệt đối tiếp tục tăng.
9. Một số small/medium high-thread configurations có variability lớn; CV cao
   nhất là 34.988% ở 1 MiB/16 threads.

## K. Diễn giải scalability

Thí nghiệm là strong-scaling style: với mỗi đường data size, tổng workload được
giữ cố định khi thread count tăng. Việc sweep nhiều data size không biến đây
thành weak-scaling experiment vì workload trên mỗi thread không được chủ động
giữ cố định.

Scaling bắt đầu diminishing ở vị trí khác nhau:

- 1 MiB: lợi ích dừng sau bốn thread; tám và mười sáu thread làm mean runtime
  tăng;
- 4–256 MiB: runtime vẫn giảm đến mười sáu thread, nhưng efficiency giảm khi
  thread count tăng nên lợi ích không tỷ lệ với số worker;
- input lớn giữ efficiency high-thread tốt hơn, nhưng 16-thread efficiency vẫn
  dưới 50% ở tất cả data size.

Best observed mean-runtime configuration là bốn thread cho 1 MiB và mười sáu
thread cho 4–256 MiB trong dataset này. Đây là mô tả kết quả quan sát, không
phải tuyên bố một thread count tối ưu phổ quát.

Theo Amdahl's Law:

```text
S(p) = 1 / ((1 - f) + f/p)
```

phần không song song và overhead giới hạn speedup khi `p` tăng. Không fit `f`
vì hệ thống thực còn chịu parallel-region cost, scheduling, cache/memory,
heterogeneous cores, frequency và finite workload. File I/O không nằm trong
speedup được báo cáo.

## L. Diễn giải bottleneck

Measured evidence:

- OpenMP 1 thread luôn chậm hơn V0;
- mọi speedup đều sub-linear;
- efficiency giảm rõ ở thread count cao;
- 1 MiB không cải thiện sau bốn thread; và
- một số high-thread configuration có CV lớn.

Technical hypotheses phù hợp với evidence trên gồm chi phí tạo team/parallel
region, implicit barrier, scheduling, cache hoặc memory contention, hybrid
P/E cores, SMT, frequency scaling, thermal behavior và lượng công việc hữu hạn
trên mỗi thread. Benchmark không thu hardware counter, bandwidth, affinity,
power hay temperature; do đó không thể khẳng định một yếu tố cụ thể là
bottleneck chính.

## M. Giới hạn

- CPU dùng kiến trúc hybrid P-core/E-core với core capability không đồng nhất.
- Thread affinity và exact worker placement không được điều khiển rõ ràng.
- CPU frequency và turbo không được khóa hoặc ghi theo từng run.
- Thermal state không được kiểm soát.
- Background OS activity không được cô lập.
- Run order cố định thay vì randomized.
- Chỉ có 10 measured samples cho mỗi configuration.
- Chỉ một máy, compiler configuration và OpenMP schedule được đo.
- File I/O và key expansion nằm ngoài timed region.

Máy có 10 physical cores và 16 logical processors; 16 worker không đồng nghĩa
16 core giống nhau. Vì affinity không được ghi, không thể kết luận thread cụ thể
đã chạy trên P-core hay E-core, cũng không thể quy anomaly cụ thể cho E-core.

## N. Build regression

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
CTest:     PASS — 2/2 tests
```

Hai test gồm sequential AES correctness và OpenMP AES correctness. Không có
thay đổi nào đối với AES hoặc OpenMP implementation trong milestone này.

## O. Kết quả milestone

```text
Milestone 5 — Performance Analysis and Visualization: PASS
```

Điều kiện PASS đã đạt:

- raw dataset giữ nguyên;
- summary metrics được tính lại và xác minh;
- đủ bảy required plots và hai optional plots;
- đủ bốn required derived tables;
- kết luận chỉ dựa trên actual measurements;
- unexpected/non-monotonic results và variability không bị che giấu; và
- build cùng toàn bộ regression tests PASS.

## P. Milestone tiếp theo

```text
Milestone 6 — Image Demonstration and End-to-End Validation
```

Hardware description corrected on 2026-10-05 to Intel Core i5-13400F based on user confirmation and local lscpu/procfs verification (10 physical cores, 16 logical CPUs). Original benchmark metadata is preserved unchanged; benchmark values were not modified. See docs/report/report_sources.md.
