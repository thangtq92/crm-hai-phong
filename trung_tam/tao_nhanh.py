"""Tạo dự án bán lẻ chỉ từ tên và lĩnh vực. Dùng cho khách thuê: dự án đầu tiên tự có ngay lúc kích hoạt, dự án sau tạo bằng một hộp nhỏ."""
import logging
import os

from . import api_du_an as A
from . import du_an, goi_thue, linh_vuc, nen
from .nen import Loi, chuoi, one, route


def _ma(ten):
    """Đường dẫn sinh từ tên, thêm số nếu đã có dự án hoặc dữ liệu cũ dùng."""
    goc = A._slug(ten, '-', 24)
    goc = goc if A.MA.fullmatch(goc) and goc not in du_an.CAM else 'du-an'
    n, ma = 1, goc
    while ma in du_an.CAM or os.path.exists(A._thu_muc(ma)) or os.path.exists(A._du_lieu(ma)) or one(nen.db().execute('SELECT 1 a FROM du_an WHERE ma=?', (ma,))):
        n += 1
        ma = f'{goc}-{n}'
    return ma


def lam(x, ten, lv, mau=False):
    """x: yêu cầu của Chủ. Trả {ma, ten, duong}."""
    x.body = {**linh_vuc.ap(A._cho_man(A._khung('')[0]), lv), 'ten': ten, 'ma': _ma(ten), 'quan_ly': x.user['id'], 'mau': mau}
    kq = A.tao(x)
    return kq | {'duong': f"/{kq['ma']}/"}


@route('GET', '/tt/api/du-an/linh-vuc', vai=('chu',))
def cac_linh_vuc(x):
    return {'ds': linh_vuc.cho_man(), 'ten': goi_thue.goi()['ten'] if goi_thue.LA_KHACH else ''}


@route('POST', '/tt/api/du-an/nhanh', vai=('chu',))
def nhanh(x):
    """{ten, linh_vuc, mau} -> {ma, ten, duong}"""
    ten, lv = chuoi(x.body.get('ten'), 60), x.body.get('linh_vuc')
    if len(ten) < 2:
        raise Loi('Nhập tên dự án')
    if not isinstance(lv, str) or lv not in linh_vuc.DS:
        raise Loi('Chọn lĩnh vực')
    return lam(x, ten, lv, x.body.get('mau') is True)


def dau_tien(uid):
    """Gọi ngay sau khi chủ công ty đặt mật khẩu. Hỏng thì vẫn kích hoạt xong, màn Dự án mời tạo nhanh. Trả đường dẫn, '' nếu chưa có."""
    d = nen.db()
    if one(d.execute('SELECT 1 a FROM du_an')):
        return ''
    k = goi_thue.dau_tien()
    x = nen.Ctx(one(d.execute('SELECT * FROM tai_khoan WHERE id=?', (uid,))), {}, {}, b'', '127.0.0.1')
    try:
        return lam(x, k['ten'], k['linh_vuc'])['duong']
    except Exception:
        logging.exception('Chưa làm sẵn được dự án đầu tiên')
        return ''
