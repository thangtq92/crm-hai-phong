"""Đường gọi của Khách từ landing. Nghiệp vụ ở khach_web.py.
POST /nhan/<mã form>            trang ngoài gửi khách vào, không cần đăng nhập, may_chu.py gọi nhan() ở đây. Thân là JSON gửi dạng text/plain, để trình duyệt không phải hỏi trước.
/tt/api/khach-web, .../form     xem, xử lý khách; khai nơi nhận (chỉ Chủ hệ thống)."""
import json

from . import goi_thue, khach_web as K
from .nen import Loi, route

DUONG, THAN = '/nhan/', 10_000
khoi_tao = K.khoi_tao


def nhan(h, method, d, n):
    """h: lượt gọi của may_chu. Trang lạ, mã sai, form tạm dừng: cùng một câu 403 và không có dòng cho phép đọc trả lời."""
    goc = h.headers.get('Origin') or ''
    f = None if goi_thue.LA_KHACH or method != 'POST' or n > THAN else K.tim_form(d[len(DUONG):], goc)
    than = h.doc_het(n) if n <= THAN else b''
    if not f:
        return h.loi(403, 'Trang này chưa được phép gửi')
    cho = [('Access-Control-Allow-Origin', goc), ('Vary', 'Origin')]
    ma, kq = 200, {'ok': True}
    try:
        b = json.loads(than.decode())
        if not isinstance(b, dict) or b'\\ud' in than.lower():
            raise ValueError
        K.nhan(f, b, h.ip())
    except (ValueError, RecursionError):
        ma, kq = 400, {'loi': 'Dữ liệu gửi lên chưa đúng'}
    except Loi as e:
        ma, kq = e.code, {'loi': e.msg}
    h.tra(ma, json.dumps(kq, ensure_ascii=False).encode(), extra=cho)


@route('GET', '/tt/api/khach-web')
def ds(x):
    """Chủ hệ thống, hoặc người được chọn ở ít nhất một nơi nhận; người khác 403. Xem khach_web.ds."""
    return K.ds(x)


@route('POST', '/tt/api/khach-web')
def luu(x):
    return K.luu(x)


@route('POST', '/tt/api/khach-web/xoa', vai=('chu',))
def xoa(x):
    return K.xoa(x)


@route('GET', '/tt/api/khach-web/form', vai=('chu',))
def cac_form(x):
    return K.cac_form(x)


@route('POST', '/tt/api/khach-web/form', vai=('chu',))
def luu_form(x):
    return K.luu_form(x)
