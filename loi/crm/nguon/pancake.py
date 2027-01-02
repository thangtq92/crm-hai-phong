"""Kéo đơn từ Pancake POS về CRM. Chiều ngược lại (CRM đẩy sang) ở pk_day.py, dùng chung Goi.gui; dự án không khai "day" thì chỉ đọc.

Ba phần: gọi API (Goi) → đổi một đơn Pancake sang dạng gọn (doc_don, không đụng CSDL) → ghi vào CRM (ghi_don).
Mạng luôn gọi ngoài core.LOCK. Mốc lần sau chỉ lưu khi đã đọc trọn mọi trang, nên đứt giữa chừng thì lần sau đọc lại, không sót đơn.
Mỗi đêm: cập nhật danh mục, đọc lại 7 ngày kèm đơn đã xóa, đối chiếu số đơn và tiền từng ngày.
Khóa chống trùng là system_id (số nội bộ); id là mã nhân viên nhìn thấy, có thể đổi.
"""
import datetime as dt
import email.utils
import http.client
import json
import logging
import os
import re
import secrets
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from urllib.parse import urlencode, urlsplit

from .. import cham_lai, core, du_an, hang, rules
from ..core import Loi, bay_gio, chen, chuan_sdt, chuoi, cong_ngay, hom_nay, one, rows, sua
from ..doanh_so import POS_GOC
from . import cau_hinh, ghi_cau_hinh, lay_khoa, nhip_api

NGUON = 'pancake'
NHIP = 60         # giây giữa hai lần kéo; không có gì mới thì mỗi lần chỉ tốn ba lệnh đọc
CHONG = 600       # đọc lùi lại so với mốc trước, bù lệch giờ và đơn ghi trễ
MOI_TRANG = 100
LO = 20           # số đơn mỗi lần giữ khóa ghi
QUET = 7          # ngày đọc lại mỗi đêm
HEN_GIAO = 5      # Pancake không có ngày hẹn giao: ước tính bằng số ngày này từ lúc tạo đơn, màn Đơn hàng ghi rõ là ước tính (henTam trong don.js, đổi số thì đổi cả hai)
VN = dt.timezone(dt.timedelta(hours=7))

CHO, DANG, XONG, HUY, HOAN = 'Chờ giao', 'Đang giao', 'Giao thành công', 'Hủy đơn', 'Hoàn hàng'
TT = {**dict.fromkeys((0, 17, 11, 12, 13, 20, 1, 8, 9), CHO), 2: DANG, 4: DANG, 3: XONG, 16: XONG, 15: XONG, 5: HOAN, 6: HUY, 7: HUY}
TIEN_TE = {'VND': 1, 'VND100': 100}
CHIA = ('page', 'nguon', 'kho')  # một cửa hàng POS gộp nhiều nơi bán: tách theo Page, nguồn đơn hay kho
TU_POS = 'Lấy từ POS Cake'
CAN_SDT = 'Số điện thoại bị che hoặc chưa đúng'
LOI_LA = 'CRM chưa đọc được đơn này'
BO_QUA = 'Bỏ qua'
BAN_DOC = 6         # cách đọc đơn đổi thì tăng số này: CRM tự đọc lại mọi đơn đã có một lần
KHONG_THEO = '-'  # sp_ngoai.ma: hàng tặng, túi... không theo dõi trong CRM

# Đơn còn thiếu gì đó (SĐT, sản phẩm hay nhân viên chưa khớp): giữ bản gọn để khớp xong là ghi lại ngay, khỏi gọi mạng
core.SCHEMA += """
CREATE TABLE IF NOT EXISTS nguon_cho(nguon TEXT NOT NULL, shop TEXT NOT NULL, ma_ngoai TEXT NOT NULL, du_lieu TEXT NOT NULL, PRIMARY KEY(nguon, shop, ma_ngoai));
CREATE TABLE IF NOT EXISTS don_pos(order_id INTEGER PRIMARY KEY, shop TEXT NOT NULL, ma TEXT NOT NULL, tt_goc INTEGER NOT NULL, page_id TEXT NOT NULL DEFAULT '', page TEXT NOT NULL DEFAULT '', tinh TEXT NOT NULL DEFAULT '',
  nguon TEXT NOT NULL DEFAULT '', kho_id TEXT NOT NULL DEFAULT '', kho TEXT NOT NULL DEFAULT '', san TEXT NOT NULL DEFAULT '', quang_cao TEXT NOT NULL DEFAULT '', bai_viet TEXT NOT NULL DEFAULT '',
  utm_nguon TEXT NOT NULL DEFAULT '', utm_camp TEXT NOT NULL DEFAULT '', utm_noi_dung TEXT NOT NULL DEFAULT '', marketer TEXT NOT NULL DEFAULT '', the TEXT NOT NULL DEFAULT '[]',
  gui_luc TEXT NOT NULL DEFAULT '', ve_luc TEXT NOT NULL DEFAULT '', hoan_luc TEXT NOT NULL DEFAULT '', lan_giao INTEGER NOT NULL DEFAULT 0, loi_giao TEXT NOT NULL DEFAULT '', ly_do_hoan TEXT NOT NULL DEFAULT '', phi_vc INTEGER NOT NULL DEFAULT 0,
  hang_tt TEXT NOT NULL DEFAULT '', hang_chu TEXT NOT NULL DEFAULT '', hang_noi TEXT NOT NULL DEFAULT '', hang_luc TEXT NOT NULL DEFAULT '', hanh_trinh TEXT NOT NULL DEFAULT '[]', buu_ta TEXT NOT NULL DEFAULT '', buu_ta_sdt TEXT NOT NULL DEFAULT '',
  hut_luc TEXT NOT NULL DEFAULT '', hut_ly_do TEXT NOT NULL DEFAULT '', giao_lai INTEGER NOT NULL DEFAULT 0, buoc_luc TEXT NOT NULL DEFAULT '',
  da_tra INTEGER NOT NULL DEFAULT -1, cod INTEGER NOT NULL DEFAULT -1);  -- khách đã trả trước, COD còn thu; -1 = chưa biết
CREATE INDEX IF NOT EXISTS i_don_pos_ma ON don_pos(shop, ma);
CREATE TABLE IF NOT EXISTS pos_sp(ma TEXT PRIMARY KEY, ten TEXT NOT NULL DEFAULT '', nhom TEXT NOT NULL DEFAULT '', thuoc_tinh TEXT NOT NULL DEFAULT '[]', gia INTEGER, mau_sac TEXT, size TEXT, gia_von INTEGER,
  dang_ban INTEGER NOT NULL DEFAULT 1, anh TEXT NOT NULL DEFAULT '[]', url TEXT NOT NULL DEFAULT '[]');
"""


class KhongNhan(ValueError):
    """Đơn đọc được nhưng CRM không nhận. Lời báo hiện ở mục Cần xử lý."""


# ---------- Gọi API ----------
class LoiPancake(Exception):
    """msg: lời cho người dùng, không bao giờ chứa khóa hay địa chỉ đã gọi. khoa=True: lỗi về khóa, phải dừng hẳn chờ người sửa.
    mo_ho=True: lệnh ghi không rõ POS Cake đã nhận chưa. tam=True: lỗi tạm, để lâu tự hết."""
    def __init__(self, msg, khoa=False, mo_ho=False, tam=False):
        super().__init__(msg)
        self.msg, self.khoa, self.mo_ho, self.tam = msg, khoa, mo_ho, tam or mo_ho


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


_mo = nhip_api.Cua('pancake', urllib.request.build_opener(_KhongChuyenHuong, *([urllib.request.ProxyHandler({})] if goc().startswith('http:') else [])))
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
        return LoiPancake('POS Cake đang khóa tạm 5 phút vì khóa API sai nhiều lần. Kiểm tra lại khóa rồi thử sau', True), False
    if so == '114':
        return LoiPancake('POS Cake chỉ cho phép một số địa chỉ mạng dùng khóa này. Mở giới hạn IP của khóa trong POS Cake', True), False
    if ma in (401, 403):
        return LoiPancake('POS Cake không nhận khóa API này, hoặc khóa thiếu quyền xem đơn hàng', True), False
    if ma == 429:
        return LoiPancake('POS Cake báo gọi quá nhanh. CRM sẽ tự thử lại sau'), True
    if ma >= 500:
        return LoiPancake('Máy chủ POS Cake đang gặp sự cố. CRM sẽ tự thử lại sau'), True
    if 300 <= ma < 400:
        return LoiPancake('POS Cake trả về địa chỉ lạ, CRM không đi theo để giữ an toàn cho khóa'), False
    return LoiPancake(f'POS Cake từ chối yêu cầu (mã {ma})'), False


# POS Cake báo lỗi bằng tiếng Anh: thêm chữ chỉ đúng chỗ sai để người dùng biết sửa gì
CHO_SAI = {'phone': 'số điện thoại', 'address': 'địa chỉ', 'province': 'địa chỉ', 'district': 'địa chỉ', 'commune': 'địa chỉ', 'ward': 'địa chỉ', 'variation': 'sản phẩm', 'product': 'sản phẩm', 'item': 'sản phẩm', 'warehouse': 'kho'}


def _loi_ghi(ma, than, khoa):
    """Lỗi của một lệnh ghi, kèm lý do POS Cake đưa ra (đã bỏ khóa và số điện thoại)."""
    try:
        d = json.loads(than)
    except ValueError:
        d = {}
    d = d if isinstance(d, dict) else {}
    if str(d.get('error_code')) == '105':
        ma = 403
    elif str(d.get('error_code')) == '106':
        ma = 429
    if ma < 500 and ma not in (408, 429) and (ma in (401, 403) or d.get('permission')) and str(d.get('error_code')) not in ('105', '109', '114'):
        return LoiPancake('Khóa API của POS Cake chưa có quyền tạo, sửa đơn. Cấp quyền ở POS Cake rồi bật lại chiều đẩy', True)
    loi, lai = _loi_http(ma, than)
    loi.mo_ho, loi.tam = ma >= 500 or ma == 408, lai or ma == 408
    if not (loi.khoa or loi.tam) and not 300 <= ma < 400:
        ly_do = d.get('message') if isinstance(d.get('message'), str) else d.get('error') if isinstance(d.get('error'), str) else ''
        ly_do = re.sub(r'\+?\d[\d\s.\-()]{6,}\d', '(số)', ' '.join(ly_do.replace(khoa, '').split()))[:200]
        sai = next((v for k, v in CHO_SAI.items() if k in ly_do.lower()), '')
        loi.msg = f"POS Cake không nhận{' ' + sai if sai else ''}: {ly_do}" if ly_do else loi.msg
        if ma == 404 and ('cửa hàng' in ly_do.lower() or 'shop' in ly_do.lower()):  # khóa chỉ đọc cũng bị trả lời như vậy
            loi.msg += '. Nếu CRM vẫn lấy đơn về được thì khóa đang ở chế độ Chỉ đọc: vào POS Cake, tắt Chỉ đọc và cho khóa quyền tạo, sửa đơn'
    return loi


class Goi:
    """Một lượt làm việc với Pancake. han: số giây tối đa cho cả lượt, dùng khi có người đang chờ trên màn hình."""
    def __init__(self, khoa, han=None):
        self.khoa, self.het = khoa, time.monotonic() + han if han else None
        self.gio = None  # giờ của Pancake lúc trả lời lần đầu (unix), để mốc không lệch theo đồng hồ máy này

    def get(self, duong, **q):
        url = f"{goc()}{duong}?{urlencode({**q, 'api_key': self.khoa}, doseq=True)}"
        for lan in range(4):
            loi, cho = None, 2 ** lan
            _gian_cach()
            con = self.het - time.monotonic() if self.het else 30
            if con <= 0:
                raise LoiPancake('POS Cake trả lời quá chậm. Thử lại sau ít phút', tam=True)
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
                loi, lai = LoiPancake('POS Cake trả về nội dung không đọc được'), True
            except (OSError, http.client.HTTPException):
                loi, lai = LoiPancake('Không kết nối được tới POS Cake. Kiểm tra mạng của máy chủ CRM'), True
            if not lai or lan == 3 or (self.het and time.monotonic() + cho >= self.het):
                break
            time.sleep(cho)
        loi.tam = lai
        raise loi from None

    def gui(self, phuong_thuc, duong, than, thu_lai=False):
        """Lệnh ghi (POST, PUT). POST không bao giờ tự gửi lại; thu_lai chỉ dành cho PUT, vì ghi lại cùng nội dung thì không sinh thêm gì.
        Không rõ POS Cake đã nhận chưa thì LoiPancake có mo_ho=True: nơi gọi phải đọc lại trước khi gửi tiếp."""
        url, du_lieu = f"{goc()}{duong}?{urlencode({'api_key': self.khoa})}", json.dumps(than, ensure_ascii=False).encode()
        loi = None
        for lan in range(3 if thu_lai and phuong_thuc == 'PUT' else 1):
            if lan:
                if self.het and time.monotonic() + 2 ** lan >= self.het:
                    break
                time.sleep(2 ** lan)
            _gian_cach()
            con = self.het - time.monotonic() if self.het else 30
            if con <= 0:
                raise loi or LoiPancake('POS Cake trả lời quá chậm. Thử lại sau ít phút', tam=True)
            try:
                with _mo.open(urllib.request.Request(url, du_lieu, {'Accept': 'application/json', 'Content-Type': 'application/json', 'User-Agent': 'CRM'}, method=phuong_thuc), timeout=min(con, 30)) as r:
                    tra = r.read(50_000_001)
                d = json.loads(tra)
                if isinstance(d, dict) and d.get('success') is not False:
                    return d
                loi = _loi_ghi(400, tra, self.khoa) if isinstance(d, dict) else LoiPancake('POS Cake trả về nội dung không đọc được', mo_ho=True)
            except urllib.error.HTTPError as e:
                try:
                    tra = e.read(100_000)
                except (OSError, http.client.HTTPException):
                    tra = b''
                loi = _loi_ghi(e.code, tra, self.khoa)
                e.close()
            except ValueError:
                loi = LoiPancake('POS Cake trả về nội dung không đọc được', mo_ho=True)
            except (OSError, http.client.HTTPException):
                loi = LoiPancake('Mất kết nối với POS Cake lúc đang gửi', mo_ho=True)
            if not loi.tam:
                break
        raise loi from None

    def cua_hang(self):
        d = self.get('/shops')
        ds = d.get('shops') if isinstance(d.get('shops'), list) else d.get('data')
        if not isinstance(ds, list):
            raise LoiPancake('POS Cake trả về danh sách cửa hàng không đọc được')
        return [{'id': str(s['id']), 'ten': chuoi(s.get('name'), 200) or f"Cửa hàng {s['id']}", 'tien_te': chuoi(s.get('currency'), 10) or 'VND',
                 'page': {str(p['id']): chuoi(p.get('name'), 100) for p in s.get('pages') or [] if isinstance(p, dict) and p.get('id') and p.get('name')}}
                for s in ds if isinstance(s, dict) and s.get('id')]

    def trang_don(self, shop, tu, trang, moi_truoc=False, ca_xoa=False, tim=''):
        """Đơn có cập nhật từ lúc tu (unix). Cận sau để mở (ngày mai): đơn vừa sửa trong lúc đang đọc không rơi khỏi tập, các trang không bị xô lệch."""
        d = self.get(f'/shops/{shop}/orders', page_size=MOI_TRANG, page_number=trang, updateStatus='updated_at', startDateTime=tu,
                     endDateTime=int(time.time()) + 86400, option_sort='inserted_at_desc' if moi_truoc else 'inserted_at_asc',
                     **({'include_removed': 1} if ca_xoa else {}), **({'search': tim} if tim else {}))
        if not isinstance(d.get('data'), list):
            raise LoiPancake('POS Cake trả về danh sách đơn không đọc được')
        return d['data'], so(d.get('total_entries')), so(d.get('total_pages'))

    def doc_het(self, duong, ten_trang='page_number', **q):
        """Mọi dòng của một danh sách nhiều trang."""
        kq, thay = [], set()
        for trang in range(1, 501):
            d = self.get(duong, page_size=MOI_TRANG, **{ten_trang: trang}, **q)
            ds = d.get('data') if isinstance(d.get('data'), list) else []
            moi = [x for x in ds if isinstance(x, dict) and (x.get('id') is None or str(x['id']) not in thay)]
            thay |= {str(x.get('id')) for x in moi}
            kq += moi
            if not moi or (d.get('total_pages') is not None and trang >= so(d['total_pages'])):  # có danh sách không báo số trang: đọc tới khi hết dòng mới
                break
        return kq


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
    return kq or gio_vn(o.get('last_update_status_at') or o['updated_at'])


def _loai_bt(k):
    """Tên thuộc tính ở POS Cake (đã bỏ dấu) → ô của CRM."""
    return 'mau_sac' if k.startswith(('mau', 'color', 'colour')) else 'size' if k in ('co', 'sz') or k.startswith(('size', 'kich')) else k


def _dong(i, nhan):
    v = i.get('variation_info') if isinstance(i.get('variation_info'), dict) else {}
    ten = chuoi(v.get('name') or i.get('name'), 150)
    ct = chuoi(v.get('detail'), 100)
    bt = {}
    for f in v.get('fields') or []:
        if isinstance(f, dict):
            k = core.bo_dau(f.get('name'))
            bt[_loai_bt(k)] = chuoi(f.get('value'), 40)
    return {'ma_ngoai': chuoi(i.get('variation_id') or i.get('product_id'), 80) or 'ten:' + ten[:70], 'ten': ' '.join(x for x in (ten, ct if ct not in ten else '') if x) or 'Hàng không tên',
            'ma': [chuoi(v.get(k), 40) for k in ('product_display_id', 'display_id', 'barcode') if v.get(k)],
            'mau_sac': bt.get('mau_sac', ''), 'size': bt.get('size', ''), 'so_luong': max(so(i.get('quantity')), 0), 'tra': max(so(i.get('returned_count')), 0),
            'tang': int(bool(i.get('is_bonus_product'))), 'gia': 0 if i.get('is_bonus_product') else max(so(v.get('retail_price')), 0) * nhan}


def _tien(o, nhan):
    """(tiền hàng, giảm, phí giao gồm phụ thu, tổng, đã trả trước, lệch). Tổng phải bằng COD + đã trả; tài liệu không nói rõ total_price đã trừ giảm giá chưa
    và cổng nào nằm sẵn trong prepaid, nên lấy cách tính nào khớp với số phải thu của chính đơn đó. Không cách nào khớp thì báo lệch."""
    t = lambda *k: sum(max(so(o.get(x)), 0) for x in k) * nhan
    hang_, giam, phi, cod = t('total_price'), t('total_discount'), (0 if o.get('is_free_shipping') else t('shipping_fee')) + t('surcharge'), t('cod')
    ca_dong = giam + sum(max(so(i.get('total_discount')), 0) for i in o.get('items') or [] if isinstance(i, dict)) * nhan  # giảm giá ghi theo từng món nằm ngoài total_discount
    co_ban, mot_o = t('cash', 'prepaid', 'transfer_money'), max(t('prepaid'), t('cash', 'transfer_money'))  # prepaid của POS Cake là tổng của cash, transfer_money (đo 25/12/2026)
    them = t('charged_by_qrpay', 'charged_by_momo', 'charged_by_card', 'charged_by_fundiin', 'charged_by_kredivo')  # VNPay luôn nằm trong prepaid
    da = hang_ + phi  # total_price là giá trước giảm, hoặc đã trừ giảm
    for g in dict.fromkeys((ca_dong, giam)):
        chua = max(hang_ - g, 0) + phi
        for tra in (co_ban, co_ban + them, mot_o):
            if cod + tra == chua:
                return hang_, g, phi, chua, tra, False
    for tra in (co_ban, co_ban + them) if giam else ():
        if cod + tra == da:
            return hang_ + giam, giam, phi, da, tra, False
    tra = mot_o or them
    return hang_, ca_dong, phi, max(hang_ - ca_dong, 0) + phi, tra, bool(cod or tra)


def ma_vd(vc):
    """Mã vận đơn in trên phiếu và tra được ở hãng. Viettel Post để mã ở order_number_vtp, extend_code chỉ là số POS Cake gửi đi; hãng khác thì order_number_vtp là mã phân tuyến."""
    ma = chuoi(vc.get('extend_code'), 60)
    if so(vc.get('partner_id')) == 3:  # hãng chưa cấp mã, hoặc từ chối: 'PKE' + số nội bộ không phải mã vận đơn
        return chuoi(vc.get('order_number_vtp'), 60) or ('' if ma.startswith('PKE') else ma)
    return ma


def _gop_dong(ds):
    """Cùng một loại hàng, cùng giá mà tách nhiều dòng (để chia giảm giá cho chẵn) là một dòng."""
    kq = {}
    for d in ds:
        k = d['ma_ngoai'], d['gia'], d['tang']
        if k in kq:
            kq[k].update(so_luong=kq[k]['so_luong'] + d['so_luong'], tra=kq[k]['tra'] + d['tra'])
        else:
            kq[k] = d
    return list(kq.values())


def _luc_dau(o, ma):
    """Lần đầu đơn vào một trong các trạng thái ma, '' nếu chưa từng."""
    kq = [gio_vn(h.get('updated_at') or h['inserted_at']) for h in o.get('status_history') or [] if isinstance(h, dict) and h.get('status') is not None and so(h['status']) in ma and (h.get('updated_at') or h.get('inserted_at'))]
    return min(kq, default='')


def _them(o, vc, kho, ma_tt, nhan):
    """Phần chỉ POS Cake có, cho màn Hàng hoàn và báo cáo Nguồn bán (bảng don_pos)."""
    from . import pk_hanh_trinh as ht  # muộn để khỏi vòng
    mk = o.get('marketer') if isinstance(o.get('marketer'), dict) else {}
    luc = lambda ma: _luc_dau(o, ma) or (_luc(o, ma) if ma_tt in ma else '')
    return {'page_id': chuoi(o.get('page_id'), 60), 'nguon': chuoi(o.get('account_name'), 100), 'kho_id': chuoi(o.get('warehouse_id'), 60), 'kho': chuoi(kho.get('name'), 100),
            'san': chuoi(o.get('marketplace_id'), 60), 'quang_cao': chuoi(o.get('ad_id'), 60), 'bai_viet': chuoi(o.get('post_id'), 80), 'utm_nguon': chuoi(o.get('p_utm_source'), 200),
            'utm_camp': chuoi(o.get('p_utm_campaign'), 200), 'utm_noi_dung': chuoi(o.get('p_utm_content'), 200), 'marketer': chuoi(mk.get('name'), 100),
            'the': json.dumps([chuoi(x.get('name'), 60) for x in o.get('tags') or [] if isinstance(x, dict) and x.get('name')][:20], ensure_ascii=False),
            'gui_luc': _luc_dau(o, (2,)) or ht.lay_hang(vc) or luc((2,)), 've_luc': luc((4,)), 'hoan_luc': luc((5, 15)), 'lan_giao': so(vc.get('count_of_delivery')), 'loi_giao': gio_vn(vc['first_undeliverable_at']) if vc.get('first_undeliverable_at') else '',
            'ly_do_hoan': chuoi(o.get('returned_reason_name'), 300), 'phi_vc': max(so(o.get('partner_fee')), 0) * nhan, **ht.doc(o, vc), 'theo_so': ht.theo_so(o), 'so_gop': ht.so_gop(o)}


def doc_don(o, tien_te='VND'):
    """Đơn Pancake → dict gọn. Lỗi dữ liệu thì ném ValueError, KeyError, TypeError; nơi gọi ghi đơn đó vào danh sách cần xử lý."""
    ma_tt, te = so(o['status']), chuoi(o.get('order_currency'), 10) or tien_te
    if ma_tt not in TT:
        raise KhongNhan(f'Trạng thái lạ ở POS Cake (mã {ma_tt})')
    if te not in TIEN_TE:
        raise KhongNhan(f'Đơn tính bằng {te}, CRM chỉ nhận tiền Việt')
    nhan = TIEN_TE[te]
    tt, dc = TT[ma_tt], o.get('shipping_address') if isinstance(o.get('shipping_address'), dict) else {}
    vc, nv = (o.get(k) if isinstance(o.get(k), dict) else {} for k in ('partner', 'assigning_seller'))
    tien_hang, giam, ship, tong, tra_truoc, lech = _tien(o, nhan)
    cod, tao = so(o.get('cod')) > 0, gio_vn(o['inserted_at'])
    thu = _luc(o, (16,)) if ma_tt == 16 else tao if tong and not cod and tra_truoc >= tong else ''
    ly_do, kho = chuoi(o.get('returned_reason_name'), 300), o.get('warehouse_info') if isinstance(o.get('warehouse_info'), dict) else {}
    lan = so(vc.get('count_of_delivery'))
    nhac = 'Đang hoàn về' if ma_tt == 4 else ('Giao chưa được' + (f', đã thử {lan} lần' if lan else '')) if ma_tt == 2 and vc.get('first_undeliverable_at') else ''
    return {
        'ma': str(o['system_id']), 'so': str(o['id']), 'cap_nhat': _utc(o['updated_at']).strftime('%Y-%m-%dT%H:%M:%S.%f'), 'tt_goc': ma_tt, 'tt': tt, 'tao': tao,
        'ten': chuoi(o.get('bill_full_name') or dc.get('full_name'), 100), 'sdt': sdt_that(o.get('bill_phone_number')) or sdt_that(dc.get('phone_number')),
        'sdt_goc': chuoi(o.get('bill_phone_number'), 30), 'nhan_ten': chuoi(dc.get('full_name') or o.get('bill_full_name'), 100), 'nhan_sdt': sdt_that(dc.get('phone_number')),
        'dia_chi': chuoi(dc.get('full_address') or dc.get('address'), 500), 'dc_goc': chuoi(dc.get('address'), 500), 'custom': chuoi(o.get('custom_id'), 80), 'tra': tra_truoc,
        'tinh': chuoi(dc.get('province_name'), 100), 'cod': max(so(o.get('cod')), 0) * nhan,
        'tien_hang': tien_hang, 'giam': giam, 'ship': ship, 'tong': tong, 'lech': lech, 'pay': 'COD' if cod or not tra_truoc else 'Chuyển khoản',
        'page': chuoi(o.get('page_id'), 60), 'nguon': chuoi(o.get('account_name'), 100), 'kho': chuoi(kho.get('name'), 100), 'ghi_chu': chuoi(o.get('note'), 500),
        'thu': '' if tt in (HUY, HOAN) else thu, 'xong': _luc(o, {XONG: (3, 15, 16), HUY: (6, 7), HOAN: (5,)}[tt]) if tt not in (CHO, DANG) else '',
        'ly_do': ly_do or ('Đã xóa ở POS Cake' if ma_tt == 7 else 'POS Cake báo hủy' if tt == HUY else 'POS Cake báo hoàn') if tt in (HUY, HOAN) else nhac,
        'ma_vd': ma_vd(vc), 'van_chuyen': chuoi(vc.get('partner_name'), 60), 'nv': chuoi(nv.get('id'), 80), 'nv_ten': chuoi(nv.get('name'), 100),
        'dong': _gop_dong(d for d in (_dong(i, nhan) for i in o.get('items') or []) if d['so_luong']),
        'them': _them(o, vc, kho, ma_tt, nhan), 'quang_cao': chuoi(o.get('ad_id'), 60), 'utm': [chuoi(o.get('p_utm_' + k), 200) for k in ('source', 'campaign', 'content')]}


def cua_hang_cua(n, ch):
    """Tên nơi bán của đơn trong một cửa hàng POS gộp nhiều nơi."""
    if ch.get('chia', 'page') == 'page':
        return ch.get('page', {}).get(n['page']) or n['nguon'] or (f"Page {n['page']}" if n['page'] else '')
    return n[ch['chia']]


# ---------- Khớp sản phẩm, nhân viên ----------
def tim_sp(db, d):
    """Mã sản phẩm trong CRM, KHONG_THEO, hoặc '' nếu chưa khớp. Ưu tiên bảng quản lý đã nối, rồi tới mã trùng nhau."""
    r = db.execute('SELECT ma FROM sp_ngoai WHERE nguon=? AND ma_ngoai=?', (NGUON, d['ma_ngoai'])).fetchone()
    if r and r[0]:
        return r[0]
    for m in d['ma']:
        k = hang.tim_ma(db, m)
        if k:
            return k['ma']
    m = du_an.luat().ma_tu_ngoai(d['ma'], d['ten'])
    return m if m and db.execute('SELECT 1 FROM san_pham WHERE ma=?', (m,)).fetchone() else ''


def tach_mon(db, d):
    """Món gõ tay gộp nhiều mã vào một dòng ('BD525XAL+BD530XAL'): tách thành từng món thật theo luật của dự án, tiền chia theo giá bán, cộng lại đúng tiền của dòng. [] nếu không phải, hoặc còn mã nào CRM không có."""
    ds = du_an.luat().tach_ngoai(d['ten'])
    sp = {m['ma']: one(db.execute('SELECT ma,gia FROM san_pham WHERE ma=?', (m['ma'],))) for m in ds}
    if not ds or not all(sp.values()):
        return []
    mon = [{**d, **m, 'gia': 0} for m in ds for _ in range(m['so_luong'])]  # từng cái một để chia tiền không lẻ
    nang = [max(sp[m['ma']]['gia'], 0) for m in mon]
    nang, con = nang if all(nang) else [1] * len(mon), d['gia']
    for i, m in enumerate(mon):
        m['gia'] = con if i == len(mon) - 1 else d['gia'] * nang[i] // sum(nang) // 1000 * 1000
        con -= m['gia']
    gop = {}
    for m in mon:
        k = m['ma'], m['mau_sac'], m['size'], m['gia']
        gop.setdefault(k, {**m, 'so_luong': 0, 'tra': 0})
        gop[k]['so_luong'] += d['so_luong']
        gop[k]['tra'] += min(d['tra'], d['so_luong'])
    return list(gop.values())


def dong_that(db, n):
    """[(mã trong CRM hoặc '', dòng)] của đơn n, món gõ gộp đã tách."""
    kq = []
    for d in n['dong']:
        ma = tim_sp(db, d)
        tach = [] if ma and (ma == KHONG_THEO or d['mau_sac'] or d['size']) else tach_mon(db, d)  # một mã gõ tay kèm màu, size: 'BD533DOM'
        kq += [(t['ma'], t) for t in tach] if tach and (not ma or {t['ma'] for t in tach} == {ma}) else [(ma, d)]
    return kq


def ds_nv(db):
    """{mã người bán ở Pancake: {ten, uid}}. uid do quản lý chọn."""
    return cau_hinh(db, NGUON + '_nv')


def _ghi_dong(db, oid, n):
    """Ghi dòng hàng. Hàng chưa khớp không vào don_dong nhưng vẫn có tên và số lượng trên đơn. Trả True nếu còn hàng chưa khớp."""
    dong, khac, thieu, luat = [], [], False, du_an.luat()
    mon = dong_that(db, n)
    for ma, d in mon:
        if isinstance(d['ma'], str):  # tách từ món gõ gộp: không phải một mẫu hàng để khớp
            db.execute("DELETE FROM sp_ngoai WHERE nguon=? AND ma_ngoai=? AND ma=''", (NGUON, d['ma_ngoai']))
        else:
            db.execute("""INSERT INTO sp_ngoai(nguon,ma_ngoai,ma,ten) VALUES(?,?,?,?)
                ON CONFLICT(nguon,ma_ngoai) DO UPDATE SET ma=excluded.ma, ten=excluded.ten WHERE ma<>excluded.ma OR ten<>excluded.ten""", (NGUON, d['ma_ngoai'], ma, d['ten']))
        thieu |= not ma
        if ma in ('', KHONG_THEO):
            khac.append(f"{d['ten']} x{d['so_luong']}")
        else:
            s = db.execute('SELECT mau_sac,size FROM san_pham WHERE ma=?', (ma,)).fetchone()
            bt = {k: luat.chuan_bien_the(k, d[k], json.loads(s[k] or '[]') if s else []) if d[k] and k in du_an.D['bien_the'] else '' for k in ('mau_sac', 'size')}
            dong.append({**d, 'ma': ma, **bt, 'tra': min(d['tra'], d['so_luong'])})
    khoa = lambda d: (d['ma'], d['mau_sac'], d['size'], d['tang'])
    cu = rows(db.execute('SELECT ma,mau_sac,size,so_luong,gia,tra,tang FROM don_dong WHERE order_id=? ORDER BY id', (oid,)))
    con = {}  # khách đổi hàng ghi trong CRM thì số đã trả không bị Pancake đè mất: phần hơn số POS báo chia vào các dòng cùng loại
    for ds, dau in ((cu, 1), (dong, -1)):
        for d in ds:
            con[khoa(d)] = con.get(khoa(d), 0) + dau * d['tra']
    for d in dong:
        them = min(max(con[khoa(d)], 0), d['so_luong'] - d['tra'])
        d['tra'] += them
        con[khoa(d)] -= them
    if [{k: d[k] for k in ('ma', 'mau_sac', 'size', 'so_luong', 'gia', 'tra', 'tang')} for d in dong] != cu:
        hang.ghi_dong(db, oid, dong)
    chu = ', '.join(x for x in (hang.mo_ta(dong, hang.ten_sp(db)), *khac) if x)
    db.execute('UPDATE orders SET so_luong=?, hang=? WHERE id=? AND (so_luong<>? OR hang<>?)',
               (*(a := (sum(d['so_luong'] for _, d in mon), chu[:500])), oid, *a))
    return thieu


# ---------- Ghi một đơn ----------
def _giu_khach(db, uid):
    """Ai giữ khách của đơn do uid bán: chính họ, hoặc người nhận bàn giao khi họ đã khóa, không có ai thì None. Đơn vẫn đứng tên người bán."""
    return rules.nguoi_thay(db).get(uid, uid) if uid else None


def _khach_moi(db, n, sdt, uid, cu):
    nay = bay_gio()
    src = 'Facebook Ads' if n['quang_cao'] and 'Facebook Ads' in core.NGUON else n['utm'][0] or n['nguon'] or 'POS Cake'
    cid = chen(db, 'customers', dict(name=n['ten'] or 'Khách ' + sdt[-4:], phone=sdt, area=n['tinh'], dia_chi=n['dia_chi'], source=src, campaign=n['utm'][1],
                                     ad_content=n['utm'][2] or n['quang_cao'], owner_id=None if cu else _giu_khach(db, uid), trong_kho=int(cu), created=n['tao'], updated=nay))
    c = rules.lay_khach(db, cid)
    rules.ghi(db, cid, None, 'he_thong', 'Thêm từ đơn POS Cake')
    if db.execute('SELECT 1 FROM chan_so WHERE phone=?', (sdt,)).fetchone():
        rules.chan_lien_he(db, c, None, 'Số này đã từ chối liên hệ trước đây', nap=True)
    return c


def _dat_cu(db, c, tt):
    """Đơn có từ trước khi bật kết nối: chỉ cập nhật trạng thái khách, không sinh việc."""
    rules.dat_tu_dong(db, c, rules.tt_tu_don(db, c['id']) or (tt if c['trong_kho'] and tt in (HUY, HOAN) else None), None, 'Đơn cũ từ POS Cake')
    du_an.luat().sau_don(db, c['id'])


def _o_xong(n):
    return dict(status=n['tt'], delivered=min(n['xong'][:10], hom_nay()) if n['tt'] == XONG else '', closed_at=n['xong'], reason=n['ly_do'])


def _de_so(n):
    """Khách chỉ để lại số: đơn chưa có món nào, đang chờ hoặc đã hủy. Cùng cách hiểu với doanh_so.CHUA_LEN."""
    return not n['dong'] and (n['tt'] == HUY or n['tt'] == CHO and not n['tong'])


def _chot(db, c, uid, oid, eta, ten='Chốt đơn'):
    co_viec = rules._viec_toi_han(db, c['id'])
    rules.chot_don(db, c, uid, oid, max(eta, hom_nay()))
    if not co_viec:  # khách tự đặt ở Pancake: không có cuộc gọi nào, đừng để báo cáo đếm thành một cuộc
        db.execute("UPDATE activities SET type='don', result=? WHERE customer_id=? AND type='lien_he' AND content=?", (CHO, c['id'], f'{ten} #{oid}'))


def _doi_tt(db, c, o, n, uid):
    """Đưa đơn o sang trạng thái của Pancake, đi qua đúng các bước như đơn làm tay."""
    truoc, moi, ma = o['status'], n['tt'], f"Đơn #{o['id']}"
    yen = o['cu'] and c['trong_kho']  # đơn cũ của khách chưa ai chăm: không sinh, không hủy việc
    if truoc == moi:
        return
    if not yen and not o['hang'] and truoc in (CHO, HUY) and _de_so(n):  # vẫn chỉ là khách để lại số: không có đơn nào để giao hay hỏi lý do hủy
        sua(db, 'orders', o['id'], _o_xong(n))
        rules.ghi(db, c['id'], uid, 'don', f'{ma}: {truoc} → {moi} (theo POS Cake)', moi)
        if moi == CHO:
            return rules.de_so(db, c, uid, o['id'])
        rules.bo_giao(db, c, uid, o['id'])
        return rules.giu_lich(db, c, rules.VIEC_DE_SO)
    if truoc in (XONG, HUY, HOAN) and moi not in (HUY, HOAN):  # đơn đã xong nay sống lại
        ve = CHO if moi == CHO else DANG
        sua(db, 'orders', o['id'], dict(status=ve, delivered='', closed_at='', reason=''))
        if not yen:
            rules.lui_don(db, c, o, ve, uid, 'theo POS Cake')
    sua(db, 'orders', o['id'], _o_xong(n))
    rules.ghi(db, c['id'], uid, 'don', f'{ma}: {truoc} → {moi} (theo POS Cake)' + (f": {n['ly_do']}" if n['ly_do'] else ''), moi)
    if yen:
        _dat_cu(db, c, '' if _de_so(n) else moi)
    elif moi == XONG:
        rules.giao_thanh_cong(db, c, o['id'], min(n['xong'][:10], hom_nay()), uid)
    elif moi in (HUY, HOAN):
        rules.huy_hoan(db, c, o['id'], moi, uid, f"{moi} #{o['id']}, {n['ly_do']}")
    else:
        rules.dat_tu_dong(db, c, rules.tt_tu_don(db, c['id']), uid, ma)


def _co_san(db, cid, n):
    """Đơn đã có trong CRM từ trước khi nối (nhập tay, nạp từ tệp) mà chính là đơn này: cùng khách, đúng tổng tiền, lệch không quá 3 ngày, chưa gắn đơn POS nào. Đơn CRM tự đẩy sang thì có mã riêng (pk_day), không đoán ở đây."""
    return one(db.execute("""SELECT * FROM orders o WHERE customer_id=? AND nguon<>? AND total=? AND ABS(julianday(substr(created,1,10))-julianday(?))<=3
        AND NOT EXISTS(SELECT 1 FROM nguon_don d WHERE d.order_id=o.id) AND NOT EXISTS(SELECT 1 FROM pos_day p WHERE p.order_id=o.id) ORDER BY ABS(julianday(substr(created,1,10))-julianday(?)), id LIMIT 1""", (cid, NGUON, n['tong'], n['tao'][:10], n['tao'][:10])))


def _don_moi(db, ch, n, sdt, uid):
    from . import pk_gop  # muộn để khỏi vòng
    from ..don_kho import _so_moi
    cu, nghi = n['tao'] < ch['moc_bat'], None
    if pk_gop.bat():
        san, nghi = pk_gop.tim(db, n, sdt)
        if san:
            return san['id'], pk_gop.noi(db, ch, san, n)
    c = one(db.execute('SELECT * FROM customers WHERE phone=?', (sdt,)))
    san = c and not pk_gop.bat() and _co_san(db, c['id'], n)
    if san:
        if not san['nguon']:
            sua(db, 'orders', san['id'], dict(nguon=NGUON, ma_ngoai=n['so']))
        rules.ghi(db, c['id'], None, 'don', f"Đơn #{san['id']} là đơn {n['so']} ở POS Cake", san['status'])
        return san['id'], _don_cu(db, ch, san, n, uid)
    c = c or _khach_moi(db, n, sdt, uid, cu)
    goc = ch.get('doi', {}).get(n['ma'])
    eta, de_so = cong_ngay(n['tao'], HEN_GIAO), not goc and _de_so(n)
    oid = chen(db, 'orders', dict(
        **_so_moi(db), customer_id=c['id'], user_id=uid if n['nv'] else c['owner_id'], nguon=NGUON, ma_ngoai=n['so'], ma_vd=n['ma_vd'], van_chuyen=n['van_chuyen'], cua_hang=cua_hang_cua(n, ch), note=n['ghi_chu'],
        loai='Đổi' if goc else 'Bán', goc_id=_id_don(db, ch, goc) if goc else None, subtotal=n['tien_hang'], discount=n['giam'], ship=n['ship'],
        total=n['tong'], receiver=n['nhan_ten'] or c['name'], phone=n['nhan_sdt'] or sdt, address=n['dia_chi'] or '(POS Cake chưa có địa chỉ)', pay=n['pay'], eta=eta,
        paid_at=n['thu'], created=n['tao'], cu=int(cu), **(_o_xong(n) if cu or de_so else {'status': CHO, 'reason': n['ly_do'] if n['tt'] == CHO else ''})))
    thieu = _ghi_dong(db, oid, n)
    du_an.luat().don_ngoai(db, oid, n, ch.get('page', {}).get(n['page']) or '')
    if nghi:
        pk_gop.danh_dau(db, oid, nghi)
    chu = db.execute('SELECT hang FROM orders WHERE id=?', (oid,)).fetchone()[0]
    rules.ghi(db, c['id'], uid, 'don', f"Đơn #{oid} từ POS Cake (mã {n['so']}): {chu}. Tổng {core.tien(n['tong'])}", n['tt'] if cu or de_so else CHO)
    sua(db, 'customers', c['id'], dict(updated=bay_gio(), **({} if c['solution'] else {'solution': chu[:300]})))
    if cu:
        _dat_cu(db, c, '' if de_so else n['tt'])  # mới để lại số thì chưa có đơn nào để gọi là hủy
        return oid, thieu
    if de_so:
        rules.de_so(db, c, uid, oid)
        du_an.luat().sau_don(db, c['id'])
    else:
        _chot(db, c, uid, oid, eta, 'Đổi hàng' if goc else 'Chốt đơn')
    if not c['owner_id'] and (giu := _giu_khach(db, uid)):
        rules.giao_khach(db, c, giu, None)
    _doi_tt(db, c, one(db.execute('SELECT * FROM orders WHERE id=?', (oid,))), n, uid)
    return oid, thieu


def _id_don(db, ch, ma):
    r = db.execute('SELECT order_id FROM nguon_don WHERE nguon=? AND shop=? AND ma_ngoai=?', (NGUON, ch['shop'], ma)).fetchone()
    return r[0] if r else None


def _dau(db, oid):
    return tuple(db.execute('SELECT total, (SELECT group_concat(ma||mau_sac||size||so_luong||gia||tra) FROM don_dong WHERE order_id=o.id) FROM orders o WHERE id=?', (oid,)).fetchone())


def _don_cu(db, ch, o, n, uid):
    """Đơn đã có trong CRM: chép phần Pancake quyết định."""
    from . import pk_day, pk_gop
    if o['nguon'] != NGUON and pk_gop.bat():
        return pk_gop.cap_nhat(db, ch, o, n, uid)
    c = rules.lay_khach(db, o['customer_id'])
    d = dict(subtotal=n['tien_hang'], discount=n['giam'], ship=n['ship'], total=n['tong'], pay=n['pay'], ma_vd=n['ma_vd'], receiver=n['nhan_ten'] or o['receiver'],
             phone=n['nhan_sdt'] or n['sdt'] or o['phone'], address=n['dia_chi'] or o['address'], paid_at=n['thu'], user_id=uid or o['user_id'],
             van_chuyen=n['van_chuyen'] or o['van_chuyen'], cua_hang=cua_hang_cua(n, ch), note=n['ghi_chu'] or o['note'])
    if o['nguon'] in (NGUON, ''):
        d['ma_ngoai'] = n['so']  # mã nhìn thấy đổi ở POS Cake thì đổi theo
    if n['tt'] == o['status']:
        d['reason'] = n['ly_do']
    viec = pk_day.giu(db, o, n, d)  # việc đẩy chưa xong của đơn này: các ô CRM giữ đã được bỏ khỏi d
    d = {k: v for k, v in d.items() if v != o[k]}
    n['vd_cu'], dau = o['ma_vd'], _dau(db, o['id'])
    sua(db, 'orders', o['id'], d)
    thieu = not viec and not pk_day.tien_lech(db, o['id'], n) and _ghi_dong(db, o['id'], n)
    du_an.luat().don_ngoai(db, o['id'], n, ch.get('page', {}).get(n['page']) or '')
    if 'total' in d:
        rules.ghi(db, c['id'], uid, 'don', f"Đơn #{o['id']}: tổng tiền {core.tien(o['total'])} → {core.tien(n['tong'])} (theo POS Cake)", o['status'])
    if not c['owner_id'] and not o['cu'] and (giu := _giu_khach(db, uid)):
        rules.giao_khach(db, c, giu, None)
    if n['tt'] == o['status'] and dau != _dau(db, o['id']):  # sửa tiền, sửa món, trả một phần: số gộp của khách phải tính lại
        du_an.luat().sau_don(db, c['id'])
    if o['nguon'] == NGUON and o['status'] == CHO and not o['hang'] and not o['total'] and n['tt'] != HUY and not _de_so(n) and not (o['cu'] and c['trong_kho']) \
            and not db.execute("SELECT 1 FROM tasks WHERE order_id=? AND kind='giao' AND status IN('cho','tam_dung')", (o['id'],)).fetchone():
        _chot(db, c, uid, o['id'], o['eta'])  # khách để lại số nay đã lên món: từ đây mới là chốt đơn
    if viec != 'huy' or n['tt'] != CHO:  # CRM vừa hủy, chưa kịp báo sang: đừng cho đơn sống lại
        _doi_tt(db, c, o, n, uid)
    return thieu


def _ghi_so(db, ch, n, oid, loi, cho):
    """Sổ theo dõi: đơn ngoài nào đã vào đơn CRM nào, còn vướng gì."""
    k = (NGUON, ch['shop'], n['ma'])
    db.execute('INSERT OR REPLACE INTO nguon_don(nguon,shop,ma_ngoai,order_id,cap_nhat,tt_goc,loi,luc,so) VALUES(?,?,?,?,?,?,?,?,?)',
               (*k, oid, n['cap_nhat'], str(n['tt_goc']), loi, bay_gio(), n['so']))
    from . import pk_hanh_trinh  # muộn để khỏi vòng
    them = dict(n['them'])
    pk_hanh_trinh.ghi_so(db, them.pop('theo_so', None), n['cap_nhat'], them.pop('so_gop', None))
    if oid:
        d = dict(order_id=oid, shop=ch['shop'], ma=n['ma'], tt_goc=n['tt_goc'], tinh=n['tinh'], page=ch.get('page', {}).get(n['page']) or '', da_tra=n.get('tra', -1), cod=n.get('cod', -1), **them)
        db.execute(f"INSERT OR REPLACE INTO don_pos({','.join(d)}) VALUES({','.join('?' * len(d))})", list(d.values()))
    if cho:
        db.execute('INSERT OR REPLACE INTO nguon_cho VALUES(?,?,?,?)', (*k, json.dumps(n, ensure_ascii=False)))
    else:
        db.execute('DELETE FROM nguon_cho WHERE nguon=? AND shop=? AND ma_ngoai=?', k)


def ghi_don(db, ch, n, lai=False, sdt=''):
    """Ghi một đơn gọn. lai=True: ghi lại sau khi quản lý khớp thêm; lai='doc': đọc lại đơn đã có vì cách đọc đổi. sdt: số quản lý nhập tay. Trả 'moi', 'sua', 'loi' hoặc '' (không có gì mới)."""
    so_cu = one(db.execute('SELECT * FROM nguon_don WHERE nguon=? AND shop=? AND ma_ngoai=?', (NGUON, ch['shop'], n['ma'])))
    if lai == 'doc' and not (so_cu and so_cu['order_id'] and so_cu['loi'] != BO_QUA and n['cap_nhat'] >= so_cu['cap_nhat']):
        return ''
    if so_cu and not lai:
        if n['cap_nhat'] < so_cu['cap_nhat'] or (n['cap_nhat'] == so_cu['cap_nhat'] and str(n['tt_goc']) == so_cu['tt_goc'] and so_cu['loi'] in ('', BO_QUA, CAN_SDT)):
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
    from . import pk_day, pk_xn
    o = o or pk_day.nhan_ve(db, ch, n)
    if o:
        _ghi_so(db, ch, n, o['id'], '', _don_cu(db, ch, o, n, uid) or thieu_nv)
        pk_xn.tu_pos(db, so_cu, n, o['id'])
        return 'sua'
    sdt = sdt or n['sdt']
    if n['tt_goc'] == 7 or (n['tt'] == HUY and not sdt):  # đơn nháp đã xóa trước khi CRM thấy: chỉ ghi sổ, không tạo khách rác
        _ghi_so(db, ch, n, None, '', False)
        return ''
    if not sdt:
        _ghi_so(db, ch, n, None, CAN_SDT, True)
        return 'loi'
    if n['tt'] != HUY and pk_day.co_the_la(db, n):  # rất giống đơn CRM vừa gửi mà chưa rõ kết quả: chờ rõ rồi mới ghi, không tạo bản hai
        _ghi_so(db, ch, n, None, pk_day.CHO_RO, True)
        return 'loi'
    oid, thieu = _don_moi(db, ch, n, sdt, uid)
    _ghi_so(db, ch, n, oid, '', thieu or thieu_nv)
    pk_xn.tu_pos(db, so_cu, n, oid)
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


def ghi_tho(db, ch, tho, lai=False):
    """Một đơn thô từ Pancake. Đơn lạ không làm dừng cả lượt."""
    try:
        return _trong_moc(db, lambda: ghi_don(db, ch, doc_don(tho, ch['tien_te']), lai))
    except (_Dung, sqlite3.OperationalError):  # máy đầy, dữ liệu đang khóa: dừng cả lượt để lần sau đọc lại, không bỏ qua đơn
        raise
    except Exception as e:
        ma = str(tho.get('system_id') or '') if isinstance(tho, dict) else ''
        logging.warning('Pancake: đơn %s chưa ghi được (%s)', ma or '?', type(e).__name__)
        if ma:
            db.execute("""INSERT INTO nguon_don(nguon,shop,ma_ngoai,tt_goc,loi,luc,so) VALUES(?,?,?,?,?,?,?)
                ON CONFLICT(nguon,shop,ma_ngoai) DO UPDATE SET loi=excluded.loi, luc=excluded.luc""", (NGUON, ch['shop'], ma, chuoi(tho.get('status'), 20), str(e) if isinstance(e, (KhongNhan, core.Loi)) else LOI_LA, bay_gio(), str(tho.get('id') or '')))
        return 'loi'


def ghi_lai(db, loc=None):
    """Sau khi khớp thêm sản phẩm hoặc nhân viên: ghi lại các đơn đang chờ có dính tới. loc(n) chọn đơn."""
    ch, dem = cau_hinh(db, NGUON), 0
    for r in rows(db.execute('SELECT c.* FROM nguon_cho c JOIN nguon_don d USING(nguon,shop,ma_ngoai) WHERE c.nguon=? AND d.order_id IS NOT NULL', (NGUON,))):
        n = json.loads(r['du_lieu'])
        if loc is None or loc(n):
            try:
                _trong_moc(db, lambda: ghi_don(db, {**ch, 'shop': r['shop']}, n, lai=True))
                dem += 1
            except (_Dung, sqlite3.OperationalError):
                raise
            except Exception as e:
                logging.warning('Pancake: đơn chờ %s chưa ghi lại được (%s)', r['ma_ngoai'], type(e).__name__)
                db.execute('UPDATE nguon_don SET loi=? WHERE nguon=? AND shop=? AND ma_ngoai=?', (str(e) if isinstance(e, (KhongNhan, core.Loi)) else LOI_LA, NGUON, r['shop'], r['ma_ngoai']))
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


def ma_sach(s):
    return re.sub(r'[^\w.-]+', '-', chuoi(s, 60)).strip('-.')[:40]


def nap_danh_muc(goi, ch):
    """Tên Page, sản phẩm, nhân viên từ POS Cake. Sản phẩm chưa có trong CRM thì tạo; mã trùng thì chỉ thêm màu, size còn thiếu. Khóa thiếu quyền phần nào thì bỏ phần đó, đơn vẫn chạy."""
    def thu(fn):
        try:
            return fn()
        except LoiPancake:
            return None
    cua = thu(goi.cua_hang)
    page = next((s['page'] for s in cua or [] if s['id'] == ch['shop']), None)
    bt = thu(lambda: goi.doc_het(f"/shops/{ch['shop']}/products/variations"))
    nguoi = thu(lambda: goi.get(f"/shops/{ch['shop']}/users").get('data'))
    with _ghi() as db:
        if page is not None:
            nay = cau_hinh(db, NGUON)
            if nay.get('lan') == ch['lan']:
                ghi_cau_hinh(db, NGUON, {**nay, 'page': page})
            ch['page'] = page
        so_sp = nap_sp(db, bt or [], TIEN_TE.get(ch['tien_te'], 1))
        if isinstance(nguoi, list):
            _nap_nv(db, nguoi)
    return {'sp': None if bt is None else so_sp, 'nv': None if not isinstance(nguoi, list) else len(nguoi)}


def nap_sp(db, bt, nhan, du=False):
    """Đưa danh mục POS Cake vào màn Sản phẩm, trả số sản phẩm. du=True: bt chắc chắn là cả danh mục, mã nào không còn ở POS Cake thì ngừng bán."""
    nhom, noi, con = {}, set(), set()
    for v in bt:
        if v.get('id') and v.get('product_id'):
            ma = _ma_sp(v.get('product') if isinstance(v.get('product'), dict) else {}, str(v['product_id']))
            nhom.setdefault(ma.lower(), (ma, []))[1].append(v)  # hai sản phẩm POS Cake cùng mã là một sản phẩm trong CRM
    for ma, ds in nhom.values():
        noi |= _nap_sp(db, ma, ds, nhan, con)
    if du and con:
        mat = [r[0] for r in db.execute('SELECT s.ma FROM san_pham s JOIN pos_sp p ON p.ma=s.ma WHERE s.ghi_chu=? AND s.dang_ban=1 AND p.dang_ban=1', (TU_POS,)) if r[0] not in con]
        db.executemany('UPDATE san_pham SET dang_ban=0 WHERE ma=?', [(m,) for m in mat])
        db.executemany('UPDATE pos_sp SET dang_ban=0 WHERE ma=?', [(m,) for m in mat])
    gop = {r['ma_ngoai'] for r in rows(db.execute("SELECT ma_ngoai,ten FROM sp_ngoai WHERE nguon=? AND ma=''", (NGUON,))) if tach_mon(db, {'ten': r['ten'], 'gia': 0, 'so_luong': 1, 'tra': 0})}
    if noi or gop:
        ghi_lai(db, lambda n: any(d['ma_ngoai'] in noi or d['ma_ngoai'] in gop for d in n['dong']))
        db.executemany("DELETE FROM sp_ngoai WHERE nguon=? AND ma_ngoai=? AND ma=''", [(NGUON, m) for m in gop])
    return len(nhom)


def _ma_sp(p, pid):
    ma = ma_sach(p.get('display_id'))
    return du_an.luat().ma_tu_ngoai([ma], chuoi(p.get('name'), 100)) or ma or 'SP-' + ma_sach(pid)[:8]


def _thong_tin(p, con, nhan):
    """Phần của sản phẩm lấy theo POS Cake: tên, nhóm, thuộc tính, giá vốn, còn bán không, địa chỉ ảnh."""
    ds = lambda v: v if isinstance(v, list) else []
    nhom = next((t for t in (chuoi(c.get('name') or c.get('text'), 60) if isinstance(c, dict) else '' for c in ds(p.get('categories'))) if t), '')
    tt = [[chuoi(a.get('name'), 40), ', '.join(chuoi(x, 60) for x in ds(a.get('values')) if x)[:200]] for a in ds(p.get('product_attributes'))
          if isinstance(a, dict) and _loai_bt(core.bo_dau(a.get('name'))) not in du_an.D['bien_the']]
    if len(con) == 1:
        nang = so(con[0].get('weight'))
        tt += [['Mã vạch', chuoi(con[0].get('barcode'), 60)], ['Cân nặng', f'{nang} g' if nang > 0 else '']]
    von = [so(v.get('average_imported_price')) or so(v.get('last_imported_price')) for v in con]
    von = [x for x in von if x > 0]
    url = [p.get('image'), *(u for v in con for u in ds(v.get('images')))]
    return {'ten': chuoi(p.get('name'), 100), 'nhom': nhom, 'thuoc_tinh': json.dumps([list(x) for x in {a: (a, b) for a, b in tt if a and b}.values()][:20], ensure_ascii=False),
            'gia_von': round(sum(von) / len(von)) * nhan if von else None, 'dang_ban': int(any(not (v.get('is_locked') or v.get('is_hidden')) for v in con)),
            'url': json.dumps(list(dict.fromkeys(u.strip()[:500] for u in url if isinstance(u, str) and u.strip()))[:8])}


def _theo_pos(db, s, t):
    """Các ô của sản phẩm s cần đổi theo POS Cake. Ô nào đã có người sửa trong CRM (khác số POS Cake đưa lần trước) thì giữ nguyên."""
    cu, cua_pos = one(db.execute('SELECT * FROM pos_sp WHERE ma=?', (s['ma'],))), s['ghi_chu'] == TU_POS
    truoc = cu or dict(ten=s['ten'], nhom='', thuoc_tinh='[]', gia_von=None, dang_ban=1)
    if _tam(s) and t['ten']:  # tên đang là chính cái mã: chưa ai đặt tên
        truoc, cua_pos = {**truoc, 'ten': s['ten']}, True
    t = {**t, 'gia_von': t['gia_von'] or truoc['gia_von']}  # khóa không được xem giá nhập thì giữ số lần trước
    t['gia'] = t['gia'] or truoc.get('gia')
    d = {k: t[k] for k in ('ten', 'nhom', 'thuoc_tinh', 'gia_von', 'dang_ban') if t[k] != s[k] and (s[k] or None) == (truoc[k] or None) and (cua_pos or k not in ('ten', 'dang_ban')) and (t[k] or k != 'ten')}
    if not cu:
        db.execute('INSERT INTO pos_sp(ma) VALUES(?)', (s['ma'],))
    if not cu or any(cu[k] != v for k, v in t.items()):
        db.execute(f"UPDATE pos_sp SET {','.join(k + '=?' for k in t)} WHERE ma=?", [*t.values(), s['ma']])
    return d


def _tam(s):
    """Mã CRM tự sinh từ đơn cũ, chưa ai đặt tên, chưa ai duyệt giá: tên và giá chỉ là tạm, có số của POS Cake thì theo POS Cake."""
    return not s['gia_duyet'] and s['ten'].strip().lower() in ('', s['ma'].lower())


def _theo_gia_pos(s, gia, truoc):
    """Giá bán của sản phẩm s có đổi theo POS Cake không. Người dùng đã đặt giá khác trong CRM thì giữ."""
    if not gia or _tam(s):
        return bool(gia)
    lan_dau = truoc['gia'] is None and (s['ghi_chu'] == TU_POS or POS_GOC and not s['gia_duyet'])  # POS Cake là gốc: giá khai sẵn chưa ai duyệt chỉ là tạm
    return (gia != s['gia'] or lan_dau) and (not s['gia'] or truoc['gia'] == s['gia'] or lan_dau)


def _nap_sp(db, ma, ds, nhan, thay):
    """Một sản phẩm và mọi biến thể của nó. Trả các mã biến thể vừa được khớp."""
    p = ds[0].get('product') if isinstance(ds[0].get('product'), dict) else {}
    con = [v for v in ds if not v.get('is_removed')]
    ten, luat = chuoi(p.get('name'), 100), du_an.luat()
    s, co, cua = hang.tim_ma(db, ma), {}, {}
    truoc = s and one(db.execute('SELECT gia,mau_sac,size FROM pos_sp WHERE ma=?', (s['ma'],))) or dict(gia=None, mau_sac=None, size=None)  # POS Cake đưa gì lần trước
    for loai in ('mau_sac', 'size'):
        cua[loai], bo = [], set(json.loads(truoc[loai] or '[]')) - set(json.loads(s[loai] or '[]') if s else [])  # có lần trước mà nay không còn: người dùng đã bỏ
        co[loai] = json.loads(s[loai] or '[]') if s else []
        for v in con if loai in du_an.D['bien_the'] else []:
            for f in v.get('fields') or []:
                if isinstance(f, dict) and f.get('value') and _loai_bt(core.bo_dau(f.get('name'))) == loai:
                    g = luat.chuan_bien_the(loai, chuoi(f['value'], 40), co[loai])
                    co[loai] += [g] if g not in co[loai] and g not in bo else []
                    cua[loai] += [g] if g not in cua[loai] else []
    gia, chu = max((max(so(v.get('retail_price')) or so(v.get('price_at_counter')), 0) for v in con), default=0) * nhan, {k: json.dumps(v, ensure_ascii=False) for k, v in co.items()}
    tin = {**_thong_tin(p, con, nhan), 'gia': gia or None, **{k: json.dumps(v, ensure_ascii=False) for k, v in cua.items()}}
    if s:
        ma = s['ma']
        d = {**chu, **({'gia': gia, 'gia_duyet': 1} if _theo_gia_pos(s, gia, truoc) else {}), **(_theo_pos(db, s, tin) if con else {})}
        if s['gia_cho'] is not None and s['gia_cho'] == d.get('gia', s['gia']):  # nơi bán đã theo đúng giá đang chờ duyệt
            d['gia_cho'] = None
        d = {k: v for k, v in d.items() if v != s[k]}
        if d:
            db.execute(f"UPDATE san_pham SET {','.join(k + '=?' for k in d)} WHERE ma=?", [*d.values(), ma])
    elif con and ten:
        chen(db, 'san_pham', dict(ma=ma, ten=ten, gia=gia, gia_duyet=int(gia > 0), ghi_chu=TU_POS, thu_tu=1000, **chu, **{k: tin[k] for k in ('nhom', 'thuoc_tinh', 'gia_von', 'dang_ban')}))
        chen(db, 'pos_sp', dict(ma=ma, **tin))
    else:
        return set()
    if con:
        thay.add(ma)
    moi = set()
    for v in ds:
        ngoai, r = str(v['id'])[:80], db.execute('SELECT ma FROM sp_ngoai WHERE nguon=? AND ma_ngoai=?', (NGUON, str(v['id'])[:80])).fetchone()
        if not r or not r[0]:  # đã khớp tay thì giữ
            db.execute('INSERT INTO sp_ngoai(nguon,ma_ngoai,ma,ten) VALUES(?,?,?,?) ON CONFLICT(nguon,ma_ngoai) DO UPDATE SET ma=excluded.ma',
                       (NGUON, ngoai, ma, ' '.join([ten, *(chuoi(f.get('value'), 40) for f in v.get('fields') or [] if isinstance(f, dict))]).strip()))
            moi.add(ngoai)
    return moi


def _nap_nv(db, ds):
    """Nhân viên bên POS Cake. Trùng khớp cả họ tên với đúng một người đang làm thì nối sẵn, còn lại quản lý chọn."""
    nv, trong = ds_nv(db), {}
    for u in db.execute('SELECT id,name FROM users WHERE active=1'):
        trong.setdefault(core.bo_dau(u['name']), []).append(u['id'])
    cu, vua = json.dumps(nv), set()
    for x in ds:
        u = x.get('user') if isinstance(x, dict) and isinstance(x.get('user'), dict) else {}
        k, ten = chuoi(u.get('id'), 80), chuoi(u.get('name'), 100)
        if k and ten:
            g = nv.setdefault(k, {'uid': None, 'ten': ten})
            g['ten'], khop = ten, trong.get(core.bo_dau(ten), [])
            if not g['uid'] and not g.get('tay') and len(khop) == 1:
                g['uid'] = khop[0]
                vua.add(k)
    if json.dumps(nv) != cu:
        ghi_cau_hinh(db, NGUON + '_nv', nv)
    if vua:
        ghi_lai(db, lambda n: n['nv'] in vua)


def lay_doi(goi, ch, tu):
    """{system_id đơn đổi: system_id đơn gốc} từ phiếu trả hàng. Đơn đổi không phải một lần mua."""
    try:
        ds = goi.doc_het(f"/shops/{ch['shop']}/orders_returned", 'page', update_status='updated_at', start_time=tu, end_time=int(time.time()) + 86400)
    except LoiPancake:
        return {}
    kq = {}
    for p in ds:
        moi, goc = (str(x.get('system_id') or '') if isinstance(x, dict) else '' for x in (p.get('order'), p.get('order_to_returned')))
        if moi and goc and moi != goc:
            kq[moi] = goc
    return kq


def _danh_dau_doi(db, ch):
    """Đơn đổi đã vào CRM trước khi có phiếu trả."""
    for moi, goc in ch.get('doi', {}).items():
        oid = _id_don(db, ch, moi)
        if oid:  # đơn đổi vào trước đơn gốc thì lúc đó chưa nối được
            db.execute("UPDATE orders SET goc_id=? WHERE id=? AND loai='Đổi' AND goc_id IS NULL", (_id_don(db, ch, goc), oid))
        o = oid and one(db.execute("SELECT id,customer_id,cu FROM orders WHERE id=? AND loai='Bán' AND nguon<>''", (oid,)))
        if o:
            sua(db, 'orders', oid, dict(loai='Đổi', goc_id=_id_don(db, ch, goc)))
            c = rules.lay_khach(db, o['customer_id'])
            rules.ghi(db, c['id'], None, 'don', f'Đơn #{oid} là đơn đổi hàng (theo POS Cake)')
            if not o['cu']:
                cham_lai.gan_lai(db, c['id'])
                rules.dat_tu_dong(db, c, rules.tt_tu_don(db, c['id']), None, f'Đơn #{oid}')
            du_an.luat().sau_don(db, c['id'])


def doi_chieu(db, ch, gom):
    """So số đơn, tiền từng ngày của POS Cake với CRM (không tính đơn hủy, hoàn). gom = {system_id: (ngày, tổng) hoặc (ngày, None) nếu đơn không tính}."""
    nay, ngay = hom_nay(), {}
    for i in range(1, QUET + 1):
        ngay[cong_ngay(nay, -i)] = dict(so_pos=0, tien_pos=0, so_crm=0, tien_crm=0)
    for d, tong in gom.values():
        if d in ngay and tong is not None:
            ngay[d]['so_pos'] += 1
            ngay[d]['tien_pos'] += tong
    for r in db.execute("""SELECT o.id, d.ma_ngoai, o.total, o.nguon FROM nguon_don d JOIN orders o ON o.id=d.order_id WHERE d.nguon=? AND d.shop=? AND o.status NOT IN('Hủy đơn','Hoàn hàng')
            AND o.created>=?""", (NGUON, ch['shop'], cong_ngay(nay, -QUET - 4))):
        d, tong = gom.get(r['ma_ngoai'], ('', None))  # theo ngày của POS Cake: đơn gắn vào đơn có sẵn có thể lệch ngày
        if d in ngay and (r['nguon'] or tong is not None):
            ngay[d]['so_crm'] += 1
            ngay[d]['tien_crm'] += r['total'] if r['nguon'] else tong  # đơn nạp từ trước được giữ nguyên tiền: chỉ so đã có mặt hay chưa
    cu = {x['ngay']: x for x in cau_hinh(db, NGUON + '_doi').get('ds', [])}
    cu.update({d: dict(ngay=d, **v) for d, v in ngay.items() if d >= ch.get('tu_ngay', '')})
    ghi_cau_hinh(db, NGUON + '_doi', {'luc': bay_gio(), 'ds': sorted(cu.values(), key=lambda x: x['ngay'], reverse=True)[:60]})


def _gom(o, ch):
    try:
        n = doc_don(o, ch['tien_te'])
        return n['tao'][:10], None if n['tt'] in (HUY, HOAN) else n['tong']
    except (ValueError, KeyError, TypeError, AttributeError):  # đơn CRM chưa đọc được vẫn đếm, để cột lệch hiện ra
        try:
            return gio_vn(o['inserted_at'])[:10], 0
        except (ValueError, KeyError, TypeError):
            return '', None


def _keo(goi, ch, dem, tu, gom=None, lai=False):
    """Đọc trọn các trang và ghi dần. Trang bị xô lệch làm thiếu đơn thì đọc lại một lần nữa."""
    for _ in range(2):
        thay, trang, dau = set(), 1, None
        while True:
            ds, tong, so_trang = goi.trang_don(ch['shop'], tu, trang, ca_xoa=True)  # đơn xóa ở POS Cake phải hủy theo ngay, không đợi quét đêm
            dau = tong if dau is None else dau
            thay |= {str(o.get('system_id')) for o in ds if isinstance(o, dict)}
            if gom is not None:
                gom.update({str(o.get('system_id')): _gom(o, ch) for o in ds if isinstance(o, dict)})
            TRANG_THAI.update(da_doc=len(thay), tong=max(tong, len(thay)))
            for i in range(0, len(ds), LO):
                with _ghi() as db:
                    nay = cau_hinh(db, NGUON)
                    if not nay.get('bat') or nay.get('lan') != ch['lan']:
                        raise _Dung
                    for o in ds[i:i + LO]:
                        kq = ghi_tho(db, ch, o, lai)
                        if kq:
                            dem[kq] += 1
                time.sleep(.01)  # nhường người đang dùng phần mềm
            if trang >= so_trang or not ds:
                break
            trang += 1
        if len(thay) >= min(dau, tong):
            return
    raise LoiPancake('POS Cake trả về thiếu đơn so với tổng số. CRM sẽ đọc lại ở lần sau')


# Phần dữ liệu ngoài đơn hàng (kho, hoàn, nguồn bán). Mỗi phần là một mô đun có: MA, TEN, NHIP (giây giữa hai lần đọc),
# lay(goi, ch, tu, quet) gọi mạng ngoài khóa và trả dữ liệu, ghi(db, ch, d) ghi vào CSDL trong một lần giữ khóa.
# Phần này hỏng thì đơn hàng và các phần khác vẫn chạy.
PHAN = []


def _cac_phan(goi, ch, tu, quet, ep=False):
    """ep: người dùng vừa bấm Lấy ngay, đọc lại cả sản phẩm, tồn và ảnh dù chưa tới nhịp."""
    kq, nay = dict(ch.get('phan') or {}), int(time.time())
    for p in PHAN:
        cu = kq.get(p.MA, {})
        if not quet and (getattr(p, 'CHI_QUET', False) or not (ep and p.MA in ('kho', 'anh')) and nay - cu.get('thu', 0) < p.NHIP):
            continue
        r = {**cu, 'thu': nay, 'loi': ''}
        try:
            d = p.lay(goi, ch, tu, quet)
            with _ghi() as db:
                if cau_hinh(db, NGUON).get('lan') != ch['lan']:
                    raise _Dung
                p.ghi(db, ch, d)
            r['luc'] = bay_gio()
        except LoiPancake as e:  # khóa thiếu quyền phần này không có nghĩa là khóa hỏng
            r['loi'] = 'Khóa API chưa được xem phần này' if e.khoa else e.msg
        except _Dung:
            raise
        except Exception as e:
            logging.error('Pancake: phần %s hỏng (%s)', p.MA, type(e).__name__)
            r['loi'] = 'CRM chưa đọc được phần này'
        kq[p.MA] = r
    return kq


def keo(quet=False, ep=False):
    """Một lượt kéo đơn. quet=True: đọc lại QUET ngày rồi đối chiếu. Lượt nào cũng đọc kèm đơn đã xóa. Trả False nếu chưa bật hoặc đang có lượt khác."""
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
        goi, dem, loi, dung, them = Goi(khoa), {'moi': 0, 'sua': 0, 'loi': 0}, '', '', {}
        try:
            tu, gom = max(ch['moc'] - CHONG, 0), None
            if quet:  # từ nửa đêm giờ Việt Nam của ngày đầu, để ngày đó đủ đơn
                dau = dt.datetime.fromisoformat(cong_ngay(hom_nay(), -QUET)).replace(tzinfo=VN)
                tu, gom = min(tu, int(dau.timestamp())), {}
            goi.trang_don(ch['shop'], int(time.time()), 1)  # thử khóa trước: khóa hỏng thì dừng ngay, không gọi tiếp các phần khác
            if quet or ch.get('dm') != hom_nay():
                them = {'dm': hom_nay(), 'dm_kq': nap_danh_muc(goi, ch)}
            ch['doi'] = lay_doi(goi, ch, tu)
            _keo(goi, ch, dem, tu, gom)
            if ch.get('ban_doc') != BAN_DOC:
                try:
                    _keo(goi, ch, {'moi': 0, 'sua': 0, 'loi': 0}, 0, lai='doc')
                    them['ban_doc'] = BAN_DOC
                except LoiPancake as e:  # đơn mới đã lấy xong, đơn cũ để lượt sau đọc lại
                    if e.khoa:
                        raise
            them['phan'] = _cac_phan(goi, ch, tu, quet, ep)
            with _ghi() as db:
                _danh_dau_doi(db, ch)
                if quet:
                    doi_chieu(db, ch, gom)
                    them['quet'] = hom_nay()
        except _Dung:
            loi = 'Đã dừng vì kết nối vừa được tắt hoặc đổi'
        except LoiPancake as e:
            loi, dung = e.msg, e.msg if e.khoa else ''
        except Exception as e:  # không ghi nội dung lỗi, có thể kèm dữ liệu khách
            logging.error('Pancake: lượt kéo hỏng (%s)', type(e).__name__)
            loi = 'CRM gặp lỗi khi ghi đơn, sẽ đọc lại ở lần sau'
        with _ghi() as db:
            sua(db, 'nguon_chay', rid, dict(xong=bay_gio(), so_moi=dem['moi'], so_sua=dem['sua'], so_loi=dem['loi'], loi=loi))
            if not loi and not any(dem.values()):  # mỗi phút một lượt: các lượt không có gì mới chỉ giữ lượt cuối
                db.execute("DELETE FROM nguon_chay WHERE id=(SELECT MAX(id) FROM nguon_chay WHERE nguon=? AND id<?) AND xong<>'' AND loi='' AND so_moi+so_sua+so_loi=0", (NGUON, rid))
            nay = cau_hinh(db, NGUON)
            if nay.get('lan') == ch['lan'] and nay.get('bat'):
                ghi_cau_hinh(db, NGUON, {**nay, **them, 'dung': dung, **({} if loi else {'moc': goi.gio})})
        return True
    finally:
        TRANG_THAI['dang'] = False
        _mot_luot.release()


def danh_thuc(quet=False, ep=False):
    """Kéo ngay, không chờ tới nhịp. ep: lấy lại cả sản phẩm, tồn, ảnh."""
    global _quet_ngay, _ep_ngay
    _quet_ngay |= quet
    _ep_ngay |= ep
    _danh_thuc.set()


_quet_ngay, _ep_ngay, _thu_quet = False, False, 0
NGHI_QUET = 1800  # quét đêm hỏng thì nửa giờ sau mới quét lại; giữa hai lần vẫn đọc đơn mới như thường


def _den_quet(ch, nay=None):
    """Đã tới lúc quét đêm chưa. nay: giây hiện tại."""
    global _thu_quet
    nay = nay or time.time()
    if ch.get('quet', '') >= hom_nay() or dt.datetime.now(VN).hour < 1 or nay - _thu_quet < NGHI_QUET:
        return False
    _thu_quet = nay
    return True


def vong_lap():
    global _quet_ngay, _ep_ngay
    cho = 15
    while True:
        goi_ngay = _danh_thuc.wait(cho)
        _danh_thuc.clear()
        cho = NHIP if goc().startswith('https:') else 300  # lúc kiểm thử không tự chạy xen vào
        if core._db is None:  # phần mềm chưa mở xong dữ liệu
            cho = 5
            continue
        try:
            with core.doc() as db:
                ch = cau_hinh(db, NGUON)
            if ch.get('bat') and (goi_ngay or not ch.get('dung')):  # khóa sai thì chờ người sửa, không gõ cửa mãi
                quet, _quet_ngay = _quet_ngay or _den_quet(ch), False
                ep, _ep_ngay = _ep_ngay, False
                keo(quet, ep)
        except Exception as e:
            logging.error('Pancake: vòng kéo đơn gặp lỗi (%s)', type(e).__name__)


def cau_hinh_bat(cu, cua_hang, ngay, chia='page'):
    """Cấu hình khi bật. Bật lại cùng cửa hàng thì đọc tiếp từ mốc cũ nếu mốc đó xa hơn, để không hụt khoảng đã tắt."""
    nay = int(time.time())
    moc = nay - ngay * 86400
    if cu.get('shop') == cua_hang['id'] and cu.get('moc'):
        moc = min(moc, cu['moc'])
    return dict(bat=True, lan=secrets.token_hex(4), shop=cua_hang['id'], ten_shop=cua_hang['ten'], tien_te=cua_hang['tien_te'], moc=moc,
                moc_bat=dt.datetime.now(VN).strftime('%Y-%m-%dT%H:%M:%S'), ngay=ngay, dung='', chia=chia, page=cua_hang['page'], dm='', quet=hom_nay(), ban_doc=cu.get('ban_doc') if cu.get('shop') == cua_hang['id'] else BAN_DOC,
                tu_ngay=dt.datetime.fromtimestamp(moc + 86400, VN).strftime('%Y-%m-%d'))  # đối chiếu từ ngày đầu tiên lấy đủ đơn
