"""API báo cáo tuần gửi khách của dự án Dịch vụ. Luật ở dv_bct.py. CRM không tự gửi: người tự chép hoặc tải bản đã duyệt."""
from . import dv_bct
from .core import route


@route('GET', '/api/dv/bct', quyen='xem_het')
def xem(x):
    return dv_bct.xem(x, x.q.get('ngay') or '')


@route('GET', '/api/dv/bct/ban', quyen='xem_het')
def ban(x):
    return dv_bct.ban(x.db, dv_bct.mo(x, x.q.get('id'))['id'], x.q.get('lan'))


@route('POST', '/api/dv/bct/soan', quyen='hm_giao')
def soan(x):
    return dv_bct.tao(x, x.body)


@route('POST', '/api/dv/bct/luu', quyen='hm_giao')
def luu(x):
    dv_bct.luu(x, x.body)


@route('POST', '/api/dv/bct/lay-lai', quyen='hm_giao')
def lay_lai(x):
    dv_bct.lay_lai(x, x.body)


@route('POST', '/api/dv/bct/buoc', quyen=('hm_giao', 'hm_duyet'))
def buoc(x):
    dv_bct.buoc(x, x.body)
