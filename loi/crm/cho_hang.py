"""Khách chờ hàng về: ghi khách cần màu, size đang hết; hàng về thì xếp danh sách gọi, ai chờ trước được trước.

Số món về được chia lần lượt cho cả đội theo thứ tự ghi chờ, chia hết thì thôi, nên không hứa quá số tồn. Khách đã có đơn đúng món đó
(không hủy) thì tự ra khỏi danh sách, không phải bấm gì. Tồn chưa rõ thì không coi là hàng về. Không ghi gì sang nơi bán."""
import json

from . import core, du_an, rules
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, doc_int, hom_nay, one, rows, sua
from .hang import danh_muc

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS cho_hang(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, ma TEXT NOT NULL, mau_sac TEXT NOT NULL DEFAULT '', size TEXT NOT NULL DEFAULT '',
  so_luong INTEGER NOT NULL DEFAULT 1, ghi TEXT NOT NULL DEFAULT '', user_id INTEGER, created TEXT NOT NULL, tt TEXT NOT NULL DEFAULT 'cho',
  goi_lan INTEGER NOT NULL DEFAULT 0, goi_luc TEXT NOT NULL DEFAULT '', bo_luc TEXT NOT NULL DEFAULT '', bo_ly_do TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS i_cho_hang_khach ON cho_hang(customer_id);
CREATE UNIQUE INDEX IF NOT EXISTS i_cho_hang_mot ON cho_hang(customer_id, ma, mau_sac, size) WHERE tt='cho';
CREATE INDEX IF NOT EXISTS i_cho_hang_mo ON cho_hang(created, id) WHERE tt='cho';
"""

TOI_DA = 5000  # lượt chờ đang mở đọc một lần
MOI_KHACH = 20  # lượt chờ đang mở nhiều nhất của một khách
NGAY_SANG = 7  # đơn lên ở CRM chưa sang nơi bán: chỉ giữ hàng cho đơn trong mấy ngày gần đây
BT = (('mau_sac', 'màu'), ('size', 'size'))

# Còn chờ: chưa có đơn nào đúng món này từ lúc ghi. Đơn hủy thì khách lại đứng đúng chỗ cũ
CON_CHO = """w.tt='cho' AND NOT EXISTS(SELECT 1 FROM orders o JOIN don_dong d ON d.order_id=o.id WHERE o.customer_id=w.customer_id AND o.created>=w.created
  AND o.status<>'Hủy đơn' AND d.ma=w.ma AND d.mau_sac=w.mau_sac AND d.size=w.size)"""


def co():
    """Chỉ dự án nối nơi bán mới có số tồn để biết hàng về."""
    return du_an.D['ket_noi'].get('pancake') is not None


def _khoa(r):
    return r['ma'], r['mau_sac'], r['size']


def ten_mon(r):
    return ' '.join(x for x in (r['ten'], r['mau_sac'], r['size']) if x)


# ---------- Đọc ----------
def _dang_cho(db):
    """Mọi lượt đang chờ của cả đội, ai ghi trước đứng trước. chan: vì sao chưa gọi được dù hàng về."""
    ds = rows(db.execute(f"""SELECT w.*, c.name, c.phone, c.xung_ho, c.anh, c.dnc OR EXISTS(SELECT 1 FROM chan_so b WHERE b.phone=c.phone) dnc, c.status, c.owner_id, COALESCE(u.name,'') owner_name, COALESCE(NULLIF(s.ten,''),w.ma) ten, COALESCE(s.dang_ban,0) dang_ban,
        EXISTS(SELECT 1 FROM incidents i WHERE i.customer_id=c.id AND i.status='Đang xử lý') su_co
        FROM cho_hang w JOIN customers c ON c.id=w.customer_id LEFT JOIN users u ON u.id=c.owner_id LEFT JOIN san_pham s ON s.ma=w.ma WHERE {CON_CHO} ORDER BY w.created, w.id LIMIT ?""", (TOI_DA,)))
    for w in ds:
        w['chan'] = ('Khách không muốn liên hệ' if w['dnc'] else f"Khách đang để {w['status']}" if w['status'] in rules.DUNG_HAN else 'Khách đang có sự cố chưa xong' if w.pop('su_co')
                     else '' if w['dang_ban'] else 'Mã này đã ngừng bán')
        w.pop('su_co', None)
    return ds


def _da_giu(db, ma, luc):
    """{món: số đã hứa ở đơn mà số tồn lấy lúc `luc` chưa trừ}: đơn vừa lên sau lúc đó, đơn CRM chưa sang nơi bán."""
    kq = {}
    for r in db.execute("""SELECT d.ma, d.mau_sac, d.size, SUM(d.so_luong) n FROM don_dong d JOIN orders o ON o.id=d.order_id WHERE d.ma IN(SELECT value FROM json_each(?)) AND o.status='Chờ giao' AND o.created>=?
            AND (o.created>=? OR o.nguon='' AND NOT EXISTS(SELECT 1 FROM nguon_don n WHERE n.order_id=o.id)) GROUP BY 1,2,3""", (json.dumps(sorted(ma)), cong_ngay(hom_nay(), -NGAY_SANG), luc)):
        kq[r['ma'], r['mau_sac'], r['size']] = r['n']
    return kq


def xep(db):
    """(danh sách chờ của cả đội, tình hình số tồn). Mỗi lượt thêm: ban = số bán được (None: chưa rõ), duoc = số món đã chia cho khách này, truoc = mấy khách chờ cùng món đứng trước."""
    from .nguon import pk_ton  # muộn: chỉ dự án nối nơi bán mới có bảng tồn
    ds, th = _dang_cho(db), pk_ton.tinh_hinh(db)[0]
    ma = {w['ma'] for w in ds}
    ton = pk_ton.theo_loai(db, ma) if ds and th['co'] and not th['chua_nhap'] else {}
    giu, con, truoc = _da_giu(db, ma, th['luc']) if ton else {}, {}, {}
    for w in ds:
        k = _khoa(w)
        w['ban'], w['truoc'], w['duoc'] = ton.get(k), truoc.get(k, 0), 0
        if w['chan']:
            continue
        truoc[k] = w['truoc'] + 1
        con.setdefault(k, max((w['ban'] or 0) - giu.get(k, 0), 0))
        w['duoc'] = min(con[k], w['so_luong'])
        con[k] -= w['duoc']
    return ds, th


def cua_khach(db, cid):
    """Món khách này đang chờ, cho hồ sơ khách. Chưa tính tồn để hồ sơ mở nhanh."""
    if not co():
        return []
    return rows(db.execute(f"""SELECT w.id, w.ma, w.mau_sac, w.size, w.so_luong, w.ghi, w.created, w.goi_lan, w.goi_luc, COALESCE(NULLIF(s.ten,''),w.ma) ten
        FROM cho_hang w LEFT JOIN san_pham s ON s.ma=w.ma WHERE w.customer_id=? AND {CON_CHO} ORDER BY w.created, w.id LIMIT ?""", (cid, MOI_KHACH)))


def lay(db, wid):
    w = one(db.execute("SELECT w.*, COALESCE(NULLIF(s.ten,''),w.ma) ten FROM cho_hang w LEFT JOIN san_pham s ON s.ma=w.ma WHERE w.id=? AND w.tt='cho'", (wid,)))
    if not w:
        raise Loi('Khách này không còn trong danh sách chờ. Tải lại trang để xem mới nhất', 404)
    return w


# ---------- Ghi ----------
def _doc_mon(db, b):
    s = next((s for s in danh_muc(db) if s['ma'] == chuoi(b.get('ma'), 40)), None)
    if not s:
        raise Loi('Chọn sản phẩm đang bán')
    mon = {'ma': s['ma'], 'ten': s['ten'] or s['ma'], 'so_luong': doc_int(b.get('so_luong') or 1, 'Số lượng', 1, 100)}
    for k, ten in BT:
        v = chuoi(b.get(k), 40) if k in du_an.D['bien_the'] else ''
        if k in du_an.D['bien_the'] and s[k] and v not in s[k]:
            raise Loi(f"{mon['ten']} không có {ten} {v}" if v else f'Chọn {ten} khách cần')
        mon[k] = v
    return mon


def ghi_cho(db, c, b, uid):
    """Thêm món khách chờ. Khách đang chờ đúng món đó rồi thì sửa số lượng, ghi chú, giữ nguyên chỗ trong hàng."""
    chan = c['dnc'] or db.execute('SELECT 1 FROM chan_so WHERE phone=?', (c['phone'],)).fetchone()  # số từng từ chối mà hồ sơ vẫn mở
    if chan or c['status'] in rules.DUNG_HAN:
        raise Loi('Khách không muốn liên hệ nên không ghi chờ được' if chan else f"Khách đang để {c['status']}. Đổi trạng thái trước rồi ghi chờ")
    mon, chu = _doc_mon(db, b), chuoi(b.get('ghi'), 300)
    d, ten = {k: mon[k] for k in ('ma', 'mau_sac', 'size', 'so_luong')} | {'ghi': chu}, ten_mon(mon)
    cu = one(db.execute(f'SELECT w.*, ({CON_CHO}) con FROM cho_hang w WHERE w.customer_id=? AND w.ma=? AND w.mau_sac=? AND w.size=? AND w.tt=?', (c['id'], d['ma'], d['mau_sac'], d['size'], 'cho')))
    if cu and cu['con']:
        sua(db, 'cho_hang', cu['id'], {'so_luong': d['so_luong'], 'ghi': chu})
        if cu['so_luong'] != d['so_luong']:
            rules.ghi(db, c['id'], uid, 'ghi_chu', f"Sửa hàng khách chờ: {ten} x{d['so_luong']}")
        return cu['id'], True
    if cu:  # lần chờ trước đã mua xong, giờ khách chờ thêm: xếp lại từ cuối hàng
        sua(db, 'cho_hang', cu['id'], {'tt': 'xong'})
    if len(cua_khach(db, c['id'])) >= MOI_KHACH:
        raise Loi(f'Khách đang chờ {MOI_KHACH} món rồi. Bỏ bớt món khách không cần nữa')
    wid = chen(db, 'cho_hang', d | {'customer_id': c['id'], 'user_id': uid, 'created': bay_gio()})
    rules.ghi(db, c['id'], uid, 'ghi_chu', f"Khách chờ hàng về: {ten} x{d['so_luong']}" + (f'. {chu}' if chu else ''))
    return wid, False


def ghi_goi(db, w, kq, chu, uid):
    """kq: khong_nghe (giữ chỗ, đếm số lần gọi) | bo (khách không lấy nữa, nhường món cho người sau)."""
    ten = ten_mon(w)
    if kq == 'khong_nghe':
        sua(db, 'cho_hang', w['id'], {'goi_lan': w['goi_lan'] + 1, 'goi_luc': bay_gio()})
        cau = f"Gọi báo hàng về lần {w['goi_lan'] + 1}: {ten}, không nghe máy"
    elif kq == 'bo':
        sua(db, 'cho_hang', w['id'], {'tt': 'bo', 'bo_luc': bay_gio(), 'bo_ly_do': chu})
        cau = f'Khách không chờ {ten} nữa'
    else:
        raise Loi('Chọn kết quả cuộc gọi')
    rules.ghi(db, w['customer_id'], uid, 'ghi_chu', cau + (f'. {chu}' if chu else ''))
