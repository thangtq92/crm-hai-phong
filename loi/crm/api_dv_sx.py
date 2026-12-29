"""API bảng sản xuất nội dung của dự án Dịch vụ. Luật ở dv_sx.py. Dùng chung quyền màn với Lịch nội dung."""
from . import dv_mkt as M, dv_sx as sx, dv_sx_doc as doc
from .core import Loi, route

MAN = 'lich-noi-dung'


@route('GET', '/api/dv/sx/loai', quyen=MAN)
def loai(x):
    return doc.khai(x)


@route('GET', '/api/dv/sx', quyen=MAN)
def ds(x):
    """?loai= &q= &ai=<id>|toi &nganh= &tt=0..n|lam|cho|xong|tre|chua &trang= &moi_trang= → {ds, tong, trang, moi, so, nganh}"""
    return doc.ds(x)


@route('GET', '/api/dv/sx/bang', quyen=MAN)
def bang(x):
    """Mỗi bước một cột. ?cot=&tu= lấy tiếp một cột."""
    return doc.bang(x)


@route('GET', '/api/dv/sx/nganh', quyen=MAN)
def nganh(x):
    """Gom theo ngành. ?nganh=&tu= lấy tiếp một ngành."""
    return doc.theo_nganh(x)


@route('GET', '/api/dv/sx/mot', quyen=MAN)
def mot(x):
    return doc.mot(x)


@route('POST', '/api/dv/sx', quyen=MAN)
def luu(x):
    return M.mot_lan(x, 'sx', lambda: {'id': sx.luu(x, x.body)})


@route('POST', '/api/dv/sx/buoc', quyen=MAN)
def buoc(x):
    return {'tt': sx.buoc(x, x.body)}


@route('POST', '/api/dv/sx/loi', quyen=MAN)
def loi(x):
    M.loi_ghi(x, 'sx', sx.lay(x, x.body.get('id'))['id'])


@route('POST', '/api/dv/sx/bo', quyen=MAN)
def bo(x):
    if 'bo' not in sx.duoc_lam(sx.lay(x, x.body.get('id')), x.user, set()):
        raise Loi('Bạn không bỏ được mục này', 403)
    M.bo(x, 'sx')
