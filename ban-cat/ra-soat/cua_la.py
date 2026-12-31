"""Các cách thử cửa vào: giả nước, giả tên máy, giả địa chỉ, tải mã giao diện, tệp nguồn khi chưa đăng nhập, dò theo số, dội nhanh, đem phiên ra nước ngoài.
bao_mat.py gọi ke_ngoai(), tan_cong.py gọi ke_do(). Bảng nước bịa từ dải dành cho tài liệu: 198.51.100.x và 203.0.113.x là Việt Nam, 192.0.2.x là Trung Quốc, còn lại không có trong bảng."""
import io
import os
import re
import secrets
import sqlite3
import subprocess
import sys
import time
import zipfile

BIA = ('2|apnic|20261228|9|19830613|20261227|+1000\napnic|VN|ipv4|203.0.113.0|256|20100705|allocated\napnic|VN|ipv4|198.51.100.0|256|20100705|allocated\n'
       'apnic|CN|ipv4|192.0.2.0|256|20100705|allocated\napnic|VN|ipv6|2001:db8::|33|20081128|allocated\n')
VN, CN, LA = '198.51.100.7', '192.0.2.9', '45.9.9.9'
MAY = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0 Safari/537.36'
FB = 'facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)'
QUET = ('GPTBot/1.2', 'ChatGPT-User/1.0', 'OAI-SearchBot/1.0', 'ClaudeBot/1.0', 'Claude-User/1.0', 'anthropic-ai', 'CCBot/2.0', 'Bytespider', 'PerplexityBot/1.0', 'Amazonbot/0.1', 'Applebot-Extended/0.1', 'meta-externalagent/1.1', 'cohere-ai',
        'Diffbot/0.1', 'ImagesiftBot', 'omgili/0.5', 'Timpibot/0.9', 'YouBot/1.0', 'curl/8.7.1', 'Wget/1.21', 'python-requests/2.32', 'Scrapy/2.11', 'python-httpx/0.27', 'Go-http-client/1.1', 'Nikto/2.5', 'sqlmap/1.8',
        'Mozilla/5.0 (compatible; Nmap Scripting Engine)', 'Mozilla/5.0 zgrab/0.x', 'masscan/1.3', 'Nuclei', 'HeadlessChrome/120', 'gptBOT', 'x' * 9000 + 'curl/8', '')
TEP = ('/chay.py', '/trung_tam/may_chu.py', '/tt/may_chu.py', '/tt/js/../../may_chu.py', '/tt/js/%2e%2e/%2e%2e/nen.py', '/tt/js/..%2f..%2fnen.py', '/tt/js/..\\..\\nen.py', '/loi/server.py', '/an-cung/server.py', '/an-cung/js/../../server.py', '/du_an/an-cung/du_an.json',
       '/an-cung/du_an.json', '/an-cung/kich_ban.json', '/.git/config', '/.git/HEAD', '/tt/.git/config', '/.env', '/CLAUDE.md', '/README.md', '/trung_tam/DOC.md', '/tt/DOC.md', '/LICH-SU-GOLIVE.md', '/du-lieu/trung-tam/crm.db', '/trung-tam.db', '/crm.db', '/an-cung/crm.db',
       '/bi-mat.json', '/du-lieu/trung-tam/bi-mat.json', '/tt/thu-tan-cong.json', '/trung_tam/dai-nuoc.dat', '/tt/dai-nuoc.dat', '/sao-luu.tgz', '/backup.zip', '/ban-cat/len.sh', '/tt/js/core.js.map', '/tt/goi/tt.js.map', '/ma-g12345678.tgz')
MA_NGUON = re.compile(rb'^(?:import |from \w+ import|def |class )|\[core\]|SQLite format|"mat_khau"', re.M)


def bang_nuoc(goc, tam):
    """Tệp bảng nước bịa, làm bằng đúng công cụ thật. Bản mã cũ chưa có công cụ này thì trả ''."""
    cc = os.path.join(goc, 'ban-cat', 'dai-viet-nam.py')
    if not os.path.isfile(cc) and os.path.isfile(os.path.join(goc, 'trung_tam', 'dai_nuoc.py')):  # gói sắp lên không mang ban-cat: lấy công cụ cạnh chính bộ thử này
        cc = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'dai-viet-nam.py')
    if not os.path.isfile(cc):
        return ''
    vao, ra = os.path.join(tam, 'bia.txt'), os.path.join(tam, 'dai.dat')
    with open(vao, 'w', encoding='ascii') as f:
        f.write(BIA)
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', cc, vao, '--ra', ra, '--thu'], capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0, r.stderr[-500:]
    return ra


def _muc(chu, v, khoa='chan_nuoc'):
    s, d = chu.p('/tt/api/cai-dat-ht', khoa=khoa, gia_tri=v)
    assert s == 200, (s, d)


def ke_ngoai(B, may, chu, A):
    """B: mô đun bao_mat. may: máy mẫu. chu: Chủ hệ thống, A: nhân viên An Cung, cả hai đăng nhập từ địa chỉ Việt Nam."""
    ok, goi = B.ok, B.goi
    ma = lambda d, ip=VN, may=MAY, tk=None, m='GET', **h: goi(tk, m, d, dau={'User-Agent': may, **h}, ip=ip)[0]

    # ---------- Tải mã giao diện, tệp nguồn khi chưa đăng nhập ----------
    ip_do = iter(f'203.0.113.{i}' for i in range(120, 250))  # mỗi ít lượt một địa chỉ, để thấy đúng câu trả lời của tệp chứ không phải của khóa tạm
    trang = goi(None, 'GET', '/', dau={'User-Agent': MAY}, ip=next(ip_do))[1]
    cho = sorted({x.decode() for x in re.findall(rb'/tt/[\w./-]+\.(?:js|css)', trang)})
    trong = goi(A.tk, 'GET', '/', dau={'User-Agent': MAY})[1]
    kin = sorted({x.decode() for x in re.findall(rb'/tt/goi/[\w.-]+', trong)} - set(cho))
    le = [f'/tt/js/{f}' for f in sorted(os.listdir(os.path.join(B.MA_GOC, 'trung_tam', 'web', 'js'))) if f.endswith('.js')] + [f'/tt/css/{f}' for f in sorted(os.listdir(os.path.join(B.MA_GOC, 'trung_tam', 'web', 'css')))]
    r = []
    for i in range(0, len(le) + len(kin), 12):
        ip = next(ip_do)
        r += [(d, ma(d, ip)) for d in (kin + le)[i:i + 12]]
    lot = [x for x in r if x[1] == 200 and x[0] not in cho and not re.fullmatch(r'/tt/(?:css/vao|js/canh-[\w-]+|(?:js|css)/doi-tac)\.\w+', x[0])]  # css, cảnh 3D của trang đăng nhập, trang đăng nhập của cổng đối tác
    ok('C1', f'chưa đăng nhập: {len(r)} tệp giao diện đều đòi đăng nhập, chỉ tải được gói của trang đăng nhập', len(kin) >= 2 and len(r) > 60 and not lot, (len(kin), lot[:8]))
    than = b''.join(goi(None, 'GET', d, dau={'User-Agent': MAY}, ip=next(ip_do))[1] for d in cho)
    ok('C1', f'trang đăng nhập và gói của nó ({len(than) // 1024} KB) không có tên phần quản trị, không chú thích, không sơ đồ nguồn', 0 < len(than) < 90_000 and not re.search(rb'sourceMappingURL|nhan-su/luu|cua-vao/them|bang-luong|/tt/js/(?!canh-cang(?:-3d)?\.js)', trang + than), len(than))
    goi_that = b''.join(goi(A.tk, 'GET', d, dau={'User-Agent': MAY})[1] for d in kin[:6])
    ok('C1', 'gói giao diện cho người đã đăng nhập: có dòng bản quyền, bỏ chú thích, không lộ tên tệp gốc', '©'.encode() in goi_that and not re.search(rb'sourceMappingURL|^\s*// |[\w-]+\.js \*/|---- [\w-]+\.js', goi_that, re.M), len(goi_that))
    xau = []
    for i, d in enumerate(TEP):
        if i % 2 == 0:
            ip = next(ip_do)
        s, b, h = goi(None, 'GET', d, dau={'User-Agent': MAY}, ip=ip)
        s2, b2, _ = goi(A.tk, 'GET', d, dau={'User-Agent': MAY})
        xau += [(d, x) for x, y in ((s, b), (s2, b2)) if x < 400 and MA_NGUON.search(y) or x == 200 and not y.lstrip().startswith(b'<')] + ([(d, 'server')] if 'server' in h else [])
    ok('C2', f'{len(TEP)} đường tới mã Python, .git, tài liệu, dữ liệu, bản sao lưu: không tải được, kể cả khi đã đăng nhập', not xau, xau[:6])

    # ---------- Tên máy ----------
    r = [ma('/', '203.0.113.61', t) for t in ('curl/8.7.1', 'GPTBot/1.2')] + [ma('/', x) for x in (CN, LA)] + [ma(d, '203.0.113.62') for d in ('/.env', '/wp-login.php', '/.git/config', '/x.php', '/')][-1:]
    ok('C3', 'mức ban đầu chỉ ghi lại: chưa chặn máy quét, nước ngoài, nơi dò phá, không ai bị chặn nhầm', r == [200] * 5, r)
    _muc(chu, 2, 'chan_may')
    lot = [t[:30] for t in QUET if ma('/', '203.0.113.60', t) != 403 or ma('/tt/api/vao', '203.0.113.60', t, m='POST') != 403]
    ok('C3', f'{len(QUET)} tên máy quét, máy AI bị chặn thật, kể cả viết hoa thường lẫn lộn và giấu sau chuỗi dài', not lot, lot)
    r = [ma(d, LA, FB) for d in ('/tt/api/toi', '/tt/js/core.js', *kin[:2], '/an-cung/api/khach', '/huong-dan', '/tt/css/vao.css')]
    ok('C3', 'giả làm Facebook xem trước link: chỉ được thẻ tên, không được mã, không được dữ liệu', set(r) == {403} and b'<script' not in goi(None, 'GET', '/admin', dau={'User-Agent': FB}, ip=LA)[1], r)
    ok('C3', 'giả làm Facebook kèm phiên hợp lệ cũng không lấy được dữ liệu', ma('/an-cung/api/me', VN, FB, A.tk) == 403)

    # ---------- Truy vết ----------
    s, b, h = goi(chu.tk, 'GET', '/an-cung/api/don/xuat_bang?cot=id,total', dau={'User-Agent': MAY})
    z = zipfile.ZipFile(io.BytesIO(b)) if s == 200 else None
    dau = z.read('xl/worksheets/nguon-tep.xml').decode() if z and 'xl/worksheets/nguon-tep.xml' in z.namelist() else ''
    so = z.read('xl/worksheets/sheet1.xml').count(b'<row') - 1 if z else 0
    ten = B.js(goi(chu.tk, 'GET', '/tt/api/toi'))
    ok('E1', 'tệp Excel tải xuống ghi ai xuất, lúc nào, bao nhiêu dòng; tiêu đề nội bộ không lọt ra ngoài', 'Người xuất' in dau and time.strftime('%d/%m/%Y') in dau and str(so) in dau and not [k for k in h if k.startswith('x-hp')], (s, dau[-300:], str(ten)[:80]))

    def dem():
        c = sqlite3.connect('file:' + os.path.join(may.dl, 'trung-tam', 'suc-khoe.db').replace(os.sep, '/') + '?mode=ro', uri=True, timeout=10)
        try:
            return c.execute('SELECT MAX(xuat),MAX(mo),MAX(ds) FROM xem_nhieu').fetchone()
        except sqlite3.OperationalError:
            return 0, 0, 0
        finally:
            c.close()
    for _ in range(16):  # số trong bộ nhớ ghi xuống mỗi phút một lần
        r = [x or 0 for x in dem()]
        if r[0] >= so and r[1] and r[2]:
            break
        time.sleep(5)
    ok('E1', 'có đếm số hồ sơ mở, dòng danh sách, dòng xuất của từng người để báo khi bất thường', r[0] >= so > 0 and r[1] and r[2], r)

    # ---------- Giả nước ----------
    if not B.CO_BANG:
        return ok('?', 'có bảng nước để thử', False, 'bản mã này chưa có ban-cat/dai-viet-nam.py')
    _muc(chu, 2)
    r = [ma(d, ip) for ip in (CN, LA, '2a00:1450::5') for d in ('/', '/admin', '/tt/api/toi', '/huong-dan', '/tt/css/vao.css', '/an-cung/')]
    ok('C4', 'bật chặn: Trung Quốc, nước không có trong bảng, IPv6 nước ngoài đều không thấy cả trang đăng nhập', set(r) == {403}, r)
    gia = {'X-Real-IP': VN, 'Forwarded': f'for={VN}', 'CF-Connecting-IP': VN, 'True-Client-IP': VN, 'X-Client-IP': VN, 'X-Original-Forwarded-For': VN, 'X-Cluster-Client-IP': VN}
    r = [ma('/', f'{x}, {CN}') for x in (VN, '127.0.0.1', '::1', '10.0.0.1', 'localhost', f'{VN}, 127.0.0.1')] + [ma('/', CN, **{k: v}) for k, v in gia.items()] + [ma('/', x) for x in ('0.0.0.0', '3221225993', '0xc0000209', '192.0.2.9:80', 'a' * 3000, '::ffff:192.0.2.9')]
    ok('C4', f'{len(r)} kiểu bịa địa chỉ Việt Nam, địa chỉ nội bộ trong tiêu đề không qua được', set(r) == {403}, r)
    r = [goi(None, 'POST', '/tt/api/vao', {'ten_dang_nhap': t, 'mat_khau': 'sai'}, dau={'User-Agent': MAY}, ip=CN)[0] for t in ('quantri', 'khong-co')]
    ok('C4', 'nước ngoài không thử được mật khẩu', r == [403, 403], r)
    s, b, h = goi(None, 'GET', '/', dau={'User-Agent': MAY}, ip=CN)
    ok('C4', 'trang từ chối không lộ tên công ty, tên phần mềm, lý do', s == 403 and not re.search('Hải Phong|CRM|Việt Nam|nước ngoài|VPN|<script|src='.encode(), b) and 'server' not in h, b[:200])
    ok('C4', 'trong nước vẫn vào bình thường, kể cả IPv6 và địa chỉ dạng ::ffff:', [ma('/', x) for x in (VN, '203.0.113.200', '2001:db8:1::5', '::ffff:203.0.113.201')] == [200] * 4)
    if os.path.isfile(os.path.join(B.MA_GOC, 'trung_tam', 'cong_dt.py')):  # cổng đối tác đã được bao_mat.py bật ở bước trước
        cong, khac = ('/doi-tac', '/tt/js/doi-tac.js', '/dt/api/toi'), ('/', '/tt/api/toi', '/tt/js/core.js', '/tt/js/doi-tac-man.js', '/dt/..%2ftt/api/toi', '/doi-tac/../admin', '/dt%2fapi/../../tt/api/toi')
        r = [ma(d, CN) for d in cong], [ma(d, CN) for d in khac], [ma('/dt/man.js', x) for x in ('192.0.2.31', VN)], [ma(d, VN, t) for d in cong for t in ('GPTBot/1.2', 'curl/8.7.1')]
        ok('C5', 'cổng đối tác mở cho khách ở nước ngoài: chỉ đúng cổng, không lần sang phần nhân viên, mã các màn đòi phiên của khách, máy quét bị chặn',
           r[0] == [200] * 3 and not set(r[1]) - {400, 403} and r[2] == [401] * 2 and set(r[3]) == {403}, r)
        _muc(chu, 2, 'chan_nuoc_dt')
        r = [ma(d, '192.0.2.32') for d in cong] + [goi(None, 'POST', '/dt/api/vao', {'ten_dang_nhap': 'x@thu.vn', 'mat_khau': 'sai'}, dau={'User-Agent': MAY}, ip='192.0.2.32')[0]]
        ok('C5', 'chọn chặn cả khách đối tác ở nước ngoài: không thấy trang, không thử được mật khẩu', set(r) == {403}, r)
        _muc(chu, 1, 'chan_nuoc_dt')
    r = [ai.p('/tt/api/cai-dat-ht', khoa='chan_nuoc', gia_tri=0)[0] for ai in (A,)] + [A.p('/tt/api/cua-vao/' + d, loai='cho', dai=CN, ngay=5, ghi='x', tk=1, id='x', ip=CN)[0] for d in ('them', 'cong-tac', 'bo', 'mo-khoa')]
    ok('C4', 'nhân viên không tự tắt chặn, không tự mở cửa cho địa chỉ của mình', set(r) == {403}, r)
    _muc(chu, 1)


def ke_do(B, chu, nv, ho):
    """Phần cần nhịp: dò theo số, dội nhanh, đem phiên ra ngoài. nv: một nhân viên đang đăng nhập, ho: tài khoản thử (có ten, mk, id)."""
    ok, goi = B.ok, B.goi
    ma = lambda d, ip, tk=None: goi(tk, 'GET', d, dau={'User-Agent': MAY}, ip=ip)[0]
    _muc(chu, 2, 'chan_may')
    r = [ma(f'/an-cung/api/khach/xem?id={i}', '203.0.113.70') for i in range(1, 40)] + [ma(f'/an-cung/api/don/{i}', '203.0.113.70') for i in range(1, 80)]
    ok('D1', 'chưa đăng nhập mà dò tuần tự theo số thì bị khóa tạm', r[-1] == 429 and 200 not in r, r[-5:])
    r = [ma(d, '203.0.113.71') for d in ('/wp-login.php', '/.env', '/phpmyadmin/', '/vendor/phpunit/x', '/')]
    ok('D1', 'dò đường của phần mềm khác vài lần thì bị khóa tạm', r[-1] == 429, r)
    r = [ma('/' + secrets.token_hex(4), '203.0.113.72') for _ in range(25)]
    ok('D1', 'dò đường dẫn ngẫu nhiên thì bị khóa tạm', r[-1] == 429, r)
    het = time.time() + 25
    n, khoa = 0, 0
    while time.time() < het and not khoa:
        x = B.song([lambda: ma('/tt/api/toi', '203.0.113.73')] * 64)
        n, khoa = n + len(x), x.count(429)
    ok('D2', 'dội một đường thật nhanh khi chưa đăng nhập thì bị khóa tạm', khoa, f'{n} lượt không lần nào bị khóa')
    ok('D2', 'trong lúc đó người đang làm việc và nơi khác không bị vạ lây', [nv.g('/an-cung/api/me')[0], ma('/', '203.0.113.74')] == [200, 200])
    r = B.song([lambda i=i: ma('/tt/js/core.js', f'203.0.{113 if i % 2 else 112}.{i % 250 + 1}') for i in range(2500)])
    ok('D2', '2500 lượt từ hàng trăm địa chỉ đổi liên tục: không lượt nào lấy được mã, máy chủ vẫn đáp', 200 not in r and nv.g('/an-cung/api/me')[0] == 200, {x: r.count(x) for x in set(r)})
    r = [ma(d, VN) for d in ('/.env', '/wp-login.php', '/.git/config', '/x.php', '/y.php')] + [ma('/', VN)]
    ok('D3', 'kẻ phá đứng chung địa chỉ với văn phòng không làm cả văn phòng bị khóa', r[-1] == 200, r)
    if not B.CO_BANG:
        return ok('D4', 'có bảng nước để thử', False, 'thiếu bảng nước nên chưa thử được phần đem phiên ra nước ngoài')
    k = B.Nguoi(ho.ten, ho.mk)
    _muc(chu, 2)
    ok('D4', 'lấy trộm phiên đem ra nước ngoài: bị chặn và phiên đó bị bỏ luôn', [ma('/an-cung/api/me', CN, k.tk), k.g('/an-cung/api/me')[0]] == [403, 401])
    s, d = chu.p('/tt/api/cua-vao/cong-tac', tk=ho.id, ngay=1)
    ok('D4', 'mở cho một người đi công tác: người khác ở cùng nơi đó, đúng mật khẩu vẫn không vào được', s == 200 and goi(None, 'POST', '/tt/api/vao', {'ten_dang_nhap': nv.ten, 'mat_khau': nv.mk}, dau={'User-Agent': MAY}, ip=CN)[0] == 401
       and goi(None, 'POST', '/tt/api/vao', {'ten_dang_nhap': ho.ten, 'mat_khau': ho.mk}, dau={'User-Agent': MAY}, ip=CN)[0] == 200, (s, d))
    _muc(chu, 1)
