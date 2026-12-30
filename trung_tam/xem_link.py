"""Thẻ xem trước của link trong Chat nội bộ: tìm link trong tin, lấy tiêu đề, mô tả, ảnh, nhớ lại để lần sau khỏi tải. Phần gắn vào tin, chạy nền, giới hạn ở trao_doi_link.py.
Link của chính CRM thì lấy tại chỗ: bài hướng dẫn có tên, mô tả, ảnh; màn cần đăng nhập chỉ có tên màn và mô tả chung như man_hinh.py, không tên dự án, không số liệu.
Link ngoài: máy chủ tải qua tai_ngoai (không vào được mạng nội bộ, không mang cookie), ảnh cũng tải về máy mình nên trình duyệt nhân viên không gọi ra ngoài."""
import hashlib
import os
import re
from urllib.parse import urljoin, urlsplit

from . import anh as kho
from . import chan_don, doc_html, huong_dan, huong_dan_quyen, man_hinh, nen, tai_ngoai, tep
from .nen import Loi, bay_gio, lui_ngay, one

TRANG_NANG, ANH_NANG = 1_000_000, 1_000_000  # byte: phần đầu trang được đọc; ảnh nặng hơn thì thẻ không hình
GIU, GIU_HONG, GIU_MAT = 7, 1, 1 / 144       # ngày giữ kết quả: lấy được; không lấy được; mất mạng (10 phút)
THU_MUC = os.path.join(os.path.dirname(nen.DB_PATH), 'link-anh')  # ngoài kho ảnh chính nên không vào bản sao lưu
SCHEMA = """
CREATE TABLE IF NOT EXISTS tc_link(
  khoa TEXT PRIMARY KEY, url TEXT NOT NULL, tieu TEXT NOT NULL DEFAULT '', mo TEXT NOT NULL DEFAULT '', may TEXT NOT NULL DEFAULT '', anh TEXT NOT NULL DEFAULT '', rong INTEGER NOT NULL DEFAULT 0, cao INTEGER NOT NULL DEFAULT 0, het TEXT NOT NULL) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS tc_link_anh ON tc_link(anh) WHERE anh<>'';
CREATE TABLE IF NOT EXISTS tc_tin_link(tin_id INTEGER PRIMARY KEY, khoa TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS tc_tin_link_khoa ON tc_tin_link(khoa);
"""  # tieu trống: link không lấy được. anh: mã ảnh trong THU_MUC, hoặc đường dẫn /tt/img/, /huong-dan/ của CRM. het: sau giờ này có người gửi lại link thì tải lại
_LINK = re.compile(r'''https?://[^\s<>"]*[^\s<>"'.,;:!?)\]}]''')  # cùng cách nhận link với trao-doi-ve.js
_HTML = r'(text/html|application/xhtml\+xml)\b'
_kho = kho._m.Kho(Loi)


def tim(nd):
    """Link đầu tiên trong tin, '' nếu không có."""
    m = _LINK.search(nd or '')
    return m[0] if m and len(m[0]) <= 2000 else ''


def cua_crm(url, host):
    """Link trỏ về chính CRM này: cùng tên máy với trang người gửi đang mở."""
    try:
        return bool(host) and urlsplit(url).netloc.lower().removesuffix(':443') == host.lower().removesuffix(':443')
    except ValueError:
        return False


def khoa(url, minh):
    return hashlib.sha256((('crm ' + url) if minh else url.partition('#')[0]).encode('utf-8', 'replace')).hexdigest()[:32]


def tai_duoc(url):
    return bool(tai_ngoai.hop_le(url))


# ---------- Lấy nội dung thẻ ----------
def tai_cho(url):
    """Thẻ của một link trong CRM, không gọi ra mạng."""
    u = urlsplit(url)
    may = u.hostname or ''
    if u.path == '/huong-dan' or u.path.startswith('/huong-dan/'):
        t = _bai(u.path[11:])
        if t:
            return t | {'may': may}
    man = u.fragment.partition('?')[0]
    if man not in man_hinh.MAN:
        m = re.fullmatch(r'/[a-z][a-z0-9-]{1,30}/([a-z][a-z0-9-]{1,30})/?', u.path)
        man = m[1] if m and m[1] in man_hinh.MAN else ''
    ten, mo = man_hinh.MAN[man][:2] if man else (man_hinh.TEN, 'Mở trong CRM, cần đăng nhập')
    return {'tieu': tep.nhan.doi(ten), 'mo': tep.nhan.doi(mo), 'may': may, 'anh': (man and tep.anh_xem('xem-' + man)) or tep.anh_xem('xem-chung'), 'rong': 1200, 'cao': 630}


def _bai(ten):
    if ten.startswith('man/'):
        ten = huong_dan.bai_cua(ten[4:]).partition('#')[0]
    f = huong_dan.lay(ten or 'index.html') if (ten or 'x.html').endswith('.html') else None
    if not f:
        return None
    chu = f[0].data.decode('utf-8', 'replace')
    t = _the(chu)
    hinh = next((i['src'] for i in doc_html.the(chu, 'img') if re.fullmatch(r'[a-z0-9-]+\.jpg', i.get('src', ''))), '')
    h = huong_dan.lay(hinh) if hinh else None
    co = chan_don.kich_thuoc(h[0].data) if h else None
    return t | ({'anh': '/huong-dan/' + hinh, 'rong': co[0], 'cao': co[1]} if co else {'anh': '', 'rong': 0, 'cao': 0}) if t['tieu'] else None


def _the(chu):
    """Tiêu đề, mô tả, ảnh một trang tự khai cho máy xem trước link."""
    m = {}
    for t in doc_html.the(chu, 'meta'):
        k = (t.get('property') or t.get('name') or '').lower()
        if k and t.get('content', '').strip():
            m.setdefault(k, t['content'])
    lay = lambda *ks: next((m[k] for k in ks if k in m), '')  # noqa: E731
    return {'tieu': doc_html.sach(lay('og:title', 'twitter:title') or doc_html.tieu_de(chu), 150), 'mo': doc_html.sach(lay('og:description', 'twitter:description', 'description'), 240),
            'hinh': lay('og:image:secure_url', 'og:image', 'og:image:url', 'twitter:image', 'twitter:image:src').strip()}


def tai(url):
    """Thẻ của một link ngoài. Ném tai_ngoai.Hong khi không mở được trang; ảnh hỏng thì thẻ vẫn có, chỉ không hình."""
    d, cuoi, kieu = tai_ngoai.lay(url, None, TRANG_NANG, loai=_HTML, cat=True)
    t = _the(doc_html.giai_ma(d, kieu))
    hinh = t.pop('hinh')
    t |= {'may': urlsplit(cuoi).hostname.removeprefix('www.'), 'anh': '', 'rong': 0, 'cao': 0}
    if t['tieu'] and hinh:
        try:
            a = tai_ngoai.lay(re.sub(r'^http:', 'https:', urljoin(cuoi, hinh)), None, ANH_NANG, loai='image/')[0]
            if kho._m.loai(a) and chan_don.anh_an_toan(a):
                co = chan_don.kich_thuoc(a)
                ma = _kho.ghi_anh(THU_MUC, a, '', 'link', 3000, ANH_NANG)
                os.utime(os.path.join(THU_MUC, ma))
                t |= {'anh': ma, 'rong': co[0], 'cao': co[1]}
        except (tai_ngoai.Hong, Loi, OSError, ValueError):
            pass
    return t


# ---------- Nhớ kết quả ----------
def con_han(k):
    """Đã có kết quả còn hạn: trả dòng đó (kể cả kết quả hỏng), không thì None."""
    return one(nen.db().execute('SELECT * FROM tc_link WHERE khoa=? AND het>?', (k, bay_gio())))


def nho(k, url, t, giu=GIU):
    """t=None: không lấy được. Thẻ cũ đang có thì giữ lại, chỉ lùi hạn."""
    d, het = nen.db(), lui_ngay(-giu)
    if t and t['tieu']:
        d.execute('INSERT OR REPLACE INTO tc_link(khoa,url,tieu,mo,may,anh,rong,cao,het) VALUES(?,?,?,?,?,?,?,?,?)', (k, url, t['tieu'], t['mo'], t['may'], t['anh'], t['rong'], t['cao'], het))
        return True
    d.execute('INSERT INTO tc_link(khoa,url,het) VALUES(?,?,?) ON CONFLICT(khoa) DO UPDATE SET het=excluded.het', (k, url, het))
    return False


def _an_bai(url, the, uid):
    """Thẻ của bài hướng dẫn mà người xem không được đọc: đổi thành thẻ chung, không lộ tên bài, mô tả, ảnh."""
    if not the.get('anh', '').startswith('/huong-dan/') and '/huong-dan/' not in url:
        return the
    p = urlsplit(url).path
    if not p.startswith('/huong-dan/') or huong_dan_quyen.duoc(huong_dan.ma_bai(p[11:]), huong_dan_quyen.nguoi(uid)):
        return the
    return {'tieu': tep.nhan.doi(man_hinh.TEN), 'mo': 'Mở trong CRM, cần đăng nhập', 'may': the['may'], 'anh': tep.anh_xem('xem-chung'), 'rong': 1200, 'cao': 630}


def cua_tin(ds, uid):
    """{mã tin: thẻ} cho các dòng tc_tin có link. Nơi gọi đã xét người xem (uid) được đọc tin."""
    ids = [r['id'] for r in ds if 'http' in r['nd']]
    if not ids:
        return {}
    kq = {}
    for r in nen.db().execute(f"SELECT g.tin_id,l.tieu,l.mo,l.may,l.anh,l.rong,l.cao FROM tc_tin_link g JOIN tc_link l ON l.khoa=g.khoa AND l.tieu<>'' WHERE g.tin_id IN({','.join('?' * len(ids))})", ids):
        kq[r[0]] = {'tieu': r[1], 'mo': r[2], 'may': r[3]} | ({'anh': r[4] if r[4].startswith('/') else '/tt/api/tc/link-anh?ma=' + r[4], 'rong': r[5], 'cao': r[6]} if r[4] else {})
    return {r['id']: _an_bai(tim(r['nd']), kq[r['id']], uid) | {'url': tim(r['nd'])} for r in ds if r['id'] in kq}
