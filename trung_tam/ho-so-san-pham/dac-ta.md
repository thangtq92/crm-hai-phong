# Đặc tả sản phẩm CRM Hải Phong Core
Mỗi phần mở đầu bằng "## mã | nhóm | tên". Không ghi giá, tên khách, khóa: kho mã này ai cũng đọc được. Chỗ chưa chốt ghi CẦN CHỐT. Cách dùng: trung_tam/DOC.md.

## SP-01 | Sản phẩm | Tầm nhìn và bài toán
**CRM Hải Phong Core là phần mềm điều hành công ty bán hàng: khách, đơn, kho, chăm sóc, quảng cáo, nhân sự và công việc của cả đội nằm trong một nơi.** Mỗi công ty thuê có một bản riêng, mang tên và logo của họ, dữ liệu để riêng, dùng chung một bộ mã do Hải Phong Global phát triển và chính đội mình dùng hằng ngày.

### Bài toán giải quyết
| Chuyện thường gặp | CRM xử lý thế nào |
|---|---|
| Khách để lại số rồi bị quên, hoặc gọi muộn | Việc hôm nay xếp sẵn ai cần gọi trước, tự giãn lịch gọi lại, chỉ ra khách đang bị bỏ quên |
| Khách mua một lần rồi mất | Lịch chăm theo mốc sau mua, chia khách cũ cho từng người, đo chăm lại ra bao nhiêu đơn |
| Không biết đơn kẹt ở đâu, hoàn nhiều | Mỗi đơn nằm đúng một chặng, đơn có vấn đề nổi lên trước, nhận ra số hay hoàn trước khi gửi |
| Sale báo giá, giảm giá mỗi người một kiểu | Giá phải duyệt mới bán được, combo và khuyến mại tự tính, giảm quá mức thì xin duyệt ngay trên đơn |
| Không biết quảng cáo lãi hay lỗ | Gắn khách, đơn về đúng chiến dịch, so chi phí với doanh thu thật từ đơn |
| Số liệu mỗi nơi một kiểu | Mọi màn dùng chung một cách tính, mỗi đêm tự soi chỗ bất thường |
| Giao việc qua Zalo rồi trôi mất | Giao việc trong chat có người nhận, có hạn, tự nhắc |
| Công, phép, lương tính tay cuối tháng | Chấm công, đơn từ, bảng công, bảng lương nối liền nhau |

### Một ngày chạy trong CRM
1. Nhân viên mở Việc hôm nay, gọi theo thứ tự, có câu nói gợi ý từng bước.
2. Khách đồng ý thì lên đơn ngay, CRM tính ưu đãi và kiểm địa chỉ. Dự án đã nối POS Cake thì đơn tự sang POS Cake.
3. Giao trục trặc thì có người gọi cứu đơn. Nhận hàng xong thì lịch chăm sau mua tự chạy.
4. Cuối ca bàn giao khách đang chờ cho người sau.
5. Quản lý xem số trong ngày, quyết việc gấp, giao việc và kèm người.

### Lời hứa với khách thuê
- Kích hoạt xong vào thẳng dự án làm sẵn theo ngành, không phải cài đặt.
- Dữ liệu để riêng từng công ty. Hết hạn vẫn đăng nhập, xem và tải dữ liệu được.
- Tắt một tính năng thì dữ liệu vẫn giữ, bật lại là thấy.

Từng chức năng xem SP-06. Phần chỉ Hải Phong dùng xem SP-19. Khi tư vấn khách, chỉ hứa phần ghi ở SP-06.

## SP-02 | Sản phẩm | Ai dùng, cần gì
| Người dùng | Việc mỗi ngày | Màn dùng nhiều nhất |
|---|---|---|
| Nhân viên bán hàng, chăm sóc | Gọi đúng người, lên đơn đúng, hẹn gọi lại | Việc hôm nay, Khách hàng, Đơn hàng, Trợ lý cuộc gọi |
| Trưởng nhóm | Chia khách, kèm người, gỡ đơn kẹt | Dashboard, Chia khách cũ, Chấm điểm, Báo cáo |
| Marketing | Biết kênh nào ra khách, lên lịch bài | Quảng cáo, Nội dung và kênh, Nghiên cứu thị trường |
| Kho, vận đơn | Gửi đơn, theo hàng hoàn, báo nhập | Đơn hàng, Hàng hoàn, Tồn kho |
| Quản lý dự án | Xem số, duyệt giảm giá, phân quyền | Dashboard, Báo cáo, Kiểm tra dữ liệu, Cài đặt |
| Giám đốc, chủ công ty | Nhìn cả công ty, quyết việc cần quyết | Tổng quan, Báo cáo sáng, Mục tiêu và giao việc |
| Nhân sự | Hồ sơ, ca làm, chốt công | Nhân viên, Bảng công, Đơn từ |
| Kế toán | Trình lương, đối chiếu số tiền | Bảng lương, Đối chiếu POS |
| Chủ hệ thống (Hải Phong Global) | Mở khách thuê, quản gói, trông máy chủ, đưa bản mới | Khách thuê phần mềm, Sức khỏe hệ thống |
| Đối tác giới thiệu | Xem khách mình giới thiệu và hoa hồng của mình | Trang riêng, không vào CRM |

Mỗi người một tài khoản dùng cho mọi dự án, mỗi dự án giữ một vai riêng. Hàng hoàn, Tồn kho, Đối chiếu POS chỉ hiện ở dự án đã nối POS Cake. Người không có quyền thì không thấy màn và cũng không gọi được dữ liệu.

**Khách hợp nhất lúc đầu:** shop bán online hoặc bán qua điện thoại, có từ 2 người bán trở lên, đang ghi khách bằng bảng tính hoặc đang dùng POS Cake mà thiếu phần chăm khách. Khách chỉ có một người bán vẫn nhận, không làm tính năng riêng.

## SP-03 | Sản phẩm | Phạm vi: có, chưa có, không làm
### Khách thuê dùng được ngay
- Bán hàng: khách, đơn, giao và hoàn hàng, sản phẩm, giá, combo, khuyến mại, chăm khách, trợ lý cuộc gọi.
- Marketing: nghiên cứu, lịch nội dung, chi phí quảng cáo, Phòng Media.
- Số liệu: báo cáo, hiệu quả chăm lại, bản đồ giao hàng, kiểm tra dữ liệu.
- Làm việc nhóm và nhân sự: chat, giao việc, mục tiêu, chấm công, đơn từ, bảng lương.
- 12 tính năng bật tắt theo gói, 12 lĩnh vực, 6 mô hình kinh doanh để gợi ý.

Kê đủ từng phần ở SP-06.

### Có rồi, khách thuê phải nhờ Hải Phong mở
- Nối POS Cake, kèm theo các màn Tồn kho, Hàng hoàn, Lãi thật, Đối chiếu POS, Đồng bộ.
- Tin nhắn khách qua Pancake.

Dự án tạo mới chưa khai kết nối nào nên khách chưa thấy các màn này, và chưa có nút để họ tự bật. Chốt: làm nút để chủ công ty thuê tự bật và tự dán khóa POS Cake, xong trước khi mở bán.

### Có rồi nhưng chỉ bản của Hải Phong dùng
- Dự án loại Dịch vụ: kế hoạch, hợp đồng, duyệt hai lần, nội dung, website, trợ lý AI.
- Các phòng AI, khách từ landing, đối tác giới thiệu, trông máy chủ.

Kê đủ ở SP-19. Chốt: chưa bán dự án loại Dịch vụ cho công ty agency, bán bản bán hàng trước.

### Có ở một dự án, chưa dùng chung
- Tăng, tắt, lên chiến dịch và phân tích quảng cáo tới từng mã hàng.
- Lấy chi phí quảng cáo tự động từ Facebook. Dự án khác nhập tay hoặc nạp từ bảng tính.
- Khai thác khách theo size, màu, mã đã mua.

Muốn bán ba phần này thì phải đưa về phần dùng chung trước.

### Chưa có, nằm trong kế hoạch
- Khách tự đăng ký dùng thử, báo phí và nhắc gia hạn qua tin, kênh hỗ trợ trong phần mềm của khách.
- Danh sách việc ngày đầu, trang kết quả tuần đầu.
- Trang tình trạng dịch vụ, báo khách nào đang bỏ bê phần mềm, trả dữ liệu khi khách rời đi bằng một nút.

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

### 12 tính năng bật tắt theo gói
| Nhóm | Tính năng |
|---|---|
| Bán hàng | Báo cáo chi tiết, Chăm lại khách cũ, Marketing, Phòng Media, Bản đồ giao hàng, Chấm điểm cuộc gọi, Kiểm tra dữ liệu |
| Làm việc nhóm | Chat nội bộ, Mục tiêu và giao việc, Văn phòng |
| Nhân sự | Chấm công và đơn từ, Bảng lương (phải có Chấm công) |

- Đây là mức ban đầu trong mã. Mức đang áp dụng xem ở màn gói.
- Phần luôn có ở mọi gói: khách, đơn, việc, lịch, sản phẩm, cài đặt, nhập và tải dữ liệu. Kê đủ ở SP-06.
- Tắt một tính năng thì dữ liệu vẫn giữ, bật lại là thấy.

Chốt: dùng thử 14 ngày. Giá từng gói và mức giảm khi trả theo năm do chủ dự án nhập ở màn gói, không ghi ở đây.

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

**Mốc đo:** khách coi là đã dùng thật khi có ít nhất 2 người đăng nhập và ghi việc trong 3 ngày của tuần đầu. Mốc này đã chốt ngày 02/01/2027.

## SP-06 | Trải nghiệm | Chức năng lõi của bản khách thuê
Cột Gói ghi **luôn có** là gói nào cũng có. **Cần mở kết nối** là chỉ hiện khi Hải Phong khai kết nối cho dự án đó. Còn lại là tên tính năng bật tắt theo gói ở SP-04.

### 1. Bán hàng mỗi ngày
| Chức năng | Làm được gì | Gói |
|---|---|---|
| Dashboard | Doanh thu, đơn, tỷ lệ chốt, việc cần xử lý | Luôn có |
| Việc hôm nay | Xếp sẵn khách cần gọi, việc gấp nằm trên, ghi kết quả ngay sau cuộc gọi | Luôn có |
| Lịch chăm sóc | Việc quá hạn, hôm nay, 7 ngày tới. Dời cả loạt, máy rải đều | Luôn có |
| Trợ lý cuộc gọi | Câu nói từng bước, câu trả lời khi khách từ chối | Luôn có |
| Bàn giao ca | Gom khách đang chờ, đơn kẹt, lịch hẹn cho người sau | Luôn có |
| Tin nhắn khách | Tin của mọi Page về một màn, biết ai chờ lâu, lên đơn từ tin nhắn, qua Pancake | Cần mở kết nối |

### 2. Khách và chăm sóc
| Chức năng | Làm được gì | Gói |
|---|---|---|
| Hồ sơ khách | Lịch sử mua, lần chăm, ghi chú, tìm theo tên hoặc số, chống trùng | Luôn có |
| Tiến trình | Khách đang ở bước nào, từ mới biết tới mua lại | Luôn có |
| Lịch tự nhắc | Mốc gọi cho khách chưa mua và khách đã mua, kèm lời nhắn mẫu | Luôn có |
| Khiếu nại, sự cố | Tạm dừng mời mua, có người chịu trách nhiệm, thấy lỗi lặp lại ở một lô | Luôn có |
| Chia khách cũ, chăm lại | Chia đều theo sức từng người, đo khách quay lại và số đơn từ chăm lại | Chăm lại khách cũ |
| Chấm điểm cuộc gọi | Chấm 10 tiêu chí, chỉ ra chỗ cần luyện, nhắc ngày kèm lại | Chấm điểm cuộc gọi |

### 3. Đơn, giao hàng, sản phẩm
| Chức năng | Làm được gì | Gói |
|---|---|---|
| Lên đơn | Dán tin nhắn là ra tên, số, địa chỉ. Gợi ý món hay mua cùng, tự tính ưu đãi, đọc lại đơn | Luôn có |
| Theo đơn | Mỗi đơn đúng một chặng, lọc đơn cần xử lý, làm nhiều đơn một lượt, biết còn thu bao nhiêu | Luôn có |
| Chống hoàn | Cảnh báo số hay hoàn trước khi gửi, đơn giao trục trặc nổi lên trước | Luôn có |
| Hàng hoàn | Đơn cần cứu, đơn đang về, đã hoàn, vì sao hoàn | Cần mở kết nối |
| Sản phẩm và giá | Màu, size, ảnh, duyệt giá, combo, khuyến mại, trần giảm giá và xin duyệt | Luôn có |
| Tồn kho | Số bán được theo màu, size, báo nhập trước khi đứt | Cần mở kết nối |

### 4. Marketing và quảng cáo
| Chức năng | Làm được gì | Gói |
|---|---|---|
| Nghiên cứu, nội dung | Thẻ nghiên cứu ngắn, lịch bài theo kênh, gửi duyệt, dán link đã đăng | Marketing |
| Quảng cáo | Chi phí, khách, đơn theo ngày và kênh, so với doanh thu. Chi phí nhập tay hoặc nạp từ bảng tính | Marketing |
| Phòng Media | Kho video mẫu, đề bài, kịch bản, duyệt video, số kết quả từng kiểu | Phòng Media |

### 5. Số liệu
| Chức năng | Làm được gì | Gói |
|---|---|---|
| Báo cáo | Doanh số, khách, sản phẩm, nhân viên theo kỳ | Báo cáo chi tiết |
| Lãi thật, đối chiếu POS | Mỗi đơn còn bao nhiêu, đơn nào lệch với POS Cake | Cần mở kết nối |
| Bản đồ giao hàng | Đơn, doanh số, tỷ lệ hoàn từng tỉnh | Bản đồ giao hàng |
| Kiểm tra dữ liệu | Mỗi đêm soi tiền, đơn, kho, khách, phân quyền, việc gấp lên trên | Kiểm tra dữ liệu |
| CRM làm thay | Khung để CRM soạn sẵn việc lặp lại, người bấm mới chạy. Hiện chưa gắn việc nào | Luôn có |

### 6. Điều hành và làm việc nhóm
| Chức năng | Làm được gì | Gói |
|---|---|---|
| Tổng quan, Báo cáo sáng | Gom số mọi dự án, mỗi sáng nhiều nhất ba việc cần quyết | Luôn có |
| Chat nội bộ | Nhắn riêng, nhóm, chủ đề, giao việc trong chat | Chat nội bộ |
| Mục tiêu và giao việc | Mục tiêu quý chia xuống phòng, người, việc và hạn | Mục tiêu và giao việc |
| Văn phòng | Từng phòng, từng người đang làm gì | Văn phòng |
| Thông báo, Trợ lý Văn phòng | Chuông xếp việc gấp, nhắc việc dở giữa chiều, tổng hợp cuối ngày | Luôn có |

### 7. Nhân sự
| Chức năng | Làm được gì | Gói |
|---|---|---|
| Hồ sơ nhân viên | Vị trí, hợp đồng, thiết bị, nhắc sắp hết hạn, nói chuyện riêng định kỳ | Luôn có |
| Chấm công, đơn từ | Ca làm, điểm danh, nghỉ phép, làm thêm, bảng công, gợi ý xếp ca | Chấm công, đơn từ |
| Bảng lương | Chốt công, trình, duyệt, gửi phiếu lương riêng từng người | Bảng lương |

### 8. Cài đặt và dữ liệu, luôn có
- Nhiều dự án trong một công ty, mỗi dự án có tên, logo, quy trình chăm, phân quyền riêng.
- Nhập khách cũ có xem trước, tải dữ liệu, sao lưu, nhật ký ai làm gì, bài hướng dẫn ngay trong phần mềm.

### Quy tắc trải nghiệm
- Mỗi màn có một việc chính và một nút chính. Chữ là tiếng Việt thường ngày.
- Mọi màn dùng được trên điện thoại. Việc xóa, khóa, đổi tiền phải hỏi lại.

## SP-07 | Trải nghiệm | Bàn điều hành của Hải Phong Global
### Đã có
| Nhóm | Làm được gì |
|---|---|
| Mở khách mới | Kiểm tên miền năm bước, chọn lĩnh vực, mô hình, gói, rồi khởi tạo và lấy link kích hoạt |
| Gói và tính năng | Bảng gói, bật tắt tính năng, sửa số người, số dự án, chỉnh riêng từng khách |
| Tư vấn theo ngành | Gợi ý phần nên có và gói nhỏ nhất đủ dùng cho từng mô hình kinh doanh |
| Theo dõi | Đang chạy, cần xem, sắp hết hạn, quá hạn, dung lượng, số người đang dùng |
| Xử lý | Gia hạn, khóa, mở lại, cấp lại link, sao lưu ngay |
| Khách mẫu | Thêm công ty bịa để xem thử, xóa hết không đụng khách thật |
| Đối tác giới thiệu | Hợp đồng, khách đã giới thiệu, hoa hồng, thuế khấu trừ, trang riêng cho đối tác |
| Trông hệ thống | Sức khỏe máy chủ, sổ lỗi, kết nối và khóa, duyệt bản mới, lịch sử lên bản |

### Cần thêm để quản được hàng chục khách
- Khách nào không ai dùng trong 7 ngày, để gọi hỏi thăm trước khi họ bỏ.
- Khoản phải thu theo tháng, khách nào quá hạn trả.
- Yêu cầu hỗ trợ đang mở của từng khách.

**Giới hạn cố ý:** Bàn điều hành chỉ thấy gói, hạn, dung lượng và số đếm. Không xem được khách hàng hay đơn hàng của công ty thuê.

## SP-19 | Trải nghiệm | Phần chỉ Hải Phong Global dùng
Các phần dưới đây đã có và đang dùng ở bản của Hải Phong. **Bản của khách thuê không có, không hứa với khách** cho tới khi chủ dự án quyết bán.

### Dự án loại Dịch vụ, làm cho công ty khác
| Nhóm | Gồm |
|---|---|
| Kế hoạch và giao việc | Hạng mục, người làm, hạn, việc chờ bên nào, đội ngũ quá tải, rủi ro, cuộc họp |
| Duyệt hai lần | Hải Phong duyệt trước, khách duyệt sau. Khách tự xem và duyệt ở Cổng đối tác |
| Hợp đồng | Phụ lục, điều khoản, đã giao và đã nghiệm thu so với cam kết từng kỳ |
| Hồ sơ và tri thức | Hồ sơ doanh nghiệp khách, kho tài liệu, câu không được dùng, kỹ năng, nguồn lực thuê ngoài |
| Marketing | Chiến dịch, lịch nội dung, sản xuất nội dung, kênh LinkedIn lãnh đạo, khách mục tiêu |
| Website | Nối WordPress, đưa bài đã duyệt lên web, chấm bài cho Google và AI tìm kiếm, đo sức khỏe trang |
| Chỉ số và báo cáo | Chỉ số tuần, tháng, quý, năm, báo cáo từng người, báo cáo tuần cho dự án |
| Trợ lý chuyên môn, Xưởng ấn phẩm | AI viết, dịch, soi bài, làm ảnh, landing, báo cáo, slide. Có kiểm chéo và người duyệt |

Màn Kinh doanh, gồm bàn giao khách từ marketing, cơ hội và báo giá, mới có ở một dự án.

### Phòng AI
Bốn phòng Công nghệ, Marketing, Media, Quảng cáo, mỗi phòng đi theo các bước có chỗ cho người duyệt. Văn phòng Agent cho thấy ai đang làm, đang chờ, đang vướng. Phần lớn việc vẫn cần người bấm duyệt hoặc mở phiên làm.

### Điều hành của Hải Phong
- Khách từ landing: nhận khách từ trang giới thiệu, báo chuông, chuyển sang dự án bán hàng.
- Bản đồ bộ não: tri thức mọi dự án, việc nên làm trước, lộ trình từng quý.
- Sổ yêu cầu và Duyệt việc: nhân viên góp ý, chủ dự án duyệt, đội làm, báo lại khi xong.

Chốt: chưa bán Phòng AI và phần điều hành của Hải Phong. Phí AI do khách thuê tự trả bằng khóa của họ.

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

Chốt: số khách dự kiến trong quý 1 và quý 2 năm 2027 đều dưới mốc 40, nên chưa làm chặng mở rộng trong hai quý này.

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
| Sao lưu từng khách | Mỗi đêm, và bấm tay | Nhiều lớp bản sao, ở nhiều nơi |
| Khôi phục | Làm tay | Thử thật mỗi tháng một lần, có ghi kết quả |
| Lên bản mới | Sao lưu rồi lên, hỏng thì tự về bản cũ | Lên cho nhóm khách thử trước, một ngày sau mới lên hết |
| Báo trước cho khách | Chưa có | Báo trước ít nhất một ngày nếu phải dừng |

**Mục tiêu nội bộ, đã chốt:** mất tối đa 24 giờ dữ liệu, mở lại trong 4 giờ kể từ lúc phát hiện. Chưa cam kết với khách trước khi thử khôi phục đạt.

## SP-12 | Kỹ thuật | Kết nối bên ngoài
| Kết nối | Dùng để | Hiện nay | Với khách thuê |
|---|---|---|---|
| POS Cake | Lấy đơn, sản phẩm, tồn kho, tình trạng giao, đẩy đơn lên từ CRM | Có | Hải Phong mở cho từng dự án, sau đó khách tự dán khóa của họ |
| Tin nhắn Pancake | Đọc, trả lời tin nhắn và bình luận mọi Page, lên đơn từ tin | Có | Hải Phong mở cho từng dự án |
| Facebook | Tự lấy chi phí quảng cáo, tăng, tắt chiến dịch | Có ở một dự án | Chưa có, nhập tay hoặc nạp từ bảng tính |
| Google Drive | Gửi bản sao lưu đã khóa mỗi đêm | Có | Do Hải Phong lo |
| Landing page | Khách để lại số tự về CRM | Có, chỉ bản Hải Phong | Chưa có |
| Website WordPress | Đưa bài đã duyệt lên web, đo sức khỏe trang | Có, chỉ dự án Dịch vụ | Chưa có |
| AI | Trợ lý viết, dịch, soi bài | Có, chỉ dự án Dịch vụ | Khách tự trả bằng khóa của họ, mặc định tắt, khách tự đặt trần mỗi tháng |
| Tên miền | Mỗi khách một tên | Có | Tên phụ của Hải Phong, hoặc tên riêng của khách |

Kết nối nào hỏng thì phần còn lại vẫn chạy, và màn báo rõ hỏng ở đâu, sửa thế nào.

## SP-13 | Vận hành | Hỗ trợ khách thuê
| Mức | Ví dụ | Trả lời trong | Xử lý trong |
|---|---|---|---|
| Gấp | Cả công ty không vào được | 30 phút trong giờ làm | 4 giờ |
| Cao | Không lên được đơn, số sai | 2 giờ làm việc | 1 ngày |
| Thường | Hỏi cách dùng, lỗi nhỏ | 1 ngày làm việc | Bản kế tiếp |

Các mức này đã chốt, tính trong giờ làm. Khách gửi yêu cầu ngay trong phần mềm, kèm ảnh. Người của Hải Phong không đăng nhập vào bản của khách khi chưa được khách đồng ý.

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
