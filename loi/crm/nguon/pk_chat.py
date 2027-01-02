"""Đồng bộ hội thoại từ Pancake (phần chat, khác POS Cake ở pancake.py) về CRM. Vòng nền chỉ đọc. Lệnh ghi (trả lời, thẻ, ghi chú, đánh dấu đã xem) chỉ chạy khi nhân viên bấm trên màn, ở lớp Goi, và tắt được ở phần Cài đặt.

Kéo theo lúc cập nhật: đọc danh sách hội thoại từ mới về cũ tới mốc lần trước, hội thoại nào đổi mới tải tin. Mạng luôn gọi ngoài core.LOCK.
Mỗi Page một khóa riêng, cất trong bi-mat.json. Pancake bắt đặt khóa trên đường dẫn nên không bao giờ ghi địa chỉ đã gọi ra lời lỗi hay sổ lỗi.
Chấm khách bằng luật ở cham() không cần AI; phần AI ở ai_chat.py chỉ bổ sung.
"""
import datetime as dt
import html
import http.client
import json
import logging
import os
import re
import secrets
import threading
import time
from collections import OrderedDict
import urllib.error
import urllib.request
from urllib.parse import quote, urlencode, urljoin, urlsplit

from .. import core, du_an, kho_anh, rules
from ..core import bay_gio, bo_dau, chuoi, rows
from ..doanh_so import CHUA_LEN
from . import cau_hinh, ghi_cau_hinh, lay_khoa, nhip_api, pancake as pc
from .pancake import LoiPancake

MA = 'chat'                     # settings nguon_chat: {bat, ngay, bat_luc, ai: {...}}; khóa từng Page: bi-mat.json 'chat:<id>'
NHIP, NHIP_XEM = 30, 8          # giây giữa hai lượt kéo; nhịp nhanh khi có người đang mở màn Tin nhắn
PHU = 1800                      # giây giữa hai lần hỏi lại thẻ và tin mẫu của Page
GIAN = .25                      # giây giữa hai lệnh của một Page: Pancake cho 5 lệnh mỗi giây
CHONG = 180                     # đọc lùi so với mốc trước
MOI_LUOT = 40                   # hội thoại tải tin mỗi lượt mỗi Page, còn lại để lượt sau
TIN_CHAM = 1000                 # chấm điểm chỉ nhìn chừng này tin gần nhất
TOI_DA_TIN = 90                 # tin tối đa tải một lần cho một hội thoại mới
GIU = 60                        # ngày giữ nội dung tin; quá hạn thì xóa, bảng khách và đơn không đổi
DOT = 3                         # khách im quá số ngày này rồi nhắn lại thì tính là lần hỏi mới
CHO_NONG, CHO_AM = 5, 15        # phút khách chờ thì báo
NONG, AM = 50, 25               # điểm

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS chat_page(id TEXT PRIMARY KEY, ten TEXT NOT NULL DEFAULT '', bat INTEGER NOT NULL DEFAULT 1, moc INTEGER NOT NULL DEFAULT 0, luc TEXT NOT NULL DEFAULT '', loi TEXT NOT NULL DEFAULT '', dung INTEGER NOT NULL DEFAULT 0,
  the TEXT NOT NULL DEFAULT '[]', mau TEXT NOT NULL DEFAULT '[]');
-- the: [[mã, tên, màu]]; da_xem: trạng thái đã xem bên Pancake; cuoi_shop: tin cuối là của cửa hàng; kh_id: mã khách của Page, để ghi chú; psid: để lấy ảnh đại diện
-- giao: người bên Pancake; uid: người đó trong CRM; nhan: người bấm Nhận trong CRM. cho_tu: khách chờ trả lời từ lúc nào. dot_tu: lần hỏi này bắt đầu lúc nào
CREATE TABLE IF NOT EXISTS chat_hoi(id TEXT PRIMARY KEY, page_id TEXT NOT NULL, loai TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL DEFAULT '', sdt TEXT NOT NULL DEFAULT '', trich TEXT NOT NULL DEFAULT '',
  goc_luc TEXT NOT NULL DEFAULT '', cap_nhat TEXT NOT NULL DEFAULT '', can_tai INTEGER NOT NULL DEFAULT 1, the TEXT NOT NULL DEFAULT '[]', ad_id TEXT NOT NULL DEFAULT '', bai_viet TEXT NOT NULL DEFAULT '',
  giao TEXT NOT NULL DEFAULT '', uid INTEGER, nhan INTEGER, khach_luc TEXT NOT NULL DEFAULT '', shop_luc TEXT NOT NULL DEFAULT '', cho_tu TEXT NOT NULL DEFAULT '', dot_tu TEXT NOT NULL DEFAULT '',
  diem INTEGER NOT NULL DEFAULT 0, muc TEXT NOT NULL DEFAULT 'nguoi', dau TEXT NOT NULL DEFAULT '[]', xong_luc TEXT NOT NULL DEFAULT '', xong_boi INTEGER, don_id INTEGER,
  da_xem INTEGER NOT NULL DEFAULT 1, cuoi_shop INTEGER NOT NULL DEFAULT 0, psid TEXT NOT NULL DEFAULT '', kh_id TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '[]');
CREATE TABLE IF NOT EXISTS chat_tin(id TEXT PRIMARY KEY, hoi_id TEXT NOT NULL, luc TEXT NOT NULL, ben TEXT NOT NULL, ten TEXT NOT NULL DEFAULT '', chu TEXT NOT NULL DEFAULT '', dinh TEXT NOT NULL DEFAULT '[]', tam INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID;  -- tam: vừa gửi từ CRM, chờ gặp lại trong lượt đọc
CREATE TABLE IF NOT EXISTS chat_ai(hoi_id TEXT PRIMARY KEY, luc TEXT NOT NULL, den_luc TEXT NOT NULL DEFAULT '', model TEXT NOT NULL DEFAULT '', kq TEXT NOT NULL DEFAULT '', loi TEXT NOT NULL DEFAULT '', lan INTEGER NOT NULL DEFAULT 0, ngay TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS chat_ai_ngay(ngay TEXT PRIMARY KEY, lan INTEGER NOT NULL DEFAULT 0, loi INTEGER NOT NULL DEFAULT 0, vao INTEGER NOT NULL DEFAULT 0, ra INTEGER NOT NULL DEFAULT 0, usd REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS chat_bao(id INTEGER PRIMARY KEY, hoi_id TEXT NOT NULL, loai TEXT NOT NULL, khoa TEXT NOT NULL, luc TEXT NOT NULL, UNIQUE(hoi_id, loai, khoa));
CREATE TABLE IF NOT EXISTS chat_nguoi(uid INTEGER PRIMARY KEY, da_xem INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS i_chat_luc ON chat_hoi(khach_luc);
CREATE INDEX IF NOT EXISTS i_chat_sdt ON chat_hoi(sdt) WHERE sdt<>'';
CREATE INDEX IF NOT EXISTS i_chat_cn ON chat_hoi(cap_nhat);
CREATE INDEX IF NOT EXISTS i_chat_tai ON chat_hoi(page_id, cap_nhat) WHERE can_tai=1;
CREATE INDEX IF NOT EXISTS i_chat_tin ON chat_tin(hoi_id, luc);
CREATE INDEX IF NOT EXISTS i_chat_tin_luc ON chat_tin(luc);
CREATE INDEX IF NOT EXISTS i_chat_bao ON chat_bao(luc);
"""

# Đã lên đơn từ lúc bắt đầu lần hỏi này: đơn CRM nối thẳng, hoặc đơn (kể cả lấy từ POS Cake) của khách có cùng số. Lượt "để lại số" chưa lên món thì chưa tính
DA_DON = f"""(h.don_id IS NOT NULL OR EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND h.dot_tu<>'' AND o.created>=h.dot_tu AND o.status<>'Hủy đơn' AND NOT {CHUA_LEN}))"""
TU = "chat_hoi h LEFT JOIN customers c ON h.sdt<>'' AND c.phone=h.sdt"
CHUA_XONG = "h.xong_luc<h.khach_luc"  # bấm Xong rồi khách nhắn tiếp thì tự mở lại


def co():
    return 'chat' in du_an.D['ket_noi']


def tat_lay(db, page_id):
    """Quản lý đang tắt lấy tin của Page này, hoặc của cả kết nối. Page đã gỡ thì không tính là tắt."""
    p = db.execute('SELECT bat FROM chat_page WHERE id=?', (page_id,)).fetchone()
    return bool(p) and not (p['bat'] and cau_hinh(db, MA).get('bat'))


def cho_gui(ch):
    """Nhân viên có được trả lời khách từ CRM không. ch: cau_hinh(db, MA). Không phụ thuộc việc lấy tin đang bật hay tắt."""
    return ch.get('gui') is not False


# ---------- Gọi API ----------
def goc():
    """Chỉ bài kiểm được đổi, và chỉ đổi về chính máy này."""
    g = os.environ.get('PANCAKE_CHAT_GOC', '').rstrip('/')
    try:
        u = urlsplit(g)
        if u.scheme == 'http' and u.hostname == '127.0.0.1' and not u.username:
            return g
    except ValueError:
        pass
    return 'https://pages.fm/api'


_mo = nhip_api.Cua('chat', urllib.request.build_opener(pc._KhongChuyenHuong, *([urllib.request.ProxyHandler({})] if goc().startswith('http:') else [])))
_khoa_nhip, _lan_goi = threading.Lock(), {}


def _gian(ai):
    """Giữ nhịp riêng từng Page, kể cả khi người dùng bấm tải lại giữa lượt tự động."""
    with _khoa_nhip:
        nay = time.monotonic()
        luc = max(nay, _lan_goi.get(ai, 0) + GIAN)
        _lan_goi[ai] = luc
    if luc > nay:
        time.sleep(luc - nay)


def _doc_loi(ma, d):
    """(LoiPancake, có nên thử lại). Lời của Pancake không đưa ra màn vì có thể kèm khóa."""
    chu = bo_dau(str(d.get('message') or '')) if isinstance(d, dict) else ''
    if ma in (401, 403) or 'token' in chu:
        return LoiPancake('Pancake không nhận khóa này. Khóa bị đổi, hoặc không đúng Page', True), False
    if ma == 429 or 'too many' in chu:
        return LoiPancake('Pancake báo gọi quá nhanh. CRM sẽ tự thử lại sau', tam=True), True
    if ma >= 500:
        return LoiPancake('Máy chủ Pancake đang gặp sự cố. CRM sẽ tự thử lại sau', tam=True), True
    return LoiPancake(f'Pancake từ chối yêu cầu (mã {ma})'), False


def _lay(url, ai, han):
    het = time.monotonic() + han
    for lan in range(3):
        _gian(ai)
        cho = 2 ** lan
        try:
            with _mo.open(urllib.request.Request(url, headers={'Accept': 'application/json', 'User-Agent': 'CRM'}), timeout=max(1, min(20, het - time.monotonic()))) as r:
                d = json.loads(r.read(20_000_001))
            if isinstance(d, dict) and d.get('success') is not False:
                return d
            loi, lai = _doc_loi(400, d)
        except urllib.error.HTTPError as e:
            try:
                d = json.loads(e.read(100_000))
            except (ValueError, OSError, http.client.HTTPException):
                d = {}
            loi, lai = _doc_loi(e.code, d)
            e.close()
        except ValueError:
            loi, lai = LoiPancake('Pancake trả về nội dung không đọc được', tam=True), True
        except (OSError, http.client.HTTPException):
            loi, lai = LoiPancake('Không kết nối được tới Pancake. Kiểm tra mạng của máy chủ CRM', tam=True), True
        if not lai or lan == 2 or time.monotonic() + cho >= het:
            break
        time.sleep(cho)
    raise loi from None


def _gui(url, ai, than, loai, han=25):
    """Lệnh ghi: gọi đúng một lần, không tự thử lại vì thử lại có thể gửi hai tin cho khách."""
    _gian(ai)
    try:
        with _mo.open(urllib.request.Request(url, than, {'Accept': 'application/json', 'User-Agent': 'CRM', 'Content-Type': loai}, method='POST'), timeout=han) as r:
            d = json.loads(r.read(2_000_001))
    except urllib.error.HTTPError as e:
        try:
            d = json.loads(e.read(100_000))
        except (ValueError, OSError, http.client.HTTPException):
            d = {}
        e.close()
        if e.code >= 500:
            raise LoiPancake('Pancake đang lỗi, chưa rõ đã nhận chưa. Xem lại bên Pancake trước khi gửi lại', tam=True) from None
        raise _doc_loi(e.code, d)[0] from None
    except (OSError, http.client.HTTPException, ValueError):
        raise LoiPancake('Mạng ngắt giữa chừng, chưa rõ đã gửi chưa. Xem lại bên Pancake trước khi gửi lại', tam=True) from None
    if not isinstance(d, dict) or d.get('success') is False:
        chu = bo_dau(json.dumps(d, ensure_ascii=False)) if isinstance(d, dict) else ''
        if 'token' in chu:
            raise _doc_loi(401, d)[0]
        if any(t in chu for t in ('24 h', '24h', 'window', 'outside', '7 day', 'policy')):
            raise LoiPancake('Facebook không cho nhắn: khách im quá lâu, đã hết hạn nhắn tin. Gọi điện cho khách')
        raise LoiPancake('Pancake báo chưa làm được việc này. Thử lại, hoặc làm bên Pancake')
    return d


def nhip_page(page_id):
    """Tên bộ đếm các lệnh ghi của một Page. Bộ đếm 'chat' gộp mọi Page nên không nói được khóa nào hỏng."""
    return f'{MA}:{page_id}'


class Goi:
    """Các lệnh của một Page."""
    def __init__(self, page_id, khoa=None, han=60):
        self.page, self.khoa, self.han = page_id, khoa or lay_khoa(f'{MA}:{page_id}'), han
        if not self.khoa:
            raise LoiPancake('Page này chưa có khóa', True)

    def get(self, duong, ban='v1', **q):
        return _lay(f"{goc()}/public_api/{ban}/pages/{quote(self.page, safe='')}{duong}?{urlencode({**q, 'page_access_token': self.khoa})}", self.page, self.han)

    def hoi_thoai(self, sau=''):
        d = self.get('/conversations', 'v2', order_by='updated_at', **({'last_conversation_id': sau} if sau else {}))
        return [c for c in d.get('conversations') or [] if isinstance(c, dict) and c.get('id')]

    def tin(self, hoi, da_co=0):
        d = self.get(f"/conversations/{quote(hoi, safe='')}/messages", **({'current_count': da_co} if da_co else {}))
        return [m for m in d.get('messages') or [] if isinstance(m, dict) and m.get('id')], d

    def the(self):
        return [[t['id'], chuoi(t.get('text'), 40), mau(t.get('color'))] for t in self.get('/tags').get('tags') or [] if isinstance(t, dict) and t.get('id') is not None and t.get('text')][:120]

    def tin_mau(self):
        """[[phím tắt, chữ, [địa chỉ ảnh], số tệp khác]] các câu trả lời nhanh của Page, đúng thứ tự bên Pancake."""
        kq = []
        for r in (self.get('/quick_replies').get('quick_replies') or [])[:2000]:
            m = [m for m in r.get('messages') or [] if isinstance(m, dict)] if isinstance(r, dict) else []
            chu = '\n'.join(c for c in (_chu({'message': i.get('message')}) for i in m) if c)
            anh = [str(p.get('url') or p.get('preview_url') or '')[:1000] for i in m for p in i.get('photos') or [] if isinstance(p, dict)]
            if chu or any(anh):
                kq.append([chuoi(r.get('shortcut'), 60), chu[:3000], [u for u in anh if u], sum(len(i.get('files') or []) for i in m)])
        return kq

    def _ghi(self, duong, than, loai):
        """Lệnh ghi bằng khóa Page, nhớ khóa có được nhận không ở bộ đếm riêng của Page (nhip_page). Mạng đứt, khách quá hạn nhắn không nói gì về khóa nên không tính."""
        t = time.monotonic()
        try:
            kq = _gui(f"{goc()}/public_api/v1/pages/{quote(self.page, safe='')}{duong}?{urlencode({'page_access_token': self.khoa})}", self.page, than, loai)
        except LoiPancake as e:
            if e.khoa:
                nhip_api.ghi(nhip_page(self.page), (time.monotonic() - t) * 1000, 401)
            raise
        nhip_api.ghi(nhip_page(self.page), (time.monotonic() - t) * 1000)
        return kq

    def post(self, duong, than):
        return self._ghi(duong, json.dumps(than).encode(), 'application/json')

    def len_anh(self, d, kieu):
        """Đưa ảnh lên Pancake, trả mã nội dung để gửi."""
        b = '----crm' + secrets.token_hex(16)
        than = f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="anh.{kieu.split("/")[1]}"\r\nContent-Type: {kieu}\r\n\r\n'.encode() + d + f'\r\n--{b}--\r\n'.encode()
        kq = self._ghi('/upload_contents', than, f'multipart/form-data; boundary={b}')
        if not kq.get('id'):
            raise LoiPancake('Pancake chưa nhận ảnh này. Thử ảnh khác')
        return str(kq['id'])

    def nguoi(self):
        d = self.get('/users')
        return [{'id': str(u['id']), 'ten': chuoi(u.get('name'), 100)} for u in d.get('users') or d.get('data') or [] if isinstance(u, dict) and u.get('id')]


def _ds_page(khoa_tk, **q):
    d = _lay(f"{goc()}/v1/pages?{urlencode({'access_token': khoa_tk, **q})}", 'tk', 25)
    nhom = d.get('categorized') if isinstance(d.get('categorized'), dict) else d
    ds = nhom.get('activated') or d.get('pages') or []
    if isinstance(ds, dict):
        ds = ds.get('activated') or []
    return [{'id': str(p['id']), 'ten': chuoi(p.get('name') or p.get('username'), 120), 'khoa': str((p.get('settings') or {}).get('page_access_token') or '')}
            for p in ds if isinstance(p, dict) and p.get('id')]


def cac_page(khoa_tk):
    """[{id, ten, khoa}] các Page tài khoản này quản lý. Khóa tài khoản không được lưu. Khóa Page trống khi chưa tạo, hoặc tài khoản không phải quản trị viên."""
    ds = _ds_page(khoa_tk)
    if ds and not any(p['khoa'] for p in ds):  # có tài khoản chỉ nhận khóa Page khi hỏi đích danh
        try:
            co = {p['id']: p['khoa'] for p in _ds_page(khoa_tk, fields='activated{id,settings{page_access_token}}')}
        except LoiPancake:
            co = {}
        for p in ds:
            p['khoa'] = co.get(p['id'], '')
    return ds


def tao_khoa(khoa_tk, pid, han=20):
    """Nhờ Pancake tạo khóa cho một Page. Khóa cũ của Page (nếu có) hết tác dụng, nên chỉ gọi khi người dùng bấm. Trả '' khi Pancake nhận lệnh mà không kèm khóa."""
    d = _gui(f"{goc()}/v1/pages/{quote(pid, safe='')}/generate_page_access_token?{urlencode({'access_token': khoa_tk})}", 'tk', b'{}', 'application/json', han)
    for x in (d, d.get('data'), d.get('page'), (d.get('page') or {}).get('settings') if isinstance(d.get('page'), dict) else None):
        for k in ('page_access_token', 'access_token', 'token'):
            if isinstance(x, dict) and isinstance(x.get(k), str) and len(x[k]) >= 16 and x[k] != khoa_tk:
                return x[k]
    return ''


# ---------- Ảnh trong hội thoại ----------
# Trang CRM không cho trình duyệt tự nạp ảnh từ nơi khác, nên máy chủ lấy hộ. Chỉ nhận ảnh ở kho của Pancake và Facebook
KHO_ANH = re.compile(r'(?:[a-z0-9-]+\.)*(?:pancake\.vn|fbcdn\.net|fbsbx\.com)')
_anh, _anh_nang, _anh_khoa, _anh_luot = OrderedDict(), 0, threading.Lock(), threading.BoundedSemaphore(8)


def duoc_lay(u):
    if goc().startswith('http:') and u.startswith(goc() + '/'):
        return True
    try:
        p = urlsplit(u)
        return p.scheme == 'https' and p.port in (None, 443) and not p.username and bool(KHO_ANH.fullmatch(p.hostname or ''))
    except ValueError:
        return False


def lay_anh(u):
    """(loại, nội dung) hoặc None. Nhớ 24 MB ảnh gần nhất trong bộ nhớ, không ghi ra ổ đĩa."""
    global _anh_nang
    with _anh_khoa:
        if u in _anh:
            _anh.move_to_end(u)
            return _anh[u]
    kq, dang = None, u
    if not _anh_luot.acquire(timeout=6):
        return None
    try:
        for _ in range(4):
            if not duoc_lay(dang):
                break
            try:
                with _mo.tho.open(urllib.request.Request(dang, headers={'User-Agent': 'CRM'}), timeout=8) as r:
                    d = r.read(6_000_001)
                kieu = kho_anh.loai(d) if len(d) <= 6_000_000 else ''
                kq = (kieu, d) if kieu else None
                break
            except urllib.error.HTTPError as e:
                noi = e.headers.get('Location') if e.code in (301, 302, 303, 307, 308) else None
                e.close()
                if not noi:
                    break
                dang = urljoin(dang, noi)
            except (OSError, http.client.HTTPException, ValueError):
                return None  # đứt mạng: lần sau thử lại
    finally:
        _anh_luot.release()
    with _anh_khoa:
        if u not in _anh:
            _anh[u] = kq
            _anh_nang += len(kq[1]) if kq else 200
            while _anh_nang > 24_000_000:
                cu = _anh.popitem(last=False)[1]
                _anh_nang -= len(cu[1]) if cu else 200
    return kq


def anh_khach(page_id, psid):
    return f"{goc()}/v1/pages/{quote(page_id, safe='')}/avatar/{quote(psid, safe='')}"


# ---------- Đọc dữ liệu gọn ----------
_THE_HTML, _XUONG = re.compile(r'<[^>]*>'), re.compile(r'<br\s*/?>|</(?:div|p|li)>', re.I)
SDT = re.compile(r'(?<![\d/])(?:\+?84|0)(?:[\s.\-]?\d){9}(?!\d)')
DINH = {'photo': 'Ảnh', 'image': 'Ảnh', 'video': 'Video', 'sticker': 'Nhãn dán', 'audio': 'Ghi âm', 'file': 'Tệp', 'template': 'Mẫu tin', 'system_message': 'Thông báo'}


def mau(v):
    return v.lower() if isinstance(v, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', v) else '#7b8794'


def doc_ghi_chu(ds):
    """Ghi chú về khách, mới nhất trước: [[mã, chữ, người viết, lúc]]."""
    kq = []
    for n in ds or []:
        if isinstance(n, dict) and n.get('message') and not n.get('removed_at'):
            try:
                luc = dt.datetime.fromtimestamp(int(n.get('created_at') or 0) / 1000, pc.VN).strftime('%Y-%m-%dT%H:%M:%S') if n.get('created_at') else ''
            except (ValueError, OSError, TypeError, OverflowError):
                luc = ''
            kq.append([chuoi(n.get('id'), 80), chuoi(n['message'], 2000), chuoi((n.get('created_by') or {}).get('fb_name'), 80), luc])
    return json.dumps(sorted(kq, key=lambda n: n[3], reverse=True)[:30], ensure_ascii=False)


def _chu(m):
    t = m.get('original_message')
    if not t:
        t = html.unescape(_THE_HTML.sub('', _XUONG.sub('\n', str(m.get('message') or ''))))
    return re.sub(r'\n{3,}', '\n\n', chuoi(t, 4000))


def doc_tin(m, page_id):
    """Một tin gọn. ben: khach | shop | may (tin tự động, không tính là đã trả lời khách)."""
    ai = m.get('from') if isinstance(m.get('from'), dict) else {}
    ben = 'khach' if str(ai.get('id') or '') != page_id and not ai.get('admin_id') and not ai.get('uid') else 'may' if ai.get('is_automated') else 'shop'
    dinh = []
    for a in (m.get('attachments') or [])[:10]:
        if isinstance(a, dict):
            u = str(a.get('url') or a.get('link') or '')
            dinh.append([DINH.get(str(a.get('type')), 'Đính kèm'), u if (u.startswith('https://') or duoc_lay(u)) and len(u) < 1500 else '', chuoi(a.get('title') or a.get('message') or a.get('name'), 200)])
    return dict(id=str(m['id']), luc=pc.gio_vn(m['inserted_at']), ben=ben, ten=chuoi(ai.get('admin_name') or (ai.get('name') if ben == 'khach' else ''), 100), chu=_chu(m), dinh=dinh)


def doc_hoi(c, page_id):
    ds = c.get('recent_phone_numbers') or []
    so = [pc.sdt_that(p.get('phone_number') if isinstance(p, dict) else p) for p in ds]
    giao = next((str(u['id']) for u in c.get('current_assign_users') or [] if isinstance(u, dict) and u.get('id')), '') or next((str(u) for u in c.get('assignee_ids') or [] if u), '')
    qc = [str(a) for a in c.get('ad_ids') or [] if a] + [str(a['ad_id']) for a in c.get('ads') or [] if isinstance(a, dict) and a.get('ad_id')]
    cuoi, pk = c.get('last_sent_by') or {}, c.get('page_customer') if isinstance(c.get('page_customer'), dict) else {}
    kh = next((k for k in c.get('customers') or [] if isinstance(k, dict)), {})
    return dict(id=str(c['id']), page_id=page_id, da_xem=int(c.get('seen') is not False), cuoi_shop=int(str(cuoi.get('id') or '') == page_id or bool(cuoi.get('admin_id') or cuoi.get('uid'))), psid=chuoi(kh.get('fb_id') or (c.get('from') or {}).get('id') or pk.get('psid'), 60),
                kh_id=chuoi(pk.get('id') or kh.get('id'), 80), **({'ghi_chu': doc_ghi_chu(pk['notes'])} if isinstance(pk.get('notes'), list) else {}), loai=chuoi(c.get('type'), 20), ten=chuoi((c.get('from') or {}).get('name'), 120), sdt=next((s for s in so if s), ''), trich=chuoi(c.get('snippet'), 300),
                goc_luc=pc.gio_vn(c['inserted_at']) if c.get('inserted_at') else '', cap_nhat=pc.gio_vn(c['updated_at']), ad_id=qc[-1][:60] if qc else '', bai_viet=chuoi(c.get('post_id'), 80), giao=giao[:60],
                the=json.dumps([[t.get('id'), chuoi(t.get('text'), 40), mau(t.get('color'))] for t in c.get('tags') or [] if isinstance(t, dict) and t.get('text')][:12], ensure_ascii=False))


# ---------- Chấm khách bằng luật ----------
_CO = lambda *tu: re.compile(r'(?<![a-z0-9])(?:' + '|'.join(tu) + r')(?![a-z0-9])')
HOI_GIA = _CO('gia', 'bao nhieu', 'bn', 'bnhieu', 'nhiu', 'bao tien', 'may tien', 'xin gia', 'bao gia')
HOI_SIZE = _CO('size', 'sz', r'\d{2,3} ?(?:kg|ki|can|ky)', r'1m ?\d{1,2}', 'can nang', 'mac vua', 'vua khong', 'form')
CHOT = _CO('chot', 'dat hang', 'dat (?:cho|1|2|3|mot|hai|bo)', r'lay (?:cho|1|2|3|mot|hai|bo|mau|size|em|c|chi|minh)', 'mua', 'gui (?:cho|ve)', 'ship (?:cho|ve|toi)', 'len don', 'giao (?:cho|ve|toi)')
HOI_GIAO = _CO('ship', 'phi giao', 'freeship', 'mien phi giao', 'cod', 'kiem hang', 'bao gio nhan', 'may ngay', 'chuyen khoan', 'stk')
HOI_HANG = _CO('con hang', 'con mau', 'con size', 'mau gi', 'mau nao', 'chat', 'chat lieu', 'lua', 'xem mau', 'anh that', 'tu van')
TU_CHOI = _CO('khong mua', 'ko mua', 'k mua', 'khong lay', 'ko lay', 'dat qua', 'thoi khong', 'thoi ko', 'huy don', 'khong can', 'dung nhan')
SUY_NGHI = _CO('de xem', 'suy nghi', 'tham khao', 'hoi chong', 'luc khac', 'khi khac', 'de sau')
DIA_CHI = re.compile(r'(?<![a-z])(?:so nha|duong|pho|phuong|xa|quan|huyen|tinh|thanh pho|tp|thi tran|thi xa|thon|xom|ap|to \d|ngo|ngach|hem|khu|chung cu|toa|lo|dia chi|dc|đc)(?![a-z])')
DAU = {'so': ('Để lại số', 35), 'chot': ('Muốn mua', 30), 'dia_chi': ('Cho địa chỉ', 20), 'ma': ('Hỏi đúng mã', 10), 'size': ('Hỏi size', 15), 'gia': ('Hỏi giá', 15), 'giao': ('Hỏi giao hàng', 10), 'hang': ('Hỏi hàng', 8),
       'qc': ('Từ quảng cáo', 5), 'nghi': ('Còn suy nghĩ', -10), 'choi': ('Không mua', -45)}


def la_dia_chi(chu):
    """Có vẻ là địa chỉ giao: từ hai từ chỉ nơi chốn, hoặc một từ kèm số nhà."""
    t = bo_dau(chu)
    n = len(DIA_CHI.findall(t))
    return len(t) >= 8 and (n >= 2 or n == 1 and re.search(r'\d', SDT.sub('', t)) is not None and (',' in t or len(t.split()) >= 5))


def tim_ma(chu, ds_ma):
    """Mã hàng khách nhắc, theo danh mục đang bán. Mã toàn chữ thường (gội, xả) dễ lẫn lời nói nên chỉ nhận mã có số."""
    t = set(re.findall(r'[a-z0-9]+(?:[-.][a-z0-9]+)*', bo_dau(chu)))
    return [m for k, m in ds_ma.items() if k in t]


def cham(tin, sdt, ad_id, ds_ma):
    """(điểm, mức, các dấu hiệu) từ tin của khách trong lần hỏi này."""
    noi = [m['chu'] for m in tin if m['ben'] == 'khach' and m['chu']]
    if not noi and not sdt:
        return 0, 'nguoi', []
    t = '\n'.join(bo_dau(c) for c in noi)
    co_ = {'so': bool(sdt), 'chot': CHOT.search(t), 'dia_chi': any(la_dia_chi(c) for c in noi), 'ma': any(tim_ma(c, ds_ma) for c in noi), 'size': HOI_SIZE.search(t), 'gia': HOI_GIA.search(t),
           'giao': HOI_GIAO.search(t), 'hang': HOI_HANG.search(t), 'qc': bool(ad_id), 'nghi': SUY_NGHI.search(t), 'choi': TU_CHOI.search(t)}
    if co_['choi']:
        co_['chot'] = None  # "không mua" có chữ mua
    dau = [k for k in DAU if co_[k]]
    diem = max(0, min(100, sum(DAU[k][1] for k in dau)))
    return diem, 'nong' if diem >= NONG else 'am' if diem >= AM else 'nguoi', dau


def ma_ban(db):
    return {bo_dau(r[0]): r[0] for r in db.execute('SELECT ma FROM san_pham WHERE dang_ban=1') if re.search(r'\d', r[0])}


def tinh_lai(db, hid, ds_ma=None):
    """Tính lại mốc thời gian, số điện thoại, điểm của một hội thoại từ các tin đang có."""
    h = db.execute('SELECT * FROM chat_hoi WHERE id=?', (hid,)).fetchone()
    tin = [dict(r) for r in db.execute('SELECT luc,ben,chu FROM (SELECT * FROM chat_tin WHERE hoi_id=? ORDER BY luc DESC,id DESC LIMIT ?) ORDER BY luc,id', (hid, TIN_CHAM))]  # khách nhắn dồn cả nghìn tin cũng không làm chậm lượt kéo
    khach = [m['luc'] for m in tin if m['ben'] == 'khach']
    shop_luc = max((m['luc'] for m in tin if m['ben'] == 'shop'), default='')
    dot, truoc = '', ''
    for luc in khach:
        if not truoc or (dt.datetime.fromisoformat(luc) - dt.datetime.fromisoformat(truoc)).days >= DOT:
            dot = luc
        truoc = luc
    trong_dot = [m for m in tin if m['luc'] >= dot] if dot else []
    so = next((s for m in reversed(trong_dot) if m['ben'] == 'khach' for x in SDT.findall(m['chu']) if (s := pc.sdt_that(x))), '')
    diem, muc, dau = cham(trong_dot, so, h['ad_id'], ma_ban(db) if ds_ma is None else ds_ma)
    ai = db.execute("SELECT den_luc,kq FROM chat_ai WHERE hoi_id=? AND kq<>'' AND den_luc>=?", (hid, dot or '9')).fetchone()
    if ai:  # AI đọc cả câu chuyện nên được quyết mức, trừ khi khách vừa nhắn thêm thứ làm điểm cao hơn
        m = json.loads(ai['kq']).get('muc')
        moi = khach and khach[-1] > ai['den_luc']
        muc = m if m in ('nong', 'am', 'nguoi') and not (moi and muc == 'nong') else muc
    db.execute('UPDATE chat_hoi SET khach_luc=?,shop_luc=?,cho_tu=?,dot_tu=?,sdt=?,diem=?,muc=?,dau=?,don_id=CASE WHEN dot_tu=? THEN don_id END WHERE id=?',
               (khach[-1] if khach else '', shop_luc, next((l for l in khach if l > shop_luc), ''), dot, so or h['sdt'], diem, muc, json.dumps(dau), dot, hid))


# ---------- Ghi ----------
def ghi_hoi(db, d, nv):
    """Thêm hoặc cập nhật một hội thoại. Trả True nếu có thay đổi cần tải tin."""
    cu = db.execute('SELECT cap_nhat,sdt FROM chat_hoi WHERE id=?', (d['id'],)).fetchone()
    d = {**d, 'uid': (nv.get(d['giao']) or {}).get('uid')}
    if cu and cu['cap_nhat'] >= d['cap_nhat']:
        if cu['cap_nhat'] == d['cap_nhat']:  # không có tin mới nhưng bên Pancake có thể vừa gắn thẻ, giao người, mở xem
            nhe = [k for k in ('giao', 'uid', 'the', 'da_xem', 'cuoi_shop', 'psid', 'kh_id', 'ghi_chu') if k in d]
            if db.execute(f"UPDATE chat_hoi SET {','.join(k + '=?' for k in nhe)} WHERE id=? AND ({' OR '.join(k + ' IS NOT ?' for k in nhe)})", (*(d[k] for k in nhe), d['id'], *(d[k] for k in nhe))).rowcount:
                doi()
        return False
    doi()
    if cu:
        d['sdt'] = d['sdt'] or cu['sdt']
        db.execute(f"UPDATE chat_hoi SET can_tai=1,{','.join(k + '=?' for k in d if k != 'id')} WHERE id=?", (*(v for k, v in d.items() if k != 'id'), d['id']))
    else:
        db.execute(f"INSERT INTO chat_hoi({','.join(d)}) VALUES({','.join('?' * len(d))})", tuple(d.values()))
    return True


def tai_tin(goi, hid):
    """Tải tin mới của một hội thoại rồi chấm lại. Đứt mạng thì can_tai vẫn còn, lượt sau tải tiếp."""
    with core.doc() as db:
        h = db.execute('SELECT cap_nhat FROM chat_hoi WHERE id=?', (hid,)).fetchone()
        co_ = {r[0] for r in db.execute('SELECT id FROM chat_tin WHERE hoi_id=? ORDER BY luc DESC LIMIT 200', (hid,))}
    if not h:
        return
    moi, da, phu = [], 0, {}
    while da < TOI_DA_TIN:
        ds, d = goi.tin(hid, da)
        phu = phu or d
        da += len(ds)
        for m in ds:
            try:
                moi.append(doc_tin(m, goi.page))
            except (KeyError, ValueError, TypeError):
                pass  # một tin lạ không làm hỏng cả hội thoại
        if len(ds) < 30 or any(str(m['id']) in co_ for m in ds):
            break
    han = core.cong_ngay(core.hom_nay(), -GIU)
    with pc._ghi() as db:
        cu, dung = {r[0]: r[1:] for r in db.execute('SELECT id,ben,ten FROM chat_tin WHERE hoi_id=? AND tam=0', (hid,))}, set()
        for t in rows(db.execute('SELECT id,luc,ten,chu,dinh FROM chat_tin WHERE hoi_id=? AND tam=1 ORDER BY luc', (hid,))):
            # Tin gửi từ CRM gặp lại trong lượt đọc: nhận bản của Pancake, giữ tên người đã gửi. Quá 15 phút không gặp lại thì bỏ bản tạm
            # Mỗi bản tạm nhận một tin riêng: gửi hai cụm ảnh liền nhau thì chữ đều trống, phải phân biệt bằng số ảnh và thứ tự
            so = len(json.loads(t['dinh']))
            that = min((m for m in moi if m['ben'] != 'khach' and m['id'] not in dung and cu.get(m['id']) != ('shop', t['ten']) and (m['id'] == t['id'] or m['chu'] == t['chu'] and bool(m['dinh']) == (t['dinh'] != '[]') and abs((dt.datetime.fromisoformat(m['luc']) - dt.datetime.fromisoformat(t['luc'])).total_seconds()) < 180)), key=lambda m: (m['id'] != t['id'], abs(len(m['dinh']) - so), m['luc']), default=None)
            if that:
                that.update(ben='shop', ten=t['ten'])
                dung.add(that['id'])
                db.execute("UPDATE chat_tin SET ben='shop',ten=? WHERE id=? AND tam=0", (t['ten'], that['id']))
            if that or t['luc'] < (dt.datetime.now() - dt.timedelta(minutes=15)).isoformat():
                db.execute('DELETE FROM chat_tin WHERE id=?', (t['id'],))
        db.executemany('INSERT INTO chat_tin(id,hoi_id,luc,ben,ten,chu,dinh) VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET chu=excluded.chu, dinh=excluded.dinh WHERE chu<>excluded.chu',
                       [(m['id'], hid, m['luc'], m['ben'], m['ten'], m['chu'], json.dumps(m['dinh'], ensure_ascii=False)) for m in moi if m['luc'] >= han])
        tinh_lai(db, hid)
        kh = next((k for k in (phu.get('conv_customers') or phu.get('customers') or []) if isinstance(k, dict)), {})
        if isinstance(phu.get('notes'), list):
            db.execute('UPDATE chat_hoi SET ghi_chu=? WHERE id=?', (doc_ghi_chu(phu['notes']), hid))
        if kh.get('id'):
            db.execute("UPDATE chat_hoi SET kh_id=? WHERE id=? AND kh_id=''", (chuoi(kh['id'], 80), hid))
        doi()
        db.execute('UPDATE chat_hoi SET can_tai=0 WHERE id=? AND cap_nhat=?', (hid, h['cap_nhat']))


def noi_nguoi(db, page_ten, ds):
    """Nối người bên Pancake với nhân viên CRM: trùng mã đã nối ở POS Cake, hoặc trùng họ tên và chỉ có một người. Người quản lý đã chọn thì giữ."""
    nv, pos = cau_hinh(db, MA + '_nv'), pc.ds_nv(db)
    ten = {}
    for r in db.execute('SELECT id,name FROM users WHERE active=1'):
        ten.setdefault(bo_dau(r['name']), []).append(r['id'])
    truoc = json.dumps(nv, sort_keys=True)
    for u in ds:
        cu = nv.get(u['id'], {})
        trung = ten.get(bo_dau(u['ten']), [])
        nv[u['id']] = {'ten': u['ten'] or cu.get('ten', ''), 'page': page_ten, 'tay': cu.get('tay', False),
                       'uid': cu.get('uid') if cu.get('tay') or cu.get('uid') else (pos.get(u['id']) or {}).get('uid') or (trung[0] if len(trung) == 1 else None)}
    if json.dumps(nv, sort_keys=True) != truoc:
        ghi_cau_hinh(db, MA + '_nv', nv)
    ap_nguoi(db, nv)


def nguoi_lam(db, nv):
    """Bảng ghép người Pancake với nhân viên, người đã khóa thì thay bằng người nhận bàn giao hoặc để trống. Bảng đã lưu giữ nguyên, mở khóa là về người cũ."""
    thay = rules.nguoi_thay(db)
    return {k: {**v, 'uid': thay.get(v.get('uid'), v.get('uid'))} for k, v in nv.items()}


def ap_nguoi(db, nv):
    db.executemany('UPDATE chat_hoi SET uid=? WHERE giao=? AND uid IS NOT ?', [(v['uid'], k, v['uid']) for k, v in nguoi_lam(db, nv).items()])


# ---------- Lượt kéo ----------
TRANG_THAI = {'dang': False, 'luc': '', 'con': 0}
_lan_doi = [int(time.time() * 1000)]  # tăng mỗi khi hội thoại đổi, để màn đang mở biết có cần tải lại không
_xem_luc, _phu_luc = [0.0], {}


def doi():
    _lan_doi[0] += 1


def ban():
    return _lan_doi[0]


def dang_xem():
    """Có người đang mở màn: vòng kéo chạy nhịp nhanh."""
    if time.monotonic() - _xem_luc[0] > 30:
        _danh_thuc.set()
    _xem_luc[0] = time.monotonic()


_luot, _danh_thuc = threading.Lock(), threading.Event()
_nv_ngay = {}


def _keo_page(p, ngay):
    goi, dau = Goi(p['id']), int(time.time())
    if _nv_ngay.get(p['id']) != core.hom_nay():  # danh sách nhân viên đổi chậm, mỗi ngày hỏi một lần
        try:
            ds = goi.nguoi()
            with pc._ghi() as db:
                noi_nguoi(db, p['ten'], ds)
            _nv_ngay[p['id']] = core.hom_nay()
        except LoiPancake as e:
            if e.khoa:
                raise
    if time.monotonic() - _phu_luc.get(p['id'], -PHU) >= PHU:
        for cot, lay in (('the', goi.the), ('mau', goi.tin_mau)):
            try:
                v = json.dumps(lay(), ensure_ascii=False)
                with pc._ghi() as db:
                    db.execute(f'UPDATE chat_page SET {cot}=? WHERE id=?', (v, p['id']))
            except LoiPancake as e:
                if e.khoa:
                    raise
            except (KeyError, ValueError, TypeError, AttributeError):
                logging.error('Pancake chat: không đọc được thẻ hoặc tin mẫu')
        _phu_luc[p['id']] = time.monotonic()
    moc = p['moc'] or dau - ngay * 86400
    tu, sau, da = dt.datetime.fromtimestamp(moc - CHONG, pc.VN).strftime('%Y-%m-%dT%H:%M:%S'), '', set()
    for _ in range(200):
        ds = goi.hoi_thoai(sau)
        moi = [c for c in ds if str(c['id']) not in da]
        da.update(str(c['id']) for c in moi)
        gon = []
        for c in moi:
            try:
                gon.append(doc_hoi(c, p['id']))
            except (KeyError, ValueError, TypeError, AttributeError):
                logging.error('Pancake chat: có hội thoại không đọc được')
        with pc._ghi() as db:
            nv = nguoi_lam(db, cau_hinh(db, MA + '_nv'))
            for d in gon:
                if d['cap_nhat'] >= tu or db.execute('SELECT 1 FROM chat_hoi WHERE id=?', (d['id'],)).fetchone():
                    ghi_hoi(db, d, nv)
        if not moi or any(d['cap_nhat'] < tu for d in gon) or not gon:
            break
        sau = str(ds[-1]['id'])
    with core.doc() as db:
        can = [r[0] for r in db.execute('SELECT id FROM chat_hoi WHERE page_id=? AND can_tai=1 ORDER BY cap_nhat DESC LIMIT ?', (p['id'], MOI_LUOT))]
    for hid in can:
        tai_tin(goi, hid)
    with pc._ghi() as db:
        db.execute("UPDATE chat_page SET moc=?,luc=?,loi='',dung=0 WHERE id=?", (dau, bay_gio(), p['id']))


def keo():
    """Một lượt qua mọi Page đang bật. Page hỏng khóa thì dừng riêng Page đó."""
    if not _luot.acquire(blocking=False):
        return
    TRANG_THAI['dang'] = True
    try:
        with core.doc() as db:
            ch, ds = cau_hinh(db, MA), [dict(r) for r in db.execute('SELECT * FROM chat_page WHERE bat=1 AND dung=0')]
        for p in ds if ch.get('bat') else ():
            try:
                _keo_page(p, int(ch.get('ngay') or 2))
            except LoiPancake as e:
                with pc._ghi() as db:
                    db.execute('UPDATE chat_page SET loi=?,dung=? WHERE id=?', (e.msg, int(e.khoa), p['id']))
        with pc._ghi() as db:
            tao_bao(db, ch.get('bat_luc') or '9')
            TRANG_THAI['con'] = db.execute("SELECT COUNT(*) FROM chat_hoi h JOIN chat_page p ON p.id=h.page_id WHERE h.can_tai=1 AND p.bat=1 AND p.loi=''").fetchone()[0] if ch.get('bat') else 0
            don_cu(db)
    finally:
        TRANG_THAI.update(dang=False, luc=bay_gio())
        _luot.release()


def don_cu(db):
    han = core.cong_ngay(core.hom_nay(), -GIU)
    db.execute('DELETE FROM chat_tin WHERE luc<?', (han,))
    if db.execute("DELETE FROM chat_hoi WHERE cap_nhat<? AND can_tai=0", (han,)).rowcount:
        for b in ('chat_ai', 'chat_bao'):
            db.execute(f'DELETE FROM {b} WHERE hoi_id NOT IN(SELECT id FROM chat_hoi)')
    db.execute('DELETE FROM chat_bao WHERE luc<?', (core.cong_ngay(core.hom_nay(), -7),))


# ---------- Báo sale ----------
def tao_bao(db, bat_luc):
    """Sinh lời báo cho khách tiềm năng. Mỗi lần khách chờ chỉ báo một lần mỗi loại. Không báo chuyện cũ trước lúc bật."""
    nay = dt.datetime.now()
    lui = lambda **k: (nay - dt.timedelta(**k)).isoformat(timespec='seconds')
    chen = lambda loai, khoa, dk, *a: db.execute(f"""INSERT OR IGNORE INTO chat_bao(hoi_id,loai,khoa,luc) SELECT h.id,?,{khoa},? FROM {TU}
        WHERE h.loai='INBOX' AND h.khach_luc>=? AND h.khach_luc>=? AND {CHUA_XONG} AND NOT {DA_DON} AND {dk}""", (loai, bay_gio(), lui(days=1), bat_luc, *a))
    chen('so', "h.dot_tu||h.sdt", "h.dau LIKE '%\"so\"%'")
    chen('chot', 'h.dot_tu', "EXISTS(SELECT 1 FROM chat_ai a WHERE a.hoi_id=h.id AND a.den_luc>=h.dot_tu AND a.kq LIKE '%\"chot\": true%')")
    if not os.environ.get('CRM_KHOA'):  # chạy sau Trung tâm thì chuông đã báo khách chờ theo ca, báo thêm ở đây là hai lần
        _bao_cho(chen, lui)
    chen('nguoi', 'h.khach_luc', "h.muc IN('nong','am') AND h.cho_tu='' AND h.khach_luc<=?", lui(hours=20))


def _bao_cho(chen, lui):
    chen('nong', 'h.cho_tu', "h.muc='nong' AND h.cho_tu<>'' AND h.cho_tu<=?", lui(minutes=CHO_NONG))
    chen('cho', 'h.cho_tu', "h.muc='am' AND h.cho_tu<>'' AND h.cho_tu<=?", lui(minutes=CHO_AM))


# ---------- Nối đơn CRM với hội thoại ----------
def thay(x):
    """Ai thấy hội thoại nào: người xem cả đội thấy hết; còn lại thấy phần mình phụ trách và phần chưa ai phụ trách. Dùng với TU."""
    if x.co('xem_het'):
        return '1=1', []
    return '(COALESCE(h.nhan,h.uid,c.owner_id) IS NULL OR COALESCE(h.nhan,h.uid,c.owner_id)=?)', [x.user['id']]


def noi_don(x, hid, oid):
    dk, a = thay(x)
    x.db.execute(f'UPDATE chat_hoi SET don_id=? WHERE id=? AND id IN(SELECT h.id FROM {TU} WHERE h.id=? AND {dk})', (oid, hid, hid, *a))


def goc_don(db, oid):
    """Page, hội thoại, quảng cáo của đơn lên từ một hội thoại, để POS Cake vẫn tính đơn đúng quảng cáo."""
    h = db.execute('SELECT id,page_id,ad_id,bai_viet FROM chat_hoi WHERE don_id=?', (oid,)).fetchone()
    return {'conversation_id': h['id'], 'page_id': h['page_id'], **({'ad_id': h['ad_id']} if h['ad_id'] else {}), **({'post_id': h['bai_viet']} if h['bai_viet'] else {})} if h else {}


def danh_thuc():
    _danh_thuc.set()


def vong_lap():
    cho = 8
    while True:
        _danh_thuc.wait(cho)
        _danh_thuc.clear()
        cho = NHIP
        if core._db is None:
            cho = 5
            continue
        try:
            keo()
            cho = 2 if TRANG_THAI['con'] else NHIP_XEM if time.monotonic() - _xem_luc[0] < 40 else NHIP  # lần đầu nối có cả nghìn hội thoại: tải dồn cho xong rồi mới về nhịp thường
        except Exception as e:  # noqa: BLE001 - vòng nền không được chết
            logging.error('Pancake chat: vòng kéo gặp lỗi (%s)', type(e).__name__)
