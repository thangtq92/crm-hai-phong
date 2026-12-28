"""Kho ghi chú và lời hứa của các buổi nói chuyện riêng. Nơi DUY NHẤT đọc, ghi hai thứ này; lịch và màn ở noi_chuyen.py.
Luật: chỉ hai tài khoản có tên trong buổi đọc được. Không có ngoại lệ cho Chủ hệ thống, Nhân sự hay quản lý mới: route() luôn cho Chủ qua nên mọi hàm ở đây tự xét theo id tài khoản.
Chữ nằm ở tệp riêng noi-rieng.db, cố ý KHÔNG vào bản sao lưu nào vì Chủ hệ thống giữ khóa mở bản sao. Đừng chép chữ này sang crm.db, thông báo, nhật ký, câu báo lỗi hay câu gửi cho AI.
Người mở được tệp trên máy chủ thì vẫn đọc được: đây là chặn trong phần mềm, không phải mã hóa."""
import os
import threading
from contextlib import contextmanager

from . import nen
from .nen import Loi, bay_gio, chuoi, one, rows

LOCK = threading.RLock()
DAI, HUA, DAI_HUA = 5000, 10, 300  # chữ một ghi chú, số điều hứa một buổi, chữ một điều hứa
KHONG = 'Không tìm thấy buổi nói chuyện này'  # người ngoài và mã bịa nhận cùng một câu
SCHEMA = """
CREATE TABLE IF NOT EXISTS ghi(ma TEXT PRIMARY KEY, ql INTEGER NOT NULL, nv INTEGER NOT NULL, nd TEXT NOT NULL, ban INTEGER NOT NULL DEFAULT 1, luc TEXT NOT NULL) WITHOUT ROWID;
-- ai: tài khoản người hứa, là ql hoặc nv. xong: lúc đánh dấu đã làm
CREATE TABLE IF NOT EXISTS hua(id INTEGER PRIMARY KEY, ma TEXT NOT NULL, ql INTEGER NOT NULL, nv INTEGER NOT NULL, ai INTEGER NOT NULL, nd TEXT NOT NULL, xong TEXT NOT NULL DEFAULT '', tao TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS hua_ma ON hua(ma);
CREATE INDEX IF NOT EXISTS hua_cap ON hua(ql, nv);
"""
# Nằm ở crm.db để cùng một lần ghi với việc đặt lại mật khẩu. Có dòng (tk, kia): tk chưa được đọc phần cũ với kia, tới khi kia xác nhận đúng là tk
SCHEMA_KHOA = 'CREATE TABLE IF NOT EXISTS nc_khoa(tk INTEGER NOT NULL, kia INTEGER NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(tk, kia)) WITHOUT ROWID;'


def duong():
    return os.path.join(os.path.dirname(nen.DB_PATH), 'noi-rieng.db')


def db():
    return nen.noi.muon(duong())


@contextmanager
def ghi():
    c = db()
    with LOCK:
        c.execute('BEGIN IMMEDIATE')
        try:
            yield c
            c.execute('COMMIT')
        except BaseException:
            c.execute('ROLLBACK')
            raise


def khoi_tao():
    nen.db().executescript(SCHEMA_KHOA)
    c = db()
    c.execute('PRAGMA journal_mode=WAL')
    c.executescript(SCHEMA)


# ---------- Ai đọc được ----------
def cua_minh(uid, c):
    """Buổi c (dòng nc_cuoc) có uid trong đó thì trả id người kia, không thì như không có."""
    if not c or uid not in (c['ql'], c['nv']):
        raise Loi(KHONG, 404)
    return c['nv'] if uid == c['ql'] else c['ql']


def khoa_cap(uid, kia):
    """'' | 'minh': mình vừa bị đặt lại mật khẩu, chờ người kia xác nhận | 'kia': người kia đang chờ mình xác nhận. Có cả hai thì không ai mở được cho ai."""
    co = {r[0] for r in nen.db().execute('SELECT tk FROM nc_khoa WHERE (tk=? AND kia=?) OR (tk=? AND kia=?)', (uid, kia, kia, uid))}
    return 'minh' if uid in co else 'kia' if co else ''


def _bi_khoa(uid, kia, c):
    r = nen.db().execute('SELECT luc FROM nc_khoa WHERE tk=? AND kia=?', (uid, kia)).fetchone()
    return bool(r) and c['tao'] <= r[0]


def khoa_lai(d, tk):
    """Người khác vừa đặt lại mật khẩu của tk nên người vào bằng tài khoản này có thể không phải tk. Gọi trong cùng with nen.ghi() as d của việc đặt mật khẩu."""
    d.execute('INSERT OR REPLACE INTO nc_khoa SELECT ?,kia,? FROM (SELECT nv kia FROM nc_cuoc WHERE ql=? UNION SELECT ql FROM nc_cuoc WHERE nv=?)', (tk, bay_gio(), tk, tk))


def mo_khoa(uid, kia):
    """uid xác nhận kia đúng là người thật."""
    with nen.ghi() as d:
        if khoa_cap(uid, kia) != 'kia' or not d.execute('DELETE FROM nc_khoa WHERE tk=? AND kia=?', (kia, uid)).rowcount:
            raise Loi('Không có ghi chú nào đang chờ bạn mở lại', 409)


# ---------- Đọc ----------
def _hua(ds):
    return [{'id': r['id'], 'ai': r['ai'], 'nd': r['nd'], 'xong': bool(r['xong'])} for r in ds]


def doc(uid, c):
    """{khoa, nd, ban, hua} của một buổi. Đang chờ xác nhận thì nd, hua là None. Cặp người ghi trong tệp phải khớp với buổi."""
    kia = cua_minh(uid, c)
    kq = {'khoa': khoa_cap(uid, kia), 'nd': None, 'ban': 0, 'hua': None}
    if _bi_khoa(uid, kia, c):
        return kq
    cap = (c['ma'], c['ql'], c['nv'])
    g = one(db().execute('SELECT nd,ban FROM ghi WHERE ma=? AND ql=? AND nv=?', cap)) or {'nd': '', 'ban': 0}
    return kq | g | {'hua': _hua(rows(db().execute('SELECT * FROM hua WHERE ma=? AND ql=? AND nv=? ORDER BY id', cap)))}


def hua_truoc(uid, c, truoc):
    """Điều đã hứa ở các buổi trước của ĐÚNG hai người này: cả buổi gần nhất (mã truoc), và điều cũ hơn chưa làm. Đang chờ xác nhận thì None."""
    kia = cua_minh(uid, c)
    if khoa_cap(uid, kia) == 'minh':
        return None
    return _hua(rows(db().execute("SELECT * FROM hua WHERE ql=? AND nv=? AND ma<>? AND (xong='' OR ma=?) ORDER BY id DESC LIMIT 30", (c['ql'], c['nv'], c['ma'], truoc))))


# ---------- Ghi ----------
def _chu(v, dai, ten):
    if not isinstance(v, str):
        raise Loi(ten + ' chưa đúng')
    v = chuoi(v.encode('utf-8', 'ignore').decode(), dai + 1)  # nửa ký tự lẻ làm hỏng câu lệnh ghi, và câu báo hỏng có thể kéo theo chữ
    if len(v) > dai:
        raise Loi(f'{ten} dài quá {dai} chữ')
    return v


def kiem(b, c):
    """Dữ liệu từ trình duyệt thành (nd, [{id, ai, nd}], ban)."""
    ds, ban = b.get('hua'), b.get('ban')
    if not isinstance(ds, list) or len(ds) > HUA or any(not isinstance(i, dict) for i in ds):
        raise Loi(f'Mỗi buổi ghi tối đa {HUA} điều hứa')
    if isinstance(ban, bool) or not isinstance(ban, int):
        raise Loi('Tải lại trang rồi lưu lại')
    hua = []
    for i in ds:
        nd = _chu(i.get('nd'), DAI_HUA, 'Điều hứa')
        if nd and i.get('ai') not in (c['ql'], c['nv']):
            raise Loi('Chọn ai là người hứa')
        if nd:
            hua.append({'id': nen.so_nguyen(i['id'], 'Điều hứa') if i.get('id') else None, 'ai': i['ai'], 'nd': nd})
    return _chu(b.get('nd'), DAI, 'Ghi chú'), hua, ban


def luu(uid, c, nd, hua, ban):
    """Trả số bản mới. Người kia vừa lưu trước thì 409, không đè lên."""
    if _bi_khoa(uid, cua_minh(uid, c), c):
        raise Loi('Ghi chú đang chờ người kia xác nhận, chưa sửa được', 409)
    cap, luc = (c['ma'], c['ql'], c['nv']), bay_gio()
    with ghi() as d:
        cu = d.execute('SELECT ban,ql,nv FROM ghi WHERE ma=?', (c['ma'],)).fetchone()
        if cu and tuple(cu)[1:] != cap[1:]:
            raise Loi(KHONG, 404)
        if (cu[0] if cu else 0) != ban:
            raise Loi('Người kia vừa lưu trước bạn. Chép phần bạn vừa viết, tải lại rồi thêm vào', 409)
        d.execute('INSERT OR REPLACE INTO ghi(ma,ql,nv,nd,ban,luc) VALUES(?,?,?,?,?,?)', (*cap, nd, ban + 1, luc))
        con = {r[0] for r in d.execute('SELECT id FROM hua WHERE ma=? AND ql=? AND nv=?', cap)}
        giu = {h['id'] for h in hua if h['id']}
        if not giu <= con:
            raise Loi('Điều hứa này không còn, tải lại trang', 409)
        d.executemany('DELETE FROM hua WHERE id=?', [(i,) for i in con - giu])
        d.executemany('UPDATE hua SET ai=?,nd=? WHERE id=?', [(h['ai'], h['nd'], h['id']) for h in hua if h['id']])
        d.executemany('INSERT INTO hua(ma,ql,nv,ai,nd,tao) VALUES(?,?,?,?,?,?)', [(*cap, h['ai'], h['nd'], luc) for h in hua if not h['id']])
    return ban + 1


def danh_dau(uid, id_, xong):
    """Một trong hai người đánh dấu điều hứa đã làm hoặc chưa."""
    with ghi() as d:
        h = one(d.execute('SELECT ql,nv,tao FROM hua WHERE id=? AND ? IN(ql,nv)', (id_, uid)))
        if not h or khoa_cap(uid, h['nv'] if uid == h['ql'] else h['ql']) == 'minh':
            raise Loi('Không tìm thấy điều hứa này', 404)
        d.execute('UPDATE hua SET xong=? WHERE id=?', (bay_gio() if xong else '', id_))
