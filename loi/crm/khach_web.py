"""Khách từ landing: Trung tâm nhận ở trang ngoài rồi gửi sang đây, thành khách ở màn Khách hàng của dự án bán hàng.

Số chưa có thì thêm khách mới, chưa giao ai, đủ các bước như thêm tay. Số đã có thì chỉ thêm một dòng ghi chú, không đổi gì trong hồ sơ.
Mỗi lượt gửi có một mã; gửi lại đúng mã đó thì trả câu trả lời lần trước, không ghi thêm."""
from . import core, du_an, rules
from .core import Loi, bay_gio, chen, chuan_sdt, chuoi, one

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS khach_web_nhan(ma_gui TEXT PRIMARY KEY, customer_id INTEGER NOT NULL, moi INTEGER NOT NULL, luc TEXT NOT NULL);
"""

NGUON = 'Landing'


def _dong(b, dau):
    """Một dòng lịch sử: khách cần gì, gửi từ trang nào, chiến dịch nào."""
    phan = (('Cần', chuoi(b.get('nhu_cau'), 1500)), ('Trang', chuoi(b.get('trang'), 200)), ('Chiến dịch', chuoi(b.get('utm_campaign'), 200)))
    return '. '.join([dau, *(f'{t}: {c}' for t, c in phan if c)])


def _them(db, b, ten, sdt):
    """Cùng các bước với thêm khách bằng tay (api_khach.luu), không có người phụ trách."""
    if db.execute('SELECT 1 FROM chan_so WHERE phone=?', (sdt,)).fetchone():
        raise Loi('Khách dùng số này đã từ chối liên hệ, không thêm lại')
    nay = bay_gio()
    ho_so = {'name': ten, 'phone': sdt, 'source': NGUON, 'campaign': chuoi(b.get('utm_campaign'), 200), 'wish': chuoi(b.get('nhu_cau'))}
    cid = chen(db, 'customers', {**du_an.luat().kiem_ho_so(db, None, ho_so), 'owner_id': None, 'created': nay, 'updated': nay})
    rules.khoi_tao_khach(db, rules.lay_khach(db, cid), None)
    rules.ghi(db, cid, None, 'he_thong', _dong(b, 'Khách gửi từ landing'))
    return cid


def nhan(db, b, q):
    """{ma_gui, ten, sdt, nhu_cau, trang, utm_campaign} → {id, moi}. id là null khi khách đã bị xóa sau lần gửi trước."""
    if du_an.DV:
        raise Loi('Dự án Dịch vụ không có màn Khách hàng, chọn một dự án bán hàng')
    ma, ten, sdt = chuoi(b.get('ma_gui'), 61), chuoi(b.get('ten'), 120), chuan_sdt(b.get('sdt'))
    if not ma or len(ma) > 60:
        raise Loi('Mã lượt gửi trống hoặc quá dài')
    cu = one(db.execute('SELECT n.moi,c.id FROM khach_web_nhan n LEFT JOIN customers c ON c.id=n.customer_id AND c.created<=n.luc WHERE n.ma_gui=?', (ma,)))
    if cu:
        return {'id': cu['id'], 'moi': bool(cu['moi'])}
    if not ten:
        raise Loi('Thiếu tên khách')
    if not sdt:
        raise Loi('Số điện thoại trống hoặc chưa đúng')
    co = one(db.execute('SELECT id FROM customers WHERE phone=?', (sdt,)))
    if co:
        cid = co['id']
        rules.ghi(db, cid, None, 'ghi_chu', _dong(b, 'Khách gửi lại từ landing'))
    else:
        cid = _them(db, b, ten, sdt)
    chen(db, 'khach_web_nhan', {'ma_gui': ma, 'customer_id': cid, 'moi': int(not co), 'luc': bay_gio()})
    return {'id': cid, 'moi': not co}
