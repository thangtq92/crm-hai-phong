"""Kiểm thẻ xem trước link trong Chat nội bộ: link ngoài qua máy giả, link của CRM lấy tại chỗ, quyền xem ảnh, không làm chậm gửi tin, giới hạn, nhớ kết quả. Dữ liệu bịa.
Phần chống gọi vào mạng nội bộ kiểm riêng ở tai_ngoai_kiem.py. Chạy: python -X utf8 -B trung_tam/kiem/trao_doi_link_kiem.py"""
import os
import re
import secrets
import sqlite3
import sys
import time

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tin_gia as G  # noqa: E402

web = G.Bao()
os.environ['HP_TIN_GIA'] = str(web.cong)
from ns_chung import GOC, May  # noqa: E402

T = '/tt/api/tc/'
H = {'Content-Type': 'text/html; charset=utf-8'}
PNG = G.png(600, 315, (20, 120, 90))


def trang(dau, ma=200, kieu=H):
    return ma, kieu, f'<!doctype html><html><head>{dau}</head><body><p>than</p></body></html>'.encode()


def og(tieu, mo='', anh=''):
    return trang(f'<title>khac</title><meta property="og:title" content="{tieu}"><meta name="description" content="{mo}">' + (f'<meta property="og:image" content="{anh}">' if anh else ''))


def cham(h):
    time.sleep(2)
    d = og('Trang chậm')[2]
    try:
        h.send_response(200)
        h.send_header('Content-Type', 'text/html')
        h.send_header('Content-Length', str(len(d)))
        h.end_headers()
        h.wfile.write(d)
    except OSError:
        pass


web.tra.update({
    ('bai.vn', '/a?x=1'): og('Bài &quot;một&quot; &lt;img src=x onerror=alert(1)&gt;', 'Mô tả &lt;b&gt;ngắn&lt;/b&gt;', '/anh.png'), ('bai.vn', '/anh.png'): (200, {'Content-Type': 'image/png'}, PNG),
    ('bai.vn', '/svg'): og('Ảnh có mã', '', 'https://bai.vn/x.svg'), ('bai.vn', '/x.svg'): (200, {'Content-Type': 'image/svg+xml'}, b'<svg onload=alert(1)>'),
    ('bai.vn', '/gia'): og('Ảnh giả', '', 'https://bai.vn/gia.png'), ('bai.vn', '/gia.png'): (200, {'Content-Type': 'image/png'}, b'<html>khong phai anh'),
    ('bai.vn', '/to'): og('Ảnh nặng', '', 'https://bai.vn/to.png'), ('bai.vn', '/to.png'): (200, {'Content-Type': 'image/png'}, PNG + b'0' * 1_100_000),
    ('bai.vn', '/trong-mang'): og('Ảnh trong mạng', '', 'https://169.254.169.254/a.png'), ('bai.vn', '/sang-trong'): (302, {'Location': 'https://127.0.0.1/quan-tri'}, b''),
    ('bai.vn', '/tep'): (200, {'Content-Type': 'application/pdf'}, b'<title>x</title>'), ('bai.vn', '/trang'): trang('<title>Chỉ tiêu đề</title>'), ('bai.vn', '/khong'): trang(''),
    ('bai.vn', '/dai'): trang('<title>Trang rất dài</title>' + ' ' * 2_000_000), ('bai.vn', '/cham'): cham, ('bai.vn', '/tieng'): (200, {'Content-Type': 'text/html'}, '<head><meta charset="windows-1252"><title>Café</title></head>'.encode('cp1252')),
    ('ngan.vn', '/z'): (302, {'Location': 'https://bai.vn/trang'}, b'')})
web.tra.update({('nhieu.vn', f'/{i}'): og(f'Trang {i}') for i in range(40)})

with May(0) as m:
    kt = m.kt
    chu, a, b, c, la = (m.nguoi(t) for t in ('chu', 'a', 'b', 'c', 'la'))
    P = a.post(T + 'nhom', {'ten': 'Nhóm thử', 'nguoi': [6]})[1]['phong']['id']
    NHA = f'http://127.0.0.1:{m.cong}'

    def sql(lenh, *ts):
        d = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
        try:
            return d.execute(lenh, ts).fetchall()
        finally:
            d.close()

    def gui(u, nd, **k):
        return u.post(T + 'gui', {'p': P, 'nd': nd, 'khoa': secrets.token_hex(8), **k})[1]['tin']

    def xem(u, i, lau=40):
        for _ in range(lau):
            t = next((t for t in u.get(T + f'tin?p={P}')[1]['ds'] if t['id'] == i), {})
            if 'lk' in t:
                break
            time.sleep(.1)
        return t.get('lk')

    def cho_goi(d, lau=40):
        for _ in range(lau):
            if d in web.goi:
                return True
            time.sleep(.1)
        return False

    # ---------- Link ngoài ----------
    tu = b.get(T + 'cho?tu=-1&lau=0')[1]['stt']
    t1 = gui(a, 'Mọi người xem https://bai.vn/a?x=1.')
    kt('gửi xong ngay, thẻ tới sau', 'lk' not in t1 and t1['nd'].endswith('x=1.'), t1)
    k = xem(b, t1['id'])
    kt('thẻ có tiêu đề, mô tả, tên miền, ảnh, cỡ ảnh', k and (k['tieu'], k['mo'], k['may'], k['url'], k['rong'], k['cao']) == ('Bài "một" <img src=x onerror=alert(1)>', 'Mô tả <b>ngắn</b>', 'bai.vn', 'https://bai.vn/a?x=1', 600, 315), k)
    r = b.get(T + f'cho?tu={tu}&lau=0')[1]
    kt('người đang mở phòng nhận được thẻ qua đường báo tức thời', any(t.get('lk') for t in r.get('tin', [])), r)
    kt('ảnh lấy từ máy mình, không có địa chỉ ảnh ngoài', re.fullmatch(r'/tt/api/tc/link-anh\?ma=[0-9a-f]{24}', k['anh']) and b.get(k['anh']) == (200, PNG) and b.td['content-type'] == 'image/png' and 'nosniff' in b.td['x-content-type-options'], k['anh'])
    kt('chỉ người trong phòng xem được ảnh', [u.get(k['anh'])[0] for u in (c, la, chu)] == [404] * 3 and [a.get(T + 'link-anh?ma=' + v)[0] for v in ('', 'f' * 24, '../crm.db', '/etc/passwd')] == [404] * 4)
    so = len(web.goi)
    t2 = gui(b, 'Nhắc lại https://bai.vn/a?x=1#doan-2')
    kt('link vừa có người gửi: thẻ có ngay, không tải lại', t2.get('lk', {}).get('tieu') == k['tieu'] and len(web.goi) == so, t2)
    kt('hai link một tin: một thẻ của link đầu', xem(a, gui(a, 'https://bai.vn/trang và https://bai.vn/a?x=1')['id'])['tieu'] == 'Chỉ tiêu đề')
    k = xem(a, gui(a, 'https://ngan.vn/z')['id'])
    kt('link rút gọn: hiện tên miền thật', k['may'] == 'bai.vn', k)
    kt('trang dài lấy phần đầu; bộ mã khác đọc đúng', xem(a, gui(a, 'https://bai.vn/dai')['id'])['tieu'] == 'Trang rất dài' and xem(a, gui(a, 'https://bai.vn/tieng')['id'])['tieu'] == 'Café')
    ds = {d: xem(b, gui(b, 'https://bai.vn' + d)['id']) for d in ('/svg', '/gia', '/to', '/trong-mang')}
    kt('ảnh có mã, ảnh giả, ảnh nặng, ảnh ở mạng nội bộ: thẻ không hình', all(v and 'anh' not in v for v in ds.values()), ds)
    hong = [gui(a, 'https://bai.vn' + d) for d in ('/sang-trong', '/tep', '/khong', '/404')]
    kt('trang chuyển vào mạng nội bộ, tệp, trang trống, 404: tin vẫn còn, không có thẻ', cho_goi(('bai.vn', '/404')) and not time.sleep(.3) and all(xem(a, t['id'], 1) is None for t in hong) and all(h in ('bai.vn', 'ngan.vn') for h, _ in web.goi), web.goi)
    so = len(web.goi)
    for v in ('http://bai.vn/trang', 'https://127.0.0.1/x', 'https://169.254.169.254/latest/meta-data', 'https://localhost/x', 'https://u:p@bai.vn/trang', 'https://bai.vn:8443/trang', 'https://[::1]/'):
        gui(b, v)
    time.sleep(.5)
    kt('link http, dãy số, cổng lạ, có mật khẩu: không tải', len(web.goi) == so and all('lk' not in t for t in b.get(T + f'tin?p={P}')[1]['ds'][-7:]), web.goi[so:])

    # ---------- Không làm chậm ----------
    bd = time.monotonic()
    t = gui(a, 'https://bai.vn/cham')
    mat = time.monotonic() - bd
    kt('trang chậm không giữ người gửi', mat < 1 and 'lk' not in t, mat)
    kt('trang chậm về sau vẫn có thẻ', (xem(b, t['id'], 50) or {}).get('tieu') == 'Trang chậm')

    # ---------- Link của CRM ----------
    so = len(web.goi)
    t = gui(a, f'{NHA}/msmile/#khach?id=123&q=0900000000')
    k = t.get('lk')
    kt('link màn trong CRM: chỉ tên màn, không dự án, không số liệu', k and k['tieu'] and k['anh'].startswith('/tt/img/xem-') and not re.search(r'msmile|123|0900', ' '.join((k['tieu'], k['mo'], k['may'], k['anh'])), re.I), k)
    la_ = gui(a, f'{NHA}/khong-co-du-an-nay/#la-lam')['lk']
    kt('đường dẫn lạ: thẻ chung, không cho biết có thật hay không', la_['tieu'] == 'CRM Hải Phong' and la_['anh'].startswith('/tt/img/xem-chung'), la_)
    kt('link dạng /admin/<màn> cũng nhận ra', gui(b, f'{NHA}/admin/so-loi')['lk']['tieu'] == 'Sổ lỗi')
    if os.path.isfile(os.path.join(GOC, 'huong-dan', 'ra', 'trong-crm', 'khach-bi-bo-quen.html')) or os.path.isdir(os.path.join(GOC, 'trung_tam', 'web', 'huong-dan')):
        kt('bài hướng dẫn người xem chưa được mở màn: thẻ chung', gui(b, f'{NHA}/huong-dan/khach-bi-bo-quen.html#xem-danh-sach')['lk']['tieu'] == 'CRM Hải Phong')
        k = gui(b, f'{NHA}/huong-dan/cham-cong.html')['lk']
        kt('bài hướng dẫn: tên bài, mô tả, ảnh lấy tại chỗ', 'Chấm công' in k['tieu'] and k['mo'] and k['anh'].startswith('/huong-dan/') and b.get(k['anh'])[0] == 200 and k['rong'] > 0, k)
        kt('bài không có, đường dẫn lùi thư mục: thẻ chung', [gui(b, f'{NHA}/huong-dan/{d}')['lk']['tieu'] for d in ('khong-co.html', '../../../etc/passwd', '..%2f..%2fcrm.db')] == ['CRM Hải Phong'] * 3)
    kt('link của CRM không gọi ra mạng', len(web.goi) == so, web.goi[so:])

    # ---------- Sửa, chuyển tiếp, thu hồi ----------
    r = a.post(T + 'sua', {'id': t1['id'], 'nd': 'bỏ link'})[1]['tin']
    kt('sửa bỏ link thì thẻ mất, sửa thành link khác thì thẻ đổi', 'lk' not in r and a.post(T + 'sua', {'id': t1['id'], 'nd': 'https://bai.vn/trang'})[1]['tin']['lk']['tieu'] == 'Chỉ tiêu đề')
    R = a.post(T + 'rieng', {'nguoi': 7})[1]['phong']['id']
    a.post(T + 'chuyen', {'id': t2['id'], 'phong': [R]})
    k = c.get(T + f'tin?p={R}')[1]['ds'][-1].get('lk')
    kt('tin chuyển tiếp có thẻ, người nhận xem được ảnh', k and c.get(k['anh'])[0] == 200, k)
    b.post(T + 'thu-hoi', {'id': t2['id']})
    kt('thu hồi thì hết thẻ', not sql('SELECT 1 FROM tc_tin_link WHERE tin_id=?', t2['id']) and 'lk' not in next(t for t in a.get(T + f'tin?p={P}')[1]['ds'] if t['id'] == t2['id']))
    kt('tin việc, tin thường không có thẻ', 'lk' not in gui(a, 'không có link nào'))

    # ---------- Giới hạn, nhớ, dọn, tắt ----------
    so = len(web.goi)
    ds = [gui(c, f'https://nhieu.vn/{i}', p=R) for i in range(16)]  # người chưa gửi link nào
    time.sleep(1.5)
    n = len({g for g in web.goi[so:]})
    kt('gửi link mới dồn dập: tin vẫn gửi đủ, máy chủ chỉ tải có mức', len({t['id'] for t in ds}) == 16 and n == 10, n)
    kt('không dính sang mức gửi tin', c.post(T + 'gui', {'p': R, 'nd': 'vẫn gửi được', 'khoa': secrets.token_hex(8)})[0] == 200)
    sql("UPDATE tc_link SET het='2020-01-01T00:00:00' WHERE url LIKE '%/trang'")
    so = len(web.goi)
    gui(b, 'https://bai.vn/trang')
    kt('hết hạn nhớ mà có người gửi lại thì tải lại', cho_goi(('bai.vn', '/trang')) and any(g == ('bai.vn', '/trang') for g in web.goi[so:]) or not time.sleep(1) and ('bai.vn', '/trang') in web.goi[so:])
    kt('Chủ hệ thống tắt được, người khác thì không', a.post('/tt/api/cai-dat-ht', {'khoa': 'xem_link', 'gia_tri': 0})[0] == 403 and chu.post('/tt/api/cai-dat-ht', {'khoa': 'xem_link', 'gia_tri': 0})[0] == 200)
    so = len(web.goi)
    kt('tắt thì không gọi ra ngoài, tin gửi bình thường', 'lk' not in gui(b, 'https://nhieu.vn/39') and not time.sleep(.5) and len(web.goi) == so)
    kt('không lộ gì cho người ngoài phòng qua tìm kiếm', c.get(T + 'tim?q=bai.vn')[1]['ds'] == [] or all('lk' not in t or t['p'] == R for t in c.get(T + 'tim?q=bai.vn')[1]['ds']))
