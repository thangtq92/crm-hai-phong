"""Đọc lời khách trong tin nhắn và lời sale ghi sau cuộc gọi bằng luật chữ, không gọi AI: khách ngại gì, quan tâm gì, nhắc màu, size nào. Dùng cho màn 360 độ (khach_360.py)."""
import json
import re

from .core import bo_dau

# khóa: (tên hiện trên màn, việc sale nên làm, [cụm chữ khách hay nói]). Xếp theo thứ tự ưu tiên khi hai điều ngại ngang nhau.
# Cụm một tiếng chỉ xét khi câu có dấu: bỏ dấu rồi thì "đắt" lẫn với "đặt"
NGAI = {
    'tin': ('Sợ mua nhầm chỗ', 'Gửi ảnh hàng thật, đánh giá của khách khác, nói rõ cách nhận hàng và đổi trả.', ['lừa đảo', 'bị lừa', 'sợ lừa', 'niềm tin', 'tin được không', 'hàng giả', 'hàng thật không', 'uy tín không']),
    'gia': ('Giá', 'Hỏi mức khách thấy hợp, rồi nói vì sao đáng tiền hoặc mời món ở mức đó. Chỉ báo ưu đãi đang có, không tự giảm giá.',
            ['đắt', 'đắt quá', 'hơi đắt', 'mắc quá', 'giá cao', 'cao quá', 'giảm giá', 'bớt chút', 'bớt không', 'bớt cho', 'rẻ hơn', 'chưa có tiền', 'hết tiền', 'chờ lương', 'đợi lương', 'có lương']),
    'phi': ('Phí giao hàng', 'Nói rõ phí giao và mức được miễn phí nếu cửa hàng có. Gợi ý lấy thêm món cho đủ một lần giao.', ['phí ship', 'phí giao', 'tiền ship', 'mất ship', 'miễn ship', 'free ship', 'ship đắt']),
    'vua': ('Sợ không vừa', 'Hỏi lại số đo rồi tư vấn đúng size, nhắc cách đổi size của cửa hàng.', ['không vừa', 'ko vừa', 'sợ chật', 'sợ rộng', 'mặc chật', 'mặc rộng', 'chật quá', 'rộng quá', 'bị chật', 'bị rộng', 'hơi chật', 'hơi rộng', 'sợ ngắn', 'sợ dài', 'sai size']),
    'mau': ('Chưa ưng mẫu, màu', 'Gửi hai, ba mẫu khác gần với món khách từng mua hoặc hỏi, kèm ảnh thật.', ['không thích màu', 'không thích mẫu', 'không ưng', 'chưa ưng', 'không đẹp', 'xấu quá', 'không giống ảnh', 'khác ảnh', 'giống hình không', 'hết màu']),
    'chat': ('Chất lượng', 'Gửi ảnh cận chất liệu, nói đúng thành phần, nhắc cách kiểm hàng khi nhận.', ['mỏng quá', 'sợ mỏng', 'nóng quá', 'có nóng không', 'phai màu', 'ra màu', 'xù lông', 'chất xấu', 'hỏi chất', 'nhanh hỏng', 'có bền không']),
    'doi': ('Đổi trả, kiểm hàng', 'Nói rõ cách kiểm hàng khi nhận và chính sách đổi trả đang áp dụng.', ['đổi trả', 'trả hàng', 'được đổi', 'đổi được không', 'kiểm hàng', 'xem hàng trước', 'thử trước']),
    'nha': ('Hỏi người nhà', 'Gửi ảnh và giá gọn trong một tin để khách chuyển cho người nhà, hẹn lúc hỏi lại.', ['hỏi chồng', 'hỏi vợ', 'hỏi mẹ', 'người nhà', 'chồng không', 'bàn với']),
    'du': ('Đã có đủ dùng', 'Không ép mua. Hỏi khi nào cần thêm rồi đặt lịch đúng lúc đó.', ['nhiều đồ', 'có nhiều rồi', 'vẫn còn nhiều', 'mua rồi', 'mua chỗ khác', 'đặt chỗ khác', 'dùng chưa hết']),
    'nghi': ('Chưa quyết mua', 'Hỏi khách còn vướng điều gì, hẹn một ngày cụ thể để nhắn lại.', ['suy nghĩ', 'nghĩ thêm', 'tham khảo', 'để xem', 'để sau', 'khi khác', 'lúc khác', 'chưa cần', 'chưa mua', 'không mua', 'ko mua']),
}
QUAN_TAM = {
    'gia': ('Giá', ['giá', 'bao nhiêu', 'bao tiền', 'mấy tiền', 'xin giá', 'báo giá', 'nhiêu tiền']),
    'size': ('Size, số đo', ['size', 'mặc vừa', 'cân nặng', 'chiều cao', 'số đo']),
    'chat': ('Chất liệu', ['chất gì', 'chất liệu', 'chất vải', 'vải gì', 'thành phần', 'co giãn']),
    'mau': ('Màu, mẫu', ['màu gì', 'màu nào', 'còn màu', 'mẫu nào', 'mẫu mới', 'xem mẫu', 'ảnh thật', 'mấy màu']),
    'giao': ('Giao hàng', ['ship', 'giao hàng', 'mấy ngày', 'bao giờ nhận', 'khi nào nhận', 'bao lâu']),
    'uu_dai': ('Ưu đãi', ['khuyến mãi', 'ưu đãi', 'giảm giá', 'quà tặng', 'mã giảm', 'combo']),
}
_SDT = re.compile(r'(?<!\d)(?:\+?84|0)(?:[\s.\-]?\d){8,9}(?!\d)')
_CAN, _CAO = re.compile(r'(?<!\d)([3-9]\d|1[0-4]\d) ?(?:kg|ki|ký|kí|cân)(?!\w)'), re.compile(r'(?<!\d)1 ?m ?([4-9]\d?)(?!\d)')
MAU_RO = {'đỏ', 'đen', 'trắng', 'xanh', 'tím', 'nâu', 'xám'}  # một tiếng nhưng có dấu thì không lẫn với lời nói thường
_PHU_DINH = re.compile(r'(?:không|ko|chẳng|đừng|ghét|chưa|hết)(?:\s+\w+){0,2}\s*$')
_TRUOC_MAU = re.compile(r'(?:màu|mầu|mau)\s+(?:\w+\s+(?:và|hay|hoặc|với)\s+)?$')


def _khuon(cum):
    """Hai khuôn tìm cho một nhóm cụm chữ: cho câu có dấu, và cho câu gõ không dấu."""
    k = lambda ds: re.compile(r'(?<!\w)(?:' + '|'.join(map(re.escape, sorted(ds, key=len, reverse=True))) + r')(?!\w)')
    return k(cum), k([bo_dau(c) for c in cum if ' ' in c or c.isascii()])


_NGAI, _QT = {k: _khuon(v[2]) for k, v in NGAI.items()}, {k: _khuon(v[1]) for k, v in QUAN_TAM.items()}


def _tim(khuon, chu):
    t = ' '.join(chu.lower().split())
    return [k for k, (dau, khong) in khuon.items() if (khong if t.isascii() else dau).search(t)]


def ngai(chu):
    """Các khóa NGAI có trong câu."""
    ds = _tim(_NGAI, chu)
    return [k for k in ds if k != 'nghi'] or ds  # đã nói rõ vì sao thì không tính thêm là chưa quyết


def quan_tam(chu):
    return _tim(_QT, chu)


def che_so(chu, dai=160):
    """Trích câu làm căn cứ: gọn một dòng, bỏ số điện thoại."""
    t = _SDT.sub('[số điện thoại]', ' '.join((chu or '').split()))
    return t if len(t) <= dai else t[:dai - 1].rstrip() + '…'


def so_do(chu):
    """'52kg, 1m58' trong câu khách nói, '' nếu không có."""
    t = ' '.join(chu.lower().split())
    can, cao = _CAN.search(t), _CAO.search(t)
    return ', '.join(x for x in (f'{can[1]}kg' if can else '', f'1m{cao[1]}' if cao else '') if x)


def bien_the(db):
    """Màu và size có thật trong danh mục đang bán: ({màu viết thường: màu}, {size viết thường: size})."""
    mau, size = {}, {}
    for m, s in db.execute('SELECT DISTINCT mau_sac,size FROM san_pham WHERE dang_ban=1'):
        for ds, kho in ((m, mau), (s, size)):
            for v in json.loads(ds or '[]'):
                kho.setdefault(str(v).lower().strip(), str(v))
    return mau, size


def tim_mau(chu, mau):
    """Màu khách nhắc. Tên màu một tiếng hay trùng lời nói (be, cam, hồng) nên phải đứng sau chữ "màu"; tên từ hai tiếng và các màu trong MAU_RO thì nhận luôn. Bỏ câu "không thích màu đỏ"."""
    t, kq = ' '.join(chu.lower().split()), []
    for k, ten in mau.items():
        for m in re.finditer(r'(?<!\w)' + re.escape(bo_dau(k) if t.isascii() else k) + r'(?!\w)', t):
            truoc = t[:m.start()]
            co_mau = _TRUOC_MAU.search(truoc)
            if (co_mau or ' ' in k or k in MAU_RO and not t.isascii()) and not _PHU_DINH.search(truoc[:co_mau.start()] if co_mau else truoc):
                kq.append(ten)
                break
    return [m for m in kq if not any(m != n and m.lower() in n.lower().split() for n in kq)]  # "xanh than" thì thôi tính "xanh"


def tim_size(chu, size):
    t = ' '.join(chu.lower().split())
    return list(dict.fromkeys(size[m[1]] for m in re.finditer(r'(?<!\w)(?:size|sz|cỡ) ?(\w+)', t) if m[1] in size))
