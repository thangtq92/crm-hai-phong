# 3.96: Đợt 1 của kế hoạch tái cấu trúc, thêm phép kiểm cho mọi đường gọi còn thiếu

Cần hỏi: không

**Cập nhật**
- Thêm 10 bộ kiểm cho các đường gọi dữ liệu trước đây chưa có hoặc mới kiểm sơ: dịch vụ, nguồn và POS, media, báo cáo, bán hàng, phần riêng Msmile, Trung tâm, và lỗi cũ ở các tệp hay phải sửa.
- Từ đây sửa hỏng các đường này thì máy báo trước khi lên trang chính. Phần đang chạy không đổi.

**Đã sửa lỗi**
- Không có.

**Lỗi phát hiện, chưa sửa**
- Tệp vận đơn Msmile bị hỏng, hoặc có ô tiền quá lớn, thì báo Phần mềm gặp lỗi thay vì chỉ ra chỗ sai.
- Báo cáo Chăm khách có thể hiện món của đơn đã hủy.
- Đổi mã khớp hàng POS báo chỉ áp dụng cho đơn sau, nhưng đơn còn chờ vẫn đổi theo.
- Xóa kênh không tồn tại vẫn báo xong, xóa kênh thật không ghi nhật ký.
- Thêm skill từ mẫu trùng tên không dấu thì báo thêm 0 mà không nói vì sao.

**Nguy cơ còn lại**
- Lỗi bố cục và hiển thị vẫn phải nhìn bằng trình duyệt, chưa có phép kiểm tự động.
