"""API màn 360 độ của một khách. Phần gom và phần gợi ý ở khach_360.py, khach_360_goi_y.py."""
from . import khach_360, rules
from .core import doc_int, route
from .quyen import MAN_KHACH


@route('GET', '/api/khach/360', quyen=MAN_KHACH)
def xem(x):
    """Sale chỉ xem được khách của mình; hội thoại theo đúng phạm vi của màn Tin nhắn khách."""
    return khach_360.xem(x, rules.lay_khach(x.db, doc_int(x.q.get('id'), 'Mã khách', 1), x.user))
