"""Bản đồ giao hàng của mọi dự án trên một màn. Số do từng dự án tự tính (loi/crm/ban_do.py), ở đây chỉ gom lại.
Chủ hệ thống thấy mọi dự án; Lãnh đạo, Kế toán chỉ thấy dự án mình là thành viên, giống màn Tổng quan, và không thấy giá vốn
(ai có quyền thì xem trong dự án). Không nhớ đệm ở đây: dự án đã nhớ sẵn và biết lúc nào có số mới."""
import datetime as dt

from . import du_an, phan_luong, tai_khoan
from .gom import _cong, _ngay
from .nen import Loi, hom_nay, route


def _lay(ma, tu, den, xem_von):
    r = du_an.goi(ma, 'GET', f'/noi-bo/ban-do?tu={tu}&den={den}', cho=12)
    if not xem_von:
        r['cot']['von'] = None
    return r


@route('GET', '/tt/api/ban-do', vai=('lanh_dao', 'ke_toan'))
def ban_do(x):
    nay = hom_nay()
    den = _ngay(x.q.get('den'), nay)
    tu = _ngay(x.q.get('tu'), _cong(den, -89))
    if tu > den or (dt.date.fromisoformat(den) - dt.date.fromisoformat(tu)).days > 366:
        raise Loi('Chọn khoảng ngày trong vòng một năm')
    ds = [d for d in du_an.danh_sach() if d['trang_thai'] != 'thieu' and d['loai'] != 'dich_vu' and (x.la('chu') or tai_khoan.la_thanh_vien(x.user['id'], d['ma']))]
    kq = phan_luong.hoi([d['ma'] for d in ds], lambda ma: _lay(ma, tu, den, x.la('chu')), 12, 'Bản đồ giao hàng')
    return {'tu': tu, 'den': den, 'ds': [{**k, 'ten': d['ten']} if isinstance(k := kq[d['ma']], dict) else {'ma': d['ma'], 'ten': d['ten'], 'loi': k} for d in ds]}
