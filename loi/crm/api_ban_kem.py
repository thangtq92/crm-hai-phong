"""API gợi ý bán kèm. Cách tính ở ban_kem.py."""
from . import ban_kem
from .core import route


@route('GET', '/api/don/ban_kem', quyen='don_tao')
def goi_y(x):
    """{san: đã tính xong chưa, kem: {mã: [[mã nên mời thêm, phần trăm]]}}. Chỉ có mã hàng và tỷ lệ chung, không có số liệu của khách nào."""
    kq = ban_kem.lay()
    return {'san': kq is not None, 'kem': kq or {}}
