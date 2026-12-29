# 3.93: Thẻ Cấu trúc mã trong Sức khỏe hệ thống

Cần hỏi: không

**Cập nhật**
- Sức khỏe hệ thống có thêm thẻ Cấu trúc mã, chỉ Chủ hệ thống thấy. Sơ đồ nối cho thấy màn hình gọi đường API nào, đường API dùng phần nghiệp vụ nào, phần nào đọc ghi bảng dữ liệu nào, chia theo Lõi CRM, Trung tâm và từng dự án.
- Nên tối ưu: năm tệp nên làm trước và mười phép soi, có từ đâu, vì sao và cách làm. Bấm một nút là soạn sẵn việc vào Duyệt việc.
- Từng tệp: tìm, lọc mọi tệp và bảng dữ liệu, xem ai gọi nó, nó gọi ai, đã sửa mấy lần trên git, hay phải sửa cùng tệp nào.

**Đã sửa lỗi**
- Không có.

**Lỗi phát hiện, chưa sửa**
- Phép soi tìm ra bốn nhóm tệp gọi vòng nhau và 19 chỗ nghiệp vụ gọi ngược ra đường API. Phần mềm vẫn chạy đúng, dọn dần theo thứ tự ở thẻ mới.

**Nguy cơ còn lại**
- Số lần sửa tính lúc chuẩn bị bản, không phải số tới phút này.
- Đường API ghép lúc chạy không lần được hết. Mục Đường API không màn nào gọi cần xem kỹ trước khi bỏ.
