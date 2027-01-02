"""Việc đúng hạn: tính theo lúc người làm nộp, không bắt họ chịu thời gian chờ duyệt. Mọi màn đếm việc đúng hạn dùng chung hai đoạn SQL này, bảng giao_viec đặt tên là v.
Việc bị trả lại rồi nộp lại thì lấy lần nộp cuối. Việc không có bước nộp (đóng thẳng, dữ liệu cũ) thì lấy lúc xong."""
NOP = "COALESCE((SELECT MAX(luc) FROM giao_viec_buoc b WHERE b.viec_id=v.id AND b.viec IN('gui','xong')),v.xong_luc)"
DUNG = f'(v.tt>=2 AND substr({NOP},1,10)<=v.han)'  # đã nộp, kể cả đang chờ duyệt, và nộp không muộn hơn ngày hạn
# Điểm nhân sự: việc dự án Dịch vụ tính theo hạn gốc từ tháng này, lùi hạn không làm việc trễ thành đúng hạn (chủ dự án duyệt 02/01/2027). Tháng trước giữ cách cũ.
# Việc có hạn gốc trước tháng này thì vẫn theo hạn đang ghi: lúc đó luật cũ còn hiệu lực, và để việc không rơi ra ngoài cả hai tháng. Việc không gắn dự án thì han_goc luôn trống
GOC_TU = '2027-01'
HAN_GOC = f"CASE WHEN v.han_goc>='{GOC_TU}-01' THEN v.han_goc ELSE v.han END"


def han_diem(t):
    """(SQL hạn dùng để chấm, SQL đúng hạn) của tháng t."""
    return (HAN_GOC, f'(v.tt>=2 AND substr({NOP},1,10)<={HAN_GOC})') if t >= GOC_TU else ('v.han', DUNG)
