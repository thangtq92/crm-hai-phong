"""Việc đúng hạn: tính theo lúc người làm nộp, không bắt họ chịu thời gian chờ duyệt. Mọi màn đếm việc đúng hạn dùng chung ba đoạn SQL này, bảng giao_viec đặt tên là v.
Việc bị trả lại rồi nộp lại thì lấy lần nộp cuối. Việc không có bước nộp (đóng thẳng, dữ liệu cũ) thì lấy lúc xong.
Việc đang chờ duyệt mà không có bước nộp (hạng mục đã gửi duyệt ở dự án trước khi có phiếu) thì không biết nộp lúc nào: Chưa có số, không đúng cũng không trễ, nơi tính tỷ lệ lọc bằng CO_SO."""
NOP = "NULLIF(COALESCE((SELECT MAX(luc) FROM giao_viec_buoc b WHERE b.viec_id=v.id AND b.viec IN('gui','xong')),v.xong_luc),'')"
DUNG = f'(v.tt>=2 AND substr({NOP},1,10)<=v.han)'  # đã nộp, kể cả đang chờ duyệt, và nộp không muộn hơn ngày hạn
CO_SO = f'(v.tt<2 OR {NOP} IS NOT NULL)'  # chưa nộp, hoặc đã nộp và biết lúc nộp
