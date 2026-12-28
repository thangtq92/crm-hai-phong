"""API Điểm mù của dự án Dịch vụ cho màn Tổng quan. Luật ở dv_diem_mu.py."""
from . import dv_diem_mu
from .core import route


@route('GET', '/api/dv/diem-mu', quyen='dashboard')
def diem_mu(x):
    """{mu: null khi không xem cả dự án, hoặc {ds: [{phan, ten, muc, chu, vi_sao, nen, duong}], hien, so: {do, cam, xam}}}. Phần không có quyền thì không có dòng nào, cũng không tính vào số đếm."""
    return {'mu': dv_diem_mu.gom(x.db, x)}
