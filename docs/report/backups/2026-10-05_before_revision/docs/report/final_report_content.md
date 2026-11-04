# CHƯƠNG 1. GIỚI THIỆU

## 1.1 Bối cảnh và động lực nghiên cứu

Dữ liệu ảnh ngày càng xuất hiện trong nhiều hệ thống có yêu cầu bảo mật như lưu trữ hồ sơ, truyền dữ liệu quan sát, trao đổi tài liệu và xử lý nội dung số. Một ảnh có độ phân giải trung bình đã chứa hàng triệu giá trị màu; tập ảnh hoặc chuỗi khung hình làm khối lượng dữ liệu tăng nhanh hơn nữa. Mã hóa bảo đảm tính bí mật nhưng đồng thời bổ sung một lượng tính toán đáng kể vào đường xử lý dữ liệu. Khi bộ xử lý đa lõi đã trở thành nền tảng phổ biến, việc khai thác song song mức luồng (thread-level parallelism) là hướng trực tiếp để rút ngắn thời gian tính toán mà không cần thay đổi thiết bị.

Chuẩn mã hóa tiên tiến (Advanced Encryption Standard — AES) là mã khối được NIST chuẩn hóa, xử lý khối 128 bit và hỗ trợ khóa 128, 192 hoặc 256 bit [1]. Bản thân các vòng biến đổi của một khối AES có quan hệ phụ thuộc tuần tự; tuy nhiên, khả năng xử lý song song còn phụ thuộc mạnh vào chế độ hoạt động. Chế độ bộ đếm (Counter Mode — CTR) tạo dòng khóa bằng cách mã hóa các giá trị bộ đếm khác nhau rồi XOR với dữ liệu. Mỗi giá trị bộ đếm có thể suy ra trực tiếp từ bộ đếm ban đầu và chỉ số khối, nhờ đó các khối dữ liệu không phụ thuộc kết quả của nhau [2]. Đây là đặc tính phù hợp với mô hình chia sẻ bộ nhớ của OpenMP.

Đề tài tập trung vào câu hỏi của lập trình song song: làm thế nào phân rã AES-CTR thành các công việc độc lập; dữ liệu nào được dùng chung hoặc riêng; điều kiện nào loại bỏ tranh chấp dữ liệu; và hiệu quả thực tế thay đổi như thế nào theo số luồng và kích thước đầu vào. Ảnh RGB là ngữ cảnh ứng dụng trực quan, nhưng đơn vị song song hóa vẫn là khối AES-CTR 16 byte, không phải hàng ảnh hay từng kênh màu.

## 1.2 Mục tiêu của đề tài

Mục tiêu thứ nhất là xây dựng bản tham chiếu tuần tự V0 đúng theo AES-128 và CTR. Bản tham chiếu phải vượt qua véc-tơ kiểm thử đã biết của NIST, xử lý đầu vào có độ dài bất kỳ, sinh bộ đếm 128 bit theo thứ tự byte lớn trước (big-endian) và bảo đảm mã hóa–giải mã khứ hồi chính xác. Đây là cơ sở đúng đắn và là thời gian tuần tự chính thức T_seq cho mọi phép tính hiệu năng.

Mục tiêu thứ hai là phân tích phụ thuộc dữ liệu và hiện thực bản V1 bằng OpenMP. Vòng lặp ngoài theo khối được phân phối cho các luồng; khóa đã mở rộng, dữ liệu vào và bộ đếm ban đầu được đọc chung; các biến tạm và trạng thái AES là riêng cho từng lần lặp. Thiết kế cần tạo ra cùng ciphertext với V0 cho 1, 2, 4, 8 và 16 luồng mà không sử dụng khóa, phép toán nguyên tử hoặc vùng tới hạn.

Mục tiêu thứ ba là xây dựng thí nghiệm có thể tái lập. Ma trận đo gồm năm kích thước từ 1 đến 256 MiB, năm mức luồng OpenMP, hai lượt khởi động và mười lượt đo cho mỗi cấu hình. Báo cáo đánh giá thời gian chạy, độ tăng tốc (speedup), hiệu suất song song (parallel efficiency), thông lượng (throughput), chi phí OpenMP một luồng và độ ổn định của phép đo. Dữ liệu gốc phải được bảo toàn, không lọc ngoại lệ chỉ vì kết quả không thuận lợi.

Mục tiêu cuối cùng là chứng minh đường xử lý đầu-cuối trên ảnh RGB thật. Ảnh PNG được giải mã thành bộ đệm RGB ba kênh, mã hóa tuần tự và song song, trực quan hóa ciphertext dưới dạng giá trị màu, giải mã và so sánh từng byte, từng pixel. Phần này nối kết kết quả thuật toán với một hiện vật có thể trình bày nhưng không thay thế các kiểm thử mật mã và benchmark chính thức.

## 1.3 Phạm vi và đóng góp

Phạm vi tính toán là CPU đa lõi dùng OpenMP 4.5 và C++17. Thuật toán là AES-128 viết bằng phần mềm, không dùng AES-NI, SIMD tường minh, GPU hoặc thư viện mật mã ngoài. Chế độ CTR cung cấp tính bí mật nhưng không cung cấp xác thực hay toàn vẹn; đề tài không xây dựng hệ thống quản lý khóa sản xuất. Khóa và bộ đếm cố định chỉ phục vụ tái lập học thuật.

Các đóng góp kỹ thuật chính gồm: một lõi AES-128 có thể đọc và kiểm chứng; phép biến đổi AES-CTR tuần tự hỗ trợ khối cuối không đủ 16 byte; chứng minh phạm vi ghi không giao nhau và bộ đếm độc lập; hiện thực OpenMP với `default(none)` và `schedule(static)`; bộ kiểm thử tuần tự, song song và ảnh; framework benchmark 300 mẫu; phân tích thống kê cùng 9 biểu đồ hiệu năng; và demo RGB có khôi phục chính xác. Toàn bộ kết luận định lượng trong báo cáo lấy từ CSV và artifact của dự án, không nội suy từ tài liệu bên ngoài.

Đề tài cũng chủ động giữ lại các kết quả không lý tưởng. OpenMP một luồng chậm hơn V0; dữ liệu 1 MiB suy giảm sau bốn luồng; độ tăng tốc dưới tuyến tính; một số cấu hình có hệ số biến thiên cao. Các quan sát này quan trọng vì chúng thể hiện đúng chi phí của môi trường song song và giới hạn của phép đo trên CPU lai.

## 1.4 Tổ chức báo cáo

Chương 2 trình bày nền tảng AES-128, CTR, OpenMP và các chỉ số hiệu năng. Chương 3 mô tả kiến trúc phần mềm, thuật toán tuần tự và ánh xạ ảnh RGB. Chương 4 tập trung vào phân tích phụ thuộc, phân loại dữ liệu, chỉ thị OpenMP và các vấn đề tranh chấp bộ nhớ. Chương 5 mô tả môi trường, kiểm thử và phương pháp benchmark. Chương 6 phân tích chi tiết thời gian, độ tăng tốc, hiệu suất, thông lượng và độ biến thiên. Chương 7 trình bày demo RGB đầu-cuối. Chương 8 tổng hợp kết luận, giới hạn và hướng mở rộng.

# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT

## 2.1 Nền tảng AES-128

AES là mã khối đối xứng được chuẩn hóa trong FIPS 197 [1]. Mọi biến thể AES xử lý khối 128 bit; hậu tố 128 trong AES-128 biểu thị độ dài khóa 128 bit. Với AES-128, trạng thái gồm 16 byte, khóa được mở rộng thành 11 khóa vòng tương ứng 176 byte và quá trình mã hóa có 10 vòng. Dự án biểu diễn trạng thái theo cột, phù hợp với định nghĩa các phép biến đổi của chuẩn.

TABLECAP: Bảng 2.1. Các tham số AES-128 sử dụng trong dự án
| Tham số | Giá trị |
|---|---|
| Kích thước khối | 128 bit / 16 byte |
| Kích thước khóa | 128 bit / 16 byte |
| Số vòng | 10 |
| Số khóa vòng | 11 |
| Dung lượng khóa mở rộng | 176 byte |
| Biểu diễn trạng thái | Ma trận byte 4 × 4 theo cột |

Mở rộng khóa (key expansion) bắt đầu bằng 16 byte khóa gốc. Mỗi từ bốn byte mới được tạo từ từ trước đó và từ cách đó 16 byte; tại biên khóa, phép quay từ, thay thế qua S-box và hằng số vòng được áp dụng. Đối tượng `AES128` tính toàn bộ lịch khóa một lần trong hàm dựng. Hàm mã hóa khối sau đó chỉ đọc mảng khóa vòng bất biến, đặc điểm quan trọng khi nhiều luồng dùng chung một đối tượng AES.

Mã hóa bắt đầu bằng AddRoundKey. Chín vòng chính lần lượt thực hiện SubBytes, ShiftRows, MixColumns và AddRoundKey. Vòng thứ mười bỏ MixColumns theo FIPS 197. SubBytes thay từng byte bằng bảng S-box; ShiftRows hoán vị các hàng; MixColumns trộn bốn byte trong mỗi cột trên trường hữu hạn; AddRoundKey XOR trạng thái với khóa vòng. Hình 2.1 tóm tắt đúng cấu trúc được hiện thực, không trình bày các chi tiết đại số không cần thiết cho phân tích song song.

![Hình 2.1. Cấu trúc mã hóa một khối AES-128](docs/report/assets/aes_round_structure.png){width=13.2}

Các vòng của một khối không phải mức song song hóa được chọn. Trạng thái đầu vào của vòng r+1 là đầu ra của vòng r, do đó tồn tại phụ thuộc đọc-sau-ghi thực sự. Việc cố tách các phép biến đổi bên trong một khối nhỏ sẽ làm tăng đồng bộ và không phù hợp với mục tiêu OpenMP mức luồng. Đề tài giữ thuật toán trong mỗi khối tuần tự, đồng thời khai thác số lượng lớn khối CTR độc lập.

## 2.2 Chế độ bộ đếm AES-CTR

CTR biến mã khối thành một phép tạo dòng khóa. Với chỉ số khối i, dự án xem bộ đếm ban đầu là số nguyên 128 bit theo thứ tự big-endian và tính trực tiếp:

EQ: Counterᵢ = Counter₀ + i   (mod 2¹²⁸)
EQ: Sᵢ = AES_K(Counterᵢ)
EQ: Cᵢ = Pᵢ ⊕ Sᵢ

Trong đó Sᵢ là khối dòng khóa, Pᵢ là bản rõ và Cᵢ là bản mã. Vì XOR là phép tự nghịch đảo, giải mã dùng cùng hàm AES thuận:

EQ: Pᵢ = Cᵢ ⊕ Sᵢ

SP 800-38A nêu rõ các hàm mã hóa trên các bộ đếm có thể thực hiện song song và khối bản rõ tương ứng có thể phục hồi độc lập khi xác định được bộ đếm [2]. Dự án hiện thực trực tiếp đặc tính này: `make_counter(initial_counter, block_index)` sao chép bộ đếm ban đầu vào biến cục bộ rồi cộng chỉ số từ byte 15 về byte 0, truyền carry theo big-endian. Không tồn tại biến bộ đếm dùng chung được tăng tuần tự.

![Hình 2.2. Quy trình CTR và tính độc lập giữa các khối](docs/report/assets/ctr_parallel_workflow.png){width=16.0}

CTR không cần đệm (padding). Nếu khối cuối chỉ còn n < 16 byte, chương trình tạo đủ 16 byte dòng khóa nhưng chỉ XOR n byte đầu. Vì vậy chiều dài đầu ra luôn bằng đầu vào. Tính chất này đặc biệt thuận lợi cho dữ liệu ảnh RGB vì ba byte trên mỗi pixel không nhất thiết tạo ra tổng dung lượng chia hết cho 16.

Điều kiện bảo mật cốt lõi là các khối bộ đếm không được lặp lại dưới cùng một khóa. Nếu hai bản rõ độc lập dùng cùng dòng khóa, XOR của hai ciphertext làm lộ XOR của hai plaintext. Khóa và bộ đếm cố định trong dự án chỉ phục vụ kiểm thử xác định; chúng không phải phương án triển khai thực tế. Ngoài ra, CTR thuần túy không phát hiện sửa đổi dữ liệu, do đó hệ thống sản xuất cần cơ chế xác thực phù hợp.

## 2.3 Mô hình lập trình OpenMP

OpenMP là giao diện lập trình song song bộ nhớ chia sẻ, cung cấp chỉ thị biên dịch, hàm thư viện và biến môi trường cho C, C++ và Fortran [3]. Một vùng `parallel` tạo nhóm luồng thực thi; chỉ thị `for` phân phối các vòng lặp hợp lệ giữa các luồng. Mô hình phù hợp với dự án vì tất cả worker cùng truy cập bộ đệm đầu vào và khóa AES trong một tiến trình.

Khái niệm quan trọng nhất là thuộc tính dữ liệu. Dữ liệu dùng chung (shared data) có một vùng lưu trữ được các luồng cùng nhìn thấy. Dữ liệu riêng (private data) có một bản thể cho mỗi luồng hoặc mỗi lần lặp. Chia sẻ không đồng nghĩa với không an toàn: một mảng đầu ra có thể là shared nếu mỗi vòng lặp chỉ ghi một miền chỉ số riêng. Ngược lại, một biến bộ đếm tăng chung sẽ tạo tranh chấp dữ liệu (race condition) vì nhiều luồng cùng đọc–sửa–ghi một vị trí.

Trong dự án, `default(none)` buộc mọi biến bắt nguồn từ bên ngoài vùng song song phải được phân loại tường minh. `num_threads(thread_count)` biểu diễn số luồng yêu cầu, còn kích thước nhóm thực tế được lấy bằng `omp_get_num_threads()`. Runtime có thể cấp ít hơn yêu cầu do giới hạn tài nguyên, nên báo cáo luôn phân biệt requested và actual threads.

Lịch tĩnh `schedule(static)` phân chia trước tập chỉ số vòng lặp thành các đoạn. Mỗi khối AES đầy đủ thực hiện lượng công việc gần như nhau; khối cuối chỉ khác tối đa 15 byte XOR. Vì vậy lịch tĩnh giảm chi phí điều phối và có xu hướng giữ các khối liên tiếp gần nhau trong bộ nhớ. Đây là lựa chọn thiết kế hợp lý cho thí nghiệm, không phải khẳng định lịch tĩnh tối ưu cho mọi CPU hoặc kích thước.

## 2.4 Chỉ số đánh giá hiệu năng

Thời gian tuần tự T_seq được đo từ bản V0 chuyên biệt. Thời gian T_p là thời gian trung bình của V1 với p luồng thực tế. Độ tăng tốc cho biết mức rút ngắn thời gian so với baseline:

EQ: S(p) = T_seq / T_p

Hiệu suất song song chuẩn hóa độ tăng tốc theo số luồng:

EQ: E(p) = S(p) / p

Giá trị E(p)=1 tương ứng tăng tốc tuyến tính lý tưởng. Trong hệ thống thật, hiệu suất thường giảm khi số luồng tăng vì phần tuần tự, chi phí tạo nhóm, barrier, lập lịch và cạnh tranh tài nguyên. Tuy vậy, độ tăng tốc vẫn có thể tăng trong khi hiệu suất giảm; hai khái niệm cần được diễn giải riêng.

Thông lượng biểu diễn lượng dữ liệu xử lý trong một đơn vị thời gian:

EQ: Throughput = Data size / Encryption time

Dự án dùng MiB/s, với 1 MiB = 2²⁰ byte. Đây là chỉ số tự nhiên cho mã hóa khối lượng lớn. Do bảng tổng hợp lấy trung bình của thông lượng từng lượt, giá trị này không luôn bằng chính xác kích thước chia cho thời gian trung bình, đặc biệt ở cấu hình có biến thiên cao.

Định luật Amdahl mô tả giới hạn lý tưởng khi tỷ lệ song song hóa là f [5]:

EQ: S(p) = 1 / ((1 − f) + f/p)

Báo cáo không khớp mô hình để ước lượng f, vì phép đo thật còn chịu overhead OpenMP, cache, bộ nhớ, CPU lai và tần số động. Thí nghiệm là dạng mở rộng mạnh (strong scaling): với mỗi kích thước dữ liệu, tổng bài toán được giữ cố định khi tăng số luồng. Quét nhiều kích thước giúp quan sát ảnh hưởng của tải, nhưng không phải mở rộng yếu vì công việc trên mỗi luồng không được giữ cố định.

# CHƯƠNG 3. THIẾT KẾ HỆ THỐNG VÀ THUẬT TOÁN

## 3.1 Kiến trúc tổng thể

Thiết kế phân tách rõ biểu diễn dữ liệu khỏi lõi mật mã. Dữ liệu nhị phân hoặc ảnh PNG được chuyển thành `std::vector<uint8_t>`. Lõi AES chỉ mã hóa một khối 16 byte; lớp CTR sinh bộ đếm, gọi AES và XOR. V1 OpenMP tái sử dụng nguyên vẹn hai thành phần này rồi phân phối vòng lặp khối. Benchmark và demo ảnh là các ứng dụng ở tầng trên, không làm thay đổi thuật toán.

![Hình 3.1. Kiến trúc tổng thể của hệ thống](docs/report/assets/system_architecture.png){width=14.5}

TABLECAP: Bảng 3.1. Phân chia module trong kho mã
| Module | Tệp chính | Trách nhiệm |
|---|---|---|
| Lõi AES | `include/aes`, `src/aes` | Mở rộng khóa và mã hóa khối AES-128 |
| CTR tuần tự | `src/crypto/aes_ctr.cpp` | Sinh bộ đếm và biến đổi từng khối theo V0 |
| CTR OpenMP | `src/crypto/aes_ctr_openmp.cpp` | Phân phối block-level work theo V1 |
| I/O nhị phân | `src/utils/binary_file.cpp` | Đọc và ghi tệp dạng byte |
| Ảnh RGB | `src/image/rgb_image.cpp` | Decode/encode PNG và kiểm tra bộ đệm RGB |
| Ứng dụng | `apps/` | CLI tuần tự, OpenMP, benchmark và demo RGB |
| Kiểm thử | `tests/` | Véc-tơ NIST, edge cases, song song và ảnh |
| Phân tích | `scripts/` | Sinh summary, biểu đồ và artifact báo cáo |

CMake duy trì tách biệt giữa thư viện tuần tự `crypto_core` và `crypto_core_omp`. Target tuần tự không liên kết OpenMP; target song song nhận `-fopenmp` qua `OpenMP::OpenMP_CXX`. Cách tổ chức này bảo đảm V0 là baseline độc lập, tránh việc runtime OpenMP vô tình ảnh hưởng cấu hình tuần tự.

## 3.2 Thuật toán AES-128 tuần tự

Hàm dựng `AES128` nhận khóa 16 byte và tính lịch khóa 176 byte một lần. Các bảng S-box và hằng số vòng là `constexpr`; không có trạng thái toàn cục có thể thay đổi. Hàm `encrypt_block()` được khai báo `const noexcept`, sao chép đầu vào vào biến `state` cục bộ và chỉ đọc `round_keys_`. Đặc tính bất biến này cho phép một đối tượng AES được chia sẻ an toàn giữa các luồng.

CODE:
AES128_Encrypt_Block(input, round_keys)
    state ← input
    AddRoundKey(state, round_keys[0])
    for round ← 1 ... 9
        SubBytes(state)
        ShiftRows(state)
        MixColumns(state)
        AddRoundKey(state, round_keys[round])
    SubBytes(state)
    ShiftRows(state)
    AddRoundKey(state, round_keys[10])
    return state

`SubBytes` tra bảng từng byte. `ShiftRows` sử dụng bản sao trạng thái ban đầu để tránh ghi đè nguồn chưa đọc. `MixColumns` tính phép nhân 2 và 3 trong GF(2⁸) bằng dịch bit và đa thức rút gọn 0x1b. `AddRoundKey` XOR 16 byte trạng thái với đoạn tương ứng trong lịch khóa. Cách hiện thực ưu tiên tính rõ ràng và khả năng kiểm chứng; không dùng bảng hợp nhất, assembly hoặc intrinsic AES-NI.

Vì trạng thái mỗi lời gọi nằm trên stack và khóa chỉ đọc, các lời gọi `encrypt_block()` đồng thời không giao tiếp qua vùng nhớ mutable. Đây là cơ sở thread-safe thực tế, được xác minh từ thân hàm chứ không chỉ dựa vào từ khóa `const`.

## 3.3 Thuật toán AES-CTR tuần tự

V0 tính số khối bằng phép chia lấy trần, kiểm tra số khối có biểu diễn được bởi `uint64_t`, rồi resize đầu ra một lần trước vòng lặp. Mỗi iteration xác định offset, số byte hợp lệ, bộ đếm riêng, dòng khóa và miền XOR.

CODE:
AES_CTR_Sequential(input, output, aes, counter0)
    block_count ← ceil(input.size / 16)
    resize(output, input.size)
    for i ← 0 ... block_count − 1
        offset ← 16 × i
        n ← min(16, input.size − offset)
        counter ← counter0 + i
        keystream ← AES128_Encrypt_Block(counter)
        for j ← 0 ... n − 1
            output[offset + j] ← input[offset + j] XOR keystream[j]

Điểm quyết định là `counter_i` phụ thuộc `counter_0` và i, không phụ thuộc `counter_(i−1)`. Thứ tự thực thi iteration vì thế không ảnh hưởng giá trị dòng khóa hoặc vị trí ghi. Nếu sử dụng một biến `shared_counter++`, phép đọc–sửa–ghi sẽ tạo race và cần đồng bộ; thiết kế chỉ số trực tiếp tránh hoàn toàn vấn đề này.

Hàm CTR không phân biệt mã hóa và giải mã ở cấp toán học. Dự án giữ tên `aes_ctr_encrypt_*` để phản ánh baseline ban đầu, nhưng demo giải mã gọi lại đúng transform với cùng khóa/counter. Không hiện thực các vòng AES nghịch đảo cho CTR.

## 3.4 Biểu diễn ảnh RGB và ánh xạ block

Module `RGBImage` lưu `width`, `height` và vector pixel theo dạng xen kẽ `R G B R G B ...`. Phương thức `validate()` yêu cầu kích thước dương và `pixels.size() = width × height × 3`. Loader PNG riêng của dự án kiểm tra chữ ký, CRC chunk, layout và giải nén scanline bằng zlib; ảnh RGB, RGBA, grayscale và palette được quy về RGB 8-bit khi thuộc tập hỗ trợ.

Mỗi pixel có ba byte trong khi khối AES có 16 byte. Vì 16 không chia hết cho 3, một biên khối có thể cắt giữa các kênh của cùng pixel. Điều này không làm mất tính đúng đắn: CTR coi đầu vào là byte stream, còn ngữ nghĩa pixel chỉ được khôi phục sau khi toàn bộ byte được giải mã.

![Hình 3.2. Ánh xạ bộ đệm RGB vào các khối AES-CTR](docs/report/assets/rgb_aes_mapping.png){width=16.0}

Ảnh thật có 1086 × 1448 = 1.572.528 pixel và 4.717.584 byte RGB. Số block là 294.849. Kích thước này tình cờ chia hết cho 16, nhưng các kiểm thử edge-size đã xác minh khối cuối một phần tại các độ dài 1, 15, 17, 31 và 33 byte. Do đó thiết kế không phụ thuộc kích thước ảnh cụ thể.

# CHƯƠNG 4. SONG SONG HÓA AES-CTR BẰNG OPENMP

## 4.1 Cơ hội song song và phân tích phụ thuộc

Vòng lặp nóng của CTR là vòng theo `block_index`. Mỗi iteration thực hiện một phép mã hóa AES tương đối nặng và tối đa 16 phép XOR. Vòng XOR bên trong quá ngắn để trở thành cấp work-sharing; các vòng AES bên trong một khối lại có phụ thuộc trạng thái. Vì vậy cấp song song phù hợp là tập các khối CTR.

Với đầu vào N byte, iteration i sở hữu miền:

EQ: startᵢ = 16i
EQ: endᵢ = min(16i + 15, N − 1)

Nếu i < j thì `end_i ≤ 16i + 15 < 16(i+1) ≤ 16j = start_j`; hai miền không giao nhau. Khối cuối một phần chỉ làm miền cuối ngắn hơn. Bằng chứng này loại bỏ phụ thuộc ghi-sau-ghi (WAW) giữa iterations.

TABLECAP: Bảng 4.1. Phân tích phụ thuộc dữ liệu giữa các khối CTR
| Loại phụ thuộc | Có tồn tại? | Lập luận |
|---|---|---|
| Đọc-sau-ghi (RAW) | Không | Không iteration nào đọc output của iteration khác |
| Ghi-sau-đọc (WAR) | Không | Input, khóa và counter ban đầu chỉ được đọc |
| Ghi-sau-ghi (WAW) | Không | Các miền `output[16i ... end_i]` không giao nhau |
| Phụ thuộc mang qua vòng lặp | Không | Counter được suy ra trực tiếp từ chỉ số i |

Không có phụ thuộc mang qua vòng lặp (loop-carried dependency). Thứ tự logic 0, 1, 2 chỉ xác định counter và vị trí output, không bắt buộc thứ tự thời gian. Runtime có thể thực thi block 7 trước block 2 mà kết quả cuối vẫn giống V0.

## 4.2 Dữ liệu dùng chung và dữ liệu riêng

Phân loại đúng phạm vi dữ liệu là điều kiện cốt lõi để tránh race. `input`, đối tượng AES, `initial_counter` và `block_count` được chia sẻ nhưng chỉ đọc. `output` cũng được chia sẻ ở mức container, song đã được resize trước vùng song song và mỗi iteration chỉ ghi miền riêng. Không có thao tác `push_back`, `resize` hoặc thay đổi metadata vector trong vùng parallel.

TABLECAP: Bảng 4.2. Phân loại shared/private trong hiện thực OpenMP
| Biến hoặc dữ liệu | Phạm vi | Lý do an toàn |
|---|---|---|
| `input` | shared, read-only | Mỗi khối đọc miền tương ứng; không ghi |
| `output` | shared | Đã cấp phát; các iteration ghi miền rời nhau |
| `aes` và expanded key | shared, read-only | `encrypt_block()` không sửa khóa |
| `initial_counter` | shared, read-only | Mỗi iteration sao chép trước khi cộng |
| `block_count`, `block_size` | shared, read-only | Cận vòng lặp cố định |
| `actual_team_size` | shared | Chỉ một luồng ghi trong vùng `single` |
| `block_index`, `offset` | private | Chỉ thuộc iteration hiện tại |
| `bytes_in_block` | private | Tính từ offset hiện tại |
| `counter`, `keystream` | private | Giá trị cục bộ của một block |
| AES `state` và biến vòng | private per call | Tạo mới trong mỗi lời gọi |

`output` minh họa sự khác biệt giữa chia sẻ đối tượng và chia sẻ vị trí ghi. Nếu mỗi luồng ghi các byte khác nhau, không cần biến toàn bộ vector thành private—điều đó vừa tốn bộ nhớ vừa cần bước ghép kết quả. Quyền sở hữu logic theo chỉ số là đủ để bảo đảm an toàn.

## 4.3 Cấu trúc chỉ thị OpenMP

V1 sử dụng một vùng `parallel` tường minh để vừa lấy kích thước nhóm vừa phân phối vòng lặp. Cấu trúc rút gọn như sau:

CODE:
#pragma omp parallel num_threads(thread_count) default(none) \
    shared(input, output, aes, initial_counter,
           block_count, block_size, actual_team_size)
{
    #pragma omp single
    actual_team_size = omp_get_num_threads();

    #pragma omp for schedule(static)
    for (std::size_t i = 0; i < block_count; ++i) {
        // counter_i, AES(counter_i), XOR vùng output riêng
    }
}

`default(none)` biến sai sót phạm vi thành lỗi biên dịch thay vì ngầm chia sẻ. `single` ghi kích thước nhóm đúng một lần rồi có barrier ngầm. `omp for` cũng có barrier ngầm ở cuối vì không dùng `nowait`; khi hàm trả về, toàn bộ output đã hoàn thành.

Không có `critical`, `atomic`, mutex hay lock trong hot loop. Cũng không có counter mutable dùng chung. Việc loại bỏ đồng bộ theo block là thiết yếu: nếu mỗi block 16 byte phải khóa trước khi nhận counter hoặc ghi output, chi phí đồng bộ có thể lớn hơn phần AES hữu ích và làm mất khả năng mở rộng.

![Hình 4.1. Phân phối các khối AES-CTR bằng lịch tĩnh](docs/report/assets/openmp_block_distribution.png){width=16.0}

Hình 4.1 minh họa trường hợp bốn luồng để dễ đọc. Với `schedule(static)`, các đoạn chỉ số được gán trước; block cuối có thể tạo chênh lệch rất nhỏ nhưng không đáng kể so với hàng chục nghìn đến hàng triệu block của benchmark. Số luồng được yêu cầu theo từng lời gọi và không thay đổi cấu hình OpenMP toàn cục.

## 4.4 Race condition, false sharing và giới hạn mở rộng

Thiết kế không có race kiến trúc: đầu vào và khóa không bị ghi, counter cục bộ, miền output không giao nhau và vector không thay đổi cấu trúc. Các kiểm thử lặp lại cùng thread count và so sánh với V0 bổ sung bằng chứng thực nghiệm cho lập luận này. Tuy nhiên, an toàn đúng đắn không đồng nghĩa hiệu năng tuyến tính.

Một cache line thường có 64 byte, tương ứng bốn block AES 16 byte. Nếu biên phân chia công việc làm hai luồng đồng thời ghi các block liền kề trong cùng line, false sharing có thể xuất hiện. Với static contiguous chunks và khối lượng lớn, false sharing chủ yếu có khả năng ở một số ít biên chunk, không phải mọi block. Dự án không đo coherence counter, vì vậy đây là khả năng kỹ thuật chứ không phải nguyên nhân được chứng minh.

V1 tạo một vùng parallel mới cho mỗi phép biến đổi. Chi phí tạo/đánh thức nhóm, `single`, barrier và kết thúc vùng đều nằm trong thời gian đo. Khi dữ liệu nhỏ, chi phí cố định này chiếm tỷ lệ lớn; khi dữ liệu tăng, AES hữu ích trên mỗi luồng tăng và amortize overhead tốt hơn.

CPU Intel Core i7-1360P có 4 P-core, 8 E-core và 16 luồng phần cứng [4]. Các worker không đồng nhất về năng lực và một phần logical processors đến từ SMT trên P-core. Vì `OMP_PROC_BIND` và `OMP_PLACES` không được đặt, không thể biết một worker cụ thể chạy trên loại core nào. Hiệu năng cao luồng có thể chịu ảnh hưởng bởi placement, tần số turbo, cache, bandwidth và thermal, nhưng báo cáo không quy một anomaly cho yếu tố chưa đo.

# CHƯƠNG 5. HIỆN THỰC VÀ PHƯƠNG PHÁP THỰC NGHIỆM

## 5.1 Môi trường phát triển và cấu hình biên dịch

Metadata được ghi tự động khi benchmark kết thúc. Máy thử nghiệm dùng Intel Core i7-1360P, 12 lõi vật lý và 16 bộ xử lý logic. Hệ điều hành là Ubuntu Linux; trình biên dịch GNU 13.3.0, CMake 3.28.3, C++17 và OpenMP 4.5. GCC 13.3 báo hỗ trợ đầy đủ OpenMP 4.5, phù hợp với macro `_OPENMP=201511` ghi trong metadata [6].

TABLECAP: Bảng 5.1. Môi trường thực nghiệm
| Thành phần | Cấu hình thực tế |
|---|---|
| CPU | 13th Gen Intel Core i7-1360P |
| Cấu trúc CPU | 12 lõi vật lý, 16 logical processors, P-core/E-core |
| Hệ điều hành | Ubuntu Linux |
| Trình biên dịch | GNU/G++ 13.3.0 |
| Chuẩn ngôn ngữ | C++17 |
| OpenMP | 4.5, `_OPENMP=201511` |
| CMake | 3.28.3 |
| Kiểu build | Release |
| Cờ chính | `-O3 -DNDEBUG -Wall -Wextra -Wpedantic` |
| Cờ target OpenMP | `-fopenmp` |
| `-march=native`, `-maes` | Không |
| AES-NI intrinsic | Không |

Không bật `-march=native` hoặc `-maes`; mã AES không gọi AES-NI intrinsic. Điều này giữ mục tiêu khảo sát OpenMP trên một bản AES phần mềm có thể đọc, nhưng không đại diện hiệu năng của thư viện mật mã tối ưu phần cứng. Target tuần tự không nhận `-fopenmp`, trong khi target song song và benchmark mới liên kết runtime OpenMP.

## 5.2 Cấu trúc hiện thực và khả năng tái lập

CMake xây các thư viện tĩnh `aes_core`, `crypto_core`, `crypto_core_omp`, `project_utils` và `image_core`. Bốn ứng dụng chính gồm CLI tuần tự, CLI OpenMP, benchmark và demo ảnh RGB. Script benchmark cấu hình Release, build, chạy CTest, thực thi ma trận đo rồi xác minh CSV. Script phân tích chỉ đọc dataset hiện có và sinh bảng/hình; hai workflow được tách để tránh vô tình thay raw data.

Benchmark sinh dữ liệu trong RAM bằng bộ sinh đồng dư tuyến tính 32 bit với seed cố định, kết hợp byte thấp của index. Dữ liệu cùng kích thước luôn giống nhau giữa các lần chạy. Một checksum nhẹ quan sát output sau phép biến đổi để ngăn trình biên dịch loại bỏ tính toán; checksum nằm ngoài vùng đo.

![Hình 5.1. Quy trình benchmark và phân tích dữ liệu](docs/report/assets/benchmark_pipeline.png){width=16.2}

Dữ liệu thô `aes_benchmark_raw.csv` có SHA-256 `915bbc26303860db0e5ae70dbd594eb53100ec8d33b7e0679dbdff53dd5eef19`. Script Milestone 5 tính lại mọi thống kê; sai khác tuyệt đối lớn nhất so với summary chỉ `5.00051555719e-10`, nằm trong tolerance biểu diễn số thực. Raw hash trước và sau phân tích giống nhau.

## 5.3 Chiến lược kiểm thử đúng đắn

Kiểm thử tuần tự dùng véc-tơ AES block trong Phụ lục F.1.1 và AES-CTR trong Phụ lục F.5.1 của NIST SP 800-38A [2]. Edge sizes gồm 0, 1, 15, 16, 17, 31, 32 và 33 byte, qua đó bao phủ rỗng, thiếu một byte, đúng block và partial block. Một test riêng kiểm tra carry big-endian từ `...12fffe` sang `...130000`.

Kiểm thử OpenMP mở rộng kích thước đến 65.536 byte và chạy 1, 2, 4, 8, 16 luồng. Mọi output phải bằng V0; hai lần chạy cùng cấu hình phải xác định; khứ hồi OpenMP–OpenMP và OpenMP–tuần tự phải khôi phục input; thread count 0 hoặc âm phải bị từ chối. Test ảnh tạo buffer 64 × 64 RGB xác định, kiểm tra PNG write/read và toàn bộ ma trận thread mà không phụ thuộc ảnh ngoài.

TABLECAP: Bảng 5.2. Tóm tắt kiểm thử đúng đắn
| Nhóm kiểm thử | Nội dung | Kết quả |
|---|---|---|
| AES block | Véc-tơ known-answer NIST F.1.1 | PASS |
| AES-CTR | Véc-tơ known-answer NIST F.5.1 | PASS |
| Edge size | 0, 1, 15, 16, 17, 31, 32, 33 byte | PASS |
| Counter | Phép cộng big-endian và truyền carry | PASS |
| Khứ hồi | CTR hai lần khôi phục input | PASS |
| V0/V1 | So sánh byte với 1/2/4/8/16 luồng | PASS |
| Tính xác định | Lặp lại và so sánh các thread count | PASS |
| Ảnh RGB | PNG round trip, encryption và recovery | PASS |
| CTest cuối | 3/3 test targets | PASS |

Correctness prerequisite cũng chạy trước benchmark cho từng kích thước: một ciphertext V0 được tạo, sau đó V1 ở năm thread count được so sánh byte-for-byte. Framework dừng ngay nếu có mismatch, nên không có mẫu hiệu năng nào được thu từ ciphertext sai.

## 5.4 Phương pháp benchmark

TABLECAP: Bảng 5.3. Ma trận benchmark chính thức
| Thuộc tính | Giá trị |
|---|---|
| Phiên bản | V0 tuần tự; V1 OpenMP |
| Kích thước | 1, 4, 16, 64, 256 MiB |
| OpenMP threads | 1, 2, 4, 8, 16 |
| Warm-up | 2 lượt/cấu hình |
| Measured runs | 10 lượt/cấu hình |
| Tổng cấu hình | 30 |
| Tổng raw samples | 300 |
| Lịch OpenMP | `schedule(static)` |
| Thứ tự | Theo size: V0, OMP1, OMP2, OMP4, OMP8, OMP16 |

Thời gian đo bằng `std::chrono::steady_clock` và chỉ bao quanh một lời gọi transform. Bên trong vùng đo có sinh counter, AES software, XOR; đối với V1 còn có parallel-region entry, team setup, work sharing, barrier và exit. Bên ngoài vùng đo có sinh/cấp phát input, mở rộng khóa, correctness comparison, checksum, console, CSV và toàn bộ file I/O.

Output được cấp đủ kích thước trước khi đo. Hàm transform vẫn gọi `resize(input.size())`, nhưng capacity đã đủ nên không reallocate; chi phí kiểm tra lời gọi này tồn tại ở cả V0 và V1. Hai warm-up cùng thực hiện đúng transform nhưng không ghi raw CSV. Mười lượt đo được giữ nguyên, không xóa outlier. Độ lệch chuẩn dùng mẫu số N−1.

Baseline T_seq là mean của V0 chuyên biệt cùng data size. OpenMP một luồng không được dùng làm tuần tự vì vẫn trả chi phí runtime, parallel region và barrier. Cách tách này cho phép đo trực tiếp overhead OpenMP một luồng thay vì che giấu nó trong baseline.

# CHƯƠNG 6. KẾT QUẢ THỰC NGHIỆM VÀ PHÂN TÍCH HIỆU NĂNG

## 6.1 Thời gian chạy và độ tăng tốc

Bảng 6.1 tổng hợp thời gian trung bình từ đúng 10 sample mỗi cấu hình. V0 tăng gần tuyến tính theo dung lượng: 10,135 ms ở 1 MiB và 2.597,531 ms ở 256 MiB. V1 một luồng luôn chậm hơn V0. Hai luồng giảm thời gian gần một nửa; tác động của bốn, tám và mười sáu luồng phụ thuộc rõ hơn vào kích thước.

TABLECAP: Bảng 6.1. Thời gian mã hóa trung bình (ms)
| Dữ liệu | V0 | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---|---:|---:|---:|---:|---:|---:|
| 1 MiB | 10,135 | 10,616 | 5,327 | 2,849 | 2,891 | 3,373 |
| 4 MiB | 40,702 | 42,508 | 21,371 | 13,170 | 10,692 | 7,397 |
| 16 MiB | 162,452 | 169,772 | 85,041 | 46,601 | 41,246 | 28,599 |
| 64 MiB | 653,163 | 679,033 | 341,246 | 178,367 | 143,910 | 107,946 |
| 256 MiB | 2.597,531 | 2.719,261 | 1.363,228 | 687,377 | 538,413 | 379,237 |

![Hình 6.1. Thời gian trung bình theo số luồng OpenMP](results/figures/runtime_vs_threads.png){width=16.2}

Ở 1 MiB, runtime nhỏ nhất quan sát được là 2,849 ms tại bốn luồng. Tám luồng tăng nhẹ lên 2,891 ms và mười sáu luồng tăng lên 3,373 ms. Vì vậy tải nhỏ đã đạt điểm lợi ích giảm dần sau bốn luồng trong dataset này. Đối với 4–256 MiB, mean runtime tiếp tục giảm đến 16 luồng, nhưng mức giảm không tỷ lệ với số worker.

![Hình 6.2. Thời gian trung bình theo kích thước dữ liệu](results/figures/runtime_vs_data_size.png){width=16.2}

Độ tăng tốc ở Bảng 6.2 dùng V0 làm baseline. Năm cấu hình OMP1 đều nhỏ hơn 1. Ở hai luồng, các size đạt 1,902–1,914×. Tại 16 luồng, speedup tăng từ 3,004× ở 1 MiB lên 6,849× ở 256 MiB. Không có cấu hình nào có speedup lớn hơn số luồng; toàn bộ kết quả là dưới tuyến tính.

TABLECAP: Bảng 6.2. Độ tăng tốc so với V0 tuần tự
| Dữ liệu | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---|---:|---:|---:|---:|---:|
| 1 MiB | 0,955 | 1,902 | 3,557 | 3,506 | 3,004 |
| 4 MiB | 0,958 | 1,905 | 3,090 | 3,807 | 5,502 |
| 16 MiB | 0,957 | 1,910 | 3,486 | 3,939 | 5,680 |
| 64 MiB | 0,962 | 1,914 | 3,662 | 4,539 | 6,051 |
| 256 MiB | 0,955 | 1,905 | 3,779 | 4,824 | 6,849 |

![Hình 6.3. Độ tăng tốc theo số luồng và đường tham chiếu tuyến tính](results/figures/speedup_vs_threads.png){width=16.2}

Đường lý tưởng S(p)=p trong Hình 6.3 chỉ là tham chiếu. Khoảng cách tăng ở p=8 và p=16 cho thấy chi phí song song cùng tài nguyên hữu hạn ngày càng quan trọng. Điều này không phủ nhận lợi ích tuyệt đối: với 256 MiB, 16 luồng vẫn nhanh hơn 8 luồng, nhưng tốc độ tăng thêm không tương ứng việc nhân đôi số luồng.

![Hình 6.4. Ảnh hưởng của kích thước dữ liệu đến độ tăng tốc](results/figures/speedup_vs_data_size.png){width=16.2}

## 6.2 Hiệu suất song song và chi phí một luồng

Hiệu suất hai luồng ổn định gần 95% ở cả năm kích thước. Với bốn luồng, hiệu suất dao động 77,26–94,47%; các giá trị thấp ở 4 và 16 MiB đi kèm độ biến thiên cao. Tại tám và mười sáu luồng, hiệu suất giảm rõ nhưng tải lớn giữ được tỷ lệ tốt hơn tải nhỏ.

TABLECAP: Bảng 6.3. Hiệu suất song song
| Dữ liệu | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---|---:|---:|---:|---:|---:|
| 1 MiB | 95,47% | 95,12% | 88,93% | 43,83% | 18,78% |
| 4 MiB | 95,75% | 95,23% | 77,26% | 47,58% | 34,39% |
| 16 MiB | 95,69% | 95,51% | 87,15% | 49,23% | 35,50% |
| 64 MiB | 96,19% | 95,70% | 91,55% | 56,73% | 37,82% |
| 256 MiB | 95,52% | 95,27% | 94,47% | 60,31% | 42,81% |

![Hình 6.5. Hiệu suất song song theo số luồng](results/figures/efficiency_vs_threads.png){width=16.2}

Ví dụ 256 MiB tăng speedup từ 4,824× lên 6,849× khi tăng 8 lên 16 luồng, trong khi efficiency giảm từ 60,31% xuống 42,81%. Cấu hình 16 luồng vẫn hoàn thành nhanh hơn, nhưng mỗi tài nguyên bổ sung đóng góp ít hơn. Đây là biểu hiện điển hình của diminishing returns trong strong scaling.

Chi phí OMP1 so với V0 được tính bằng `(T_omp1 − T_seq)/T_seq`. Overhead nằm trong 3,961–4,749% và không giảm đơn điệu khi dữ liệu tăng. Ở 64 MiB là 3,961%, nhưng tại 256 MiB tăng lại 4,686%. Do đó dữ liệu không hỗ trợ kết luận rằng chi phí tương đối của một luồng OpenMP liên tục biến mất theo kích thước.

TABLECAP: Bảng 6.4. Chi phí OpenMP một luồng so với V0
| Dữ liệu | V0 (ms) | OMP 1 (ms) | Overhead |
|---|---:|---:|---:|
| 1 MiB | 10,135 | 10,616 | 4,749% |
| 4 MiB | 40,702 | 42,508 | 4,437% |
| 16 MiB | 162,452 | 169,772 | 4,506% |
| 64 MiB | 653,163 | 679,033 | 3,961% |
| 256 MiB | 2.597,531 | 2.719,261 | 4,686% |

![Hình 6.6. Chi phí thời gian của OpenMP một luồng](results/figures/openmp_1thread_overhead.png){width=14.8}

## 6.3 Thông lượng mã hóa

Thông lượng tuần tự gần như ổn định quanh 98 MiB/s ở mọi size, còn OMP1 quanh 94 MiB/s. Hai luồng đạt xấp xỉ 188 MiB/s. Với nhiều luồng hơn, throughput tăng theo tải: OMP16 đạt mean 357,204 MiB/s ở 1 MiB và 675,723 MiB/s ở 256 MiB.

TABLECAP: Bảng 6.5. Thông lượng trung bình (MiB/s)
| Dữ liệu | V0 | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---|---:|---:|---:|---:|---:|---:|
| 1 MiB | 98,675 | 94,201 | 187,717 | 351,890 | 348,885 | 357,204 |
| 4 MiB | 98,279 | 94,103 | 187,177 | 320,172 | 375,933 | 568,429 |
| 16 MiB | 98,491 | 94,244 | 188,145 | 348,404 | 388,198 | 575,515 |
| 64 MiB | 98,009 | 94,252 | 187,555 | 360,225 | 445,796 | 597,452 |
| 256 MiB | 98,555 | 94,144 | 187,798 | 372,585 | 476,173 | 675,723 |

![Hình 6.7. Thông lượng theo số luồng OpenMP](results/figures/throughput_vs_threads.png){width=16.2}

Mean throughput lớn nhất quan sát được là 675,723 MiB/s tại 256 MiB/16 luồng. Một raw sample riêng lẻ đạt 787,776 MiB/s, nhưng không được dùng làm đại diện cấu hình. Báo cáo ưu tiên mean trên 10 lần đo và trình bày variability riêng.

Ở 1 MiB, mean throughput OMP16 nhỉnh hơn OMP4 dù mean runtime OMP4 thấp hơn. Nguyên nhân toán học là summary lấy trung bình các giá trị `size/time` theo từng run; hàm nghịch đảo làm mean throughput nhạy với những run rất nhanh trong cấu hình CV cao. Kết quả này không đủ để gọi OMP16 là tốt hơn về runtime đại diện.

![Hình 6.8. Thông lượng theo kích thước dữ liệu](results/figures/throughput_vs_data_size.png){width=16.2}

Hình 6.8 cho thấy V0, OMP1 và OMP2 ổn định sớm, trong khi OMP8/OMP16 tăng rõ theo size. Tải lớn hơn cung cấp nhiều block cho mỗi worker và làm chi phí vùng parallel nhỏ hơn so với tổng tính toán. Tuy nhiên, xu hướng throughput không tự chứng minh memory bandwidth saturation hoặc bottleneck cụ thể.

## 6.4 Độ biến thiên, khả năng mở rộng và nút thắt

Hệ số biến thiên (coefficient of variation — CV) bằng sample standard deviation chia mean. CV thấp nhất là 0,104859% tại OpenMP 64 MiB/1 luồng; cao nhất là 34,987966% tại 1 MiB/16 luồng. Những trường hợp cao khác gồm 4 MiB/4 luồng 26,792%, 4 MiB/16 luồng 24,014%, 16 MiB/16 luồng 16,630% và 16 MiB/4 luồng 14,011%.

TABLECAP: Bảng 6.6. Một số cực trị độ biến thiên thời gian
| Cấu hình | Mean (ms) | Độ lệch chuẩn (ms) | CV |
|---|---:|---:|---:|
| OMP 64 MiB / 1 luồng | 679,033 | 0,712 | 0,105% |
| V0 256 MiB | 2.597,531 | 2,956 | 0,114% |
| OMP 16 MiB / 4 luồng | 46,601 | 6,529 | 14,011% |
| OMP 4 MiB / 16 luồng | 7,397 | 1,776 | 24,014% |
| OMP 4 MiB / 4 luồng | 13,170 | 3,529 | 26,792% |
| OMP 1 MiB / 16 luồng | 3,373 | 1,180 | 34,988% |

![Hình 6.9. Hệ số biến thiên của 30 cấu hình](results/figures/variability_cv.png){width=15.7}

Evidence đo được gồm: OMP1 luôn chậm hơn V0; mọi multi-thread speedup đều dưới tuyến tính; efficiency giảm ở p cao; 1 MiB ngừng cải thiện sau bốn luồng; và một số cấu hình high-thread có CV lớn. Các kết quả này phù hợp với khả năng chi phí tạo nhóm, barrier, scheduling, cache/memory contention, worker không đồng nhất, turbo và thermal ảnh hưởng đến thời gian.

Tuy nhiên, thí nghiệm không thu hardware counters, bandwidth, cache miss, core placement, power hoặc temperature. Vì thế không thể kết luận memory bandwidth đã bão hòa tại một số luồng, hoặc một anomaly chắc chắn do E-core. `OMP_PROC_BIND` và `OMP_PLACES` đều unset; run order cố định; hoạt động nền của hệ điều hành không được cô lập. Các yếu tố trên là giả thuyết kỹ thuật hợp lý, không phải nguyên nhân đã chứng minh.

Về strong scaling, tải 1 MiB có điểm diminishing rõ sau p=4. Với 4–256 MiB, runtime vẫn giảm đến p=16 nhưng hiệu suất p=16 chỉ từ 34,39% đến 42,81%. Tải lớn sử dụng số luồng cao hiệu quả hơn: speedup p=16 tăng từ 3,004× lên 6,849×. Cụm “best observed” chỉ mô tả ma trận này; không có thread count tối ưu phổ quát cho máy, dữ liệu hoặc điều kiện khác.

# CHƯƠNG 7. TRÌNH DIỄN MÃ HÓA ẢNH RGB

## 7.1 Quy trình dữ liệu RGB

Ảnh `data/input/test.png` là PNG non-interlaced, RGB 8 bit mỗi kênh, kích thước 1086 × 1448. Loader giải mã container thành 1.572.528 pixel và 4.717.584 byte xen kẽ. Đây mới là plaintext đưa vào AES; các chunk, metadata và dữ liệu nén của PNG không được mã hóa trong demo.

Pipeline gồm: decode PNG; xác minh kích thước RGB; mã hóa V0; mã hóa V1 và so sánh; ghi ciphertext bytes trực tiếp thành ảnh RGB; gọi lại CTR để giải mã; so sánh buffer; rồi ghi ảnh recovered. Ba ảnh chính giữ cùng chiều rộng, chiều cao và ba channel.

TABLECAP: Bảng 7.1. Thông số ảnh trình diễn
| Thuộc tính | Giá trị xác minh |
|---|---|
| Tệp nguồn | `data/input/test.png` |
| Định dạng nguồn | PNG, RGB 8-bit, non-interlaced |
| Kích thước | 1086 × 1448 × 3 |
| Tổng pixel | 1.572.528 |
| RGB bytes | 4.717.584 |
| AES blocks | 294.849 |
| Threads kiểm tra | 1, 2, 4, 8, 16 |

Module ảnh nằm ngoài crypto. `RGBImage` chỉ cung cấp vector byte; AES-CTR không biết ý nghĩa từng byte. Thiết kế này cho phép cùng transform dùng cho tệp nhị phân, dữ liệu benchmark và ảnh mà không nhân bản mã mật mã.

## 7.2 Ảnh gốc, trực quan hóa bản mã và ảnh khôi phục

Hình 7.1 là artifact quan trọng nhất của demo. Panel giữa không phải tệp PNG nguồn bị mã hóa toàn bộ. Sau khi AES-CTR tạo ciphertext có cùng chiều dài, mỗi ba byte liên tiếp được diễn giải trực tiếp thành R, G, B và ghi vào một PNG mới để có thể quan sát.

![Hình 7.1. So sánh ảnh RGB gốc, trực quan hóa ciphertext và ảnh khôi phục](docs/report/assets/rgb_demo_comparison_report.png){width=16.2}

Không có normalize, equalize histogram, recolor, chèn noise hoặc shuffle pixel. Vì vậy mỗi giá trị màu trong `encrypted_rgb.png` tương ứng trực tiếp một byte AES output. Ciphertext visualization không giữ cấu trúc không gian nhìn thấy của ảnh gốc, nhưng hình thức noise-like không phải chứng minh bảo mật.

Histogram hỗ trợ quan sát sự khác nhau về phân bố channel. Các đường ciphertext gần phẳng hơn so với phân bố R/G/B có cấu trúc của ảnh gốc. Tuy nhiên histogram chỉ là minh họa; một thuật toán yếu cũng có thể tạo ảnh trông ngẫu nhiên, và một phép kiểm tra thị giác không thay thế phân tích mật mã.

![Hình 7.2. Histogram các kênh RGB gốc và ciphertext](results/demo/rgb_histograms.png){width=15.5}

## 7.3 Xác minh đầu-cuối

Script chạy ảnh thật qua năm thread count. Actual team sizes lần lượt đúng 1, 2, 4, 8 và 16. Mỗi ciphertext OpenMP bằng ciphertext tuần tự byte-for-byte. Sau giải mã, số byte channel sai bằng 0, pixel sai bằng 0, MSE bằng 0 và PSNR vô cùng.

TABLECAP: Bảng 7.2. Kết quả xác minh ảnh RGB
| Phép xác minh | Kết quả |
|---|---|
| Sequential vs OMP 1 | PASS, actual 1 |
| Sequential vs OMP 2 | PASS, actual 2 |
| Sequential vs OMP 4 | PASS, actual 4 |
| Sequential vs OMP 8 | PASS, actual 8 |
| Sequential vs OMP 16 | PASS, actual 16 |
| Mismatched RGB bytes/channels | 0 |
| Mismatched pixels | 0 |
| MSE | 0 |
| PSNR | infinity |

Hash SHA-256 được tính trên decoded RGB buffers, không phải container PNG. Original và recovered cùng giá trị `61ec18501b6e71360705ea01db22928d1ae696466dd961bdad801b15d909bcee`; ciphertext là `3fd016dd276aa23b58d5ca7142a0c2f2da0fd21bad5259139e2714be90577694`. Hai kiểm tra độc lập cùng đạt: original bằng recovered và original khác ciphertext.

Validation được thực hiện trước khi ghi file trong C++ và lặp lại sau khi mở ba PNG bằng Python. Cách kiểm tra hai tầng phát hiện cả lỗi crypto lẫn lỗi encode/decode. PNG nguồn và PNG recovered không cần giống byte container vì encoder và metadata có thể khác; tiêu chí đúng là decoded pixels giống nhau.

## 7.4 Diễn giải và giới hạn bảo mật

Biên block AES không cần trùng biên pixel. Một block có thể chứa năm pixel đầy đủ và một channel của pixel thứ sáu; block sau tiếp tục hai channel còn lại. Mỗi worker vẫn nhận block CTR theo chỉ số, không nhận row ảnh hoặc channel. Vì vậy demo không thay đổi chiến lược song song đã benchmark.

Final demo dùng tám actual threads và ghi thời gian 47,097028 ms cho V0, 13,809579 ms cho mã hóa V1 và 13,168783 ms cho giải mã V1; throughput tương ứng 95,527 và 325,791 MiB/s. Đây là demo timing một lần, không có warm-up/repetition chính thức, nên không được thêm vào CSV hoặc dùng để kết luận speedup.

Khóa và counter cố định làm output xác định và so sánh được với các milestone trước. Trong hệ thống thật, mỗi thông điệp dưới cùng khóa phải có counter/nonce sequence duy nhất. Ngoài ra, ứng dụng cần quản lý khóa, xác thực dữ liệu, xử lý lỗi và có thể dùng chế độ authenticated encryption; các nội dung này nằm ngoài phạm vi đề tài.

# CHƯƠNG 8. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 8.1 Kết luận chính

Đề tài đã xây dựng chuỗi hoàn chỉnh từ lõi AES-128 tuần tự đến AES-CTR OpenMP, benchmark có kiểm soát, phân tích thống kê và trình diễn ảnh RGB. Correctness được thiết lập bằng véc-tơ NIST, edge cases, counter big-endian, determinism, so sánh V0/V1 ở năm thread count và exact image recovery. Không có mismatch trong CTest hoặc demo.

Phân tích phụ thuộc chỉ ra vòng lặp khối CTR không có RAW, WAR, WAW hoặc loop-carried dependency. Counter được tính trực tiếp từ chỉ số; mỗi iteration ghi miền output không giao nhau; AES expanded key chỉ đọc. Do đó block-level parallelism được hiện thực không cần lock, atomic hay critical section. `default(none)` và bảng shared/private làm ranh giới dữ liệu tường minh.

Kết quả đo chứng minh OpenMP tạo lợi ích đáng kể với đủ tải, nhưng scaling dưới tuyến tính. Hai luồng đạt khoảng 1,90× và gần 95% efficiency. Với 256 MiB/16 luồng, speedup là 6,849×, efficiency 42,81% và mean throughput cao nhất 675,723 MiB/s. Ngược lại, 1 MiB tốt nhất về mean runtime ở bốn luồng và suy giảm sau đó. OpenMP một luồng có overhead 3,961–4,749% so với V0.

Demo ảnh xác nhận tính tổng quát của byte-stream design. 4.717.584 RGB bytes được mã hóa thành 294.849 block, ciphertext OpenMP giống V0 ở 1/2/4/8/16 luồng, và recovered buffer có 0 byte cùng 0 pixel sai. Kết quả liên kết trực quan với bằng chứng số mà không dùng hình ảnh noise-like như một chứng minh bảo mật.

## 8.2 Giới hạn của nghiên cứu

Thí nghiệm chỉ chạy trên một Intel Core i7-1360P có kiến trúc lai. Không cố định affinity, placement, CPU frequency, turbo hoặc thermal state; background OS và run order cố định có thể ảnh hưởng variability. Mười sample mỗi cấu hình đủ cho thống kê mô tả ban đầu nhưng chưa mô tả đầy đủ phân bố dài hạn.

Chỉ `schedule(static)` được thử. V1 tạo parallel region mới cho mỗi transform; chưa khảo sát persistent region hoặc batch work. Không thu hardware counters, cache misses hoặc memory bandwidth, nên bottleneck chỉ được thảo luận dưới dạng phù hợp với evidence. False sharing ở biên chunk chưa được định lượng.

AES là bản software rõ ràng, không dùng AES-NI, vectorization tường minh hay thư viện tối ưu. Formal timing loại trừ file I/O, input generation và key expansion, vì vậy kết quả mô tả compute kernel chứ không phải latency đầy đủ của ứng dụng lưu trữ. CTR cung cấp confidentiality nhưng không authentication. Khóa/counter cố định chỉ phù hợp coursework.

## 8.3 Hướng phát triển

Hướng thứ nhất là so sánh software AES với AES-NI trong cùng phương pháp đo, giữ V0/V1 rõ ràng và báo cáo tác động của intrinsic lên tỷ lệ overhead OpenMP. Hướng thứ hai là kiểm soát `OMP_PROC_BIND`, `OMP_PLACES`, pinning P-core/E-core và so sánh static, dynamic, guided schedules để tách ảnh hưởng của heterogeneity.

Một persistent OpenMP region hoặc xử lý batch nhiều ảnh có thể giảm chi phí tạo nhóm. Các thí nghiệm nên thu hardware performance counters, tần số, nhiệt độ và bandwidth để kiểm tra giả thuyết bottleneck thay vì suy diễn từ runtime. Có thể mở rộng sang AES-256, authenticated encryption, video theo frame, GPU hoặc nhiều máy, nhưng cần giữ nguyên nguyên tắc correctness-first và baseline công bằng.

Cuối cùng, một ứng dụng thực tế cần nonce độc nhất, sinh và lưu khóa an toàn, metadata định dạng, authentication tag và xử lý lỗi. Những mở rộng đó biến prototype học thuật thành pipeline bảo mật hoàn chỉnh, đồng thời tạo thêm bài toán song song về batching, I/O overlap và cân bằng tải.

# TÀI LIỆU THAM KHẢO

[1] National Institute of Standards and Technology, “Advanced Encryption Standard (AES),” FIPS PUB 197-upd1, Gaithersburg, MD, May 2023. DOI: 10.6028/NIST.FIPS.197-upd1.

[2] M. Dworkin, “Recommendation for Block Cipher Modes of Operation: Methods and Techniques,” NIST Special Publication 800-38A, Dec. 2001. DOI: 10.6028/NIST.SP.800-38A.

[3] OpenMP Architecture Review Board, “OpenMP Application Programming Interface, Version 4.5,” Nov. 2015. Available: https://www.openmp.org/wp-content/uploads/openmp-4.5.pdf.

[4] Intel Corporation, “Intel Core i7-1360P Processor Specifications,” Intel Product Specifications. Available: https://www.intel.com/content/www/us/en/products/sku/232155/intel-core-i71360p-processor-18m-cache-up-to-5-00-ghz/specifications.html.

[5] G. M. Amdahl, “Validity of the Single Processor Approach to Achieving Large Scale Computing Capabilities,” in AFIPS Spring Joint Computer Conference, 1967, pp. 483–485. DOI: 10.1145/1465482.1465560.

[6] Free Software Foundation, “GNU Offloading and Multi Processing — GCC 13.3.0 Documentation,” 2024. Available: https://gcc.gnu.org/onlinedocs/gcc-13.3.0/libgomp.pdf.
