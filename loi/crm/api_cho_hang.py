"""API Khách chờ hàng về (cho_hang.py). Sale chỉ thấy và ghi được khách của mình; thứ tự chờ và số món được chia thì tính trên cả đội."""
from . import cho_hang, rules
from .core import bo_dau, chuoi, doc_int, nhat_ky, route
from .quyen import MAN_KHACH

HIEN = ('id', 'customer_id', 'name', 'phone', 'xung_ho', 'anh', 'dnc', 'owner_id', 'owner_name', 'ma', 'ten', 'mau_sac', 'size', 'so_luong', 'ghi', 'created', 'goi_lan', 'goi_luc', 'ban', 'duoc', 'truoc', 'chan')


def _tim(ds, q):
    q = bo_dau(q)
    return [w for w in ds if q in bo_dau(' '.join((w['name'], w['phone'], w['ma'], w['ten'], w['mau_sac'], w['size'], w['ghi'])))] if q else ds


@route('GET', '/api/cho-hang', quyen=MAN_KHACH)
def danh_sach(x):
    """tt=goi: hàng đã về, gọi được, ai chờ trước đứng trước. tt=cho: chưa có hàng."""
    tt, moi, trang = 'cho' if x.q.get('tt') == 'cho' else 'goi', doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 100), doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6)
    ds, th = cho_hang.xep(x.db)
    if not x.co('xem_het'):
        ds = [w for w in ds if w['owner_id'] == x.user['id']]
    phan = {'goi': [w for w in ds if w['duoc']], 'cho': [w for w in ds if not w['duoc']]}
    loc = _tim(phan[tt], chuoi(x.q.get('q'), 60))
    trang = min(trang, max(1, -(-len(loc) // moi)))
    return {**th, 'dem': {k: len(v) for k, v in phan.items()}, 'tong': len(loc), 'trang': trang, 'ds': [{k: w[k] for k in HIEN} for w in loc[(trang - 1) * moi:trang * moi]]}


@route('POST', '/api/cho-hang/luu', quyen=MAN_KHACH)
def luu(x):
    """Ghi khách chờ một món. Gửi lại đúng món đang chờ thì sửa số lượng, ghi chú."""
    c = rules.lay_khach(x.db, doc_int(x.body.get('customer_id'), 'Khách'), x.user)
    wid, cu = cho_hang.ghi_cho(x.db, c, x.body, x.user['id'])
    return {'id': wid, 'cu': cu}


@route('POST', '/api/cho-hang/goi', quyen=MAN_KHACH)
def goi(x):
    """kq: khong_nghe | bo."""
    w = cho_hang.lay(x.db, doc_int(x.body.get('id'), 'Mã lượt chờ'))
    rules.lay_khach(x.db, w['customer_id'], x.user)
    kq = x.body.get('kq')
    cho_hang.ghi_goi(x.db, w, kq, chuoi(x.body.get('ghi'), 300), x.user['id'])
    if kq == 'bo':
        nhat_ky(x.db, x.user['id'], 'Bỏ khách chờ hàng', cho_hang.ten_mon(w), w['customer_id'])
    return {'ok': True}
