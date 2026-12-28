"""Danh sách đề xuất cho màn: mỗi người chỉ thấy, chỉ bấm được dòng của việc mình có quyền; không xem được cả đội thì chỉ dòng giao cho mình."""
import json

from .. import quyen as q_
from ..core import Loi, one, rows
from . import SO, duoc

NHOM = {'cho': ('cho', 'hong', 'dang'), 'xong': ('giu', 'sua', 'tu_chay', 'bo'), 'het': ('het',)}


def loc(u):
    """Điều kiện SQL và tham số."""
    ma = json.dumps([v.ma for v in SO.values() if duoc(u, v)])
    if q_.co(u, 'xem_het'):
        return 'd.viec IN(SELECT value FROM json_each(?))', [ma]
    return 'd.viec IN(SELECT value FROM json_each(?)) AND d.giao=?', [ma, u['id']]


def cua(db, u, i):
    dk, a = loc(u)
    r = one(db.execute(f'SELECT d.* FROM tu_lam_dx d WHERE d.id=? AND {dk}', (i, *a)))
    if not r:  # không có và không được xem trả như nhau
        raise Loi('Không tìm thấy đề xuất này', 404)
    return r


def danh_sach(db, u, ma, nhom, trang, moi):
    """(dòng của trang, tổng số). ma trống là mọi việc."""
    dk, a = loc(u)
    dk += f" AND d.kq IN({','.join('?' * len(NHOM[nhom]))})"
    a += NHOM[nhom]
    if ma:
        dk, a = dk + ' AND d.viec=?', [*a, ma]
    tong = db.execute(f'SELECT COUNT(*) FROM tu_lam_dx d WHERE {dk}', a).fetchone()[0]
    ds = rows(db.execute(f"""SELECT d.id,d.viec,d.doi_tuong,d.dot,d.ten,d.can_cu,d.mo_ta,d.lam,d.lam_sua,d.duong,d.dau,d.muc,d.kq,d.tao,d.luc,d.lan_soan,d.ly_do,d.sai,d.sai_ly_do,d.hoan,
        n.name nguoi_ten, g.name giao_ten FROM tu_lam_dx d LEFT JOIN users n ON n.id=d.nguoi LEFT JOIN users g ON g.id=d.giao
        WHERE {dk} ORDER BY {'d.tao' if nhom == 'cho' else 'd.luc'} DESC, d.id DESC LIMIT ? OFFSET ?""", (*a, moi, (trang - 1) * moi)))
    for d in ds:
        v, lam = SO[d['viec']], json.loads(d.pop('lam_sua') or d['lam'])
        del d['lam']
        d |= dict(viec_ten=v.ten, chu=str(lam.get(v.sua) or '') if v.sua else None, hoan_duoc=bool(v.hoan))
    return ds, tong
