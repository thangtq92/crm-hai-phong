"""Màn Website, phần không đăng bài: chặn địa chỉ nội bộ, chữ thành HTML, bảng chấm, đo sức khỏe (cả khi trang chết), nạp kế hoạch mẫu. Website giả trên máy này."""
import datetime as dt
import re
import socket
import time

from kiem.dich_vu import sua_khai
from kiem.wp_gia import KHOA, MAY, TK, Gia


def kiem(t):
    ok, g = t.ok, Gia()
    try:
        _noi_dia_chi(ok)
        _chu(ok)
        _cham(ok)
        _may_do(ok)
        t.mo_lai(CRM_DU_AN=t.du_an, HP_NS_KIEM='1', WP_GIA=str(g.cong))
        _ke_hoach(t, ok)
        _do(t, g, ok)
        _mau(t, g, ok)
    finally:
        g.tat()


def _noi_dia_chi(ok):
    """Chặn mạng nội bộ: thử thẳng hàm, giả câu trả lời của máy tên miền."""
    from crm.core import Loi
    from crm.nguon import wordpress as W
    def sai(v):  # noqa: E306
        try:
            return W.doc_dia_chi(v) and False
        except Loi:
            return True
    ok('địa chỉ không an toàn bị chặn', all(map(sai, ('http://web-gia.example', 'https://127.0.0.1', 'https://localhost', 'https://[::1]', 'https://10.0.0.5', 'https://2130706433', 'https://web-gia.example:8443', 'https://a:b@web-gia.example', 'https://web-gia.example@10.0.0.1', 'https://web-gia.example/wp-admin', 'file:///etc/passwd', 'https://web-gia.example\r\nX: 1', '', None, ['x']))))
    ok('địa chỉ thường thì nhận, kể cả gõ thiếu https', W.doc_dia_chi(' Web-Gia.example/ ') == W.doc_dia_chi('https://web-gia.example') == 'https://web-gia.example')
    that, cu, ghi = socket.getaddrinfo, W.KIEM, W.nhip_api.ghi
    W.KIEM, W.nhip_api.ghi = '', lambda *a: None  # chạy trong tiến trình kiểm: không ghi sổ đếm vào thư mục dữ liệu thật
    try:
        kq = []
        for ds in (['127.0.0.1'], ['10.1.2.3'], ['169.254.169.254'], ['8.8.8.8', '192.168.1.1'], ['::1'], ['::ffff:127.0.0.1'], ['64:ff9b::7f00:1'], ['2002:7f00:1::'], ['100.64.0.1'], ['0.0.0.0'], ['224.0.0.1']):
            socket.getaddrinfo = lambda *a, ds=ds, **k: [(0, 0, 0, '', (d, 443)) for d in ds]
            try:
                W.api(dict(dia_chi='https://web-gia.example', tai_khoan='a', khoa=KHOA), 'GET', 'x')
                kq.append('lọt ' + ds[0])
            except Loi as e:
                kq += [] if 'nội bộ' in e.msg else [e.msg]
        ok('tên miền trỏ vào mạng nội bộ thì không nối', not kq, kq)
        socket.getaddrinfo = lambda *a, **k: [(0, 0, 0, '', ('8.8.8.8', 443))]
        ok('tên miền công cộng thì lấy đúng địa chỉ vừa kiểm', W.dia_chi_may('web-gia.example') == '8.8.8.8')
    finally:
        socket.getaddrinfo, W.KIEM, W.nhip_api.ghi = that, cu, ghi


def _chu(ok):
    from crm.dv_web_chu import duong_dan, sang_html as h
    for ten, vao, ra in (('tiêu đề, không sinh h1', '# A\n## B\n### C', '<h2>A</h2>\n<h2>B</h2>\n<h3>C</h3>'), ('danh sách, số', '- a\n- b\n1. c\n\n2. d', '<ul><li>a</li><li>b</li></ul>\n<ol><li>c</li><li>d</li></ol>'), ('đậm, nghiêng', '**a** và *b*, 2 * 3 * 4', '<p><strong>a</strong> và <em>b</em>, 2 * 3 * 4</p>'),
                         ('trích', '> a\n> b', '<blockquote><p>a</p><p>b</p></blockquote>'), ('bảng thiếu ô', '| a | b |\n|---|---|\n| 1 |', '<table><thead><tr><th>a</th><th>b</th></tr></thead><tbody><tr><td>1</td><td></td></tr></tbody></table>'),
                         ('link', 'Xem https://a.vn/b?x=1&y=2.', '<p>Xem <a href="https://a.vn/b?x=1&amp;y=2">https://a.vn/b?x=1&amp;y=2</a>.</p>'), ('trống', None, '')):
        ok('chữ sang HTML: ' + ten, h(vao) == ra, h(vao))
    doc = ('<script>alert(1)</script>', '<img src=x onerror=alert(1)>', '[a](javascript:alert(1))', '[a](https://a.vn/"onmouseover="x)', '**<iframe src=x>**', '- <style>*{}</style>', '## <h1>x</h1>', '|<b>|a|\n|--|--|\n|<svg/onload=x>|b|',
           '[x" onclick="y](https://a.vn)', '[php]system()[/php]', '<!-- wp:html -->', '\x010\x02 \x00 https://a.vn/\x01', 'https://a.vn/<script>', '&lt;script&gt;', "[a](https://a.vn/')", '> <object>')
    the = re.compile(r'</?(?:h2|h3|p|ul|ol|li|strong|em|blockquote|table|thead|tbody|tr|th|td)>|<a href="https://[^"<>\s]*">|</a>')
    lot = [d for d in doc if '<' in (s := the.sub('', h(d))) or '>' in s or '[' in s or re.search(r'javascript:[^<]*">', h(d))]
    ok('HTML độc không lọt thẻ nào', not lot, [(d, h(d)) for d in lot])
    for ten, d in (('ngoặc', '[' * 20000), ('sao', '*a' * 10000), ('gạch bảng', '|' + '-|' * 9000 + '\n' + '|-' * 9000), ('link', 'https://a.vn/(' * 1400), ('chấm', '[a](https://a.vn/' * 1100)):
        t0 = time.time()
        h(d)
        ok('bài cố tình rối vẫn đọc nhanh: ' + ten, time.time() - t0 < 1.5, time.time() - t0)
    ok('đường dẫn không dấu', duong_dan('Đặt & "Mua" ở Hà Nội?') == 'dat-mua-o-ha-noi' and len(duong_dan('dài ' * 90)) <= 75 and duong_dan('???') == '')


def _cham(ok):
    from crm.dv_web_chu import cham
    w = dict(tieu_de='', mo_ta='', tu_khoa='')
    c = cham(dict(ten='x', nd=''), w)
    ok('bài trống vẫn chấm được', c['tong'] == len(c['ds']) and [d['ma'] for d in c['ds'] if d['muc'] == 'chan' and not d['dat']] == ['noi_dung', 'mo_ta'], c)
    nd = 'Bảo dưỡng cầu trục nên làm ba tháng một lần để máy chạy êm và người dùng an toàn suốt cả năm dài. Hãy ghi sổ.\n\n' + '\n\n'.join(f'## Câu hỏi {i}?\n- ý\n\n' + 'Câu ngắn dễ đọc. ' * 30 for i in range(6)) + '\nNguồn: https://nguon.example/a và [dịch vụ](https://www.web-gia.example/b)'
    c = cham(dict(ten='Bảo dưỡng cầu trục ba tháng một lần có đủ', nd=nd), dict(tieu_de='', mo_ta='m' * 130, tu_khoa='Bảo dưỡng cầu trục'), (), 'https://' + MAY)
    ok('bài tốt đạt mọi mục', c['dat'] == c['tong'], [d for d in c['ds'] if not d['dat']])


def _may_do(ok):
    from crm import dv_web_do as D
    het = lambda n: (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=n, hours=1)).strftime('%b %d %H:%M:%S %Y GMT')  # noqa: E731
    ok('ngày còn lại của chứng chỉ', D.ngay_con(het(10)) == 10 and D.ngay_con(het(-3)) < 0 and D.ngay_con('lạ') is None)
    ok('robots: chặn hết, chặn riêng, không chặn', len(D.chan_bot('User-agent: *\nDisallow: /')) == 5 and D.chan_bot('User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: *\nDisallow: /wp-admin/') == ['ClaudeBot'] and D.chan_bot('') == [])
    ok('trang hỏng mã vẫn đọc được', D.soi('<h1><title>a<img><img alt="">' + '<' * 1000)[1] and D.soi('')[0] == '')


def _noi(t):
    return t.ql.post('dv/web/noi', dia_chi='https://' + MAY, tai_khoan=TK, khoa=KHOA, mat_khau=t.mk)


def _cho_do(t):
    het = time.time() + 40
    while time.time() < het:
        d = t.ql.get('dv/web/do')[1]
        if not d['dang']:
            return d
        time.sleep(.1)
    return {}


def _do(t, g, ok):
    ql, a = t.ql, t.s1
    _noi(t)
    g.goi.clear()
    ok('nhân viên không bấm đo được', a.post('dv/web/do')[0] == 403)
    r = [ql.post('dv/web/do')[0], ql.post('dv/web/do')[0]]
    ok('một lúc chỉ một lượt đo', r == [200, 409], r)
    d = _cho_do(t)
    m = d['moi']
    tr = {v['duong']: [e['ma'] for e in v['loi']] for v in m['trang']}
    ok('đo đủ trang của đúng website, trang nào lỗi gì', set(tr) == {'/', '/dich-vu/', '/mat/'} and tr['/'] == [] and tr['/mat/'] == ['khong_mo'] and set(tr['/dich-vu/']) == {'nang', 'h1_nhieu', 'tieu_de', 'mo_ta', 'anh_mo_ta', 'cau_truc', 'anh_nang'}, tr)
    v = {x['ma']: x for x in m['viec']}
    ok('việc cần làm có mức, số lượng, phòng nào', (v['anh_nang']['so'], v['anh_nang']['muc'], v['anh_nang']['nguoi']) == (1, 'cam', 'Phòng Công nghệ') and v['mo_ta']['nguoi'] == 'Phòng Marketing' and v['chan_bot']['so'] == 1 and v['so_do']['muc'] == 'xanh' and 'chung_chi' not in v, v)
    ok('điểm từ 0 tới 100', set(m['diem']) == {'toc_do', 'seo', 'ai', 'truy_cap'} and all(0 <= n <= 100 for n in m['diem'].values()) and m['diem']['truy_cap'] == 67, m['diem'])
    ok('chỉ đọc, không kèm khóa, không sang nơi khác', g.goi and all(x[0] == 'GET' and x[4] is None and x[5] == MAY for x in g.goi), g.goi)
    ok('màn chính có lần đo mới nhất', ql.get('dv/web')[1]['do'] == m)
    g.trang.clear()
    ql.post('dv/web/do')
    d = _cho_do(t)
    ok('trang chết: vẫn xong, điểm truy cập 0, phần không đo được để trống', d['moi']['diem'] == dict(toc_do=None, seo=None, ai=None, truy_cap=0) and [v['ma'] for v in d['moi']['viec']] == ['khong_mo'] and len(d['cu']) == 1, d)
    g.hong = {('GET', '/'): 'dut_truoc'}
    ql.post('dv/web/do')
    d = _cho_do(t)
    ok('không nối được: vẫn xong, không báo lỗi máy', d['moi']['diem']['truy_cap'] == 0 and d['loi'] == '' and d['moi']['trang'][0]['ms'] is None, d)
    g.hong = {('GET', '/'): 'chuyen'}
    ql.post('dv/web/do')
    ok('website chuyển sang tên miền khác thì không tính là trang của mình', [e['ma'] for e in _cho_do(t)['moi']['trang'][0]['loi']] == ['khong_mo'])
    g.hong = {}


def _mau_sai(mau):
    """Việc viết sai dạng trong tệp kế hoạch mẫu, rỗng là đúng."""
    ds = [v for d in mau for v in d['viec']]
    return [v.get('ma') for v in ds if set(v) != {'ma', 'ten', 'nguoi', 'cach', 'xong_khi', 'can_duyet'} or not all(v[k] for k in ('ma', 'ten', 'nguoi', 'cach', 'xong_khi')) or len(v['ten']) > 160 or len(v['xong_khi']) > 1000] + ([] if len({v['ma'] for v in ds}) == len(ds) else ['trùng mã'])


def _ke_hoach(t, ok):
    from crm import dv_web_kh
    ql, a = t.ql, t.s1
    ok('tệp kế hoạch mẫu đúng dạng, sáu đợt', not _mau_sai(dv_web_kh.mau()) and len(dv_web_kh.mau()) == 6, _mau_sai(dv_web_kh.mau()))
    d = ql.get('dv/web/ke-hoach')[1]['dot']
    ma = [v['ma'] for x in d for v in x['viec']]
    ok('xem kế hoạch: chưa có việc nào', len(ma) >= 30 and not any(v['da_co'] for x in d for v in x['viec']) and ql.get('dv/web')[1]['ke_hoach'] == dict(tong=len(ma), da_co=0, xong=0, chua_giao=0, tre=0))
    ok('nhân viên không nạp được', a.post('dv/web/ke-hoach', ma=ma[:1])[0] == 403)
    ok('mã lạ, sai dạng bị chặn', [ql.post('dv/web/ke-hoach', ma=m)[0] for m in (['la'], [], 'sao-luu', [1], None, [['x']])] == [400] * 6)
    n, gd = t.sql('SELECT COUNT(*) FROM dv_hm')[0][0], t.sql('SELECT COUNT(*) FROM dv_gd')[0][0]
    ok('nạp vài việc', ql.post('dv/web/ke-hoach', ma=ma[:2] + ma[:1])[1] == {'so': 2} and t.sql('SELECT COUNT(*) FROM dv_hm')[0][0] == n + 2)
    ok('nạp hết: việc đã có thì bỏ qua', ql.post('dv/web/ke-hoach', ma=ma)[1] == {'so': len(ma) - 2})
    ok('nạp lần hai không sinh trùng', ql.post('dv/web/ke-hoach', ma=ma)[1] == {'so': 0} and t.sql('SELECT COUNT(*) FROM dv_hm')[0][0] == n + len(ma) and t.sql('SELECT COUNT(*) FROM dv_gd')[0][0] == gd + 6)
    h = t.sql("SELECT h.id,h.mo_ta,h.xong_khi,h.nhom,h.khach_duyet,h.lam_id FROM dv_hm h JOIN dv_web_kh k ON k.doi_id=h.id WHERE k.ma='cap-nhat'")[0]
    ok('hạng mục có người, cách làm, thế nào là xong, cần duyệt', 'Phòng Công nghệ' in h[1] and 'chủ dự án duyệt' in h[1] and h[2] and h[3:] == ('Website', 0, None), h)
    # Nạp rồi chưa phải là làm: màn phải nói đúng tình trạng thật của từng việc, không được báo như đã xong
    so = lambda: ql.get('dv/web')[1]['ke_hoach']
    mot = lambda m: next(v for x in ql.get('dv/web/ke-hoach')[1]['dot'] for v in x['viec'] if v['ma'] == m)
    ok('vừa nạp: chưa việc nào xong, tất cả chưa giao ai', so() == dict(tong=len(ma), da_co=len(ma), xong=0, chua_giao=len(ma), tre=0) and mot('cap-nhat')['buoc'] == 'chua', so())
    ids = [t.sql('SELECT doi_id FROM dv_web_kh WHERE ma=?', m)[0][0] for m in ma[:3]]
    lam = t.sql('SELECT id FROM users WHERE active=1 LIMIT 1')[0][0]
    t.sql("UPDATE dv_hm SET lam_id=?, han='2020-01-01' WHERE id=?", lam, ids[0])
    t.sql('UPDATE dv_hm SET lam_id=?, tt=1 WHERE id=?', lam, ids[1])
    t.sql("UPDATE dv_hm SET lam_ngoai='Đội ngoài', tt=3 WHERE id=?", ids[2])
    ok('giao người, quá hạn, chờ duyệt, xong: đếm đúng', so() == dict(tong=len(ma), da_co=len(ma), xong=1, chua_giao=len(ma) - 3, tre=1), so())
    ok('từng việc ghi đúng bước', [(mot(m)['buoc'], mot(m)['tre']) for m in ma[:3]] == [('lam', True), ('duyet', False), ('xong', False)], [mot(m) for m in ma[:3]])
    ql.post('dv/hm/bo', id=h[0])
    ok('bỏ hạng mục thì thêm lại được đúng một', ql.get('dv/web')[1]['ke_hoach']['da_co'] == len(ma) - 1 and ql.post('dv/web/ke-hoach', ma=ma)[1] == {'so': 1})


def _mau(t, g, ok):
    """Kho mẫu: xem được, không đụng khóa, không gọi website thật."""
    ql, M = t.ql, {'X-Mau': '1'}
    ql.post('dv/mau')
    g.goi.clear()
    d = ql.goi('GET', '/api/dv/web', dau=M)
    if not (d[0] == 200 and not d[1]['noi']['co']):
        return ok('kho mẫu không thấy kết nối thật', False, d)
    kq = [ql.goi('POST', '/api/dv/web/' + p, dict(dia_chi='https://' + MAY, tai_khoan=TK, khoa=KHOA, mat_khau=t.mk, id=1, viec='dang'), dau=M)[0] for p in ('noi', 'thu', 'bo', 'do', 'dua')]
    ok('kho mẫu: không nối, không đo, không đưa bài, khóa thật còn nguyên', kq == [403] * 5 and not g.goi and ql.get('dv/web')[1]['noi']['co'], kq)
    ok('kho mẫu: danh sách, kế hoạch vẫn mở', all(ql.goi('GET', '/api/dv/web/' + p, dau=M)[0] == 200 for p in ('ds', 'do', 'ke-hoach', 'chuyen-muc')))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
