"""Kiểm tab Cấu trúc mã: đọc đúng dây nối trên một kho nhỏ dựng sẵn, soi đúng chỗ, đúng người xem, không lộ dòng mã, giao việc vào ngăn chờ duyệt.
Chạy: python -X utf8 -B trung_tam/kiem/cau_truc_kiem.py"""
import json
import os
import re
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, os.path.join(GOC, 'trung_tam'))
import ct_phan_tich as P  # noqa: E402
import ct_quet as Q  # noqa: E402

DAI = 'def dai():\n' + '    x = 1\n' * 90
TRUNG = 'def tinh(a):\n    b = a + 1\n    c = b * 2\n    d = c - 3\n    e = d + 4\n    f = e * 5\n    g = f - 6\n    return g\n'
KHO = {'loi/crm/core.py': "BANG = 'CREATE TABLE IF NOT EXISTS don(id INTEGER)'\ndef route(*a, **k):\n    return lambda f: f\n",
       'loi/crm/api_don.py': "from .core import route\nfrom . import tinh_don\nG = '/api/don'\n@route('GET', G + '/xem', quyen='don')\ndef xem(x):\n    return tinh_don.lay(x)\n@route('POST', '/api/don/bo')\ndef bo(x):\n    x.d.execute('DELETE FROM don WHERE id=?', (1,))\n",
       'loi/crm/tinh_don.py': "from . import a1\ndef lay(x):\n    from .api_don import bo\n    return x.d.execute('SELECT id FROM don WHERE khach = 1 AND BI_MAT')\n" + TRUNG,
       'loi/crm/a1.py': 'from . import a2\n' + TRUNG, 'loi/crm/a2.py': 'from . import a1\n' + DAI, 'loi/crm/le_loi.py': 'x = 1\n',
       'loi/web/js/core.js': "const veChung = () => 1;\n" + '// dòng\n' * 320, 'loi/web/js/don.js': "const GOC_DON = '/api/don';\nveChung(); api.get(GOC_DON + '/xem'); // api.get('/api/don/bo')\n"}
with May(8768) as m:
    kt = m.kt
    with tempfile.TemporaryDirectory() as t:
        for ten, chu in KHO.items():
            os.makedirs(os.path.dirname(os.path.join(t, ten)), exist_ok=True)
            with open(os.path.join(t, ten), 'w', encoding='utf-8') as f:
                f.write(chu)
        d = Q.quet([os.path.join(t, 'loi')])
    day = {(a, b, k) for a, b, k, _ in d['day']}
    L = 'loi/crm/'
    kt('dây nạp giữa tệp Python, kể cả nạp trong hàm', {(L + 'api_don.py', L + 'core.py', 'nap'), (L + 'api_don.py', L + 'tinh_don.py', 'nap'), (L + 'tinh_don.py', L + 'api_don.py', 'nap')} <= day, day)
    kt('màn hình gọi đường API qua hằng số', ('loi/web/js/don.js', L + 'api_don.py', 'api') in day)
    kt('màn hình dùng tên của tệp màn khác', ('loi/web/js/don.js', 'loi/web/js/core.js', 'ten') in day)
    kt('phân biệt đọc và ghi bảng', (L + 'tinh_don.py', 'don', 'doc') in day and (L + 'api_don.py', 'don', 'ghi') in day)
    git = {'lan': 20, 'tep': {'loi/web/js/core.js': [15, 2, '2026-12-29']}, 'cap': [[L + 'a1.py', 'loi/web/js/core.js', 9], [L + 'a1.py', L + 'a2.py', 9]]}
    ph, truoc = P.phan_tich(d, git)
    ph = {p['k']: p for p in ph}
    ds = {k: [r['tep'] for r in p['ds']] for k, p in ph.items()}
    kt('vòng gọi nhau: chỉ tính lúc nạp, đủ hai tệp', ds['vong'] == [L + 'a1.py'] and ph['vong']['ds'][0]['so'] == 2, ph['vong'])
    kt('nghiệp vụ gọi ngược ra đường API', ds['nguoc'] == [L + 'tinh_don.py'], ph['nguoc'])
    kt('hàm chép giống nhau', ph['trung']['so'] == 1, ph['trung'])
    kt('tệp dài, hàm dài, tệp dài mà sửa liên tục', ds['dai'] == ds['nong'] == ['loi/web/js/core.js'] and ds['ham_dai'] == [L + 'a2.py'], ds)
    kt('đường API không màn nào gọi, lời gọi trong chú thích không tính', [r['ct'] for r in ph['api_thua']['ds']] == ['POST /api/don/bo'], ph['api_thua'])
    kt('tệp không ai gọi', ds['mo_coi'] == [L + 'le_loi.py'], ds['mo_coi'])
    kt('cặp sửa cùng nhau bỏ cặp đã gọi nhau', [(r['tep'], r['ct']) for r in ph['cung']['ds']] == [(L + 'a1.py', 'loi/web/js/core.js')], ph['cung'])
    kt('nên làm trước: tệp dài và hay sửa', truoc[0]['tep'] == 'loi/web/js/core.js' and truoc[0]['sua'] == 15, truoc)
    kt('phép sạch thì ghi Ổn', all((p['so'] == 0) == (p['muc'] == 'tot') for p in ph.values()))
    kt('không giữ câu lệnh hay dòng mã', 'BI_MAT' not in json.dumps(P.dung(d)))
    with open(P.GIT, encoding='utf-8') as f:
        chu = f.read()
    g = json.loads(chu)
    kt('dữ liệu git chỉ có tên tệp, số lần, ngày', set(g) == {'lan', 'tu', 'den', 'tep', 'cap'} and '@' not in chu and all(re.fullmatch(r'[\w./-]+', t) and len(v) == 3 for t, v in g['tep'].items()))

    A = '/tt/api/cau-truc'
    q = m.nguoi('chu')
    het = time.time() + 60
    while (r := q.get(A))[1].get('cho') and time.time() < het:
        time.sleep(.5)
    kt('máy chủ tự đọc mã rồi trả số', r[0] == 200 and r[1]['tong']['tep'] > 500 and r[1]['tong']['bang'] > 100, str(r)[:300])
    thieu = [k for k in ('luc', 'vung', 'lop', 'khoi', 'day', 'phep', 'truoc', 'git') if not r[1].get(k)]
    kt('đủ phần cho màn hình, không gửi kèm danh sách dài', not thieu and all('ds' not in p for p in r[1]['phep']) and len(json.dumps(r[1])) < 30000, (thieu, len(json.dumps(r[1]))))
    kt('tổng ô bằng tổng tệp và bảng', sum(k['tep'] for k in r[1]['khoi']) == r[1]['tong']['tep'] + r[1]['tong']['bang'])
    for ai in ('gd', 'hr', 'a'):
        n = m.nguoi(ai)
        kt(f'{ai} không xem được', all(n.get(A + u)[0] == 403 for u in ('', '/ds', '/phep?k=dai', '/tep?t=loi/crm/core.py')))
    ds1, ds2 = q.get(A + '/ds?xep=dong')[1], q.get(A + '/ds?xep=dong&trang=2')[1]
    kt('danh sách chia trang, dài đứng trước', len(ds1['ds']) == 25 == len(ds2['ds']) and ds1['ds'][-1]['dong'] >= ds2['ds'][0]['dong'] and ds1['tong'] == r[1]['tong']['tep'])
    kt('lọc và tìm', all('api_khach' in x['t'] for x in q.get(A + '/ds?tim=api_khach')[1]['ds']) and all('dai' in x['phep'] for x in q.get(A + '/ds?phep=dai')[1]['ds']) and q.get(A + '/ds?lop=bang&vung=loi')[1]['ds'][0]['noi'] > 0)
    kt('trang, cách xếp lạ không làm hỏng', all(q.get(A + '/ds?' + s)[0] == 200 for s in ('trang=-5', 'trang=99999', 'trang=%C2%B2', 'xep=__class__', 'vung=x')))
    x = q.get(A + '/tep?t=loi/crm/core.py')[1]
    kt('một tệp: ai gọi, gọi ai, số lần sửa', len(x['toi']) == 80 and x['noi'] > 100 and x['sua'] > 0 and x['dong'] > 300, {k: x.get(k) for k in ('noi', 'sua', 'dong')})
    kt('tệp ngoài danh sách thì từ chối, không đọc đĩa', all(q.get(A + '/tep?t=' + s)[0] == 404 for s in ('../chay.py', '/etc/passwd', 'loi/crm/khong_co.py', '')))
    kt('phép lạ thì từ chối', q.get(A + '/phep?k=x')[0] == 404 and q.get(A + '/phep?k=dai')[1]['so'] > 10)
    a = time.time()
    for _ in range(20):
        q.get(A)
    kt('mở lại nhanh', time.time() - a < 3, round(time.time() - a, 2))
