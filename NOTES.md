# Ghi chú cho cả nhóm: hướng dẫn thực hiện BTL (Advanced Algorithms)

Chép lại từ mục 5–7 của tài liệu "Danh sách chủ đề Bài tập lớn". Nếu khác bản gốc thì **bản gốc đúng**.

## Nhớ ngay

- **Hạn bắt buộc duy nhất:** nộp qua LMS **chậm nhất 2 ngày trước ngày thi cuối kỳ**. Nộp trễ trừ 10% điểm báo cáo mỗi ngày, tối đa 3 ngày.
- **Điểm cá nhân = điểm nhóm × hệ số cá nhân (0–1)**, xét theo % đóng góp cả nhóm xác nhận, lịch sử commit và phần trình bày trong video.
- **Mỗi người commit bằng tài khoản riêng.** Không có commit hoặc không trình bày trong video có thể bị trừ điểm cá nhân.
- **Mỗi người phải hiểu và giải thích được** mã nguồn, chứng minh, độ phức tạp của phần mình.

## Quy trình gợi ý (không bắt buộc)

| Bước | Nội dung | Việc cần làm | Tuần |
|---|---|---|---|
| 1 | Lập nhóm, chọn đề | Nhóm 4–5 người, cử trưởng nhóm, đăng ký 1 chủ đề | 1 |
| 2 | Kế hoạch nội bộ | Thống nhất định nghĩa bài toán, paper chính, benchmark, baseline, metric, ngôn ngữ, phân công | 1 |
| 3 | Tài liệu, lý thuyết | Hệ thống hóa hướng tiếp cận, hoàn thành phân tích theo mục 3.2 của đề | 2–3 |
| 4 | Baseline | Thuật toán chuẩn để kiểm tra pipeline và làm mốc so sánh | 2–3 |
| 5 | Tái hiện, thực nghiệm | Kết quả chính của paper, scaling, ablation, giải thích chênh lệch với paper | 4–6 |
| 6 | Mở rộng (khuyến khích) | Hướng mở rộng của chủ đề hoặc cải tiến mới, được điểm thưởng | 5–7 |
| 7 | Hoàn thiện, nộp | Một người chạy lại toàn bộ từ README trên máy sạch; báo cáo, video; trưởng nhóm nộp | 7–8 |

Bài tập lớn kéo dài 6–8 tuần kể từ khi công bố đề.

## Yêu cầu theo nhóm

- Yêu cầu tối thiểu của chủ đề là bắt buộc. Mở rộng được khuyến khích; nhóm 4–5 người nên thử ít nhất một hướng.
- Mỗi thành viên phụ trách trọn ít nhất một phần (thuật toán, chứng minh/phân tích, hoặc khối thí nghiệm), gồm **cả mã, báo cáo và video**.
- Cử trưởng nhóm (điều phối, nộp bài). Nên có một người phụ trách tích hợp và tái lập.

## Mã nguồn

- [ ] Python 3.10+ hoặc C++17, một repo Git chung (nên dùng branch + pull request).
- [ ] Được dùng thư viện hạ tầng (Shapely, CGAL, networkx, OR-Tools, LKH, solver MIP…), nhưng **lõi thuật toán phải tự cài**. Mã của tác giả chỉ để đối chiếu.
- [ ] README chạy lại được toàn bộ kết quả.
- [ ] Có requirements / environment (hoặc CMakeLists), file config, script sinh bảng và đồ thị.
- [ ] Seed cố định, unit test cho các thành phần lõi.
- [ ] Code lấy từ repo công khai phải ghi nguồn, nêu rõ phần tự viết / sửa đổi.
- [ ] So runtime giữa các ngôn ngữ khác nhau: nêu rõ và thêm đại lượng không phụ thuộc ngôn ngữ.

## Dùng công cụ AI

- Được dùng AI hỗ trợ code và tra cứu.
- **Phải khai báo** công cụ và phạm vi sử dụng trong báo cáo. Mỗi người tự ghi phần của mình.

## Sản phẩm nộp (một thư mục trên LMS)

**1. Báo cáo PDF** (khuyến khích LaTeX, không giới hạn số trang):

- [ ] Introduction
- [ ] Problem formulation & complexity
- [ ] Algorithms
- [ ] Algorithm analysis
- [ ] Experiments
- [ ] Extensions / improvements (khuyến khích)
- [ ] Conclusion & limitations
- [ ] References
- [ ] Phụ lục: bảng phân công theo mã / báo cáo / video, người phụ trách chính từng mục, % đóng góp được mọi người xác nhận, khai báo AI

**2. Video 20–25 phút**

- [ ] Mỗi người trình bày phần mình **ít nhất 4 phút**, có tên trên màn hình.
- [ ] Giải thích rõ thuật toán, chứng minh, độ phức tạp.
- [ ] Có demo (animation đường đi / coverage) hoặc kết quả minh họa.
- [ ] Nộp file hoặc link xem được **không cần đăng nhập**.

**3. Mã nguồn** hoặc link repo, kèm README.

Chỉ chấm trên sản phẩm nộp, không thuyết trình trực tiếp.

## Rubric (thang 10)

| Tiêu chí | Trọng số | Mức tốt |
|---|---|---|
| Tổng quan, hiểu bài toán | 10% | Hệ thống hóa các hướng tiếp cận, so sánh có phản biện |
| Phân tích, thiết kế thuật toán | 20% | Định nghĩa hình thức, độ khó, tính đúng, completeness/optimality, độ phức tạp có lập luận; thiết kế được biện minh và kiểm chứng |
| Phương pháp, cài đặt | 10% | Cài đúng, lõi tự viết, cấu trúc dữ liệu phù hợp |
| Thực nghiệm theo metric chuẩn | 25% | Đủ yêu cầu tối thiểu, benchmark chuẩn, baseline, đủ số lần chạy, thống kê đúng, optimality gap, so với paper |
| Mã nguồn, tái lập | 10% | Chạy lại được theo README, seed cố định, unit test, mọi người có commit, ghi nguồn đầy đủ |
| Video | 25% | 20–25 phút, mọi người trình bày phần mình, giải thích rõ, có demo |
| Mở rộng / cải tiến | +1 điểm | Không bắt buộc; có cơ sở, có phân tích và thực nghiệm |

## Quy định

- Mỗi nhóm đăng ký đúng 1 chủ đề; nhiều nhóm có thể trùng chủ đề.
- **Liêm chính học thuật:** báo cáo, mã nguồn, kết quả phải độc lập với nhóm khác. Trùng lặp bất thường, hoặc dùng mã tác giả cho lõi thuật toán mà không khai báo, sẽ bị xử lý. Báo cáo có thể bị kiểm tra đạo văn.

---

## Việc nhóm cần chốt (ghi chú nội bộ, không thuộc tài liệu gốc)

- [ ] Ngày thi cuối kỳ là ngày nào? Mốc 25/12 trên bảng công việc có còn kịp không?
- [ ] Ai viết Introduction, tổng quan hướng tiếp cận, Conclusion & limitations?
- [ ] Ai làm demo animation?
- [ ] Ai chuyển dữ liệu của `polygon_coverage_planning` vào benchmark? (đề chủ đề 5 có yêu cầu)
- [ ] Chọn hướng mở rộng nào, ai làm?
- [ ] Xác nhận các quyết định tạm ở cuối README (ngôn ngữ, chi phí, tour kín, interface).
- [ ] Hỏi giảng viên: "lower bound (Held–Karp / ILP)" có chấp nhận lời giải chính xác bằng DP không?
