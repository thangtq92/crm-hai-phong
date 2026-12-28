"""Tin tức, phần nguồn: danh sách báo cố định và cách tải an toàn. Không ai nhập được địa chỉ từ màn hình.
Chỉ nối https cổng 443 tới tên máy khai ở đây, và chỉ khi tên đó trỏ ra địa chỉ công cộng. Nối thẳng vào địa chỉ vừa kiểm nên đổi tên miền giữa chừng cũng không lọt vào mạng nội bộ."""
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

CHU_DE = {'thoi-su': 'Thời sự trong nước', 'kinh-te': 'Kinh tế', 'giao-duc': 'Giáo dục', 'suc-khoe': 'Sức khỏe', 'cong-nghe': 'Khoa học, công nghệ', 'van-hoa': 'Văn hóa', 'the-thao': 'Thể thao', 'du-lich': 'Du lịch'}
GOI_Y = ('thoi-su', 'kinh-te', 'cong-nghe', 'van-hoa')  # người chưa chọn gì thì xem các chủ đề này


def _kenh(dang, **k):
    return {cd.replace('_', '-'): [dang.format(t) for t in ten.split()] for cd, ten in k.items()}


# mã: ten, may (máy chủ RSS), anh (đuôi tên miền chứa ảnh của báo), kenh {chủ đề: [đường dẫn RSS]}
BAO = {
    'vtv': {'ten': 'VTV', 'may': 'vtv.vn', 'anh': ('vtv.vn', 'mediacdn.vn'),
            'kenh': _kenh('/rss/{}.rss', thoi_su='chinh-tri xa-hoi', kinh_te='kinh-te', giao_duc='giao-duc', suc_khoe='suc-khoe', cong_nghe='cong-nghe', van_hoa='van-hoa-giai-tri', the_thao='the-thao')},
    'chinhphu': {'ten': 'Báo Chính phủ', 'may': 'baochinhphu.vn', 'anh': ('baochinhphu.vn', 'chinhphu.vn', 'cdnchinhphu.vn'),
                 'kenh': _kenh('/rss/{}.rss', thoi_su='chinh-tri xa-hoi', kinh_te='kinh-te', van_hoa='van-hoa', cong_nghe='khoa-giao')},
    'nhandan': {'ten': 'Báo Nhân Dân', 'may': 'nhandan.vn', 'anh': ('nhandan.vn',), 'kenh': _kenh('/rss/{}.rss', thoi_su='home')},
    'vnexpress': {'ten': 'VnExpress', 'may': 'vnexpress.net', 'anh': ('vnecdn.net', 'vnexpress.net'),
                  'kenh': _kenh('/rss/{}.rss', thoi_su='thoi-su', kinh_te='kinh-doanh', giao_duc='giao-duc', suc_khoe='suc-khoe', cong_nghe='khoa-hoc-cong-nghe', van_hoa='giai-tri', the_thao='the-thao', du_lich='du-lich')},
    'tuoitre': {'ten': 'Tuổi Trẻ', 'may': 'tuoitre.vn', 'anh': ('tuoitre.vn', 'mediacdn.vn'),
                'kenh': _kenh('/rss/{}.rss', thoi_su='thoi-su', kinh_te='kinh-doanh', giao_duc='giao-duc', suc_khoe='suc-khoe', cong_nghe='khoa-hoc', van_hoa='van-hoa', the_thao='the-thao', du_lich='du-lich')},
    'thanhnien': {'ten': 'Thanh Niên', 'may': 'thanhnien.vn', 'anh': ('thanhnien.vn',),
                  'kenh': _kenh('/rss/{}.rss', thoi_su='thoi-su', kinh_te='kinh-te', giao_duc='giao-duc', suc_khoe='suc-khoe', cong_nghe='cong-nghe', van_hoa='van-hoa', the_thao='the-thao', du_lich='du-lich')},
}

RSS_NANG, ANH_NANG = 1_500_000, 1_000_000  # byte nhận tối đa, tính cả sau khi giải nén
HAN, CHO = 10, 5  # giây cho cả lượt tải; giây chờ mỗi lần nhận
KIEM = os.environ.get('HP_NS_KIEM') == '1' and os.environ.get('HP_TIN_GIA') or ''  # bài kiểm: cổng của máy báo giả trên máy này


class Hong(Exception):
    """Không tải được. Câu ngắn để hiện ở màn Cài đặt."""


class MatNoi(Hong):
    """Không nối được hoặc quá chậm: kênh khác của báo đó cũng sẽ vậy. Mã 404 của riêng một kênh thì không phải."""


def hop_le(url, may):
    """Địa chỉ https của đúng các máy đã khai (hoặc máy con của chúng), không kèm tên người dùng, cổng lạ."""
    try:
        u = urlsplit(url if isinstance(url, str) and len(url) <= 1000 else '')
        ten, cong = (u.hostname or '').lower(), u.port
    except ValueError:
        return None
    dung = u.scheme == 'https' and cong in (None, 443) and '@' not in u.netloc and re.fullmatch(r'[a-z0-9-]+(\.[a-z0-9-]+)+', ten) and any(ten == m or ten.endswith('.' + m) for m in may)
    return u if dung else None


def dia_chi(ten):
    """Địa chỉ công cộng của máy này. Có một địa chỉ nội bộ lẫn vào là từ chối hết."""
    try:
        ds = [i[4][0] for i in socket.getaddrinfo(ten, 443, socket.AF_INET, socket.SOCK_STREAM)]
    except (OSError, UnicodeError):
        raise MatNoi('Không tìm thấy máy chủ của báo, có thể đang mất mạng') from None
    if not ds or not all((a := ipaddress.ip_address(d)).is_global and not a.is_multicast for d in ds):
        raise Hong('Địa chỉ của báo trỏ vào mạng nội bộ nên không nối')
    return ds[0]


def _noi(ten):
    if KIEM:
        return socket.create_connection(('127.0.0.1', int(KIEM)), CHO)
    s = socket.create_connection((dia_chi(ten), 443), CHO)
    try:
        return ssl.create_default_context().wrap_socket(s, server_hostname=ten)
    except BaseException:
        s.close()
        raise


def _duong(u):
    """Phần đường dẫn gửi đi: chữ có dấu, khoảng trắng đổi sang dạng %XX, ký tự điều khiển cũng vậy nên không chèn được dòng tiêu đề."""
    s = (u.path or '/') + (f'?{u.query}' if u.query else '')
    return ''.join(c if '!' <= c <= '~' else ''.join(f'%{b:02X}' for b in c.encode('utf-8', 'replace')) for c in s)


def _doc(r, tran, het):
    """Đọc có trần. Trang nén thì giải nén từng phần, không để gói nhỏ bung thành khổng lồ."""
    gz, kq, n = zlib.decompressobj(31) if (r.getheader('Content-Encoding') or '').lower() == 'gzip' else None, [], 0
    while True:
        k = r.read1(65536)
        if time.monotonic() >= het:  # xét sau khi đọc: hết hạn thì ổ nối bị cắt, nhìn giống như báo đã gửi xong
            raise MatNoi('Báo trả lời quá chậm')
        if not k:
            break
        if gz:
            k = gz.decompress(k, tran + 1)
            if gz.unconsumed_tail:
                raise Hong('Dữ liệu của báo quá nặng')
        n += len(k)
        if n > tran:
            raise Hong('Dữ liệu của báo quá nặng')
        kq.append(k)
    if not gz and r.length:  # đường truyền đứt giữa chừng
        raise Hong('Đường truyền đứt giữa chừng')
    return b''.join(kq)


def tai(url, may, tran, han=HAN):
    """Tải một địa chỉ thuộc các máy đã khai. Báo chuyển hướng thì kiểm lại như địa chỉ mới, tối đa hai lần."""
    het = time.monotonic() + han
    for _ in range(3):
        u = hop_le(url, may)
        if not u:
            raise Hong('Địa chỉ không thuộc báo đã khai')
        c = http.client.HTTPConnection(u.hostname, 443, timeout=CHO)
        ngat = None
        try:
            c.sock = s = _noi(u.hostname)
            ngat = threading.Timer(max(.1, het - time.monotonic()), _cat, (s,))  # máy bên kia nhỏ giọt từng byte cũng không giữ được quá hạn
            ngat.daemon = True
            ngat.start()
            c.request('GET', _duong(u), headers={'Host': u.hostname, 'User-Agent': 'Mozilla/5.0 (compatible; RSS reader)', 'Accept-Encoding': 'gzip', 'Connection': 'close'})
            r = c.getresponse()
            if r.status in (301, 302, 303, 307, 308):
                url = urljoin(url, r.getheader('Location') or '')
                continue
            if r.status != 200:
                raise Hong(f'Báo không cho lấy tin ở địa chỉ này (mã {r.status})')
            return _doc(r, tran, het)
        except Hong:
            raise
        except (OSError, http.client.HTTPException, zlib.error, ValueError, AttributeError):  # AttributeError: ổ nối bị cắt đúng lúc đang đọc
            raise MatNoi('Không nối được tới báo') from None
        finally:
            if ngat:
                ngat.cancel()
            c.close()
    raise Hong('Báo chuyển hướng quá nhiều lần')


def _cat(s):
    try:
        s.shutdown(socket.SHUT_RDWR)
    except (OSError, ValueError):
        pass
