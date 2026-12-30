# 7.3: Vinalift có màn Kinh doanh; Nút Chat cố định góc trên; menu trượt trên điện thoại; Hướng dẫn chỉ hiện bài của màn mình mở được; Phòng Lập Trình có Luồng GitHub, Lõi và dự án, Cơ sở dữ liệu, Bảng phân tích; thông báo có nút Đã đọc; tải tệp vào hồ sơ, hợp đồng; gợi ý địa chỉ giao

Cần hỏi: có, bản này gồm cả phần 6.4 tới 7.2 chưa rõ đã lên hay chưa. Phần thêm ở 7.3 đổi khai báo dự án Vinalift: thêm 4 quyền, 2 vai trò, vài bảng dữ liệu, không bỏ quyền của ai, không xóa dữ liệu; phải lên bằng len.cmd kèm --cau-hinh ban-cat/cau-hinh-vinalift-kd.py. Phần thêm ở 7.2 chỉ là giao diện, không đổi giá, lương, quyền, dữ liệu. Phần thêm ở 7.1 đổi ai đọc được bài hướng dẫn nào, chủ dự án đã chọn cách lọc và cho gộp ngày 30/12/2026; không đổi quyền của vai nào trong CRM, không đổi giá, lương, không xóa dữ liệu, không mở cổng ra ngoài. Phần thêm ở 7.0 chỉ để xem: đọc kho mã công khai 15 giây một lần khi có người mở thẻ, và đo dung lượng dữ liệu mỗi ngày một lần, không đọc nội dung, không đổi giá, lương, quyền, không xóa dữ liệu. Phần thêm ở 6.9 chỉ đổi nút trên thông báo, không đổi giá, lương, quyền, không xóa dữ liệu. Chủ dự án đã bấm Đưa lên luôn ngày 30/12/2026 cho bản có phần tải tệp, gồm cả phần 6.4 tới 6.6. Phần thêm ở 6.8 không đổi giá, lương, không đổi quyền của vai nào, không xóa dữ liệu, không mở cổng ra ngoài; có thêm hai bảng ghi tệp và nơi giữ tệp trên máy chủ, ai xem được thì ghi ở ý đầu tiên dưới đây. Phần thêm ở 6.7 chỉ là gợi ý khi gõ địa chỉ, không đổi giá, lương, quyền, dữ liệu. Phần thêm ở 6.6 chỉ đọc kho mã công khai 5 phút một lần, không đổi giá, lương, quyền, không xóa dữ liệu. Phần thêm ở 6.5 không đổi giá, lương, quyền, không xóa dữ liệu; có thêm một bảng ghi đích từng quý. Phần 6.4: dự án lấy đơn từ POS Cake như MSmile nay hiện đủ nút xử lý nhiều đơn cho sale, trưởng nhóm và quản lý (quyền từng đơn không đổi, đơn của POS Cake vẫn bị khóa). Kèm hai chỗ sửa trong phần lõi chưa có mã duyệt YC: chặn ghi Đã thu tiền với đơn đang chờ sang POS Cake, và hàm tạo dữ liệu mẫu dự án Dịch vụ của bản 5.8. Màn Kết nối và khóa của bản 6.1 cho Chủ hệ thống đổi khóa của các dự án ngay ở Trung tâm

**Cập nhật**
- Vinalift có màn Kinh doanh: nhận khách từ marketing, cơ hội, báo giá có người duyệt, khách 360, phân tích. Vai trò mới: Nhân viên kinh doanh, Trưởng phòng kinh doanh. Vai Quản lý thấy ngay, người khác được gán vai mới thì mới thấy.
- Nút Chat có số tin chưa đọc nằm cố định ở góc trên bên phải, trên máy tính và điện thoại, ở Trung tâm và mọi dự án.
- Tên của bạn và nút thu gọn menu đứng yên ở cuối menu, danh sách màn dài tới đâu cũng thấy.
- Điện thoại: menu trượt ra từ mép trái, xếp nhóm như trên máy tính. Mở bằng nút ba gạch ở góc trên hoặc nút Thêm ở thanh dưới, đóng bằng cách vuốt sang trái, chạm ra ngoài hoặc bấm Lùi.
- Điện thoại dùng giống ứng dụng iPhone hơn: cuộn xuống thì tên màn thay cho logo, chạm lại thẻ đang mở để về đầu trang, vào cuộc trò chuyện thì màn trượt từ phải sang. Đã đưa CRM ra Màn hình chính thì biểu tượng có số tin Chat chưa đọc.
- Hướng dẫn: ai cũng đọc được phần dùng chung, còn bài của màn nào thì chỉ người mở được màn đó ở ít nhất một dự án mới thấy. Bài vận hành chỉ Chủ hệ thống đọc. Áp cho mục lục, ô tìm, ảnh, nút Hướng dẫn, thẻ link trong chat và Trợ lý hỏi cách dùng. Đổi vai trò thì bài đổi theo sau hơn một phút.
- Hướng dẫn: cuộn tới mục nào thì menu bên trái sáng đúng mục đó.
- Phòng Lập Trình có thẻ Luồng GitHub: tài khoản nào vừa gửi gì, GitHub kiểm tới đâu, phần nào đã vào bản chính, máy chủ đang chạy bản nào. Vẽ 5D với ba bối cảnh, có nút chạy lại 24 giờ qua.
- Cấu trúc mã có cách xem Lõi và dự án: khu lõi dùng chung ở giữa, từng dự án nối vào, thấy ngay dự án nào dùng bao nhiêu chức năng của lõi, viết riêng phần nào.
- Cấu trúc mã có Cơ sở dữ liệu và Bảng phân tích: bảng nào là dữ liệu chính, nhớ đệm, nhật ký, bảng nào chưa thấy nơi đọc, nặng bao nhiêu ở từng dự án; mã và dữ liệu xem chung theo lõi, từng dự án, từng mảng việc.
- Thông báo: thẻ báo nổi và từng tin trong chuông có nút Đã đọc, bấm là xong, không chuyển màn. Bấm vào tiêu đề thì mở đúng đơn, đúng việc, đúng cuộc chat. Tin công ty cần xác nhận vẫn phải mở ra đọc rồi mới xác nhận.
- Tải được tệp Word, Excel, PDF lên bốn chỗ: từng hợp đồng lao động, mục Tài liệu mới trong hồ sơ nhân viên, từng hợp đồng của dự án Dịch vụ, tab Tài liệu mới ở Hồ sơ dự án. Tệp hơn 10 MB thì CRM cảnh báo, ghi rõ tên và dung lượng, và không tải lên. Tệp hợp đồng lao động: Quản trị nhân sự, Chủ hệ thống và chính nhân viên xem được. Tệp hồ sơ nhân viên: chỉ Quản trị nhân sự và Chủ hệ thống. Tệp hợp đồng dự án: người vừa xem được hợp đồng vừa xem được tiền. Khách không thấy tệp nào.
- Lên đơn, sửa đơn, đổi hàng: gõ địa chỉ giao là có gợi ý phường, xã, tỉnh theo địa chỉ mới và cũ, không cần gõ dấu. Tên cũ có ghi nay là phường, xã nào. Hộp dưới ô tách riêng số nhà đường với phường xã tỉnh, thiếu số nhà thì báo. Không chọn gợi ý thì ô giữ nguyên chữ đã gõ.
- Phòng Lập Trình và Phòng Claude tự đọc nhánh, lượt kiểm và Sổ yêu cầu trên GitHub 5 phút một lần, nên bảng Việc của từng agent có việc thật, không cần ai gửi báo cáo.
- Điện thoại: ở đầu trang vuốt xuống rồi thả tay thì CRM lấy lại số của màn, menu và chuông, không chớp trắng. Có ở Trung tâm và mọi dự án. Đang gõ dở hay đang tích chọn thì không tải lại.
- Kế hoạch của dự án Dịch vụ (Vinalift, EIA) có thẻ Roadmap: quý này và bốn quý sau, phần trăm đã xong, việc gấp, đích từng quý. Ba kiểu xem: Hành trình, Cột quý, Dải. Trên máy tính kéo thẻ sang quý khác thì đổi hạn.
- Hộp Giao cho đội có ba trạng thái riêng: đang mở phiên, chưa rõ, chưa giao được. Chưa rõ thì có nút Đã thấy phiên để ghi là đã giao, khỏi giao trùng.
- Phòng Lập Trình: khối Việc vào đội tiếp theo tự đổi sau vài giây, có số việc ở từng chặng. Phòng 3D cuộn khuất thì ngừng vẽ. Gói màn Hệ thống nhẹ từ 89 KB còn 32 KB.
- Thêm phép kiểm cho 15 đường ghi dữ liệu trước đây chỉ được thử lượt bị từ chối. Không đổi gì trên màn.
- Thẻ Đầu vào, chặng Chờ bạn duyệt: mỗi việc có ô chọn ở đầu dòng, có Chọn cả trang, rồi bấm một nút để duyệt hết các việc đã chọn. Dấu chọn giữ nguyên khi sang trang và khi màn tự cập nhật, tối đa 100 việc mỗi lần. Yêu cầu do nhân viên gửi không có ô chọn, vẫn phải mở ra đọc.
- Hướng dẫn thêm hai bài. Phân quyền theo từng loại dự án: mọi vai trò, mọi quyền của dự án bán hàng, bán hàng có quản lý quảng cáo và dịch vụ. Phần dùng chung cho mọi dự án: ai mở được màn quản trị nào, việc nào mở màn nào. Bảng quyền lấy thẳng từ phần mềm. Bản này không đổi quyền của ai.
- Màn mới Kết nối và khóa, nhóm Hệ thống, chỉ Chủ hệ thống thấy: xem khóa POS Cake, Facebook, Claude, ChatGPT, Gemini của mọi dự án, cùng Google, hộp thư và khóa CRM cấp cho Claude. Thử, đổi, bỏ ngay tại chỗ, có từng bước lấy khóa. Khóa mới được thử trước, không dùng được thì khóa cũ vẫn chạy. Đổi và bỏ phải nhập lại mật khẩu, mọi Chủ nhận chuông.
- Khóa CRM cấp cho Claude sắp hết hạn thì có chuông trước 14 ngày và 3 ngày.
- CRM soi tệp giữ khóa mỗi phút. Tệp hỏng, không đọc được hoặc tài khoản khác trên máy chủ đọc được thì Chủ nhận chuông, và có dòng riêng ở nhóm Bảo mật của Sức khỏe hệ thống.
- Địa chỉ kho mã và tài liệu ghi yêu cầu nay là thông số, đổi được ở cuối màn Kết nối và khóa, không phải sửa mã. Chỉ người duyệt bản đổi được, có hỏi mật khẩu.
- Sổ yêu cầu tự lấy tài liệu yêu cầu mỗi 10 phút, không cần bấm Tổng hợp yêu cầu. Lần nào không lấy được thì màn ghi giờ và lý do.
- Thẻ Đầu vào và Duyệt việc tự đổi trong khoảng 3 giây, không mất dấu tick, chỗ cuộn hay hộp đang mở. Mất mạng thì ghi rõ số có từ lúc nào.
- Đầu vào xếp việc theo dải luồng từ Chờ bạn duyệt tới Xong, tách Đang vướng và Chờ đưa lên khỏi Đội đang làm.
- Hộp Giao cho biết việc nào làm chung, việc nào chưa rõ chỗ sửa. Ở Duyệt việc, Lưu tạm, Loại trừ, Sửa, Xóa nằm trong nút ba chấm.
- Bấm Giao: CRM chờ Claude lâu hơn, từ 20 lên 45 giây. Chưa biết kết quả thì ghi rõ vì sao.
- Đơn hàng: ID quảng cáo nằm ngay dưới tên Page ở cột Nguồn, vẫn bấm để chép đủ mã.
- Đơn hàng: ô Tất cả nhân viên có mọi người đang làm, ghi tên kèm chức vụ.
- Đơn hàng: tích đơn là có đủ nút xử lý hàng loạt kể cả khi chưa bật Đẩy đơn. Đơn của POS Cake được bỏ qua kèm lý do.
- Nút Lên đơn có nền xanh ở mọi dự án, kể cả dự án chưa bật Đẩy đơn. Bấm vào vẫn hiện lời giải thích như trước.
- Chat nội bộ hiện tên nút ngay khi rê chuột. Màn Tin nhắn khách không còn báo AI dừng khi AI tắt có chủ ý.
- Hướng dẫn: mỗi mục trong bài có số thứ tự, giống nhau ở mục lục và trong bài. Link cũ vẫn mở đúng.
- Các việc đã làm xong từ trước trong Sổ yêu cầu chuyển sang Đã xong.

**Đã sửa lỗi**
- iPhone: thẻ báo nổi, ví dụ báo khách mới chưa có ai nhận, bị kéo cao hết màn và hai nút dài theo. Nay thẻ cao đúng bằng nội dung.
- Cuộn chuột trên menu bên trái thì các mục không còn sáng tắt liên tục.
- Giao việc cho đội xong mà CRM vẫn báo chưa rõ vì mã phiên đổi dạng.
- Cài đặt của dự án: hàng mục ở màn hẹp hết chồng chữ lên nhau.
- Bấm ô ngày ở Bảng công, ô Tắt giảm hay Tăng ngân sách ở Tăng, tắt, lên camp không còn bật nhầm menu tài khoản. Sửa luôn vài chỗ cùng kiểu chưa ai báo: biểu mẫu khóa ở Trợ lý chuyên môn, nút Thử lại ở kho POS, nút tìm ở Phân tích Ads.
- Đổi, ngắt Google Drive, tạo khóa mở bản sao, khai hoặc bỏ hộp thư gửi đều phải nhập lại mật khẩu của mình. Trước đây ai ngồi vào máy Chủ đang mở là chuyển được cả bản sao dữ liệu sang Drive khác. Mỗi lần đổi nơi giữ bản sao, mọi Chủ hệ thống nhận được chuông.
- Lưu một khóa kết nối đúng lúc máy chủ không đọc được tệp giữ khóa thì mất hết các khóa khác của dự án. Nay CRM từ chối lưu và báo rõ, khóa cũ còn nguyên.
- Tệp giữ kết nối Google Sheet nay chỉ phần mềm CRM đọc được, tệp có từ trước cũng tự đóng lại. Lệnh gửi lên Google Drive không còn đi theo địa chỉ lạ.
- Đơn thu hộ đang chờ sang POS Cake mà ghi Đã thu tiền lúc tắt Đẩy đơn thì mất dấu đã thu, khách có thể bị đòi tiền hai lần. Nay CRM không cho ghi và báo lý do.
- Hộp Nối đội bị trình duyệt điền nhầm tên đăng nhập.
- Dự án Dịch vụ: tạo dữ liệu mẫu lần hai không còn báo lỗi trùng và không nhân đôi số liệu.

**Lỗi phát hiện, chưa sửa**
- Đổi khóa ngay trong màn của từng dự án vẫn chưa hỏi mật khẩu, và khóa POS ở đó lưu mà chưa thử. Chờ chủ dự án chọn quản lý dự án có được tự đổi hay không.
- Địa chỉ máy chủ còn nằm trong vài lệnh chạy ở máy Windows. Chờ tạo tệp cấu hình ở máy đó rồi mới bỏ được.
- Lịch của đội trên Claude chưa gắn kho mã nên đội mở phiên được mà không đẩy mã lên được. Chủ dự án gắn trong phần sửa lịch.
- Màn Chat nội bộ ở Vinalift từng báo lỗi 2 lần (YC-123), đang tìm nguyên nhân.
- Điện thoại: ở chế độ Chọn, nhãn nhà mạng che chữ Thu COD. Tên người dài làm tràn nhãn lọc.
- Sau khi xử lý hàng loạt, câu báo không nhắc lại các đơn đã bỏ qua ở bước xem trước.

**Nguy cơ còn lại**
- Lọc bài hướng dẫn mới thử với dự án giả lập dùng bảng vai trò thật, chưa thử trên máy chủ đang chạy. Dự án đang tắt mà chưa lần nào hỏi được quyền thì bài của dự án đó tạm ẩn.
- Đo dung lượng đọc hết tệp dữ liệu nên có thể nặng ổ đĩa vài chục giây ở dự án lớn. Mỗi tệp tối đa khoảng một phút rồi tự dừng.
- Gợi ý địa chỉ mới bấm thử ở form lên đơn, chưa bấm thử ở sửa đơn, đổi hàng và chưa gửi đơn sang POS Cake thật. Phường cũ bị chia cho nhiều phường mới thì CRM nêu hết, người lên đơn hỏi khách rồi chọn.
- Việc chưa đẩy lên GitHub thì Phòng Lập Trình chưa biết. Việc chờ gộp, chờ duyệt dồn về Trưởng dự án; agent nào làm là suy từ bước và tên việc, trừ khi tên việc có thẻ mã agent.
- Màn Kết nối và khóa mới thử với POS, Facebook, AI giả, chưa thử với khóa thật. Lần đầu nên bấm Thử từng khóa trước, rồi mới đổi.
- Phần tự lấy tài liệu mới thử bằng tài liệu giả, vì máy viết mã không vào được Google. Đường lấy là đường của nút Tổng hợp yêu cầu đang chạy.
- Chưa rõ vì sao lần bấm Giao 30 việc không có trả lời. Bản này để CRM ghi lại nguyên nhân cho lần sau.
- AI đã tự dừng từ trước bản này thì không còn dải báo. Nên xem ở Cài đặt AI còn bật không.
- Đang đứng cuối trang Duyệt việc mà có việc mới ở đầu danh sách thì dòng đang xem có thể xê dịch.
- Chưa thử trên Safari và điện thoại thật, gồm cả phần vuốt để tải lại và thẻ báo nổi. Lên xong nên mở trên iPhone xem một lần.
- Roadmap mới thử bằng số liệu giả. Việc chưa có hạn nằm ở cột riêng, đặt hạn thì mới vào quý.
