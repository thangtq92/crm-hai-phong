"""Ghép đơn POS Cake với đơn đã có sẵn trong CRM, cho dự án đã nạp lịch sử đơn trước khi nối (khai `giu_don_cu` ở ket_noi.pancake).

Đơn có sẵn giữ nguyên tiền, món, ngày, địa chỉ. Đơn POS Cake trùng thì gắn vào đơn đó, không tạo bản thứ hai; mỗi đơn cũ gắn với đúng một đơn POS Cake.
Giống mà chưa chắc thì vẫn tạo đơn mới và ghi vào pos_nghi để người quản lý chọn gộp hay giữ cả hai."""
import json

from .. import cham_lai, core, du_an, rules
from ..core import Loi, cong_ngay, nhat_ky, one, rows, sua
from . import pancake as pc

LECH_NGAY = 3
LECH_TIEN = 50_000  # cùng món, cùng số lượng: tiền chênh tới mức này (hoặc 10%) vẫn là một đơn, thường do phí giao hay giảm giá sửa sau

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS pos_nghi(order_id INTEGER PRIMARY KEY, cu_id INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS i_nguon_don_don ON nguon_don(order_id);
"""


def bat():
    return bool(du_an.D['ket_noi'].get('pancake', {}).get('giu_don_cu'))


def diem(tien_cu, mon_cu, ds_tien, mon, du=True):
    """0 = không phải một đơn, càng cao càng chắc. mon = {mã: số lượng}. ds_tien: tổng tiền trước, rồi các cách tính khác (trừ phí giao).
    du=False: còn món chưa khớp mã nên không dựa vào món để loại."""
    if mon and mon_cu and du and not set(mon) & set(mon_cu):
        return 0
    cung = bool(mon) and du and mon == mon_cu
    if tien_cu in ds_tien:
        return 3 if cung else 2
    return int(cung and abs(tien_cu - ds_tien[0]) <= max(LECH_TIEN, ds_tien[0] // 10))


def mon_cua(db, oid):
    return {r[0]: r[1] for r in db.execute('SELECT ma,SUM(so_luong) FROM don_dong WHERE order_id=? GROUP BY ma', (oid,))}


def tim(db, n, sdt, bo=()):
    """bo = các đơn cũ đã nhận cho đơn khác trong lượt xem trước. Trả (đơn cũ chính là đơn này hoặc None, đơn cũ có vẻ giống hoặc None)."""
    so, ngay = (sdt, n['nhan_sdt'] or sdt), n['tao'][:10]
    ds = rows(db.execute("""SELECT o.* FROM orders o WHERE substr(o.created,1,10) BETWEEN ? AND ? AND o.nguon<>? AND (o.phone IN(?,?) OR o.customer_id IN(SELECT id FROM customers WHERE phone IN(?,?)))
        AND NOT EXISTS(SELECT 1 FROM nguon_don d WHERE d.order_id=o.id)""", (cong_ngay(ngay, -LECH_NGAY), cong_ngay(ngay, LECH_NGAY), pc.NGUON, *so, *so)))
    ds = [o for o in ds if o['id'] not in bo]
    if not ds:
        return None, None
    mon, du = {}, True
    for ma, d in pc.dong_that(db, n):
        if ma and ma != pc.KHONG_THEO:
            mon[ma] = mon.get(ma, 0) + d['so_luong']
        du &= bool(ma)
    tien = (n['tong'], n['tong'] - n['ship'], n['tien_hang'] - n['giam'])
    huy, xep, nghi = n['tt'] == pc.HUY, [], []
    for o in ds:
        cu = mon_cua(db, o['id'])
        d, lech = diem(o['total'], cu, tien, mon, du), abs((core.dt.date.fromisoformat(o['created'][:10]) - core.dt.date.fromisoformat(ngay)).days)
        if d and (o['status'] == pc.HUY) == huy:  # đơn hủy rồi lên lại: bản hủy không được chiếm chỗ của đơn thật
            xep.append((-d, lech, o['id'], o))
        elif (o['status'] in (pc.CHO, pc.DANG) if huy else o['status'] != pc.HUY) and (d or not mon or not cu or not du or set(mon) & set(cu)):
            nghi.append((lech, o['id'], o))
    return (min(xep, key=lambda x: x[:3])[3] if xep else None), (min(nghi, key=lambda x: x[:2])[2] if nghi and not xep else None)


def noi(db, ch, o, n):
    rules.ghi(db, o['customer_id'], None, 'don', f"Đơn #{o['id']} là đơn {n['so']} ở POS Cake", o['status'])
    return cap_nhat(db, ch, o, n, None)


def cap_nhat(db, ch, o, n, uid):
    """Đơn có sẵn: chỉ điền chỗ trống, mã vận đơn thì theo POS Cake. Trạng thái theo POS Cake khi đơn còn dở dang, hoặc khi đơn bị hủy, hoàn (hay hết hủy, hoàn) sau lúc đã gắn."""
    if n['ma_vd']:
        n['vd_cu'] = o['ma_vd']
    c, them = rules.lay_khach(db, o['customer_id']), dict(ma_vd=n['ma_vd'], van_chuyen=n['van_chuyen'], cua_hang=pc.cua_hang_cua(n, ch))
    d = {k: v for k, v in them.items() if v and (not o[k] or k == 'ma_vd' and v != o[k])}
    if o['ma_ngoai'] != n['so']:
        d['ma_ngoai'] = n['so']
    if d:
        sua(db, 'orders', o['id'], d)
    du_an.luat().don_ngoai(db, o['id'], n, ch.get('page', {}).get(n['page']) or '')
    truoc = db.execute('SELECT tt_goc FROM don_pos WHERE order_id=?', (o['id'],)).fetchone()
    bo, tt_truoc = (pc.HUY, pc.HOAN), truoc and pc.TT.get(truoc[0])
    vua_doi = truoc and tt_truoc != n['tt'] and (n['tt'] in bo or o['status'] in bo and tt_truoc in bo)
    if n['tt'] != o['status'] and (n['tt'] != pc.CHO if o['status'] in (pc.CHO, pc.DANG) else vua_doi):
        pc._doi_tt(db, c, {**o, **d}, n, uid)
    return False


def danh_dau(db, oid, cu):
    db.execute('INSERT OR REPLACE INTO pos_nghi(order_id,cu_id) VALUES(?,?)', (oid, cu['id']))


# Đơn cũ đã gắn với đơn POS Cake khác thì không còn nghi nữa
CON_NGHI = """FROM pos_nghi g JOIN orders m ON m.id=g.order_id JOIN orders o ON o.id=g.cu_id WHERE NOT EXISTS(SELECT 1 FROM nguon_don d WHERE d.order_id=o.id)"""


def gop(db, uid, moi_id, cu_id):
    """Người quản lý xác nhận hai bản là một đơn: giữ bản có trước, chuyển phần của POS Cake sang, bỏ bản mới."""
    m, o = (one(db.execute('SELECT * FROM orders WHERE id=?', (i,))) for i in (moi_id, cu_id))
    if not m or not o or not db.execute(f'SELECT 1 {CON_NGHI} AND m.id=? AND o.id=?', (moi_id, cu_id)).fetchone():
        raise Loi('Đơn này đã được xử lý', 409)
    if db.execute('SELECT 1 FROM orders WHERE goc_id=?', (moi_id,)).fetchone():
        raise Loi(f'Đơn #{moi_id} đang có đơn đổi hàng, chưa gộp được')
    db.execute('UPDATE nguon_don SET order_id=? WHERE order_id=?', (cu_id, moi_id))
    db.execute('UPDATE don_pos SET order_id=? WHERE order_id=?', (cu_id, moi_id))
    from .. import don_chan, don_xl  # muộn để khỏi vòng
    don_xl.gop(db, moi_id, cu_id)
    don_chan.gop(db, moi_id, cu_id)
    khac = m['customer_id'] != o['customer_id']
    if khac or db.execute("SELECT 1 FROM tasks WHERE order_id=? AND status='cho'", (cu_id,)).fetchone():  # của khách khác, hoặc đơn cũ đã có lịch chăm riêng: bỏ lịch của bản mới
        db.execute("DELETE FROM tasks WHERE order_id=? AND status IN('cho','tam_dung')", (moi_id,))
    if o['status'] not in (pc.CHO, pc.DANG):  # đơn cũ đã xong thì không còn gì để theo dõi giao
        db.execute("DELETE FROM tasks WHERE order_id=? AND kind='giao' AND status IN('cho','tam_dung')", (moi_id,))
    db.execute('UPDATE tasks SET order_id=?, title=replace(title,?,?) WHERE order_id=?', (cu_id, f'#{moi_id}', f'#{cu_id}', moi_id))
    db.execute('DELETE FROM pos_nghi WHERE order_id=? OR cu_id=?', (moi_id, cu_id))
    db.execute('DELETE FROM don_dong WHERE order_id=?', (moi_id,))
    db.execute('DELETE FROM orders WHERE id=?', (moi_id,))
    r = db.execute("SELECT value FROM settings WHERE key='don_so_xoa'").fetchone()  # số đơn đã bỏ không dùng lại cho đơn khác
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('don_so_xoa',?)", (json.dumps(max(moi_id, int(json.loads(r[0])) if r else 0)),))
    sua(db, 'orders', cu_id, {k: m[k] for k in ('ma_ngoai', 'ma_vd', 'van_chuyen', 'cua_hang') if m[k] and not o[k]})
    if o['status'] in (pc.CHO, pc.DANG) and m['status'] not in (pc.CHO, o['status']):
        pc._doi_tt(db, rules.lay_khach(db, o['customer_id']), o, dict(tt=m['status'], xong=m['closed_at'] or m['created'], ly_do=m['reason']), uid)
    for cid in {m['customer_id'], o['customer_id']}:
        cham_lai.gan_lai(db, cid)
        c = rules.lay_khach(db, cid)
        het = khac and cid == m['customer_id'] and c['status'] in core.TU_DONG  # khách này không còn đơn nào: trạng thái do đơn tạo ra không còn đúng
        rules.dat_tu_dong(db, c, rules.tt_tu_don(db, cid) or ('Đã liên hệ' if het else None), uid, f'Gộp đơn #{moi_id} vào #{cu_id}')
        rules.giu_lich(db, c, 'Gọi lại khách')
        du_an.luat().sau_don(db, cid)
    rules.ghi(db, o['customer_id'], uid, 'don', f"Gộp đơn #{moi_id} vào đơn #{cu_id}: cùng là đơn {m['ma_ngoai']} ở POS Cake", o['status'])
    nhat_ky(db, uid, 'Gộp đơn trùng', f"#{moi_id} (POS Cake {m['ma_ngoai']}, {core.tien(m['total'])}, {m['hang']}) vào #{cu_id} ({core.tien(o['total'])})", o['customer_id'])
