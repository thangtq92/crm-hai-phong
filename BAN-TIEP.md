# 15.0: số liệu và duyệt chặt hơn: một luật đúng hạn, khách mua lại theo ngày, hai người duyệt tiền và giá, nghỉ việc tự khóa, hợp đồng đang chia mà sửa thì về nội bộ

Cần hỏi: có. Bản này đổi cách tính lương ngày lễ, tiền đối tác, quyền duyệt và quyền chia hợp đồng. Không khai dự án mới, không mở cổng mới.

**Cập nhật**
- Việc tính đúng hạn theo hạn giao ban đầu và ngày nộp. Lùi hạn thì phiếu ghi số lần lùi, mọi màn dùng chung một cách tính. [màn: muc-tieu; dự án: trung-tam]
- Điểm nhân sự từ tháng 01/2027 tính theo hạn ban đầu, bỏ việc tự giao cho mình. Kỳ cũ giữ nguyên. [màn: nhan-su; dự án: trung-tam]
- Làm thêm ngày lễ trùng ngày nghỉ tuần được 300% sau khi kế toán xác nhận, chưa xác nhận thì 200%. Tháng đã chốt không đổi. [màn: nhan-su; dự án: trung-tam]
- Nhân sự sửa giờ ca của chính mình thì Chủ hệ thống duyệt. [màn: nhan-su; dự án: trung-tam]
- Hết ngày làm việc cuối thì tài khoản tự khóa. Người đã ghi nghỉ từ trước bản này thì Chủ hệ thống nhận báo, 24 giờ sau mới khóa. [màn: nhan-su; dự án: trung-tam]
- Trả hoa hồng đối tác cần người thứ hai xác nhận. Đối tác chấm dứt vẫn được trả khoản có trước ngày chấm dứt. [màn: gioi-thieu; dự án: trung-tam]
- Giá, phiếu nhập kho do một người lập, người khác duyệt. Giá cũ vẫn bán tới khi giá mới được duyệt. [màn: san-pham; dự án: tat-ca]
- Đổi hàng mà thu thiếu tiền chênh thì phải ghi lý do và chờ duyệt. [màn: don; dự án: msmile]
- Msmile: đơn chờ xác nhận chuyển khoản có dòng riêng, không nằm trong Cần thu. [màn: don; dự án: msmile]
- Giám đốc Msmile xem được mẫu quảng cáo. [màn: phan-tich; dự án: msmile]
- Sửa ngân sách, mã hàng, tài khoản, Page của camp đã duyệt thì phải duyệt lại. Người làm video không tự duyệt video của mình. [màn: phan-tich; dự án: msmile]
- Người bán đã khóa thì khách mới từ POS Cake về người nhận bàn giao, đơn vẫn đứng tên người bán. [màn: khach; dự án: tat-ca]
- Hợp đồng, điều khoản đang cho khách xem mà sửa thì về nội bộ, người chia nhận chuông để xem lại. Chỉ người xem được giá trị mới chia hợp đồng. [màn: hop-dong; dự án: vinalift, eia]
- Báo cáo tuần cho khách chỉ lấy số của tháng đã duyệt. [màn: bao-cao; dự án: vinalift, eia]

**Đã sửa lỗi**
- Khách mua lại đếm theo ngày: hai đơn cùng ngày là một lần mua, ở mọi màn và báo cáo. Số khách mua lại, doanh thu mua lại có thể giảm so với trước. [màn: bao-cao; dự án: tat-ca]
- Mã hàng chưa đủ số nhập, xuất thì tồn kho ghi Chưa có số, không đoán. [màn: pos-kho; dự án: tat-ca]
- Gói chỉ có Chat: người nhận mở, nhận, báo xong được việc giao trong chat.
- AI hỏng ngay lúc nối thì không trừ lượt.
- Hơn một trăm lỗi khác về khách, đơn, kho, công, lương, việc, thông báo, quảng cáo, hợp đồng tìm thấy khi rà từng chức năng.

**Lỗi phát hiện, chưa sửa**
- Quản lý dự án vẫn tự duyệt được video, kịch bản do mình làm. Chuyển video cho người khác rồi tự duyệt cũng chưa chặn.
- Đổi tiền thẳng trên Facebook, đổi đơn thẳng trên POS Cake thì CRM chỉ thấy sau, không chặn được.
- Chia lại khách chỉ làm được với tài khoản đã khóa.
- Kế hoạch camp: đánh dấu Đã lên được cả với dòng chưa duyệt, có từ trước.
- Người rời nhóm chat rồi vào lại thì đọc được cả lời nhắn lúc vắng mặt.
- Đơn trả một phần bên POS Cake chưa trừ doanh số, chưa khóa số tháng cũ. Hai phần này nằm ở bản tiền đơn hàng, làm sau.
- Nhóm chat: ba loại tin Việc ngày, Điểm việc, Tổng kết không ẩn lại tên dự án khi có người mới vào nhóm. Tin cũ quá 30 ngày cũng vậy.
- Nhóm chat: người bị chuyển việc đi khi chưa bấm nhận thì không có chuông riêng, dòng chờ nhận của họ tự hết.
- Việc hôm nay Msmile: khách vừa nhận hàng đổi mà đơn gốc đã quá 30 ngày thì vẫn nằm ở Khách cũ chăm lại, vì CRM không tính đơn Đổi là lần mua mới.
- Điều hành: ngày 2, 3 đầu tháng, dự án nghỉ bán ngày 1 bị dự báo gần 0. Câu đầu màn có ghi còn sớm để kết luận, dòng của dự án thì chưa nhắc.
- Số liệu: việc hôm nay đã loại, số khớp lại rồi lệch lần nữa trước khi máy kịp so ngày đó thì không ra việc mới.
- Bài sửa theo lời khách: màn duyệt trong dự án có nhắc, phiếu duyệt mở từ Trung tâm chưa nhắc.
- Hai người cùng ghi khó khăn, giải pháp của một hạng mục trong cùng một giây thì người sau có thể đè người trước.
- Màn Vận hành: việc giao lại mà mã đã có ở một dòng Sổ cũ thì bị tính là đã nhận. CRM đọc GitHub cách nhau hơn 30 lượt kiểm thì lịch sử lượt kiểm hở ở giữa mà màn chưa báo.
- Quảng cáo: camp có nhiều đơn của khách thuộc camp khác mà số đơn chưa vượt số khách thì giá một khách vẫn có thể cao hơn thật.
- Đơn hàng trên điện thoại: số đơn ở đầu màn của nhân viên đếm theo người bán, chưa ghi rõ, nên khác số ở nút Tất cả.

**Nguy cơ còn lại**
- Lương ngày lễ, hai người duyệt, tự khóa người nghỉ việc mới thử bằng dữ liệu dựng. Lên rồi cần xem bảng lương tháng đang mở trước khi duyệt.
- Người đã khóa trước bản này chưa có người nhận bàn giao, nên hội thoại và khách của họ để trống tới khi quản lý chọn.
- Đối tác đã chấm dứt từ trước chưa có ngày chấm dứt, cần điền thì khoản cuối mới tính đúng.
- Nhóm chat giao người thật mới thử bằng dữ liệu dựng. Lên rồi cần chọn người phụ trách cho từng đội, từng dự án. Chưa chọn thì mỗi ngày nhóm chỉ có một tin đếm số việc.
- Phần Quản trị ở Dashboard mới thử với dữ liệu dựng, lên rồi cần so với số thật. Hoa hồng là ước tính của công ty trên doanh thu quảng cáo, CRM chưa có mức hoa hồng của từng sale.
- Kỳ này của Msmile ở Dashboard so với số ngày liền trước, chưa so với cùng đoạn của kỳ trước.
- Nhóm khách ở Việc hôm nay mới thử bằng dữ liệu dựng. Lên rồi cần mở từng nhóm xem có đúng khách không, nhất là nhóm chuyển hoàn vì dựa vào trạng thái hãng vận chuyển báo về.
- Link ở hộp duyệt mở màn của bản đang chạy, phần mới chỉ thấy sau khi lên. Mục người viết bản không khai màn thì không có link. Nút của từng dự án mới thử bằng dữ liệu dựng.
- Màn Số liệu và Điều hành mới thử bằng dữ liệu dựng. Lên rồi cần xem số thật, nhất là ngày đầu có thể ra tới 5 việc chờ duyệt.
- Dự án chưa chạy bản này thì màn Số liệu chưa phân biệt được đã hết lệch với đang bỏ qua, nên việc vẫn để mở chờ người đóng.
- Tháng chốt công trước bản này chưa lưu lịch ca, nên lương tháng đó vẫn đổi nếu sửa ca trước khi duyệt lương.
- Đơn nghỉ sáng và chiều cùng một ngày, sau đó đổi sang ca không nghỉ trưa, thì phép bị trừ hai công. Có từ trước, chưa sửa.
- Nhánh của một phiên Claude không ghi mã việc thì CRM không biết phiên đó làm việc nào. Dòng Chưa ai làm có nhắc mở phiên xem trước khi đưa về.
- Nút Nhắn mở Pancake mới thử bằng dữ liệu dựng. Lên rồi nên bấm thử một khách thật. Người mở phải đang đăng nhập Pancake và có quyền ở Page đó.
- Chênh lệch giảm giá: giá gốc lấy giá danh mục hôm nay khi giá trên đơn thấp hơn. Mới tăng giá thì đơn cũ có thể bị tính giảm quá tay. Đơn có món chưa khớp mã chưa so được, số này mới thử bằng đơn dựng.
- Báo cáo nợ hàng đếm mọi món trong đơn nợ, vì CRM chỉ đánh dấu nợ cho cả đơn. Mới thử với đơn dựng, lên rồi cần xem lại trên số thật.
- Màn Vận hành mới thử với Sổ trong kho mã và bản chụp việc đã giao. Lên rồi cần xem lại số Chưa ai nhận và số tự đưa về trên dữ liệu thật.
- Việc tự về hàng khi đội không đọc mới thử với máy Claude giả. Lần đầu nên giao một việc và xem trọn. Phiên cũ đọc trễ sau khi CRM đã giao lại thì có thể có hai phiên cùng việc, CRM báo chuông.
- Lương, công, giá vốn, tồn kho và số của dự án Dịch vụ chưa được soát trong lượt soát số ngày 02/01.
- Tự giao đội, trò chuyện AI và chuỗi bước mới thử với máy Claude giả. Lần bật đầu nên đặt trần thấp, xem trọn một việc rồi mới nâng.
- Câu hỏi AI: máy chỉ chặn được câu có dấu hiệu dễ nhận. Tên khách viết thường, số tiền viết bằng chữ, mật khẩu không ghi rõ vẫn có thể gửi đi.
- Đang hẹn giờ giao việc ở claude.ai thì tắt lịch đó trước khi bật tự giao, kẻo một việc có hai phiên.
- Khôi phục dữ liệu cũ thì tự giao đội tự tắt. Đưa việc đã giao ra khỏi hàng rồi mới bật lại, kẻo giao lần hai.
- Giao video thì ra kịch bản, đề bài và lệnh dựng. Chưa có trạm dựng nên chưa tự ra tệp video.
- Bật đẩy đơn và ảnh lên website mới thử với POS Cake và WordPress giả.
- Đề xuất làm tiếp: số của nhóm Hệ thống và Giao diện mới thử bằng dữ liệu dựng. Lên rồi cần mở màn xem số thật có hợp lý không.
- Ý của hội đồng do AI viết, chưa có người thật soi. Văn bản luật nào mới đọc qua bài tóm tắt đều ghi rõ, luật sư phải mở bản gốc.
- Điểm nhân sự: tháng đầu ít người có đủ dữ liệu nên có thể chưa ai có hạng. Nhân viên gửi đề nghị xem lại lần hai thì câu trả lời lần trước không còn trên phiếu.
- Màn Website mới thử với WordPress giả. Nối thật xong thì đưa một bài nháp trước, xem trong WordPress rồi mới đăng công khai. Phần cho Google có thể không tự sang Rank Math, lúc đó CRM nhắc dán tay.
- Đẩy đơn sang POS Cake mới thử với POS giả. Khóa POS Cake của từng dự án phải có quyền ghi đơn. Bật xong nên lên thử một đơn, thấy bên POS Cake rồi mới cho cả đội làm theo.
- Bốn thợ chưa có sẵn: quản lý dự án phải nhập gói Xưởng ấn phẩm một lần ở Trợ lý chuyên môn, Kho bối cảnh. Chưa thử với Claude thật, nên đơn đầu tiên của mỗi loại cần xem kỹ.
- Cỡ dữ liệu và mức tăng mỗi ngày chỉ có từ ngày bật, cần 14 ngày mới đủ để thay phần ước tính.
- Việc trực do máy đo rồi giao, khép khi số đo đã hết. Sửa mã thật vẫn cần phiên Claude hoặc người lập trình nhận.
- Nạp một lần nhận chữ dán và tệp .txt, .md. Tệp Word, PDF thì phải mở ra, chép rồi dán.
- Bản đồ 5D mới thử với kết nối giả lập, chưa xem với POS Cake, Facebook thật đang chạy.
- Hôm đầu mỗi nhóm có nhiều việc mới cùng lúc nên sẽ nhiều tin. Mỗi nhóm tối đa 60 tin một ngày ở dòng chính, mỗi lượt giao tối đa hai việc. Tin của đội không rung điện thoại, trừ khi nhắc đúng tên.
- Câu nói vòng thì máy có thể hiểu nhầm câu hỏi thành việc cần làm. Việc đó nằm ở ngăn Chờ duyệt, bỏ đi là xong.
- Hình luồng việc mới thử trên máy giả lập, chưa mở trên iPhone thật. Máy không vẽ được ba chiều thì hiện lời báo, các phần khác vẫn dùng được.
- Số ở ba phòng hỏi lại 45 giây một lần, nên có thể chậm hơn việc thật chừng đó.
- Tự gửi việc Trợ lý sang Claude mới thử với máy Claude giả. Lần nối thật đầu tiên cần xem một lượt chạy trọn vẹn. Môi trường Claude của Trợ lý phải để riêng, không gắn khóa khác, vì đề bài do nhân viên gõ được đưa cho Claude đọc.
- 11 luật tính mới thử bằng dữ liệu dựng. Lên rồi cần so Tổng quan, Dashboard và tin sáng trên số thật một ngày.
- Số hoàn đã lưu ở Trung tâm chỉ được tính lại trong 44 ngày gần nhất, vào ban đêm. Ngày xa hơn giữ số cũ.
- Ảnh trong bài hướng dẫn màn Đơn hàng, Quảng cáo chưa chụp lại, chữ trong ảnh có thể khác màn thật.
