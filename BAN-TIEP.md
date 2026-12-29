# 5.2: Màn Phòng Lập Trình 5D cho đội 9 agent, Claude trên cloud đọc được việc đã duyệt và Sổ lỗi

Cần hỏi: có, bản này cho máy ở nước ngoài qua cửa CRM ở ba đường chỉ đọc khi có đúng khóa, chủ dự án đã chọn "Chỉ mở lối đọc" ngày 29/12/2026

**Cập nhật**
- Màn mới Phòng Lập Trình trong nhóm Hệ thống, chỉ người giao việc cho Claude thấy. Phòng 3D chia theo năm bước và hai cổng duyệt, 9 agent ngồi đúng phòng của mình, bấm vào từng người để xem nhận gì, trả gì, thế nào là xong.
- Xem được số thật lúc này, hoặc xem mô phỏng một việc mẫu đi hết năm bước. Bên dưới có chỗ đang kẹt và cách gỡ, số 7 ngày qua, bảng việc của từng agent.
- Phiên Claude trên cloud có Khóa đọc yêu cầu thì đọc được việc đã duyệt, có Khóa xem từ xa thì đọc được Sổ lỗi và số đo máy chủ, kể cả khi CRM đang chặn máy quét và truy cập từ nước ngoài.
- Kho mã có thêm đội 9 agent phát triển phần mềm và lệnh giao việc cho cả đội.
- Câu yêu cầu gửi cho Claude trên cloud được che số điện thoại, email, mật khẩu. Khóa được dùng từ ngoài Việt Nam thì nhật ký ghi lại, mỗi nơi mỗi ngày một dòng.

**Đã sửa lỗi**
- Khóa đọc yêu cầu tạo rồi mà Claude trên cloud vẫn bị cửa CRM từ chối.

**Lỗi phát hiện, chưa sửa**
- Phòng Lập Trình chỉ hiện agent đang làm thật khi Claude báo tiến độ về. Đường báo này cửa CRM vẫn chặn với Claude trên cloud, vì chủ dự án mới duyệt lối chỉ đọc. Chưa báo thì màn mở mô phỏng và ghi rõ là việc mẫu; hai cổng duyệt và Golive vẫn là số thật.
- Cổng Claude Code của Trợ lý chuyên môn nhiều khả năng cũng bị cửa CRM từ chối khi gọi từ cloud. Cổng này gửi kết quả vào CRM nên chưa mở, chờ chủ dự án quyết.

**Nguy cơ còn lại**
- Ai lấy được khóa thì đọc được việc đã duyệt kèm ảnh, hoặc Sổ lỗi kèm số đo máy chủ, từ bất cứ đâu, nhưng không sửa được gì. Nghi lộ thì bấm Đổi khóa hoặc Bỏ khóa, khóa cũ hỏng ngay.
- Chữ và số trong ảnh không che được, nên xem ảnh trước khi duyệt việc.
- Địa chỉ bị chặn tay thì có khóa cũng không vào được.
