"""Chế độ xem mẫu của dự án Dịch vụ: nút "Xem dữ liệu mẫu" ở mọi màn. Kho mẫu, luật tách riêng: kho_mau.py. Hai đường này không đụng dữ liệu thật."""
from . import dv_quyen, kho_mau
from .core import route

MAN = tuple(k for k, _, _ in dv_quyen.NHOM[0][1])  # mở được một màn bất kỳ là xem mẫu được, kể cả người chỉ xem


@route('GET', '/api/dv/mau', quyen=MAN)
def xem(x):
    """→ {co}: kho mẫu của mình đang còn"""
    return {'co': kho_mau.co(x.user['id'])}


@route('POST', '/api/dv/mau', quyen=MAN)
def tao(x):
    """{lam_lai?: true} → {moi}. Đã có kho mẫu thì dùng tiếp, lam_lai thì dựng lại từ đầu."""
    return {'moi': kho_mau.tao(x.db, x.user, x.body.get('lam_lai') is True)}
