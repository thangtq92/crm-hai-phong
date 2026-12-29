# Git, phát hành, vận hành

## Git
- Mỗi việc một nhánh, nhánh sống ngắn. Không sửa thẳng nhánh chính.
- Mỗi commit một ý, lời ghi nói vì sao. Đẩy lên thường xuyên để không mất.
- Trước khi gộp: lấy nhánh chính mới nhất, chạy lại kiểm trên mã đã ghép. Hai nhánh đều đạt riêng vẫn có thể hỏng khi ghép.
- Xử lý trùng chỗ sửa: hiểu ý của cả hai bên rồi ghép. Đừng chọn bừa một bên.
- Không `push --force` lên nhánh chung, không `reset --hard` khi chưa xem mất gì.
- Không đưa vào kho: khóa, dữ liệu khách, tệp Excel, tệp sinh ra.
- Máy chủ kiểm tự động tốn tiền theo phút: chạy ở máy mình trước, gom sửa rồi đẩy một lần, không kiểm lại đúng một mã hai lần.

## Danh sách trước khi đưa lên
1. Bộ kiểm đạt trên đúng mã sẽ lên.
2. Thử quyền và thử tấn công đạt nếu đụng đăng nhập, quyền, dữ liệu.
3. Đã mở các màn bị ảnh hưởng, cả điện thoại.
4. Bản mới chứa đủ mọi thứ đang chạy, không làm mất phần người khác.
5. Có bản sao lưu mới, đã thử đọc lại.
6. Biết cách quay lại bản trước và mất bao lâu. Dữ liệu không lùi theo mã, nên bản cũ phải đọc được dữ liệu mới.
7. Ghi chú bản đủ bốn phần: cập nhật, đã sửa, lỗi chưa sửa, nguy cơ.
8. Việc cần người có thẩm quyền đồng ý thì đã có lời đồng ý.

## Sau khi lên
- Xem trang chính trả lời, xem sổ lỗi 10 tới 15 phút đầu, đếm vài số quan trọng trước và sau.
- Có lỗi mới ảnh hưởng nhiều người thì quay lại trước, tìm nguyên nhân sau.
- Việc nền, lịch tự chạy đã chạy lại chưa.

## Sự cố
1. Giảm thiệt hại trước: quay lại, tắt tính năng, chuyển sang bản tĩnh.
2. Báo người bị ảnh hưởng: cái gì hỏng, từ lúc nào, dữ liệu có mất không, khi nào báo tiếp.
3. Giữ lại nhật ký trước khi khởi động lại.
4. Viết lại sau sự cố: diễn biến theo giờ, nguyên nhân gốc, vì sao phép kiểm không bắt được, việc sẽ làm để không lặp lại. Không đổ lỗi cho người.

## Vận hành
- Theo dõi từ bên ngoài máy chủ: máy sập thì chính nó không tự báo được.
- Cảnh báo phải có việc để làm. Cảnh báo kêu suốt mà không ai cần làm gì thì bỏ hoặc sửa.
- Sao lưu tự động, giữ nhiều mốc, một bản ở nơi khác. Bản sao chưa thử khôi phục thì coi như chưa có. Kiểm có đủ mọi kho dữ liệu, kể cả kho mới thêm.
- Phiên bản ngôn ngữ ở máy chủ, máy kiểm, máy viết mã phải giống nhau.
- Chương trình quyền cao nhất không đọc tệp từ nơi chương trình khác ghi được, như `/tmp`.
- Chứng chỉ, tên miền, thẻ thanh toán, hạn mức dịch vụ có lịch nhắc trước khi hết.
