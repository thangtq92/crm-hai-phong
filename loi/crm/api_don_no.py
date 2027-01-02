"""API báo cáo đơn nợ hàng ở màn Đơn hàng. Cách đếm nằm ở don_no.py."""
import copy

from . import don_no
from .api_don import loc_don
from .core import route


@route('GET', '/api/don/no_hang', quyen='don', nho_ca=True)
def no_hang(x):
    """Nhận đúng các bộ lọc của GET /api/don, luôn chỉ tính đơn nợ hàng. Phạm vi người xem do loc_don giữ."""
    y = copy.copy(x)
    y.q = {**x.q, 'no': '1', 'chi_id': '1'}  # chi_id: khỏi đếm số cho các ô lọc
    l = loc_don(y)
    return don_no.bao_cao(x.db, l.dk, l.a, l.nhom, l.loc == 'tre')
