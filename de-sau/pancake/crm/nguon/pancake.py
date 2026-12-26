"""Kéo đơn từ Pancake POS về CRM. Chỉ đọc (GET), không bao giờ ghi ngược lên Pancake.

Ba phần: gọi API (Goi) → đổi một đơn Pancake sang dạng gọn (doc_don, không đụng CSDL) → ghi vào CRM (ghi_don).
Mạng luôn gọi ngoài core.LOCK. Mốc lần sau chỉ lưu khi đã đọc trọn mọi trang, nên đứt giữa chừng thì lần sau đọc lại, không sót đơn.
"""
import datetime as dt
import email.utils
import http.client
import json
import logging
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from urllib.parse import urlencode, urlsplit

from .. import core, du_an, hang, rules
from ..core import Loi, bay_gio, chen, chuan_sdt, chuoi, cong_ngay, hom_nay, one, rows, sua
from . import cau_hinh, ghi_cau_hinh, lay_khoa

NGUON = 'pancake'
NHIP = 300        # giây giữa hai lần kéo
CHONG = 600       # đọc lùi lại so với mốc trước, bù lệch giờ và đơn ghi trễ
MOI_TRANG = 100
LO = 20           # số đơn mỗi lần giữ khóa ghi
HEN_GIAO = 5      # Pancake không có ngày hẹn giao: tạm tính số ngày này từ lúc tạo đơn
VN = dt.timezone(dt.timedelta(hours=7))

CHO, DANG, XONG, HUY, HOAN = 'Chờ giao', 'Đang giao', 'Giao thành công', 'Hủy đơn', 'Hoàn hàng'
TT = {**dict.fromkeys((0, 17, 11, 12, 13, 20, 1, 8, 9), CHO), 2: DANG, 4: DANG, 3: XONG, 16: XONG, 15: XONG, 5: HOAN, 6: HUY, 7: HUY}
TIEN_TE = {'VND': 1, 'VND100': 100}
CAN_SDT = 'Số điện thoại bị che hoặc chưa đúng'
LOI_LA = 'CRM chưa đọc được đơn này'
BO_QUA = 'Bỏ qua'
KHONG_THEO = '-'  # sp_ngoai.ma: hàng tặng, túi... không theo dõi trong CRM

# Đơn còn thiếu gì đó (SĐT, sản phẩm hay nhân viên chưa khớp): giữ bản gọn để khớp xong là ghi lại ngay, khỏi gọi mạng
core.SCHEMA += """
CREATE TABLE IF NOT EXISTS nguon_cho(nguon TEXT NOT NULL, shop TEXT NOT NULL, ma_ngoai TEXT NOT NULL, du_lieu TEXT NOT NULL, PRIMARY KEY(nguon, shop, ma_ngoai));
"""


# ---------- Gọi API ----------
class LoiPancake(Exception):
    """msg: lời cho người dùng, không bao giờ chứa khóa hay địa chỉ đã gọi. khoa=True: lỗi về khóa, phải dừng hẳn chờ người sửa."""
    def __init__(self, msg, khoa=False):
        super().__init__(msg)
        self.msg, self.khoa = msg, khoa


def goc():
    """Địa chỉ API. Chỉ bài kiểm được đổi, và chỉ đổi về chính máy này."""
    g = os.environ.get('PANCAKE_GOC', '').rstrip('/')
    try:
        u = urlsplit(g)
        if u.scheme == 'http' and u.hostname == '127.0.0.1' and not u.username:
            return g
    except ValueError:
        pass
    return 'https://pos.pages.fm/api/v1'


class _KhongChuyenHuong(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None  # khóa nằm trên đường dẫn, đi theo chuyển hướng là đưa khóa cho máy khác


_mo = urllib.request.build_opener(_KhongChuyenHuong, *([urllib.request.ProxyHandler({})] if goc().startswith('http:') else []))
_nhip_khoa, _lan_goi = threading.Lock(), 0.0


def _gian_cach():
    """Tối đa khoảng 8 lệnh mỗi giây, thấp hơn nhiều mức 30 của Pancake."""
    global _lan_goi
    with _nhip_khoa:
        cho = _lan_goi + .12 - time.monotonic()
        if cho > 0:
            time.sleep(cho)
        _lan_goi = time.monotonic()


def _loi_http(ma, than):
    """(LoiPancake, có nên thử lại)."""
    try:
        d = json.loads(than)
        so = str(d.get('error_code') or '') if isinstance(d, dict) else ''
    except ValueError:
        so = ''
    if so == '109':
        return LoiPancake('Pancake đang khóa tạm 5 phút vì khóa API sai nhiều lần. Kiểm tra lại khóa rồi thử sau', True), False
    if so == '114':
        return LoiPancake('Pancake chỉ cho phép một số địa chỉ mạng dùng khóa này. Mở giới hạn IP của khóa trong Pancake', True), False
    if ma in (401, 403):
        return LoiPancake('Pancake không nhận khóa API này, hoặc khóa thiếu quyền xem đơn hàng', True), False
    if ma == 429:
        return LoiPancake('Pancake báo gọi quá nhanh. CRM sẽ tự thử lại sau'), True
    if ma >= 500:
        return LoiPancake('Máy chủ Pancake đang gặp sự cố. CRM sẽ tự thử lại sau'), True
    if 300 <= ma < 400:
        return LoiPancake('Pancake trả về địa chỉ lạ, CRM không đi theo để giữ an toàn cho khóa'), False
    return LoiPancake(f'Pancake từ chối yêu cầu (mã {ma})'), False


class Goi:
    """Một lượt làm việc với Pancake. han: số giây tối đa cho cả lượt, dùng khi có người đang chờ trên màn hình."""
    def __init__(self, khoa, han=None):
        self.khoa, self.het = khoa, time.monotonic() + han if han else None
        self.gio = None  # giờ của Pancake lúc trả lời lần đầu (unix), để mốc không lệch theo đồng hồ máy này

    def get(self, duong, **q):
        url = f"{goc()}{duong}?{urlencode({**q, 'api_key': self.khoa})}"
        for lan in range(4):
            loi, cho = None, 2 ** lan
            _gian_cach()
            con = self.het - time.monotonic() if self.het else 30
            if con <= 0:
                raise LoiPancake('Pancake trả lời quá chậm. Thử lại sau ít phút')
            try:
                with _mo.open(urllib.request.Request(url, headers={'Accept': 'application/json', 'User-Agent': 'CRM'}), timeout=min(con, 30)) as r:
                    than = r.read(50_000_001)
                    if self.gio is None:
                        try:
                            self.gio = int(email.utils.parsedate_to_datetime(r.headers['Date']).timestamp())
                        except (TypeError, ValueError):
                            self.gio = int(time.time())
                d = json.loads(than)
                if isinstance(d, dict) and d.get('success') is not False:
                    return d
                loi, lai = _loi_http(403 if isinstance(d, dict) and str(d.get('error_code')) == '105' else 400, than)
            except urllib.error.HTTPError as e:
                try:
                    than = e.read(100_000)
                except (OSError, http.client.HTTPException):
                    than = b''
                loi, lai = _loi_http(e.code, than)
                try:
                    cho = min(max(float(e.headers.get('Retry-After') or cho), 0), 60)
                except ValueError:
                    pass
                e.close()
            except ValueError:
                loi, lai = LoiPancake('Pancake trả về nội dung không đọc được'), True
            except (OSError, http.client.HTTPException):
                loi, lai = LoiPancake('Không kết nối được tới Pancake. Kiểm tra mạng của máy chủ CRM'), True
            if not lai or lan == 3 or (self.het and time.monotonic() + cho >= self.het):
                break
            time.sleep(cho)
        raise loi from None

    def cua_hang(self):
        d = self.get('/shops')
        ds = d.get('shops') if isinstance(d.get('shops'), list) else d.get('data')
        if not isinstance(ds, list):
            raise LoiPancake('Pancake trả về danh sách cửa hàng không đọc được')
        return [{'id': str(s['id']), 'ten': chuoi(s.get('name'), 200) or f"Cửa hàng {s['id']}", 'tien_te': chuoi(s.get('currency'), 10) or 'VND'}
                for s in ds if isinstance(s, dict) and s.get('id')]

    def trang_don(self, shop, tu, trang, moi_truoc=False):
        """Đơn có cập nhật từ lúc tu (unix). Cận sau để mở (ngày mai): đơn vừa sửa trong lúc đang đọc không rơi khỏi tập, các trang không bị xô lệch."""
        d = self.get(f'/shops/{shop}/orders', page_size=MOI_TRANG, page_number=trang, updateStatus='updated_at', startDateTime=tu,
                     endDateTime=int(time.time()) + 86400, option_sort='inserted_at_desc' if moi_truoc else 'inserted_at_asc')
        if not isinstance(d.get('data'), list):
            raise LoiPancake('Pancake trả về danh sách đơn không đọc được')
        return d['data'], so(d.get('total_entries')), so(d.get('total_pages'))


# ---------- Đổi một đơn sang dạng gọn ----------
def so(v):
    try:
        return int(float(v or 0))
    except (TypeError, ValueError, OverflowError):
        return 0


def _utc(s):
    """Giờ Pancake là UTC, có khi không ghi múi giờ."""
    d = dt.datetime.fromisoformat(str(s))
    return d.replace(tzinfo=dt.timezone.utc) if d.tzinfo is None else d.astimezone(dt.timezone.utc)


def gio_vn(s):
    return _utc(s).astimezone(VN).strftime('%Y-%m-%dT%H:%M:%S')


def sdt_that(v):
    """Số bị che một phần ('098****123') không được coi là số thật, kể cả khi phần còn lại tình cờ đủ chữ số."""
    v = str(v or '')
    return '' if re.search(r'[^\d\s+().\-]', v) else chuan_sdt(v)


def _luc(o, ma):
    """Lúc đơn vào một trong các trạng thái ma (giờ Việt Nam), lấy lần gần nhất. Không có lịch sử thì lấy lúc cập nhật."""
    kq = ''
    for h in o.get('status_history') or []:
        if isinstance(h, dict) and h.get('status') is not None and so(h['status']) in ma and (h.get('updated_at') or h.get('inserted_at')):
            kq = max(kq, gio_vn(h.get('updated_at') or h['inserted_at']))
    return kq or gio_vn(o['updated_at'])


def _dong(i, nhan):
    v = i.get('variation_info') if isinstance(i.get('variation_info'), dict) else {}
    ten = chuoi(v.get('name') or i.get('name'), 150)
    ct = chuoi(v.get('detail'), 100)
    bt = {}
    for f in v.get('fields') or []:
        if isinstance(f, dict):
            k = core.bo_dau(f.get('name'))
            bt['mau_sac' if k.startswith(('mau', 'color')) else 'size' if k.startswith(('size', 'kich', 'co')) else k] = chuoi(f.get('value'), 40)
    return {'ma_ngoai': chuoi(i.get('variation_id') or i.get('product_id'), 80) or 'ten:' + ten[:70], 'ten': ' '.join(x for x in (ten, ct if ct not in ten else '') if x) or 'Hàng không tên',
            'ma': [chuoi(v.get(k), 40) for k in ('display_id', 'product_display_id', 'barcode') if v.get(k)],
            'mau_sac': bt.get('mau_sac', ''), 'size': bt.get('size', ''), 'so_luong': max(so(i.get('quantity')), 0), 'tra': max(so(i.get('returned_count')), 0),
            'gia': 0 if i.get('is_bonus_product') else max(so(v.get('retail_price')), 0) * nhan}


def doc_don(o, nhan=1):
    """Đơn Pancake → dict gọn. Lỗi dữ liệu thì ném ValueError, KeyError, TypeError; nơi gọi ghi đơn đó vào danh sách cần xử lý."""
    ma_tt = so(o['status'])
    if ma_tt not in TT:
        raise ValueError('trạng thái lạ')
    tt, dc = TT[ma_tt], o.get('shipping_address') if isinstance(o.get('shipping_address'), dict) else {}
    vc, nv = (o.get(k) if isinstance(o.get(k), dict) else {} for k in ('partner', 'assigning_seller'))
    t = {k: max(so(o.get(k)), 0) * nhan for k in ('total_price', 'total_discount', 'shipping_fee', 'cod', 'cash', 'prepaid', 'transfer_money')}
    ship = 0 if o.get('is_free_shipping') else t['shipping_fee']
    tong, tao = max(t['total_price'] - t['total_discount'], 0) + ship, gio_vn(o['inserted_at'])
    tra_truoc = t['cash'] + t['prepaid'] + t['transfer_money']
    thu = _luc(o, (16,)) if ma_tt == 16 else tao if tong and not t['cod'] and tra_truoc >= tong else ''
    ly_do = chuoi(o.get('returned_reason_name'), 300)
    return {
        'ma': str(o['id']), 'cap_nhat': _utc(o['updated_at']).strftime('%Y-%m-%dT%H:%M:%S.%f'), 'tt_goc': ma_tt, 'tt': tt, 'tao': tao,
        'ten': chuoi(o.get('bill_full_name') or dc.get('full_name'), 100), 'sdt': sdt_that(o.get('bill_phone_number')) or sdt_that(dc.get('phone_number')),
        'sdt_goc': chuoi(o.get('bill_phone_number'), 30), 'nhan_ten': chuoi(dc.get('full_name') or o.get('bill_full_name'), 100), 'nhan_sdt': sdt_that(dc.get('phone_number')),
        'dia_chi': chuoi(dc.get('full_address') or dc.get('address'), 500), 'tinh': chuoi(dc.get('province_name'), 100),
        'tien_hang': t['total_price'], 'giam': t['total_discount'], 'ship': ship, 'tong': tong, 'pay': 'COD' if t['cod'] or not tra_truoc else 'Chuyển khoản',
        'thu': '' if tt in (HUY, HOAN) else thu, 'xong': _luc(o, {XONG: (3, 15, 16), HUY: (6, 7), HOAN: (5,)}[tt]) if tt not in (CHO, DANG) else '',
        'ly_do': ly_do or ('Pancake báo hủy' if tt == HUY else 'Pancake báo hoàn') if tt in (HUY, HOAN) else '',
        'ma_vd': chuoi(vc.get('extend_code'), 60), 'nv': chuoi(nv.get('id'), 80), 'nv_ten': chuoi(nv.get('name'), 100),
        'dong': [d for d in (_dong(i, nhan) for i in o.get('items') or []) if d['so_luong']],
        'quang_cao': chuoi(o.get('ad_id'), 60), 'utm': [chuoi(o.get('p_utm_' + k), 200) for k in ('source', 'campaign', 'content')]}


# ---------- Khớp sản phẩm, nhân viên ----------
def tim_sp(db, d):
    """Mã sản phẩm trong CRM, KHONG_THEO, hoặc '' nếu chưa khớp. Ưu tiên bảng quản lý đã nối, rồi tới mã trùng nhau."""
    r = db.execute('SELECT ma FROM sp_ngoai WHERE nguon=? AND ma_ngoai=?', (NGUON, d['ma_ngoai'])).fetchone()
    if r and r[0]:
        return r[0]
    for m in d['ma']:
        k = db.execute('SELECT ma FROM san_pham WHERE lower(ma)=lower(?)', (m,)).fetchone()
        if k:
            return k[0]
    return ''


def ds_nv(db):
    """{mã người bán ở Pancake: {ten, uid}}. uid do quản lý chọn."""
    return cau_hinh(db, NGUON + '_nv')


def _ghi_dong(db, oid, n):
    """Ghi dòng hàng. Hàng chưa khớp không vào don_dong nhưng vẫn có tên và số lượng trên đơn. Trả True nếu còn hàng chưa khớp."""
    dong, khac, thieu = [], [], False
    for d in n['dong']:
        ma = tim_sp(db, d)
        db.execute("""INSERT INTO sp_ngoai(nguon,ma_ngoai,ma,ten) VALUES(?,?,?,?)
            ON CONFLICT(nguon,ma_ngoai) DO UPDATE SET ma=excluded.ma, ten=excluded.ten WHERE ma<>excluded.ma OR ten<>excluded.ten""", (NGUON, d['ma_ngoai'], ma, d['ten']))
        thieu |= not ma
        if ma in ('', KHONG_THEO):
            khac.append(f"{d['ten']} x{d['so_luong']}")
        else:
            dong.append({**d, 'ma': ma, **{k: '' for k in ('mau_sac', 'size') if k not in du_an.D['bien_the']}, 'tra': min(d['tra'], d['so_luong'])})
    khoa = lambda d: (d['ma'], d['mau_sac'], d['size'])
    cu = rows(db.execute('SELECT ma,mau_sac,size,so_luong,gia,tra FROM don_dong WHERE order_id=? ORDER BY id', (oid,)))
    da_tra = {khoa(d): d['tra'] for d in cu}
    for d in dong:  # khách đổi hàng ghi trong CRM thì số đã trả không bị Pancake đè mất
        d['tra'] = max(d['tra'], min(da_tra.get(khoa(d), 0), d['so_luong']))
    if [{k: d[k] for k in ('ma', 'mau_sac', 'size', 'so_luong', 'gia', 'tra')} for d in dong] != cu:
        hang.ghi_dong(db, oid, dong)
    chu = ', '.join(x for x in (hang.mo_ta(dong, hang.ten_sp(db)), *khac) if x)
    db.execute('UPDATE orders SET so_luong=?, hang=? WHERE id=? AND (so_luong<>? OR hang<>?)',
               (*(a := (sum(d['so_luong'] for d in n['dong']), chu[:500])), oid, *a))
    return thieu


# ---------- Ghi một đơn ----------
def _khach_moi(db, n, sdt, uid, cu):
    nay = bay_gio()
    src = 'Facebook Ads' if n['quang_cao'] and 'Facebook Ads' in core.NGUON else n['utm'][0] or 'Pancake'
    cid = chen(db, 'customers', dict(name=n['ten'] or 'Khách ' + sdt[-4:], phone=sdt, area=n['tinh'], dia_chi=n['dia_chi'], source=src, campaign=n['utm'][1],
                                     ad_content=n['utm'][2] or n['quang_cao'], owner_id=None if cu else uid, trong_kho=int(cu), created=n['tao'], updated=nay))
    c = rules.lay_khach(db, cid)
    rules.ghi(db, cid, None, 'he_thong', 'Thêm từ đơn Pancake')
    if db.execute('SELECT 1 FROM chan_so WHERE phone=?', (sdt,)).fetchone():
        rules.chan_lien_he(db, c, None, 'Số này đã từ chối liên hệ trước đây')
    return c


def _dat_cu(db, c, tt):
    """Đơn có từ trước khi bật kết nối: chỉ cập nhật trạng thái khách, không sinh việc."""
    rules.dat_tu_dong(db, c, rules.tt_tu_don(db, c['id']) or (tt if c['trong_kho'] and tt in (HUY, HOAN) else None), None, 'Đơn cũ từ Pancake')
    du_an.luat().sau_don(db, c['id'])


def _o_xong(n):
    return dict(status=n['tt'], delivered=min(n['xong'][:10], hom_nay()) if n['tt'] == XONG else '', closed_at=n['xong'], reason=n['ly_do'])


def _doi_tt(db, c, o, n, uid):
    """Đưa đơn o sang trạng thái của Pancake, đi qua đúng các bước như đơn làm tay."""
    truoc, moi, ma = o['status'], n['tt'], f"Đơn #{o['id']}"
    if truoc == moi:
        return
    if truoc in (XONG, HUY, HOAN) and moi not in (HUY, HOAN):  # đơn đã xong nay sống lại
        ve = CHO if moi == CHO else DANG
        sua(db, 'orders', o['id'], dict(status=ve, delivered='', closed_at='', reason=''))
        if not o['cu']:
            rules.lui_don(db, c, o, ve, uid, 'theo Pancake')
    sua(db, 'orders', o['id'], _o_xong(n))
    rules.ghi(db, c['id'], uid, 'don', f'{ma}: {truoc} → {moi} (theo Pancake)' + (f": {n['ly_do']}" if n['ly_do'] else ''), moi)
    if o['cu']:
        _dat_cu(db, c, moi)
    elif moi == XONG:
        rules.giao_thanh_cong(db, c, o['id'], min(n['xong'][:10], hom_nay()), uid)
    elif moi in (HUY, HOAN):
        rules.huy_hoan(db, c, o['id'], moi, uid, f"{moi} #{o['id']}, {n['ly_do']}")
    else:
        rules.dat_tu_dong(db, c, rules.tt_tu_don(db, c['id']), uid, ma)


def _don_moi(db, ch, n, sdt, uid):
    cu = n['tao'] < ch['moc_bat']
    c = one(db.execute('SELECT * FROM customers WHERE phone=?', (sdt,))) or _khach_moi(db, n, sdt, uid, cu)
    eta = cong_ngay(n['tao'], HEN_GIAO)
    oid = chen(db, 'orders', dict(
        customer_id=c['id'], user_id=uid if n['nv'] else c['owner_id'], nguon=NGUON, ma_ngoai=n['ma'], ma_vd=n['ma_vd'], subtotal=n['tien_hang'], discount=n['giam'], ship=n['ship'],
        total=n['tong'], receiver=n['nhan_ten'] or c['name'], phone=n['nhan_sdt'] or sdt, address=n['dia_chi'] or '(Pancake chưa có địa chỉ)', pay=n['pay'], eta=eta,
        paid_at=n['thu'], created=n['tao'], cu=int(cu), **(_o_xong(n) if cu else {'status': CHO})))
    thieu = _ghi_dong(db, oid, n)
    chu = db.execute('SELECT hang FROM orders WHERE id=?', (oid,)).fetchone()[0]
    rules.ghi(db, c['id'], uid, 'don', f"Đơn #{oid} từ Pancake (mã {n['ma']}): {chu}. Tổng {core.tien(n['tong'])}", n['tt'] if cu else CHO)
    sua(db, 'customers', c['id'], dict(updated=bay_gio(), **({} if c['solution'] else {'solution': chu[:300]})))
    if cu:
        _dat_cu(db, c, n['tt'])
        return oid, thieu
    co_viec = rules._viec_toi_han(db, c['id'])
    rules.chot_don(db, c, uid, oid, max(eta, hom_nay()))
    if not co_viec:  # khách tự đặt ở Pancake: không có cuộc gọi nào, đừng để báo cáo đếm thành một cuộc
        db.execute("UPDATE activities SET type='don', result=? WHERE customer_id=? AND type='lien_he' AND content=?", (CHO, c['id'], f'Chốt đơn #{oid}'))
    if uid and not c['owner_id'] and db.execute('SELECT 1 FROM users WHERE id=? AND active=1', (uid,)).fetchone():
        rules.giao_khach(db, c, uid, None)
    _doi_tt(db, c, one(db.execute('SELECT * FROM orders WHERE id=?', (oid,))), n, uid)
    return oid, thieu


def _don_cu(db, o, n, uid):
    """Đơn đã có trong CRM: chép phần Pancake quyết định."""
    c = rules.lay_khach(db, o['customer_id'])
    d = dict(subtotal=n['tien_hang'], discount=n['giam'], ship=n['ship'], total=n['tong'], pay=n['pay'], ma_vd=n['ma_vd'], receiver=n['nhan_ten'] or o['receiver'],
             phone=n['nhan_sdt'] or n['sdt'] or o['phone'], address=n['dia_chi'] or o['address'], paid_at=n['thu'], user_id=uid or o['user_id'])
    d = {k: v for k, v in d.items() if v != o[k]}
    sua(db, 'orders', o['id'], d)
    thieu = _ghi_dong(db, o['id'], n)
    if 'total' in d:
        rules.ghi(db, c['id'], uid, 'don', f"Đơn #{o['id']}: tổng tiền {core.tien(o['total'])} → {core.tien(n['tong'])} (theo Pancake)", o['status'])
    if uid and not c['owner_id'] and not o['cu'] and db.execute('SELECT 1 FROM users WHERE id=? AND active=1', (uid,)).fetchone():
        rules.giao_khach(db, c, uid, None)
    _doi_tt(db, c, o, n, uid)
    return thieu


def _ghi_so(db, ch, n, oid, loi, cho):
    """Sổ theo dõi: đơn ngoài nào đã vào đơn CRM nào, còn vướng gì."""
    k = (NGUON, ch['shop'], n['ma'])
    db.execute('INSERT OR REPLACE INTO nguon_don(nguon,shop,ma_ngoai,order_id,cap_nhat,tt_goc,loi,luc) VALUES(?,?,?,?,?,?,?,?)',
               (*k, oid, n['cap_nhat'], str(n['tt_goc']), loi, bay_gio()))
    if cho:
        db.execute('INSERT OR REPLACE INTO nguon_cho VALUES(?,?,?,?)', (*k, json.dumps(n, ensure_ascii=False)))
    else:
        db.execute('DELETE FROM nguon_cho WHERE nguon=? AND shop=? AND ma_ngoai=?', k)


def ghi_don(db, ch, n, lai=False, sdt=''):
    """Ghi một đơn gọn. lai=True: ghi lại sau khi quản lý khớp thêm. sdt: số quản lý nhập tay. Trả 'moi', 'sua', 'loi' hoặc '' (không có gì mới)."""
    so_cu = one(db.execute('SELECT * FROM nguon_don WHERE nguon=? AND shop=? AND ma_ngoai=?', (NGUON, ch['shop'], n['ma'])))
    if so_cu and not lai:
        if n['cap_nhat'] < so_cu['cap_nhat'] or (n['cap_nhat'] == so_cu['cap_nhat'] and so_cu['loi'] != LOI_LA):
            return ''
        if so_cu['loi'] == BO_QUA:
            db.execute('UPDATE nguon_don SET cap_nhat=?, tt_goc=? WHERE nguon=? AND shop=? AND ma_ngoai=?', (n['cap_nhat'], str(n['tt_goc']), NGUON, ch['shop'], n['ma']))
            return ''
    nv = ds_nv(db)
    if n['nv'] and nv.get(n['nv'], {}).get('ten') != n['nv_ten']:
        nv[n['nv']] = {'uid': None, **nv.get(n['nv'], {}), 'ten': n['nv_ten']}
        ghi_cau_hinh(db, NGUON + '_nv', nv)
    uid = nv[n['nv']]['uid'] if n['nv'] else None
    thieu_nv = bool(n['nv'] and not uid)
    o = one(db.execute('SELECT * FROM orders WHERE id=?', (so_cu['order_id'],))) if so_cu and so_cu['order_id'] else None
    if o:
        _ghi_so(db, ch, n, o['id'], '', _don_cu(db, o, n, uid) or thieu_nv)
        return 'sua'
    sdt = sdt or n['sdt']
    if n['tt_goc'] == 7 or (n['tt'] == HUY and not sdt):  # đơn nháp đã xóa trước khi CRM thấy: chỉ ghi sổ, không tạo khách rác
        _ghi_so(db, ch, n, None, '', False)
        return ''
    if not sdt:
        _ghi_so(db, ch, n, None, CAN_SDT, True)
        return 'loi'
    oid, thieu = _don_moi(db, ch, n, sdt, uid)
    _ghi_so(db, ch, n, oid, '', thieu or thieu_nv)
    return 'moi'


def _trong_moc(db, fn):
    """Chạy fn trong một điểm lưu: đơn này hỏng thì chỉ bỏ đơn này."""
    if not db.in_transaction:  # để cả lô chỉ lưu một lần
        db.execute('BEGIN')
    db.execute('SAVEPOINT mot_don')
    try:
        kq = fn()
    except BaseException:
        db.execute('ROLLBACK TO mot_don')
        db.execute('RELEASE mot_don')
        raise
    db.execute('RELEASE mot_don')
    return kq


def ghi_tho(db, ch, tho):
    """Một đơn thô từ Pancake. Đơn lạ không làm dừng cả lượt."""
    try:
        return _trong_moc(db, lambda: ghi_don(db, ch, doc_don(tho, TIEN_TE[ch['tien_te']])))
    except (Loi, ValueError, KeyError, TypeError, AttributeError) as e:
        ma = str(tho.get('id') or '') if isinstance(tho, dict) else ''
        logging.warning('Pancake: đơn %s chưa ghi được (%s)', ma or '?', type(e).__name__)
        if ma:
            db.execute("""INSERT INTO nguon_don(nguon,shop,ma_ngoai,tt_goc,loi,luc) VALUES(?,?,?,?,?,?)
                ON CONFLICT(nguon,shop,ma_ngoai) DO UPDATE SET loi=excluded.loi, luc=excluded.luc""", (NGUON, ch['shop'], ma, chuoi(tho.get('status'), 20), LOI_LA, bay_gio()))
        return 'loi'


def ghi_lai(db, loc=None):
    """Sau khi khớp thêm sản phẩm hoặc nhân viên: ghi lại các đơn đang chờ có dính tới. loc(n) chọn đơn."""
    ch, dem = cau_hinh(db, NGUON), 0
    for r in rows(db.execute('SELECT c.* FROM nguon_cho c JOIN nguon_don d USING(nguon,shop,ma_ngoai) WHERE c.nguon=? AND d.order_id IS NOT NULL', (NGUON,))):
        n = json.loads(r['du_lieu'])
        if loc is None or loc(n):
            _trong_moc(db, lambda: ghi_don(db, {**ch, 'shop': r['shop']}, n, lai=True))
            dem += 1
    return dem


# ---------- Vòng kéo ----------
TRANG_THAI = {'dang': False, 'da_doc': 0, 'tong': 0}
_mot_luot, _danh_thuc = threading.Lock(), threading.Event()


class _Dung(Exception):
    """Kết nối vừa bị tắt hoặc đổi trong lúc đang chạy."""


@contextmanager
def _ghi():
    with core.LOCK:
        db = core.db()
        try:
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise


def _keo(goi, ch, dem):
    """Đọc trọn các trang và ghi dần. Trang bị xô lệch làm thiếu đơn thì đọc lại một lần nữa."""
    tu = max(ch['moc'] - CHONG, 0)
    for _ in range(2):
        thay, trang, dau = set(), 1, None
        while True:
            ds, tong, so_trang = goi.trang_don(ch['shop'], tu, trang)
            dau = tong if dau is None else dau
            thay |= {str(o.get('id')) for o in ds if isinstance(o, dict)}
            TRANG_THAI.update(da_doc=len(thay), tong=max(tong, len(thay)))
            for i in range(0, len(ds), LO):
                with _ghi() as db:
                    nay = cau_hinh(db, NGUON)
                    if not nay.get('bat') or nay.get('lan') != ch['lan']:
                        raise _Dung
                    for o in ds[i:i + LO]:
                        kq = ghi_tho(db, ch, o)
                        if kq:
                            dem[kq] += 1
                time.sleep(.01)  # nhường người đang dùng phần mềm
            if trang >= so_trang or not ds:
                break
            trang += 1
        if len(thay) >= min(dau, tong):
            return
    raise LoiPancake('Pancake trả về thiếu đơn so với tổng số. CRM sẽ đọc lại ở lần sau')


def keo():
    """Một lượt kéo đơn. Trả False nếu chưa bật hoặc đang có lượt khác."""
    if not _mot_luot.acquire(blocking=False):
        return False
    try:
        khoa = lay_khoa(NGUON)
        with _ghi() as db:
            ch = cau_hinh(db, NGUON)
            if not ch.get('bat') or not khoa:
                return False
            rid = chen(db, 'nguon_chay', dict(nguon=NGUON, bat_dau=bay_gio()))
            db.execute('DELETE FROM nguon_chay WHERE nguon=? AND id<?', (NGUON, rid - 300))
        TRANG_THAI.update(dang=True, da_doc=0, tong=0)
        goi, dem, loi, dung = Goi(khoa), {'moi': 0, 'sua': 0, 'loi': 0}, '', ''
        try:
            _keo(goi, ch, dem)
        except _Dung:
            loi = 'Đã dừng vì kết nối vừa được tắt hoặc đổi'
        except LoiPancake as e:
            loi, dung = e.msg, e.msg if e.khoa else ''
        except Exception as e:  # không ghi nội dung lỗi, có thể kèm dữ liệu khách
            logging.error('Pancake: lượt kéo hỏng (%s)', type(e).__name__)
            loi = 'CRM gặp lỗi khi ghi đơn, sẽ đọc lại ở lần sau'
        with _ghi() as db:
            sua(db, 'nguon_chay', rid, dict(xong=bay_gio(), so_moi=dem['moi'], so_sua=dem['sua'], so_loi=dem['loi'], loi=loi))
            nay = cau_hinh(db, NGUON)
            if nay.get('lan') == ch['lan'] and nay.get('bat'):
                ghi_cau_hinh(db, NGUON, {**nay, 'dung': dung, **({} if loi else {'moc': goi.gio})})
        return True
    finally:
        TRANG_THAI['dang'] = False
        _mot_luot.release()


def danh_thuc():
    """Kéo ngay, không chờ tới nhịp."""
    _danh_thuc.set()


def vong_lap():
    cho = 15
    while True:
        goi_ngay = _danh_thuc.wait(cho)
        _danh_thuc.clear()
        cho = NHIP
        if core._db is None:  # phần mềm chưa mở xong dữ liệu
            cho = 5
            continue
        try:
            with core.doc() as db:
                ch = cau_hinh(db, NGUON)
            if ch.get('bat') and (goi_ngay or not ch.get('dung')):  # khóa sai thì chờ người sửa, không gõ cửa mãi
                keo()
        except Exception as e:
            logging.error('Pancake: vòng kéo đơn gặp lỗi (%s)', type(e).__name__)


def cau_hinh_bat(cu, cua_hang, ngay):
    """Cấu hình khi bật. Bật lại cùng cửa hàng thì đọc tiếp từ mốc cũ nếu mốc đó xa hơn, để không hụt khoảng đã tắt."""
    nay = int(time.time())
    moc = nay - ngay * 86400
    if cu.get('shop') == cua_hang['id'] and cu.get('moc'):
        moc = min(moc, cu['moc'])
    return dict(bat=True, lan=secrets.token_hex(4), shop=cua_hang['id'], ten_shop=cua_hang['ten'], tien_te=cua_hang['tien_te'], moc=moc,
                moc_bat=dt.datetime.now(VN).strftime('%Y-%m-%dT%H:%M:%S'), ngay=ngay, dung='')
