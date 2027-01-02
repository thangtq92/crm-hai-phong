"""Việc đúng hạn: tính theo lúc người làm nộp, không bắt họ chịu thời gian chờ duyệt. Mọi màn đếm việc đúng hạn dùng chung hai đoạn SQL này, bảng giao_viec đặt tên là v.
Việc bị trả lại rồi nộp lại thì lấy lần nộp cuối. Việc không có bước nộp (đóng thẳng, dữ liệu cũ) thì lấy lúc xong."""
NOP = "COALESCE((SELECT MAX(luc) FROM giao_viec_buoc b WHERE b.viec_id=v.id AND b.viec IN('gui','xong')),v.xong_luc)"
DUNG = f'(v.tt>=2 AND substr({NOP},1,10)<=v.han)'  # đã nộp, kể cả đang chờ duyệt, và nộp không muộn hơn ngày hạn
