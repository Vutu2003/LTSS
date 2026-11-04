# CHƯƠNG 1. GIỚI THIỆU VÀ TỔNG QUAN ĐỀ TÀI

## 1.1 Bối cảnh và câu hỏi nghiên cứu

Dữ liệu ảnh ngày càng xuất hiện trong nhiều hệ thống có yêu cầu bảo mật như lưu trữ hồ sơ, truyền dữ liệu quan sát, trao đổi tài liệu và xử lý nội dung số. Một ảnh có độ phân giải trung bình đã chứa hàng triệu giá trị màu; tập ảnh hoặc chuỗi khung hình làm khối lượng dữ liệu tăng nhanh hơn nữa. Mã hóa bảo đảm tính bí mật nhưng đồng thời bổ sung một lượng tính toán đáng kể vào đường xử lý dữ liệu. Khi bộ xử lý đa lõi đã trở thành nền tảng phổ biến, việc khai thác song song mức luồng (thread-level parallelism) là hướng trực tiếp để rút ngắn thời gian tính toán mà không cần thay đổi thiết bị.

Chuẩn mã hóa tiên tiến (Advanced Encryption Standard — AES) là mã khối được NIST chuẩn hóa, xử lý khối 128 bit và hỗ trợ khóa 128, 192 hoặc 256 bit [1]. Bản thân các vòng biến đổi của một khối AES có quan hệ phụ thuộc tuần tự; tuy nhiên, khả năng xử lý song song còn phụ thuộc mạnh vào chế độ hoạt động. Chế độ bộ đếm (Counter Mode — CTR) tạo dòng khóa bằng cách mã hóa các giá trị bộ đếm khác nhau rồi XOR với dữ liệu. Mỗi giá trị bộ đếm có thể suy ra trực tiếp từ bộ đếm ban đầu và chỉ số khối, nhờ đó các khối dữ liệu không phụ thuộc kết quả của nhau [2]. Đây là đặc tính phù hợp với mô hình chia sẻ bộ nhớ của OpenMP.

Câu hỏi nghiên cứu của đề tài là: các khối độc lập của AES-CTR có thể được song song hóa hiệu quả bằng OpenMP trên CPU đa lõi hay không, và với những kích thước dữ liệu nào, cách song song hóa này đem lại lợi ích hiệu năng đáng kể? Ảnh RGB cung cấp ngữ cảnh ứng dụng trực quan; đơn vị tính toán được phân phối vẫn là khối AES-CTR 16 byte.

## 1.2 Mục tiêu, phạm vi và đóng góp

Đề tài xây dựng bản AES-128-CTR tuần tự V0 làm tham chiếu đúng đắn và baseline hiệu năng; phân tích phụ thuộc dữ liệu để hiện thực V1 OpenMP; đánh giá thời gian, độ tăng tốc, hiệu suất, thông lượng và độ biến thiên trên dữ liệu hiện có; sau đó kiểm chứng khôi phục chính xác một ảnh RGB thật. Véc-tơ NIST, kiểm thử kích thước biên, tính xác định và so sánh V0/V1 là điều kiện tiên quyết trước khi diễn giải hiệu năng.

Phạm vi tính toán là CPU đa lõi dùng OpenMP 4.5 và C++17. Thuật toán là AES-128 viết bằng phần mềm, không dùng AES-NI, SIMD tường minh, GPU hoặc thư viện mật mã ngoài. Chế độ CTR cung cấp tính bí mật nhưng không cung cấp xác thực hay toàn vẹn; đề tài không xây dựng hệ thống quản lý khóa sản xuất. Khóa và bộ đếm cố định chỉ phục vụ tái lập học thuật.

Các đóng góp kỹ thuật chính gồm: một lõi AES-128 có thể đọc và kiểm chứng; phép biến đổi AES-CTR tuần tự hỗ trợ khối cuối không đủ 16 byte; chứng minh phạm vi ghi không giao nhau và bộ đếm độc lập; hiện thực OpenMP với `default(none)` và `schedule(static)`; bộ kiểm thử tuần tự, song song và ảnh; framework benchmark 300 mẫu; phân tích thống kê cùng 9 biểu đồ hiệu năng; và demo RGB có khôi phục chính xác. Toàn bộ kết luận định lượng trong báo cáo lấy từ CSV và artifact của dự án, không nội suy từ tài liệu bên ngoài.

Phân tích giữ nguyên các kết quả không lý tưởng: OpenMP một luồng chậm hơn V0, đầu vào 1 MiB suy giảm sau bốn luồng, độ tăng tốc dưới tuyến tính và một số cấu hình có độ biến thiên cao. Các quan sát này giúp xác định giới hạn thực tế của song song mức luồng.

## 1.3 Kiến trúc tổng thể

Thiết kế phân tách rõ biểu diễn dữ liệu khỏi lõi mật mã. Dữ liệu nhị phân hoặc ảnh PNG được chuyển thành `std::vector<uint8_t>`. Lõi AES chỉ mã hóa một khối 16 byte; lớp CTR sinh bộ đếm, gọi AES và XOR. V1 OpenMP tái sử dụng nguyên vẹn hai thành phần này rồi phân phối vòng lặp khối. Benchmark và demo ảnh là các ứng dụng ở tầng trên, không làm thay đổi thuật toán.

![Hình 1.1. Kiến trúc tổng thể của hệ thống](docs/report/assets/system_architecture.png){width=14.5}

CMake duy trì tách biệt giữa thư viện tuần tự `crypto_core` và `crypto_core_omp`. Target tuần tự không liên kết OpenMP; target song song nhận `-fopenmp` qua `OpenMP::OpenMP_CXX`. Cách tổ chức này bảo đảm V0 là baseline độc lập, tránh việc runtime OpenMP vô tình ảnh hưởng cấu hình tuần tự.

## 1.4 Tổ chức báo cáo

Chương 2 trình bày AES-128, CTR, thuật toán tuần tự và biểu diễn dữ liệu RGB. Chương 3 phân tích đơn vị song song, phụ thuộc dữ liệu, shared/private và hiện thực OpenMP, cùng bằng chứng đúng đắn. Chương 4 tập hợp môi trường, phương pháp benchmark và toàn bộ kết quả hiệu năng. Chương 5 trình diễn ảnh RGB, thảo luận ý nghĩa thực nghiệm, kết luận và hướng phát triển.

# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT AES-CTR VÀ THIẾT KẾ THUẬT TOÁN

## 2.1 AES-128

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

## 2.3 Thuật toán tuần tự và biểu diễn ảnh RGB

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

Module `RGBImage` lưu `width`, `height` và vector pixel theo dạng xen kẽ `R G B R G B ...`. Phương thức `validate()` yêu cầu kích thước dương và `pixels.size() = width × height × 3`. Loader PNG riêng của dự án kiểm tra chữ ký, CRC chunk, layout và giải nén scanline bằng zlib; ảnh RGB, RGBA, grayscale và palette được quy về RGB 8-bit khi thuộc tập hỗ trợ.

Mỗi pixel có ba byte trong khi khối AES có 16 byte. Vì 16 không chia hết cho 3, một biên khối có thể cắt giữa các kênh của cùng pixel. Điều này không làm mất tính đúng đắn: CTR coi đầu vào là byte stream, còn ngữ nghĩa pixel chỉ được khôi phục sau khi toàn bộ byte được giải mã.

![Hình 2.3. Ánh xạ bộ đệm RGB vào các khối AES-CTR](docs/report/assets/rgb_aes_mapping.png){width=16.0}

Số khối được tính bằng ceil(N/16) với N là số byte của bộ đệm. Loader ảnh và lõi mật mã được tách biệt: RGBImage giữ ý nghĩa pixel, còn CTR chỉ xử lý byte stream. Kích thước và kết quả của ảnh trình diễn thực tế được đối chiếu ở Chương 5.

## 2.4 Vì sao CTR phù hợp với song song hóa

Trong CTR, dòng khóa của một khối chỉ phụ thuộc khóa, bộ đếm ban đầu và chỉ số khối. Không cần chờ ciphertext của khối trước, nên thay đổi thứ tự xử lý không làm thay đổi kết quả. Hàm make_counter() xây dựng bộ đếm cục bộ từ chỉ số thay vì tăng một bộ đếm mutable dùng chung; đây là điều kiện để phân phối các khối cho những luồng độc lập.

Ngược lại, các vòng bên trong một khối AES phải tiếp nối trạng thái của nhau. Đề tài vì vậy giữ nguyên mã hóa từng khối tuần tự và song song hóa vòng lặp ngoài. Việc phân chia miền đầu ra, chứng minh không có phụ thuộc giữa iterations và phân loại biến được tập trung trong Chương 3.

# CHƯƠNG 3. SONG SONG HÓA BẰNG OPENMP VÀ HIỆN THỰC

## 3.1 Cơ hội song song và đơn vị công việc

Vòng lặp nóng của CTR là vòng theo `block_index`. Mỗi iteration thực hiện một phép mã hóa AES tương đối nặng và tối đa 16 phép XOR. Vòng XOR bên trong quá ngắn để trở thành cấp work-sharing; các vòng AES bên trong một khối lại có phụ thuộc trạng thái. Vì vậy cấp song song phù hợp là tập các khối CTR.

CODE:
for (std::size_t block_index = 0;
     block_index < block_count; ++block_index) {
    // Tạo counter, mã hóa AES và XOR khối tương ứng.
}

Một lần lặp OpenMP tương ứng một khối AES-CTR độc lập 16 byte; khối cuối, nếu có, chỉ chứa số byte còn lại. Đây là ánh xạ công việc trung tâm của đề tài. Nếu Gaussian Blur thường phân phối vòng lặp theo hàng ảnh y, AES-CTR phân phối vòng lặp theo block_index. Sự khác nhau nằm ở đơn vị dữ liệu độc lập của thuật toán, không phải ở việc đầu vào có phải ảnh hay không.

EQ: Gaussian Blur: đơn vị song song = hàng ảnh y
EQ: AES-CTR: đơn vị song song = khối AES block_index

OpenMP sử dụng mô hình bộ nhớ chia sẻ: vùng parallel tạo nhóm luồng, còn chỉ thị for phân phối các iterations hợp lệ [3]. Toàn bộ worker truy cập cùng bộ đệm và khóa trong một tiến trình; tính an toàn phụ thuộc miền truy cập của mỗi iteration.

## 3.2 Phân tích phụ thuộc và tranh chấp dữ liệu

Với đầu vào N byte, iteration i sở hữu miền:

EQ: startᵢ = 16i
EQ: endᵢ = min(16i + 15, N − 1)

Nếu i < j thì `end_i ≤ 16i + 15 < 16(i+1) ≤ 16j = start_j`; hai miền không giao nhau. Khối cuối một phần chỉ làm miền cuối ngắn hơn. Bằng chứng này loại bỏ phụ thuộc ghi-sau-ghi (WAW) giữa iterations.

TABLECAP: Bảng 3.1. Phân tích phụ thuộc dữ liệu giữa các khối CTR
| Loại phụ thuộc | Có tồn tại? | Lập luận |
|---|---|---|
| Đọc-sau-ghi (RAW) | Không | Không iteration nào đọc output của iteration khác |
| Ghi-sau-đọc (WAR) | Không | Input, khóa và counter ban đầu chỉ được đọc |
| Ghi-sau-ghi (WAW) | Không | Các miền `output[16i ... end_i]` không giao nhau |
| Phụ thuộc mang qua vòng lặp | Không | Counter được suy ra trực tiếp từ chỉ số i |

Không có phụ thuộc mang qua vòng lặp (loop-carried dependency). Thứ tự logic 0, 1, 2 chỉ xác định counter và vị trí output, không bắt buộc thứ tự thời gian. Runtime có thể thực thi block 7 trước block 2 mà kết quả cuối vẫn giống V0.

Thiết kế không có race kiến trúc: đầu vào và khóa không bị ghi, counter cục bộ, miền output không giao nhau và vector không thay đổi cấu trúc. Các kiểm thử lặp lại cùng thread count và so sánh với V0 bổ sung bằng chứng thực nghiệm cho lập luận này. Tuy nhiên, an toàn đúng đắn không đồng nghĩa hiệu năng tuyến tính.

## 3.3 Dữ liệu shared/private và cấu trúc OpenMP

Phân loại đúng phạm vi dữ liệu là điều kiện cốt lõi để tránh race. `input`, đối tượng AES, `initial_counter` và `block_count` được chia sẻ nhưng chỉ đọc. `output` cũng được chia sẻ ở mức container, song đã được resize trước vùng song song và mỗi iteration chỉ ghi miền riêng. Không có thao tác `push_back`, `resize` hoặc thay đổi metadata vector trong vùng parallel.

TABLECAP: Bảng 3.2. Phân loại shared/private trong hiện thực OpenMP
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

V1 sử dụng một vùng `parallel` tường minh để vừa lấy kích thước nhóm vừa phân phối vòng lặp. Cấu trúc rút gọn như sau:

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
        // Counter cục bộ, AES(counter), XOR miền riêng.
    }
}

`default(none)` biến sai sót phạm vi thành lỗi biên dịch thay vì ngầm chia sẻ. `single` ghi kích thước nhóm đúng một lần rồi có barrier ngầm. `omp for` cũng có barrier ngầm ở cuối vì không dùng `nowait`; khi hàm trả về, toàn bộ output đã hoàn thành.

Không có `critical`, `atomic`, mutex hay lock trong hot loop. Cũng không có counter mutable dùng chung. Việc loại bỏ đồng bộ theo block là thiết yếu: nếu mỗi block 16 byte phải khóa trước khi nhận counter hoặc ghi output, chi phí đồng bộ có thể lớn hơn phần AES hữu ích và làm mất khả năng mở rộng.

![Hình 3.1. Phân phối các khối AES-CTR bằng lịch tĩnh](docs/report/assets/openmp_block_distribution.png){width=16.0}

Hình 3.1 minh họa trường hợp bốn luồng để dễ đọc. Với `schedule(static)`, các đoạn chỉ số được gán trước; block cuối có thể tạo chênh lệch rất nhỏ nhưng không đáng kể so với hàng chục nghìn đến hàng triệu block của benchmark. Số luồng được yêu cầu theo từng lời gọi và không thay đổi cấu hình OpenMP toàn cục.

Mỗi khối đầy đủ có cùng mười vòng AES và tối đa 16 phép XOR; chỉ khối cuối có thể khác số byte XOR. Vì công việc gần đồng đều, schedule(static) giảm chi phí điều phối và giữ các đoạn chỉ số liên tiếp gần nhau trong bộ nhớ. Thí nghiệm chỉ khảo sát lịch này, nên không kết luận nó tối ưu so với dynamic hoặc guided.

## 3.4 Kiến trúc hiện thực và kiểm chứng đúng đắn

CMake xây các thư viện tĩnh `aes_core`, `crypto_core`, `crypto_core_omp`, `project_utils` và `image_core`. Bốn ứng dụng chính gồm CLI tuần tự, CLI OpenMP, benchmark và demo ảnh RGB. Script benchmark cấu hình Release, build, chạy CTest, thực thi ma trận đo rồi xác minh CSV. Script phân tích chỉ đọc dataset hiện có và sinh bảng/hình; hai workflow được tách để tránh vô tình thay raw data.

Đối tượng AES128 mở rộng khóa một lần; encrypt_block() chỉ đọc round_keys_ và tạo state cục bộ cho mỗi lời gọi. S-box và hằng số vòng không thay đổi. Kiểm tra thân hàm xác nhận không có trạng thái mutable toàn cục, do đó chia sẻ một đối tượng AES giữa các worker không tạo tranh chấp. V0 và V1 dùng cùng lõi AES và hàm sinh bộ đếm, chỉ khác cách thực thi vòng lặp khối.

Kiểm thử tuần tự dùng véc-tơ AES block trong Phụ lục F.1.1 và AES-CTR trong Phụ lục F.5.1 của NIST SP 800-38A [2]. Edge sizes gồm 0, 1, 15, 16, 17, 31, 32 và 33 byte, qua đó bao phủ rỗng, thiếu một byte, đúng block và partial block. Một test riêng kiểm tra carry big-endian từ `...12fffe` sang `...130000`.

Kiểm thử OpenMP mở rộng kích thước đến 65.536 byte và chạy 1, 2, 4, 8, 16 luồng. Mọi output phải bằng V0; hai lần chạy cùng cấu hình phải xác định; khứ hồi OpenMP–OpenMP và OpenMP–tuần tự phải khôi phục input; thread count 0 hoặc âm phải bị từ chối. Test ảnh tạo buffer 64 × 64 RGB xác định, kiểm tra PNG write/read và toàn bộ ma trận thread mà không phụ thuộc ảnh ngoài.

TABLECAP: Bảng 3.3. Tóm tắt kiểm thử đúng đắn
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

# CHƯƠNG 4. PHƯƠNG PHÁP THỰC NGHIỆM VÀ PHÂN TÍCH HIỆU NĂNG

## 4.1 Môi trường và phương pháp thực nghiệm

Máy thực nghiệm sử dụng Intel Core i5-13400F. Kiểm tra cục bộ bằng lscpu và /proc/cpuinfo xác nhận một socket, 10 lõi vật lý và 16 bộ xử lý logic; bảng topology cho thấy sáu lõi có hai logical CPUs mỗi lõi và bốn lõi có một logical CPU mỗi lõi, phù hợp cấu hình 6 P-core và 4 E-core của Intel [4]. Hệ điều hành thuộc Ubuntu Linux. Hồ sơ build và metadata của thí nghiệm xác nhận GNU/G++ 13.3.0, CMake 3.28.3, C++17, OpenMP 4.5 và _OPENMP=201511 [6].

TABLECAP: Bảng 4.1. Môi trường thực nghiệm
| Thành phần | Cấu hình thực tế |
|---|---|
| CPU | Intel Core i5-13400F |
| Cấu trúc CPU | 10 lõi vật lý; 6 P-core, 4 E-core; 16 logical CPUs |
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

Benchmark sinh dữ liệu trong RAM bằng bộ sinh đồng dư tuyến tính 32 bit với seed cố định, kết hợp byte thấp của index. Dữ liệu cùng kích thước luôn giống nhau giữa các lần chạy. Một checksum nhẹ quan sát output sau phép biến đổi để ngăn trình biên dịch loại bỏ tính toán; checksum nằm ngoài vùng đo.

![Hình 4.1. Quy trình benchmark và phân tích dữ liệu](docs/report/assets/benchmark_pipeline.png){width=16.2}

Dữ liệu thô `aes_benchmark_raw.csv` có SHA-256 `915bbc26303860db0e5ae70dbd594eb53100ec8d33b7e0679dbdff53dd5eef19`. Script Milestone 5 tính lại mọi thống kê; sai khác tuyệt đối lớn nhất so với summary chỉ `5.00051555719e-10`, nằm trong tolerance biểu diễn số thực. Raw hash trước và sau phân tích giống nhau.

TABLECAP: Bảng 4.2. Ma trận benchmark chính thức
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

Báo cáo không khớp mô hình để ước lượng f, vì phép đo thật còn chịu overhead OpenMP, cache, bộ nhớ, năng lực worker không đồng nhất và tần số động. Thí nghiệm là dạng mở rộng mạnh (strong scaling): với mỗi kích thước dữ liệu, tổng bài toán được giữ cố định khi tăng số luồng. Quét nhiều kích thước giúp quan sát ảnh hưởng của tải, nhưng không phải mở rộng yếu vì công việc trên mỗi luồng không được giữ cố định.

## 4.2 Thời gian chạy và độ tăng tốc

Bảng 4.3 tổng hợp thời gian trung bình từ đúng 10 sample mỗi cấu hình. V0 tăng gần tuyến tính theo dung lượng: 10,135 ms ở 1 MiB và 2.597,531 ms ở 256 MiB. V1 một luồng luôn chậm hơn V0. Hai luồng giảm thời gian gần một nửa; tác động của bốn, tám và mười sáu luồng phụ thuộc rõ hơn vào kích thước.

TABLECAP: Bảng 4.3. Thời gian mã hóa trung bình (ms)
| Dữ liệu | V0 | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---|---:|---:|---:|---:|---:|---:|
| 1 MiB | 10,135 | 10,616 | 5,327 | 2,849 | 2,891 | 3,373 |
| 4 MiB | 40,702 | 42,508 | 21,371 | 13,170 | 10,692 | 7,397 |
| 16 MiB | 162,452 | 169,772 | 85,041 | 46,601 | 41,246 | 28,599 |
| 64 MiB | 653,163 | 679,033 | 341,246 | 178,367 | 143,910 | 107,946 |
| 256 MiB | 2.597,531 | 2.719,261 | 1.363,228 | 687,377 | 538,413 | 379,237 |

![Hình 4.2. Thời gian trung bình theo số luồng OpenMP](results/figures/runtime_vs_threads.png){width=16.2}

Ở 1 MiB, runtime nhỏ nhất quan sát được là 2,849 ms tại bốn luồng. Tám luồng tăng nhẹ lên 2,891 ms và mười sáu luồng tăng lên 3,373 ms. Vì vậy tải nhỏ đã đạt điểm lợi ích giảm dần sau bốn luồng trong dataset này. Đối với 4–256 MiB, mean runtime tiếp tục giảm đến 16 luồng, nhưng mức giảm không tỷ lệ với số worker.

Để đối chiếu thời gian trên cùng số luồng khi tăng tải, Hình 4.3 biểu diễn runtime theo kích thước dữ liệu.

![Hình 4.3. Thời gian trung bình theo kích thước dữ liệu](results/figures/runtime_vs_data_size.png){width=16.2}

Hình 4.3 cho thấy runtime tăng theo khối lượng dữ liệu, trong khi độ dốc của các cấu hình nhiều luồng thấp hơn V0. Kết quả mô tả phần tính toán AES-CTR; thời gian đọc và ghi ảnh không thuộc đường đo này.

Độ tăng tốc ở Bảng 4.4 dùng V0 làm baseline. Năm cấu hình OMP1 đều nhỏ hơn 1. Ở hai luồng, các size đạt 1,902–1,914×. Tại 16 luồng, speedup tăng từ 3,004× ở 1 MiB lên 6,849× ở 256 MiB. Không có cấu hình nào có speedup lớn hơn số luồng; toàn bộ kết quả là dưới tuyến tính.

TABLECAP: Bảng 4.4. Độ tăng tốc so với V0 tuần tự
| Dữ liệu | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---|---:|---:|---:|---:|---:|
| 1 MiB | 0,955 | 1,902 | 3,557 | 3,506 | 3,004 |
| 4 MiB | 0,958 | 1,905 | 3,090 | 3,807 | 5,502 |
| 16 MiB | 0,957 | 1,910 | 3,486 | 3,939 | 5,680 |
| 64 MiB | 0,962 | 1,914 | 3,662 | 4,539 | 6,051 |
| 256 MiB | 0,955 | 1,905 | 3,779 | 4,824 | 6,849 |

![Hình 4.4. Độ tăng tốc theo số luồng và đường tham chiếu tuyến tính](results/figures/speedup_vs_threads.png){width=16.2}

Đường lý tưởng S(p)=p trong Hình 4.4 chỉ là tham chiếu. Khoảng cách tăng ở p=8 và p=16 cho thấy chi phí song song cùng tài nguyên hữu hạn ngày càng quan trọng. Điều này không phủ nhận lợi ích tuyệt đối: với 256 MiB, 16 luồng vẫn nhanh hơn 8 luồng, nhưng tốc độ tăng thêm không tương ứng việc nhân đôi số luồng.

Hình 4.5 đối chiếu mức tăng tốc ở từng số luồng khi kích thước thay đổi.

![Hình 4.5. Ảnh hưởng của kích thước dữ liệu đến độ tăng tốc](results/figures/speedup_vs_data_size.png){width=16.2}

Ở hai luồng, speedup gần như ổn định trên các kích thước; ở 16 luồng, speedup tăng rõ khi tải lớn hơn. Do đó tăng số khối giúp khai thác thêm worker hiệu quả hơn trong ma trận đo này, nhưng không biến đường tăng tốc thành tuyến tính.

## 4.3 Hiệu suất song song và thông lượng

Hiệu suất hai luồng ổn định gần 95% ở cả năm kích thước. Với bốn luồng, hiệu suất dao động 77,26–94,47%; các giá trị thấp ở 4 và 16 MiB đi kèm độ biến thiên cao. Tại tám và mười sáu luồng, hiệu suất giảm rõ nhưng tải lớn giữ được tỷ lệ tốt hơn tải nhỏ.

TABLECAP: Bảng 4.5. Hiệu suất song song
| Dữ liệu | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---|---:|---:|---:|---:|---:|
| 1 MiB | 95,47% | 95,12% | 88,93% | 43,83% | 18,78% |
| 4 MiB | 95,75% | 95,23% | 77,26% | 47,58% | 34,39% |
| 16 MiB | 95,69% | 95,51% | 87,15% | 49,23% | 35,50% |
| 64 MiB | 96,19% | 95,70% | 91,55% | 56,73% | 37,82% |
| 256 MiB | 95,52% | 95,27% | 94,47% | 60,31% | 42,81% |

![Hình 4.6. Hiệu suất song song theo số luồng](results/figures/efficiency_vs_threads.png){width=16.2}

Ví dụ 256 MiB tăng speedup từ 4,824× lên 6,849× khi tăng 8 lên 16 luồng, trong khi efficiency giảm từ 60,31% xuống 42,81%. Cấu hình 16 luồng vẫn hoàn thành nhanh hơn, nhưng mỗi tài nguyên bổ sung đóng góp ít hơn. Đây là biểu hiện điển hình của diminishing returns trong strong scaling.

Thông lượng tuần tự gần như ổn định quanh 98 MiB/s ở mọi size, còn OMP1 quanh 94 MiB/s. Hai luồng đạt xấp xỉ 188 MiB/s. Với nhiều luồng hơn, throughput tăng theo tải: OMP16 đạt mean 357,204 MiB/s ở 1 MiB và 675,723 MiB/s ở 256 MiB.

TABLECAP: Bảng 4.6. Thông lượng trung bình (MiB/s)
| Dữ liệu | V0 | OMP 1 | OMP 2 | OMP 4 | OMP 8 | OMP 16 |
|---|---:|---:|---:|---:|---:|---:|
| 1 MiB | 98,675 | 94,201 | 187,717 | 351,890 | 348,885 | 357,204 |
| 4 MiB | 98,279 | 94,103 | 187,177 | 320,172 | 375,933 | 568,429 |
| 16 MiB | 98,491 | 94,244 | 188,145 | 348,404 | 388,198 | 575,515 |
| 64 MiB | 98,009 | 94,252 | 187,555 | 360,225 | 445,796 | 597,452 |
| 256 MiB | 98,555 | 94,144 | 187,798 | 372,585 | 476,173 | 675,723 |

![Hình 4.7. Thông lượng theo số luồng OpenMP](results/figures/throughput_vs_threads.png){width=16.2}

Mean throughput lớn nhất quan sát được là 675,723 MiB/s tại 256 MiB/16 luồng. Một raw sample riêng lẻ đạt 787,776 MiB/s, nhưng không được dùng làm đại diện cấu hình. Báo cáo ưu tiên mean trên 10 lần đo và trình bày variability riêng.

Ở 1 MiB, mean throughput OMP16 nhỉnh hơn OMP4 dù mean runtime OMP4 thấp hơn. Nguyên nhân toán học là summary lấy trung bình các giá trị `size/time` theo từng run; hàm nghịch đảo làm mean throughput nhạy với những run rất nhanh trong cấu hình CV cao. Kết quả này không đủ để gọi OMP16 là tốt hơn về runtime đại diện.

![Hình 4.8. Thông lượng theo kích thước dữ liệu](results/figures/throughput_vs_data_size.png){width=16.2}

Hình 4.8 cho thấy V0, OMP1 và OMP2 ổn định sớm, trong khi OMP8/OMP16 tăng rõ theo size. Tải lớn hơn cung cấp nhiều block cho mỗi worker và làm chi phí vùng parallel nhỏ hơn so với tổng tính toán. Tuy nhiên, xu hướng throughput không tự chứng minh memory bandwidth saturation hoặc bottleneck cụ thể.

## 4.4 Khả năng mở rộng, độ biến thiên và giới hạn

Với mỗi kích thước, tổng công việc được giữ cố định khi số luồng tăng: đây là thí nghiệm strong scaling. Các quan sát về hiệu suất phải được đọc cùng chi phí runtime và độ ổn định của từng cấu hình.

Chi phí OMP1 so với V0 được tính bằng `(T_omp1 − T_seq)/T_seq`. Overhead nằm trong 3,961–4,749% và không giảm đơn điệu khi dữ liệu tăng. Ở 64 MiB là 3,961%, nhưng tại 256 MiB tăng lại 4,686%. Do đó dữ liệu không hỗ trợ kết luận rằng chi phí tương đối của một luồng OpenMP liên tục biến mất theo kích thước.

TABLECAP: Bảng 4.7. Chi phí OpenMP một luồng so với V0
| Dữ liệu | V0 (ms) | OMP 1 (ms) | Overhead |
|---|---:|---:|---:|
| 1 MiB | 10,135 | 10,616 | 4,749% |
| 4 MiB | 40,702 | 42,508 | 4,437% |
| 16 MiB | 162,452 | 169,772 | 4,506% |
| 64 MiB | 653,163 | 679,033 | 3,961% |
| 256 MiB | 2.597,531 | 2.719,261 | 4,686% |

![Hình 4.9. Chi phí thời gian của OpenMP một luồng](results/figures/openmp_1thread_overhead.png){width=14.8}

Hình 4.9 giữ rõ mức overhead dương ở mọi kích thước. Chi phí này không giảm đơn điệu theo tải, nên lợi ích của đầu vào lớn cần được đánh giá từ đường runtime và speedup thực đo.

Hệ số biến thiên (coefficient of variation — CV) bằng sample standard deviation chia mean. CV thấp nhất là 0,104859% tại OpenMP 64 MiB/1 luồng; cao nhất là 34,987966% tại 1 MiB/16 luồng. Những trường hợp cao khác gồm 4 MiB/4 luồng 26,792%, 4 MiB/16 luồng 24,014%, 16 MiB/16 luồng 16,630% và 16 MiB/4 luồng 14,011%.

TABLECAP: Bảng 4.8. Một số cực trị độ biến thiên thời gian
| Cấu hình | Mean (ms) | Độ lệch chuẩn (ms) | CV |
|---|---:|---:|---:|
| OMP 64 MiB / 1 luồng | 679,033 | 0,712 | 0,105% |
| V0 256 MiB | 2.597,531 | 2,956 | 0,114% |
| OMP 16 MiB / 4 luồng | 46,601 | 6,529 | 14,011% |
| OMP 4 MiB / 16 luồng | 7,397 | 1,776 | 24,014% |
| OMP 4 MiB / 4 luồng | 13,170 | 3,529 | 26,792% |
| OMP 1 MiB / 16 luồng | 3,373 | 1,180 | 34,988% |

![Hình 4.10. Hệ số biến thiên của 30 cấu hình](results/figures/variability_cv.png){width=15.7}

Evidence đo được gồm: OMP1 luôn chậm hơn V0; mọi multi-thread speedup đều dưới tuyến tính; efficiency giảm ở p cao; 1 MiB ngừng cải thiện sau bốn luồng; và một số cấu hình high-thread có CV lớn. Các kết quả này phù hợp với khả năng chi phí tạo nhóm, barrier, scheduling, cache/memory contention, worker không đồng nhất, turbo và thermal ảnh hưởng đến thời gian.

Tuy nhiên, thí nghiệm không thu hardware counters, bandwidth, cache miss, core placement, power hoặc temperature. Vì thế không thể kết luận memory bandwidth đã bão hòa tại một số luồng, hoặc một anomaly chắc chắn do E-core. `OMP_PROC_BIND` và `OMP_PLACES` đều unset; run order cố định; hoạt động nền của hệ điều hành không được cô lập. Các yếu tố trên là giả thuyết kỹ thuật hợp lý, không phải nguyên nhân đã chứng minh.

Về strong scaling, tải 1 MiB có điểm diminishing rõ sau p=4. Với 4–256 MiB, runtime vẫn giảm đến p=16 nhưng hiệu suất p=16 chỉ từ 34,39% đến 42,81%. Tải lớn sử dụng số luồng cao hiệu quả hơn: speedup p=16 tăng từ 3,004× lên 6,849×. Cụm “best observed” chỉ mô tả ma trận này; không có thread count tối ưu phổ quát cho máy, dữ liệu hoặc điều kiện khác.

Một cache line thường có 64 byte, tương ứng bốn block AES 16 byte. Nếu biên phân chia công việc làm hai luồng đồng thời ghi các block liền kề trong cùng line, false sharing có thể xuất hiện. Với static contiguous chunks và khối lượng lớn, false sharing chủ yếu có khả năng ở một số ít biên chunk, không phải mọi block. Dự án không đo coherence counter, vì vậy đây là khả năng kỹ thuật chứ không phải nguyên nhân được chứng minh.

V1 tạo một vùng parallel mới cho mỗi phép biến đổi. Chi phí tạo/đánh thức nhóm, `single`, barrier và kết thúc vùng đều nằm trong thời gian đo. Khi dữ liệu nhỏ, chi phí cố định này chiếm tỷ lệ lớn; khi dữ liệu tăng, AES hữu ích trên mỗi luồng tăng và amortize overhead tốt hơn.

Intel Core i5-13400F có các lõi P/E và hỗ trợ SMT trên P-core [4]; topology cục bộ xác nhận 16 logical CPUs trên 10 lõi. Vì không kiểm soát affinity hoặc ghi vị trí worker, một nhóm 16 luồng không tương đương 16 lõi độc lập có cùng năng lực. Kiến trúc không đồng nhất, chia sẻ tài nguyên lõi, hành vi tần số/turbo, trạng thái nhiệt và hoạt động nền chỉ là các yếu tố có thể ảnh hưởng; bộ dữ liệu không đo riêng những yếu tố này và không xác định nguyên nhân của từng bất thường.

# CHƯƠNG 5. TRÌNH DIỄN ẢNH RGB, KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 5.1 Trình diễn và xác minh ảnh RGB

Ảnh `data/input/test.png` là PNG non-interlaced, RGB 8 bit mỗi kênh, kích thước 1086 × 1448. Loader giải mã container thành 1.572.528 pixel và 4.717.584 byte xen kẽ. Đây mới là plaintext đưa vào AES; các chunk, metadata và dữ liệu nén của PNG không được mã hóa trong demo.

Pipeline gồm: decode PNG; xác minh kích thước RGB; mã hóa V0; mã hóa V1 và so sánh; ghi ciphertext bytes trực tiếp thành ảnh RGB; gọi lại CTR để giải mã; so sánh buffer; rồi ghi ảnh recovered. Ba ảnh chính giữ cùng chiều rộng, chiều cao và ba channel.

TABLECAP: Bảng 5.1. Thông số ảnh trình diễn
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

Hình 5.1 là artifact quan trọng nhất của demo. Panel giữa không phải tệp PNG nguồn bị mã hóa toàn bộ. Sau khi AES-CTR tạo ciphertext có cùng chiều dài, mỗi ba byte liên tiếp được diễn giải trực tiếp thành R, G, B và ghi vào một PNG mới để có thể quan sát.

![Hình 5.1. So sánh ảnh RGB gốc, trực quan hóa ciphertext và ảnh khôi phục](results/demo/rgb_demo_comparison.png){width=16.2}

Không có normalize, equalize histogram, recolor, chèn noise hoặc shuffle pixel. Vì vậy mỗi giá trị màu trong `encrypted_rgb.png` tương ứng trực tiếp một byte AES output. Ciphertext visualization không giữ cấu trúc không gian nhìn thấy của ảnh gốc, nhưng hình thức noise-like không phải chứng minh bảo mật.

Histogram hỗ trợ quan sát sự khác nhau về phân bố channel. Các đường ciphertext gần phẳng hơn so với phân bố R/G/B có cấu trúc của ảnh gốc. Tuy nhiên histogram chỉ là minh họa; một thuật toán yếu cũng có thể tạo ảnh trông ngẫu nhiên, và một phép kiểm tra thị giác không thay thế phân tích mật mã.

![Hình 5.2. Histogram các kênh RGB gốc và ciphertext](results/demo/rgb_histograms.png){width=15.5}

Histogram cho thấy phân bố giá trị màu đã thay đổi, còn sự khôi phục chính xác cần được kiểm tra bằng so sánh dữ liệu dưới đây.

Script chạy ảnh thật qua năm thread count. Actual team sizes lần lượt đúng 1, 2, 4, 8 và 16. Mỗi ciphertext OpenMP bằng ciphertext tuần tự byte-for-byte. Sau giải mã, số byte channel sai bằng 0, pixel sai bằng 0, MSE bằng 0 và PSNR vô cùng.

TABLECAP: Bảng 5.2. Kết quả xác minh ảnh RGB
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

## 5.2 Thảo luận kết quả

Final demo dùng tám actual threads và ghi thời gian 47,097028 ms cho V0, 13,809579 ms cho mã hóa V1 và 13,168783 ms cho giải mã V1; throughput tương ứng 95,527 và 325,791 MiB/s. Đây là demo timing một lần, không có warm-up/repetition chính thức, nên không được thêm vào CSV hoặc dùng để kết luận speedup.

Ảnh trình diễn có khoảng 4,5 MiB dữ liệu RGB, cho thấy cùng thuật toán có thể xử lý một đầu vào thực mà không cần phân phối theo hàng hay kênh. Bằng chứng đúng đắn của demo và kết quả hiệu năng chính thức trả lời hai yêu cầu khác nhau: khôi phục byte chính xác và mức lợi ích tính toán khi tăng số luồng.

Song song hóa không đem lại lợi ích như nhau cho mọi tải. Trong benchmark, 1 MiB đạt runtime thấp nhất ở bốn luồng, còn 4–256 MiB tiếp tục cải thiện đến 16 luồng. Đầu vào lớn cung cấp nhiều khối hơn cho mỗi worker, giúp bù chi phí vùng OpenMP tốt hơn; tuy nhiên overhead một luồng vẫn dương và không giảm đơn điệu. Vì vậy số luồng nên được lựa chọn theo kích thước bài toán và kết quả đo của môi trường sử dụng.

## 5.3 Kết luận

Đề tài đã kiểm chứng rằng các khối AES-CTR độc lập có thể được phân phối hiệu quả bằng OpenMP. Một iteration xử lý một khối 16 byte, tự tạo bộ đếm và ghi miền đầu ra riêng; khóa mở rộng chỉ đọc. Phân tích phụ thuộc và kiểm thử NIST, kích thước biên, tính xác định, khứ hồi và V0/V1 cùng xác nhận tính đúng đắn của hiện thực.

Lợi ích hiệu năng phụ thuộc kích thước đầu vào. Hai luồng đạt xấp xỉ 1,90 lần với gần 95% hiệu suất. Speedup lớn nhất trong bộ dữ liệu hiện có là 6,849 lần tại 256 MiB/16 luồng, với mean throughput 675,723 MiB/s và hiệu suất 42,81%. Số luồng cao có thể tăng tốc độ tuyệt đối nhưng giảm hiệu suất trên mỗi luồng; đầu vào nhỏ không nhất thiết hưởng lợi khi tăng thêm worker, như trường hợp 1 MiB sau bốn luồng.

Demo RGB khôi phục chính xác 4.717.584 byte: không có byte hoặc pixel sai, MSE bằng 0 và PSNR vô cùng. Kết quả hoàn thành mục tiêu minh họa song song mức khối trên dữ liệu ảnh thật. Các kết luận hiệu năng chỉ áp dụng cho bộ dữ liệu, cấu hình và phạm vi đo đã trình bày; chúng không xác lập số luồng tối ưu cho mọi ứng dụng.

## 5.4 Giới hạn và hướng phát triển

Thí nghiệm được thực hiện trên một máy Intel Core i5-13400F và một cấu hình biên dịch. Chỉ schedule(static) được khảo sát; affinity, vị trí worker, tần số/turbo, nhiệt độ và hoạt động nền không được kiểm soát. Thứ tự cấu hình cố định và mười mẫu mỗi cấu hình giới hạn khả năng mô tả nhiễu dài hạn. Không có hardware counters hoặc đo băng thông để xác định nút thắt cụ thể.

Baseline AES phần mềm không dùng AES-NI trong thí nghiệm chính; thời gian chính thức loại trừ I/O, sinh dữ liệu và mở rộng khóa. V1 tạo vùng parallel mới cho mỗi transform. Khóa/counter cố định phục vụ phát triển và kiểm thử; CTR thuần túy không cung cấp xác thực, nên demo không phải hệ thống quản lý khóa và bảo mật sản xuất.

Các hướng tiếp theo là so sánh AES-NI với baseline phần mềm; kiểm soát affinity bằng OMP_PROC_BIND/OMP_PLACES; so sánh static, dynamic và guided; khảo sát vùng song song tồn tại lâu và xử lý batch ảnh/video để giảm chi phí tạo nhóm. Thu counters, tần số, nhiệt độ và băng thông sẽ giúp kiểm tra các giả thuyết hiệu năng. GPU là hướng mở rộng khi workload đủ lớn.

Ứng dụng thực tế cần bộ đếm/nonce duy nhất cho mỗi thông điệp dưới cùng khóa, sinh và lưu khóa an toàn, xác thực dữ liệu và xử lý lỗi. Những phần mở rộng này phải tiếp tục giữ nguyên tiêu chí đúng đắn và phương pháp so sánh baseline công bằng.

# TÀI LIỆU THAM KHẢO

[1] National Institute of Standards and Technology, “Advanced Encryption Standard (AES),” FIPS PUB 197-upd1, Gaithersburg, MD, May 2023. DOI: 10.6028/NIST.FIPS.197-upd1.

[2] M. Dworkin, “Recommendation for Block Cipher Modes of Operation: Methods and Techniques,” NIST Special Publication 800-38A, Dec. 2001. DOI: 10.6028/NIST.SP.800-38A.

[3] OpenMP Architecture Review Board, “OpenMP Application Programming Interface, Version 4.5,” Nov. 2015. Available: https://www.openmp.org/wp-content/uploads/openmp-4.5.pdf.

[4] Intel Corporation, “Intel Core i5-13400F Processor Specifications,” Intel Product Specifications. Available: https://www.intel.com/content/www/us/en/products/sku/230501/intel-core-i513400f-processor-20m-cache-up-to-4-60-ghz/specifications.html.

[5] G. M. Amdahl, “Validity of the Single Processor Approach to Achieving Large Scale Computing Capabilities,” in AFIPS Spring Joint Computer Conference, 1967, pp. 483–485. DOI: 10.1145/1465482.1465560.

[6] Free Software Foundation, “GNU Offloading and Multi Processing — GCC 13.3.0 Documentation,” 2024. Available: https://gcc.gnu.org/onlinedocs/gcc-13.3.0/libgomp.pdf.
