"""Phiếu xin giảm giá đang chờ duyệt. Người duyệt chỉ thấy và duyệt phiếu của khách mình được mở, cùng luật với rules.lay_khach:
có quyền xem cả đội, hoặc đang phụ trách khách, hoặc đang giữ ca của khách đó.

Phiếu có don_id là phiếu giữ một đơn đổi hàng thu thấp hơn tiền chênh: đơn đã tạo nhưng chưa đi tiếp được tới khi phiếu được duyệt.
Phiếu này không dùng cho đơn khác, nên duyệt xong là 'da_dung' luôn."""
import json

from . import ban_giao, quyen, rules
from .core import Loi, bay_gio, chen, one, rows, sua, tien


def _pham_vi(x):
    """(điều kiện, tham số) trên bảng customers c."""
    if x.co('xem_het'):
        return '1=1', []
    ca = ban_giao.khach_mo(x.db, x.user['id'])
    return f"(c.owner_id=?{''.join(' OR c.id=?' for _ in ca)})", [x.user['id'], *ca]


def cho(x):
    """Mọi phiếu đang chờ mà người gọi được duyệt, cũ trước."""
    dk, a = _pham_vi(x)
    return rows(x.db.execute(f"""SELECT g.id,g.customer_id,g.user_id,g.discount,g.ly_do,g.status,g.created,g.don_id,c.name,c.phone,u.name user_name,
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


# ---------- Đơn đổi hàng thu thiếu: giữ tới khi có người duyệt ----------
def giu_don(db, don_id, cid, uid, thieu, ly_do):
    """Tạo phiếu giữ đơn don_id. Gọi trong cùng giao dịch tạo đơn."""
    return chen(db, 'xin_giam', dict(customer_id=cid, user_id=uid, discount=thieu, ly_do=ly_do, created=bay_gio(), don_id=don_id))


def dang_giu(db, ids):
    """{số đơn: phiếu} của các đơn trong ids còn bị giữ: phiếu chưa duyệt, hoặc không được duyệt."""
    return {g['don_id']: g for g in rows(db.execute("""SELECT g.id,g.don_id,g.discount,g.ly_do,g.status,g.created FROM xin_giam g
        WHERE g.don_id IN(SELECT value FROM json_each(?)) AND g.status IN('cho','tu_choi','huy') ORDER BY g.id""", (json.dumps(list(ids)),)))}


def ai_duyet(db):
    """Tên những người duyệt được mọi phiếu, để câu báo chỉ đúng người."""
    return quyen.ke_ten(quyen.nguoi_khac(db, (), 'don_giam', 'xem_het')) or 'người có quyền Giảm giá, duyệt xin giảm'


def cau_giu(g, ai):
    """Vì sao đơn chưa đi tiếp được, và ai gỡ được."""
    if g['status'] == 'tu_choi':
        return f"Mức thu thiếu {tien(g['discount'])} không được duyệt. Hủy đơn đổi này rồi tạo lại với tiền thu đúng"
    return f"Đơn đổi thu thiếu {tien(g['discount'])}, đang chờ duyệt. Người duyệt được: {ai}"


def duyet_don(db, g, uid, ok):
    """Ghi kết quả duyệt của phiếu giữ đơn. Đồng ý thì đơn đi tiếp được ngay."""
    sua(db, 'xin_giam', g['id'], dict(status='da_dung' if ok else 'tu_choi', reviewer_id=uid, decided_at=bay_gio()))
    if ok:
        sua(db, 'orders', g['don_id'], dict(duyet_boi=uid))


def theo_don(db, cid):
    """Đơn đang giữ bị hủy thì phiếu hết chờ duyệt; đưa đơn về Chờ giao thì phiếu chờ duyệt lại. Đọc trước, chỉ ghi khi có phiếu phải đổi."""
    doi = [r[0] for r in db.execute("""SELECT g.id FROM xin_giam g JOIN orders o ON o.id=g.don_id
            WHERE g.customer_id=? AND (g.status='cho' AND o.status IN('Hủy đơn','Hoàn hàng') OR g.status='huy' AND o.status NOT IN('Hủy đơn','Hoàn hàng'))""", (cid,))]
    if doi:
        db.execute("UPDATE xin_giam SET status=CASE status WHEN 'cho' THEN 'huy' ELSE 'cho' END WHERE id IN(SELECT value FROM json_each(?))", (json.dumps(doi),))
