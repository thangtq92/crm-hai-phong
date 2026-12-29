"""Phiếu xin giảm giá đang chờ duyệt. Người duyệt chỉ thấy và duyệt phiếu của khách mình được mở, cùng luật với rules.lay_khach:
có quyền xem cả đội, hoặc đang phụ trách khách, hoặc đang giữ ca của khách đó."""
from . import ban_giao, rules
from .core import Loi, one, rows


def _pham_vi(x):
    """(điều kiện, tham số) trên bảng customers c."""
    if x.co('xem_het'):
        return '1=1', []
    ca = ban_giao.khach_mo(x.db, x.user['id'])
    return f"(c.owner_id=?{''.join(' OR c.id=?' for _ in ca)})", [x.user['id'], *ca]


def cho(x):
    """Mọi phiếu đang chờ mà người gọi được duyệt, cũ trước."""
    dk, a = _pham_vi(x)
    return rows(x.db.execute(f"""SELECT g.id,g.customer_id,g.user_id,g.discount,g.ly_do,g.status,g.created,c.name,c.phone,u.name user_name,
        (SELECT COUNT(*) FROM orders o WHERE o.customer_id=c.id AND o.status='Giao thành công' AND o.loai='Bán') so_don
        FROM xin_giam g JOIN customers c ON c.id=g.customer_id LEFT JOIN users u ON u.id=g.user_id WHERE g.status='cho' AND {dk} ORDER BY g.id""", a))


def dem(x):
    dk, a = _pham_vi(x)
    return x.db.execute(f"SELECT COUNT(*) FROM xin_giam g JOIN customers c ON c.id=g.customer_id WHERE g.status='cho' AND {dk}", a).fetchone()[0]


def lay_cho(x, id_):
    """Phiếu đang chờ để duyệt. Khách ngoài phạm vi thì báo như không thấy khách."""
    g = one(x.db.execute('SELECT * FROM xin_giam WHERE id=?', (id_,)))
    if g:
        rules.lay_khach(x.db, g['customer_id'], x.user)
    if not g or g['status'] != 'cho':
        raise Loi('Phiếu này đã được xử lý', 409)
    return g
