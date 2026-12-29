"""API Bộ nhận diện của dự án (Cài đặt > Bộ nhận diện). Chỉ quản lý (role='quanly') xem và đổi, như Phân quyền: khai cd_du_lieu ở cửa, rồi chặn vai trò trong hàm."""
import threading

from . import core, nd_doc_mau, nd_mau, nhan_dien
from .core import Loi, route

core.LON |= {'/api/nhan_dien/doc'}
_mot = threading.Lock()  # đọc PDF tốn máy: cả dự án mỗi lúc một tệp


def _chi_quan_ly(x):
    if x.user['role'] != 'quanly':
        raise Loi('Chỉ quản lý đổi được bộ nhận diện của dự án', 403)


@route('GET', '/api/nhan_dien', quyen='cd_du_lieu')
def xem(x):
    _chi_quan_ly(x)
    return nhan_dien.tat_ca(x.db)


@route('POST', '/api/nhan_dien/tinh', quyen='cd_du_lieu')
def tinh(x):
    """Tính thử một bộ chưa lưu."""
    _chi_quan_ly(x)
    c = nhan_dien.kiem(x.body)
    bien, noi, canh = nd_mau.tinh(c)
    return {'bien': bien, 'css': nd_mau.css(c, bien), 'noi': noi, 'canh': canh}


@route('POST', '/api/nhan_dien/doc', quyen='cd_du_lieu', raw=True)
def doc(x):
    _chi_quan_ly(x)
    if not _mot.acquire(blocking=False):
        raise Loi('Đang đọc một tệp khác. Chờ vài giây rồi thử lại', 429)
    try:
        return {'mau': nd_doc_mau.doc(x.raw)}
    finally:
        _mot.release()


@route('POST', '/api/nhan_dien/luu', quyen='cd_du_lieu')
def luu(x):
    _chi_quan_ly(x)
    return {'ma': nhan_dien.luu(x.db, x.user['id'], x.body)}


@route('POST', '/api/nhan_dien/xoa', quyen='cd_du_lieu')
def xoa(x):
    _chi_quan_ly(x)
    nhan_dien.xoa(x.db, x.user['id'], x.body.get('ma'))


@route('POST', '/api/nhan_dien/dung', quyen='cd_du_lieu')
def dung(x):
    _chi_quan_ly(x)
    nhan_dien.dung(x.db, x.user['id'], x.body.get('ma'))
