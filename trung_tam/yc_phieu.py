"""Phiếu lệnh chuẩn của từng việc ở Duyệt việc: bản người duyệt đã chỉnh thì giữ ở bảng yc_phieu, chưa chỉnh thì tự xếp từ câu yêu cầu (phieu_lenh.py).
Phiếu đã chỉnh gắn với đúng câu lúc chỉnh: câu bị sửa sau đó thì phiếu cũ không còn dùng, tránh giao một đằng làm một nẻo."""
import hashlib
import json

from . import nen, phieu_lenh as P
from .nen import Loi, bay_gio, nhat_ky, one, route, rows


def khoi_tao():
    nen.db().execute("CREATE TABLE IF NOT EXISTS yc_phieu(id INTEGER PRIMARY KEY, cau TEXT NOT NULL, du TEXT NOT NULL, luc TEXT NOT NULL, boi INTEGER)")


def dau(hoi):
    return hashlib.sha256(hoi.encode()).hexdigest()[:24]


def cua(ds):
    """{id: (phiếu, đã chỉnh)} cho các việc ds, mỗi việc cần id, hoi, tieu."""
    co = {r['id']: r for r in rows(nen.db().execute('SELECT id,cau,du FROM yc_phieu WHERE id IN(SELECT value FROM json_each(?))', (json.dumps([r['id'] for r in ds]),)))}
    ra = {}
    for r in ds:
        c = co.get(r['id'])
        ra[r['id']] = (json.loads(c['du']), True) if c and c['cau'] == dau(r['hoi']) else (P.tach(r['hoi'], r.get('tieu') or ''), False)
    return ra


def ghi_phieu(d, i, hoi, p, uid):
    d.execute('INSERT OR REPLACE INTO yc_phieu(id,cau,du,luc,boi) VALUES(?,?,?,?,?)', (i, dau(hoi), json.dumps(p, ensure_ascii=False), bay_gio(), uid))


def doc(b):
    """Phiếu gửi từ màn: bỏ dòng trống, khoảng trắng thừa. Được phép thiếu mục, lệnh sẽ ghi [MISSING] cho đội điền."""
    p = {k: ' '.join(b[k].split()) if isinstance(b.get(k), str) else b.get(k, '') for k in P.CHU}
    for k in P.DS:
        v = b.get(k, [])
        p[k] = [' '.join(c.split()) for c in v if c.strip()] if isinstance(v, list) and all(isinstance(c, str) for c in v) else v
    if sai := P.loi(p, du=False):
        raise Loi('Phiếu chưa đúng: ' + sai)
    return p


def _viec(d, i):
    if type(i) is not int or not 0 < i < 2**53:
        raise Loi('Mã yêu cầu chưa đúng')
    r = one(d.execute("SELECT id,hoi,tieu,tt,tra FROM yc_muc WHERE id=? AND tt<>'xoa'", (i,)))
    if not r:
        raise Loi('Yêu cầu này không còn. Tải lại trang', 404)
    return r


@route('GET', '/tt/api/so-yeu-cau/phieu', vai=('chu',))
def xem(x):
    """?id= -> {id, ma, phieu, chinh: đã chỉnh tay, thieu: [mục trống], cau: dấu của câu, chu: phiếu như agent nhận}."""
    from . import yc_duyet as Y  # tệp đó gọi cua ở đây
    Y._quyen(x)
    r = _viec(nen.db(), nen.so_nguyen(x.q.get('id'), 'Yêu cầu'))
    p, chinh = cua([r])[r['id']]
    return {'id': r['id'], 'ma': Y.ma(r['id']), 'phieu': p, 'chinh': chinh, 'thieu': P.thieu(p), 'cau': dau(r['hoi']), 'chu': P.mot(Y.ma(r['id']), r['hoi'], p, chot=chinh, tra=r['tra'])}


@route('POST', '/tt/api/so-yeu-cau/phieu', vai=('chu',))
def luu(x):
    """{id, cau, phieu:{muc_tieu, pham_vi, phai:[], khong:[], xong:[], vi_du}} -> {thieu}. Việc đã giao đội thì không đổi được, vì lệnh đã đi."""
    from . import yc_duyet as Y
    Y._quyen(x)
    p = doc(x.body.get('phieu') if isinstance(x.body.get('phieu'), dict) else {})
    with nen.ghi() as d:
        r = _viec(d, x.body.get('id'))
        if x.body.get('cau') != dau(r['hoi']):
            raise Loi('Câu yêu cầu vừa đổi. Tải lại, đọc rồi sửa phiếu', 409)
        if r['tt'] == 'gui' or r['id'] in Y._da_xong():
            raise Loi('Việc này đã giao đội hoặc đã xong. Đưa lại vào hàng rồi mới sửa phiếu')
        ghi_phieu(d, r['id'], r['hoi'], p, x.user['id'])
        nhat_ky(x.user['id'], 'Sổ yêu cầu', f"Sửa phiếu lệnh {Y.ma(r['id'])}")
    return {'thieu': P.thieu(p)}
