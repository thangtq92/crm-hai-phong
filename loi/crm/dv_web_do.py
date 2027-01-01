"""Đo sức khỏe website đang nối: tốc độ, tìm kiếm, AI tìm kiếm, truy cập. Chỉ GET trang công khai, không kèm khóa, không sửa gì trên website. API ở api_dv_web.py.

Mỗi lúc một lượt, chạy nền, tối đa 20 trang, nghỉ giữa các lượt gọi để không làm nặng website. Không dò, không lưu lỗ hổng hay tên phần mềm của website.
Điểm là phần trăm phép xem đạt trên các trang đọc được. Không đo được thì để None, không tự điền số."""
import html
import json
import logging
import re
import ssl
import threading
import time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from . import core
from .core import Loi, bay_gio, nhat_ky, rows
from .nguon import wordpress as W

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_web_do(id INTEGER PRIMARY KEY, trang TEXT NOT NULL, luc TEXT NOT NULL, diem TEXT NOT NULL, kq TEXT NOT NULL, boi INTEGER);
"""
SO_TRANG, SO_ANH, HAN_LUOT, GIU = 20, 30, 240, 30  # trang, ảnh tối đa một lượt; giây cho cả lượt; số lần đo giữ lại
NGHI = .05 if W.KIEM else .7  # giây giữa hai lượt gọi
CHAM, NANG, ANH_NANG, HAN_CC = 800, 500, 200, 21  # ms máy chủ trả lời; KB mã trang; KB một ảnh; ngày còn lại của chứng chỉ thì nhắc
BOT = ('GPTBot', 'OAI-SearchBot', 'ClaudeBot', 'PerplexityBot', 'Google-Extended')
CN, MK = 'Phòng Công nghệ', 'Phòng Marketing'
# mã: (nhóm điểm, mức khi hỏng, tên, cách xử lý, ai làm)
LOI = {
    'khong_mo': ('truy_cap', 'do', 'Trang không mở được', 'Mở thử trang đó. Trang đã bỏ thì chuyển hướng sang trang thay thế và bỏ khỏi sơ đồ trang', CN),
    'cham': ('toc_do', 'do', f'Máy chủ trả lời chậm hơn {CHAM} ms', 'Bật bộ nhớ đệm trang, xem lại gói máy chủ và phần mở rộng chạy nặng', CN),
    'nang': ('toc_do', 'cam', f'Mã trang nặng hơn {NANG} KB', 'Bớt khối không dùng, gộp phần lặp lại trong trình dựng trang', CN),
    'anh_nang': ('toc_do', 'cam', f'Ảnh nặng hơn {ANH_NANG} KB', 'Nén ảnh sang WebP, xuất đúng cỡ hiển thị', CN),
    'h1_thieu': ('seo', 'cam', 'Thiếu tiêu đề chính H1', 'Đặt một H1 nói đúng nội dung trang', MK),
    'h1_nhieu': ('seo', 'cam', 'Có nhiều hơn một H1', 'Giữ một H1, các tiêu đề còn lại đổi thành H2', CN),
    'tieu_de': ('seo', 'do', 'Thiếu tiêu đề trang', 'Viết tiêu đề 30 đến 65 ký tự trong phần SEO', MK),
    'mo_ta': ('seo', 'cam', 'Thiếu mô tả trang', 'Viết mô tả 110 đến 165 ký tự trong phần SEO', MK),
    'anh_mo_ta': ('seo', 'cam', 'Ảnh thiếu mô tả', 'Ghi văn bản thay thế cho từng ảnh trong Thư viện', MK),
    'cau_truc': ('ai', 'cam', 'Chưa có dữ liệu có cấu trúc', 'Bật schema đúng loại trang trong phần mở rộng SEO', CN),
    'so_do': ('seo', 'cam', 'Không thấy sơ đồ trang (sitemap)', 'Bật sơ đồ trang trong phần mở rộng SEO rồi gửi vào Search Console', CN),
    'chan_bot': ('ai', 'do', 'Đang chặn bot AI tìm kiếm', 'Sửa robots.txt để bot AI đọc được các trang công khai', CN),
    'chung_chi': ('truy_cap', 'do', f'Chứng chỉ bảo mật còn dưới {HAN_CC} ngày', 'Gia hạn, và kiểm lại phần tự gia hạn ở nhà cung cấp máy chủ', CN),
}
DAT = {'khong_mo': 'Mọi trang đã đo đều mở được', 'cham': 'Máy chủ trả lời nhanh', 'nang': 'Mã trang gọn', 'anh_nang': 'Ảnh đủ nhẹ', 'tieu_de': 'Trang nào cũng có tiêu đề', 'mo_ta': 'Trang nào cũng có mô tả',
       'anh_mo_ta': 'Ảnh có mô tả', 'cau_truc': 'Có dữ liệu có cấu trúc', 'so_do': 'Có sơ đồ trang', 'chan_bot': 'Bot AI đọc được website', 'chung_chi': 'Chứng chỉ bảo mật còn hạn'}
_khoa, _tt = threading.Lock(), dict(dang=False, xong=0, tong=0, loi='')


class _Trang(HTMLParser):
    """Nhặt các thẻ cần đếm trong một trang."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.h1 = self.anh_thieu = self.ld = 0
        self.tieu_de, self.mo_ta, self.anh, self._trong = '', '', [], False

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        if tag == 'h1':
            self.h1 += 1
        elif tag == 'title' and not self.tieu_de:
            self._trong = True
        elif tag == 'meta' and a.get('name', '').lower() == 'description':
            self.mo_ta = self.mo_ta or a.get('content', '').strip()
        elif tag == 'script' and 'ld+json' in a.get('type', '').lower():
            self.ld += 1
        elif tag == 'img':
            self.anh_thieu += 'alt' not in a  # alt trống là ảnh trang trí, không tính lỗi
            if src := next((a[k] for k in ('data-src', 'src') if a.get(k) and not a[k].startswith('data:')), ''):
                self.anh.append(src)

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if tag in ('title', 'head'):
            self._trong = False

    def handle_data(self, s):
        if self._trong and len(self.tieu_de) < 300:
            self.tieu_de += s


def _chu(b):
    return b.decode('utf-8', 'replace')


def _nha(url, goc):
    """Địa chỉ này thuộc đúng website đang đo (có hoặc không có www)."""
    u = W.hop_le(url)
    bo = lambda t: t.lower().removeprefix('www.')  # noqa: E731
    return bool(u) and bo(u.hostname) == bo(goc[8:])


def ngay_con(het):
    """Số ngày còn lại của chứng chỉ, None khi không đọc được."""
    try:
        return int((ssl.cert_time_to_seconds(het) - time.time()) // 86400)
    except (ValueError, TypeError):
        return None


def chan_bot(chu):
    """Tên các bot AI không được đọc trang chủ theo robots.txt."""
    r = RobotFileParser()
    r.parse(chu.splitlines()[:2000])
    return [b for b in BOT if not r.can_fetch(b, '/')]


def soi(chu):
    """Một trang HTML -> (tiêu đề, [mã lỗi], số ảnh thiếu mô tả, [địa chỉ ảnh])."""
    p = _Trang()
    p.feed(chu)
    tieu = ' '.join(p.tieu_de.split())[:200]
    loi = [m for m, co in (('h1_thieu', not p.h1), ('h1_nhieu', p.h1 > 1), ('tieu_de', not tieu), ('mo_ta', not p.mo_ta), ('anh_mo_ta', p.anh_thieu), ('cau_truc', not p.ld)) if co]
    return tieu, loi, p.anh_thieu, p.anh


class _Luot:
    """Một lượt đo. Gọi mạng nối tiếp, tổng thời gian có hạn."""
    def __init__(self, goc):
        self.goc, self.het, self.cc = goc, time.monotonic() + HAN_LUOT, None

    def tai(self, url, **k):
        """Kết quả tải, hoặc None khi không tải được. Nghỉ trước mỗi lượt gọi."""
        if time.monotonic() > self.het:
            return None
        time.sleep(NGHI)
        try:
            r = W.tai(url, **k)
        except W.Hong:
            return None
        if r['cc'] and _nha(r['url'], self.goc):
            self.cc = ngay_con(r['cc'])
        return r

    def so_do(self):
        """(có sơ đồ trang không, [trang])."""
        for t in ('/sitemap_index.xml', '/sitemap.xml', '/wp-sitemap.xml'):
            r = self.tai(self.goc + t)
            loc = self._loc(r)
            if not loc:
                continue
            con = [u for u in loc if urlsplit(u).path.endswith('.xml')]
            trang = [u for u in loc if u not in con]
            moi = []
            for c in sorted(con, key=lambda u: 'page' not in u)[:4]:
                moi.append([u for u in self._loc(self.tai(c)) if not urlsplit(u).path.endswith('.xml')])
            while any(moi) and len(trang) < SO_TRANG * 2:  # mỗi loại trang lấy một ít
                trang += [m.pop(0) for m in moi if m]
            return True, trang
        return False, []

    def _loc(self, r):
        if not r or r['ma'] != 200:
            return []
        ds = [html.unescape(u.strip()) for u in re.findall(r'<loc>\s*(?:<!\[CDATA\[)?([^<\]]{8,2000})', _chu(r['than']))[:5000]]
        return [u for u in ds if _nha(u, self.goc)]

    def trang(self, url, anh):
        duong = (urlsplit(url).path or '/')[:300]
        r = self.tai(url)
        if not r or r['ma'] != 200 or not _nha(r['url'], self.goc):
            return dict(duong=duong, ms=r['ms'] if r else None, kb=None, tieu_de='', loi=['khong_mo'], anh=0)
        tieu, loi, thieu, ds = soi(_chu(r['than']))
        for a in ds:
            a = urljoin(r['url'], a)
            if W.hop_le(a) and len(anh) < SO_ANH:
                anh.setdefault(a, duong)
        kb = round(len(r['than']) / 1024)
        return dict(duong=duong, ms=r['ms'], kb=kb, tieu_de=tieu, loi=[m for m, co in (('cham', r['ms'] > CHAM), ('nang', kb > NANG)) if co] + loi, anh=thieu)

    def anh_nang(self, anh):
        """{đường trang: số ảnh nặng}. Chỉ đọc đầu thư, không tải ảnh về."""
        ra = {}
        for a, duong in anh.items():
            r = self.tai(a, bo_than=True)
            if r and r['ma'] == 200 and str(r['dau'].get('Content-Length') or '').isdecimal() and int(r['dau']['Content-Length']) > ANH_NANG * 1024:
                ra[duong] = ra.get(duong, 0) + 1
        return ra


def do(goc, buoc=lambda xong, tong: None):
    """Đo cả website. -> {luc, diem, trang, viec}"""
    l, anh = _Luot(goc), {}
    dau = l.trang(goc + '/', anh)
    song = 'khong_mo' not in dau['loi']
    chung, ds = {}, [goc + '/']
    if song:
        co, them = l.so_do()
        chung['so_do'] = 0 if co else 1
        r = l.tai(goc + '/robots.txt', tran=200_000)
        if r and r['ma'] in (200, 404):
            chung['chan_bot'] = len(chan_bot(_chu(r['than']))) if r['ma'] == 200 else 0
        for u in them:
            if u.rstrip('/') not in {d.rstrip('/') for d in ds} and len(ds) < SO_TRANG:
                ds.append(u)
    trang = [dau]
    buoc(1, len(ds))
    for u in ds[1:]:
        if time.monotonic() > l.het:
            break
        trang.append(l.trang(u, anh))
        buoc(len(trang), len(ds))
    nang = l.anh_nang(anh) if song else {}
    for t in trang:
        t['loi'] += ['anh_nang'] if nang.get(t['duong']) else []
    if l.cc is not None:
        chung['chung_chi'] = int(l.cc < HAN_CC)
    return _gop(trang, chung, nang, bool(anh))


def _gop(trang, chung, nang, co_anh):
    doc = [t for t in trang if 'khong_mo' not in t['loi']]
    phep, so = {k: [0, 0] for k in ('toc_do', 'seo', 'ai', 'truy_cap')}, {}
    for m, (nhom, *_r) in LOI.items():
        if m in chung:
            hong, tong, so[m] = int(chung[m] > 0), 1, chung[m]
        elif m in ('so_do', 'chan_bot', 'chung_chi'):
            continue
        else:
            xet = trang if m == 'khong_mo' else doc
            hong, tong = sum(m in t['loi'] for t in xet), len(xet) if m != 'h1_nhieu' else 0  # H1 thiếu và thừa là cùng một phép
            so[m] = {'anh_mo_ta': sum(t['anh'] for t in doc), 'anh_nang': sum(nang.values())}.get(m, hong)
            if m == 'anh_nang' and not co_anh:
                tong = 0
        phep[nhom][0] += hong
        phep[nhom][1] += tong
    diem = {k: None if not t else max(0, round(100 * (t - h) / t)) for k, (h, t) in phep.items()}
    if not doc:
        diem |= dict(toc_do=None, seo=None, ai=None)
    if 'khong_mo' in trang[0]['loi']:
        diem['truy_cap'] = 0
    viec = [dict(ma=m, muc=LOI[m][1], ten=LOI[m][2], cach=LOI[m][3], so=n, nguoi=LOI[m][4]) for m, n in so.items() if n]
    viec.sort(key=lambda v: (v['muc'] != 'do', -v['so']))
    viec += [dict(ma=m, muc='xanh', ten=DAT[m], cach='', so=0, nguoi=LOI[m][4]) for m, n in so.items() if not n and m in DAT and (doc or m == 'chung_chi') and (m != 'anh_nang' or co_anh)]
    for t in trang:
        t.pop('anh')
        t['loi'] = [dict(ma=m, ten=LOI[m][2], cach=LOI[m][3]) for m in t['loi']]
    return dict(luc=bay_gio(), diem=diem, trang=trang, viec=viec)


# ---------- Chạy nền, đọc lại ----------
def bat_dau(x, goc):
    """Bắt đầu một lượt đo. Đang có lượt chạy thì báo, không mở thêm."""
    with _khoa:
        if _tt['dang']:
            raise Loi('Đang đo rồi, chờ xong lượt này', 409)
        _tt.update(dang=True, xong=0, tong=0, loi='')
    try:
        nhat_ky(x.db, x.user['id'], 'Đo sức khỏe website')
        threading.Thread(target=_nen, args=(goc, x.user['id']), daemon=True, name='web-do').start()
    except BaseException:
        _tt['dang'] = False
        raise


def _nen(goc, uid):
    try:
        kq = do(goc, lambda a, b: _tt.update(xong=a, tong=b))
        with core.LOCK:
            db = core.db()
            try:
                core.chen(db, 'dv_web_do', dict(trang=goc, luc=kq['luc'], diem=json.dumps(kq['diem']), kq=json.dumps(kq, ensure_ascii=False), boi=uid))
                db.execute('DELETE FROM dv_web_do WHERE id NOT IN(SELECT id FROM dv_web_do ORDER BY id DESC LIMIT ?)', (GIU,))
                db.commit()
            except BaseException:
                db.rollback()
                raise
    except Exception:  # noqa: BLE001 - luồng nền không được chết lặng
        logging.exception('Đo sức khỏe website')
        _tt['loi'] = 'Lượt đo vừa rồi chưa xong. Bấm đo lại'
    finally:
        _tt['dang'] = False


def moi_nhat(db):
    r = db.execute('SELECT kq FROM dv_web_do ORDER BY id DESC LIMIT 1').fetchone()
    return json.loads(r[0]) if r else None


def xem(db):
    that = not isinstance(db, core.KetNoi) or db is core._db  # kho mẫu không thấy lượt đo đang chạy ở kho thật
    t = dict(_tt) if that else dict(dang=False, xong=0, tong=0, loi='')
    return t | dict(moi=moi_nhat(db), cu=[dict(luc=r['luc'], diem=json.loads(r['diem'])) for r in rows(db.execute('SELECT luc,diem FROM dv_web_do ORDER BY id DESC LIMIT ? OFFSET 1', (GIU,)))])
