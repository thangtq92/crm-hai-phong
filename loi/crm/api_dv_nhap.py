"""API nhập bảng cũ (Lark, Excel, CSV) vào dự án Dịch vụ. Luật ở dv_nhap.py."""
from . import core, dv_mkt as M, dv_nhap as nhap
from .core import Loi, route

core.LON |= {'/api/dv/nhap/xem'}


@route('GET', '/api/dv/nhap', quyen='hm_giao')
def bang(x):
    return {'ds': [{'ma': k, 'ten': t} for k, t in nhap.TEN_BANG.items()], 'dong': nhap.DONG, 'loat': nhap.LOAT}


@route('POST', '/api/dv/nhap/xem', quyen='hm_giao', raw=True)
def xem(x):
    """?bang= , thân là tệp .xlsx hoặc .csv → xem trước, không ghi gì."""
    if not x.raw:
        raise Loi('Chưa chọn tệp')
    return nhap.doc(x, M.doc_chon(x.q.get('bang'), nhap.TEN_BANG, 'Bảng'), x.raw)


@route('POST', '/api/dv/nhap', quyen='hm_giao')
def ghi(x):
    """{bang, ds [{v, lan}], nguoi {tên: mã hoặc 'k<mã người phía khách>'}, cap_nhat, xem, ma_gui} → {moi, trung, chua_giao, cap_nhat}. xem: true thì không ghi, trả thêm dong."""
    return M.mot_lan(x, 'nhap', lambda: nhap.ghi(x, x.body))
