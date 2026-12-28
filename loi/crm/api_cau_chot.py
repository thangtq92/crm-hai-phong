"""API Câu hay đi cùng đơn chốt: xem câu của cả đội, duyệt vào kịch bản, rút ra. Chỉ có ở dự án nối hội thoại Pancake."""
from . import cau_chot
from .core import Loi, chuoi, doc_int, route


def _ca_doi(x):
    if not x.co('xem_het'):
        raise Loi('Phần này lấy tin nhắn của cả đội, tài khoản của bạn chỉ xem được khách của mình', 403)


@route('GET', '/api/cau_chot', quyen='tin-nhan')
def xem(x):
    _ca_doi(x)
    loc = x.q.get('loc') or 'hay'
    if loc not in cau_chot.LOAI:
        raise Loi('Mục lọc chưa đúng')
    trang, moi = doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 10, 'Số dòng', 1, 100)
    ra, kq = dict(duoc_duyet=x.co('cd_gia'), da_duyet=cau_chot.da_duyet(x.db), can=cau_chot.CAN, rieng=cau_chot.RIENG, cho=cau_chot.CHO), cau_chot.lay()
    if kq is None:
        return {**ra, 'dang': True}
    ds = [d for d in kq['ds'] if d['loai'] == loc]
    trang = min(trang, max(1, -(-len(ds) // moi)))
    return {**ra, **{k: v for k, v in kq.items() if k != 'ds'}, 'dang': False, 'loc': loc, 'dem': {m: sum(d['loai'] == m for d in kq['ds']) for m in cau_chot.LOAI},
            'ds': ds[(trang - 1) * moi:trang * moi], 'tong': len(ds), 'trang': trang}


@route('POST', '/api/cau_chot/duyet', quyen='cd_gia')
def duyet(x):
    _ca_doi(x)
    cau_chot.duyet(x.db, x.user['id'], chuoi(x.body.get('khoa'), 400), x.body.get('cau'), x.body.get('khi'))
    return {'ok': True}


@route('POST', '/api/cau_chot/rut', quyen='cd_gia')
def rut(x):
    _ca_doi(x)
    cau_chot.rut(x.db, x.user['id'], chuoi(x.body.get('khoa'), 400))
    return {'ok': True}
