# Luồng nua-dem: chữ để người ghép chép

## Bài học (trung_tam/kinh_nghiem/)
- Bài `chat`, `chat_soan` báo hỏng lúc 00:30 không phải vì nửa đêm. Máy chạy giờ UTC, Pancake trả giờ UTC và phần mềm đổi sang giờ Việt Nam, còn `bay_gio()` lấy giờ máy: câu trả lời bị ghi sớm hơn tin của khách 7 tiếng. Giữa trưa cũng hỏng y như vậy. Đặt `TZ=Asia/Ho_Chi_Minh` thì đạt ở 23:59, 00:05, 00:10, 00:30 và 12:00.
- `chat_soan` không treo: giờ sai nên điều kiện không bao giờ tới, mỗi lần chờ hết 40 tới 60 giây, cộng lại hơn 3 phút. Đúng giờ thì khoảng 45 giây.
- Bài hỏng lúc nửa đêm thì thử đổi múi giờ và đổi giờ riêng từng thứ rồi mới kết luận.

## Đề xuất, chưa làm vì ngoài phạm vi phiếu
- `loi/kiem_tra.py` và `trung_tam/kiem_tra.py` tự đặt `TZ=Asia/Ho_Chi_Minh` và gọi `time.tzset()` ngay đầu tệp (trước khi tính NAY), như `ban-cat/kiem_linux.py`. Khi đó gõ lệnh trần trên máy giờ UTC cũng chạy đúng.
- Máy chủ CRM lúc khởi động tự xem múi giờ, lệch giờ Việt Nam thì báo ở Sức khỏe hệ thống.
