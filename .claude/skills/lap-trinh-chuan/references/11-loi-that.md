# Bài học từ lỗi thật

Rút từ hơn 150 lỗi đã sửa khi làm một CRM chạy thật. Đọc trước khi báo xong việc lớn.

| Chuyện đã xảy ra | Nguyên nhân | Từ đó làm gì |
|---|---|---|
| Cả trang báo lỗi gần nửa giờ vào sáng sớm | Mở kết nối dữ liệu mà không đóng. Máy kiểm và máy chủ khác bản ngôn ngữ nên bài kiểm vẫn đạt | Dùng xong đóng ngay, có bài kiểm bền đếm số tệp mở, dùng cùng phiên bản |
| Sửa một màn, hỏng bản đồ ở cả ba dự án | Đụng phần dùng chung mà chỉ thử một màn | Mở thử mọi màn ở từng dự án trước khi lên |
| Lên bản mới thì người đang mở trang gặp lỗi | Trang cũ nạp phần mã của bản mới | So mã bản, lệch thì tự mở lại trang |
| Đơn đã xóa ở POS vẫn tính doanh thu | Chỉ lấy đơn mới, không hỏi đơn đã xóa | Lấy cả bản ghi xóa, có lượt quét đủ |
| Lệnh sửa đơn làm phí giao về 0 | Bên kia ghi đè cả bản ghi | Gửi kèm mọi giá trị đang có |
| Mã vận đơn sai ở hơn nghìn đơn | Lấy nhầm trường tên gần giống | Đối chiếu vài bản ghi thật với màn của bên kia trước khi nạp hàng loạt |
| Nhân bản quảng cáo bị từ chối liên tiếp | Chỉ thử với máy giả | Hỏi quyền thật trước, nói rõ thiếu quyền ở đâu, có đường dự phòng |
| Mất mạng giữa lúc tạo, ra hai bản | Gửi lại mà không hỏi đã tạo chưa | Mã chống trùng, hỏi lại trước khi gửi lại |
| Lệnh lưu gửi lại khi mất mạng ghi hai lần | Lệnh ghi không chống trùng | Mỗi lệnh ghi có mã yêu cầu |
| Báo cáo lệch với Sheet | Thiếu số hôm nay, chọn sai nguồn gốc | Đối chiếu từng ngày trước khi công bố |
| Báo sai số đơn bị ảnh hưởng cho chủ dự án | Ước lượng thay vì đếm | Đếm trên dữ liệu thật rồi mới nói |
| Dự án mới không bao giờ có khách tới kỳ mua lại | Viết cứng một mốc ngày | Mốc nằm trong cài đặt từng dự án |
| Tên nhóm của dự án khác hiện trong chuông | Chỉ chặn ở màn, quên thông báo | Kiểm mọi đường ra: màn, chuông, tìm kiếm, xuất tệp |
| Vai chỉ xem vẫn ra lệnh được | Chỉ ẩn nút | Chặn ở máy chủ, thử tấn công trước khi lên |
| Ảnh vài KB làm treo máy người nhận | Bung ra hàng trăm triệu điểm | Kiểm cỡ điểm ảnh, không chỉ dung lượng |
| Sao lưu mỗi đêm bỏ sót kho nhân sự | Thêm kho mới mà quên thêm vào sao lưu | Phép kiểm so danh sách kho với danh sách sao lưu |
| Khởi động lại mất thêm 24 giây | Đọc lại bản sao cũ vì tưởng dữ liệu trống | Đo giờ khởi động ở mọi dự án |
| Bị từ chối quyền vẫn hỏi máy chủ liên tục | Gọi lại không phân loại lỗi | Bị từ chối thì thôi hỏi |
| Bốn phép kiểm hỏng trên máy mới | Máy để giờ quốc tế | Bộ kiểm tự đặt múi giờ |
| Phép kiểm lúc đạt lúc hỏng, mỗi lần một chỗ | Máy chủ thử chưa kịp lên, lỗi bị giấu | Chờ có hạn, in lý do máy chủ không lên |
| Bản đã đạt hết mà không tự lên | Ghi chú thiếu mục mà máy chủ đòi | Phép kiểm ghi chú theo đúng luật của máy chủ |
| Hết phút kiểm tự động giữa lúc cần lên | Đẩy nhiều lần, mỗi bản kiểm hai lượt | Kiểm ở máy mình trước, gom lại, đặt nhắc hạn mức |
| Người dùng phải nhắc mới phát hiện chưa kiểm kỹ | Báo xong quá sớm | Kiểm xong mới báo, nêu rõ phần chưa thử |
| iPhone thật vẫn lỗi dù giả lập đạt | Chiều cao màn và cách cuộn khác nhau | Thử máy thật hoặc nói rõ là chưa |
| Đổi chữ một chỗ, chỗ khác còn chữ cũ | Chữ khai ở nhiều nơi | Tìm khắp mã, hướng dẫn, tệp xuất; đưa về một nguồn |
| Đường dẫn dính liền làm phần mềm đứng | Biểu thức tìm chữ chạy quá lâu | Đo thời gian với chuỗi xấu, đặt trần độ dài |

## Năm câu tự hỏi trước khi báo xong
1. Tôi đã thấy nó chạy, hay chỉ nghĩ là chạy?
2. Phần chung tôi sửa còn ai dùng?
3. Bấm hai lần, mất mạng, hết quyền giữa chừng thì sao?
4. Số này khớp với nguồn nào độc lập?
5. Nếu hỏng lúc nửa đêm, quay lại bằng cách nào?
