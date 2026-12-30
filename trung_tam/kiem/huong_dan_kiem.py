"""Kiểm trang hướng dẫn trong CRM: phải đăng nhập, nút trên màn mở đúng bài, đường lạ không lấy được tệp ngoài. Chạy: python -X utf8 -B trung_tam/kiem/huong_dan_kiem.py"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

DUNG = os.path.join(GOC, 'huong-dan', 'dung.py')
if os.path.isfile(DUNG) and not os.path.isdir(os.path.join(GOC, 'trung_tam', 'web', 'huong-dan')):  # chạy từ kho mã thì dựng trước; gói đưa lên đã mang sẵn bản dựng
    subprocess.run([sys.executable, '-X', 'utf8', '-B', DUNG], check=True, stdout=subprocess.DEVNULL)
SANG = (301, 302, 303)


def chu(d):
    return d.decode('utf-8') if isinstance(d, bytes) else json.dumps(d, ensure_ascii=False)


with May(8731) as m:
    la, a, sep = Nguoi(m.cong), m.nguoi('a'), m.nguoi('chu')

    for d in ('/huong-dan', '/huong-dan/', '/huong-dan/don-tu.html', '/huong-dan/man/don', '/huong-dan/tim.json', '/huong-dan/man.json'):
        ma, kq = la.get(d)
        m.kt(f'chưa đăng nhập không xem được {d}', ma == 401 and 'class="ben"' not in chu(kq), ma)
    ma, kq = a.get('/huong-dan')
    m.kt('thiếu gạch cuối thì sang đúng mục lục', ma in SANG and a.td.get('location') == '/huong-dan/', (ma, a.td))
    ma, kq = a.get('/huong-dan/')
    trang = chu(kq)
    m.kt('nhân viên thường xem được mục lục, có lối về CRM', ma == 200 and 'class="ve-crm"' in trang, ma)
    m.kt('trang có đủ chặn của CRM', "default-src 'self'" in a.td.get('content-security-policy', '') and a.td.get('x-content-type-options') == 'nosniff', a.td)
    m.kt('trang không cho nơi khác nhớ chung', 'public' not in a.td.get('cache-control', ''), a.td.get('cache-control'))
    a = sep  # từ đây kiểm đủ mọi bài nên dùng Chủ hệ thống; ai đọc được bài nào thì huong_dan_quyen_kiem.py kiểm
    trang = chu(a.get('/huong-dan/')[1])
    ds = sorted(set(re.findall(r'href="([a-z0-9-]+\.html)"', trang)) - {'index.html'})
    hong, anh = [], set()
    for x in ds:
        ma, kq = a.get('/huong-dan/' + x)
        if ma != 200:
            hong.append((x, ma))
        anh |= set(re.findall(r'src="([a-z0-9-]+\.(?:jpg|png|js))"', chu(kq)))
    m.kt('mọi bài trong mục lục mở được', len(ds) > 40 and not hong, (len(ds), hong))
    hong = [x for x in sorted(anh) if a.get('/huong-dan/' + x)[0] != 200]
    m.kt('mọi ảnh, script trong bài tải được', len(anh) > 90 and not hong, (len(anh), hong[:5]))
    a.get('/huong-dan/' + next(x for x in sorted(anh) if x.endswith('.jpg')))
    m.kt('ảnh được trình duyệt nhớ lâu, nhưng chỉ của riêng người đó', 'immutable' in a.td.get('cache-control', '') and 'private' in a.td.get('cache-control', ''), a.td.get('cache-control'))

    m.kt('tệp tìm kiếm đọc được, không bị nén hai lần', isinstance(a.get('/huong-dan/tim.json')[1], list), a.td)
    man, sai = a.get('/huong-dan/man.json')[1], []
    for k, (bai, phan) in man.items():
        ma, _ = a.get('/huong-dan/man/' + k)
        dich = a.td.get('location', '')
        if ma not in SANG or dich != f'/huong-dan/{bai}.html' + (f'#{phan}' if phan else ''):
            sai.append((k, ma, dich))
        elif phan and f'id="{phan}"' not in chu(a.get(dich.partition('#')[0])[1]):
            sai.append((k, 'không có phần', phan))
    m.kt('nút trên từng màn mở đúng bài, đúng phần', len(man) > 60 and not sai, (len(man), sai[:5]))
    a.get('/huong-dan/man/don.the-la')
    m.kt('thẻ chưa có bài riêng thì mở bài của màn', a.td.get('location') == f"/huong-dan/{man['don'][0]}.html" + (f"#{man['don'][1]}" if man['don'][1] else ''), a.td.get('location'))
    for k in ('man-la', '', 'x' * 500, 'https:%2f%2fvi-du.test', '%0d%0aSet-Cookie:a=b', '__proto__'):
        ma, _ = a.get('/huong-dan/man/' + k)
        m.kt(f'mã màn lạ thì về mục lục hoặc bị chặn: {k[:24]}', ma >= 400 or a.td.get('location') == '/huong-dan/' and 'a=b' not in a.td.get('set-cookie', ''), (ma, a.td.get('location')))
    for d in ('khong-co.html', '../nen.py', '..%2fnen.py', '%2e%2e/%2e%2e/chay.py', '..%5cnen.py', 'man.json/', 'index.html%00.jpg', 'da-soat.json', 'muc-luc.json', 'dung.py', '.git', 'C:/Windows/win.ini'):
        ma, kq = a.get('/huong-dan/' + d)
        m.kt(f'đường lạ không lấy được tệp: {d}', ma in (400, 404) and 'import ' not in chu(kq), ma)
    m.kt('chỉ đọc, không nhận gửi lên', sep.post('/huong-dan/')[0] in (400, 403, 404, 405))
