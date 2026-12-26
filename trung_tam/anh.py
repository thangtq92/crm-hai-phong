"""Kho avatar nhân viên ở Trung tâm: <dữ liệu>/trung-tam/anh. Cột anh lưu 'tt:<mã>', dự án nào cũng xem được qua /tt/anh?ma=<mã>."""
import importlib.util
import os

from . import nen
from .nen import Loi, route

# Nạp đúng một tệp, không nạp gói crm của dự án
_s = importlib.util.spec_from_file_location('kho_anh', os.path.join(nen.LOI, 'crm', 'kho_anh.py'))
_m = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_m)
_kho = _m.Kho(Loi)
THU_MUC = os.path.join(os.path.dirname(nen.DB_PATH), 'anh')


def doc(ma, nho=False):
    d = _kho.doc_anh(THU_MUC, ma, nho)
    return d, _m.loai(d)


def hop_le(v):
    """'' hoặc 'tt:<mã>' của ảnh đang có trong kho."""
    v = _kho.ma_hop_le(v)
    if v and not (v.startswith('tt:') and os.path.isfile(os.path.join(THU_MUC, v[3:]))):
        raise Loi('Ảnh không hợp lệ, chọn lại ảnh')
    return v


@route('POST', '/tt/api/anh', raw=True)
def tai_len(x):
    """Ai đăng nhập cũng gửi được vì ai cũng tự đổi được avatar của mình. Gắn ảnh cho người khác thì phải qua nhan-su/luu (vai nhân sự)."""
    return {'ma': _kho.ghi_anh(THU_MUC, x.raw, x.q.get('nho', ''), x.user['id'], 1000 if x.la('chu', 'nhan_su') else 50)}
