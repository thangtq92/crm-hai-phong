# 3.95: Kế hoạch tái cấu trúc tổng thể, và nút giao Claude sửa chỗ đang hỏng

Cần hỏi: không

**Cập nhật**
- Cấu trúc mã có thêm thẻ Kế hoạch tổng thể: gom mọi chỗ nên sửa của cả hệ thống thành 6 đợt nối nhau. Mỗi đợt có mục tiêu, lý do đứng ở vị trí đó, chức năng chịu ảnh hưởng, cụm tệp phải sửa trọn cùng nhau, điều kiện xong.
- Duyệt cả kế hoạch một lần, các đợt vào Sổ yêu cầu đúng thứ tự. Không giao tái cấu trúc lẻ từng tệp. Nên tối ưu, Từng tệp chỉ rõ chỗ đó thuộc đợt nào.
- Chức năng đang lỗi hoặc đang chậm thì có nút Giao Claude sửa ngay, kèm hướng xử lý, rủi ro, sửa xong thử lại gì.
- Các con số đầu thẻ Nên tối ưu bấm được, nhảy tới đúng mục.

**Đã sửa lỗi**
- Cột Nên xem ở Từng tệp tính cả chức năng chỉ cần thử lại, nay chỉ tính chỗ cần sửa.

**Lỗi phát hiện, chưa sửa**
- Không có.

**Nguy cơ còn lại**
- Bản này chỉ đưa ra kế hoạch, chưa tái cấu trúc phần nào.
- Kế hoạch tính từ mối nối trong mã, Claude vẫn phải đọc mã và trình cách chia bản trước mỗi đợt.
- Chưa tạo khóa đọc yêu cầu thì phải chép lệnh dán vào phiên Claude.
