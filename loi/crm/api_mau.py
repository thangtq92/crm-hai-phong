"""Dữ liệu mẫu để dùng thử: tạo và xóa sạch. Nội dung mẫu do dự án viết (Luat.mau); mọi dòng mẫu nhận biết qua cột mau=1 của khách, nhân viên, phiếu chấm."""
from . import du_an
from .core import Loi, route
from .luat import Luat
from .nguon import cau_hinh


def _co(db):
    return db.execute('SELECT (SELECT COUNT(*) FROM customers WHERE mau=1) so, (SELECT COUNT(*) FROM users WHERE mau=1) nv, '
                      '(SELECT COUNT(*) FROM scores WHERE mau=1) ph').fetchone()


def _tao_duoc(db):
    """Đang lấy đơn thật từ nơi bán thì không tạo mẫu nữa: hai thứ trộn vào nhau là số sai."""
    return type(du_an.luat()).mau is not Luat.mau and not any(cau_hinh(db, k).get('bat') for k in du_an.D['ket_noi'])


@route('GET', '/api/mau/co', quyen='cd_du_lieu')
def co(x):
    """co: đang có dữ liệu mẫu; tao_duoc: dự án này có bộ mẫu để tạo."""
    r = _co(x.db)
    return {'co': any(r), 'so': r['so'], 'tao_duoc': _tao_duoc(x.db)}


@route('POST', '/api/mau/tao', quyen='cd_du_lieu')
def tao(x):
    if not _tao_duoc(x.db):
        raise Loi('Dự án này không có dữ liệu mẫu, hoặc đang lấy đơn thật từ nơi bán', 404)
    if any(_co(x.db)):
        raise Loi('Đã có dữ liệu mẫu. Xóa dữ liệu mẫu cũ trước khi tạo lại')
    return {'so': du_an.luat().mau(x.db, x.user)}


@route('POST', '/api/mau/xoa', quyen='cd_du_lieu')
def xoa(x):
    return {'so': xoa_het(x.db)['khach']}


def dem(db):
    r = _co(db)
    return {'khach': r['so'], 'nv': r['nv'], 'phieu': r['ph'], 'don': db.execute('SELECT COUNT(*) FROM orders WHERE customer_id IN(SELECT id FROM customers WHERE mau=1)').fetchone()[0],
            'that': db.execute('SELECT COUNT(*) FROM customers WHERE mau=0').fetchone()[0]}


def xoa_het(db, giu=()):
    """Xóa mọi dữ liệu mẫu, trả số đã xóa. giu: mã nhân viên mẫu đang có người thật dùng, chỉ gỡ dấu mẫu."""
    db.executemany('UPDATE users SET mau=0 WHERE id=? AND mau=1', [(i,) for i in giu])
    so = dem(db)
    kh, nv = '(SELECT id FROM customers WHERE mau=1)', '(SELECT id FROM users WHERE mau=1)'
    db.execute(f'DELETE FROM don_dong WHERE order_id IN(SELECT id FROM orders WHERE customer_id IN {kh})')
    for bang in ('don_xl', 'don_goi'):  # số đơn mẫu sẽ được dùng lại cho đơn thật
        db.execute(f'DELETE FROM {bang} WHERE order_id IN(SELECT id FROM orders WHERE customer_id IN {kh})')
    for bang in ('activities', 'tasks', 'orders', 'incidents', 'xin_giam'):
        db.execute(f'DELETE FROM {bang} WHERE customer_id IN {kh}')
    db.execute(f'DELETE FROM nhat_ky WHERE customer_id IN {kh}')
    db.execute(f'DELETE FROM xin_giam WHERE user_id IN {nv}')
    db.execute("DELETE FROM chan_so WHERE phone LIKE '000000%' OR phone IN (SELECT phone FROM customers WHERE mau=1)")
    db.execute('DELETE FROM customers WHERE mau=1')
    db.execute(f'DELETE FROM scores WHERE mau=1 OR user_id IN {nv}')
    # Dữ liệu thật từng giao cho nhân viên mẫu: gỡ tên ra. Để lại id cũ thì nhân viên thêm sau có thể trùng id và nhận nhầm
    for bang, cot in (('customers', 'owner_id'), ('tasks', 'owner_id'), ('activities', 'user_id'), ('orders', 'user_id'),
                      ('orders', 'created_by'), ('orders', 'duyet_boi'), ('nhat_ky', 'user_id'),
                      ('incidents', 'user_id'), ('incidents', 'assignee_id'), ('scores', 'reviewer_id'), ('xin_giam', 'reviewer_id')):
        db.execute(f'UPDATE {bang} SET {cot}=NULL WHERE {cot} IN {nv}')
    db.execute(f'DELETE FROM sessions WHERE user_id IN {nv}')
    db.execute('DELETE FROM users WHERE mau=1')
    return so
