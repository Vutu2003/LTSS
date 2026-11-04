# CHƯƠNG 1. GIỚI THIỆU

## 1.1 Bối cảnh

CPU đa lõi cho phép nhiều thread thực thi đồng thời, nhưng mức tăng tốc phụ thuộc cách phân rã công việc và các phụ thuộc dữ liệu. Một vòng lặp dài chỉ có thể phân phối an toàn khi các iterations không sử dụng kết quả chưa hoàn thành của nhau và không ghi chồng lấn. Vì vậy, đánh giá một chương trình song song cần đồng thời xem xét correctness, chi phí runtime và khả năng mở rộng theo số thread.

AES-128 ở chế độ CTR là workload phù hợp để khảo sát vấn đề này. Mỗi khối dữ liệu sử dụng một bộ đếm riêng để tạo dòng khóa; khối sau không cần ciphertext của khối trước. Đề tài khai thác tính độc lập đó bằng OpenMP trong mô hình bộ nhớ chia sẻ. Công việc AES bên trong một khối được giữ nguyên, còn tập các khối được phân phối cho các thread của CPU.

Ảnh RGB cung cấp một đầu vào thực để kiểm chứng đường xử lý. Ảnh waterfall.jpg được decode JPEG rồi lưu thành PNG RGB trung gian; dữ liệu đưa vào thuật toán là một byte stream; việc song song hóa vẫn dựa trên khối AES-CTR, không phụ thuộc chiều rộng ảnh, hàng ảnh hoặc kênh màu. Demo bổ sung bằng chứng khôi phục dữ liệu chính xác, còn khả năng tăng tốc được đánh giá bằng benchmark với nhiều kích thước và số thread.

## 1.2 Bài toán nghiên cứu

Câu hỏi nghiên cứu là: liệu AES-CTR có thể khai thác thread-level parallelism bằng OpenMP trên CPU đa lõi, và hiệu năng thay đổi như thế nào khi tăng workload và số thread? Báo cáo đối chiếu bản tuần tự chuyên biệt V0 với bản OpenMP V1 sử dụng cùng lõi AES-128 và cùng cách tạo counter.

Bài toán có hai yêu cầu. Thứ nhất, ciphertext của V1 phải bằng V0 byte-for-byte ở mọi thread count được kiểm tra; tăng tốc không được đánh đổi bằng sai khác kết quả. Thứ hai, lợi ích của OpenMP phải được định lượng bằng runtime, speedup, parallel efficiency và throughput, với baseline và ranh giới đo rõ ràng.

Một cấu hình hoàn thành nhanh hơn chưa đủ để kết luận scaling tốt. Khi số thread tăng gấp đôi, runtime có thể giảm nhưng speedup tăng ít hơn hai lần; parallel efficiency khi đó giảm. Báo cáo giữ cả overhead OpenMP một thread ở phần lớn kích thước, lợi ích nhỏ khi tăng từ bốn lên tám thread ở 4 MiB và độ biến thiên cao ở một số cấu hình, để xác định phạm vi hữu ích của parallelism.

## 1.3 Mục tiêu

- Xây dựng sequential baseline AES-128-CTR đúng theo các véc-tơ kiểm thử NIST.
- Phân tích data dependency và xác định vòng lặp block_index có thể song song hóa.
- Triển khai OpenMP với phân loại shared/private tường minh và miền ghi độc lập.
- Kiểm tra correctness bằng so sánh V0/V1, determinism và round trip trên nhiều thread count.
- Benchmark runtime và scalability theo workload; minh họa khôi phục chính xác ảnh RGB.

## 1.4 Phạm vi

Thí nghiệm giới hạn ở CPU Intel Core i5-13400F, C++17, OpenMP 4.5 và AES-128 CTR mode. AES được hiện thực bằng phần mềm. Không sử dụng GPU, MPI, AES-NI, SIMD AES tường minh hoặc distributed computing trong thí nghiệm chính.

Kết quả hiệu năng mô tả phần tính toán AES-CTR; file I/O và decode/encode ảnh không thuộc vùng benchmark. CTR trong demo không cung cấp xác thực; khóa và counter cố định phục vụ kiểm thử xác định, không đại diện một hệ thống quản lý khóa sản xuất. Các kết luận về số thread chỉ áp dụng cho bộ dữ liệu và môi trường đã đo.

# CHƯƠNG 2. CƠ SỞ THUẬT TOÁN VÀ PHÂN TÍCH SONG SONG

## 2.1 AES-128 và đơn vị tính toán

AES-128 nhận một block 128 bit, tương đương 16 byte, và tạo một block đầu ra 16 byte dưới khóa 128 bit. Thuật toán có 10 rounds; các phép SubBytes, ShiftRows, MixColumns và AddRoundKey biến đổi trạng thái trong mỗi block [1]. Trong đề tài, phép AES_K(Counter_i) được xem là một computation tuần tự trên một block; không phân phối các rounds hoặc transformations bên trong AES cho các thread.

Khóa được mở rộng một lần trước transform. Hàm encrypt_block() chỉ đọc expanded key và dùng trạng thái cục bộ cho từng lời gọi. Những lời gọi trên các counter khác nhau vì vậy không chia sẻ trạng thái AES mutable. Đây là điều kiện để nhiều thread sử dụng chung một đối tượng AES đã khởi tạo.

Phân biệt block và iteration có ý nghĩa trực tiếp: một block AES luôn có 16 byte, còn iteration cuối của CTR có thể chỉ XOR số byte còn lại của input. Phần AES vẫn tạo đủ một block dòng khóa. Tính chất này cho phép giữ một vòng lặp theo chỉ số block thống nhất cho dữ liệu nhị phân và dữ liệu RGB.

## 2.2 CTR mode và tính độc lập giữa các block

Với chỉ số block i, chương trình tính counter bằng bộ đếm ban đầu cộng trực tiếp chỉ số. Counter được hiểu là số nguyên 128 bit big-endian; phép cộng truyền carry từ byte thấp lên byte cao. Ba bước xử lý là:

EQ: Counterᵢ = Counter₀ + i   (mod 2¹²⁸)
EQ: Sᵢ = AES_K(Counterᵢ)
EQ: Cᵢ = Pᵢ ⊕ Sᵢ

Trong đó P_i là plaintext, S_i là keystream và C_i là ciphertext. Giải mã dùng cùng computation AES và phép XOR:

EQ: Pᵢ = Cᵢ ⊕ Sᵢ

Điểm quyết định đối với parallel computing là xử lý block i không sử dụng output của block i−1. Hàm make_counter(initial_counter, block_index) tạo một counter cục bộ từ chỉ số; chương trình không tăng một shared counter qua các iterations. Vì vậy block có thể được thực thi khác thứ tự mà vẫn sinh cùng keystream và ghi đúng vị trí.

CTR không cần padding. Với khối cuối có n < 16 byte, chỉ n byte đầu của keystream được XOR; chiều dài output luôn bằng input. Mã hóa và giải mã có cùng cách phân rã block, nên lập luận song song áp dụng cho cả hai chiều. NIST SP 800-38A xác định CTR và khả năng xử lý các counter độc lập [2].

Sự độc lập tính toán không loại bỏ điều kiện bảo mật của counter: dưới cùng khóa, các block counter dùng cho các thông điệp độc lập phải không lặp lại. Báo cáo khảo sát correctness và hiệu năng của transform hiện có; việc dùng khóa/counter cố định chỉ phục vụ thí nghiệm xác định.

## 2.3 Data dependency và miền ghi

Gọi N là số byte đầu vào. Số iterations bằng ceil(N/16); iteration i chỉ ghi miền:

EQ: Iᵢ = [16i, min(16i + 15, N − 1)]

Nếu i < j thì điểm cuối của I_i nhỏ hơn điểm đầu của I_j. Khối cuối một phần chỉ làm miền cuối ngắn hơn, không tạo chồng lấn. Input, expanded key và initial counter không bị sửa trong vòng lặp; các counter và keystream được tạo cục bộ.

**RAW — không có:** iteration không đọc output do iteration khác tạo. Các lần đọc chỉ sử dụng input, khóa bất biến và counter riêng của block đang xử lý.

**WAR — không có:** iteration không ghi đè dữ liệu nguồn mà iteration khác sẽ đọc. Trong benchmark, input và output là các bộ đệm tách biệt; khóa và initial counter chỉ đọc.

**WAW — không có:** hai iterations khác nhau ghi vào hai miền output không giao nhau. Container output được cấp phát trước vùng parallel, không resize hoặc push_back trong hot loop.

**Loop-carried dependency — không có:** counter của block i suy ra trực tiếp từ i, không chờ counter hoặc ciphertext của block trước. Thứ tự hoàn thành không ảnh hưởng ciphertext cuối.

Do đó computational hot loop không cần mutex, lock, critical hoặc atomic. Điều kiện an toàn là bảo toàn tính bất biến của dữ liệu nguồn, trạng thái cục bộ của AES và quyền sở hữu miền ghi. Nếu thay counter cục bộ bằng một bộ đếm dùng chung được cập nhật sau mỗi block, lập luận trên không còn áp dụng.

Các barrier của OpenMP vẫn tồn tại để hoàn thành work sharing và kết thúc vùng parallel. Chúng đồng bộ team theo vùng, không phải khóa từng block. Phân biệt này giúp tránh hiểu nhầm rằng không có synchronization primitive trong hot loop đồng nghĩa không có bất kỳ chi phí đồng bộ runtime nào.

## 2.4 Parallel decomposition

Parallel dimension của đề tài là block_index. Mỗi iteration thực hiện một computation AES-CTR độc lập 16 byte, ngoại trừ phần XOR ngắn hơn ở khối cuối. Hình 2.1 minh họa phân phối các block liên tiếp cho bốn thread bằng lịch tĩnh; đây là mô hình chỉ số, không phải bản ghi vị trí core khi benchmark.

![Hình 2.1. Phân phối các block CTR độc lập cho thread](docs/report/assets/openmp_block_distribution.png){width=15.5}

Các thread đọc cùng byte stream và khóa, nhưng chỉ ghi phần output tương ứng các block được giao. Không có bước ghép ciphertext sau tính toán: vị trí output đã được xác định bởi chỉ số block. Ảnh RGB cũng sử dụng cách phân rã này; OpenMP không phân phối hàng ảnh, pixel hoặc R/G/B channels.

So sánh rút gọn dưới đây giữ cùng thân computation; sự thay đổi nằm ở work sharing. Cấu trúc team đầy đủ và dữ liệu chia sẻ được trình bày ở Chương 3.

CODE:
// V0: sequential baseline
for (std::size_t block_index = 0;
     block_index < block_count; ++block_index) {
    // Counter riêng, AES(counter), XOR miền output riêng.
}
// V1: bên trong OpenMP parallel region
#pragma omp for schedule(static)
for (std::size_t block_index = 0;
     block_index < block_count; ++block_index) {
    // Cùng computation của V0.
}

Phân rã theo block giữ nguyên thuật toán và độ dài output. Lợi ích hiệu năng phụ thuộc lượng công việc được giao cho mỗi thread và chi phí của vùng parallel; không thể suy ra speedup chỉ từ việc vòng lặp không có phụ thuộc. Chương 4 sử dụng các phép đo để đánh giá giới hạn đó.

# CHƯƠNG 3. TRIỂN KHAI OPENMP

## 3.1 Tạo team và ghi nhận số thread

Đối chiếu src/crypto/aes_ctr_openmp.cpp cho thấy V1 dùng một parallel region tường minh, một single region ghi kích thước team và một work-sharing loop. Cấu trúc rút gọn giữ nguyên những construct/API xuất hiện trong code:

CODE:
#pragma omp parallel num_threads(thread_count) default(none) \
    shared(input, output, aes, initial_counter, \
           block_count, block_size, actual_team_size)
{
    #pragma omp single
    actual_team_size = omp_get_num_threads();
    #pragma omp for schedule(static)
    for (std::size_t block_index = 0;
         block_index < block_count; ++block_index) {
        // Tạo counter và keystream cục bộ;
        // XOR vào miền output của block_index.
    }
}

**#pragma omp parallel** tạo một OpenMP team. Mỗi thread đi vào region, sau đó tham gia vòng lặp xử lý block. Bản V0 không tạo team và không liên kết runtime OpenMP. Đây là khác biệt thực thi giữa baseline và V1; lõi AES và phép tính counter được dùng chung về mặt thuật toán.

**num_threads(thread_count)** yêu cầu kích thước team cho từng lời gọi. Các mức 1, 2, 4, 8 và 16 là biến độc lập để quan sát scalability. Đây là yêu cầu đối với runtime, không phải bảo đảm vô điều kiện về số thread thực tế. CSV ghi riêng threads_requested và threads_actual; dữ liệu hiện có xác nhận hai giá trị trùng nhau ở mọi cấu hình OpenMP.

**#pragma omp single** chỉ cho một thread ghi actual_team_size. **omp_get_num_threads()** trả về số thread của current team ở vị trí lời gọi này. API phục vụ ghi nhận và xác minh cấu hình, không phân phối computation. single có barrier ngầm do code không dùng nowait; các thread sau đó cùng tiếp tục đến work-sharing loop.

Trong benchmark, team size của từng lượt đo được đối chiếu với warm-up; chương trình dừng nếu kích thước team thay đổi trong cùng cấu hình. Vì vậy số thread dùng để tính efficiency là số thực tế ghi nhận, không chỉ là tham số yêu cầu. Cấu trúc này cho phép diễn giải performance cùng với cấu hình đã được kiểm tra.

## 3.2 default(none), shared/private và race condition

**default(none)** buộc các biến không có data-sharing attribute xác định sẵn phải được khai báo rõ trong region. Trong code, những dữ liệu từ bên ngoài được nêu trong shared(...); loop variable và các biến tự động khai báo bên trong iteration có phạm vi riêng. Vai trò của clause này là làm quyền truy cập dữ liệu tường minh và hỗ trợ correctness, không trực tiếp tạo thêm speedup.

TABLECAP: Bảng 3.1. Quyền truy cập dữ liệu trong vùng OpenMP
| Variable/Data | Scope | Reason |
|---|---|---|
| input | shared, read-only | Các thread chỉ đọc byte nguồn |
| aes / expanded key | shared, read-only | encrypt_block() không sửa lịch khóa |
| initial_counter | shared, read-only | Mỗi block tạo counter cục bộ |
| output | shared | Cấp phát trước; iterations ghi miền rời nhau |
| block_count, block_size | shared, read-only | Cận vòng lặp và kích thước block cố định |
| actual_team_size | shared | Một thread ghi trong single region |
| block_index, offset | private | Thuộc iteration đang xử lý |
| counter, keystream | private | Tạo riêng cho mỗi block |
| bytes_in_block, byte_index | private | Kiểm soát miền XOR của iteration |
| AES local state | private per call | Không có trạng thái mutable dùng chung |

Output là một container dùng chung, nhưng quyền ghi được tách theo chỉ số. Không cần sao chép toàn bộ output cho từng thread hoặc khóa trước mỗi phép ghi. Không có overlapping write và không có loop-carried dependency, vì vậy hot loop không dùng synchronization primitive để bảo vệ từng block.

Tính an toàn của expanded key được đối chiếu từ thân encrypt_block(): hàm chỉ đọc round_keys_ và tạo state cục bộ. Khai báo const hỗ trợ giao diện, còn việc kiểm tra truy cập thực tế mới xác nhận không có trạng thái mutable bị chia sẻ. Lập luận này áp dụng cho những lời gọi AES đồng thời của V1.

## 3.3 Work sharing và lựa chọn schedule(static)

**#pragma omp for** phân chia iteration space của vòng block_index cho các thread trong team đã tạo. Mỗi iteration thực hiện counter generation, một AES block encryption và tối đa 16 phép XOR. Đây chính là cơ chế song song hóa của project; single và các API ghi nhận team size chỉ hỗ trợ điều khiển/quan sát thực thi.

**schedule(static)** không chỉ định chunk size. OpenMP chia iteration space thành những phần gần bằng nhau, tối đa một chunk cho mỗi thread; chi tiết kích thước chunk phụ thuộc implementation [3]. Số block được biết trước, mỗi full block có cùng mười rounds AES và 16 byte XOR. Chỉ khối cuối có thể xử lý ít byte XOR hơn, nên workload theo block gần đồng đều.

Lựa chọn static dựa trên sự đều đặn đó: phân phối công việc đơn giản và không cần thread liên tục xin thêm chunk trong lúc xử lý. Tài liệu Intel lưu ý dynamic scheduling có thể hỗ trợ workload không đều nhưng làm tăng scheduling overhead, đặc biệt khi chunk nhỏ [4, 5]. Đề tài chỉ đo static; không có thí nghiệm static-versus-dynamic và không kết luận dynamic luôn chậm hơn.

Số iterations gần bằng nhau không bảo đảm thời điểm hoàn thành bằng nhau trên CPU có năng lực worker khác nhau. Static giải quyết phân phối lượng công việc theo chỉ số, không tự cân bằng tốc độ của P-core, E-core hoặc các logical thread chia sẻ cùng lõi. Thread placement chưa được kiểm soát trong dataset này.

Code không dùng nowait ở omp for, nên có barrier ngầm sau work sharing. Parallel region cũng phải hoàn thành trước khi transform trả về. Do đó output đã đầy đủ khi caller so sánh ciphertext. Chi phí vào/ra region, work sharing và các barrier thuộc thời gian của V1; không được bỏ khỏi diễn giải overhead.

Tóm tắt đường thực thi: OpenMP tạo team; omp for phân phối block_index; mỗi iteration xử lý một block độc lập; static phân phối lượng công việc gần bằng nhau; các thread ghi miền output riêng. Core AES-CTR computation được giữ nguyên, nên correctness có thể đối chiếu trực tiếp với V0.

## 3.4 Kiểm chứng correctness

Bằng chứng đúng đắn kết hợp known-answer tests với so sánh các phiên bản và kiểm tra khứ hồi. Các kết quả dưới đây lấy từ lần chạy lại project ngày 04/11/2026: build Release, 3/3 CTest targets đạt và artifact ảnh waterfall được kiểm chứng độc lập. Việc biên tập báo cáo sử dụng các kết quả đã ghi, không chạy lại benchmark.

TABLECAP: Bảng 3.2. Tổng hợp bằng chứng correctness
| Phép kiểm tra | Kết quả đã xác minh |
|---|---|
| NIST AES block KAT / CTR KAT | PASS theo SP 800-38A F.1.1 / F.5.1 |
| Kích thước biên và carry counter | PASS, gồm input rỗng và partial block |
| V0 / V1 byte-for-byte | PASS ở 1, 2, 4, 8, 16 thread |
| Determinism và round trip | PASS khi lặp cấu hình và khôi phục input |
| CTest | PASS, 3/3 test targets |
| RGB recovery | 0 byte/pixel sai; MSE 0; PSNR infinity |

Known-answer tests đối chiếu thuật toán với output độc lập do NIST công bố [2]. So sánh V0/V1 kiểm tra rằng thay đổi thứ tự và phân phối iterations không làm thay đổi ciphertext. Determinism kiểm tra kết quả lặp lại; round trip xác nhận phép XOR CTR khôi phục byte nguồn. Các nhóm kiểm tra bổ sung cho nhau thay vì chỉ dựa vào hình ảnh recovered nhìn giống original.

Trước ma trận benchmark, mỗi kích thước dữ liệu được mã hóa bằng V0 rồi đối chiếu V1 ở năm thread count. Framework dừng khi có mismatch, nên dữ liệu performance hiện có đi kèm prerequisite correctness. Kết luận trong phạm vi các cấu hình đã kiểm tra là: sequential ciphertext bằng OpenMP ciphertext byte-for-byte.

# CHƯƠNG 4. THỰC NGHIỆM VÀ PHÂN TÍCH HIỆU NĂNG

## 4.1 Môi trường, phương pháp đo và metrics

Máy benchmark là Intel Core i5-13400F: 10 physical cores gồm 6 P-core và 4 E-core, tổng cộng 16 hardware threads theo Intel official specification [6]. Kiểm tra cục bộ lscpu/procfs xác nhận model, 10 lõi và 16 logical CPUs. Hệ điều hành là Ubuntu Linux; metadata của lần chạy mới ghi GNU/G++ 15.2.0, CMake 4.4.4, C++17 và OpenMP 4.5 (_OPENMP=201511). Bộ dữ liệu hoàn tất ngày 04/11/2026, thay cho các phép đo của phiên bản báo cáo trước.

Build Release sử dụng -O3 -DNDEBUG -std=c++17 -Wall -Wextra -Wpedantic; target OpenMP bổ sung -fopenmp. Không bật -march=native, -maes hoặc AES-NI intrinsic. Do đó thí nghiệm đánh giá thread-level parallelism của AES phần mềm, không đại diện thông lượng của thư viện mã hóa tối ưu bằng phần cứng.

TABLECAP: Bảng 4.1. Ma trận và ranh giới benchmark
| Thuộc tính | Cấu hình |
|---|---|
| Baseline | V0 dedicated sequential |
| Workload | 1, 4, 16, 64, 256 MiB |
| V1 thread counts | 1, 2, 4, 8, 16; actual bằng requested |
| Warm-up / measured | 2 lượt / 10 lượt mỗi cấu hình |
| Tổng dữ liệu | 30 cấu hình, 300 mẫu |
| Timing / scheduling | steady_clock; schedule(static) |
| Trong vùng đo | Transform CTR; counter; AES; XOR; overhead OpenMP của V1 |
| Ngoài vùng đo | I/O, sinh input, key expansion, verification, checksum, CSV |

Input và output được chuẩn bị trong RAM trước khi đo. Output đã đủ kích thước; lời gọi resize trong transform không cấp phát lại khi capacity đã đủ. Benchmark sinh dữ liệu tổng hợp có tính xác định để V0 và V1 xử lý cùng workload; ma trận này độc lập với ảnh waterfall.jpg dùng trong demo ở Chương 5. Checksum quan sát output sau mỗi transform nằm ngoài ranh giới timing.

Mỗi cấu hình có hai warm-up không ghi CSV và mười measured runs. Giữ toàn bộ mẫu, không loại outlier; độ lệch chuẩn dùng mẫu số n−1. Cấu hình được chạy theo thứ tự cố định: với mỗi size, đo V0 rồi V1 tại 1, 2, 4, 8, 16 thread. Affinity chưa được đặt tường minh; OMP_PROC_BIND và OMP_PLACES đều unset.

**OpenMP một thread không phải sequential baseline.** T_seq là mean runtime của V0 chuyên biệt cùng kích thước; T_p là mean elapsed time của V1 tại p thread thực tế. V1 một thread vẫn đi qua runtime, parallel region, single, work sharing và barrier, nên lấy OMP1 làm baseline sẽ che khuất chi phí này.

EQ: S(p) = T_seq / T_p
EQ: E(p) = S(p) / p
EQ: Throughput_run = DataSize_MiB / (time_ms / 1000)

Speedup S(p) > 1 thể hiện nhanh hơn V0; S(p)=p là đường tham chiếu tuyến tính. Parallel efficiency E(p) cho biết lợi ích chuẩn hóa trên số thread; efficiency có thể giảm trong khi runtime vẫn cải thiện. Dataset dùng MiB = 2²⁰ byte và throughput theo MiB/s.

Mean throughput là trung bình throughput của từng run, không phải DataSize chia cho mean runtime. Hai cách khác nhau do phép nghịch đảo thời gian, đặc biệt khi variance cao. Report giữ đúng cách tổng hợp của CSV; runtime, speedup và throughput được hiển thị với ba chữ số thập phân; efficiency dùng hai chữ số thập phân.

Với mỗi size, tổng workload được giữ cố định khi tăng thread count: đây là strong scaling. Quét năm size giúp đánh giá tác động của tải hữu hạn; không phải weak scaling vì công việc trên mỗi thread không được giữ cố định khi tăng p. Những giới hạn này cần được giữ khi diễn giải đường speedup.

## 4.2 Runtime và cấu hình tốt nhất quan sát

Hình 4.1 đối chiếu mean runtime theo số thread ở năm kích thước. V0 không nằm trên trục thread của figure; runtime V0 được đối chiếu ở Bảng 4.2. Các điểm OMP1 cho phép quan sát chênh lệch giữa đường thực thi OpenMP và baseline chuyên biệt.

![Hình 4.1. Runtime theo số thread và kích thước workload](results/figures/runtime_vs_threads.png){width=15.5}

V0 tăng từ 7,893 ms tại 1 MiB lên 1.969,844 ms tại 256 MiB. Mean runtime của V1 giảm khi tăng từ một lên 16 thread ở cả năm size; cấu hình 16 thread có mean runtime thấp nhất trong mỗi nhóm. OMP1 chậm hơn V0 ở bốn size, riêng 16 MiB có mean thấp hơn V0 1,512%; sai khác này cần đọc cùng độ biến thiên, không xem là bằng chứng OpenMP không có overhead.

TABLECAP: Bảng 4.2. Cấu hình OpenMP có mean runtime thấp nhất
| Dữ liệu | V0 (ms) | V1 tốt nhất (thread: ms) | Speedup |
|---|---:|---:|---:|
| 1 MiB | 7,893 | 16T: 2,125 | 3,715× |
| 4 MiB | 33,962 | 16T: 6,449 | 5,266× |
| 16 MiB | 136,292 | 16T: 20,496 | 6,650× |
| 64 MiB | 494,300 | 16T: 79,533 | 6,215× |
| 256 MiB | 1.969,844 | 16T: 331,550 | 5,941× |

**Tải 1 MiB:** mean runtime của OMP4, OMP8 và OMP16 lần lượt là 3,067; 2,451 và 2,125 ms. Khác với bộ dữ liệu cũ, lần đo này tiếp tục cải thiện đến 16 thread. Tuy nhiên tốc độ cải thiện giảm khi p lớn, và CV tại OMP4 là 33,782%, nên không suy từ thứ hạng mean ra một lựa chọn tối ưu ổn định cho mọi lần chạy.

**Tải 4–256 MiB:** OMP16 tiếp tục có mean thấp nhất. Ở 4 MiB, OMP4 và OMP8 gần nhau: 10,802 so với 10,741 ms, chỉ giảm khoảng 0,567%; chênh lệch nhỏ hơn nhiều so với CV tương ứng 22,733% và 16,934%. Ở 256 MiB, V0 mất 1.969,844 ms, OMP8 mất 438,565 ms và OMP16 mất 331,550 ms. Gấp đôi worker từ tám lên 16 chỉ giảm runtime khoảng 24,401%, thay vì 50% như scaling tuyến tính.

Các giá trị “tốt nhất” chỉ là minimum của mean trong ma trận hiện có. Mười samples không chứng minh thread count tối ưu cho mọi thời điểm, máy hoặc input. Mọi sample được giữ nguyên, kể cả các cấu hình biến thiên cao; không chọn một sample nhanh nhất để đại diện cấu hình.

Figure dùng trục runtime tuyến tính, nên đường 256 MiB quyết định phần lớn phạm vi trục và che bớt chênh lệch của input nhỏ. Bảng 4.2 và các giá trị được nêu riêng bổ sung góc nhìn cho tải nhỏ; cùng quan hệ workload/runtime đã được biểu diễn bằng các đường và bảng này.

## 4.3 Speedup và khoảng cách với tuyến tính

Hình 4.2 sử dụng V0 làm baseline và giữ đường lý tưởng S(p)=p. Đây là phép đối chiếu giữa tăng tốc đo được và tăng tốc tỷ lệ với số thread, không phải dự báo rằng CPU thực tế sẽ đạt đường lý tưởng.

![Hình 4.2. Speedup theo số thread so với S(p)=p](results/figures/speedup_vs_threads.png){width=15.5}

Hai thread đạt speedup 1,652–2,026× trên năm size, thay vì gần một mức cố định. Bốn thread đạt 2,573× tại 1 MiB, 3,144× tại 4 MiB, 3,949× tại 16 MiB, 3,571× tại 64 MiB và 3,267× tại 256 MiB. Tải 16 MiB gần tuyến tính nhất ở hai/bốn thread trong lần đo này; tăng dung lượng không bảo đảm speedup tăng.

Ở 16 thread, speedup lần lượt là 3,715×; 5,266×; 6,650×; 6,215× và 5,941× với các size 1, 4, 16, 64 và 256 MiB. Maximum measured speedup là 6,650× tại 16 MiB/16 thread. Đỉnh tăng tốc không còn ở workload lớn nhất; các cấu hình 64 và 256 MiB vẫn nhanh hơn V0 đáng kể nhưng có speedup thấp hơn 16 MiB.

Với 16 MiB, OMP2 cho S(2)=2,026 và efficiency 101,30%; OMP1 cũng cho S(1)=1,015. Đây là các tỷ số mean hơi vượt đường tuyến tính, được giữ nguyên. CV của V0 tại size này là 6,985%, so với 1,066% ở OMP2 và 0,721% ở OMP1. Do chưa kiểm soát thứ tự đo, frequency hoặc tải nền, kết quả không chứng minh một cơ chế tăng tốc siêu tuyến tính; baseline biến thiên có thể ảnh hưởng tỷ số.

Ở 1 MiB, S(4)=2,573 < S(8)=3,220 < S(16)=3,715; không còn quan sát mean speedup giảm sau bốn thread như dữ liệu trước. Ngược lại, tại 4 MiB, S(4)=3,144 và S(8)=3,162 gần bằng nhau; thêm bốn worker chỉ mang lại thay đổi nhỏ trong mean so với độ biến thiên của hai cấu hình.

Ở 256 MiB, tăng từ tám lên 16 thread nâng speedup từ 4,492× lên 5,941×. Runtime giảm từ 438,565 xuống 331,550 ms, chưa đạt giảm một nửa. V1 vẫn nhanh hơn về tuyệt đối nhưng lợi ích bổ sung trên mỗi worker giảm; các cấu hình 8/16 thread đều cách xa đường lý tưởng.

Độc lập dữ liệu là điều kiện cho phép parallelization, không phải bảo đảm linear speedup. Chương trình còn phải trả chi phí runtime và dùng chung tài nguyên CPU/cache/memory; năng lực của các thread cũng không đồng nhất. Không khớp mô hình Amdahl để suy ra parallel fraction vì những tác động này chưa được đo riêng.

## 4.4 Parallel efficiency và throughput

Hình 4.3 chuẩn hóa speedup theo actual thread count. Efficiency ở hai thread nằm trong khoảng 82,59–101,30%; khi p tăng lên 8/16, efficiency giảm rõ dù mean runtime tiếp tục cải thiện. Giá trị hơi vượt 100% tại 16 MiB được diễn giải cùng biến thiên baseline ở mục 4.3.

![Hình 4.3. Parallel efficiency và lợi ích giảm dần ở p cao](results/figures/efficiency_vs_threads.png){width=15.5}

Với 256 MiB, efficiency tại 2, 4, 8 và 16 thread lần lượt là 82,59%, 81,67%, 56,14% và 37,13%. Từ tám thread, số worker bổ sung không tạo mức tăng tốc tương xứng, nên efficiency giảm trong khi throughput tổng tăng.

Với 1 MiB, efficiency giảm từ 64,33% ở bốn thread xuống 40,25% ở tám thread và 23,22% ở 16 thread. Trong lần đo này, OMP16 có mean runtime nhỏ nhất nhưng efficiency thấp nhất của nhóm. Hai kết luận cùng đúng: thêm worker vẫn rút ngắn thời gian, nhưng hiệu quả chuẩn hóa trên mỗi worker giảm.

Trong các size 4–256 MiB, efficiency ở 16 thread nằm từ 32,91% đến 41,56%, đều dưới 50%; cao nhất tại 16 MiB chứ không phải 256 MiB. Đây là mô tả hiệu quả chuẩn hóa của scaling, không phải phần trăm CPU utilization hoặc tỷ lệ thời gian thread thực sự bận.

Throughput bổ sung góc nhìn xử lý byte stream. Hình 4.4 cho thấy V0 đạt 117,811–129,961 MiB/s, OMP1 đạt 111,047–119,204 MiB/s và OMP2 đạt 214,697–237,859 MiB/s. Các dải này là mean theo cấu hình; không đồng nhất với thông lượng của một run riêng lẻ.

![Hình 4.4. Throughput của AES-CTR theo số thread](results/figures/throughput_vs_threads.png){width=15.5}

Mean throughput lớn nhất là 805,381 MiB/s tại 64 MiB/16 thread; cấu hình có speedup lớn nhất lại là 16 MiB/16 thread. Speedup phụ thuộc baseline V0 cùng size, nên hai cực trị không bắt buộc trùng nhau. Một raw sample tại 256 MiB/16 thread đạt 826,492 MiB/s, nhưng không được dùng thay cho mean của cấu hình đó là 776,414 MiB/s.

Ở 4 MiB, mean throughput OMP4 là 383,843 MiB/s, nhỉnh hơn OMP8 với 381,758 MiB/s, dù mean runtime OMP8 thấp hơn nhẹ. Đây là hệ quả trung bình các throughput theo run thay vì lấy nghịch đảo mean runtime, kết hợp độ biến thiên cao. Không dùng thứ hạng throughput này để đổi kết luận về mean runtime.

Efficiency và throughput trả lời hai câu hỏi khác nhau. Throughput mô tả lượng dữ liệu hoàn thành trên mỗi giây; efficiency đánh giá mức tăng tốc chuẩn hóa theo số worker. Cấu hình 64 MiB/16 thread đạt mean throughput cao nhất nhưng efficiency chỉ 38,84%, thể hiện lợi ích giảm dần trên tài nguyên bổ sung.

## 4.5 Overhead, workload granularity và giới hạn diễn giải

**Chênh lệch OMP1/V0 không đồng nhất ở mọi size.** Tại 1, 4, 16, 64 và 256 MiB, tỷ lệ (T_OMP1/T_seq − 1) lần lượt là 11,434%, 6,150%, −1,512%, 12,002% và 14,645%. OMP1 chậm hơn ở bốn size nhưng nhanh hơn nhẹ tại 16 MiB. Không còn đủ căn cứ để giữ kết luận cũ rằng OpenMP một thread luôn chậm hơn với overhead gần cố định 4–5%.

Sai khác OMP1/V0 bao gồm tác động của đường thực thi V1: vào/ra parallel region, ghi nhận team, work sharing, barrier và loop control, đồng thời chịu nhiễu đo và biến thiên baseline. Nó không tách riêng số milliseconds của scheduler hoặc barrier. Giá trị âm tại 16 MiB không có nghĩa chi phí runtime âm; cần đo có kiểm soát thêm để cô lập nguyên nhân.

**Granularity phụ thuộc lượng công việc trên mỗi thread.** Một iteration chỉ xử lý 16 byte, nhưng omp for phân phối nhiều iterations liên tiếp cho mỗi worker; không tạo một thread mới cho từng block. Với 1 MiB, tăng p làm giảm lượng AES hữu ích trên mỗi thread trong khi vẫn có region setup và synchronization. Lần đo này mean runtime vẫn giảm đến 16 thread, nhưng S(16)=3,715 và efficiency 23,22% cho thấy lợi ích chuẩn hóa thấp ở tải nhỏ.

Input lớn cung cấp nhiều block hơn trên mỗi worker và đạt speedup OMP16 cao hơn 1 MiB. Tuy nhiên speedup đạt đỉnh tại 16 MiB rồi giảm ở 64/256 MiB, còn chênh lệch OMP1/V0 lớn nhất tại 256 MiB. Vì vậy không suy rằng tăng workload luôn amortize overhead tốt hơn hoặc luôn cải thiện scalability; các curves mô tả kết quả đo của từng cấu hình.

**Kiến trúc CPU là giải thích tương thích, không phải causal proof.** i5-13400F gồm 6 P-core có thể cung cấp 12 logical threads qua Hyper-Threading và 4 E-core cung cấp 4 threads [6]. Vì vậy 16 OpenMP threads không tương đương 16 physical cores có năng lực giống nhau. Heterogeneity, tài nguyên lõi được chia sẻ, runtime overhead và cache/memory contention là những yếu tố có thể làm scaling dưới tuyến tính. Thí nghiệm không kiểm soát affinity, cô lập P/E-core hoặc đo per-core utilization, nên không chứng minh riêng tác động của từng loại core.

Lịch static phân phối lượng iterations gần bằng nhau chứ không đo tốc độ từng worker. Nếu worker kết thúc khác thời điểm, barrier có thể phát sinh thời gian chờ; nếu nhiều worker cạnh tranh cache hoặc tài nguyên lõi, lợi ích của thêm thread có thể giảm. Intel thảo luận những khái niệm load imbalance và scheduling overhead trong hướng dẫn performance [5]. Report chỉ dùng tài liệu này làm cơ sở diễn giải, không đưa số liệu VTune của ứng dụng mẫu vào kết quả project.

**Độ biến thiên giới hạn độ chắc chắn.** CV bằng sample standard deviation chia mean runtime. Giá trị thấp nhất là 0,209519% tại 64 MiB/OMP8, cao nhất là 33,782482% tại 1 MiB/OMP4. Những cấu hình đáng chú ý khác là 4 MiB/OMP4 với 22,733%, 4 MiB/OMP8 với 16,934% và 4 MiB/OMP16 với 24,414%. Mọi sample vẫn được giữ.

Ở 256 MiB, CV của V0 là 0,342%, của OMP8 là 1,941% và của OMP16 là 8,175%; cấu hình 16 thread có mean runtime tốt nhất nhưng biến thiên cao hơn tám thread. Ở 16 MiB, baseline V0 có CV 6,985%, cần lưu ý khi diễn giải speedup hơi vượt tuyến tính tại OMP2. Tần số/turbo, trạng thái nhiệt, OS background activity và thread placement chưa được kiểm soát hoặc ghi riêng theo run.

Thí nghiệm không có hardware counters, cache-miss/bandwidth measurements hay VTune profiling. Không thể xác nhận memory bandwidth saturation, barrier wait cụ thể hoặc scheduling overhead riêng; parallel efficiency không thay thế CPU utilization. Cấu hình chạy theo thứ tự cố định và chỉ có mười samples, nên bảng “best observed” là kết quả mô tả của ma trận hiện có.

Kết quả thực nghiệm xác nhận lợi ích block-level parallelism: V1 tại 2–16 thread nhanh hơn V0 ở mọi size đã đo, còn lợi ích bổ sung giảm ở p cao. Maximum speedup 6,650× và maximum mean throughput 805,381 MiB/s xuất hiện ở hai size khác nhau. Những bằng chứng này chưa đủ để quy kết một nguyên nhân phần cứng đơn lẻ hoặc xác lập số thread tối ưu phổ quát.

# CHƯƠNG 5. RGB DEMO, KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 5.1 RGB demonstration

Ảnh đầu vào mới là data/input/waterfall.jpg, kích thước 1600 × 900, ba channels RGB, tương ứng 1.440.000 pixels và 4.320.000 byte sau decode. Module ảnh C++ chỉ đọc PNG, nên JPEG được decode và lưu lossless thành data/input/waterfall_rgb.png trước khi chạy demo. Kiểm tra độc lập xác nhận ảnh trung gian giữ nguyên toàn bộ decoded RGB bytes. Số khối CTR là 270.000; AES xử lý byte stream RGB, không xử lý container JPEG/PNG nén hoặc metadata ảnh trong demo.

EQ: RGB từ JPEG → AES-CTR → ciphertext → AES-CTR → recovered RGB

Mỗi pixel có ba byte, trong khi AES block có 16 byte. Biên block không cần trùng biên pixel vì transform làm việc trên byte stream. Giải mã khôi phục toàn bộ bytes trước khi diễn giải lại thành RGB; chương trình không song song theo hàng ảnh hoặc theo channels.

Hình 5.1 sử dụng composite artifact mới của ảnh waterfall. Panel giữa ánh xạ trực tiếp mỗi ba ciphertext bytes thành R, G, B, không normalize, recolor, noise injection hoặc shuffle pixel. Nó là trực quan hóa ciphertext trong một PNG mới, không phải một container PNG bị mã hóa có thể mở trực tiếp.

![Hình 5.1. Original, ciphertext visualization và recovered RGB](docs/report/assets/waterfall_rgb_comparison_report.png){width=15.5}

Panel recovered trùng original về decoded RGB. Hình ciphertext mất cấu trúc không gian dễ nhận thấy, nhưng visual randomness không phải bằng chứng cryptographic security. Bằng chứng đúng đắn được lấy từ so sánh byte, metrics và hash, không chỉ từ quan sát hình.

## 5.2 Kết quả correctness của ảnh

Artifact demo xác nhận ciphertext V1 bằng V0 ở 1, 2, 4, 8 và 16 thread; actual team sizes bằng requested. Sau giải mã, mismatched RGB bytes bằng 0, mismatched pixels bằng 0, MSE bằng 0 và PSNR là infinity. SHA-256 của original và recovered RGB buffers cùng giá trị db5b9bec605ebdcd0c5eeb6926885652c9f07beb9ad7ae0804e2c1cd31b196d0.

Hash được tính trên decoded bytes, không phải file container PNG; việc encoder hoặc metadata làm khác bytes của PNG không thay đổi tiêu chí recovery. Bộ đệm ciphertext khác plaintext, trong khi recovered bằng original byte-for-byte. Các kiểm tra này liên kết demo ảnh với correctness của transform đã đánh giá ở Chương 3.

Trong phép chạy demo cuối với tám thread, thời gian mã hóa tuần tự là 36,468 ms; mã hóa và giải mã OpenMP lần lượt 10,156 ms và 9,460 ms. Đây là quan sát một ảnh đơn lẻ, không có ma trận warm-up/repetition chính thức. Không thêm các timing này vào CSV benchmark hoặc dùng chúng để kết luận scalability; kết quả Chương 4 dựa trên 300 samples với input tổng hợp.

Ngoài demo RGB, hai CLI xử lý tệp nhị phân cũng mã hóa/giải mã trực tiếp waterfall.jpg (791.417 byte). Ciphertext tuần tự và OpenMP giống nhau; cả hai tệp JPEG khôi phục bằng tệp nguồn từng byte. Đây là kiểm chứng riêng cho container JPEG, khác với kiểm chứng decoded RGB và PNG trực quan hóa ở trên.

## 5.3 Kết luận

Đề tài đã nhận diện và khai thác block-level parallelism của AES-CTR. Một OpenMP iteration xử lý một block độc lập theo block_index, tự tạo counter và keystream, dùng chung expanded key chỉ đọc và ghi vào miền output riêng. Core computation không đổi so với sequential baseline; OpenMP thay đổi cách phân phối iteration space cho CPU threads.

Implementation sử dụng parallel và num_threads để tạo team; default(none) làm data sharing tường minh; single cùng omp_get_num_threads() ghi nhận cấu hình thực tế; omp for schedule(static) phân phối workload gần đồng đều. Phân tích data dependency và bộ kiểm thử xác nhận ciphertext tuần tự/song song bằng nhau, không cần lock, critical hoặc atomic trong computational hot loop.

Lợi ích hiệu năng phụ thuộc workload. Hai thread đạt 1,652–2,026× speedup; trường hợp hơi vượt 2× cần đọc cùng biến thiên baseline. Maximum measured speedup là 6,650× tại 16 MiB/16 thread, còn maximum mean throughput là 805,381 MiB/s tại 64 MiB/16 thread. OMP16 có mean runtime thấp nhất ở cả năm size, nhưng efficiency chỉ 23,22–41,56%; đây là cấu hình tốt nhất quan sát được trong ma trận, không phải số thread tối ưu cho mọi input. Chênh lệch OMP1/V0 thay đổi theo size và có một giá trị âm nhỏ, nên không quy toàn bộ sai khác cho overhead runtime.

Sub-linear scaling phù hợp với runtime/synchronization overhead, resource contention và năng lực worker không đồng nhất trên CPU hybrid. Những yếu tố này chưa được cô lập bằng profiling, nên kết quả không chứng minh riêng nguyên nhân P/E-core hoặc memory bandwidth. Demo RGB khôi phục chính xác mọi byte, hoàn thành yêu cầu correctness trên dữ liệu ảnh thực.

Giá trị thực nghiệm của project là nhận diện block independence, triển khai song song an toàn và định lượng scalability bằng baseline công bằng. Các kết luận áp dụng cho AES phần mềm, một máy và ma trận đã đo; không đại diện mọi implementation AES hoặc số thread tối ưu cho mọi input.

## 5.4 Giới hạn và hướng phát triển

Giới hạn chính là một máy, một schedule, chưa kiểm soát affinity/frequency/thermal và chưa có profiling. AES-NI chưa thuộc thí nghiệm chính; khóa/counter cố định chỉ phù hợp kiểm thử. Các hướng tiếp theo được giới hạn ở những thí nghiệm giúp kiểm chứng hoặc mở rộng kết luận song song:

- Kiểm soát thread affinity và so sánh P-core/E-core để kiểm tra ảnh hưởng placement và heterogeneity.
- Dùng Intel VTune thu bằng chứng load imbalance, scheduling/barrier overhead và resource contention.
- So sánh AES-NI/SIMD với software baseline trong cùng ranh giới timing.
- Khảo sát GPU/OpenMP offload hoặc CUDA với workload lớn, giữ kiểm tra correctness và baseline tương ứng.

# TÀI LIỆU THAM KHẢO

[1] NIST, Advanced Encryption Standard (AES), FIPS PUB 197-upd1, 2023. DOI: 10.6028/NIST.FIPS.197-upd1.

[2] M. Dworkin, Recommendation for Block Cipher Modes of Operation: Methods and Techniques, NIST SP 800-38A, 2001. DOI: 10.6028/NIST.SP.800-38A.

[3] OpenMP ARB, OpenMP Application Programming Interface, Version 4.5, 2015. https://www.openmp.org/wp-content/uploads/openmp-4.5.pdf.

[4] Intel, Worksharing Using OpenMP, oneAPI DPC++/C++ Compiler Developer Guide, 2025. https://www.intel.com/content/www/us/en/docs/dpcpp-cpp-compiler/developer-guide-reference/2025-0/worksharing-using-openmp.html.

[5] Intel, OpenMP Imbalance and Scheduling Overhead, VTune Profiler Cookbook, 2024. https://www.intel.com/content/www/us/en/docs/vtune-profiler/cookbook/2024-1/openmp-imbalance-and-scheduling-overhead.html.

[6] Intel, Core i5-13400F Processor Specifications. https://www.intel.com/content/www/us/en/products/sku/230501/intel-core-i513400f-processor-20m-cache-up-to-4-60-ghz/specifications.html. Truy cập 06/10/2026.
