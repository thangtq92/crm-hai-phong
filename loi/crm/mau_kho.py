"""Tạo, đếm, xóa sạch dữ liệu mẫu. Nội dung mẫu ở Luat.mau. Màn Cài đặt (api_mau.py) và Trung tâm (noi_bo.py) cùng dùng."""
from . import don_chan, du_an, media_bo_mau, page_so  # noqa: F401  don_chan: để bảng của nó có trước khi xóa mẫu
from .core import Loi
from .luat import Luat
from .nguon import cau_hinh


def _co(db):
    return db.execute('SELECT (SELECT COUNT(*) FROM customers WHERE mau=1) so, (SELECT COUNT(*) FROM users WHERE mau=1) nv, '
                      '(SELECT COUNT(*) FROM scores WHERE mau=1) ph').fetchone()


def co_that(db):
    return bool(db.execute('SELECT 1 FROM customers WHERE mau=0 LIMIT 1').fetchone())


def _tao_duoc(db):
    """Đã có khách thật, đang lấy đơn thật từ nơi bán, hoặc đã chạy thật, thì không tạo mẫu nữa: hai thứ trộn vào nhau là số sai.
    Dự án Dịch vụ chỉ nạp mẫu lúc mới tạo, từ Trung tâm (tao_moi)."""
    if du_an.DV or co_that(db) or any(cau_hinh(db, k).get('bat') for k in du_an.D['ket_noi']):
        return False
    if type(du_an.luat()).mau is not Luat.mau:
        return True
    return not du_an.D['ket_noi']


def tao_moi(db, nguoi):
    """Trung tâm gọi ngay sau khi tạo dự án có chọn dữ liệu mẫu. Trả số khách hoặc số hạng mục mẫu."""
    if any(_co(db)) or not (_tao_duoc(db) if not du_an.DV else not db.execute('SELECT 1 FROM dv_buoc').fetchone()):
        raise Loi('Dự án này đã có dữ liệu nên không nhập mẫu được', 409)
    return du_an.luat().mau(db, nguoi)


def dem(db):
    r = _co(db)
    return {**({'hang_muc': db.execute('SELECT COUNT(*) FROM dv_hm WHERE mau=1 AND bo=0').fetchone()[0]} if du_an.DV else {}), 'khach': r['so'], 'nv': r['nv'], 'phieu': r['ph'], 'don': db.execute('SELECT COUNT(*) FROM orders WHERE customer_id IN(SELECT id FROM customers WHERE mau=1)').fetchone()[0],
            'that': db.execute('SELECT COUNT(*) FROM customers WHERE mau=0').fetchone()[0]}


def xoa_het(db, giu=()):
    """Xóa mọi dữ liệu mẫu, trả số đã xóa. giu: mã nhân viên mẫu đang có người thật dùng, chỉ gỡ dấu mẫu."""
    db.executemany('UPDATE users SET mau=0 WHERE id=? AND mau=1', [(i,) for i in giu])
    so = dem(db)
    if du_an.DV:
        from . import mau_dich_vu
        mau_dich_vu.xoa(db)
    media_bo_mau.xoa(db)
    kh, nv = '(SELECT id FROM customers WHERE mau=1)', '(SELECT id FROM users WHERE mau=1)'
    db.execute(f'DELETE FROM don_dong WHERE order_id IN(SELECT id FROM orders WHERE customer_id IN {kh})')
    for bang in ('don_xl', 'don_goi', 'don_chan'):  # số đơn mẫu sẽ được dùng lại cho đơn thật
        db.execute(f'DELETE FROM {bang} WHERE order_id IN(SELECT id FROM orders WHERE customer_id IN {kh})')
    for bang in ('activities', 'tasks', 'orders', 'incidents', 'xin_giam', 'ban_giao_muc', 'cho_hang'):
        db.execute(f'DELETE FROM {bang} WHERE customer_id IN {kh}')
    db.execute(f'DELETE FROM nhat_ky WHERE customer_id IN {kh}')
    db.execute(f'DELETE FROM xin_giam WHERE user_id IN {nv}')
    db.execute("DELETE FROM chan_so WHERE phone LIKE '000000%' OR phone IN (SELECT phone FROM customers WHERE mau=1)")
    db.execute('DELETE FROM customers WHERE mau=1')
    db.execute(f'DELETE FROM scores WHERE mau=1 OR user_id IN {nv}')
    # Dữ liệu thật từng giao cho nhân viên mẫu: gỡ tên ra. Để lại id cũ thì nhân viên thêm sau có thể trùng id và nhận nhầm
    for bang, cot in (('customers', 'owner_id'), ('tasks', 'owner_id'), ('activities', 'user_id'), ('orders', 'user_id'),
                      ('orders', 'created_by'), ('orders', 'duyet_boi'), ('nhat_ky', 'user_id'),
                      ('incidents', 'user_id'), ('incidents', 'assignee_id'), ('scores', 'reviewer_id'), ('xin_giam', 'reviewer_id'), ('cho_hang', 'user_id')):
        db.execute(f'UPDATE {bang} SET {cot}=NULL WHERE {cot} IN {nv}')
    db.execute(f'DELETE FROM ban_giao_muc WHERE phieu_id IN(SELECT id FROM ban_giao WHERE giao_id IN {nv} OR nhan_id IN {nv})')
    db.execute(f'DELETE FROM ban_giao WHERE giao_id IN {nv} OR nhan_id IN {nv}')
    db.execute(f'DELETE FROM sessions WHERE user_id IN {nv}')
    db.execute('DELETE FROM users WHERE mau=1')
    if not du_an.DV:
        _xoa_hang_mau(db)
    page_so.bo_mau(db)
    return so


def _xoa_hang_mau(db):
    """Sản phẩm, ưu đãi, kênh do bộ mẫu chung thêm (mau_bo.py). Thứ nào đã đổi tên hoặc đơn thật, bài thật đang dùng thì giữ lại."""
    db.execute("DELETE FROM uu_dai WHERE ten LIKE '%(mẫu)' AND created_by IS NULL")
    db.execute("DELETE FROM san_pham WHERE ma GLOB 'mau-[0-9]' AND ten LIKE '%(mẫu)' AND ma NOT IN(SELECT ma FROM don_dong)")
    db.execute("DELETE FROM mkt_kenh WHERE ten LIKE '%(mẫu)' AND id NOT IN(SELECT kenh_id FROM mkt_dang)")
    db.execute('DELETE FROM mkt_theo_doi WHERE kenh_id NOT IN(SELECT id FROM mkt_kenh)')
