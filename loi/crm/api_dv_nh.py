"""API kênh LinkedIn lãnh đạo của dự án Dịch vụ. Luật ở dv_nh.py, dv_nh_tuan.py. Dùng chung quyền màn với Lịch nội dung."""
from . import dv_mkt as M, dv_nh as nh, dv_nh_doc as doc, dv_nh_tuan as T
from .core import route

MAN = 'lich-noi-dung'


@route('GET', '/api/dv/nh', quyen=MAN)
def ds(x):
    """→ {ds, lop, tt, so}: mọi kênh người này thấy, tối đa 60"""
    return doc.ds(x)


@route('GET', '/api/dv/nh/mot', quyen=MAN)
def mot(x):
    return doc.mot(x)


@route('GET', '/api/dv/nh/tuan', quyen=MAN)
def tuan(x):
    """?tu= &so=1..8 → ma trận tuần"""
    return doc.ma_tran(x)


@route('GET', '/api/dv/nh/nhip', quyen=MAN)
def nhip(x):
    """?tg=<kỳ>, mặc định tháng này"""
    return doc.nhip(x)


@route('GET', '/api/dv/nh/ket-qua', quyen=MAN)
def ket_qua(x):
    """?tg= &nh= &trang= &moi_trang="""
    return doc.ket_qua(x)


@route('POST', '/api/dv/nh', quyen=MAN)
def luu(x):
    return M.mot_lan(x, 'nh', lambda: {'id': nh.luu(x, x.body)})


@route('POST', '/api/dv/nh/buoc', quyen=MAN)
def buoc(x):
    return {'tt': nh.buoc(x, x.body)}


@route('POST', '/api/dv/nh/truc', quyen=MAN)
def truc(x):
    T.luu_truc(x, x.body)


@route('POST', '/api/dv/nh/o', quyen=MAN)
def goc_nhin(x):
    T.luu_o(x, x.body)


@route('POST', '/api/dv/nh/o/bai', quyen=MAN)
def bai_tu_o(x):
    return T.bai_tu_o(x, x.body)


@route('POST', '/api/dv/nh/so', quyen=MAN)
def so(x):
    T.luu_so(x, x.body)


@route('POST', '/api/dv/nh/loi', quyen=MAN)
def loi(x):
    M.loi_ghi(x, 'nh', nh.lay(x, x.body.get('id'))['id'])


@route('POST', '/api/dv/nh/bo', quyen=MAN)
def bo(x):
    nh.bo(x)
