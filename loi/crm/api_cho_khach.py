"""API hộp Khách chưa ai trả lời ở màn Tin nhắn: khách chưa ai phụ trách kèm người nên giao, và nút Giao. Chỉ người có quyền chia khách."""
from . import cho_khach
from .bao_tin import Nguoi
from .core import Loi, chuoi, doc_int, route


def _duoc(x):
    if not x.co('khach_giao'):
        raise Loi('Bạn chưa có quyền chia khách', 403)


@route('GET', '/api/chat/cho', quyen='tin-nhan')
def cho(x):
    """?ca= mã người đang trong ca, cách nhau dấu phẩy, màn lấy từ Trung tâm. Chỉ để gợi ý, không quyết định quyền của ai."""
    _duoc(x)
    ca = {int(i) for i in str(x.q.get('ca') or '').split(',')[:200] if i.isdecimal() and len(i) < 10}
    return cho_khach.chua_ai(x.db, Nguoi(x.db), ca, doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6))


@route('POST', '/api/chat/giao', quyen='tin-nhan')
def giao(x):
    _duoc(x)
    return cho_khach.giao(x.db, Nguoi(x.db), x.user['id'], chuoi(x.body.get('id'), 120), x.body.get('uid'))
