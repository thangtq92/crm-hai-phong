"""Kiểm tab Cấu trúc mã: đọc đúng dây nối trên một kho nhỏ dựng sẵn, soi đúng chỗ, đúng người xem, không lộ dòng mã, giao việc vào ngăn chờ duyệt.
Chạy: python -X utf8 -B trung_tam/kiem/cau_truc_kiem.py"""
import importlib.util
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

_kh = importlib.util.spec_from_file_location('cau_truc_git', os.path.join(GOC, 'ban-cat', 'cau-truc-git.py'))
CG = importlib.util.module_from_spec(_kh)
_kh.loader.exec_module(CG)
LECH = 20  # số liệu cũ quá chừng này đường thì kế hoạch tái cấu trúc báo thiếu phép kiểm oan. Để lệch ít cho các nhánh khỏi cùng sửa một tệp

DAI = 'def dai():\n' + '    x = 1\n' * 90
TRUNG = 'def tinh(a):\n    b = a + 1\n    c = b * 2\n    d = c - 3\n    e = d + 4\n    f = e * 5\n    g = f - 6\n    return g\n'
KHO = {'loi/crm/core.py': "BANG = 'CREATE TABLE IF NOT EXISTS don(id INTEGER)'\ndef route(*a, **k):\n    return lambda f: f\n",
       'loi/crm/api_don.py': "from .core import route\nfrom . import tinh_don\nG = '/api/don'\n@route('GET', G + '/xem', quyen='don')\ndef xem(x):\n    return tinh_don.lay(x)\n@route('POST', '/api/don/bo')\ndef bo(x):\n    x.d.execute('DELETE FROM don WHERE id=?', (1,))\n",
       'loi/crm/tinh_don.py': "from . import a1\ndef lay(x):\n    from .api_don import bo\n    return x.d.execute('SELECT id FROM don WHERE khach = 1 AND BI_MAT')\n" + TRUNG,
       'loi/crm/a1.py': 'from . import a2\n' + TRUNG, 'loi/crm/a2.py': 'from . import a1\n' + DAI, 'loi/crm/le_loi.py': 'x = 1\n',
       'loi/crm/thua.py': "def thua_that(x):\n    for i in range(3):\n        x.d.execute('SELECT id FROM don WHERE id=?', (i,))\ndef goi_lai():\n    return 'goi_lai'\nSO = goi_lai()\n",
       'loi/web/css/a.css': '.bo-di { color: red }\n.con-dung { color: red }\n.muc-cao { color: red }\n',
       'loi/web/js/kieu.js': "const veKieu = k => `<b class=\"con-dung muc-${k}\">`;\nveKieu('cao');\n",
       'loi/crm/api_goc.py': "from . import kiem_dem\nfrom .core import route\n@route('GET', '/api/kho/mot')\ndef mot(x):\n    pass\n@route('GET', '/api/bc/a/don')\ndef a(x):\n    pass\n@route('GET', '/api/bc/b/don')\ndef b(x):\n    pass\n",
       'loi/web/js/goc.js': "const G = '/api/kho', TOI_DA = 3;\nwindow.KHO = { G, TOI_DA };\nconst man = M => api.get(M.goc + '/don');\nman({ goc: '/api/bc/a' }); man({ goc: '/api/bc/b' });\n",
       'loi/web/js/goc-hai.js': "const G = '/api/khac';\napi.get(`${KHO.G}/mot`);\n",
       'loi/crm/kiem_dem.py': "from . import soi_dem\nsoi_dem.chi_dem_goi()\n", 'loi/crm/soi_dem.py': 'def chi_dem_goi():\n    pass\n', 'loi/kiem_tra.py': 'def bai_kiem():\n    pass\n',
       'du_an/x/api_x.py': 'import da.x_sau as S\nS.lam_x()\n', 'du_an/x/x_sau.py': 'def lam_x():\n    pass\n',
       'loi/web/js/core.js': "const veChung = () => 1;\n" + '// dòng\n' * 320, 'loi/web/js/don.js': "const GOC_DON = '/api/don';\nveChung(); api.get(GOC_DON + '/xem'); // api.get('/api/don/bo')\n"}
with May(8768) as m:
    kt = m.kt
    cu = set(P.doc_git().get('kiem') or ()) ^ set(CG.do_phu())
    kt('số liệu đường nào có phép kiểm còn mới, cũ thì chạy ban-cat/cau-truc-git.py', len(cu) <= LECH, f'lệch {len(cu)} đường: {sorted(cu)[:5]}')
    with tempfile.TemporaryDirectory() as t:
        for ten, chu in KHO.items():
            os.makedirs(os.path.dirname(os.path.join(t, ten)), exist_ok=True)
            with open(os.path.join(t, ten), 'w', encoding='utf-8') as f:
                f.write(chu)
        d = Q.quet([os.path.join(t, 'loi'), os.path.join(t, 'du_an')])
    day = {(a, b, k) for a, b, k, _ in d['day']}
    L = 'loi/crm/'
    kt('dây nạp giữa tệp Python, kể cả nạp trong hàm', {(L + 'api_don.py', L + 'core.py', 'nap'), (L + 'api_don.py', L + 'tinh_don.py', 'nap'), (L + 'tinh_don.py', L + 'api_don.py', 'nap')} <= day, day)
    kt('màn hình gọi đường API qua hằng số', ('loi/web/js/don.js', L + 'api_don.py', 'api') in day)
    kt('màn hình dùng tên của tệp màn khác', ('loi/web/js/don.js', 'loi/web/js/core.js', 'ten') in day)
    kt('phân biệt đọc và ghi bảng', (L + 'tinh_don.py', 'don', 'doc') in day and (L + 'api_don.py', 'don', 'ghi') in day)
    git = {'lan': 20, 'tep': {'loi/web/js/core.js': [15, 2, '2026-12-29']}, 'cap': [[L + 'a1.py', 'loi/web/js/core.js', 9], [L + 'a1.py', L + 'a2.py', 9]]}
    ph, _, truoc = P.phan_tich(d, git)
    ph = {p['k']: p for p in ph}
    ds = {k: [r['tep'] for r in p['ds']] for k, p in ph.items()}
    kt('vòng gọi nhau: chỉ tính lúc nạp, đủ hai tệp', ds['vong'] == [L + 'a1.py'] and ph['vong']['ds'][0]['so'] == 2, ph['vong'])
    kt('nghiệp vụ gọi ngược ra đường API', ds['nguoc'] == [L + 'tinh_don.py'], ph['nguoc'])
    kt('hàm chép giống nhau', ph['trung']['so'] == 1, ph['trung'])
    kt('tệp dài, hàm dài, tệp dài mà sửa liên tục', ds['dai'] == ds['nong'] == ['loi/web/js/core.js'] and ds['ham_dai'] == [L + 'a2.py'], ds)
    kt('đường API không màn nào gọi, lời gọi trong chú thích không tính', [r['ct'] for r in ph['api_thua']['ds']] == ['POST /api/don/bo'], ph['api_thua'])
    kt('tệp không ai gọi', sorted(ds['mo_coi']) == [L + 'le_loi.py', L + 'thua.py'], ds['mo_coi'])
    kt('đường API gọi qua gốc của tệp khác, qua một tên mang hai gốc: không báo thừa', not any(r['tep'] == L + 'api_goc.py' for r in ph['api_thua']['ds']), ph['api_thua'])
    kt('tệp kiem_ chạy thật thì có đọc, kiem_tra.py thì không', L + 'kiem_dem.py' in d['tep'] and 'loi/kiem_tra.py' not in d['tep'] and L + 'soi_dem.py' not in ds['mo_coi'])
    kt('dự án tự nạp tệp của mình qua gói da', ('du_an/x/api_x.py', 'du_an/x/x_sau.py', 'nap') in day and 'du_an/x/x_sau.py' not in ds['mo_coi'], ds['mo_coi'])
    kt('cặp sửa cùng nhau bỏ cặp đã gọi nhau', [(r['tep'], r['ct']) for r in ph['cung']['ds']] == [(L + 'a1.py', 'loi/web/js/core.js')], ph['cung'])
    kt('nên làm trước: tệp dài và hay sửa', truoc[0]['tep'] == 'loi/web/js/core.js' and truoc[0]['sua'] == 15, truoc)
    kt('phép sạch thì ghi Ổn', all((p['so'] == 0) == (p['muc'] == 'tot') for p in ph.values()))
    kt('hàm không nơi nào gọi, hàm có người gọi thì không báo', {'dai', 'thua_that'} <= {r['ct'].split(',')[0] for r in ph['ham_thua']['ds']} and not any(r['ct'].startswith(('lay', 'veChung', 'goi_lai')) for r in ph['ham_thua']['ds']), ph['ham_thua'])
    kt('kiểu giao diện không ai dùng, kiểu ghép lúc chạy không báo', [r['ct'] for r in ph['css_thua']['ds']] == ['bo-di (1)'], ph['css_thua'])
    kt('hỏi dữ liệu trong vòng lặp', ds['lap'] == [L + 'thua.py'] and ph['lap']['ds'][0]['so'] == 1, ph['lap'])
    kt('đường ghi không khai quyền ở cửa', [r['ct'] for r in ph['chi_dang_nhap']['ds']] == ['POST /api/don/bo'], ph['chi_dang_nhap'])
    kt('một đường API đi tới đúng nghiệp vụ và bảng', d['chay']['loi GET /api/don/xem']['qua'] == {L + 'tinh_don.py': 1} and d['chay']['loi GET /api/don/xem']['bang'] == {'don': 'doc'} and d['chay']['loi GET /api/don/xem']['ai'] == 'don', d['chay'])
    kt('mỗi phép soi có vai cần xem', all(p['vai'] and set(p['vai']) <= {k for k, _ in P.VAI} for p in ph.values()))
    kt('không giữ câu lệnh hay dòng mã', 'BI_MAT' not in json.dumps(P.dung(d)))
    with open(P.GIT, encoding='utf-8') as f:
        chu = f.read()
    g = json.loads(chu)
    kt('dữ liệu git chỉ có tên tệp, số lần, ngày', set(g) == {'lan', 'tu', 'den', 'tep', 'cap', 'kiem', 'doi', 'ban'} and '@' not in chu and all(re.fullmatch(r'[\w./-]+', t) and len(v) == 3 for t, v in g['tep'].items()))

    that = Q.quet([os.path.join(GOC, g) for g in ('loi', 'trung_tam', 'du_an')])
    giu, P.GIU = P.GIU, {}
    tho = {k: [(r['tep'], r['ct'].split(', dòng')[0]) for r in p['ds']] for p in P.phan_tich(that, g)[0] if (k := p['k']) in {x[0] for x in giu}}
    P.GIU = giu
    kt('chỗ cố ý giữ: còn đúng là đang bị báo thừa, có lý do', all((t, n) in tho[k] and len(ly) > 20 for (k, t, n), ly in giu.items()), tho)
    kt('kho thật không còn hàm, kiểu, tệp thừa chưa rõ lý do', not [r for p in P.phan_tich(that, g)[0] if p['k'] in ('ham_thua', 'css_thua', 'mo_coi') for r in p['ds']], [(p['k'], p['ds'][:4]) for p in P.phan_tich(that, g)[0] if p['k'] in ('ham_thua', 'css_thua', 'mo_coi')])

    A = '/tt/api/cau-truc'
    q = m.nguoi('chu')
    het = time.time() + 60
    while (r := q.get(A))[1].get('cho') and time.time() < het:
        time.sleep(.5)
    kt('máy chủ tự đọc mã rồi trả số', r[0] == 200 and r[1]['tong']['tep'] > 500 and r[1]['tong']['bang'] > 100, str(r)[:300])
    thieu = [k for k in ('luc', 'vung', 'lop', 'khoi', 'day', 'phep') if not r[1].get(k)]
    kt('đủ phần cho màn hình, không gửi kèm danh sách dài', not thieu and all(len(p) == 2 for p in r[1]['phep']) and len(json.dumps(r[1])) < 30000, (thieu, len(json.dumps(r[1]))))
    kt('tổng ô bằng tổng tệp và bảng', sum(k['tep'] for k in r[1]['khoi']) == r[1]['tong']['tep'] + r[1]['tong']['bang'])
    for ai in ('gd', 'hr', 'a'):
        n = m.nguoi(ai)
        kt(f'{ai} không xem được', all(n.get(A + u)[0] == 403 for u in ('', '/ds', '/phep?k=dai', '/tep?t=loi/crm/core.py', '/du-an', '/chuc-nang?ma=tt&man=suc-khoe', '/vai', '/mang', '/khong-gian')))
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
    from collections import Counter
    da = q.get(A + '/du-an')[1]
    kt('mỗi dự án và Trung tâm đều chọn được', [k for k, _ in da['ds']][-1] == 'tt' and all(q.get(A + '/du-an?ma=' + k)[1]['ma'] == k for k, _ in da['ds']), da['ds'])
    f = [f for _, ds in da['nhom'] for f in ds]
    kt('chức năng có đủ đường đi, không trùng mã', len(f) > 30 and max(Counter(x['id'] for x in f).values()) == 1 and all(x['tt'] in ('loi', 'cham', 'im', 'tot') for x in f), len(f))
    tt = {x['id']: x for _, ds in q.get(A + '/du-an?ma=tt')[1]['nhom'] for x in ds}
    kt('lượt gọi lấy từ số đo thật của chính hệ thống', tt['cau-truc']['goi'] >= 20, tt['cau-truc'])
    don = q.get(A + '/chuc-nang?ma=tt&man=so-yeu-cau')[1]
    kt('đường đi một chức năng: màn, API, nghiệp vụ, bảng', don['man'] and len(don['api']) > 10 and don['nv'] and 'tt:yc_muc' in {b for b, *_ in don['bang']} and all(a['p'].startswith('/tt/api/') for a in don['api']) and don['day'], {k: len(v) for k, v in don.items() if isinstance(v, list)})
    for t in ('css/cau-truc.css', 'js/cau-truc-5d-ve.js', 'js/cau-truc-5d-canh.js', 'js/cau-truc-5d-san.js', 'js/cau-truc-5d.js'):
        kt(f'phần tải khi mở tới: {t}', q.get('/tt/' + t)[0] == 200)
    kt('dự án, chức năng lạ thì từ chối', [q.get(A + u)[0] for u in ('/du-an?ma=../x', '/chuc-nang?ma=tt&man=x', '/khong-gian?ma=x')] == [404] * 3)
    vai = q.get(A + '/vai')[1]
    kt('năm vai, mỗi vai có việc để xem', len(vai['vai']) == 5 and all(sum(k in p['vai'] for p in vai['phep']) >= 5 for k, _ in vai['vai']) and vai['kiem'][0] > 500, vai['kiem'])
    kt('phép soi dựa số chạy thật mở được', q.get(A + '/phep?k=cn_im')[1]['so'] > 10)
    mg = q.get(A + '/mang')[1]
    a, b, *so = max(mg['o'], key=lambda r: sum(r[2:]))
    kt('bảng nối giữa các mảng khớp danh sách khi bấm vào', q.get(A + f'/mang?a={a}&b={b}')[1]['tong'] == sum(so) and sum(mg['tep']) >= r[1]['tong']['tep'], (a, b, so))
    kt('mảng lạ thì báo gọn', [q.get(A + u)[0] for u in ('/mang?a=99&b=1', '/mang?a=x&b=1', '/mang?a=%C2%B2&b=1', '/mang?a=1')] == [400] * 4)
    kg = q.get(A + '/khong-gian?ma=tt')[1]
    n = len(kg['nut'])
    kt('không gian 5D: dây và chức năng trỏ đúng nút, có giới hạn', n > 200 and len(kg['day']) <= 1600 and all(0 <= x[0] < n and 0 <= x[1] < n for x in kg['day']) and all(0 <= i < n for c in kg['cn'] for i in c[6]) and all(0 <= x[2] < len(kg['mang']) and 0 <= x[4] <= 3 for x in kg['nut']) and any(x[3] for x in kg['day']), n)
