"""Mẫu tải một địa chỉ do người dùng nhập mà không lọt vào mạng nội bộ (chống SSRF).
Chỉ https cổng 443. Phân giải tên một lần, mọi IP phải là công cộng, nối thẳng IP đã kiểm, chứng chỉ vẫn kiểm theo tên.
Mỗi lần chuyển hướng kiểm lại từ đầu. Có hạn giờ, trần dung lượng. Không gửi cookie, khóa.
Máy bắt buộc đi mạng qua proxy thì mẫu này không dùng được nguyên xi.
Chạy trực tiếp thì tự kiểm phần xét địa chỉ, không cần mạng: python3 mau_tai_ngoai.py"""
import http.client
import ipaddress
import re
import socket
import ssl
import time
from urllib.parse import quote, urljoin, urlsplit

HAN, CHO, CHUYEN, TRAN = 10, 5, 3, 2_000_000
IPV6_THAT = ipaddress.ip_network('2000::/3')


class Hong(Exception):
    """Câu ngắn để hiện cho người dùng."""


def hop_le(url):
    try:
        u = urlsplit(url if isinstance(url, str) and len(url) <= 2000 else '')
        ten, cong = (u.hostname or '').lower(), u.port
    except ValueError:
        return None
    dung = u.scheme == 'https' and cong in (None, 443) and '@' not in u.netloc and re.fullmatch(r'([a-z0-9_-]+\.)+[a-z][a-z0-9-]+', ten)
    return u if dung else None


def cong_khai(dc):
    try:
        a = ipaddress.ip_address(dc)
    except ValueError:
        return False
    if a.version == 6 and (a not in IPV6_THAT or a.sixtofour or a.teredo or a.scope_id):
        return False
    return a.is_global and not (a.is_multicast or a.is_reserved or a.is_loopback or a.is_link_local or a.is_unspecified)


def dia_chi(ten):
    try:
        ds = [i[4][0] for i in socket.getaddrinfo(ten, 443, socket.AF_UNSPEC, socket.SOCK_STREAM)]
    except (OSError, UnicodeError):
        raise Hong('Không tìm thấy trang này') from None
    if not ds or not all(cong_khai(d) for d in ds):  # lẫn một địa chỉ nội bộ là từ chối hết
        raise Hong('Địa chỉ này không được phép mở')
    return min(ds, key=lambda d: ':' in d)


def _mot_lan(u, het):
    s = socket.create_connection((dia_chi(u.hostname), 443), CHO)
    try:
        s = ssl.create_default_context().wrap_socket(s, server_hostname=u.hostname)
        k = http.client.HTTPSConnection(u.hostname, 443, timeout=CHO)
        k.sock = s  # dùng đúng ổ nối đã kiểm, không để thư viện tự phân giải tên lần nữa
        k.request('GET', quote((u.path or '/') + (f'?{u.query}' if u.query else ''), safe="/?&=%:@!$'()*+,;~-._"),
                  headers={'User-Agent': 'xem-truoc-link', 'Accept-Encoding': 'identity', 'Connection': 'close'})
        r = k.getresponse()
        if r.status in (301, 302, 303, 307, 308):
            return r.getheader('Location') or '', None
        if r.status != 200:
            raise Hong(f'Trang trả lời mã {r.status}')
        kq = b''
        while phan := r.read1(65536):
            kq += phan
            if len(kq) > TRAN:
                raise Hong('Trang quá nặng')
            if time.monotonic() > het:
                raise Hong('Trang trả lời quá chậm')
        return None, kq
    finally:
        s.close()


def tai(url):
    het = time.monotonic() + HAN
    for _ in range(CHUYEN + 1):
        u = hop_le(url)
        if not u:
            raise Hong('Chỉ mở được địa chỉ https thông thường')
        try:
            toi, kq = _mot_lan(u, het)
        except (OSError, http.client.HTTPException):
            raise Hong('Không nối được tới trang này') from None
        if toi is None:
            return kq
        url = urljoin(url, toi)
    raise Hong('Trang chuyển hướng quá nhiều lần')


def tu_kiem():
    for x in ('http://vi-du.vn', 'https://127.0.0.1/', 'https://vi-du.vn:8080', 'https://a@vi-du.vn', 'file:///etc/passwd', 'https://[::1]/', 'https://localhost', None, 5):
        assert hop_le(x) is None, x
    assert hop_le('https://vi-du.vn/bai?x=1')
    for x in ('127.0.0.1', '10.0.0.1', '192.168.1.1', '172.16.0.1', '169.254.169.254', '100.64.0.1', '0.0.0.0', '::1', '::ffff:127.0.0.1', 'fd00::1', 'fe80::1', '2002:7f00:1::', '64:ff9b::7f00:1', '224.0.0.1', 'chu'):
        assert not cong_khai(x), x
    assert cong_khai('8.8.8.8') and cong_khai('2606:4700:4700::1111')
    that = socket.getaddrinfo
    try:
        socket.getaddrinfo = lambda *a: [(0, 0, 0, '', ('8.8.8.8', 443)), (0, 0, 0, '', ('10.0.0.5', 443))]
        try:
            tai('https://vi-du.vn')
        except Hong as e:
            assert 'không được phép' in str(e)
        else:
            raise AssertionError('phải từ chối khi lẫn địa chỉ nội bộ')
    finally:
        socket.getaddrinfo = that
    print('Đạt hết')


if __name__ == '__main__':
    tu_kiem()
