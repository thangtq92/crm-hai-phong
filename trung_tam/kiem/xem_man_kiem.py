"""Kiểm link của từng màn: Zalo, Facebook thấy đúng tên, mô tả, ảnh; Google bị chặn; người ngoài không biết thêm gì về dự án.
Chạy: python -X utf8 -B trung_tam/kiem/xem_man_kiem.py"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import man_hinh  # noqa: E402


def the(kq):
    s = kq.decode('utf-8') if isinstance(kq, bytes) else str(kq)
    return dict(re.findall(r'<meta (?:property|name)="([\w:]+)" content="([^"]*)">', s)) | {'title': (re.findall(r'<title>(.*?)</title>', s) or [''])[0], 'so_title': s.count('<title>')}


def cac_man():
    """Mọi màn khai trong mã giao diện, kể cả màn khai bằng hằng MAN."""
    kq = {}
    for noi in ('loi/web/js', 'trung_tam/web/js', 'du_an/*/web/js'):
        for p in glob.glob(os.path.join(GOC, *noi.split('/'), '*.js')):
            with open(p, encoding='utf-8') as f:
                s = f.read()
            for m in re.finditer(r"App\.page\(\s*(?:'([a-z0-9-]+)'|(MAN)\b)", s):
                k = m[1] or re.search(r"\bMAN = '([a-z0-9-]+)'", s)[1]
                kq[k] = os.path.basename(p)
    return kq


with May(8733) as m:
    la, a, chu = Nguoi(m.cong), m.nguoi('a'), m.nguoi('chu')
    ds = cac_man()
    m.kt('màn nào cũng có tên, mô tả để gửi link', len(ds) > 40 and not set(ds) - set(man_hinh.MAN), sorted(set(ds) - set(man_hinh.MAN)))
    m.kt('không còn dòng thừa của màn đã bỏ', not set(man_hinh.MAN) - set(ds), sorted(set(man_hinh.MAN) - set(ds)))
    mo = [v[1] for v in man_hinh.MAN.values()]
    m.kt('mô tả không trùng nhau, dài vừa phải', len(set(mo)) == len(mo) and all(15 <= len(i) <= 160 for i in mo), [i for i in mo if not 15 <= len(i) <= 160])

    hong = []
    for k, v in man_hinh.MAN.items():
        ma, kq = la.get('/bat-ky/' + k)
        t = the(kq)
        anh = t.get('og:image', '')
        ma2, du = la.get(anh.split(str(m.cong), 1)[-1]) if anh else (0, b'')
        if (ma, t['so_title'], t['og:title'], t['og:description'], ma2, du[:2]) != (200, 1, f'{v[0]} · CRM Hải Phong', v[1], 200, b'\xff\xd8') or f'xem-{k}.jpg?v=' not in anh or 'noindex' not in t['robots'] or len(du) > 150_000:
            hong.append((k, ma, t.get('og:title'), anh, ma2, len(du)))
    m.kt('màn nào gửi link cũng ra đúng tên, mô tả, ảnh dưới 150 KB', not hong, hong[:3])
    for d in ('/', '/admin'):
        ma, kq = la.get(d)
        t = the(kq)
        m.kt(f'trang {d} có tên, mô tả, ảnh', ma == 200 and t['so_title'] == 1 and t.get('og:image') and t.get('description'), t)

    # Người ngoài không dò được dự án nào có thật
    x, y = the(la.get('/an-cung/don')[1]), the(la.get('/khong-co-that/don')[1])
    m.kt('dự án có thật hay không đều trả như nhau', {k: v for k, v in x.items() if k != 'og:url'} == {k: v for k, v in y.items() if k != 'og:url'}, (x, y))
    m.kt('màn không có thì báo không thấy', la.get('/an-cung/khong-co')[0] in (401, 404) and la.get('/tt/don')[0] in (401, 404) and la.get('/noi-bo/don')[0] in (401, 404))
    ma, kq = la.goi('GET', '/an-cung/don', dau={'Host': 'x"><script>alert(1)</script>'})
    m.kt('tên miền giả gửi lên không chèn được gì vào trang', ma == 200 and b'alert(1)' not in kq and 'og:image' not in the(kq), ma)
    m.kt('chỉ xem, không nhận gửi lên', la.post('/an-cung/don')[0] in (401, 403, 404))

    # Đã đăng nhập thì vào thẳng màn, bộ lọc đi theo
    noi = []
    for d in ('/an-cung/don?tt=giao', '/admin/nhan-vien', '/toi/cham-cong'):
        noi.append((chu.get(d)[0], chu.td.get('location')))
    m.kt('đã đăng nhập thì vào thẳng màn', noi == [(302, '/an-cung/#don?tt=giao'), (302, '/admin#nhan-vien'), (302, '/?o=1#cham-cong')], noi)
    a.get('/admin/nhan-vien')
    m.kt('nhân viên thường mở link quản trị vẫn bị chặn ở đích', a.td.get('location') == '/admin#nhan-vien' and a.get('/admin')[0] == 403)
    ma, _ = chu.get('/an-cung/don?x=%0d%0aSet-Cookie:a=b')
    m.kt('bộ lọc lạ không chèn được dòng vào phần trả lời', 'a=b' not in chu.td.get('set-cookie', '') and ma in (302, 400), chu.td)

    # Google
    ma, kq = la.get('/robots.txt')
    r = kq.decode() if isinstance(kq, bytes) else ''
    m.kt('robots.txt cấm máy gom dữ liệu, để Google đọc được lệnh đừng ghi lại', ma == 200 and 'text/plain' in la.td.get('content-type', '') and 'User-agent: GPTBot\nDisallow: /\n' in r and 'User-agent: *\nDisallow: /\n' not in r, r[:200])
    thieu = [d for d in ('/', '/admin', '/an-cung/don', '/robots.txt', '/huong-dan/', '/khong/co/dau', '/tt/api/toi', '/tt/img/logo.png', '/an-cung/') if 'noindex' not in (la.get(d), la.td.get('x-robots-tag', ''))[1]]
    m.kt('mọi đường dẫn đều báo Google đừng ghi lại', not thieu, thieu)
