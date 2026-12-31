"""Đẩy đơn từ CRM sang POS Cake: hàng đợi, chống trùng, so hai bên. Chỉ chạy khi dự án cho phép và quản lý đã bật.

Giữ mỗi đơn đúng một bản ở mỗi bên:
- Mỗi đơn CRM có một mã riêng (custom) gửi vào custom_id. nghi=1 được ghi hẳn vào CSDL TRƯỚC khi gửi lệnh tạo, chỉ gỡ khi biết chắc kết quả.
- Đang nghi (mất phản hồi, máy tắt giữa chừng) thì tra ở POS Cake: thấy đúng mã thì nối vào; giống mà không có mã thì để người xem; không thấy thì chờ
  đủ lâu (_cho_tim) rồi tra lại, vẫn không thấy mới gửi lần nữa. Tra không trọn thì không gửi.
- Vòng kéo gặp đơn mang mã của CRM thì nối vào đơn đó (nhan_ve); gặp đơn rất giống đơn đang nghi thì gác lại (co_the_la) tới khi rõ.
Mạng luôn gọi ngoài core.LOCK; cả phần mềm chỉ có một lượt đẩy một lúc (_mot).
"""
import datetime as dt
import hashlib
import json
import logging
import re
import secrets
import threading
import time
from collections import Counter

from .. import core, du_an, rules
from ..core import Loi, bay_gio, bo_dau, chuoi, one, rows, sua
from . import cau_hinh, ghi_cau_hinh, goc_chat, lay_khoa, pancake as pc

MA_CH = 'pancake_day'  # {bat, kho, kho_ten, luc_bat, nguoi, dung}
CK = 'Chuyển khoản'
HEN = (60, 300, 900, 3600)  # giây chờ sau mỗi lần lỗi tạm; từ lần thứ tư thì mỗi giờ một lần
LAU = 600                   # đơn nằm chờ quá số giây này mới gửi thì tra trước: có thể nhân viên đã lên tay ở POS Cake, hoặc dữ liệu vừa được khôi phục
LECH = 900                  # giây lệch giờ cho phép giữa hai máy
CHO_RO = 'Giống đơn CRM vừa gửi sang, đang chờ rõ kết quả'
CHUA_DC = '(POS Cake chưa có địa chỉ)'
DOI = 2                     # pos_day.tien: đơn vừa đổi món, tiền ở CRM (nút Sửa đơn), POS Cake phải nhận theo cả hai
GIU = ('subtotal', 'discount', 'ship', 'total', 'pay', 'paid_at', 'receiver', 'phone', 'address', 'note')  # ô CRM giữ khi còn việc chưa đẩy xong

# pos_giu: tong, ship = tiền của đơn trước một lệnh có thể làm POS Cake tự đổi tiền, còn đó tới khi đọc lại thấy đúng; dau = dấu bản POS Cake ngay sau lệnh tạo.
# gui_luc = giờ (giây) gửi lệnh tạo gần nhất, xep_luc = lúc xếp hàng, tra = số lần tra trọn mà không thấy, anh = ảnh chụp đơn lúc gửi để so khi POS Cake
# không trả lại mã, tien = 1: người dùng đã chọn đè tiền ở bảng so, 2 (DOI): vừa sửa món, tiền ở CRM và truoc = tiền, món trước lúc sửa, giong = system_id|mã của đơn giống ở POS Cake, khac = các system_id người dùng xác nhận là đơn khác
core.SCHEMA += """
CREATE TABLE IF NOT EXISTS pos_day(order_id INTEGER PRIMARY KEY, viec TEXT NOT NULL, tt TEXT NOT NULL DEFAULT 'cho', ban INTEGER NOT NULL DEFAULT 1, sinh INTEGER NOT NULL DEFAULT 0,
  custom TEXT NOT NULL DEFAULT '', nghi INTEGER NOT NULL DEFAULT 0, lan INTEGER NOT NULL DEFAULT 0, hen INTEGER NOT NULL DEFAULT 0, loi TEXT NOT NULL DEFAULT '', nguoi INTEGER,
  luc TEXT NOT NULL DEFAULT '', xong TEXT NOT NULL DEFAULT '', gui_luc INTEGER NOT NULL DEFAULT 0, xep_luc INTEGER NOT NULL DEFAULT 0, tra INTEGER NOT NULL DEFAULT 0,
  anh TEXT NOT NULL DEFAULT '', giong TEXT NOT NULL DEFAULT '', khac TEXT NOT NULL DEFAULT '[]', tien INTEGER NOT NULL DEFAULT 0, truoc TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS i_pos_day_tt ON pos_day(tt, hen);
CREATE UNIQUE INDEX IF NOT EXISTS i_pos_day_custom ON pos_day(custom) WHERE custom<>'';
CREATE INDEX IF NOT EXISTS i_pos_day_nghi ON pos_day(order_id) WHERE nghi=1;
CREATE TABLE IF NOT EXISTS pos_giu(order_id INTEGER PRIMARY KEY, tong INTEGER NOT NULL DEFAULT -1, ship INTEGER NOT NULL DEFAULT 0, dau TEXT NOT NULL DEFAULT '');
"""


def cho_phep():
    return du_an.D['ket_noi'].get('pancake', {}).get('day') is True


def bat(db):
    return cho_phep() and bool(cau_hinh(db, 'pancake').get('bat')) and bool(cau_hinh(db, MA_CH).get('bat'))


def _that():
    return pc.goc().startswith('https:')


def _cho_tim():
    """Số giây POS Cake có thể chưa cho tìm thấy đơn vừa nhận."""
    return 600 if _that() else 8


def dong(db, oid):
    return one(db.execute('SELECT * FROM pos_day WHERE order_id=?', (oid,)))


def _dat(db, oid, **d):
    db.execute(f"UPDATE pos_day SET {','.join(k + '=?' for k in d)} WHERE order_id=?", [*d.values(), oid])


def _don(db, oid):
    return one(db.execute('SELECT * FROM orders WHERE id=?', (oid,)))


def o_pos(db, oid):
    """{shop, ma (system_id), so (mã nhân viên nhìn thấy)} của đơn ở POS Cake, None nếu chưa sang."""
    return one(db.execute('SELECT shop, ma_ngoai ma, so FROM nguon_don WHERE nguon=? AND order_id=? ORDER BY cap_nhat DESC LIMIT 1', (pc.NGUON, oid)))


def _moc(db, oid):
    return one(db.execute('SELECT * FROM pos_giu WHERE order_id=?', (oid,)))


def _dat_moc(oid, **d):
    """Ghi hẳn trước khi lệnh rời máy."""
    with pc._ghi() as db:
        db.execute('INSERT OR IGNORE INTO pos_giu(order_id) VALUES(?)', (oid,))
        db.execute(f"UPDATE pos_giu SET {','.join(k + '=?' for k in d)} WHERE order_id=?", [*d.values(), oid])


def _bo_moc(db, oid):
    db.execute('DELETE FROM pos_giu WHERE order_id=?', (oid,))


def con_viec(db, oid):
    """Đơn còn việc đẩy chưa xong (kể cả đang lỗi)."""
    return bool(db.execute("SELECT 1 FROM pos_day WHERE order_id=? AND tt<>'xong'", (oid,)).fetchone())


# ---------- Xếp việc ----------
def xep(db, oid, uid, viec):
    """viec: tao | sua | huy. Gọi trong giao dịch đang mở, lưu xong thì gọi danh_thuc()."""
    r, da_sang = dong(db, oid), o_pos(db, oid)
    chung = dict(nguoi=uid, luc=bay_gio(), xep_luc=int(time.time()))
    if not r:
        if viec == 'tao' or da_sang:
            sinh = int(viec == 'tao')
            core.chen(db, 'pos_day', dict(order_id=oid, viec=viec, sinh=sinh, custom=f'CRM{oid}-{secrets.token_hex(6)}' if sinh else '', **chung))
        return
    if da_sang:
        do = r['viec'] if r['tt'] != 'xong' else ''  # việc còn dở: hủy thì vẫn hủy; tạo thì phải làm nốt phần quà, tiền mà lệnh tạo làm sai
        viec = 'huy' if 'huy' in (viec, do) else 'tao' if do == 'tao' else 'sua'
    elif viec == 'huy':
        if r['tt'] != 'dang' and not r['nghi']:  # chưa từng gửi: không có gì để hủy ở POS Cake
            _dat(db, oid, viec='huy', tt='xong', ban=r['ban'] + 1, loi='', xong=bay_gio(), **chung)
            return
    else:
        viec = 'huy' if r['viec'] == 'huy' and viec != 'tao' else 'tao'
    if not da_sang and r['tt'] != 'xong':
        chung['xep_luc'] = r['xep_luc']  # vẫn là lần chờ đó
    _dat(db, oid, viec=viec, ban=r['ban'] + 1, **chung, **({} if r['tt'] == 'dang' else dict(tt='cho', hen=0, lan=0, loi='')))


def doi_mon(db, o, dong_cu):
    """Gọi ngay sau xep(): đơn vừa đổi món hoặc tiền. o, dong_cu = đơn và các dòng trước khi đổi, để lúc gửi biết POS Cake có ai sửa khác đi không."""
    r = dong(db, o['id'])
    if r and r['tien'] != DOI:  # sửa tiếp khi lần trước chưa sang: vẫn so với bản đầu
        anh = {'tong': o['total'], 'ship': o['ship'], 'sl': o['so_luong'], 'dong': [{k: d[k] for k in ('ma', 'mau_sac', 'size', 'tang', 'so_luong')} for d in dong_cu]}
        _dat(db, o['id'], tien=DOI, truoc='' if r['tien'] else json.dumps(anh, ensure_ascii=False))


def giu_crm(db, oid, ca_tien):
    """Người dùng đã xem bản POS Cake và chọn giữ bản CRM: không coi bản đó là ai vừa sửa nữa."""
    r = dong(db, oid)
    if r['tien'] == DOI:
        _dat(db, oid, truoc='')
        db.execute("UPDATE pos_giu SET dau='' WHERE order_id=?", (oid,))
    elif ca_tien:
        _dat(db, oid, tien=1)


_thuc = threading.Event()


def danh_thuc():
    _thuc.set()


def khong_phai(db, oid, uid):
    """Người dùng xác nhận đơn giống ở POS Cake (giong) là đơn khác: CRM được gửi tiếp. Lưu xong thì gọi danh_thuc()."""
    r = dong(db, oid)
    if not r or not r['giong'] or r['tt'] == 'dang':
        raise Loi('Đơn này đã được xử lý', 409)
    _dat(db, oid, khac=json.dumps([*json.loads(r['khac']), r['giong'].split('|')[0]]), giong='', tt='cho', hen=0, lan=0, loi='', nguoi=uid, luc=bay_gio())


# ---------- Khớp hàng ----------
def tim_bt(db, ma, mau='', size=''):
    """Id biến thể đang bán ở POS Cake khớp đúng MỘT, không thì báo Loi. Không đoán: gửi nhầm loại là giao nhầm hàng."""
    ds = rows(db.execute("SELECT b.* FROM sp_ngoai s JOIN pos_bt b ON b.id=s.ma_ngoai WHERE s.nguon=? AND s.ma=? AND b.ngung=0", (pc.NGUON, ma)))
    r = db.execute('SELECT ten FROM san_pham WHERE ma=?', (ma,)).fetchone()
    ten = 'Sản phẩm ' + ' '.join(x for x in (r and r[0] or ma, mau, size) if x)
    if not ds:
        raise Loi(f'{ten} chưa có ở POS Cake, hoặc đã ngừng bán ở đó')
    luat = du_an.luat()
    for loai, cot, v in (('mau_sac', 'mau', mau), ('size', 'size', size)):
        if v and loai in du_an.D['bien_the']:
            ds = [b for b in ds if b[cot] and bo_dau(luat.chuan_bien_the(loai, b[cot], [v])) == bo_dau(v)]
    if not ds:
        raise Loi(f'{ten}: POS Cake không có loại này đang bán')
    if len(ds) > 1:
        thieu = [c for c, cot, v in (('màu', 'mau', mau), ('size', 'size', size)) if not v and len({b[cot] for b in ds}) > 1]
        if thieu:
            raise Loi(f"{ten}: chưa chọn {', '.join(thieu)}")
        khac = '; '.join(sorted({b['khac'] for b in ds if b['khac']}))[:150]
        raise Loi(f"{ten}: POS Cake có {len(ds)} loại" + (f' ({khac})' if khac else '') + ', CRM không phân biệt được. Lên đơn này ở POS Cake')
    return ds[0]['id']


def kiem_dong(db, dong):
    """Mọi món của đơn đều gửi sang được, không thì Loi."""
    for d in dong:
        tim_bt(db, d['ma'], d.get('mau_sac') or '', d.get('size') or '')


# ---------- Dựng đơn gửi đi ----------
def _nhan_tien(db):
    return pc.TIEN_TE.get(cau_hinh(db, pc.NGUON).get('tien_te'), 1)


def _chia(v, nhan):
    if v < 0 or v % nhan:
        raise Loi('Số tiền của đơn không gửi sang POS Cake được. Kiểm lại giá, giảm giá, phí giao')
    return v // nhan


def _dong_don(db, oid):
    return rows(db.execute('SELECT ma,mau_sac,size,so_luong,gia,tang FROM don_dong WHERE order_id=? ORDER BY id', (oid,)))


# Luật tiền của POS Cake, đo trên đơn thật 25/12/2026:
# - total_discount và cod gửi qua API bị bỏ qua: POS Cake tự tính lại. Giảm giá chỉ giữ được khi ghi theo từng món (discount_each_product).
# - Lệnh tạo luôn bị tự áp combo và bỏ mất dòng quà tặng, kể cả khi gửi activated_combo_products rỗng. Lệnh sửa ngay sau đó thì nghe theo cả hai.
def _mon_crm(db, oid, nhan):
    """Món của đơn CRM: [{bt, gia, sl, tang}], giá theo đơn vị tiền của POS Cake."""
    return [{'bt': tim_bt(db, d['ma'], d['mau_sac'], d['size']), 'gia': 0 if d['tang'] else _chia(d['gia'], nhan), 'sl': d['so_luong'], 'tang': bool(d['tang'])} for d in _dong_don(db, oid)]


def _mon_pos(tho):
    """Món đang có của đơn ở POS Cake, dòng bị tách để chia giảm giá thì gộp lại."""
    kq = {}
    for i in tho.get('items') or []:
        gia, tang = max(pc.so((i.get('variation_info') or {}).get('retail_price')), 0), bool(i.get('is_bonus_product'))
        m = kq.setdefault((i.get('variation_id'), gia, tang), {'bt': i.get('variation_id'), 'gia': 0 if tang else gia, 'sl': 0, 'tang': tang})
        m['sl'] += pc.so(i.get('quantity'))
    return [m for m in kq.values() if m['sl'] > 0]


def _cung_mon_ban(a, b):
    """Hai danh sách có cùng hàng bán, không kể quà tặng."""
    dem = lambda ds: sorted(Counter({k: sum(m['sl'] for m in ds if m['bt'] == k and not m['tang']) for k in {m['bt'] for m in ds if not m['tang']}}).items())
    return dem(a) == dem(b)


def _khac_gia(a, b):
    """Cùng một loại hàng mà tiền trước giảm giá hai bên khác nhau."""
    def dem(ds):
        kq = {}
        for m in ds:
            kq[m['bt'], m['tang']] = kq.get((m['bt'], m['tang']), 0) + m['gia'] * m['sl']
        return kq
    return dem(a) != dem(b)


def _cong(mon):
    return sum(m['gia'] * m['sl'] for m in mon)


def items(mon, giam, tho=None):
    """Danh sách món gửi đi, giảm giá chia theo giá từng món, đúng tới từng đồng: phần lẻ dồn vào vài món nên có thể tách một dòng thành hai."""
    cong = _cong(mon)
    if not 0 <= giam <= cong:
        raise Loi('Số tiền của đơn không gửi sang POS Cake được. Kiểm lại giá, giảm giá, phí giao')
    chia = [m['gia'] * giam // cong if cong else 0 for m in mon]
    le, co, kq = giam - sum(b * m['sl'] for m, b in zip(mon, chia)), {}, []
    for i in (tho or {}).get('items') or []:
        co.setdefault((i.get('variation_id'), bool(i.get('is_bonus_product'))), []).append(i.get('id'))
    for m, b in zip(mon, chia):
        them = min(le, m['sl']) if m['gia'] > b else 0
        le -= them
        for sl, g in ((m['sl'] - them, b), (them, b + 1)):
            if sl:
                cu = co.get((m['bt'], m['tang']))  # giữ id dòng cũ để ghi chú, số đã trả của dòng còn nguyên
                kq.append({**({'id': cu.pop(0)} if cu else {}), 'variation_id': m['bt'], 'quantity': sl, 'is_bonus_product': m['tang'], 'discount_each_product': g, 'is_discount_percent': False,
                           'variation_info': {'retail_price': m['gia']}})
    return kq


def than(db, o):
    """Nội dung lệnh tạo đơn ở POS Cake."""
    ch, day, r, nhan = cau_hinh(db, pc.NGUON), cau_hinh(db, MA_CH), dong(db, o['id']), _nhan_tien(db)
    mon = _mon_crm(db, o['id'], nhan)
    if not mon:
        raise Loi('Đơn chưa có sản phẩm nào')
    if o['subtotal'] - o['discount'] + o['ship'] != o['total']:
        raise Loi('Tổng tiền của đơn không khớp với tiền hàng, giảm giá, phí giao')
    c = one(db.execute('SELECT name,phone FROM customers WHERE id=?', (o['customer_id'],)))
    nv = next((k for k, v in sorted(pc.ds_nv(db).items()) if v.get('uid') and v['uid'] == o['user_id']), None)
    da_thu = o['pay'] == CK and bool(o['paid_at'])
    return {'shop_id': int(ch['shop']) if str(ch['shop']).isdigit() else ch['shop'], 'custom_id': r['custom'], 'status': 0, 'is_abandoned_order': False, 'merge_order': False, 'received_at_shop': False,
            'bill_full_name': c['name'], 'bill_phone_number': c['phone'], 'shipping_address': {'full_name': o['receiver'], 'phone_number': o['phone'], 'address': o['address']},
            'items': items(mon, _cong(mon) - _chia(o['subtotal'] - o['discount'], nhan)), 'activated_combo_products': [], 'shipping_fee': _chia(o['ship'], nhan), 'cod': _chia(0 if o['pay'] == CK else o['total'], nhan),
            'transfer_money': _chia(o['total'] if da_thu else 0, nhan), 'note': o['note'] or '', **({'warehouse_id': day['kho']} if day.get('kho') else {}), **({'assigning_seller_id': nv} if nv else {}), **goc_chat(db, o['id'])}


def _chup(db, o):
    """Ảnh chụp đơn để nhận ra nó ở POS Cake khi không có mã kèm."""
    mon = {}
    for d in _dong_don(db, o['id']):
        try:
            k = tim_bt(db, d['ma'], d['mau_sac'], d['size'])
        except Loi:
            mon = {}
            break
        mon[k] = mon.get(k, 0) + d['so_luong']
    return {'tong': o['total'], 'mon': mon, 'sdt': [o['phone'], db.execute('SELECT phone FROM customers WHERE id=?', (o['customer_id'],)).fetchone()[0]], 'shop': cau_hinh(db, pc.NGUON).get('shop')}


def _giong(r, anh, n):
    """Đơn n ở POS Cake có thể chính là đơn CRM r. Thà nghi thừa để người xem còn hơn tạo hai đơn."""
    if n['ma'] in json.loads(r['khac']):
        return False
    if n['tao'] < dt.datetime.fromtimestamp((r['gui_luc'] or r['xep_luc']) - LECH, pc.VN).strftime('%Y-%m-%dT%H:%M:%S'):
        return False
    mon = {}
    for d in n['dong']:
        mon[d['ma_ngoai']] = mon.get(d['ma_ngoai'], 0) + d['so_luong']
    so, tien, hang = {n['sdt'], n['nhan_sdt']} - {''}, n['tong'] == anh['tong'], bool(mon) and mon == anh['mon']
    return bool(so & set(anh['sdt'])) and (tien or hang) if so else tien and hang


# ---------- Nối đơn POS Cake với đơn CRM ----------
def _noi(db, ch, oid, ma, so, n=None):
    """Ghi sổ: đơn ma ở POS Cake chính là đơn oid. Từ đây đơn không còn bị nghi, không bao giờ được tạo lại."""
    co = db.execute('SELECT order_id FROM nguon_don WHERE nguon=? AND shop=? AND ma_ngoai=?', (pc.NGUON, ch['shop'], ma)).fetchone()
    if co and co[0] not in (None, oid):
        raise Loi(f'Đơn {so} ở POS Cake đã nối với đơn #{co[0]} của CRM. Kiểm lại hai đơn này')
    if not co or not co[0]:
        if n:
            pc._ghi_so(db, ch, {**n, 'cap_nhat': ''}, oid, '', False)  # cap_nhat trống: lượt đọc sau vẫn ghi đủ
        else:
            db.execute('INSERT OR REPLACE INTO nguon_don(nguon,shop,ma_ngoai,order_id,tt_goc,luc,so) VALUES(?,?,?,?,?,?,?)', (pc.NGUON, ch['shop'], ma, oid, '0', bay_gio(), so))
            db.execute('INSERT OR IGNORE INTO don_pos(order_id,shop,ma,tt_goc) VALUES(?,?,?,0)', (oid, ch['shop'], ma))
            db.execute('DELETE FROM nguon_cho WHERE nguon=? AND shop=? AND ma_ngoai=?', (pc.NGUON, ch['shop'], ma))
        o = _don(db, oid)
        sua(db, 'orders', oid, dict(nguon=pc.NGUON, ma_ngoai=so))
        rules.ghi(db, o['customer_id'], None, 'don', f'Đơn #{oid} đã sang POS Cake, mã {so}', o['status'])
    _dat(db, oid, nghi=0, tra=0, lan=0, giong='', khac='[]')


def nhan_ve(db, ch, n):
    """Vòng kéo gặp đơn chưa có trong sổ: mang mã của CRM thì nối vào đơn đó. Trả đơn CRM, None nếu không phải."""
    r = one(db.execute('SELECT * FROM pos_day WHERE custom=?', (n['custom'],))) if n.get('custom') else None
    if not r or not _don(db, r['order_id']) or o_pos(db, r['order_id']):  # đơn CRM đã nối với đơn khác: đây là bản chép tay ở POS Cake, tính là đơn riêng
        return None
    _noi(db, ch, r['order_id'], n['ma'], n['so'], n)
    if r['tt'] in ('cho', 'loi') or (r['tt'] == 'xong' and r['viec'] == 'huy' and n['tt'] != pc.HUY):  # đang gửi thì để luồng gửi tự kết thúc
        _dat(db, r['order_id'], tt='cho', hen=0, loi='')
        danh_thuc()
    return _don(db, r['order_id'])


def co_the_la(db, n):
    """Đơn mới n giống một đơn CRM đang gửi dở mà chưa rõ kết quả."""
    for r in rows(db.execute('SELECT * FROM pos_day WHERE nghi=1')):
        o = _don(db, r['order_id'])
        if o and not o_pos(db, o['id']) and _giong(r, json.loads(r['anh']) if r['anh'] else _chup(db, o), n):
            return True
    return False


def tien_lech(db, oid, n):
    """Tiền bản n ở POS Cake khác số đã nhớ trước lệnh gần nhất của CRM và chưa rõ vì sao: đừng chép cả tiền lẫn món về, để người so thấy đúng chỗ khác."""
    m = _moc(db, oid)
    return bool(m) and m['tong'] >= 0 and (n['tong'], n['ship']) != (m['tong'], m['ship']) and n['tt'] == pc.CHO


def giu(db, o, n, d):
    """Vòng kéo sắp ghi d (theo bản POS n) vào đơn o. Bỏ khỏi d các ô CRM giữ, trả tên việc chưa đẩy xong ('' nếu không có)."""
    r = dong(db, o['id'])
    if tien_lech(db, o['id'], n):  # POS Cake tự đổi tiền sau lệnh của CRM, chưa sửa lại được: đừng chép số sai về
        for k in ('subtotal', 'discount', 'ship', 'total', 'pay', 'paid_at'):
            d.pop(k, None)
    if not r:
        return ''
    if (r['sinh'] or o['uu_dai_ct']) and 'total' in d:
        if r['sinh'] and o['pay'] == CK:
            if d['pay'] == 'COD':  # chuyển khoản chưa thu: POS Cake không có ô riêng nên trông như COD
                d['pay'] = CK
            if o['paid_at'] and n['tt'] not in (pc.HUY, pc.HOAN):  # giữ đúng ngày thu ghi ở CRM
                d['paid_at'] = o['paid_at']
        if (n['tong'], n['ship']) == (o['total'], o['ship']):  # POS Cake gộp ưu đãi vào giảm giá; tổng đã khớp thì giữ cách tách của CRM
            del d['subtotal'], d['discount']
        elif o['uu_dai_ct']:  # tiền đổi ở POS Cake: phần giảm bên đó gồm cả ưu đãi CRM đã ghi riêng, đừng để giảm hai lần
            ud = sum(u.get('tien', 0) for u in json.loads(o['uu_dai_ct']))
            if ud <= d['discount']:
                d.update(subtotal=d['subtotal'] - ud, discount=d['discount'] - ud)
            elif r['tt'] == 'xong':
                d.update(uu_dai=0, uu_dai_ct='')
    if r['sinh'] and _cung_dc(o['address'], n):
        del d['address']
    if o['reason'] and str(d.get('reason', '')).startswith('POS Cake báo'):
        del d['reason']
    if r['tt'] == 'xong':
        return ''
    if r['tt'] == 'loi' and n['tt'] != pc.CHO:  # POS Cake đã đi tiếp, bản sửa ở CRM không sang được nữa: giữ lại chỉ làm CRM kẹt số cũ
        if o['paid_at'] and not d.get('paid_at') and n['tt'] not in (pc.HUY, pc.HOAN):
            d.pop('paid_at', None)
        return ''
    for k in GIU:
        d.pop(k, None)
    return r['viec']


# ---------- So hai bên ----------
def _gon(s):
    return ' '.join(str(s or '').split())


def _chuan_dc(s):
    """'Số 1, Phố A, Thành phố Hà Nội, Việt Nam' và 'Số 1 Phố A, Hà Nội' là một: POS Cake tự viết lại dấu phẩy, tên tỉnh, bỏ tên nước."""
    phan = (re.sub(r'^(thanh pho|tp|tinh) ', '', ' '.join(re.findall(r'[\w/-]+', p))) for p in re.split(r'[,;\n]', '\n'.join(bo_dau(x) for x in str(s or '').split('\n'))))
    return ' '.join(p for p in phan if p and p != 'viet nam')


def _cung_dc(dc, n, long=False):
    """long=True: chấp nhận POS Cake viết thêm phường, tỉnh vào địa chỉ vừa gửi."""
    cac, dc = [_chuan_dc(x) for x in (n['dia_chi'], n.get('dc_goc')) if x], _chuan_dc(dc[:500])
    if dc in cac or not long:
        return dc in cac
    bo = lambda s: ' '.join(re.sub(r'\b(xa|phuong|thi tran|thi xa|quan|huyen|thanh pho|tp|tinh)\b', ' ', s).split())  # 'Hải Phong Hải Hậu' được viết lại thành 'Xã Hải Phong, Huyện Hải Hậu'
    return any(not d or f' {d} ' in f' {x} ' for d, x in [(dc, x) for x in cac] + [(bo(dc), bo(x)) for x in cac])


def _khac(o, n, long=False):
    """Các phần của đơn o mà bản POS n chưa đúng."""
    kq = set()
    if _gon(o['receiver'][:100]) != _gon(n['nhan_ten']):
        kq.add('ten')
    so = n['nhan_sdt'] or n['sdt']
    if so != o['phone'] and (so or not long):  # số bị che thì không kiểm được
        kq.add('sdt')
    if o['address'] != CHUA_DC and not _cung_dc(o['address'], n, long):
        kq.add('dia_chi')
    if _gon((o['note'] or '')[:500]) != _gon(n['ghi_chu']):
        kq.add('ghi_chu')
    if (o['total'], o['ship']) != (n['tong'], n['ship']):
        kq.add('tien')
    if o['pay'] == CK and o['paid_at'] and n['tra'] < o['total']:
        kq.add('thu')
    return kq


VI = {'items': 'Muốn đổi sản phẩm thì bấm Sửa đơn, hoặc sửa ở POS Cake', 'pay': 'Cách thanh toán của đơn này do POS Cake giữ',
      'status': 'Bước giao hàng do POS Cake quyết', 'ma_vd': 'Mã vận đơn do hãng vận chuyển cấp qua POS Cake'}
KHAC_MON = 'Sản phẩm hai bên khác nhau nên tiền theo POS Cake'  # đè tiền cũ lên đơn đã thêm món là cho không món đó


def _so_mon(db, o, n, dong_crm=None):
    """(món hai bên có khác nhau không, tên các món ở POS Cake). dong_crm: so với các dòng này thay vì dòng đang có của đơn."""
    mon, thay = [], []
    for ma, d in pc.dong_that(db, n):
        bt = {k: du_an.luat().chuan_bien_the(k, d[k], []) if d[k] and k in du_an.D['bien_the'] else '' for k in ('mau_sac', 'size')}
        mon.append((ma, bo_dau(bt['mau_sac']), bo_dau(bt['size']), d['tang'], d['so_luong']))
        thay.append(' '.join([d['ten'], *(v for v in bt.values() if v and bo_dau(v) not in bo_dau(d['ten']))]) + f" x{d['so_luong']}" + (' (tặng)' if d['tang'] else ''))
    cua = [(d['ma'], bo_dau(d['mau_sac']), bo_dau(d['size']), d['tang'], d['so_luong']) for d in (_dong_don(db, o['id']) if dong_crm is None else dong_crm)]
    dem = lambda ds: {k: sum(m[4] for m in ds if m[:4] == k) for k in {m[:4] for m in ds}}
    return dem(mon) != dem(cua) if all(m[0] and m[0] != pc.KHONG_THEO for m in mon) else sum(m[4] for m in mon) != o['so_luong'], thay


def _nhu_truoc(db, r, n):
    """Bản POS n vẫn như lúc người dùng bấm Sửa đơn. Không có ảnh chụp thì coi như đúng."""
    t = json.loads(r['truoc']) if r['truoc'] else None
    return not t or (n['tong'], n['ship']) == (t['tong'], t['ship']) and not _so_mon(db, {'so_luong': t['sl']}, n, t['dong'])[0]


def so_sanh(db, o, n):
    """o = dòng orders, n = doc_pos. -> [{k,ten,crm,pos,khac,day_duoc}], ô không đẩy được có thêm vi (vì sao)."""
    khac, tien, (khac_mon, thay) = _khac(o, n), core.tien, _so_mon(db, o, n)
    if (dong(db, o['id']) or {}).get('tien') == DOI:  # món vừa sửa ở CRM: giữ bản CRM thì đè cả món
        vi = {k: v for k, v in VI.items() if k != 'items'}
    else:
        vi = {**VI, **(dict.fromkeys(('ship', 'total', 'paid'), KHAC_MON) if khac_mon else {})}
    ds = [('receiver', 'Người nhận', o['receiver'], n['nhan_ten'], 'ten' in khac),
          ('phone', 'Số điện thoại', o['phone'], n['nhan_sdt'] or n['sdt'] or n['sdt_goc'], 'sdt' in khac),
          ('address', 'Địa chỉ', o['address'], n['dia_chi'], 'dia_chi' in khac),
          ('note', 'Ghi chú', o['note'] or '', n['ghi_chu'], 'ghi_chu' in khac),
          ('items', 'Sản phẩm', o['hang'], ', '.join(thay), khac_mon),
          ('ship', 'Phí giao', tien(o['ship']), tien(n['ship']), o['ship'] != n['ship']),
          ('total', 'Tổng tiền', tien(o['total']), tien(n['tong']), o['total'] != n['tong'])]
    if o['pay'] == CK:
        ds.append(('paid', 'Tiền chuyển khoản', *('Đã thu' if da else 'Chưa thu' for da in (o['paid_at'], n['tra'] >= o['total'])), 'thu' in khac))
    else:
        ds.append(('pay', 'Cách thanh toán', o['pay'], n['pay'], o['pay'] != n['pay']))
    ds += [('status', 'Trạng thái giao', o['status'], n['tt'], o['status'] != n['tt']), ('ma_vd', 'Mã vận đơn', o['ma_vd'], n['ma_vd'], o['ma_vd'] != n['ma_vd'])]
    return [dict(k=k, ten=t, crm=a, pos=b, khac=bool(x), day_duoc=k not in vi, **({'vi': vi[k]} if k in vi else {})) for k, t, a, b, x in ds]


def dau(ds):
    """Chuỗi băm phần POS Cake của so_sanh: khác đi nghĩa là đơn ở POS Cake vừa đổi."""
    return hashlib.sha256(json.dumps([[x['k'], x['pos']] for x in ds], ensure_ascii=False).encode()).hexdigest()[:16]


# ---------- Đọc một đơn ở POS Cake ----------
def _tho(d):
    return d['data'] if isinstance(d.get('data'), dict) else d


def _doc(goi, p):
    """(mã dùng được trên đường dẫn, đơn thô). Tài liệu không nói đường dẫn nhận mã nào, nên luôn đối lại system_id: không bao giờ sửa nhầm đơn khác."""
    for k in dict.fromkeys(x for x in (p['so'], p['ma']) if x):
        try:
            o = _tho(goi.get(f"/shops/{p['shop']}/orders/{k}"))
        except pc.LoiPancake as e:
            if e.khoa or e.tam:
                raise
            continue
        if str(o.get('system_id') or '') == p['ma']:
            return k, o
    raise pc.LoiPancake('Không tìm thấy đơn này ở POS Cake')


def doc_pos(goi, db, oid):
    """Đơn hiện tại ở POS Cake, dạng gọn của doc_don. Đơn chưa nối mà có đơn giống đang chờ người xem thì trả đơn giống đó. Gọi khi đã nhả khóa."""
    p, ch = o_pos(db, oid), cau_hinh(db, pc.NGUON)
    if not p:
        r = dong(db, oid)
        if not r or not r['giong']:
            raise Loi('Đơn chưa sang POS Cake')
        ma, _, so = r['giong'].partition('|')
        p = {'shop': ch['shop'], 'ma': ma, 'so': so}
    return pc.doc_don(_doc(goi, p)[1], ch['tien_te'])


def lay_ve(db, oid, n):
    """Bỏ việc đang chờ, ghi bản POS Cake đè CRM. Gọi trong giao dịch đang mở."""
    r, p, ch = dong(db, oid), o_pos(db, oid), cau_hinh(db, pc.NGUON)
    if r and r['tt'] == 'dang':
        raise Loi('Đơn đang được gửi sang POS Cake. Chờ ít giây rồi thử lại', 409)
    if p and (p['ma'] != n['ma'] or p['shop'] != ch['shop']) or not p and (not r or r['giong'].split('|')[0] != n['ma']):
        raise Loi('Đơn này chưa nối với đơn vừa đọc ở POS Cake', 409)
    if not p:
        _noi(db, ch, oid, n['ma'], n['so'], n)
    if r:
        _dat(db, oid, tt='xong', ban=r['ban'] + 1, nghi=0, hen=0, lan=0, loi='', luc=bay_gio(), tien=0)
    _bo_moc(db, oid)
    pc.ghi_don(db, ch, n, lai=True)


def kem(db, ds):
    if ds and cho_phep():
        co = {r['order_id']: dict(viec=r['viec'], tt=r['tt'], loi=r['loi'], luc=r['luc'], giong=bool(r['giong'])) for r in db.execute(
            'SELECT p.* FROM json_each(?) i JOIN pos_day p ON p.order_id=i.value', (json.dumps([d['id'] for d in ds]),))}
        for d in ds:
            if d['id'] in co:
                d['day'] = co[d['id']]


# ---------- Gửi một đơn ----------
_mot = threading.Lock()


class _Hoan(Exception):
    """Chưa xong lượt này, hẹn làm tiếp (hoặc chờ người xem)."""
    def __init__(self, hen=0, **d):
        super().__init__()
        self.d = {'tt': 'cho', 'hen': hen, **d}


def _don_dep(db):
    """Chỉ gọi khi đang giữ _mot: dòng còn 'dang' là của lượt đã chết (máy tắt, lỗi giữa chừng). Lệnh tạo có thể đã đi nên coi là nghi."""
    for r in rows(db.execute("SELECT * FROM pos_day WHERE tt='dang'")):
        nghi = int(bool(r['nghi']) or not o_pos(db, r['order_id']))
        _dat(db, r['order_id'], tt='cho', hen=0, nghi=nghi, tra=0, gui_luc=r['gui_luc'] or (int(time.time()) if nghi else 0))


def _nhan(oid):
    """Nhận việc. None nếu không còn gì phải gửi."""
    with pc._ghi() as db:
        _don_dep(db)
        r, ch = dong(db, oid), cau_hinh(db, pc.NGUON)
        if not r or r['tt'] != 'cho' or r['hen'] > time.time() or not bat(db) or cau_hinh(db, MA_CH).get('dung'):
            return None
        o, p = _don(db, oid), o_pos(db, oid)
        if not o:
            db.execute('DELETE FROM pos_day WHERE order_id=?', (oid,))
            return None
        loi = ''
        if p and p['shop'] != ch['shop'] or not p and r['nghi'] and r['anh'] and json.loads(r['anh'])['shop'] != ch['shop']:
            loi = 'Đơn này gửi cho cửa hàng POS Cake khác với cửa hàng đang nối'
        elif not p and not r['nghi']:
            if r['viec'] == 'huy' or o['status'] in (pc.HUY, pc.HOAN):
                _dat(db, oid, tt='xong', loi='', xong=bay_gio(), luc=bay_gio())
                return None
            if o['status'] != pc.CHO:
                loi = f"Đơn đang \"{o['status']}\" ở CRM, không gửi sang POS Cake nữa"
            else:
                from .. import don_chan  # muộn để khỏi vòng
                try:
                    don_chan.qua_cua(db, oid, r['nguoi'])
                except don_chan.Chan as e:
                    loi = e.msg
        if loi:
            _dat(db, oid, tt='loi', loi=loi, luc=bay_gio())
            return None
        _dat(db, oid, tt='dang')
        return {'oid': oid, 'ban': r['ban'], 'r': r, 'ch': ch, 'p': p, 'anh': json.loads(r['anh']) if r['nghi'] and r['anh'] else _chup(db, o)}


def _tuoi(db, v):
    """Đơn CRM ngay lúc này; từ đây kết quả tính cho bản này."""
    v['r'] = dong(db, v['oid'])
    v['ban'] = v['r']['ban']
    return _don(db, v['oid'])


def _ket(v, d):
    """Ghi kết quả. CRM đã sửa tiếp trong lúc gửi thì xếp lại ngay thay vì kết thúc."""
    with pc._ghi() as db:
        r = dong(db, v['oid'])
        if not r:
            return
        if d['tt'] in ('xong', 'loi') and r['ban'] != v['ban']:
            d = dict(tt='cho', hen=0, lan=0, loi='')
        _dat(db, v['oid'], luc=bay_gio(), **d)
        if d['tt'] == 'xong':
            _bo_moc(db, v['oid'])
        if d['tt'] == 'xong' and v.get('n'):  # hết việc: từ đây POS Cake quyết, chép nốt phần vòng kéo đã gác lại
            chep_lai(db, v)


def chep_lai(db, v):
    """Ghi bản POS Cake vừa đọc (v['n']) vào đơn CRM."""
    n, shop = v['n'], v['ch']['shop']
    so_cu = one(db.execute('SELECT cap_nhat FROM nguon_don WHERE nguon=? AND shop=? AND ma_ngoai=?', (pc.NGUON, shop, n['ma'])))
    try:
        pc._trong_moc(db, lambda: pc.ghi_don(db, {**cau_hinh(db, pc.NGUON), 'shop': shop}, n, lai=not so_cu or n['cap_nhat'] >= so_cu['cap_nhat']))
    except pc.sqlite3.OperationalError:
        raise
    except Exception as e:
        logging.warning('Đẩy đơn: đơn #%s đã sang nhưng chưa chép lại được bản POS (%s)', v['oid'], type(e).__name__)


def _tim(goi, shop, tu, tim=''):
    """Mọi đơn ở POS Cake có cập nhật từ lúc tu. Thiếu so với tổng số thì báo lỗi chứ không trả bản thiếu."""
    for _ in range(2):
        co, trang, tong_dau = {}, 1, None
        while trang <= 300:
            ds, tong, so_trang = goi.trang_don(shop, tu, trang, ca_xoa=True, tim=tim)
            tong_dau = tong if tong_dau is None else tong_dau
            co.update({str(o.get('system_id') or ''): o for o in ds if isinstance(o, dict)})
            if trang >= so_trang or not ds:
                if len(co) >= min(tong_dau, tong):
                    return co
                break
            trang += 1
    raise pc.LoiPancake('Chưa tra trọn được đơn ở POS Cake nên chưa gửi, để khỏi trùng', tam=True)


def _tra(goi, v):
    """Tìm đơn này ở POS Cake. Thấy đúng mã: nối vào v['p']. Giống mà không có mã: báo người xem. Không thấy: chờ đủ lâu rồi mới được gửi."""
    r, shop = v['r'], v['ch']['shop']
    tu = (r['gui_luc'] or r['xep_luc'] or int(time.time())) - 4 * LECH
    co = _tim(goi, shop, tu)
    for tim in dict.fromkeys([r['custom'], *v['anh']['sdt']]):  # tìm chữ và danh sách có thể trễ khác nhau, nên xem cả hai
        if tim:
            co.update(_tim(goi, shop, tu - 86400, tim))
    dung = sorted((o for o in co.values() if r['custom'] and o.get('custom_id') == r['custom']), key=lambda o: str(o.get('inserted_at')))
    if dung:
        return _nhan_don(v, dung[0])
    with pc._ghi() as db:
        v['p'] = o_pos(db, v['oid'])
        hoan = None if v['p'] else _xet_giong(db, v, co) or (_xet_cho(db, v) if r['nghi'] else None)  # v['p']: vòng kéo vừa nối trong lúc tra
    if hoan:
        raise hoan


def _xet_giong(db, v, co):
    r = dong(db, v['oid'])
    for o in co.values():
        try:
            n = pc.doc_don(o, v['ch']['tien_te'])
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if n['tt'] == pc.HUY or not _giong(r, v['anh'], n) or n['custom'] and db.execute('SELECT 1 FROM pos_day WHERE custom=?', (n['custom'],)).fetchone():
            continue
        cua = db.execute('SELECT d.order_id, p.sinh FROM nguon_don d LEFT JOIN pos_day p ON p.order_id=d.order_id WHERE d.nguon=? AND d.shop=? AND d.ma_ngoai=? AND d.order_id IS NOT NULL',
                         (pc.NGUON, v['ch']['shop'], n['ma'])).fetchone()
        if cua and cua['sinh']:  # đơn khác do chính CRM gửi
            continue
        _dat(db, v['oid'], giong=f"{n['ma']}|{n['so']}")
        return _Hoan(tt='loi', loi=f"POS Cake đã có đơn {n['so']} rất giống đơn này" + (f" (ở CRM là đơn #{cua['order_id']})" if cua else '')
                     + '. CRM chưa gửi để khỏi trùng. Nếu đơn đó thừa thì hủy nó ở POS Cake rồi bấm Gửi lại')
    return None


def _xet_cho(db, v):
    """Tra trọn mà không thấy đơn đang nghi: chỉ khi đã đủ lâu và đây là lần thứ hai mới tin là POS Cake chưa nhận."""
    r, nay = dong(db, v['oid']), int(time.time())
    if r['tra'] >= 1 and nay - r['gui_luc'] >= _cho_tim():
        _dat(db, v['oid'], nghi=0, tra=0)
        return None
    _dat(db, v['oid'], tra=r['tra'] + 1)
    return _Hoan(max(nay + (60 if _that() else 1), r['gui_luc'] + _cho_tim()), loi='Chưa rõ POS Cake đã nhận chưa, CRM đang tra lại trước khi gửi')


def _nhan_don(v, tho):
    """Đơn thô tho ở POS Cake chính là đơn này: ghi sổ ngay."""
    ma, so = str(tho.get('system_id') or ''), str(tho.get('id') or '')
    if not ma or not so:
        raise pc.LoiPancake('POS Cake nhận đơn nhưng không trả lại mã', mo_ho=True)
    try:
        n = pc.doc_don(tho, v['ch']['tien_te'])
    except (ValueError, KeyError, TypeError, AttributeError):  # lệnh tạo có thể chỉ trả đơn rút gọn
        n = None
    with pc._ghi() as db:
        _noi(db, v['ch'], v['oid'], ma, so, n)
        v['p'] = o_pos(db, v['oid'])


def _tao(goi, v):
    """Gửi lệnh tạo, đúng một lần. nghi=1 đã nằm trong CSDL trước khi lệnh rời máy."""
    with pc._ghi() as db:
        v['p'] = o_pos(db, v['oid'])
        if v['p']:  # vòng kéo vừa nối
            return
        o = _tuoi(db, v)
        if v['r']['viec'] != 'tao' or not o or o['status'] != pc.CHO or not bat(db) or cau_hinh(db, pc.NGUON).get('lan') != v['ch']['lan']:
            raise _Hoan()  # vừa hủy, vừa tắt: lượt sau xét lại từ đầu
        noi_dung = than(db, o)
        _dat(db, v['oid'], nghi=1, tra=0, giong='', gui_luc=int(time.time()), anh=json.dumps(_chup(db, o), ensure_ascii=False))
    try:
        tra = _tho(goi.gui('POST', f"/shops/{v['ch']['shop']}/orders", noi_dung))
    except pc.LoiPancake as e:
        if not e.mo_ho:  # POS Cake nói rõ là không nhận
            with pc._ghi() as db:
                if not o_pos(db, v['oid']):
                    _dat(db, v['oid'], nghi=0)
        raise
    _nhan_don(v, tra)
    v['vua_tao'] = True


def _doc_gon(goi, v):
    ma, tho = _doc(goi, v['p'])
    return ma, tho, pc.doc_don(tho, v['ch']['tien_te'])


def tien_kem(tho):
    """Tiền đang có của đơn ở POS Cake, gửi kèm mọi lệnh sửa: lệnh thiếu phí giao thì POS Cake đưa phí về 0, tiền thu hộ hụt theo."""
    return {k: tho[k] for k in ('total_discount', 'shipping_fee', 'surcharge', 'is_free_shipping') if tho.get(k) is not None}  # không gửi cod, tiền đã trả: POS Cake tự giữ, gửi lại dễ đè số nhân viên vừa ghi


def _dau_tho(tho):
    """Dấu món và tiền của đơn ở POS Cake, để biết có ai vừa sửa không."""
    mon = sorted([str(i.get('variation_id')), pc.so(i.get('quantity')), pc.so((i.get('variation_info') or {}).get('retail_price')), bool(i.get('is_bonus_product')), pc.so(i.get('discount_each_product'))] for i in tho.get('items') or [])
    return hashlib.sha256(json.dumps([mon, *(pc.so(tho.get(k)) for k in ('total_discount', 'shipping_fee', 'surcharge', 'prepaid', 'transfer_money', 'cash'))]).encode()).hexdigest()[:16]


def _tien_moi(mon, tho, tong, ship, nhan, lai=False):
    """Phần tiền của lệnh sửa để đơn ở POS Cake có đúng tổng, phí giao. Giảm giá cả đơn đặt trên web POS Cake thì API không đổi được, có thể còn hay mất sau lệnh sửa:
    coi như còn rồi đọc lại, lệch thì gửi lần nữa (lai=True). Giảm giá đó lớn hơn mức CRM cần thì không cộng thêm gì, để đơn không bị hụt tiền."""
    phi = ship - max(pc.so(tho.get('surcharge')), 0) * nhan  # phí giao của CRM đã gồm phụ thu
    if phi < 0 or phi and tho.get('is_free_shipping'):
        raise Loi('Đơn ở POS Cake có phụ thu hoặc miễn phí giao, CRM không ghi đè tiền được. Sửa tiền ở POS Cake')
    can, web = _cong(mon) - _chia(tong - ship, nhan), 0 if tho.get('activated_combo_products') else max(pc.so(tho.get('total_discount')), 0)
    if lai and 0 <= can < web:
        raise Loi(f'Đơn ở POS Cake đang giảm giá cả đơn {core.tien(web * nhan)}, CRM chỉ giảm {core.tien(can * nhan)}. Giảm giá này chỉ sửa được ở POS Cake')
    return {'items': items(mon, max(can - web, 0) if can >= 0 else can, tho), 'activated_combo_products': [], 'activated_promotion_advances': [], 'total_discount': web, 'shipping_fee': _chia(phi, nhan)}


def nho_tien(oid, tho, te):
    """Trước một lệnh sửa không đụng tới tiền của đơn có giảm giá cả đơn: nhớ tiền đang đúng."""
    if pc.so(tho.get('total_discount')) > 0:
        n = pc.doc_don(tho, te)
        _dat_moc(oid, tong=n['tong'], ship=n['ship'])


def quen_tien(oid):
    with pc._ghi() as db:
        db.execute('UPDATE pos_giu SET tong=-1 WHERE order_id=?', (oid,))


VUA_SUA = 'Đơn vừa được sửa ở POS Cake. So hai bên rồi chọn bản đúng'


def _gop_mon(mon):
    return sorted((str(m['bt']), m['gia'], m['tang'], m['sl']) for m in mon)


def _combo(tho):
    return sorted((str(c.get('combo_product_id')), pc.so(c.get('quantity_combo_activated'))) for c in tho.get('activated_combo_products') or [] if isinstance(c, dict))


def _nguoi_sua(cu, moi):
    """Đơn thô đổi từ cu sang moi là do có người sửa ở POS Cake, không phải POS Cake tự tính lại. POS Cake tự làm được đúng hai việc: bỏ giảm giá cả đơn,
    và áp, gỡ combo kèm giảm giá của combo. Khác món, giá, số lượng, phí giao, phụ thu, giảm giá theo món, hay giảm giá cả đơn sang một số khác thì là người."""
    phi = lambda o: (pc.so(o.get('shipping_fee')), pc.so(o.get('surcharge')), bool(o.get('is_free_shipping')))
    giam_mon = lambda o: sum(pc.so(i.get('discount_each_product')) * pc.so(i.get('quantity')) for i in o.get('items') or [])
    giam = pc.so(moi.get('total_discount'))
    return (_gop_mon(_mon_pos(moi)), phi(moi), giam_mon(moi)) != (_gop_mon(_mon_pos(cu)), phi(cu), giam_mon(cu)) or giam not in (0, pc.so(cu.get('total_discount'))) and _combo(moi) == _combo(cu)


def giu_tien(goi, shop, ma, truoc, tho, te):
    """Sau một lệnh sửa không đụng tới tiền, món: POS Cake có tự đổi tổng tiền thì trả lại số cũ. Có người vừa sửa ở đó (_nguoi_sua) thì dừng,
    vì trả số cũ là cho không món vừa thêm, mất phí vừa đổi. -> đơn thô mới nhất.
    Còn hở: phí giao, phụ thu người ta đổi đúng vào khoảng giữa lần đọc truoc và lúc lệnh tới nơi thì chính lệnh đó (tien_kem) ghi đè, đọc lại không thấy.
    Không gửi kèm thì không được, POS Cake đưa phí về 0. Nên nơi gọi phải đọc truoc ngay trước khi gửi."""
    a, nhan = pc.doc_don(truoc, te), pc.TIEN_TE.get(chuoi(tho.get('order_currency'), 10) or te, 1)
    dung = lambda o: (lambda b: (b['tong'], b['ship']) == (a['tong'], a['ship']))(pc.doc_don(o, te))
    for lai in (False, True):
        if dung(tho):
            return tho
        if _nguoi_sua(truoc, tho):
            raise Loi(VUA_SUA)
        gui = {**tien_kem(tho), **_tien_moi(_mon_pos(tho), tho, a['tong'], a['ship'], nhan, lai)}
        goi.gui('PUT', f'/shops/{shop}/orders/{ma}', gui)
        truoc = {**tho, **gui}  # lần đọc sau so với đúng bản vừa gửi
        tho = _tho(goi.get(f'/shops/{shop}/orders/{ma}'))
    if pc.doc_don(tho, te)['tra'] != a['tra']:
        raise Loi(f"Số khách đã trả ở POS Cake đổi từ {core.tien(a['tra'])} sang {core.tien(pc.doc_don(tho, te)['tra'])}. Kiểm lại ở POS Cake")
    if not dung(tho):
        raise Loi(f"POS Cake tự đổi tổng tiền đơn này từ {core.tien(a['tong'])} sang {core.tien(pc.doc_don(tho, te)['tong'])}. Sửa tiền ở POS Cake cho đúng")
    return tho


def _than_sua(o, n, tho, khac, nhan, mon, lai=False):
    """Gửi ô khác nhau, kèm tiền đang có. Món chỉ đi kèm khi phải sửa tiền hay thiếu quà. Không gửi trạng thái."""
    d = tien_kem(tho)
    if khac & {'ten', 'sdt', 'dia_chi'}:
        dc = dict(tho['shipping_address']) if isinstance(tho.get('shipping_address'), dict) else {}
        if 'dia_chi' in khac:  # bỏ phường, huyện, tỉnh cũ để POS Cake tự đọc lại từ địa chỉ mới
            dc.update({k: None for k in dc if k.startswith(('province', 'district', 'commune', 'commnue', 'new_'))})
            dc.update(address=o['address'], full_address=o['address'])
        d['shipping_address'] = {**dc, 'full_name': o['receiver'], 'phone_number': o['phone']}
    if 'ghi_chu' in khac:
        d['note'] = o['note'] or ''
    if khac & {'tien', 'mon'}:
        d.update(_tien_moi(mon, tho, o['total'], o['ship'], nhan, lai))
        if o['pay'] != CK:
            d['cod'] = _chia(max(o['total'] - n['tra'], 0), nhan)
    if 'thu' in khac:
        d.update(transfer_money=max(pc.so(tho.get('transfer_money')), 0) + _chia(o['total'] - n['tra'], nhan), cod=0)
    return d


TEN_KHAC = {'mon': 'sản phẩm, quà tặng', 'ten': 'người nhận', 'sdt': 'số điện thoại', 'dia_chi': 'địa chỉ', 'ghi_chu': 'ghi chú', 'tien': 'tiền', 'thu': 'tiền chuyển khoản'}


def _sua(goi, v):
    """Đưa các ô CRM giữ sang POS Cake rồi đọc lại. Đúng sẵn thì không gửi gì, nên chạy lại bao nhiêu lần cũng được."""
    ma, tho, n = _doc_gon(goi, v)
    with core.LOCK:
        db = core.db()
        o, nhan = _tuoi(db, v), _nhan_tien(db)
        khac_mon, mon, moc = _so_mon(db, o, n)[0], _mon_pos(tho), _moc(db, v['oid'])
        doi, nhu_truoc = v['r']['tien'] == DOI, _nhu_truoc(db, v['r'], n)
        if doi or v['r']['viec'] == 'tao' and n['tt'] == pc.CHO:
            cua = _mon_crm(db, v['oid'], nhan)
            if doi:  # vừa sửa món, giá ở CRM: POS Cake nhận đúng các dòng của CRM
                mon, thieu_qua, khac_mon = cua, khac_mon or _khac_gia(cua, mon), False
            elif _cung_mon_ban(cua, mon):  # cùng hàng bán: POS Cake chỉ bỏ quà hoặc tự áp combo, đưa về đúng như CRM
                mon, thieu_qua, khac_mon = cua, khac_mon, False
            else:
                thieu_qua = False
        else:
            thieu_qua = False
    if v['r']['viec'] == 'huy':  # vừa hủy trong lúc đọc
        raise _Hoan()
    khac, bo = _khac(o, n, long=bool(v.get('vua_tao'))) | ({'mon'} if thieu_qua else set()), set()
    dau_cu = moc['dau'] if moc else ''
    if khac & {'tien', 'mon'} and doi and n['tt'] == pc.CHO and not nhu_truoc and dau_cu != _dau_tho(tho) and (v['r']['viec'] == 'sua' or dau_cu and not v.get('vua_tao')):
        raise Loi('Đơn vừa được sửa ở POS Cake nên CRM chưa ghi đè. So hai bên rồi chọn bản đúng')
    if doi and n['tra'] > o['total']:
        raise Loi(f"Khách đã trả {core.tien(n['tra'])} ở POS Cake, nhiều hơn tổng mới {core.tien(o['total'])}. Trả lại tiền thừa ở POS Cake trước")
    if khac & {'tien', 'mon'} and v['r']['viec'] == 'tao' and v['r']['tien'] != 1:
        if not doi and not v.get('vua_tao') and moc and moc['dau'] and moc['dau'] != _dau_tho(tho):
            raise Loi('Đơn vừa được sửa ở POS Cake trong lúc CRM chưa đẩy xong. So hai bên rồi chọn bản đúng')
        if not moc or not moc['dau']:
            _dat_moc(v['oid'], dau=_dau_tho(tho))
    if 'tien' in khac and moc and moc['tong'] >= 0 and not v['r']['tien'] and (n['tong'], n['ship']) != (moc['tong'], moc['ship']):
        raise Loi(f"POS Cake tự đổi tổng tiền đơn này từ {core.tien(moc['tong'])} sang {core.tien(n['tong'])}. So hai bên rồi chọn bản đúng")
    if 'tien' in khac:
        if v['r']['viec'] != 'tao' and not v['r']['tien']:  # chỉ sửa ghi chú, địa chỉ: tiền vừa đổi ở POS Cake để nguyên, xong việc thì chép về CRM
            bo = {'tien'}
            if 'thu' in khac:
                raise Loi(f"Tổng tiền ở POS Cake là {core.tien(n['tong'])}, CRM là {core.tien(o['total'])}, chưa ghi đã thu được. So hai bên rồi chọn bản đúng")
        elif khac_mon:
            raise Loi(f'{KHAC_MON}, CRM chưa đổi gì ở đó. So hai bên rồi lấy bản POS Cake về')
    khac -= bo
    if khac:
        if n['tt'] == pc.HUY:
            raise Loi('Đơn đã hủy ở POS Cake, không ghi đè được')
        if n['tt'] != pc.CHO and khac != {'thu'}:
            raise Loi(f"POS Cake đã chuyển đơn sang \"{n['tt']}\", không sửa được nữa")
        truoc, gui = tho, khac
        if not gui & {'tien', 'mon', 'thu'}:
            nho_tien(v['oid'], tho, v['ch']['tien_te'])
        goi.gui('PUT', f"/shops/{v['p']['shop']}/orders/{ma}", _than_sua(o, n, tho, khac, nhan, mon))
        ma, tho, n = _doc_gon(goi, v)
        if gui & {'tien', 'mon'} and 'tien' in _khac(o, n) and _gop_mon(_mon_pos(tho)) not in (_gop_mon(_mon_pos({'items': items(mon, 0)})), _gop_mon(_mon_pos(truoc))):
            raise Loi(VUA_SUA)  # không phải món CRM vừa gửi, cũng không phải món cũ: có người vừa sửa ở đó, gửi lần nữa là xóa mất món của họ
        if doi:  # lệnh sau có hỏng thì lần gửi lại vẫn nhận ra bản này do CRM vừa ghi
            _dat_moc(v['oid'], dau=_dau_tho(tho))
        if gui & {'tien', 'mon'} and 'tien' in _khac(o, n):  # giảm giá cả đơn đặt trên web không như đã đoán
            goi.gui('PUT', f"/shops/{v['p']['shop']}/orders/{ma}", _than_sua(o, n, tho, {'tien'}, nhan, mon, True))
            ma, tho, n = _doc_gon(goi, v)
        elif not gui & {'tien', 'mon', 'thu'}:
            n = pc.doc_don(giu_tien(goi, v['p']['shop'], ma, truoc, tho, v['ch']['tien_te']), v['ch']['tien_te'])
        khac = _khac(o, n, long=True) - bo
        if thieu_qua:
            with core.LOCK:
                khac |= {'mon'} if _so_mon(core.db(), o, n)[0] or doi and _khac_gia(mon, _mon_pos(tho)) else set()
        if khac:
            if khac & {'tien', 'mon'}:
                _dat_moc(v['oid'], dau=_dau_tho(_doc_gon(goi, v)[1]))
            if 'tien' in khac:  # tiền lệch ngay sau lệnh của CRM: lần gửi lại phải sửa cả tiền, không coi là POS Cake tự đổi
                with pc._ghi() as db:
                    _dat(db, v['oid'], tien=max(v['r']['tien'], 1))
            raise Loi('POS Cake nhận lệnh nhưng chưa đổi: ' + ', '.join(TEN_KHAC[k] for k in TEN_KHAC if k in khac))
        if doi:  # CRM sửa tiếp trong lúc gửi: lần sau nhận ra đây là bản mình vừa ghi
            _dat_moc(v['oid'], dau=_dau_tho(tho))
    v['n'] = n


def _huy(goi, v):
    ma, _, n = _doc_gon(goi, v)
    if n['tt'] != pc.HUY:
        if n['tt'] != pc.CHO:
            raise Loi(f"POS Cake đã chuyển đơn sang \"{n['tt']}\", không hủy từ CRM được")
        if n['ma_vd']:
            raise Loi(f"Đơn đã có mã vận đơn {n['ma_vd']}. Hủy vận đơn ở POS Cake trước")
        goi.gui('PUT', f"/shops/{v['p']['shop']}/orders/{ma}", {'status': 6})
        n = _doc_gon(goi, v)[2]
        if n['tt'] != pc.HUY:
            raise Loi('POS Cake nhận lệnh nhưng đơn chưa hủy')
    v['n'] = n


def _lam(goi, v):
    r = v['r']
    if not v['p'] and (r['nghi'] or time.time() - r['xep_luc'] > LAU):
        _tra(goi, v)
    if not v['p'] and r['viec'] == 'huy':  # chờ đủ lâu, tra đủ lần mà POS Cake không có: không còn gì để hủy
        return
    if not v['p']:
        _tao(goi, v)
    with core.LOCK:
        _tuoi(core.db(), v)
    (_huy if v['r']['viec'] == 'huy' else _sua)(goi, v)


def gui_mot(oid):
    """Làm một việc trong hàng đợi. Trả False nếu không có gì để làm. Không gọi khi đang giữ core.LOCK."""
    with _mot:
        v = _nhan(oid)
        if not v:
            return False
        try:
            khoa = lay_khoa(pc.NGUON)
            if not khoa:
                raise pc.LoiPancake('Chưa có khóa API của POS Cake', True)
            _lam(pc.Goi(khoa, 240), v)
            d = dict(tt='xong', loi='', lan=0, hen=0, xong=bay_gio(), tien=0)
        except _Hoan as e:
            d = e.d
        except pc.LoiPancake as e:
            d = _hong(v, e)
        except Loi as e:
            d = dict(tt='loi', loi=e.msg)
        except pc.KhongNhan as e:
            d = dict(tt='loi', loi=str(e))
        except Exception as e:  # không ghi nội dung lỗi, có thể kèm dữ liệu khách
            logging.error('Đẩy đơn: đơn #%s hỏng (%s)', oid, type(e).__name__)
            d = _hong(v, pc.LoiPancake('CRM gặp lỗi khi gửi đơn này', tam=True))
        _ket(v, d)
        return True


def _hong(v, e):
    if e.khoa:  # thử tiếp chỉ làm khóa bị chặn: cả hàng đợi nghỉ, chờ người sửa
        with pc._ghi() as db:
            ghi_cau_hinh(db, MA_CH, {**cau_hinh(db, MA_CH), 'dung': e.msg})
        return dict(tt='cho', hen=0, loi=e.msg)
    if not e.tam:
        return dict(tt='loi', loi=e.msg)
    lan = v['r']['lan']
    return dict(tt='cho', lan=lan + 1, hen=int(time.time()) + HEN[min(lan, len(HEN) - 1)], loi=e.msg)


# ---------- Vòng nền ----------
def _nha():
    """Ghi vào CRM các đơn POS Cake từng bị gác lại vì giống đơn đang nghi, nay đã rõ là đơn khác."""
    with pc._ghi() as db:
        ch = cau_hinh(db, pc.NGUON)
        for r in rows(db.execute('SELECT c.* FROM nguon_cho c JOIN nguon_don d USING(nguon,shop,ma_ngoai) WHERE c.nguon=? AND c.shop=? AND d.loi=? AND d.order_id IS NULL', (pc.NGUON, ch.get('shop', ''), CHO_RO))):
            n = json.loads(r['du_lieu'])
            if co_the_la(db, n):
                continue
            try:
                pc._trong_moc(db, lambda: pc.ghi_don(db, ch, n, lai=True))
            except pc.sqlite3.OperationalError:
                raise
            except Exception as e:
                logging.warning('Đẩy đơn: đơn POS gác lại chưa ghi được (%s)', type(e).__name__)


def chay():
    """Làm hết các việc đã tới hạn."""
    with _mot, pc._ghi() as db:
        if not bat(db):
            return
        _don_dep(db)
    for _ in range(20):  # đơn vừa bị sửa tiếp lúc đang gửi thì vòng sau làm lại
        with pc._ghi() as db:
            ds = [] if not bat(db) or cau_hinh(db, MA_CH).get('dung') else [r[0] for r in db.execute("SELECT order_id FROM pos_day WHERE tt='cho' AND hen<=? ORDER BY hen, xep_luc, order_id LIMIT 200", (int(time.time()),))]
        if not [oid for oid in ds if gui_mot(oid)]:
            break
    from . import pk_xn  # muộn để khỏi vòng
    pk_xn.chay()
    _nha()


def vong_lap():
    if not cho_phep():
        return
    cho = 5
    while True:
        goi = _thuc.wait(cho)
        _thuc.clear()
        cho = 20 if _that() else 300
        if core._db is None:  # phần mềm chưa mở xong dữ liệu
            cho = 3
            if goi:
                _thuc.set()
                time.sleep(1)
            continue
        if not goi and not _that():  # lúc kiểm thử chỉ chạy khi được đánh thức
            continue
        try:
            chay()
        except Exception as e:
            logging.error('Đẩy đơn: vòng đẩy gặp lỗi (%s)', type(e).__name__)
