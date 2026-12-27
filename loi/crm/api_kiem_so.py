"""API của màn Kiểm tra dữ liệu. Phép tính, lưu, lọc quyền nằm ở kiem_so/__init__.py."""
from . import kiem_so as ks
from .core import Loi, bay_gio, chuoi, cong_ngay, doc_int, hom_nay, nhat_ky, one, route

ks.nap()
MOI_TRANG = 20


def _phep(x, ma):
    p = ks.SO.get(ma) if isinstance(ma, str) else None
    if not p or not ks.duoc_xem(x.user, p):  # không có và không được xem trả như nhau
        raise Loi('Không tìm thấy phép kiểm này', 404)
    return p


@route('GET', '/api/kiem_so')
def tom_tat(x):
    ds = ks.tom_tat(x.db, x.user)
    dem = {m: sum(d['tt'] == 'co' and d['muc'] == m for d in ds) for m in ks.MUC} | {t: sum(d['tt'] == t for d in ds) for t in ('dat', 'chua_nguon', 'hong')}
    co = {d['nhom'] for d in ds}
    return {'ds': ds, 'dem': dem, 'nhom': [{'khoa': k, 'ten': t} for k, t in ks.NHOM.items() if k in co], 'luc': max((d['luc'] for d in ds), default=''),
            'dang': ks.dang(), 'duoc_bo': x.co('xem_het') and x.co('ghi'), 'han_bo': ks.HAN_BO}


@route('GET', '/api/kiem_so/dong')
def dong(x):
    p, trang = _phep(x, x.q.get('ma')), doc_int(x.q.get('trang') or 1, 'Trang', 1, 1000)
    t = next(d for d in ks.tom_tat(x.db, x.user) if d['ma'] == p.ma)
    ds, tong = ks.dong(x.db, x.user, p, trang, MOI_TRANG, x.q.get('bo') == '1') if t['so'] is not None else ([], 0)
    return {**t, 'ds': ds, 'tong': tong, 'trang': trang, 'moi_trang': MOI_TRANG}


@route('POST', '/api/kiem_so/chay', quyen='xem_het')
def chay(x):
    """Chạy ở nền rồi trả ngay, vì lệnh gửi lên đang giữ khóa ghi. Màn hỏi lại GET /api/kiem_so tới khi `dang` hết."""
    ks.chay_nen([_phep(x, x.body['ma']).ma] if x.body.get('ma') else None)
    return {'ok': True}


@route('POST', '/api/kiem_so/bo', quyen='xem_het')
def bo(x):
    p, khoa, ly_do = _phep(x, x.body.get('ma')), chuoi(x.body.get('khoa'), 200), chuoi(x.body.get('ly_do'), 300)
    if len(ly_do) < 3:
        raise Loi('Ghi lý do vì sao dòng này là đúng')
    r = one(x.db.execute('SELECT ten,dau FROM kiem_kq WHERE luat=? AND khoa=?', (p.ma, khoa)))
    if not r:
        raise Loi('Dòng này không còn trong kết quả kiểm. Tải lại rồi xem lại', 409)
    den = cong_ngay(hom_nay(), ks.HAN_BO)
    x.db.execute('INSERT OR REPLACE INTO kiem_bo(luat,khoa,dau,ly_do,boi,luc,den) VALUES(?,?,?,?,?,?,?)', (p.ma, khoa, r['dau'], ly_do, x.user['id'], bay_gio(), den))
    nhat_ky(x.db, x.user['id'], 'Bỏ qua cảnh báo dữ liệu', f"{p.ten}: {r['ten']}. Lý do: {ly_do}")
    return {'ok': True, 'den': den}


@route('POST', '/api/kiem_so/bo_lai', quyen='xem_het')
def bo_lai(x):
    p, khoa = _phep(x, x.body.get('ma')), chuoi(x.body.get('khoa'), 200)
    if not x.db.execute('DELETE FROM kiem_bo WHERE luat=? AND khoa=?', (p.ma, khoa)).rowcount:
        raise Loi('Dòng này chưa từng được bỏ qua', 404)
    r = one(x.db.execute('SELECT ten FROM kiem_kq WHERE luat=? AND khoa=?', (p.ma, khoa)))
    nhat_ky(x.db, x.user['id'], 'Báo lại cảnh báo dữ liệu', f"{p.ten}: {r['ten'] if r else khoa}")
    return {'ok': True}
