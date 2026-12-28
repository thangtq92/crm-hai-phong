"""API nguồn lực: khung kỹ năng, đánh giá năng lực hai bên, đơn vị thuê ngoài. Luật ở dv_luc.py, dv_ag.py. Chỉ người có quyền nguon-luc (kèm xem_het) vào được; cổng đối tác không có đường nào tới đây."""
from . import dv_ag as ag, dv_luc as luc, dv_luc_doc as doc, dv_mkt as M
from .core import route


@route('GET', '/api/dv/nl', quyen='nguon-luc')
def tong(x):
    """Cả dự án: {ds [{ten, mang, can, dt, u, thue, tt, thieu, huong}], so, luc, mau, mang, sua}"""
    return doc.tong(x)


@route('GET', '/api/dv/nl/bang', quyen='nguon-luc')
def bang(x):
    """?loai=dt|u &q= &trang= &moi_trang= → {khung, ds, o, doi, so, tong, trang, moi, sua}"""
    return doc.bang(x)


@route('GET', '/api/dv/nl/mot', quyen='nguon-luc')
def mot(x):
    """?id=dt-5 | u-3"""
    return doc.mot(x)


@route('GET', '/api/dv/nl/ky-nang', quyen='nguon-luc')
def ky_nang(x):
    return doc.ky_nang(x)


@route('POST', '/api/dv/nl', quyen='nl_sua')
def luu(x):
    return M.mot_lan(x, 'nl', lambda: {'so': luc.luu(x, x.body)})


@route('POST', '/api/dv/nl/khung', quyen='nl_sua')
def luu_khung(x):
    luc.luu_khung(x, x.body)


@route('GET', '/api/dv/ag', quyen='nguon-luc')
def ds_ag(x):
    return ag.ds(x)


@route('GET', '/api/dv/ag/mot', quyen='nguon-luc')
def mot_ag(x):
    return ag.mot(x)


@route('POST', '/api/dv/ag', quyen='nl_sua')
def luu_ag(x):
    return M.mot_lan(x, 'ag', lambda: {'id': ag.luu(x, x.body)})


@route('POST', '/api/dv/ag/cham', quyen='nl_sua')
def cham(x):
    return M.mot_lan(x, 'ag_diem', lambda: {'ky': ag.cham(x, x.body)})


@route('POST', '/api/dv/ag/loi', quyen='nl_sua')
def loi_ag(x):
    M.loi_ghi(x, 'ag', ag.lay(x.db, x.body.get('id'))['id'])


@route('POST', '/api/dv/ag/bo', quyen='nl_sua')
def bo_ag(x):
    M.bo(x, 'ag')
