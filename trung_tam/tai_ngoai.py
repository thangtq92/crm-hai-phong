"""Tải một địa chỉ ngoài internet cho an toàn. MỌI lượt máy chủ tải địa chỉ do người dùng nhập đều phải đi qua đây (tin_nguon, tin_bao, xem_link).
Chỉ https cổng 443, không kèm tên đăng nhập. Tên máy được phân giải một lần, có một địa chỉ không công cộng lẫn vào là từ chối hết, rồi nối thẳng vào chính địa chỉ vừa kiểm
nên đổi tên miền giữa chừng cũng không lọt vào mạng nội bộ; chứng chỉ vẫn kiểm theo tên. Mỗi lần chuyển hướng kiểm lại từ đầu. Có hạn thời gian, trần dung lượng cả sau giải nén, loại nội dung.
Không gửi cookie, khóa, tên người; không dùng proxy của máy."""
import http.client
import ipaddress
import os
import re
import socket
import ssl
import threading
import time
import zlib
from urllib.parse import urljoin, urlsplit

HAN, CHO, CHUYEN = 10, 5, 3  # giây cho cả lượt tải; giây chờ mỗi lần nhận; số lần chuyển hướng
KIEM = os.environ.get('HP_NS_KIEM') == '1' and os.environ.get('HP_TIN_GIA') or ''  # bài kiểm: cổng của máy giả trên máy này
IPV6_THAT = ipaddress.ip_network('2000::/3')  # ngoài dải này là địa chỉ riêng, IPv4 bọc trong IPv6 (::ffff:, ::, 64:ff9b::), link-local, multicast


class Hong(Exception):
    """Không tải được. Câu ngắn để hiện cho người dùng."""


class MatNoi(Hong):
    """Không nối được hoặc quá chậm: lát sau thử lại có thể được. Mã 404 thì không phải."""


class QuaNang(Hong):
    pass


def hop_le(url, may=None):
    """Địa chỉ https cổng 443 không kèm tên đăng nhập. may: chỉ các máy này hoặc máy con của chúng; None: máy nào cũng được, miễn là một tên miền chứ không phải dãy số."""
    try:
        u = urlsplit(url if isinstance(url, str) and len(url) <= 2000 else '')
        ten, cong = (u.hostname or '').lower(), u.port
    except ValueError:
        return None
    dung = u.scheme == 'https' and cong in (None, 443) and '@' not in u.netloc and len(ten) <= 253 and re.fullmatch(r'([a-z0-9_-]+\.)+[a-z][a-z0-9-]+', ten) and (may is None or any(ten == m or ten.endswith('.' + m) for m in may))
    return u if dung else None


def cong_khai(dc):
    """Địa chỉ IP này có ở ngoài internet không. IPv6 kiểu bắc cầu (6to4, Teredo) mang theo một địa chỉ IPv4 nên cũng từ chối."""
    try:
        a = ipaddress.ip_address(dc)
    except ValueError:
        return False
    if a.version == 6 and (a not in IPV6_THAT or a.sixtofour or a.teredo or a.scope_id):
        return False
    return a.is_global and not (a.is_multicast or a.is_reserved or a.is_loopback or a.is_link_local or a.is_unspecified)


def dia_chi(ten):
    """Địa chỉ công cộng của máy này, ưu tiên IPv4. Có một địa chỉ nội bộ lẫn vào là từ chối hết."""
    try:
        ds = [i[4][0] for i in socket.getaddrinfo(ten, 443, socket.AF_UNSPEC, socket.SOCK_STREAM)]
    except (OSError, UnicodeError):
        raise MatNoi('Không tìm thấy máy chủ của trang này. Xem lại tên miền, hoặc đang mất mạng') from None
    if not ds or not all(cong_khai(d) for d in ds):
        raise Hong('Địa chỉ trỏ vào mạng nội bộ nên không nối')
    return min(ds, key=lambda d: ':' in d)


def _mo(ten):
    """Ổ nối tới đúng địa chỉ vừa kiểm. Chưa bắt tay TLS, để bước đó cũng nằm trong hạn giờ."""
    if KIEM:
        return socket.create_connection(('127.0.0.1', int(KIEM)), CHO)
    s = socket.create_connection((dia_chi(ten), 443), CHO)
    try:
        return ssl.create_default_context().wrap_socket(s, server_hostname=ten, do_handshake_on_connect=False)
    except BaseException:
        s.close()
        raise


def _duong(u):
    """Phần đường dẫn gửi đi: chữ có dấu, khoảng trắng đổi sang dạng %XX, ký tự điều khiển cũng vậy nên không chèn được dòng tiêu đề."""
    s = (u.path or '/') + (f'?{u.query}' if u.query else '')
    return ''.join(c if '!' <= c <= '~' else ''.join(f'%{b:02X}' for b in c.encode('utf-8', 'replace')) for c in s)


def _doc(r, tran, het, cat=False):
    """Đọc có trần. Trang nén thì giải nén từng phần, không để gói nhỏ bung thành khổng lồ. cat: đủ trần thì thôi, lấy phần đầu."""
    nen = (r.getheader('Content-Encoding') or '').strip().lower()
    if nen not in ('', 'gzip', 'identity'):
        raise Hong('Trang trả về kiểu nén lạ')
    gz, kq, n = zlib.decompressobj(31) if nen == 'gzip' else None, [], 0
    while True:
        k = r.read1(65536)
        if time.monotonic() >= het:  # xét sau khi đọc: hết hạn thì ổ nối bị cắt, nhìn giống như bên kia đã gửi xong
            raise MatNoi('Trang trả lời quá chậm')
        if not k:
            break
        if gz:
            k = gz.decompress(k, tran + 1)
        n += len(k)
        kq.append(k)
        if n > tran or gz and gz.unconsumed_tail:
            if cat:
                return b''.join(kq)[:tran]
            raise QuaNang('Dữ liệu quá nặng')
    if not gz and r.length:  # đường truyền đứt giữa chừng
        raise Hong('Đường truyền đứt giữa chừng')
    return b''.join(kq)


def lay(url, may=None, tran=1_000_000, han=HAN, loai='', cat=False):
    """(dữ liệu, địa chỉ cuối cùng, Content-Type). loai: mẫu chữ mà loại nội dung phải khớp, trống là không xét. may, cat: xem hop_le, _doc."""
    het = time.monotonic() + han
    for _ in range(CHUYEN + 1):
        u = hop_le(url, may)
        if not u:
            raise Hong('Địa chỉ không thuộc trang đã khai' if may else 'Chỉ mở được link https bình thường')
        ten, c, ngat = u.hostname.lower(), http.client.HTTPConnection(u.hostname, 443, timeout=CHO), None
        try:
            c.sock = s = _mo(ten)
            ngat = threading.Timer(max(.1, het - time.monotonic()), _cat, (s,))  # máy bên kia nhỏ giọt từng byte cũng không giữ được quá hạn
            ngat.daemon = True
            ngat.start()
            if isinstance(s, ssl.SSLSocket):
                s.do_handshake()
            c.request('GET', _duong(u), headers={'Host': ten, 'User-Agent': 'Mozilla/5.0 (compatible; RSS reader)', 'Accept-Encoding': 'gzip', 'Accept-Language': 'vi,en;q=0.7', 'Connection': 'close'})
            r = c.getresponse()
            if r.status in (301, 302, 303, 307, 308):
                url = urljoin(url, r.getheader('Location') or '')
                continue
            if r.status != 200:
                raise Hong(f'Trang không cho lấy ở địa chỉ này (mã {r.status})')
            kieu = r.getheader('Content-Type') or ''
            if loai and not re.match(loai, kieu.strip().lower()):
                raise Hong('Địa chỉ này trả về loại tệp khác')
            return _doc(r, tran, het, cat), url, kieu
        except Hong:
            raise
        except ssl.SSLCertVerificationError:
            raise Hong('Chứng chỉ bảo mật của trang không đúng tên miền hoặc đã hết hạn') from None
        except (OSError, http.client.HTTPException, zlib.error, ValueError, AttributeError):  # AttributeError: ổ nối bị cắt đúng lúc đang đọc
            raise MatNoi('Không nối được tới trang') from None
        finally:
            if ngat:
                ngat.cancel()
            c.close()
    raise Hong('Trang chuyển hướng quá nhiều lần')


def _cat(s):
    try:
        s.shutdown(socket.SHUT_RDWR)
    except (OSError, ValueError):
        pass
