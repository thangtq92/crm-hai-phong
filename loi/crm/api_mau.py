"""Dữ liệu mẫu để dùng thử: tạo và xóa sạch. Nội dung mẫu ở Luat.mau (bộ chung mau_bo.py, mau_dich_vu.py, hoặc dự án tự viết); mọi dòng mẫu nhận biết qua cột mau=1 của khách, nhân viên, phiếu chấm."""
from . import du_an
from .core import Loi, route
from .mau_kho import _co, _tao_duoc, co_that, se_xoa, xoa_an_toan


@route('GET', '/api/mau/co', quyen='cd_du_lieu')
def co(x):
    """co: đang có dữ liệu mẫu; tao_duoc: dự án này có bộ mẫu để tạo; xoa: những gì nút xóa sẽ xóa (mau_kho.se_xoa), None khi không có mẫu."""
    r = _co(x.db)
    return {'co': any(r), 'so': r['so'], 'tao_duoc': _tao_duoc(x.db), 'xoa': se_xoa(x.db) if any(r) else None}


@route('POST', '/api/mau/tao', quyen='cd_du_lieu')
def tao(x):
    if not du_an.DV and co_that(x.db):
        raise Loi('Dự án đã có khách thật nên không tạo khách mẫu được, để số liệu không lẫn vào nhau', 409)
    if not _tao_duoc(x.db):
        raise Loi('Dự án này không có dữ liệu mẫu, hoặc đang lấy đơn thật từ nơi bán', 404)
    if any(_co(x.db)):
        raise Loi('Đã có dữ liệu mẫu. Xóa dữ liệu mẫu cũ trước khi tạo lại')
    return {'so': du_an.luat().mau(x.db, x.user)}


@route('POST', '/api/mau/xoa', quyen='cd_du_lieu')
def xoa(x):
    """so: số khách mẫu đã xóa; kèm don, nv, phieu, ban_sao, giu, ve_chua_giao. Sao lưu không được thì báo lỗi và không xóa gì."""
    kq = xoa_an_toan(x.db, x.user['id'], 'Xóa dữ liệu mẫu')
    return {'so': kq['khach'], **{k: v for k, v in kq.items() if k not in ('khach', 'that')}}
