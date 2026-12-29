# 3.93: Thẻ Cấu trúc mã theo từng dự án, có hình 5D và góc nhìn cho từng vai

Cần hỏi: không

**Cập nhật**
- Sức khỏe hệ thống có thêm thẻ Cấu trúc mã, chỉ Chủ hệ thống thấy. Chọn dự án là thấy từng chức năng chạy qua màn hình, đường API, nghiệp vụ, bảng dữ liệu nào, kèm lượt dùng, tốc độ và lỗi thật trong 7 ngày.
- Không gian 5D với ba phân cảnh: Thành phố mã, Dải ngân hà, Bốn tầng dữ liệu. Màu là tình trạng, hạt sáng là lượt gọi thật.
- Nên tối ưu chia theo vai Dev, Leader, BA, QA và Tester, QC: mã thừa, mã chép, chỗ hỏi dữ liệu trong vòng lặp, đường API chưa có phép kiểm, chức năng cần thử lại, bảng nhiều nơi cùng ghi. Bấm một nút là soạn sẵn việc vào Duyệt việc.
- Nối giữa các mảng: mảng nào dựa vào mảng nào, chỗ nào ghi thẳng dữ liệu của mảng khác.

**Đã sửa lỗi**
- Không có.

**Lỗi phát hiện, chưa sửa**
- Phép soi tìm ra 10 hàm không nơi nào gọi, bốn nhóm tệp gọi vòng nhau, 19 chỗ nghiệp vụ gọi ngược ra đường API và chừng 100 đường API chưa có phép kiểm nào gọi tới. Phần mềm vẫn chạy đúng, dọn dần theo thứ tự ở thẻ mới.

**Nguy cơ còn lại**
- Số lần sửa và danh sách cần thử lại tính lúc chuẩn bị bản, không phải số tới phút này.
- Đường API ghép lúc chạy không lần được hết. Mục Đường API không màn nào gọi cần xem kỹ trước khi bỏ.
- Hình 5D cần trình duyệt có phần vẽ ba chiều. Máy không có thì hiện câu báo, các cách xem khác vẫn dùng được.
