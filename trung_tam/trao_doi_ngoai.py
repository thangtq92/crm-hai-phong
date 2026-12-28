"""Chat nội bộ: phần nền cho phòng có người ngoài công ty (đối tác, khách dùng phần mềm). CHƯA MỞ: chưa đường nào đặt tc_phong.ngoai khác 0.

Người ngoài sẽ vào bằng cổng riêng với bảng tài khoản riêng, không có dòng nào ở tai_khoan hay tc_tv, nên mọi đường /tt/api/tc/* hiện nay không với tới họ.
Ở đây chỉ giữ hai luật phải có sẵn trước khi mở: phòng nào là phòng có người ngoài, và tin nội bộ không sang đó khi người gửi chưa đồng ý rõ."""
from .nen import Loi

NOI_BO, DOI_TAC, HO_TRO = 0, 1, 2  # giá trị của tc_phong.ngoai


def chuyen_ra(p, noi, dong_y):
    """Chuyển tiếp từ phòng nội bộ p sang các phòng noi: có phòng mang người ngoài thì phải được người gửi đồng ý rõ (409 để giao diện hỏi lại)."""
    ra = [i['ten'] for i in noi if i['ngoai'] != NOI_BO]
    if ra and p['ngoai'] == NOI_BO and not dong_y:
        raise Loi(f"{', '.join(ra[:3])} có người ngoài công ty. Tin này đang ở cuộc trò chuyện nội bộ, kiểm lại nội dung rồi xác nhận chuyển", 409)
