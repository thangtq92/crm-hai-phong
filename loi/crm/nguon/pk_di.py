"""Nhà vận chuyển khai ở POS Cake và việc đi đơn từ CRM.

Luật giữ an toàn, vì gửi hai lần là hai vận đơn và khách nhận hai gói:
- Trước khi ra lệnh gửi luôn đọc đơn ở POS Cake: có mã vận đơn rồi thì thôi.
- pos_di.gui được ghi và lưu hẳn TRƯỚC khi ra lệnh gửi. Đã có gui thì mọi lần sau chỉ đọc, không ra lệnh nữa, kể cả khi máy tắt giữa chừng.
- gui chỉ được xóa khi biết chắc: POS Cake từ chối lệnh, hãng từ chối đơn, hoặc người dùng bấm gửi lại mà nhật ký ở POS Cake cho thấy chưa từng đẩy.
- Tiền thu hộ ở POS Cake phải đúng số CRM còn cần thu, lệch thì dừng.
- Không bao giờ đặt trạng thái đơn: từ bước Chờ chuyển hàng (9) POS Cake trừ kho, việc ấy để POS Cake tự làm.
"""
import json
import logging
import re
import threading
import time

from .. import core, rules
from ..core import Loi, bay_gio, bo_dau, chuoi, one, rows, sua
from . import cau_hinh, ghi_cau_hinh, lay_khoa, pancake as pc, pk_day

MA, TEN, NHIP = 'hang', 'Nhà vận chuyển', 3600
MA_LUU = 'pancake_hang'  # {luc, loi}: loi là lần bấm cập nhật gần nhất bị hỏng
MA_MAC = 'pancake_di'    # {id người dùng: {hang, tk}}
HAN = 90                 # giây tối đa cho một đơn
CHAC = 600               # sau từng này giây mới xét chuyện gửi lại một đơn chưa rõ kết quả
NHIP_MA = (5, 15, 30, 60, 180, 600, 1800, *[3600] * 24)  # giây giữa các lần hỏi lại mã vận đơn; hết thì chờ vòng kéo đơn mang mã về
NHIP_LOI = (30, 120, 600, 1800)  # đọc POS Cake hỏng trước khi gửi: thử lại
XA = 2 ** 40
KHONG_RO = '?'  # moc: trước lúc gửi không đọc được nhật ký, nên sau đó thấy lời từ chối cũng không biết của lần nào
DA_DI = (2, 3, 4, 5, 15, 16)
CHO_LAU = 'POS Cake chưa trả mã vận đơn. Mở đơn ở POS Cake xem hãng đã nhận chưa, đừng gửi thêm lần nữa'

# gui: lúc ra lệnh gửi (unix), 0 = chưa. lai = 1: người dùng bấm gửi lại. moc: lần hãng từ chối đã có từ trước, để không nhầm với lần này
core.SCHEMA += """
CREATE TABLE IF NOT EXISTS pos_hang(id TEXT PRIMARY KEY, ten TEXT NOT NULL DEFAULT '', tk TEXT NOT NULL DEFAULT '[]', thu_tu INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS pos_di(order_id INTEGER PRIMARY KEY, hang TEXT NOT NULL, tk TEXT NOT NULL DEFAULT '', tt TEXT NOT NULL DEFAULT 'cho', ma_vd TEXT NOT NULL DEFAULT '',
  lan INTEGER NOT NULL DEFAULT 0, hen INTEGER NOT NULL DEFAULT 0, loi TEXT NOT NULL DEFAULT '', nguoi INTEGER, luc TEXT NOT NULL DEFAULT '',
  gui INTEGER NOT NULL DEFAULT 0, lai INTEGER NOT NULL DEFAULT 0, moc TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS i_pos_di_tt ON pos_di(tt, hen);
"""


# ---------- Danh sách hãng ----------
def lay(goi, ch, tu=0, quet=False):
    ds = goi.get(f"/shops/{ch['shop']}/partners").get('data')
    if not isinstance(ds, list):
        raise pc.LoiPancake('POS Cake trả về danh sách nhà vận chuyển không đọc được')
    kq = {}
    for h in ds:
        if isinstance(h, dict) and h.get('id') is not None:
            k = chuoi(h['id'], 40)
            tk = [{'id': chuoi(t['id'], 40), 'ten': chuoi(t.get('name'), 100) or f"Tài khoản {t['id']}"} for t in h.get('accounts') or [] if isinstance(t, dict) and t.get('id') is not None]
            kq[k] = {'id': k, 'ten': chuoi(h.get('name'), 60) or f'Hãng {k}', 'tk': tk}
    return sorted(kq.values(), key=lambda h: not h['tk'])  # hãng đã nối tài khoản đứng trước


def ghi(db, ch, d):
    if d or not db.execute('SELECT 1 FROM pos_hang').fetchone():
        db.execute('DELETE FROM pos_hang')
        db.executemany('INSERT INTO pos_hang(id,ten,tk,thu_tu) VALUES(?,?,?,?)', [(h['id'], h['ten'], json.dumps(h['tk'], ensure_ascii=False), i) for i, h in enumerate(d)])
        ghi_cau_hinh(db, MA_LUU, {'luc': bay_gio()})
    else:
        raise pc.LoiPancake('POS Cake trả về danh sách nhà vận chuyển rỗng. CRM giữ danh sách cũ')


def ds_hang(db):
    return [{'id': r['id'], 'ten': r['ten'], 'tk': json.loads(r['tk'])} for r in db.execute('SELECT * FROM pos_hang ORDER BY thu_tu')]


def mac_dinh(db, uid, ds):
    """Hãng, tài khoản người này chọn lần trước; chưa có thì hãng dùng nhiều nhất trong 1000 đơn gần đây."""
    co, m = {h['id']: h for h in ds}, cau_hinh(db, MA_MAC).get(str(uid)) or {}
    h = co.get(m.get('hang'))
    if not h:
        m, ten = {}, {}
        for x in ds:
            ten.setdefault(bo_dau(x['ten']), x)
        dem = db.execute("""SELECT van_chuyen, COUNT(*) FROM (SELECT van_chuyen FROM orders WHERE van_chuyen<>'' ORDER BY id DESC LIMIT 1000) GROUP BY 1 ORDER BY 2 DESC""")
        h = next((ten[bo_dau(r[0])] for r in dem if bo_dau(r[0]) in ten), None)
        if not h:
            return {'hang': '', 'tk': ''}
    tk = [t['id'] for t in h['tk']]
    return {'hang': h['id'], 'tk': m['tk'] if m.get('tk') in tk else tk[0] if len(tk) == 1 else ''}


def nho_mac(db, uid, hang, tk):
    ghi_cau_hinh(db, MA_MAC, {**cau_hinh(db, MA_MAC), str(uid): {'hang': hang, 'tk': tk}})


def chon_hang(db, hang, tk):
    """Kiểm hãng và tài khoản người dùng chọn, trả (hãng, tài khoản)."""
    h = next((h for h in ds_hang(db) if h['id'] == hang), None)
    if not h:
        raise Loi('Chọn nhà vận chuyển')
    if not h['tk']:
        raise Loi(f"{h['ten']} chưa nối tài khoản ở POS Cake. Nối xong thì bấm cập nhật danh sách hãng")
    if hang not in CACH_GUI:
        raise Loi(f"CRM chưa gửi được sang {h['ten']}. Gửi đơn này ở POS Cake")
    ds = [t['id'] for t in h['tk']]
    if not tk and len(ds) == 1:
        tk = ds[0]
    if tk not in ds:
        raise Loi(f"Chọn tài khoản {h['ten']} để gửi")
    return hang, tk


# ---------- Xếp việc ----------
def don_o_pos(db, oid):
    """(shop, mã trên đường dẫn, system_id) của đơn ở POS Cake, None nếu chưa có. Mã trên đường dẫn là mã nhân viên nhìn thấy, theo tài liệu."""
    ds = db.execute('SELECT shop,so,ma_ngoai FROM nguon_don WHERE nguon=? AND shop=? AND order_id=?', (pc.NGUON, cau_hinh(db, pc.NGUON).get('shop', ''), oid)).fetchall()
    if len(ds) > 1:
        raise Loi('Đơn này ứng với hai đơn ở POS Cake. Đi đơn ở POS Cake để khỏi nhầm')
    return tuple(ds[0]) if ds and ds[0]['so'] else None


def _viec_day(db, oid):
    """Việc khác đang sửa đơn này ở POS Cake: đẩy đơn chưa xong, hoặc lệnh Đã xác nhận đang bay (đi đơn lúc này thì lệnh tới sau kéo đơn lùi bước)."""
    return one(db.execute("SELECT tt,loi FROM pos_day WHERE order_id=? AND tt<>'xong' UNION ALL SELECT tt,'' FROM pos_xn WHERE order_id=? AND tt='dang' LIMIT 1", (oid, oid)))


def kiem_don(db, o):
    """Đơn này có đi được không. Không thì ném Loi nói lý do."""
    if not pk_day.bat(db):
        raise Loi('Chưa bật đẩy đơn sang POS Cake')
    dung = cau_hinh(db, pk_day.MA_CH).get('dung')
    if dung:
        raise Loi(dung)
    if o['ma_vd']:
        raise Loi(f"Đã có mã vận đơn {o['ma_vd']}")
    if o['status'] != pc.CHO:
        raise Loi(f"Đơn đang \"{o['status']}\", chỉ gửi được đơn Chờ giao")
    if not o['so_luong']:
        raise Loi('Đơn chưa có món nào')
    if not core.chuan_sdt(o['phone']):
        raise Loi('Số điện thoại người nhận chưa đúng')
    if not o['address'].strip() or o['address'].startswith('(POS Cake'):
        raise Loi('Đơn chưa có địa chỉ giao')
    from .. import don_chan  # muộn để khỏi vòng
    don_chan.kiem(db, o['id'])
    day, r = _viec_day(db, o['id']), one(db.execute('SELECT * FROM pos_di WHERE order_id=?', (o['id'],)))
    if day and day['tt'] == 'loi':
        raise Loi('Đơn chưa đẩy xong sang POS Cake' + (f": {day['loi']}" if day['loi'] else ''))
    if not day and not don_o_pos(db, o['id']):
        raise Loi('Đơn chưa có ở POS Cake')
    if db.execute("SELECT 1 FROM don_pos WHERE order_id=? AND san<>''", (o['id'],)).fetchone():
        raise Loi('Đơn sàn thương mại điện tử, chuẩn bị hàng ở POS Cake')
    if r and r['tt'] in ('cho', 'dang'):
        raise Loi('Đơn đang được gửi')
    if r and r['tt'] == 'cho_ma' and time.time() - r['gui'] < CHAC:
        raise Loi('Đã gửi, đang chờ mã vận đơn')


def xep_di(db, oid, uid, hang, tk):
    """Gọi trong giao dịch đang mở. Sau khi lưu thì gọi danh_thuc()."""
    o = one(db.execute('SELECT * FROM orders WHERE id=?', (oid,)))
    if not o:
        raise Loi('Không tìm thấy đơn hàng', 404)
    kiem_don(db, o)
    hang, tk = chon_hang(db, hang, tk)
    from .. import don_chan
    don_chan.qua_cua(db, oid, uid)
    cu = one(db.execute('SELECT tt,gui,moc FROM pos_di WHERE order_id=?', (oid,)))
    gui = cu['gui'] if cu and cu['tt'] != 'xong' else 0
    db.execute('INSERT OR REPLACE INTO pos_di(order_id,hang,tk,tt,nguoi,luc,gui,lai,moc) VALUES(?,?,?,?,?,?,?,?,?)', (oid, hang, tk, 'cho', uid, bay_gio(), gui, int(gui > 0), cu['moc'] if gui else ''))


def dang_di(db, oid):
    """Lời báo nếu đơn đang gửi hoặc đã ra lệnh gửi cho hãng (nơi sửa, hủy đơn hỏi trước khi làm). '' là không vướng."""
    r = db.execute("SELECT tt,gui FROM pos_di WHERE order_id=? AND (tt='dang' OR (gui>0 AND tt<>'xong'))", (oid,)).fetchone()
    return 'Đơn đang được gửi cho hãng vận chuyển, chờ có kết quả rồi sửa' if r else ''


# ---------- Nói chuyện với POS Cake ----------
# Ô mà web POS Cake gửi khi tích "Tự động gửi đơn hàng sang hãng". Tài liệu API không ghi; arrange_shipment trong tài liệu chỉ dành cho đơn sàn.
# Dịch vụ, người trả phí lấy đúng theo cách cửa hàng vẫn gửi trên web: shop trả phí cho hãng, hãng tới lấy hàng.
CACH_GUI = {
    '3': {'is_send_to_vtp': True, 'service_vtp': 'VSL7', 'is_free_ship_vtp': True, 'pickup_date_vtp': '', 'pickup_code_vtp': '', 'extra_services_vtp': []},
    '15': {'is_send_to_jnt': True, 'service_jnt': 'EXPRESS', 'goods_type_jnt': 'goods', 'payment_jnt': 'PP_PM', 'is_drop_off_jnt': False, 'signpart_jnt': True}}


def ra_lenh_gui(goi, v, don):
    """Lệnh tạo vận đơn thật. Hãng từ chối thì POS Cake vẫn trả thành công, lý do nằm ở extra_error. Không được đặt status ở đây."""
    d = goi.gui('PUT', f"/shops/{v['shop']}/orders/{v['so']}", {**pk_day.tien_kem(don), 'partner': {'partner_id': _so_id(v['hang'])}, 'shop_partner_id': _so_id(v['tk']), 'dont_sync_with_snappy': True, **CACH_GUI[v['hang']]})
    loi = next((x for x in (d.get('extra_error'), (d.get('data') or {}).get('extra_error') if isinstance(d.get('data'), dict) else None) if x), None)
    if loi:
        chu = chuoi(loi.get('message') if isinstance(loi, dict) else loi, 200)
        raise pc.LoiPancake('Hãng từ chối: ' + (re.sub(r'\+?\d[\d .\-]{6,}\d', '...', chu) or 'không rõ lý do'))


def _so_id(v):
    return int(v) if v.isdigit() else v


def chon_hang_pos(goi, shop, so, hang, tk, don):
    """Ghi hãng và tài khoản vào đơn, kèm tiền đang có của đơn (xem pk_day.tien_kem)."""
    goi.gui('PUT', f'/shops/{shop}/orders/{so}', {**pk_day.tien_kem(don), 'partner': {'partner_id': _so_id(hang)}, 'shop_partner_id': _so_id(tk)})


def _doc(goi, v):
    o = goi.get(f"/shops/{v['shop']}/orders/{v['so']}")
    o = o['data'] if isinstance(o.get('data'), dict) else o  # tài liệu ghi đơn trả về để trần, không bọc trong data
    if not isinstance(o, dict) or o.get('status') is None:
        raise pc.LoiPancake('POS Cake trả về đơn không đọc được')
    if str(o.get('system_id') or v['ma']) != v['ma']:
        raise _Xong(tt='loi', loi='Mã đơn ở POS Cake nay là của đơn khác. Bấm lấy đơn về rồi gửi lại')
    return o


def _vc(o):
    return o['partner'] if isinstance(o.get('partner'), dict) else {}


def _nhat_ky(goi, v):
    """Lần hãng từ chối gần nhất và việc đã từng đẩy, từ nhật ký của POS Cake. None nếu khóa không xem được."""
    try:
        d = goi.get(f"/shops/{v['shop']}/orders/{v['ma']}/carrier_push_log").get('data')  # chỉ nhận số nội bộ: đơn CRM gửi sang có mã riêng, gọi bằng mã đó thì POS Cake báo không có
    except pc.LoiPancake:
        return None
    return d if isinstance(d, dict) else None


def _cuoi(nk):
    r = (nk or {}).get('last_response')
    return r if isinstance(r, dict) else None


def _hong(nk):
    """Phản hồi cuối của hãng, nếu đó là lời từ chối. Có hãng trả mã 200 kèm success = false. Không đọc ra là từ chối thì thà chờ mã còn hơn báo lỗi rồi bị gửi lại."""
    r = _cuoi(nk)
    if not r or r.get('superseded'):
        return None
    return r if pc.so(r.get('status_code')) >= 400 or re.search(r'"?(?:code|status|status_code)"?\s*(?:=>|:)\s*"?[45]\d\d\b|"?success"?\s*(?:=>|:)\s*false', str(r.get('raw') or '')) else None


def _dau(r):
    return f"{r.get('at') or ''}|{chuoi(r.get('raw'), 200)}" if r else ''


def _ly_do(r):
    m = re.search(r'"?(?:message|msg|error|reason)"?\s*(?:=>|:)\s*"([^"]{1,200})', str(r.get('raw') or ''))
    return 'Hãng từ chối: ' + (re.sub(r'\+?\d[\d .\-]{6,}\d', '...', m[1]) if m else f"mã {r.get('status_code') or 'không rõ'}")


def _tu_choi(v, nk):
    """Lý do hãng từ chối chính lần gửi này, '' nếu chưa thấy. Lời từ chối giống hệt lần trước thì đợi vài phút mới tin, phòng khi nhật ký chưa kịp đổi."""
    r = _hong(nk)
    if not r or v['moc'] == KHONG_RO or (_dau(r) == v['moc'] and (r.get('at') or time.time() - v['gui'] < 300)):
        return ''
    return _ly_do(r)


# ---------- Gửi một đơn ----------
class _Xong(Exception):
    """Kết quả của lượt này: các ô của pos_di cần ghi. van_chuyen đi kèm khi có mã."""
    def __init__(self, **d):
        super().__init__()
        self.d = d


_mot = threading.Lock()


def _nhan(oid):
    """Nhận việc. None nếu không còn gì để làm lúc này."""
    with pc._ghi() as db:
        r = one(db.execute("SELECT * FROM pos_di WHERE order_id=? AND tt IN('cho','dang','cho_ma')", (oid,)))
        if not r:
            return None
        o = one(db.execute('SELECT status FROM orders WHERE id=?', (oid,)))
        if not o:
            db.execute('DELETE FROM pos_di WHERE order_id=?', (oid,))
            return None
        dat = lambda **d: db.execute(f"UPDATE pos_di SET {','.join(k + '=?' for k in d)} WHERE order_id=?", [*d.values(), oid])
        if not r['gui']:
            day = _viec_day(db, oid)
            if o['status'] != pc.CHO or (day and day['tt'] == 'loi'):
                dat(tt='loi', luc=bay_gio(), loi=f"Đơn đã chuyển sang \"{o['status']}\"" if o['status'] != pc.CHO else 'Đơn chưa đẩy xong sang POS Cake' + (f": {day['loi']}" if day['loi'] else ''))
                return None
            if day:
                dat(tt='cho', hen=int(time.time()) + 3)
                return None
        try:
            noi, loi = don_o_pos(db, oid), 'Đơn chưa có ở POS Cake'
        except Loi as e:
            noi, loi = None, e.msg
        if not noi or not lay_khoa(pc.NGUON):
            dat(tt='loi', luc=bay_gio(), loi=loi if not noi else 'Chưa có khóa API của POS Cake')
            return None
        if not r['gui']:
            dat(tt='dang')
        return {**r, 'shop': noi[0], 'so': noi[1], 'ma': noi[2], 'tien_te': cau_hinh(db, pc.NGUON).get('tien_te') or 'VND'}


def _kiem_thu_ho(db, v, o):
    """Tiền hãng sẽ thu của khách phải đúng số CRM còn cần thu. Lệch thì không gửi: khách đã chuyển khoản mà còn bị thu hộ là trả tiền hai lần."""
    d = one(db.execute('SELECT total,pay,paid_at FROM orders WHERE id=?', (v['order_id'],)))
    te = chuoi(o.get('order_currency'), 10) or cau_hinh(db, pc.NGUON).get('tien_te') or 'VND'
    if not d or te not in pc.TIEN_TE or o.get('cod') is None:
        raise _Xong(tt='loi', loi='Không đọc được tiền thu hộ của đơn ở POS Cake, CRM chưa gửi')
    nhan = pc.TIEN_TE[te]
    co = pc.so(o['cod']) * nhan
    can = max(d['total'] - pc._tien(o, nhan)[4], 0) if d['pay'] == 'COD' and not d['paid_at'] else 0  # [4]: phần khách đã trả trước ghi ở POS Cake
    if co != can:
        lam = 'Khách chuyển khoản xong thì bấm Đã thu tiền rồi gửi lại' if d['pay'] != 'COD' and not d['paid_at'] else 'Sửa cho khớp rồi gửi lại'
        raise _Xong(tt='loi', loi=f'Tiền thu hộ ở POS Cake là {core.tien(co)}, CRM cần thu {core.tien(can)}. {lam}')


def _giu_cho(v, moc, don=None):
    """don: đơn vừa đọc ở POS Cake, để so tiền thu hộ lần cuối; None khi POS Cake đã đẩy rồi, chỉ còn theo dõi. Ghi hẳn dấu đã ra lệnh gửi, ngay trước khi ra lệnh. Trong lúc chọn hãng có người vừa sửa, hủy đơn hay tắt đẩy thì dừng lại."""
    with pc._ghi() as db:
        o = db.execute('SELECT status FROM orders WHERE id=?', (v['order_id'],)).fetchone()
        if not o or o[0] != pc.CHO:
            raise _Xong(tt='loi', loi='Đơn không còn ở bước Chờ giao, CRM đã dừng gửi')
        if not pk_day.bat(db):
            raise _Xong(tt='loi', loi='Đã tắt đẩy đơn sang POS Cake')
        if _viec_day(db, v['order_id']):
            raise _Xong(tt='cho', hen=int(time.time()) + 3)
        if don:
            _kiem_thu_ho(db, v, don)
        v.update(gui=int(time.time()), lan=0, moc=moc)
        db.execute('UPDATE pos_di SET gui=?,lan=0,lai=0,moc=? WHERE order_id=?', (v['gui'], moc, v['order_id']))


def _bo_dau(v):
    """Biết chắc lần trước chưa tới hãng."""
    v['gui'] = 0
    with pc._ghi() as db:
        db.execute('UPDATE pos_di SET gui=0 WHERE order_id=?', (v['order_id'],))


def _xet(o):
    """Đơn ở POS Cake đã có kết quả thì kết thúc lượt."""
    tt, vc = pc.so(o['status']), _vc(o)
    if tt in (6, 7):
        raise _Xong(tt='loi', loi='Đơn đã hủy ở POS Cake')
    if pc.ma_vd(vc):
        raise _Xong(tt='xong', loi='', ma_vd=pc.ma_vd(vc), van_chuyen=chuoi(vc.get('partner_name'), 60), **({'hang': str(vc['partner_id'])} if vc.get('partner_id') else {}))
    if tt in DA_DI:
        raise _Xong(tt='loi', loi='POS Cake ghi đơn đã gửi hàng nhưng không có mã vận đơn. Kiểm lại ở POS Cake')


def _dung_hang(o, v, sau=False):
    """Đơn ở POS Cake đang mang đúng hãng, tài khoản đã chọn. sau=True: vừa ghi xong, POS Cake không trả tài khoản thì chấp nhận."""
    tk = o.get('shop_partner_id') or _vc(o).get('shop_partner_id')
    return str(_vc(o).get('partner_id') or '') == v['hang'] and (str(tk) == v['tk'] if tk else sau)


def _cho_ma(goi, v):
    loi = _tu_choi(v, _nhat_ky(goi, v))
    if loi:
        raise _Xong(tt='loi', loi=loi, gui=0, moc='')
    n = v['lan']
    raise _Xong(tt='cho_ma', lan=n + 1, lai=0, hen=int(time.time()) + NHIP_MA[n] if n < len(NHIP_MA) else XA, loi=CHO_LAU if n >= 5 or time.time() - v['gui'] > CHAC else '')


def _chua_he_gui(o, v, nk):
    """Người dùng bấm gửi lại một đơn chưa rõ kết quả: chỉ gửi lại khi đủ lâu và nhật ký POS Cake cho thấy chưa đẩy cho hãng lần nào sau đó."""
    return nk is not None and time.time() - v['gui'] > CHAC and not _vc(o).get('system_created') and not nk.get('request_sent') and _dau(_cuoi(nk)) == v['moc']


def _lam(goi, v):
    """Luôn kết thúc bằng _Xong hoặc LoiPancake."""
    o = _doc(goi, v)
    _xet(o)
    if v['gui']:
        if not v['lai']:
            _cho_ma(goi, v)
        nk = _nhat_ky(goi, v)
        if not _tu_choi(v, nk) and not _chua_he_gui(o, v, nk):
            _cho_ma(goi, v)
        _bo_dau(v)
    nk, cu_day = _nhat_ky(goi, v), bool(_vc(o).get('system_created'))
    moc = KHONG_RO if nk is None else _dau(_cuoi(nk))
    if cu_day and not _hong(nk):  # có người vừa đẩy ở POS Cake, hãng chưa trả mã
        _giu_cho(v, moc)
        _cho_ma(goi, v)
    o = _doc(goi, v)  # lệnh sửa phải kèm phí giao, giảm giá: đọc lại ngay trước khi gửi để không đè số người ta vừa đổi
    _xet(o)
    if _vc(o).get('system_created') and not cu_day:  # có người vừa đẩy trong lúc đọc nhật ký
        _giu_cho(v, moc)
        _cho_ma(goi, v)
    with core.LOCK:
        _kiem_thu_ho(core.db(), v, o)  # trước cả lúc chọn hãng, phòng khi chọn hãng là POS Cake đẩy luôn
    if not _dung_hang(o, v) or pc.so(o.get('total_discount')) > 0:  # đơn giảm giá đặt trên web: ghi lại hãng một lần để thấy POS Cake có đổi tiền không, trước khi gửi thật
        mo_ho, truoc = False, o
        pk_day.nho_tien(v['order_id'], o, v['tien_te'])
        try:
            chon_hang_pos(goi, v['shop'], v['so'], v['hang'], v['tk'], o)
        except pc.LoiPancake as e:
            if not e.mo_ho:
                if e.tam:  # gọi quá nhanh: chưa nhận gì, lát nữa làm lại
                    raise
                raise _Xong(tt='loi', loi=e.msg)
            mo_ho = True
        nk = _nhat_ky(goi, v)  # trước lần đọc đơn: số tiền dùng cho lệnh gửi hãng phải là số mới nhất
        o = _doc(goi, v)
        _xet(o)  # có thể chỉ chọn hãng là POS Cake đã đẩy luôn
        if not _dung_hang(o, v, True):
            if mo_ho:  # ghi lại hãng lần nữa không sinh thêm vận đơn
                raise pc.LoiPancake('POS Cake chưa ghi được nhà vận chuyển')
            raise _Xong(tt='loi', loi='POS Cake không nhận nhà vận chuyển hoặc tài khoản đã chọn')
        if not _vc(o).get('system_created'):
            try:
                o = pk_day.giu_tien(goi, v['shop'], v['so'], truoc, o, v['tien_te'])
                pk_day.quen_tien(v['order_id'])
            except (Loi, pc.KhongNhan) as e:
                raise _Xong(tt='loi', loi=str(getattr(e, 'msg', e)))
        if moc != KHONG_RO and _hong(nk) and _dau(_hong(nk)) != moc:
            raise _Xong(tt='loi', loi=_ly_do(_hong(nk)))
    tu_choi, da_day = None, lambda: _vc(o).get('system_created') and not cu_day
    _giu_cho(v, moc, None if da_day() else o)
    if not da_day():
        try:
            ra_lenh_gui(goi, v, o)
        except pc.LoiPancake as e:
            tu_choi = None if e.mo_ho else e
    o = _doc(goi, v)
    _xet(o)
    if tu_choi and not da_day():
        if tu_choi.tam:
            _bo_dau(v)
            raise tu_choi
        raise _Xong(tt='loi', loi=tu_choi.msg, gui=0, moc='')
    _cho_ma(goi, v)


def _ket(v, d):
    vc = d.pop('van_chuyen', '')
    with pc._ghi() as db:
        d['luc'] = bay_gio()
        db.execute(f"UPDATE pos_di SET {','.join(k + '=?' for k in d)} WHERE order_id=?", [*d.values(), v['order_id']])
        o = one(db.execute('SELECT * FROM orders WHERE id=?', (v['order_id'],)))
        if d['tt'] != 'xong' or not o:
            return
        r = db.execute('SELECT ten FROM pos_hang WHERE id=?', (d.get('hang', v['hang']),)).fetchone()
        vc = vc or (r[0] if r else '')
        moi = {k: x for k, x in (('ma_vd', d['ma_vd']), ('van_chuyen', vc)) if x and x != o[k]}
        sua(db, 'orders', o['id'], moi)
        if 'ma_vd' in moi:
            rules.ghi(db, o['customer_id'], v['nguoi'], 'don', f"Đơn #{o['id']}: gửi {vc or 'nhà vận chuyển'}, mã vận đơn {d['ma_vd']}", o['status'])


def gui_di(oid):
    """Làm một việc đi đơn: gửi, hoặc chỉ hỏi lại mã nếu đã gửi. Mạng gọi ngoài khóa."""
    with _mot:
        v = _nhan(oid)
        if not v:
            return
        try:
            _lam(pc.Goi(lay_khoa(pc.NGUON), HAN), v)
        except _Xong as e:
            d = e.d
        except pc.LoiPancake as e:
            d = _tam(v, e.msg, e.khoa)
        except Exception as e:  # không ghi nội dung lỗi, có thể kèm dữ liệu khách
            logging.error('Đi đơn: đơn #%s hỏng (%s)', oid, type(e).__name__)
            d = _tam(v, 'CRM gặp lỗi khi gửi đơn này')
        _ket(v, d)


def _tam(v, msg, khoa=False):
    """Hỏng giữa chừng. Đã ra lệnh gửi thì chỉ còn chờ mã; chưa thì thử lại vài lần rồi báo lỗi."""
    n, nay = v['lan'], int(time.time())
    if v['gui']:
        return {'tt': 'cho_ma', 'lan': n + 1, 'hen': nay + NHIP_MA[n] if n < len(NHIP_MA) else XA, 'loi': msg}
    if khoa or n >= len(NHIP_LOI):
        return {'tt': 'loi', 'loi': msg.replace('. CRM sẽ tự thử lại sau', '')}
    return {'tt': 'cho', 'lan': n + 1, 'hen': nay + NHIP_LOI[n], 'loi': msg}


# ---------- Cho màn hình ----------
def tinh_hinh(db, ids):
    """Tình hình đi đơn. Vòng kéo mang mã vận đơn về trước thì tính là xong."""
    kq = rows(db.execute("""SELECT d.order_id id, d.tt, d.hang, COALESCE(NULLIF(h.ten,''),o.van_chuyen) hang_ten, d.ma_vd, d.loi, d.luc, o.ma_vd o_vd, o.status FROM json_each(?) i
        JOIN pos_di d ON d.order_id=i.value JOIN orders o ON o.id=d.order_id LEFT JOIN pos_hang h ON h.id=d.hang""", (json.dumps(ids),)))
    for r in kq:
        vd, tt = r.pop('o_vd'), r.pop('status')
        if vd and tt != pc.HUY:
            r.update(tt='xong', ma_vd=vd, loi='')
    return kq


def kem(db, ds):
    if ds and pk_day.cho_phep():
        co = {r['id']: {k: r[k] for k in ('tt', 'hang_ten', 'loi', 'ma_vd')} for r in tinh_hinh(db, [d['id'] for d in ds])}
        for d in ds:
            if d['id'] in co:
                d['di'] = co[d['id']]


# ---------- Vòng nền ----------
_thuc = threading.Event()


def danh_thuc():
    _thuc.set()


def _don_dep(db, dau):
    """dau=True: lượt đầu sau khi mở phần mềm, việc đang dở của lần chạy trước được làm tiếp (gui còn nguyên nên không gửi hai lần)."""
    if dau:
        db.execute("UPDATE pos_di SET tt='cho', hen=0 WHERE tt='dang'")
    db.execute(f"""UPDATE pos_di SET tt='xong', loi='', ma_vd=(SELECT ma_vd FROM orders WHERE id=order_id)
        WHERE tt<>'xong' AND EXISTS(SELECT 1 FROM orders WHERE id=order_id AND ma_vd<>'' AND status<>'{pc.HUY}')""")
    bat = pk_day.bat(db)
    if not bat:  # để lại thì lúc bật lại đơn cũ bỗng tự đi
        db.execute("UPDATE pos_di SET tt='loi', loi='Đã tắt đẩy đơn sang POS Cake' WHERE tt IN('cho','dang') AND gui=0")
    return bat


def vong_lap():
    if not pk_day.cho_phep():
        return
    cho, dau = 3, True
    while True:
        _thuc.wait(cho)
        _thuc.clear()
        cho = 60
        if core._db is None:  # phần mềm chưa mở xong dữ liệu
            cho = 2
            continue
        dk = "tt IN('cho','dang','cho_ma')"
        try:
            with pc._ghi() as db:
                bat = _don_dep(db, dau)
                dau = False
                ds = [r[0] for r in db.execute(f'SELECT order_id FROM pos_di WHERE hen<=? AND {dk} ORDER BY hen, luc, order_id', (int(time.time()),))] if bat else []
            for oid in ds:
                gui_di(oid)
            if bat:
                with core.doc() as db:
                    n = db.execute(f'SELECT MIN(hen) FROM pos_di WHERE {dk}').fetchone()[0]
                if n is not None:
                    cho = min(max(n - time.time(), .5), 60)
        except Exception as e:
            logging.error('Đi đơn: vòng gửi gặp lỗi (%s)', type(e).__name__)
