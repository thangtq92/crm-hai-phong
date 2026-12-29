# Tốc độ và chịu tải

## Đo trước
- Đo ở cỡ dữ liệu của một, hai năm tới, không phải dữ liệu thử 20 dòng.
- Tách thời gian: máy chủ tính, câu truy vấn, đường truyền, trình duyệt vẽ. Sửa đúng phần lớn nhất.
- Xem mức chậm của 5% lượt tệ nhất (p95), không chỉ trung bình.
- Đo trước và sau trên cùng dữ liệu, cùng máy, nhiều lượt. Máy đang chạy việc nặng khác thì số không dùng được.

## Thứ tự sửa, lợi nhiều nhất trước
1. Bỏ việc thừa: màn gọi lặp cùng một API, tải cột không dùng, tính số không ai xem.
2. Bỏ truy vấn trong vòng lặp: lấy một lần theo lô hoặc `JOIN`. 100 dòng thành 101 câu truy vấn là lỗi hay gặp nhất.
3. Chỉ mục cho cột lọc, sắp xếp, nối bảng. Xem kế hoạch truy vấn (`EXPLAIN QUERY PLAN`) để chắc nó được dùng. Bọc cột trong hàm là mất chỉ mục.
4. Phân trang ở máy chủ.
5. Tính sẵn số tổng theo ngày cho báo cáo dài.
6. Bộ nhớ đệm, có cách xóa đúng lúc khi dữ liệu đổi.
7. Việc lâu (gọi mạng, AI, tệp lớn) cho chạy nền, trả lời ngay, có trạng thái theo dõi.
8. Nâng máy là bước cuối.

## Giao diện nhanh
- Phần trên cùng hiện trước, phần dưới tải sau. Màn ít dùng thì tải mã khi mở.
- Tệp tĩnh có mã phiên bản trong tên, để trình duyệt giữ lâu. Đổi bản thì đổi tên.
- Ảnh thu nhỏ đúng cỡ hiển thị, tải khi cuộn tới.
- Giữ màn cũ tới khi màn mới xong, không để trắng.
- Danh sách dài thì phân trang, không vẽ hàng nghìn dòng.

## Chịu tải và bền
- Mọi thứ có trần: số lượt mỗi phút, cỡ gói gửi lên, số việc nền, số kết nối, thời gian chờ.
- Mở gì thì đóng nấy, kể cả khi lỗi: kết nối, tệp, tiến trình con. Kết nối dữ liệu không đóng từng làm sập cả trang sau vài giờ, dù mọi bài kiểm ngắn đều đạt. Cần bài kiểm bền, đếm số tệp đang mở.
- Gọi lại khi lỗi phải giãn dần và có số lần tối đa. Bị từ chối quyền thì thôi hỏi, không hỏi mãi.
- Một phần phụ hỏng (thông báo, đếm số) không được kéo phần chính hỏng theo.
- Việc khởi động lại phải nhanh. Đừng làm việc nặng trước khi máy chủ trả lời được.
