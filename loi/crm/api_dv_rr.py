"""API rủi ro, vấn đề, cuộc họp của dự án Dịch vụ. Luật ở dv_rr.py."""
from . import dv_mkt as M
from . import dv_rr as rr
from . import dv_rr_doc as doc
from .core import Loi, route


@route('GET', '/api/dv/rr', quyen='rui-ro')
def ds(x):
    """?q= &loai=rr|vd &tt=0..2|mo|cao|tre &kha= &anh= &trang= &moi_trang= → {ds, tong, trang, moi, so {mo, cao, tre, xong, rr, vd}, o {"kha-anh": số rủi ro đang mở}}"""
    return doc.ds(x)


@route('GET', '/api/dv/rr/mot', quyen='rui-ro')
def mot(x):
    return doc.mot(x)


@route('POST', '/api/dv/rr', quyen='rui-ro')
def luu(x):
    return M.mot_lan(x, 'rr', lambda: {'id': rr.luu(x, x.body)})


@route('POST', '/api/dv/rr/tt', quyen='rui-ro')
def tt(x):
    rr.doi_tt(x, x.body)


@route('POST', '/api/dv/rr/loi', quyen='rui-ro')
def loi(x):
    M.loi_ghi(x, 'rr', rr.lay(x, x.body.get('id'))['id'])


@route('POST', '/api/dv/rr/bo', quyen='hm_giao')
def bo(x):
    M.bo(x, 'rr')


@route('GET', '/api/dv/hop', quyen='cuoc-hop')
def hop(x):
    """?q= &trang= &moi_trang= → {ds [{..., viec []}], tong, trang, moi, so {tat_ca, thang, viec, viec_mo}}"""
    return doc.hop(x)


@route('POST', '/api/dv/hop', quyen='hm_giao')
def luu_hop(x):
    def lam():
        i, so = rr.luu_hop(x, x.body)
        return {'id': i, 'so_viec': so}
    return M.mot_lan(x, 'hop', lam)


@route('POST', '/api/dv/hop/viec', quyen='hm_giao')
def viec(x):
    h = M.lay(x.db, 'hop', x.body.get('id'))
    so = rr.viec(x, h['id'], x.body.get('viec'))
    if not so:
        raise Loi('Các việc này đã được tạo từ cuộc họp, hoặc chưa ghi tên việc')
    return {'so': so}


@route('POST', '/api/dv/hop/bo', quyen='hm_giao')
def bo_hop(x):
    """Bỏ biên bản. Hạng mục đã tạo từ cuộc họp vẫn còn trong kế hoạch."""
    M.bo(x, 'hop')
