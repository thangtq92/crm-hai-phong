# Giao diện

## Bố cục
- Mỗi màn trả lời một câu hỏi chính, thấy trong 2 giây, không phải cuộn.
- Ba lớp: số hoặc việc chính; danh sách hoặc biểu đồ; chi tiết hiếm dùng cất vào hồ sơ, tab, "Xem thêm".
- Mỗi vùng một nút chính. Thao tác hiếm vào menu. Một dòng danh sách tối đa 2 nút.
- Khoảng cách theo nhịp 4, 8, 12, 16, 24. Số căn phải, chữ căn trái. Không thẻ lồng thẻ.
- Màu có nghĩa: đỏ chỉ cho quá hạn và nguy hiểm, xanh lá cho tốt, một màu cho thao tác chính. Không chỉ dựa vào màu, luôn kèm chữ hoặc hình.
- Chữ đời thường, ngắn, nói theo việc của người dùng. "Lưu kết quả", không phải "Submit".

## Đủ trạng thái
Mỗi khối có: đang tải, trống (nói làm gì tiếp), lỗi (nói vì sao, có nút Thử lại), không có quyền, đang lưu (khóa nút), lưu xong. Thiếu số liệu thì ghi "chưa có số", không ghi 0.

## Bảng
- Lọc đặt trên cùng, nằm trên đường dẫn để gửi link và quay lại được. Phân trang trên đầu bảng.
- Tiêu đề đứng yên khi cuộn. Cột dài thì cắt có dấu ba chấm và xem đủ được khi rê chuột.
- Điện thoại: bảng thành thẻ, mỗi thẻ 3 tới 5 mẩu tin quan trọng.

## Điện thoại
- Vùng chạm từ 44 điểm. Ô nhập chữ 16 điểm trở lên, nhỏ hơn thì iPhone tự phóng to.
- Không tràn ngang. Việc hay làm nằm trong tầm ngón cái. Số điện thoại bấm gọi được.
- Dùng `dvh` thay `vh`, chừa `safe-area-inset`. Rê chuột không tồn tại trên điện thoại, mọi thông tin khi rê phải có cách chạm.

## Biểu đồ
- So sánh nhóm dùng cột ngang, theo thời gian dùng đường. Tránh bánh tròn và hai trục.
- Tối đa 5 màu, còn lại gộp "Khác". Có tên, đơn vị, kỳ so sánh. Trục cột bắt đầu từ 0.
- Số trên biểu đồ cùng điều kiện lọc và cùng quyền với danh sách bên dưới.

## Mượt
- Chuyển động dưới 0,3 giây, chỉ dùng `transform` và `opacity`, tôn trọng cài đặt giảm chuyển động.
- Không nhảy bố cục khi ảnh, số về sau: giữ chỗ trước.

## Tiếp cận
- Dùng được bằng bàn phím, thấy ô đang chọn, Esc đóng hộp thoại. Tương phản chữ từ 4,5. Nút chỉ có hình thì có nhãn chữ cho máy đọc.
- Dùng thẻ đúng nghĩa: `button`, `a`, `label`, `table`.

## Lỗi JavaScript hay gặp
- Bấm hai lần gửi hai lần: khóa nút trong lúc chờ.
- Câu trả lời cũ về sau câu mới rồi ghi đè: bỏ kết quả không còn đúng lượt.
- Gắn sự kiện lặp mỗi lần vẽ lại: gắn một lần ở khung ngoài.
- Hẹn giờ, theo dõi không dọn khi rời màn.
- Trang mở từ trước khi lên bản mới, nạp phần mã của bản mới: so mã bản, lệch thì tự mở lại trang.
