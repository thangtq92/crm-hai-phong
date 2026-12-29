"""Kiểm phần tải địa chỉ ngoài internet (tai_ngoai.py): máy chủ không bị lợi dụng gọi vào mạng nội bộ. Máy giả chạy trên máy này, không cần mạng thật.
Chạy: python -X utf8 -B trung_tam/kiem/tai_ngoai_kiem.py"""
import gzip
import os
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tin_gia as G  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.pop('HP_TIN_GIA', None)
from trung_tam import doc_html as H  # noqa: E402
from trung_tam import tai_ngoai as N  # noqa: E402

_sai, _so = [], 0


def kt(ten, dung, them=''):
    global _so
    _so += 1
    if not dung:
        _sai.append(ten)
        print('  SAI  ', ten, str(them)[:400])


def hong(fn, *a, **k):
    try:
        fn(*a, **k)
        return ''
    except N.Hong as e:
        return str(e) or 'hỏng'


# ---------- Địa chỉ nhập vào ----------
XAU = ['http://a.vn/', 'https://a.vn:8443/', 'https://a.vn:80/', 'https://u:p@a.vn/', 'https://a.vn@127.0.0.1/', 'https://127.0.0.1/', 'https://169.254.169.254/latest/meta-data/', 'https://10.0.0.1/', 'https://[::1]/', 'https://[::ffff:127.0.0.1]/',
       'https://2130706433/', 'https://0x7f.0.0.1/', 'https://0x7f.1/', 'https://127.1/', 'https://017700000001/', 'https://localhost/', 'https://localhost:443/', 'https://a.vn\\@b.vn/', 'https://a.vn%2eb.vn/', 'https://a.vn./', 'https:///x', 'https://a..vn/', 'ftp://a.vn/', 'file:///etc/passwd', 'gopher://a.vn/',
       'javascript:alert(1)', 'data:text/html,x', '//a.vn/', '', None, 5, 'https://a.vn/' + 'x' * 3000, 'https://a.vn:99999/', 'https://１２７.0.0.1/', 'https://a.vn\r\nHost: b/']
lot = [u for u in XAU if N.hop_le(u) and N.hop_le(u).hostname not in ('a.vn',)]
kt('chỉ nhận https cổng 443 tới một tên miền, không kèm tên đăng nhập, không phải dãy số', [u for u in XAU[:-1] if N.hop_le(u)] == [] and lot == [], [u for u in XAU if N.hop_le(u)])
kt('link thường vẫn nhận', all(N.hop_le(u) for u in ('https://a.vn', 'https://www.a.com.vn:443/x?y=1#z', 'HTTPS://A.VN/', 'https://xn--bo-xia.vn/')))

# ---------- Địa chỉ IP ----------
CAM = ['127.0.0.1', '127.9.9.9', '10.0.0.5', '172.16.0.1', '172.31.255.255', '192.168.1.1', '169.254.169.254', '169.254.0.1', '100.64.0.1', '0.0.0.0', '0.1.2.3', '224.0.0.1', '239.1.1.1', '240.0.0.1', '255.255.255.255', '192.0.2.1', '198.18.0.1', '198.51.100.7', '203.0.113.9',
       '::', '::1', '::ffff:127.0.0.1', '::ffff:10.0.0.1', '::ffff:8.8.8.8', '::127.0.0.1', '64:ff9b::7f00:1', '64:ff9b::a00:1', '64:ff9b:1::1', '2002:7f00:1::', '2002:a00:1::1', '2001:0:4136:e378:8000:63bf:3fff:fdd2', 'fe80::1', 'fe80::1%eth0', 'fc00::1', 'fd00:ec2::254', 'fec0::1', 'ff02::1', 'ff0e::1', '2001:db8::1', '100::1', 'khong-phai-ip', '']
kt('mọi địa chỉ riêng, nội bộ, multicast, IPv4 bọc trong IPv6 đều bị chặn', [d for d in CAM if N.cong_khai(d)] == [], [d for d in CAM if N.cong_khai(d)])
kt('địa chỉ công cộng thì nhận', all(N.cong_khai(d) for d in ('8.8.8.8', '1.1.1.1', '103.1.2.3', '2606:4700:4700::1111')))

goc_dns, goc_noi, goc_tls = socket.getaddrinfo, socket.create_connection, ssl.create_default_context
dns, hoi, noi = {}, [], []


def dns_gia(ten, cong, *a, **k):
    if ten == '127.0.0.1':  # nối tới máy giả
        return goc_dns(ten, cong, *a, **k)
    hoi.append(ten)
    v = dns[ten]
    ds = v.pop(0) if v and isinstance(v[0], list) else v  # danh sách các lần trả lời: đổi địa chỉ giữa chừng
    return [(socket.AF_INET6 if ':' in d else socket.AF_INET, 1, 6, '', (d, cong)) for d in ds]


class _HetDuong(OSError):
    pass


def noi_gia(dc, *a, **k):
    noi.append(dc)
    raise _HetDuong('chặn ở bài kiểm')


socket.getaddrinfo, socket.create_connection = dns_gia, noi_gia
ra = {}
for d in CAM[:-2]:
    noi.clear()
    dns['a.vn'] = [d]
    ra[d] = ('nội bộ' in hong(N.lay, 'https://a.vn/'), list(noi))
kt('tên miền trỏ vào mạng nội bộ: từ chối, không mở ổ nối nào', all(v == (True, []) for v in ra.values()), {k: v for k, v in ra.items() if v != (True, [])})
noi.clear()
dns['a.vn'] = ['8.8.8.8', '10.0.0.5']
a = hong(N.lay, 'https://a.vn/')
dns['a.vn'] = ['8.8.8.8', '::1']
kt('lẫn một địa chỉ nội bộ vào các địa chỉ thật: từ chối hết', 'nội bộ' in a and 'nội bộ' in hong(N.lay, 'https://a.vn/') and not noi)
hoi.clear()
dns['a.vn'] = [['8.8.8.8'], ['127.0.0.1'], ['127.0.0.1']]
hong(N.lay, 'https://a.vn/')
kt('đổi DNS giữa chừng: chỉ hỏi một lần và nối thẳng vào địa chỉ đã kiểm', noi == [('8.8.8.8', 443)] and hoi == ['a.vn'], (noi, hoi))
noi.clear()
dns['a.vn'] = ['2606:4700:4700::1111', '1.1.1.1']
hong(N.lay, 'https://a.vn/')
kt('có cả hai loại địa chỉ thì dùng IPv4', noi == [('1.1.1.1', 443)], noi)

# ---------- Máy chủ TLS thật, chứng chỉ tự tạo, đứng ở "địa chỉ công cộng" ----------
bao, tam = G.Bao(), tempfile.mkdtemp(prefix='tai-ngoai-')
bao.sv.handle_error = lambda *a: None  # máy giả khỏi in lỗi khi bên gọi từ chối chứng chỉ
XML = {'Content-Type': 'application/rss+xml'}
bao.tra.update({('a.vn', '/ok'): (200, XML, b'abc'), ('a.vn', '/1'): (302, {'Location': '/2'}, b''), ('a.vn', '/2'): (301, {'Location': 'https://b.vn/3'}, b''), ('b.vn', '/3'): (307, {'Location': 'https://a.vn/ok'}, b''), ('a.vn', '/0'): (302, {'Location': '/1'}, b''),
                ('a.vn', '/trong'): (302, {'Location': 'https://trong.vn/x'}, b''), ('a.vn', '/meta'): (302, {'Location': 'https://169.254.169.254/latest'}, b''), ('a.vn', '/http'): (302, {'Location': 'http://b.vn/3'}, b''), ('a.vn', '/tep'): (302, {'Location': 'file:///etc/passwd'}, b''),
                ('a.vn', '/cong'): (302, {'Location': 'https://b.vn:8443/'}, b''), ('a.vn', '/ten'): (302, {'Location': 'https://u:p@b.vn/'}, b''), ('a.vn', '/nang'): b'x' * 9000, ('a.vn', '/bom'): (200, {'Content-Encoding': 'gzip'}, gzip.compress(b'0' * 8_000_000)),
                ('a.vn', '/br'): (200, {'Content-Encoding': 'br'}, b'xx'), ('a.vn', '/anh'): (200, {'Content-Type': 'image/png'}, b'xx'), ('a.vn', '/giot'): G.nho_giot, ('sai.vn', '/ok'): b'abc'})
dns.update({'a.vn': ['8.8.8.8'], 'b.vn': ['1.1.1.1'], 'sai.vn': ['9.9.9.9'], 'trong.vn': ['10.0.0.9']})
TLS = bool(shutil.which('openssl'))
if TLS:
    c, k = os.path.join(tam, 'c.pem'), os.path.join(tam, 'k.pem')
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', k, '-out', c, '-days', '2', '-subj', '/CN=a.vn', '-addext', 'subjectAltName=DNS:a.vn,DNS:b.vn'], check=True, capture_output=True)
    sv = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    sv.load_cert_chain(c, k)
    bao.sv.socket = sv.wrap_socket(bao.sv.socket, server_side=True, do_handshake_on_connect=False)
    N.ssl.create_default_context = lambda: goc_tls(cafile=c)
    den, dau = [], []
    socket.create_connection = lambda dc, cho=None: (den.append(dc), goc_noi(('127.0.0.1', bao.cong), cho))[1]
    goc_get = bao.sv.RequestHandlerClass.do_GET
    bao.sv.RequestHandlerClass.do_GET = lambda h: (dau.append(dict(h.headers)), goc_get(h))[1]
    kt('nối vào địa chỉ đã kiểm mà chứng chỉ vẫn kiểm theo tên miền', N.lay('https://a.vn/ok')[0] == b'abc' and den == [('8.8.8.8', 443)] and bao.goi[-1] == ('a.vn', '/ok'), den)
    kt('không gửi cookie, khóa, nơi gọi', set(dau[-1]) == {'Host', 'User-Agent', 'Accept-Encoding', 'Accept-Language', 'Connection'}, dau[-1])
    kt('chứng chỉ của tên khác: không nhận', 'Chứng chỉ' in hong(N.lay, 'https://sai.vn/ok') and ('sai.vn', '/ok') not in bao.goi, hong(N.lay, 'https://sai.vn/ok'))
    kt('chuyển hướng ba lần thì tới nơi, trả địa chỉ cuối', N.lay('https://a.vn/1')[:2] == (b'abc', 'https://a.vn/ok'))
    kt('chuyển hướng bốn lần thì dừng', 'nhiều lần' in hong(N.lay, 'https://a.vn/0'))
    den.clear()
    r = {d: hong(N.lay, 'https://a.vn' + d) for d in ('/trong', '/meta', '/http', '/tep', '/cong', '/ten')}
    kt('mỗi lần chuyển hướng đều kiểm lại: mạng nội bộ, dãy số, http, tệp, cổng lạ, tên đăng nhập', all(r.values()) and set(den) == {('8.8.8.8', 443)}, (r, den))
    kt('khai sẵn máy được tới thì không chuyển sang máy khác', 'không thuộc' in hong(N.lay, 'https://a.vn/1', ('a.vn',)))
    kt('quá nặng, gói nén bung to, kiểu nén lạ: dừng', 'nặng' in hong(N.lay, 'https://a.vn/nang', None, 5000) and 'nặng' in hong(N.lay, 'https://a.vn/bom', None, 5000) and 'nén lạ' in hong(N.lay, 'https://a.vn/br'))
    kt('lấy phần đầu thì cắt đúng trần', len(N.lay('https://a.vn/nang', None, 5000, cat=True)[0]) == 5000 and len(N.lay('https://a.vn/bom', None, 5000, cat=True)[0]) == 5000)
    kt('sai loại nội dung thì không đọc', 'loại tệp khác' in hong(N.lay, 'https://a.vn/anh', loai='text/html') and N.lay('https://a.vn/anh', loai='image/')[0] == b'xx' and hong(N.lay, 'https://a.vn/nang', loai='image/'))
    bd = time.monotonic()
    kt('nhỏ giọt từng byte: ngắt đúng hạn', hong(N.lay, 'https://a.vn/giot', han=1) and time.monotonic() - bd < 3, time.monotonic() - bd)
else:
    print('  (máy này không có openssl nên bỏ phần chứng chỉ thật)')
    ghi = []

    class _C:
        def wrap_socket(self, s, **k):
            ghi.append(k)
            raise _HetDuong('đủ')
    socket.create_connection, N.ssl.create_default_context = lambda *a, **k: socket.socket(), _C
    hong(N.lay, 'https://a.vn/ok')
    kt('chứng chỉ kiểm theo tên miền', ghi == [{'server_hostname': 'a.vn', 'do_handshake_on_connect': False}], ghi)
cx = goc_tls()
kt('kiểm chứng chỉ luôn bật', cx.check_hostname and cx.verify_mode == ssl.CERT_REQUIRED)

# Bắt tay TLS nhỏ giọt: máy bên kia nhận nối rồi im, vẫn phải ngắt trong hạn
im = socket.socket()
im.bind(('127.0.0.1', 0))
im.listen(5)


def _giot():
    s, _ = im.accept()
    try:
        for _ in range(100):
            s.sendall(b'\x16')
            time.sleep(.2)
    except OSError:
        pass


threading.Thread(target=_giot, daemon=True).start()
N.ssl.create_default_context = goc_tls
socket.create_connection = lambda dc, cho=None: goc_noi(im.getsockname(), cho)
bd = time.monotonic()
kt('bên kia kéo dài lúc bắt tay cũng ngắt đúng hạn', hong(N.lay, 'https://a.vn/ok', han=1) and time.monotonic() - bd < 3, time.monotonic() - bd)
socket.getaddrinfo, socket.create_connection, N.ssl.create_default_context = goc_dns, goc_noi, goc_tls

# ---------- Đọc đầu trang web lạ ----------
T = '<html><head><title>Một &amp; hai <b>x</b></title><meta property="og:title" content="A &quot;b&quot; &lt;script&gt;"><META content=\'mô tả\' name=description><metadata x="1"><meta content="hở'
kt('đọc thẻ: thứ tự thuộc tính, chữ hoa, dấu nháy, thẻ hở', H.the(T, 'meta')[:2] == [{'property': 'og:title', 'content': 'A "b" <script>'}, {'content': 'mô tả', 'name': 'description'}] and H.tieu_de(T) == 'Một & hai <b>x</b>', (H.the(T, 'meta'), H.tieu_de(T)))
kt('bỏ ký tự điều khiển, ký tự đảo chiều, cắt gọn', H.sach('a\u202eb\x00\n c\u200b' + ' dài' * 100, 20) == 'ab c dài dài dài…', H.sach('a\u202eb\x00\n c\u200b' + ' dài' * 100, 20))
kt('bộ mã lạ không dùng tới, bộ mã thường đọc đúng', H.giai_ma('é'.encode('latin-1'), 'text/html; charset=iso-8859-1') == 'é' and H.giai_ma('é'.encode(), 'text/html; charset=unicode_escape') == 'é' and H.giai_ma('<meta charset="windows-1258">é'.encode('cp1258')).endswith('é'))
bd = time.monotonic()
for s in ('<meta ' * 200_000, '<meta x="' * 100_000, '<meta ' + 'a' * 1_000_000, '<title' * 150_000, '<meta ' + 'a ' * 500_000, "<meta x='" + '"' * 900_000):
    H.the(s, 'meta')
    H.tieu_de(s)
kt('trang cố tình viết hỏng không làm chậm', time.monotonic() - bd < 6, time.monotonic() - bd)

shutil.rmtree(tam, ignore_errors=True)
print(f'tai_ngoai_kiem.py: {_so - len(_sai)}/{_so} đạt')
sys.stdout.flush()
os._exit(1 if _sai else 0)
