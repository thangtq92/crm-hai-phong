# 9.8: Lỗi soi ban đêm soạn sẵn việc sửa, giao cả loạt một lần bấm; bớt bốn chỗ hỏng, chậm; kèm 9.7 Marketing và Media, 9.6 đồng bộ POS Cake chặn sai tiền, 9.5 đếm số, 9.4 hộp điểm danh, 9.3 khách thuê, 9.2 đơn giao lỗi, 9.1 thanh dưới, 9.0 siết quyền về Chủ, 8.9 tới 8.4

Cần hỏi: có, bản này đổi quyền đang dùng thật. Mất: Quản lý dự án và mọi vai có quyền Sao lưu, dữ liệu mẫu không còn bật tắt POS, chat, Facebook thật, không đặt trần tiền quảng cáo và AI tới khi Chủ cấp. Giữ: ai đang là Quản lý, đang xem hết, xuất khách thì không bị gỡ, chỉ không cấp thêm cho người khác được. Chưa đếm được bao nhiêu người vì phiên viết không vào được máy chủ thật. Quản lý dự án được đặt luật thông báo và menu ghim sẵn cho dự án mình; người làm không tự rút tên để tự duyệt. Kèm 8.4: chỉ Chủ hệ thống đổi khóa, chủ dự án đã quyết ngày 31/12/2026. Riêng 9.4: thêm một cách gắn khóa ở cửa đọc Sổ lỗi từ xa (dòng X-Xem-Key), vẫn chỉ đọc, vẫn đúng một đường. Kho mã có thêm hook để phiên Claude tự ghi agent nào bắt đầu, agent nào xong. Riêng 9.6: CRM có thể báo Đã xác nhận sang POS Cake thật. Mặc định tắt, chỉ chạy khi người có quyền bật ở màn Đồng bộ POS. Riêng 9.8: CRM tự tạo việc sửa lỗi cho đội mà không đợi bấm duyệt, chỉ ở hai màn Tin tức và Việc mẫu, tối đa 5 việc mỗi đêm. Đội làm xong dừng ở nhánh, chủ dự án bấm Cho lên bản mới được gộp. Có công tắc tắt. Lỗi chưa gặp lại 3 ngày sau khi sửa thì tự chuyển Đã sửa

**Cập nhật**
- Lỗi soi ban đêm: CRM soạn sẵn việc sửa cho từng lỗi. Sáng có chuông mở thẳng ngăn Chờ duyệt, tích Chọn tất cả rồi bấm Giao sửa, tối đa 30 mục một lần. Mục CRM chưa chắc là an toàn thì để trống và ghi rõ số lượng. [màn: phong-lap-trinh; dự án: trung-tam]
- Lỗi ở hai màn chỉ đọc là Tin tức và Việc mẫu thì CRM tự giao đội sửa. Sửa xong chờ bấm Cho lên bản. Có công tắc tắt ở đầu màn. [màn: phong-lap-trinh; dự án: trung-tam]
- Sức khỏe hệ thống mở nhanh hơn khi xem 7 ngày, 30 ngày. Số giữ nguyên. [màn: suc-khoe; dự án: trung-tam]
- Phiên Claude đọc Sổ lỗi từ xa chỉ nhận loại lỗi và chỗ hỏng, không nhận câu chữ do người dùng gửi lên.
- Màn Marketing và Media ở Quản trị: đội Marketing 11 agent, đội Media 13 agent, mỗi đội đi qua sáu bước và hai cổng duyệt. Số lấy từ việc thật của dự án Dịch vụ, chỗ nào kẹt thì có nút tới đúng nơi xử lý. [màn: phong-marketing; dự án: trung-tam]
- Mở Marketing và Media là vào thẳng dự án Hải Phong Global. Trong dự án, màn Trợ lý chuyên môn có nút sang phòng này, chỉ Chủ hệ thống thấy. [màn: phong-marketing; dự án: trung-tam]
- Khách để lại tin ở landing được đếm theo từng ngành, nhờ mã gắn vào cuối link. Bấm mã để chép. [màn: phong-marketing; dự án: trung-tam]
- Đơn ghi kết quả gọi Đã xác nhận ở CRM thì POS Cake cũng sang bước Đã xác nhận, và ngược lại. Mặc định tắt, bật ở màn Đồng bộ POS. Bỏ tích ở CRM thì không lùi bước ở POS Cake, chỉ hiện cảnh báo. [màn: don, dong-bo; dự án: tat-ca; yêu cầu: YC-105]
- Tắt rồi bật lại đồng bộ thì việc cũ không tự gửi, màn báo số đơn phải xác nhận tay.
- Cấu trúc mã ghi rõ số lượt hỏng, số lỗi thật của từng dự án, mỗi thứ đếm một lần. Chức năng hỏng vì cùng một chỗ thì gộp một dòng, có nút mở Sổ lỗi. [màn: cau-truc; dự án: trung-tam]
- Hộp điểm danh trên điện thoại tắt được bằng nút Tắt trên điện thoại này, phím Esc hoặc nút Lùi, tải lại trang không hỏi lại lượt đó. Tắt không tính là đã điểm danh. Bấm có mặt và chấm công vẫn chỉ trên máy tính. [màn: cham-cong; dự án: trung-tam; yêu cầu: YC-141]
- Bảng việc của agent chỉ ghi đang làm khi có bằng chứng, nói rõ agent nào. Lượt chưa có tin xong hoặc mất tin có nhãn riêng. Việc chưa có người nhận nằm ở Chưa giao cho ai. [màn: phong-lap-trinh; dự án: trung-tam]
- Sức khỏe hệ thống đếm riêng lượt gặp lúc dự án mở lại theo lệnh. Dự án tự chết, treo, trả lỗi máy chủ vẫn tính là hỏng. [màn: suc-khoe; dự án: trung-tam]
- Cải tiến mỗi ngày mở nhanh hơn từ lần thứ hai, vì nhớ số của các ngày đã qua.
- Phiên Claude đọc được Sổ lỗi bằng khóa xem riêng, gắn cạnh khóa đọc yêu cầu. Chữ giống khóa, mật khẩu trong câu lỗi được che thêm.
- Khách thuê phần mềm mở lại sau khi lên bản mới: từ 6 giây còn khoảng 2 giây, đo trên máy thử. Trang báo sẵn sàng ngay khi dự án chạy, không chờ hết 5 giây.
- Đơn giao lỗi quá 2 giờ làm việc mà chưa ai liên hệ khách thì chuông báo trưởng nhóm. Lỗi ngoài giờ làm thì tính từ đầu ca sau. Có người gọi hoặc nhắn khách thì tin tự hết. Chỉ báo người, không tự gửi tin cho khách. [màn: pos-hoan; dự án: tat-ca; yêu cầu: YC-44]
- Điện thoại: thanh dưới đổi theo chức năng đang mở, màn đã ghim và hay mở đứng trước. Menu đầy đủ mở ở nút ba gạch góc trên bên trái, Chat ở góc trên bên phải. [màn: trang-toi; dự án: trung-tam]
- Bỏ khoảng 300 dòng mã, kiểu giao diện và đường API không còn nơi dùng. Màn hình, nút và số liệu giữ nguyên.
- Việc chờ làm: chốt các dòng vướng và đang làm mà mã đã lên từ lâu. Dòng còn lại ghi rõ đang chờ ai, chờ gì. [màn: phong-lap-trinh; dự án: trung-tam]
- Chỉ Chủ hệ thống cấp được vai Quản lý, quyền Xem khách và số liệu cả đội, Xuất danh sách khách. Quản lý dự án vẫn chia các quyền khác. Gán người vào vai đang có các quyền này cũng bị chặn, kể cả gọi thẳng máy chủ hay làm hàng loạt.
- Quyền mới Bật kết nối, đặt trần tiền, tách khỏi Sao lưu, dữ liệu mẫu: bật tắt POS Cake, đẩy đơn, chat, bật Facebook thật, trần tiền quảng cáo, trần và giá AI. Ban đầu chỉ Chủ có. Muốn giao cho quản lý, Chủ mở Phân quyền, vai Quản lý, bật quyền này. Khóa phần điều khiển Facebook và tắt AI thì quản lý vẫn làm được, để dừng tiêu tiền kịp lúc.
- Quản lý dự án không khóa, không hạ vai được Chủ hệ thống. Dự án đã khóa một người thì mở ở Trung tâm không tự mở lại ở dự án, CRM ghi rõ tên dự án còn khóa.
- Dự án bán lẻ: người viết bài không tự duyệt bài mình. Không còn ai khác duyệt được thì mới cho, lịch sử ghi rõ. [màn: mkt-noi-dung; dự án: tat-ca]
- Phiếu hạng mục dịch vụ ở Trung tâm: mọi người có quyền duyệt đều thấy nút Duyệt và mục chờ duyệt. Người làm không tự duyệt.
- Chủ đổi, bỏ khóa ngay trong dự án thì phải nhập mật khẩu, khóa mới được thử trước khi lưu.
- Màn nào bị khóa đều có câu ghi rõ ai làm được. Bài hướng dẫn về quyền đã cập nhật.
- Đội agent: mỗi agent một thẻ chuyển động theo việc đang làm, có cấp bậc, thanh điểm, hạng trong đội, huy hiệu và câu nói về việc thật. [màn: phong-lap-trinh; dự án: trung-tam]
- Bấm một agent để mở hồ sơ: báo cáo 7 ngày, từng việc đang ở bước nào, huy hiệu, việc gần đây, nút Giao việc ghi sẵn tên agent. [màn: phong-lap-trinh; dự án: trung-tam]
- Cấp bậc và huy hiệu tính từ Sổ yêu cầu, không ai chấm tay. Năm cấp, sáu huy hiệu, cách tính ghi ngay dưới đội hình.
- Bản mới lên thì mỗi người nhận nhiều nhất một tin, chỉ khi có màn mình dùng vừa đổi. Tắt được ở Cách nhận. [màn: thong-bao; dự án: trung-tam]
- Yêu cầu của bạn làm xong thì chuông báo đã sửa gì, ở bản nào, có nút mở thẳng màn và nút Còn lỗi để báo lại. [màn: yeu-cau; dự án: trung-tam]
- Trên điện thoại, chụm hai ngón hoặc chạm đúp không còn phóng cả trang. Xem ảnh thì phóng ngay trong khung ảnh. [màn: trang-toi; dự án: trung-tam]
- Đơn hàng: làm nhiều đơn một lượt hoặc đi đơn xong thì nhắc lại các đơn đã bỏ qua, kèm lý do. [màn: don; dự án: tat-ca]
- Người viết bản khai màn, dự án ở cuối mỗi dòng ghi chú. Dòng chưa khai chỉ cấp quản lý nhận.
- Sức khỏe hệ thống chia hai tab: Số đo giữ nguyên như cũ, Tri thức hỏi AI là phần mới. Chỉ người xem được Sổ yêu cầu mới thấy tab mới, máy chủ kiểm lại.
- Bản đồ tri thức: câu đã hỏi AI xếp theo 8 chủ đề, gộp câu trùng ý, có ô tìm, lọc tháng, bấm là mở đúng dòng trong Sổ. [màn: suc-khoe; dự án: trung-tam]
- Ra lệnh tốt hơn: so lệnh xong ngay với lệnh bị hiểu sai, ví dụ thật, 7 mẫu câu có nút chép. Hiểu mã và AI: 10 bài ngắn.
- Đề xuất làm tiếp: 9 tính năng, báo cáo kèm căn cứ. Nút Đưa vào Sổ yêu cầu chỉ đưa vào ngăn Chờ duyệt.
- Lên xong, người giao việc cho AI nhận một tin chuông có nút mở thẳng tab.
- Ghim menu: mỗi người ghim nhiều nhất 6 màn hay dùng lên đầu menu, xếp được thứ tự. Mỗi dự án một danh sách riêng, Trung tâm cũng có. Trên điện thoại các màn ghim nằm ở thanh dưới. [màn: trang-toi; dự án: trung-tam]
- Ghim sẵn theo vai trò: quản lý dự án đặt cho từng vai ở dự án mình, Chủ hệ thống đặt ở Trung tâm. Ai đã tự ghim thì giữ của mình. Ghim không mở thêm quyền.
- Thông báo, Cách nhận: tắt bật từng loại riêng ở từng dự án. Tab Đã nhận lọc được theo dự án. [màn: thong-bao; dự án: trung-tam]
- Luật thông báo của dự án: Chủ hoặc quản lý đúng dự án đổi mức, bật tắt từng loại. Không vượt được luật bắt buộc của công ty.
- Vinalift, màn Kinh doanh: mỗi cơ hội có Phiếu thông số kỹ thuật theo loại thiết bị. Máy đếm mục còn thiếu, nhắc từ bước Giải pháp kỹ thuật, báo đỏ khi đã báo giá. Có nút chép câu cần hỏi khách bằng tiếng Việt hoặc tiếng Anh. [màn: kinh-doanh; dự án: vinalift]
- Vinalift: tab Bằng chứng giữ chứng chỉ, dự án đã làm, biên bản thử. Trưởng phòng kinh doanh cho dùng, đủ chứng từ mới công khai được. Sắp hết hạn thì nhắc người giữ. [màn: kinh-doanh; dự án: vinalift]
- Vinalift: tab Phân tích có bảng khách nào đã vào danh sách nhà cung cấp (AVL), theo hạng. Thêm Canada, Campuchia, Lào và tiền CAD. [màn: kinh-doanh; dự án: vinalift]
- Khóa POS Cake, Facebook, Page Pancake, Claude, ChatGPT, Gemini và khóa phiên Claude Code: trong dự án chỉ Chủ hệ thống thấy ô dán, nút đổi, nút bỏ. Máy chủ cũng chặn, không chỉ ẩn nút. Quản lý dự án vẫn chọn cửa hàng, chọn tài khoản quảng cáo như cũ.
- Khách từ landing: nút Chuyển sang dự án đưa khách sang màn Khách hàng của dự án bán hàng gắn ở nơi nhận. Số đã có thì ghi thêm vào hồ sơ cũ, không tạo khách trùng. Chuyển rồi có nút mở khách ở dự án. [màn: khach-web; dự án: trung-tam]
- Nơi nhận có công tắc Tự chuyển khách mới, mặc định tắt.

**Đã sửa lỗi**
- Sửa thiết lập dự án lúc đông người: dự án mở lại chậm không còn bị coi là hỏng rồi trả về bản cũ. [màn: du-an; dự án: trung-tam]
- Ảnh trong Tin nhắn khách không còn phải chờ khi có người đang lưu dữ liệu. [màn: tin-nhan; dự án: tat-ca]
- Chăm lại khách hàng: đổi bộ lọc nhanh hơn, số giữ nguyên. [màn: cham-lai-khach-hang; dự án: tat-ca]
- POS Cake vừa đổi món, số lượng, giá, phí giao hoặc giảm giá đúng lúc CRM sửa ghi chú, địa chỉ hay đi đơn: CRM dừng, không tạo vận đơn, báo người so lại. Trước đây tiền thu hộ bị kéo về số cũ, món vừa thêm có thể mất. [màn: don; dự án: tat-ca]
- Lịch sử Golive cộng lặp: lỗi chưa sửa nay chỉ đếm danh sách của bản đang chạy, cập nhật và lỗi đã sửa đếm một lần ở bản đầu tiên có nó. [màn: suc-khoe; dự án: trung-tam]
- Phần Đã làm ở Phòng phát triển hệ thống không còn đếm một việc nhiều lần khi bản sau chép lại ghi chú của bản trước. [màn: phong-lap-trinh; dự án: trung-tam]
- Cấu trúc mã tính cả lần báo chậm vào số lỗi chưa sửa, nên lệch với Sức khỏe hệ thống. Nay ghi riêng.
- Đơn hàng trên điện thoại: nhãn nhà mạng và số điện thoại không còn đè lên Thu COD, tên người dài không làm tràn nhãn lọc. [màn: don; dự án: tat-ca]
- Duyệt hạng mục dịch vụ khi dữ liệu gửi lên sai kiểu thì báo câu dễ hiểu, không báo lỗi máy chủ.
- Màn Cấu trúc mã không còn báo thừa oan các đường API và tệp đang dùng. Phần soi bảo mật đọc thêm bốn tệp trước đây bị bỏ sót.
- Người đã rời dự án vẫn đọc được tin cũ của dự án đó trên chuông.
- Dự án dịch vụ: người vừa làm vừa có quyền duyệt rút tên mình ra lúc đang chờ duyệt rồi tự duyệt. Bài viết ở Lịch nội dung cũng vậy.
- Màn Cuộc họp chỉ hiện với người xem cả dự án, dù người có quyền Cuộc họp mới là người được dùng. [màn: cuoc-hop; dự án: tat-ca]
- Khách landing không còn phải nhập lại bằng tay ở dự án. [màn: khach-web; dự án: trung-tam]
- Mở dữ liệu trống của riêng Vinalift bị thiếu một bảng nên hai phép kiểm hỏng.

**Lỗi phát hiện, chưa sửa**
- Lỗi dữ liệu gặp 17 lần ở An Cung và vài lỗi ở Vinalift, Msmile, Thezela: chưa dựng lại được, cần đọc Sổ lỗi thật.
- Nút gom việc từ Google Doc vẫn phải chờ Google trả lời, có lúc vài giây.
- Rà quyền, chờ chủ dự án quyết: Phòng Media, giảm giá, camp Msmile, nhập hàng vẫn cho người làm tự duyệt.
- Đổi khóa ngay trong dự án thì chưa báo chuông cho các Chủ khác. Đổi ở màn Kết nối và khóa thì có.
- Link và khóa Google Sheet vẫn do người nạp dữ liệu tự nối, chưa nằm trong phần chỉ Chủ đổi.
- Địa chỉ máy chủ còn nằm trong vài lệnh chạy ở máy Windows. Chờ tạo tệp cấu hình ở máy đó rồi mới bỏ được.
- Phòng Media: mở lại kịch bản, bỏ kịch bản, giao video có xử lý mà chưa có nút. Chờ chủ dự án chọn thêm nút hay bỏ.
- Lệnh gửi hãng làm chính POS Cake đổi tiền, ví dụ combo tự áp lại, thì CRM chưa soát lại sau cùng và chưa cảnh báo.

**Nguy cơ còn lại**
- Tự giao sửa lỗi chưa chạy đêm nào trên máy chủ thật. Lời bấm Cho lên bản chưa gắn với đúng một bản mã, và chốt chặn gộp ở phiên cloud chỉ chống quên.
- Đồng bộ POS mới thử với POS Cake giả. Khi bật, thử một đơn thường và một đơn combo thật trước khi cho cả đội dùng.
- POS Cake đổi phí giao hoặc món đúng khoảnh khắc CRM gửi lệnh thì CRM có thể không nhận ra. Vẫn không nên sửa một đơn ở hai nơi cùng lúc.
- Xóa hẳn giảm giá cả đơn ở POS Cake đúng lúc CRM gửi lệnh thì giảm giá có thể bị trả lại.
- Hai bản ghi cùng một việc bằng câu chữ khác nhau thì máy vẫn đếm thành hai mục.
- Bảng việc agent: chưa thử hook trong phiên Claude thật. Agent chạy một lệnh dài quá 30 phút có thể bị ghi là đã xong.
- Lệnh mở lại hàng loạt khách thuê ghi đã mở lại ngay khi trang trả lời, chưa chờ dự án bên trong chạy xong. Có từ trước, chưa sửa.
- Nhắn khách qua Zalo hay điện thoại riêng mà không bấm kết quả gọi thì CRM vẫn coi là chưa ai liên hệ. Lần đầu lên, các đơn giao lỗi đang bỏ quên sẽ được báo gộp trong một tin.
- Sổ yêu cầu mới ghi tên agent ở bốn việc nên cả đội còn ở cấp Lính mới. Cấp tăng dần khi các phiên ghi agent nào làm việc nào.
- Người bị dự án khóa từ trước bản này: máy không biết ai đã khóa, nên mở ở Trung tâm xong vẫn phải mở thêm ở dự án. CRM báo rõ tên dự án.
- Bài marketing bán lẻ tính người viết là người tạo bài. Người khác sửa nhiều rồi duyệt thì máy chưa chặn.
- Tắt phóng trang mới thử trên máy giả lập điện thoại. Cần thử trên iPhone thật: chụm ở một màn, trên bản đồ giao hàng, trên ảnh trong giao việc.
- Báo bản mới dựa vào phần khai của người viết bản. Khai thiếu màn thì người dùng màn đó không được báo.
- Tri thức hỏi AI xếp chủ đề bằng từ khóa nên có thể nhầm vài câu. Mới có 22 việc bị hiểu sai nên chưa kết luận được câu lệnh thường thiếu gì.
- Tên khách trong câu đã hỏi được che theo cách gọi khách, anh, chị. Tên đứng một mình thì máy chưa nhận ra.
- Khóa từng Page và khóa phiên Claude Code chỉ đổi được trong dự án, nên Chủ hệ thống phải là thành viên có vai quản lý của dự án đó.
- Kiểm soát lỗi ban đêm mới thử bằng dữ liệu dựng sẵn, chưa chạy đêm nào trên máy chủ thật. Phần soát là máy đối chiếu số đo, chưa đọc hiểu mã.
- Báo cáo: hơn 600 việc cũ không ghi ai làm nên để riêng một nhóm. Báo cáo của agent còn trống tới khi các phiên bắt đầu ghi.
- Thẻ Điều phối không đo được token và không tự mở phiên của tài khoản khác. Tên việc cập nhật chậm hơn chặng, tối đa khoảng 5 phút.
- Lỗi Chat ở Vinalift sửa theo hai chỗ dựng lại được, chưa đối chiếu với dòng lỗi gốc trong Sổ lỗi.
- Tên máy, tài khoản ở màn khóa do máy gọi tự khai, chỉ để xem.
- Phiếu thông số chỉ nhắc, không chặn chuyển bước. Danh sách mục cần hỏi soạn theo tài liệu dự án, kỹ thuật Vinalift chưa rà.
- Màn Kinh doanh mới thử bằng dữ liệu mẫu, chưa thử với khách thật của Vinalift và chưa mở trên iPhone thật.
