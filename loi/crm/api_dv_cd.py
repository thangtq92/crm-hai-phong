"""API chiến dịch của dự án Dịch vụ. Luật ở dv_cd.py."""
from . import dv_cd as cd
from . import dv_cd_doc as doc
from . import dv_mkt as M
from .core import route


@route('GET', '/api/dv/cd', quyen='chien-dich')
def ds(x):
    """?q= &tt=0..3|mo &kenh= &trang= &moi_trang= → {ds, tong, trang, moi, so {tat_ca, chuan_bi, chay, dung, het}, tien {ngan_sach, da_chi, chua_nhap} chỉ khi có hm_giao}"""
    return doc.ds(x)


@route('GET', '/api/dv/cd/chon', quyen=('chien-dich', 'lich-noi-dung', 'rui-ro'))
def chon(x):
    """Tên chiến dịch đang mở, cho các ô chọn."""
    return doc.chon(x)


@route('GET', '/api/dv/cd/mot', quyen='chien-dich')
def mot(x):
    return doc.mot(x)


@route('POST', '/api/dv/cd', quyen='hm_giao')
def luu(x):
    return M.mot_lan(x, 'cd', lambda: {'id': cd.luu(x.db, x.user, x.body)})


@route('POST', '/api/dv/cd/so', quyen='chien-dich')
def so(x):
    cd.ghi_so(x)


@route('POST', '/api/dv/cd/loi', quyen='chien-dich')
def loi(x):
    return doc.loi(x)


@route('POST', '/api/dv/cd/bo', quyen='hm_giao')
def bo(x):
    """Bỏ chiến dịch. Hạng mục và bài vẫn còn, chỉ thôi gắn."""
    return doc.bo(x)
