# Đặc tả sản phẩm CRM Hải Phong Core
Mỗi phần mở đầu bằng "## mã | nhóm | tên". Không ghi giá, tên khách, khóa: kho mã này ai cũng đọc được. Chỗ chưa chốt ghi CẦN CHỐT. Cách dùng: trung_tam/DOC.md.

## SP-01 | Sản phẩm | Tầm nhìn và bài toán
**CRM Hải Phong Core là phần mềm quản lý bán hàng cho thuê theo gói.** Mỗi công ty thuê có một bản riêng, mang tên và logo của họ, dùng chung một bộ mã do Hải Phong Global phát triển.

### Bài toán giải quyết
- Khách để lại số rồi bị quên: không ai gọi, hoặc gọi muộn.
- Chủ shop không biết đơn kẹt ở đâu, ai đang giữ, quảng cáo có lãi không.
- Mua nhiều phần mềm rời nên số liệu lệch nhau, nhân viên phải nhập nhiều lần.

### Lời hứa với khách thuê
- Kích hoạt xong vào thẳng dự án làm sẵn theo ngành, không phải cài đặt.
- Dữ liệu để riêng từng công ty. Hết hạn vẫn đăng nhập, xem và tải dữ liệu được.

## SP-02 | Sản phẩm | Ai dùng, cần gì
| Người dùng | Cần làm được |
|---|---|
| Chủ hệ thống (Hải Phong Global) | Mở khách mới, quản gói, theo dõi tình trạng, đưa bản mới |
| Chủ công ty thuê | Xem cả công ty trong một màn, thêm người, tạo dự án |
| Giám đốc, quản lý | Giao việc, xem báo cáo, xử lý chỗ tắc |
| Nhân viên bán hàng | Biết hôm nay gọi ai, lên đơn, hẹn gọi lại |
| Kế toán, nhân sự | Đối soát, chấm công, bảng lương theo gói |
| Đối tác giới thiệu | Xem khách mình giới thiệu và hoa hồng của mình |

**Khách hợp nhất lúc đầu:** shop bán online hoặc bán qua điện thoại, có từ 2 người bán trở lên, đang ghi khách bằng bảng tính. CẦN CHỐT: có nhận khách chỉ có một người bán hay không.

## SP-03 | Sản phẩm | Phạm vi: có, chưa có, không làm
### Đã có
- Khách hàng, đơn, việc hằng ngày, lịch chăm, sản phẩm, nhập và tải dữ liệu.
- 12 tính năng bán theo gói, 12 lĩnh vực, 6 mô hình kinh doanh để gợi ý.
- Bàn điều hành khách thuê, khách mẫu, đối tác giới thiệu, sao lưu từng khách mỗi đêm.

### Chưa có, nằm trong kế hoạch
- Khách tự đăng ký dùng thử, hóa đơn và nhắc gia hạn qua tin, kênh hỗ trợ trong phần mềm của khách.
- Trang tình trạng dịch vụ, báo cáo sức khỏe khách thuê, trả dữ liệu khi khách rời đi bằng một nút.

### Không làm trong giai đoạn này
- Ứng dụng riêng trên kho ứng dụng điện thoại. Bản web dùng được trên điện thoại.
- Viết tính năng riêng cho từng khách ở phần lõi.
- Gộp dữ liệu nhiều công ty vào một kho.

## SP-04 | Sản phẩm | Gói, tính năng, giới hạn
Gói gồm ba mức: số người, số dự án, danh sách tính năng. Sửa ở màn Khách thuê phần mềm, thẻ Gói và tính năng.

| Gói đang khai | Số người | Số dự án | Tính năng |
|---|---|---|---|
| Dùng thử | 5 | 2 | Đủ cả |
| Cơ bản | 5 | 2 | Báo cáo, chat, chấm công |
| Nâng cao | 15 | 5 | Thêm chăm lại, marketing, mục tiêu, bản đồ, kiểm dữ liệu |
| Toàn diện | 50 | 10 | Đủ cả |

- Đây là mức ban đầu trong mã. Mức đang áp dụng xem ở màn gói.
- Phần luôn có ở mọi gói: khách, đơn, việc, lịch, sản phẩm, cài đặt, nhập và tải dữ liệu.
- Tắt một tính năng thì dữ liệu vẫn giữ, bật lại là thấy.

CẦN CHỐT: giá từng gói, thời hạn dùng thử, giảm giá khi trả theo năm. Giá không ghi ở đây, nhập ở màn gói.

## SP-05 | Trải nghiệm | Hành trình của một khách thuê
| Bước | Khách thấy gì | Hiện nay |
|---|---|---|
| 1. Biết tới | Trang bán, người giới thiệu | Có trang giới thiệu, có đối tác |
| 2. Dùng thử | Đăng ký, nhận link kích hoạt | Làm tay: Chủ hệ thống tạo rồi gửi link |
| 3. Kích hoạt | Đặt mật khẩu, vào dự án làm sẵn | Có. Link dùng một lần, trong 7 ngày |
| 4. Ngày 1 | Nạp danh sách khách cũ, thêm người | Có nhập dữ liệu, chưa có danh sách việc dẫn từng bước |
| 5. Ngày 7 | Xem kết quả tuần đầu | Có báo cáo, chưa có trang tổng kết tuần đầu |
| 6. Trả tiền, gia hạn | Nhận báo phí, trả, dùng tiếp | Gia hạn làm tay, phần mềm chỉ nhắc khi còn 7 ngày |
| 7. Rời đi | Lấy hết dữ liệu về | Tải được từng danh sách, chưa có gói dữ liệu trọn bộ |

**Mốc đo:** khách coi là đã dùng thật khi có ít nhất 2 người đăng nhập và ghi việc trong 3 ngày của tuần đầu. Mốc này là đề xuất, CẦN CHỐT.

## SP-06 | Trải nghiệm | Chức năng lõi của bản khách thuê
- **Việc hôm nay:** mỗi người mở máy là thấy khách cần gọi, xếp theo mức gấp.
- **Khách hàng:** một hồ sơ cho mỗi người, tìm theo tên hoặc số, chia khách không trùng.
- **Đơn hàng:** lên đơn từ CRM, theo trạng thái giao, biết đơn đang ở đâu.
- **Chăm lại:** tự hẹn theo ngày mua và loại hàng.
- **Báo cáo:** doanh số, tỷ lệ chốt, tỷ lệ hoàn theo kỳ, theo người, theo nguồn.
- **Làm việc nhóm:** chat, giao việc, mục tiêu, chấm công, lương, tùy gói.

### Quy tắc trải nghiệm
- Mỗi màn có một việc chính và một nút chính.
- Chữ trên màn là tiếng Việt thường ngày, không có từ kỹ thuật.
- Mọi màn dùng được trên điện thoại. Việc xóa, khóa, đổi tiền phải hỏi lại.

## SP-07 | Trải nghiệm | Bàn điều hành của Hải Phong Global
Đã có: thêm khách, kiểm tên miền năm bước, chọn gói, chỉnh riêng từng khách, khóa và mở lại, cấp lại link, sao lưu ngay, lọc theo tình trạng.

Cần thêm để quản được hàng chục khách:
- Khách nào không ai dùng trong 7 ngày, để gọi hỏi thăm trước khi họ bỏ.
- Khoản phải thu theo tháng, khách nào quá hạn trả.
- Yêu cầu hỗ trợ đang mở của từng khách.

**Giới hạn cố ý:** Bàn điều hành chỉ thấy gói, hạn, dung lượng và số đếm. Không xem được khách hàng hay đơn hàng của công ty thuê.

## SP-08 | Kỹ thuật | Kiến trúc và ngăn dữ liệu
- Mỗi khách thuê là một bản chạy riêng: tài khoản máy, kho dữ liệu, cổng và tên miền riêng, cùng bộ mã.
- Một bản gồm một Trung tâm và các dự án. Mỗi dự án một tệp dữ liệu SQLite.
- Python thư viện chuẩn và JavaScript thuần, không có bước dựng.
- Bàn điều hành không có quyền quản trị máy chủ. CRM ghi yêu cầu, một chương trình riêng trên máy chủ kiểm lại rồi mới làm.

### Ranh giới mã
| Lớp | Chứa gì | Luật |
|---|---|---|
| Lõi | Phần dùng chung mọi dự án | Không có tên dự án, tên khách |
| Trung tâm | Tài khoản, gói, điều hành | Chỉ gửi sang dự án phần đã khai |
| Dự án | Khai báo và phần riêng | Khác nhau thì để ở đây |

Mỗi khách một kho dữ liệu riêng là nguyên tắc không đổi: một câu hỏi quên lọc cũng không lộ dữ liệu công ty khác.

## SP-09 | Kỹ thuật | Sức chịu và lộ trình mở rộng
Số đo trên máy thử 4 nhân, 16 GB, chưa phải máy chủ thật:
| Đo gì | Kết quả |
|---|---|
| Ghi đơn một dự án | Khoảng 200 đơn mỗi giây |
| RAM một khách thuê, kể cả lúc trống | Khoảng 87 MB |
| Số khách một máy 16 GB chịu được | Khoảng 160 |
| Báo cáo khi có 1 triệu đơn | 1,4 đến 1,5 giây |
| Lên bản mới | Khoảng 6 giây mỗi khách, lần lượt |

**Chỗ gãy trước là RAM và thời gian lên bản**, không phải ghi đơn. Hướng đề xuất: khách không ai dùng thì ngủ, có người vào thì mở; sau đó chia nhiều máy. Mốc bắt đầu: 40 khách thuê, hoặc RAM trên 70% suốt 3 ngày.

CẦN CHỐT: số khách thuê dự kiến trong quý 1 và quý 2. Con số này quyết định làm chặng mở rộng khi nào.

## SP-10 | Kỹ thuật | Bảo mật và phân quyền
- Mọi đường đọc, sửa, xóa đều khai quyền và kiểm người gọi có được đụng bản ghi đó không.
- Mật khẩu chỉ giữ dạng băm. Khóa kết nối không nằm trong mã, không hiện lại trên màn.
- Đăng nhập và đường gọi AI có giới hạn số lần.
- Lỗi báo ra là câu dễ hiểu, chi tiết ghi vào Sổ lỗi, không kèm tên, số điện thoại khách.
- Mỗi bản phải qua bộ thử tấn công trước khi lên.

### Điều kiện trước khi thu tiền khách ngoài
- Một người ngoài đội rà bảo mật bản khách thuê và sửa xong mọi lỗi nặng.
- Thử cố ý vào dữ liệu công ty khác bằng tài khoản thuê, phải bị chặn ở mọi đường.

## SP-11 | Kỹ thuật | Sao lưu, khôi phục, lên bản
| Việc | Hiện nay | Mức cần đạt khi bán |
|---|---|---|
| Sao lưu từng khách | Mỗi đêm, và bấm tay | Thêm một bản ở nơi khác máy chủ |
| Khôi phục | Làm tay | Thử thật mỗi tháng một lần, có ghi kết quả |
| Lên bản mới | Sao lưu rồi lên, hỏng thì tự về bản cũ | Lên cho nhóm khách thử trước, một ngày sau mới lên hết |
| Báo trước cho khách | Chưa có | Báo trước ít nhất một ngày nếu phải dừng |

**Đề xuất, CẦN CHỐT:** mất tối đa 24 giờ dữ liệu, mở lại trong 4 giờ kể từ lúc phát hiện. Chưa cam kết với khách trước khi thử khôi phục đạt.

## SP-12 | Kỹ thuật | Kết nối bên ngoài
| Kết nối | Dùng để | Với khách thuê |
|---|---|---|
| POS Cake | Lấy đơn, tồn, đẩy đơn | Khách tự dán khóa của họ |
| Facebook, Google Ads | Chi phí quảng cáo | Khách tự nối tài khoản của họ |
| AI | Gợi ý, trợ lý | CẦN CHỐT: ai trả phí, trần mỗi tháng |
| Tên miền | Mỗi khách một tên | Dùng tên phụ của Hải Phong, hoặc tên riêng của khách |

Kết nối nào hỏng thì phần còn lại vẫn chạy, và màn báo rõ hỏng ở đâu, sửa thế nào.

## SP-13 | Vận hành | Hỗ trợ khách thuê
| Mức | Ví dụ | Trả lời trong | Xử lý trong |
|---|---|---|---|
| Gấp | Cả công ty không vào được | 30 phút | 4 giờ |
| Cao | Không lên được đơn, số sai | 2 giờ làm việc | 1 ngày |
| Thường | Hỏi cách dùng, lỗi nhỏ | 1 ngày làm việc | Bản kế tiếp |

Các mức này là đề xuất, CẦN CHỐT theo số người trực thật. Khách gửi yêu cầu ngay trong phần mềm, kèm ảnh. Người của Hải Phong không đăng nhập vào bản của khách khi chưa được khách đồng ý.

## SP-14 | Vận hành | Hợp đồng và dữ liệu cá nhân
- Dữ liệu là của công ty thuê. Hải Phong Global chỉ lưu giữ và xử lý để chạy phần mềm.
- Hợp đồng phải ghi: ai chịu trách nhiệm gì, dữ liệu để ở đâu, báo sự cố trong bao lâu, trả và xóa dữ liệu thế nào khi dừng.
- Khách rời đi: nhận trọn dữ liệu, sau đó xóa theo thời hạn ghi trong hợp đồng.

Phần này cần luật sư xem trước khi ký với khách đầu tiên. CẦN CHỐT: thời hạn giữ dữ liệu sau khi dừng thuê.

## SP-15 | Vận hành | Thu tiền, gia hạn, hoa hồng
- Thu theo tháng hoặc theo năm, chuyển khoản. Người của Hải Phong xác nhận rồi mới gia hạn.
- Cần nhắc trước hạn 15, 7, 1 ngày. Hiện phần mềm nhắc khi còn 7 ngày. Quá hạn thì chỉ xem và tải, không xóa gì.
- Hoa hồng đối tác tính từ tiền đã thu, đã có ở màn Đối tác giới thiệu.

**Không tự trừ tiền, không tự đổi giá.** Mọi lần đổi giá do chủ dự án quyết.

## SP-16 | Đo và duyệt | Đo thành công
| Chỉ số | Vì sao cần | Lấy từ đâu |
|---|---|---|
| Từ kích hoạt tới dùng thật | Biết buổi đầu có ổn không | Chưa có, nằm trong kế hoạch |
| Khách còn dùng sau 30, 90 ngày | Giữ được khách mới có lãi | Chưa có, nằm trong kế hoạch |
| Khách gia hạn | Đáng tiền hay không | Bàn điều hành |
| Yêu cầu hỗ trợ trên mỗi khách | Chi phí phục vụ | Khi có kênh hỗ trợ |
| Thời gian phần mềm chạy được | Giữ lời với khách | Sức khỏe hệ thống |

Mục tiêu bằng số chỉ đặt sau khi có nhóm khách đầu tiên. Trước đó mọi con số đều là đoán.

## SP-17 | Đo và duyệt | Điều kiện mở bán
Chưa thu tiền khách ngoài khi chưa đủ các dòng dưới đây:
- Một khách bịa đi hết hành trình: kích hoạt, nạp dữ liệu, 7 ngày dùng, hết hạn, gia hạn, rời đi.
- Khôi phục thử từ bản sao ở nơi khác đạt, số dòng và tổng tiền khớp.
- Người ngoài đội rà bảo mật, không còn lỗi nặng.
- Luật sư đã xem hợp đồng và thỏa thuận dữ liệu.
- Có người trực hỗ trợ và đã chốt giá từng gói.

## SP-18 | Đo và duyệt | Cách nhận yêu cầu và làm việc
1. Mọi yêu cầu chuyển thành phiếu lệnh chuẩn trước khi làm: mục tiêu, phải làm, không được làm, tiêu chí nghiệm thu, ví dụ.
2. Chủ dự án duyệt ở Duyệt việc hoặc ở màn này. Im lặng không phải là đồng ý.
3. Người viết và người kiểm là hai bên khác nhau.
4. Kiểm đủ, thử tấn công đạt rồi mới lên. Hỏng thì về bản trước.
5. Xong việc thì ghi sổ kết quả, chỗ vướng và bài học.

Phải hỏi riêng chủ dự án khi: đổi giá, lương, quyền, khai báo dự án, xóa dữ liệu, mở cổng ra ngoài.
