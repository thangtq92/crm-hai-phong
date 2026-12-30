"""Đường nhận khách từ landing page: POST /nhan/<mã form>, không cần đăng nhập, may_chu.py gọi. Nghiệp vụ ở khach_web.py, màn quản lý ở api_khach_web.py.
Thân là JSON gửi dạng text/plain, để trình duyệt không phải hỏi trước."""
import json

from . import goi_thue, khach_web as K
from .nen import Loi

DUONG, THAN = '/nhan/', 10_000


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
