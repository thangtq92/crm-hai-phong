"""API skill và soạn lệnh cho AI. Luật ở dv_skill.py, dv_lenh.py. Không đường nào ở đây gọi ra ngoài."""
from . import dv_lenh as lenh, dv_mkt as M, dv_skill as sk
from .core import route


@route('GET', '/api/dv/sk', quyen='skill')
def ds(x):
    return sk.ds(x)


@route('GET', '/api/dv/sk/mot', quyen='skill')
def mot(x):
    return sk.mot(x)


@route('GET', '/api/dv/sk/mau', quyen='hs_sua')
def mau(x):
    """Sáu skill mẫu: {ds [{ma, ten, nhom, khi, co}], phan [[khóa, tên]]}"""
    return sk.ds_mau(x.db)


@route('GET', '/api/dv/sk/chon', quyen='skill')
def chon(x):
    return lenh.chon(x)


@route('POST', '/api/dv/sk', quyen='hs_sua')
def luu(x):
    return M.mot_lan(x, 'sk', lambda: {'id': sk.luu(x, x.body)})


@route('POST', '/api/dv/sk/mau', quyen='hs_sua')
def them_mau(x):
    return {'so': sk.them_mau(x, x.body)}


@route('POST', '/api/dv/sk/tt', quyen='hs_sua')
def tt(x):
    sk.doi_tt(x, x.body)


@route('POST', '/api/dv/sk/bo', quyen='hs_sua')
def bo(x):
    M.bo(x, 'sk')


@route('POST', '/api/dv/sk/loi', quyen='skill')
def loi(x):
    M.loi_ghi(x, 'sk', sk.lay(x.db, x.body.get('id'))['id'])


@route('POST', '/api/dv/sk/lenh', quyen='skill')
def soan(x):
    """{sk, hm, them} → {lenh, mu, dai, an, vao}. Chỉ ghép chữ, không ghi, không gửi đi đâu."""
    return lenh.soan(x, x.body)


@route('POST', '/api/dv/sk/dung', quyen='skill')
def dung(x):
    return M.mot_lan(x, 'sk_dung', lambda: {'id': sk.dung(x, x.body)})


@route('POST', '/api/dv/sk/kq', quyen='skill')
def ket_qua(x):
    sk.ket_qua(x, x.body)


@route('POST', '/api/dv/sk/khong', quyen='skill')
def khong_dung(x):
    sk.khong_dung(x, x.body)
