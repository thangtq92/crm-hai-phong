"""API chăm sau mua: danh sách khách tới mốc, bấm đã gửi. Cách chọn khách ở sau_mua.py."""
from . import rules, sau_mua
from .core import doc_int, route


@route('GET', '/api/sau_mua', quyen='viec')
def danh_sach(x):
    het = x.co('xem_het')
    kq = sau_mua.danh_sach(x.db, None if het else x.user['id'], doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 10, 'Số dòng', 1, 100))
    return {**kq, 'so_sanh': sau_mua.so_sanh(x.db) if het else None}


@route('POST', '/api/sau_mua/gui', quyen='viec')
def gui(x):
    c = rules.lay_khach(x.db, doc_int(x.body.get('id'), 'Mã khách'), x.user)
    sau_mua.da_gui(x.db, c, x.user['id'])
    return {'ok': True}
