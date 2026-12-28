"""Lấy một đơn ra để sửa (đã kiểm người gọi được đụng đơn đó) và số cho đơn mới. Mọi đường ghi đơn đi qua đây."""
from . import nguon, rules
from .core import Loi, doc_int, one


def _so_moi(db):
    """Đơn mới không lấy lại số của đơn đã xóa."""
    r = db.execute("SELECT value FROM settings WHERE key='don_so_xoa'").fetchone()
    return {'id': max(int(r[0]), db.execute('SELECT COALESCE(MAX(id),0) FROM orders').fetchone()[0]) + 1} if r else {}


def _lay_don(x, viec='khac'):
    """viec: xem nguon.chan_sua."""
    o = one(x.db.execute('SELECT * FROM orders WHERE id=?', (doc_int(x.body.get('id'), 'Mã đơn'),)))
    if not o:
        raise Loi('Không tìm thấy đơn hàng', 404)
    c = rules.lay_khach(x.db, o['customer_id'], x.user)
    nguon.chan_sua(x.db, o, viec)
    return o, c
