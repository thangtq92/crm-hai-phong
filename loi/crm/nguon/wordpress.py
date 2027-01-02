"""Nói chuyện với website WordPress của dự án: nối an toàn, gọi REST API có khóa, tải trang thường không khóa. Luật đăng bài ở dv_web.py, phần đo ở dv_web_do.py.

Địa chỉ web, tên đăng nhập, mật khẩu ứng dụng nằm chung một ô trong bi-mat.json nên đổi địa chỉ là phải nhập lại khóa. Không trả khóa ra màn, không ghi khóa hay địa chỉ vào nhật ký.
Chỉ https cổng 443. Tên máy phân giải một lần, có một địa chỉ không công cộng lẫn vào là từ chối hết, rồi nối thẳng vào chính địa chỉ vừa kiểm. Có khóa thì không bao giờ theo chuyển hướng.
Lệnh ghi phân biệt chắc chắn chưa làm (Loi) với không biết đã làm chưa (ChuaRo). Cùng cách nối với trung_tam/tai_ngoai.py, hai tiến trình không nạp mã của nhau: sửa luật chọn địa chỉ thì sửa cả hai."""
import base64
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import threading
import time
import zlib
from urllib.parse import urlencode, urljoin, urlsplit

from ..core import Loi
from . import lay_khoa, luu_khoa, nhip_api

O = 'wordpress'
NOI, CHO, TRAN = 5, 12, 3_000_000  # giây chờ nối; giây cho cả một lượt gọi; byte tối đa của một câu trả lời
CHUYEN = 3  # số lần chuyển hướng, chỉ khi tải trang không kèm khóa
KIEM = os.environ.get('HP_NS_KIEM') == '1' and os.environ.get('WP_GIA') or ''  # bài kiểm: cổng của website giả trên máy này
IPV6_THAT = ipaddress.ip_network('2000::/3')
TEN_MAY = re.compile(r'([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}', re.A)
TAI_KHOAN = re.compile(r'[^\s:\x00-\x1f\x7f][^:\x00-\x1f\x7f]{0,59}')
KHOA = re.compile(r'[A-Za-z0-9]{24}', re.A)
API = '/wp-json/'


class ChuaRo(Exception):
    """Lệnh ghi đã đi nhưng không biết website đã làm chưa. Lời kèm theo không chép chữ của website."""


class Hong(Exception):
    """Không tải được trang. Câu ngắn để hiện cho người dùng. da_gui: lệnh đã rời máy này."""
    da_gui = False


# ---------- Địa chỉ ----------
def hop_le(url):
    """Phần đã tách của một địa chỉ https cổng 443, tên miền công cộng, không kèm tên đăng nhập; None nếu không phải."""
    try:
        u = urlsplit(url if isinstance(url, str) and len(url) <= 2000 else '')
        ten, cong = (u.hostname or '').lower(), u.port
    except ValueError:
        return None
    return u if u.scheme == 'https' and cong in (None, 443) and '@' not in u.netloc and len(ten) <= 253 and TEN_MAY.fullmatch(ten) else None


def noi_dai(goc, a):
    """Địa chỉ a viết trong trang goc thành địa chỉ đầy đủ, '' khi viết hỏng (ví dụ https://[abc/)."""
    try:
        return urljoin(goc, a)
    except ValueError:
        return ''


def doc_dia_chi(v):
    """'https://ten-mien' hoặc Loi."""
    s = v.strip() if isinstance(v, str) else ''
    u = hop_le(s if '://' in s else 'https://' + s)
    if not u:
        raise Loi('Địa chỉ website chưa đúng. Chỉ nhận dạng https://ten-mien, không phải địa chỉ số hay máy nội bộ')
    if u.path not in ('', '/') or u.query or u.fragment:
        raise Loi('Chỉ ghi tên miền của website, bỏ phần phía sau')
    return 'https://' + u.hostname.lower()


def cong_khai(dc):
    """Địa chỉ IP này có ở ngoài internet không. IPv6 kiểu bắc cầu mang theo một địa chỉ IPv4 nên cũng từ chối."""
    try:
        a = ipaddress.ip_address(dc)
    except ValueError:
        return False
    if a.version == 6 and (a not in IPV6_THAT or a.sixtofour or a.teredo or a.scope_id):
        return False
    return a.is_global and not (a.is_multicast or a.is_reserved or a.is_loopback or a.is_link_local or a.is_unspecified)


def dia_chi_may(ten):
    """Địa chỉ công cộng của máy này, ưu tiên IPv4."""
    try:
        ds = [i[4][0] for i in socket.getaddrinfo(ten, 443, socket.AF_UNSPEC, socket.SOCK_STREAM)]
    except (OSError, UnicodeError):
        raise Hong('Không tìm thấy website này. Xem lại tên miền') from None
    if not ds or not all(cong_khai(d) for d in ds):
        raise Hong('Tên miền trỏ vào mạng nội bộ nên không nối')
    return min(ds, key=lambda d: ':' in d)


# ---------- Khóa ----------
def doc():
    """{dia_chi, tai_khoan, khoa}, hoặc {} khi chưa nối. Kiểm lại dạng mỗi lần đọc: tệp bị sửa tay cũng không gửi khóa đi nơi lạ."""
    try:
        d = json.loads(lay_khoa(O) or '{}')
        return d if doc_dia_chi(d['dia_chi']) == d['dia_chi'] and TAI_KHOAN.fullmatch(d['tai_khoan']) and KHOA.fullmatch(d['khoa']) else {}
    except (ValueError, KeyError, TypeError, Loi):
        return {}


def doc_moi(b):
    """Ba ô người dùng gửi lên, đã kiểm dạng."""
    tk, k = (b.get(c).strip() if isinstance(b.get(c), str) else '' for c in ('tai_khoan', 'khoa'))
    k = re.sub(r'\s', '', k)
    if not TAI_KHOAN.fullmatch(tk):
        raise Loi('Nhập tên đăng nhập của tài khoản WordPress')
    if not KHOA.fullmatch(k):
        raise Loi('Đây không phải Mật khẩu ứng dụng. Vào WordPress, Người dùng, Hồ sơ, mục Mật khẩu ứng dụng để tạo, rồi chép đủ 24 ký tự. Đừng dùng mật khẩu đăng nhập')
    return dict(dia_chi=doc_dia_chi(b.get('dia_chi')), tai_khoan=tk, khoa=k)


def luu(d):
    luu_khoa(O, json.dumps(d) if d else '')


# ---------- Một lượt gọi ----------
def _mo(ten):
    if KIEM:
        return socket.create_connection(('127.0.0.1', int(KIEM)), NOI)
    s = socket.create_connection((dia_chi_may(ten), 443), NOI)
    try:
        return ssl.create_default_context().wrap_socket(s, server_hostname=ten, do_handshake_on_connect=False)
    except BaseException:
        s.close()
        raise


def _cat(s):
    try:
        s.shutdown(socket.SHUT_RDWR)
    except (OSError, ValueError):
        pass


def _duong(u):
    """Đường dẫn gửi đi: chữ có dấu, khoảng trắng, ký tự điều khiển đổi sang %XX nên không chèn được dòng tiêu đề."""
    s = (u.path or '/') + (f'?{u.query}' if u.query else '')
    return ''.join(c if '!' <= c <= '~' else ''.join(f'%{b:02X}' for b in c.encode('utf-8', 'replace')) for c in s)


def _doc(r, tran, het):
    """(dữ liệu, có bị cắt vì quá trần không). Giải nén từng phần để gói nhỏ không bung thành khổng lồ. Trần tính cho cả byte nhận về lẫn byte đã giải nén; gói nén đã kết thúc thì thôi đọc."""
    nen = (r.getheader('Content-Encoding') or '').strip().lower()
    if nen not in ('', 'gzip', 'identity'):
        raise Hong('Website trả về kiểu nén lạ')
    gz, kq, n = zlib.decompressobj(31) if nen == 'gzip' else None, [], 0
    tho = 0
    while True:
        k = r.read1(65536)
        if time.monotonic() >= het:  # xét sau khi đọc: hết hạn thì ổ nối bị cắt, nhìn giống như bên kia đã gửi xong
            raise Hong('Website trả lời quá chậm')
        if not k:
            break
        tho += len(k)
        if gz:
            k = gz.decompress(k, tran + 1 - n)
        n += len(k)
        kq.append(k)
        if gz and gz.eof and n <= tran:
            break
        if n > tran or tho > tran:
            return b''.join(kq)[:tran], True
    if not gz and r.length or gz and tho and not gz.eof:
        raise Hong('Đường truyền đứt giữa chừng')
    return b''.join(kq), False


def _goi(u, cach, than, dau, tran, han, bo_than=False):
    """Một lượt, không theo chuyển hướng. -> dict(ma, dau, than, cat, ms, cc). Hong có .da_gui: lệnh đã rời máy này. Lượt không kèm khóa (tai) đếm riêng: trang công khai bị chặn không nói gì về khóa."""
    ten, t0, het = u.hostname.lower(), time.monotonic(), time.monotonic() + han
    c, ngat, da_gui, loi = http.client.HTTPConnection(ten, 443, timeout=han), None, False, 0
    try:
        c.sock = s = _mo(ten)
        ngat = threading.Timer(max(.1, het - time.monotonic()), _cat, (s,))  # bên kia nhỏ giọt từng byte cũng không giữ được quá hạn
        ngat.daemon = True
        ngat.start()
        s.settimeout(han)
        cc = ''
        if isinstance(s, ssl.SSLSocket):
            s.do_handshake()
            cc = (s.getpeercert() or {}).get('notAfter', '')
        da_gui, t1 = True, time.monotonic()
        c.request(cach, _duong(u), than, {'Host': ten, 'User-Agent': 'Mozilla/5.0 (compatible; HP-CRM)', 'Accept-Encoding': 'gzip', 'Connection': 'close', **dau})
        r = c.getresponse()
        ms = round((time.monotonic() - t1) * 1000)
        nd, cat = (b'', False) if bo_than else _doc(r, tran, het)
        loi = None if r.status < 400 else r.status
        return dict(ma=r.status, dau=r.headers, than=nd, cat=cat, ms=ms, cc=cc)
    except Hong as e:
        e.da_gui = da_gui
        raise
    except ssl.SSLCertVerificationError:
        h = Hong('Chứng chỉ bảo mật của website không đúng tên miền hoặc đã hết hạn')
    except (OSError, http.client.HTTPException, zlib.error, ValueError, AttributeError):  # AttributeError: ổ nối bị cắt đúng lúc đang đọc
        h = Hong('Không nối được tới website' if not da_gui else 'Website không trả lời kịp hoặc mạng đứt giữa chừng')
    finally:
        if ngat:
            ngat.cancel()
        c.close()
        nhip_api.ghi('website' if 'Authorization' in dau else 'trang-web', (time.monotonic() - t0) * 1000, loi)
    h.da_gui = da_gui
    raise h


def tai(url, tran=TRAN, han=CHO, bo_than=False):
    """Tải một trang công khai, không kèm khóa. Theo tối đa ba lần chuyển hướng, mỗi lần kiểm lại từ đầu. Thêm url: địa chỉ cuối."""
    for _ in range(CHUYEN + 1):
        u = hop_le(url)
        if not u:
            raise Hong('Trang dẫn tới một địa chỉ không phải https bình thường')
        r = _goi(u, 'GET', None, {}, tran, han, bo_than)
        if r['ma'] not in (301, 302, 303, 307, 308):
            return r | dict(url=url)
        url = noi_dai(url, r['dau'].get('Location') or '')
    raise Hong('Trang chuyển hướng quá nhiều lần')


def _ma_loi(than):
    """Mã lỗi của WordPress trong câu trả lời, '' nếu không có."""
    try:
        return str(json.loads(than).get('code', ''))[:60]
    except (ValueError, AttributeError, RecursionError):
        return ''


def _cau(ma, code):
    """Câu dễ hiểu cho một mã lỗi. Không chép lời của website ra màn."""
    if ma == 401 or code in ('incorrect_password', 'invalid_username', 'invalid_email', 'application_passwords_disabled'):
        return 'Website không nhận tên đăng nhập hoặc mật khẩu ứng dụng. Tạo mật khẩu ứng dụng mới rồi nối lại'
    if ma == 403:
        return 'Tài khoản WordPress này không đủ quyền, hoặc tường lửa của website chặn CRM' if not code else 'Tài khoản WordPress này không đủ quyền làm việc đó. Cần quyền Biên tập viên'
    if 300 <= ma < 400:
        return 'Website chuyển sang địa chỉ khác nên CRM không gửi khóa theo. Nối lại bằng đúng địa chỉ cuối cùng, ví dụ có hoặc không có www'
    if ma == 404:
        return 'Không thấy mục này trên website' if code else 'Website chưa mở cổng API của WordPress, hoặc không phải WordPress'
    if ma == 413:
        return 'Tệp nặng hơn mức website cho phép. Dùng ảnh nhỏ hơn, hoặc nhờ người quản website nâng mức tải lên'
    if code == 'rest_invalid_param':
        return 'Website không nhận một ô trong bài. Xem lại chuyên mục và đường dẫn'
    return 'Website đang giới hạn số lần gọi. Chờ vài phút rồi làm lại' if ma == 429 else f'Website từ chối yêu cầu (mã {ma})'


class KhongCo(Loi):
    """Website nói rõ bài này không còn. Mã 404 kiểu khác có thể chỉ là tường lửa hay cổng API đang tắt."""


def api(d, cach, duong, q=None, than=None, han=CHO, dau_them=None):
    """Gọi REST API bằng khóa trong d. than là byte thì gửi nguyên, kiểu tệp khai ở dau_them. Trả (dữ liệu, đầu thư). POST: Loi là chắc chắn website chưa làm, ChuaRo là có thể đã làm. GET: mọi lỗi là Loi."""
    u = hop_le(d['dia_chi'] + API + duong + ('?' + urlencode(q) if q else ''))
    dau = {'Authorization': 'Basic ' + base64.b64encode(f"{d['tai_khoan']}:{d['khoa']}".encode()).decode(), 'Accept': 'application/json'}
    ghi = cach != 'GET'
    try:
        r = _goi(u, cach, (than if isinstance(than, bytes) else json.dumps(than).encode()) if ghi else None, dau | ({'Content-Type': 'application/json'} if ghi else {}) | (dau_them or {}), TRAN, han)
    except Hong as e:
        if ghi and e.da_gui:
            raise ChuaRo(str(e)) from None
        raise Loi(f'{e}. Chưa có gì thay đổi trên website' if ghi else str(e)) from None
    ma = r['ma']
    if ma >= 500 or ma == 408:
        if ghi:  # phần mở rộng hỏng sau khi bài đã được tạo cũng ra mã 500
            raise ChuaRo(f'Website báo sự cố (mã {ma})')
        raise Loi(f'Website đang gặp sự cố (mã {ma}). Vài phút nữa làm lại')
    if ma >= 300:
        code = _ma_loi(r['than'])
        raise (KhongCo if ma == 404 and code == 'rest_post_invalid_id' else Loi)(_cau(ma, code))
    try:
        if r['cat']:
            raise ValueError
        return json.loads(r['than']), r['dau']
    except (ValueError, RecursionError):
        if ghi:
            raise ChuaRo('Câu trả lời của website không đọc được') from None
        raise Loi('Câu trả lời của website không đọc được. Có thể một phần mở rộng đang in chữ lạ vào API') from None


def thu(d):
    """Hỏi website tài khoản này là ai. -> vai trò, ví dụ 'editor'. Không đăng được bài thì báo lỗi luôn."""
    kq, _ = api(d, 'GET', 'wp/v2/users/me', dict(context='edit'))
    if not isinstance(kq, dict) or not kq.get('id'):
        raise Loi('Website không cho biết tài khoản này là ai. Kiểm tra lại mật khẩu ứng dụng')
    quyen = kq.get('capabilities') if isinstance(kq.get('capabilities'), dict) else {}
    if not quyen.get('publish_posts'):
        raise Loi('Tài khoản WordPress này chưa đăng được bài. Đổi vai trò của nó sang Biên tập viên')
    vai = kq.get('roles') if isinstance(kq.get('roles'), list) else []
    return 'administrator' if 'administrator' in vai else next((v for v in vai if isinstance(v, str) and re.fullmatch(r'[a-z0-9_-]{1,40}', v)), '')
