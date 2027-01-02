"""Chăm sau mua, mức 1: CRM chọn khách tới mốc và soạn sẵn tin, người tự chép gửi rồi bấm đã gửi. Ở đây không có đường nào gửi tin ra ngoài.

Mốc: hàng dùng hết (dự án không bán theo size) thì trước ngày dự kiến hết TRUOC ngày; hàng mặc thì đúng mốc mời mua lại đã chọn ở Quy trình chăm lại,
chưa chọn thì không đoán. Khách nằm trong danh sách CUA_SO ngày kể từ mốc, quá thì thôi.
Nhóm so sánh: 10% khách chọn theo mã băm của mã khách, nên ngẫu nhiên mà lần nào tính cũng ra đúng những khách đó. Nhóm này không vào danh sách.
Mỗi lượt mua của khách tới mốc được ghi một dòng ở sm_dot, cả hai nhóm như nhau. Sau DO_NGAY ngày đếm ai đã mua lại. Nhóm có nhắn tính đủ mọi khách
vào danh sách, kể cả khách chưa ai nhắn: chỉ đếm khách được nhắn thì người gửi đã chọn khách dễ mua, so sẽ sai."""
import hashlib

from . import core, du_an, ho_so, quy_trinh, rules
from .core import Loi, bay_gio, chen, cong_ngay, hom_nay, rows
from .doanh_so import MUA
from .khach_cu import GOI_DUOC, NGAY_MUA, NGHI_GOI

TRUOC, CUA_SO = 5, 14
TOI_DA, THANG = 2, 31     # mỗi khách tối đa ngần này tin trong ngần này ngày; 31 để tháng dài cũng không quá
PHAN_SO_SANH = 10         # phần trăm khách để riêng
DO_NGAY, XEM_LAI, DU = 30, 180, 30  # đo mua lại trong 30 ngày, của khách tới mốc 180 ngày qua; mỗi nhóm đủ 30 khách mới so
IT_MUA = 5                # nhóm so sánh phải chờ được ít nhất ngần này khách mua lại thì phép so mới có nghĩa
HANG_MAC = 'size' in du_an.D['bien_the']
CO_CHAT = 'chat' in du_an.D['ket_noi']
TIN_HET = 'Em chào chị [Tên KH], em [Tên Sale] bên [Dự án] ạ. Sản phẩm chị đang dùng chắc cũng sắp hết rồi. Chị còn dùng được khoảng mấy ngày nữa ạ? Chị cần lấy thêm thì nhắn em nhé.'
TIN_MAC = 'Em chào chị [Tên KH], em [Tên Sale] bên [Dự án] ạ. Đồ lần trước chị mặc vẫn ưng chứ ạ? Chị cần thêm thì nhắn em, em chọn vài mẫu hợp với chị gửi chị xem nhé.'

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS sm_dot(customer_id INTEGER NOT NULL, nhan TEXT NOT NULL, so_sanh INTEGER NOT NULL, vao TEXT NOT NULL, PRIMARY KEY(customer_id, nhan)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS sm_tin(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, user_id INTEGER, luc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS sm_dot_vao ON sm_dot(vao);
CREATE INDEX IF NOT EXISTS sm_tin_kh ON sm_tin(customer_id, luc);
CREATE TRIGGER IF NOT EXISTS sm_xoa_khach AFTER DELETE ON customers BEGIN DELETE FROM sm_dot WHERE customer_id=OLD.id; DELETE FROM sm_tin WHERE customer_id=OLD.id; END;
"""


def la_so_sanh(cid):
    return int(hashlib.sha256(f'sau-mua:{du_an.MA}:{cid}'.encode()).hexdigest()[:8], 16) % 100 < PHAN_SO_SANH


def moc():
    """Mốc mời mua lại của hàng mặc, None nếu dự án chưa chọn. Hàng dùng hết thì không dùng tới."""
    return quy_trinh.mua_lai_da_chon()


def _toi_moc(db, cid=None):
    """Khách đang tới mốc và liên hệ được: các cột của khách, toi (ngày tới mốc), nhan (ngày nhận hàng), co (đã ghi sm_dot), so_tin, tin_cuoi."""
    nay, rieng = hom_nay(), '' if cid is None else ' AND customer_id=?'
    if HANG_MAC:
        n = moc()
        if n is None:
            return []
        toi, khoang, ts = f"date(m.nhan,'+{n:d} days')", 'm.nhan BETWEEN ? AND ?', [cong_ngay(nay, 1 - CUA_SO - n), cong_ngay(nay, -n)]
    else:
        toi, khoang, ts = f"date(c.runout,'-{TRUOC} days')", 'c.runout BETWEEN ? AND ?', [cong_ngay(nay, 1 - CUA_SO + TRUOC), cong_ngay(nay, TRUOC)]
    het = '' if HANG_MAC else f" AND NOT EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND {MUA} AND o.created>=date(c.runout,'-{TRUOC} days'))"
    chat = ' AND c.phone NOT IN(SELECT sdt FROM chat_hoi WHERE shop_luc>=?)' if CO_CHAT else ''
    nghi, mot = cong_ngay(nay, -NGHI_GOI), [] if cid is None else [cid]
    # GOI_DUOC đã bỏ khách từ chối, dừng chăm, còn đơn đang đi (tức đã mua lại), đang có sự cố, vừa liên hệ. Đơn mua lại đã giao thì ngày nhận tự dời
    ds = rows(db.execute(f"""SELECT c.*, {toi} toi, m.nhan, EXISTS(SELECT 1 FROM sm_dot d WHERE d.customer_id=c.id AND d.nhan=m.nhan) co,
          (SELECT COUNT(*) FROM sm_tin t WHERE t.customer_id=c.id AND t.luc>=?) so_tin, COALESCE((SELECT MAX(t.luc) FROM sm_tin t WHERE t.customer_id=c.id),'') tin_cuoi
        FROM customers c JOIN (SELECT customer_id, MAX({NGAY_MUA}) nhan FROM orders WHERE status='Giao thành công' AND loai='Bán'{rieng} GROUP BY 1) m ON m.customer_id=c.id
        WHERE {khoang} AND {GOI_DUOC} AND c.status<>'Khiếu nại' AND c.consent<>'Từ chối' AND c.phone NOT IN(SELECT phone FROM chan_so){het}{chat}
        ORDER BY toi, c.id""", [cong_ngay(nay, 1 - THANG), *mot, *ts, nghi, *([nghi] if CO_CHAT else [])]))
    return [r for r in ds if not rules.tam_dung_ban(r)]  # luật riêng của dự án chưa cho tư vấn mua thì cũng không mời mua lại


def _nhan_duoc(r):
    return not la_so_sanh(r['id']) and r['so_tin'] < TOI_DA and r['tin_cuoi'] < cong_ngay(hom_nay(), -NGHI_GOI)


def _ghi_dot(db, ds):
    core.ghi_kem(db, [('INSERT OR IGNORE INTO sm_dot(customer_id,nhan,so_sanh,vao) VALUES(?,?,?,?)', (r['id'], r['nhan'], int(la_so_sanh(r['id'])), hom_nay())) for r in ds if not r['co']])


def _tin():
    return (quy_trinh.loi_nhan('cskh').get(moc()) or TIN_MAC) if HANG_MAC else TIN_HET


def danh_sach(db, cua, trang, moi):
    """Một trang khách nên nhắn. cua = mã nhân viên, chỉ lấy khách người đó phụ trách; None là cả đội."""
    du = _toi_moc(db)
    _ghi_dot(db, du)
    ds = [r for r in du if (cua is None or r['owner_id'] == cua) and _nhan_duoc(r)]
    trang = min(trang, max(1, -(-len(ds) // moi)))
    lay = {r['id']: r for r in ds[(trang - 1) * moi:trang * moi]}
    ct = {r['id']: r for r in rows(db.execute(f"""SELECT c.*, (SELECT o.hang FROM orders o WHERE o.customer_id=c.id AND o.status='Giao thành công' AND o.loai='Bán'
            ORDER BY {NGAY_MUA} DESC, o.id DESC LIMIT 1) lan_truoc FROM customers c WHERE c.id IN({','.join('?' * len(lay))})""", list(lay)))}
    o = [t['khoa'] for t in du_an.TRUONG]
    return {'kieu': 'mac' if HANG_MAC else 'het', 'moc': moc() if HANG_MAC else None, 'mac_dinh': quy_trinh.mua_lai() if HANG_MAC else None, 'tin': _tin(), 'tong': len(ds), 'trang': trang,
            'ds': [{**{k: ct[i][k] for k in ('id', 'name', 'phone', 'xung_ho', 'anh', 'owner_id', 'runout', 'wish', 'current_product', 'solution', 'lan_truoc')}, 'o': ho_so.giai({k: ct[i][k] for k in o}),
                    'toi': r['toi'], 'nhan': r['nhan'], 'so_tin': r['so_tin']} for i, r in lay.items()]}


def da_gui(db, c, uid):
    """Người vừa tự gửi tin cho khách c bấm đã gửi: tính một tin. Xét lại từ đầu, vì từ lúc mở danh sách khách có thể đã mua hoặc đã có người nhắn."""
    r = next(iter(_toi_moc(db, c['id'])), None)
    if not r or not _nhan_duoc(r):
        raise Loi('Khách này không còn trong danh sách cần nhắn: vừa có người liên hệ, đã mua lại hoặc đã đủ số tin', 409)
    _ghi_dot(db, [r])
    chen(db, 'sm_tin', dict(customer_id=c['id'], user_id=uid, luc=bay_gio()))
    rules.ghi(db, c['id'], uid, 'he_thong', 'Đã nhắn tin chăm sau mua')
    rules.xong_nhac_mua(db, c, uid, 'Đã nhắn ở Chăm sau mua')


# ---------- So với nhóm không nhắn ----------
def so_sanh(db):
    """{ket: 'chua_du'|'it_nhan'|'chua_ro'|'hon'|'kem', nhan: [khách, mua lại, đã nhắn], rieng: [khách, mua lại]}. Chỉ tính khách đã qua đủ DO_NGAY ngày."""
    nay, den = hom_nay(), f"date(d.vao,'+{DO_NGAY} days')"
    so = {r[0]: r[1:] for r in map(tuple, db.execute(f"""SELECT d.so_sanh, COUNT(*),
          SUM(EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=d.customer_id AND {MUA} AND o.created>=d.vao AND o.created<{den})),
          SUM(EXISTS(SELECT 1 FROM sm_tin t WHERE t.customer_id=d.customer_id AND t.luc>=d.vao AND t.luc<{den}))
        FROM sm_dot d WHERE d.vao BETWEEN ? AND ? GROUP BY 1""", (cong_ngay(nay, -XEM_LAI), cong_ngay(nay, -DO_NGAY))))}
    a, b = so.get(0, (0, 0, 0)), so.get(1, (0, 0, 0))
    return {'ket': ket_luan(a, b), 'nhan': list(a), 'rieng': list(b[:2]), 'du': DU, 'ngay': DO_NGAY}


def ket_luan(a, b):
    """a = (khách, mua lại, đã nhắn) của nhóm có nhắn, b = của nhóm để riêng. Chênh trong mức dao động tình cờ thì nói chưa rõ."""
    p = (a[1] + b[1]) / ((a[0] + b[0]) or 1)
    if min(a[0], b[0]) < DU or p * b[0] < IT_MUA:
        return 'chua_du'
    if a[2] * 2 < a[0]:
        return 'it_nhan'
    lech, sai = a[1] / a[0] - b[1] / b[0], (p * (1 - p) * (1 / a[0] + 1 / b[0])) ** .5
    return 'chua_ro' if abs(lech) < 1.96 * sai or not sai else 'hon' if lech > 0 else 'kem'
