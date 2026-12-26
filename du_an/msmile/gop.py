"""Số gộp của khách Msmile: hạng, số đơn, số bộ, tiền đã mua, mã và màu hay mua. Nơi duy nhất ghi các cột này."""
import datetime as dt
import json

from crm.core import hom_nay, one, sua

NHOM_MUA = {'moi': 'Mới mua', 'can_cham': 'Cần chăm', 'nguoi': 'Nguội', 'ngu_dong': 'Ngủ đông'}  # theo số ngày từ lần mua cuối
MOC_NHOM_MUA = (30, 90, 180)  # 0-30, 31-90, 91-180, trên 180
HANG_KHACH = ['VIP', 'Thân thiết', 'Quen', 'Mới']  # từ 4 đơn, 3 đơn, 2 đơn, 1 đơn

_SQL_DON = """SELECT o.customer_id,o.status,o.loai,o.total,o.so_luong,
    substr(CASE WHEN o.cu=1 OR COALESCE(o.delivered,'')='' THEN o.created ELSE o.delivered END,1,10) ngay FROM orders o"""
_SQL_DONG = """SELECT o.customer_id,d.ma,d.mau_sac,d.so_luong-d.tra con FROM don_dong d JOIN orders o ON o.id=d.order_id WHERE o.status='Giao thành công'"""
_MOI_TRUOC = " ORDER BY COALESCE(NULLIF(o.delivered,''),o.created) DESC,o.id DESC,d.id"


def hang_khach(so_don, tien=0):
    return HANG_KHACH[max(0, 4 - so_don)] if so_don else ''


def nhom_mua(mua_cuoi, nay=None):
    """Khóa trong NHOM_MUA theo số ngày từ lần mua cuối; chưa mua thì ''."""
    if not mua_cuoi:
        return ''
    n = (dt.date.fromisoformat((nay or hom_nay())[:10]) - dt.date.fromisoformat(mua_cuoi[:10])).days
    return next((k for k, m in zip(NHOM_MUA, MOC_NHOM_MUA) if n <= m), list(NHOM_MUA)[-1])


def _hay(dong, cot):
    """Tối đa 3 giá trị khách đang giữ nhiều bộ nhất; bằng nhau thì món mua gần hơn đứng trước (dong xếp mới trước)."""
    d = {}
    for r in dong:
        if r[cot] and r['con'] > 0:
            d[r[cot]] = d.get(r[cot], 0) + r['con']
    return ', '.join(sorted(d, key=lambda k: -d[k])[:3])


def _gop(don, dong):
    giao = [o for o in don if o['status'] == 'Giao thành công']
    ban = [o for o in giao if o['loai'] != 'Đổi']
    ngay, tien_mua = [o['ngay'] for o in ban], sum(o['total'] for o in giao)
    return dict(so_don_mua=len(ban), so_bo=sum(o['so_luong'] for o in ban), tien_mua=tien_mua, mua_dau=min(ngay, default=''), mua_cuoi=max(ngay, default=''),
                so_hoan=sum(o['status'] == 'Hoàn hàng' for o in don), so_doi=len(giao) - len(ban),
                ma_hay_mua=_hay(dong, 'ma'), mau_hay_mua=_hay(dong, 'mau_sac'), hang=hang_khach(len(ban), tien_mua))


def _ghi(db, c, don, dong):
    """Ghi số gộp nếu có đổi. Khách chỉ có ở danh sách VIP: giữ số đã nạp tới khi có đơn giao thành công, đơn đó bị hoàn thì trả lại số cũ."""
    moi = _gop(don, dong)
    if c['nhom_nap'] == 'vip':
        khoa = f"vip_goc_{c['id']}"
        if moi['so_don_mua']:
            db.execute('INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)', (khoa, json.dumps({k: c[k] for k in moi}, ensure_ascii=False)))
        else:
            goc = db.execute('SELECT value FROM settings WHERE key=?', (khoa,)).fetchone()
            goc = json.loads(goc['value']) if goc else {k: c[k] for k in moi}
            moi = goc | (dict(so_hoan=moi['so_hoan'], so_doi=moi['so_doi']) if don else {})
    khac = any(c[k] != v for k, v in moi.items())
    if khac:
        sua(db, 'customers', c['id'], moi)  # luôn đủ cột: một câu lệnh dùng lại, chạy hàng loạt nhanh hơn
    return moi, khac


def tinh_lai(db, cid):
    c = one(db.execute('SELECT * FROM customers WHERE id=?', (cid,)))
    return _ghi(db, c, db.execute(_SQL_DON + ' WHERE o.customer_id=?', (cid,)).fetchall(),
                db.execute(_SQL_DONG + ' AND o.customer_id=?' + _MOI_TRUOC, (cid,)).fetchall())[0]


def tinh_lai_het(db):
    """Tính lại số gộp của mọi khách trong một lượt. Trả số khách có thay đổi."""
    don, dong = {}, {}
    for o in db.execute(_SQL_DON):
        don.setdefault(o['customer_id'], []).append(o)
    for d in db.execute(_SQL_DONG + _MOI_TRUOC):
        dong.setdefault(d['customer_id'], []).append(d)
    return sum(_ghi(db, c, don.get(c['id'], ()), dong.get(c['id'], ()))[1] for c in db.execute('SELECT * FROM customers').fetchall())
