"""API yêu cầu của khách ở dự án Dịch vụ. Luật ở dv_yc.py, câu đọc ở dv_yc_doc.py."""
from . import dv_mkt as M
from . import dv_yc as yc
from . import dv_yc_doc as doc
from .core import route


@route('GET', '/api/dv/yc', quyen='phoi-hop')
def ds(x):
    return doc.ds(x)


@route('GET', '/api/dv/yc/mot', quyen='phoi-hop')
def mot(x):
    return doc.mot(x)


@route('GET', '/api/dv/yc/nhap', quyen='phoi-hop')
def nhap(x):
    return doc.nhap(x)


@route('GET', '/api/dv/yc/chon', quyen='hm_giao')
def chon(x):
    return doc.chon(x)


@route('POST', '/api/dv/yc', quyen='phoi-hop')
def luu(x):
    """{ten, nd, link, nhom, mong, uu, dt_id, xl_id, ma_gui} → {id}. Sửa thì thêm id, updated."""
    return M.mot_lan(x, 'yc', lambda: {'id': yc.luu(x, x.body)})


@route('POST', '/api/dv/yc/buoc', quyen='phoi-hop')
def buoc(x):
    """{id, updated, viec, ...} → {tt, hm_id}. Các khóa kèm theo từng bước: xem dv_yc.buoc và tài liệu API."""
    return M.mot_lan(x, 'yc_buoc', lambda: yc.buoc(x, x.body))


@route('POST', '/api/dv/yc/loi', quyen='phoi-hop')
def loi(x):
    """Ghi chú nội bộ, khách không thấy."""
    M.loi_ghi(x, 'yc', yc.lay(x, x.body.get('id'))['id'])


@route('POST', '/api/dv/yc/bo', quyen='hm_giao')
def bo(x):
    """Bỏ khỏi danh sách. Hạng mục đã sinh ra vẫn còn trong kế hoạch."""
    yc.lay(x, x.body.get('id'))
    M.bo(x, 'yc')
