"""Kiểm Sức khỏe hệ thống: đo đúng, tính mốc 95%, đếm dấu hiệu dò phá, soi bản sao lưu hỏng, chỉ Chủ hệ thống xem được. Chạy: python -X utf8 -B trung_tam/kiem/suc_khoe_kiem.py"""
import glob
import json
import os
import re
import shutil
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import an_ninh, suc_khoe as sk  # noqa: E402

with May(8726) as m:
    # ---------- Phần tính, không cần máy chủ ----------
    o = [0] * (len(sk.MOC) + 1)
    m.kt('chưa có lượt nào thì không có số', sk.phan_vi(o, 95) is None)
    o[0], o[5] = 90, 10  # 90 lượt dưới 25 ms, 10 lượt 400 đến 800 ms
    m.kt('mốc 50% nằm ở ô nhanh', sk.phan_vi(o, 50) <= 25, sk.phan_vi(o, 50))
    m.kt('mốc 95% nằm ở ô chậm', 400 < sk.phan_vi(o, 95) <= 800, sk.phan_vi(o, 95))
    m.kt('mốc 95% không vượt lượt lâu nhất', sk.phan_vi(o, 95, 450) <= 450, sk.phan_vi(o, 95, 450))
    sk._duong.clear()
    for i in range(sk.TOI_DA + 200):
        sk.do('GET', f'/tt/api/la{"a" * (i % 70)}{chr(97 + i % 26)}{chr(97 + i // 26 % 26)}', 200, 5, '1.1.1.1', True)
        sk.do('GET', None, 404, 5, f'10.0.{i // 250}.{i % 250}', False)
    m.kt('bộ nhớ đo có trần dù bị dò nhiều nơi', len(sk._duong) <= sk.TOI_DA and len(an_ninh._dem) <= an_ninh.TOI_DA + 1, (len(sk._duong), len(an_ninh._dem)))
    m.kt('quá trần vẫn đếm đủ lượt dò', sum(an_ninh._dem.values()) == sk.TOI_DA + 200, sum(an_ninh._dem.values()))
    sk.nen.DU_LIEU = m.tam
    may = sk.do_may()
    m.kt('đọc được RAM, ổ đĩa của máy', 0 < may['ram'] <= 100 and 0 < may['dia'] <= 100, may)

    # ---------- Trên máy chủ thật ----------
    chu = m.nguoi('chu')
    la = Nguoi(m.cong)
    for _ in range(9):
        la.post('/tt/api/vao', {'ten_dang_nhap': 'la', 'mat_khau': 'sai-hoan-toan'})
    for d in ('/wp-login.php', '/.env', '/admin.php'):
        la.get(d)
    chu.get('/tt/api/nhat-ky?tim=0912345678')
    m.nguoi('a').get('/tt/api/so-loi')
    ma, kq = chu.get('/tt/api/suc-khoe')
    m.kt('Chủ hệ thống xem được', ma == 200, kq)
    bm = chu.get('/tt/api/cua-vao/hom-nay')[1]
    dem = bm['dem']
    m.kt('đếm sai mật khẩu và lượt bị chặn', dem.get('sai_mk') == 8 and dem.get('bi_chan') == 1, dem)
    m.kt('đếm dò đường dẫn lạ', dem.get('do_duong') == 3, dem)
    m.kt('người đang đăng nhập bị từ chối thì ghi riêng, kèm đường đã gọi, không tính là đáng ngờ', dem['cam_nha'] == 1 and dem['cam'] == 0 and [(d['duong'], d['lan'], d['so_ai']) for d in bm['nha']] == [('GET /tt/api/so-loi', 1, 1)]
         and not any('chưa có quyền' in t for d in bm['dia'] for t in d['loai']), bm)
    m.kt('có lượt đo của Trung tâm', any(r['ma'] == 'trung-tam' and r['lan'] for r in kq['duong']), kq['duong'][:3])
    m.kt('không giữ tham số, số điện thoại trên đường dẫn', '0912' not in json.dumps(kq) and 'tim=' not in json.dumps(kq))
    muc = {k['ten']: k for k in kq['kiem']}
    m.kt('có người bị chặn thì báo Dò mật khẩu', muc['Dò mật khẩu']['muc'] == 'canh', muc['Dò mật khẩu'])
    m.kt('chưa có bản sao ngoài máy chủ thì báo nguy', muc['Bản sao để ngoài máy chủ']['muc'] == 'nguy')
    m.kt('mục nguy, cảnh báo đều có cách làm', all(k['lam'] for k in kq['kiem'] if k['muc'] != 'tot'), [k for k in kq['kiem'] if k['muc'] != 'tot'])
    m.kt('đếm lượt theo loại trả lời và dung lượng gửi đi', kq['gs']['luu'][-1][0] >= 3 and kq['gs']['luu'][-1][2] >= 9 and kq['gs']['luu'][-1][4] > 1000, kq['gs']['luu'][-1])
    ma, gd = m.nguoi('gd').get('/tt/api/suc-khoe')
    m.kt('Lãnh đạo chỉ thấy tổng quan: không địa chỉ mạng, tên chức năng, cấu hình', ma == 200 and gd['kiem'] and not (gd['duong'] or gd['cache'] or gd['thu'] or gd['gs']['nguong'] or gd['gs']['ma'] or gd['ban']) and '127.0.0.1' not in json.dumps(gd), gd)
    m.kt('Lãnh đạo không bấm được gì', all(m.nguoi('gd').post('/tt/api/suc-khoe/' + d, {})[0] == 403 for d in ('kiem', 'cache', 'nhan', 'nguong', 'tang-toc')))
    ma, song = la.get('/healthz')
    m.kt('/healthz trả lời không cần đăng nhập, không lộ gì', ma == 200 and song == {'ok': True}, song)
    m.kt('/healthz không tính vào số đo', not any('healthz' in r['duong'] for r in chu.get('/tt/api/suc-khoe')[1]['duong']))
    ng = {g['khoa']: g for g in kq['gs']['nguong']}
    m.kt('mức cảnh báo có sẵn', (ng['cpu']['canh'], ng['cpu']['nguy'], ng['ssl']['nguy']) == (75, 90, 7), ng.get('cpu'))
    for sai in ({'cpu': [90, 80]}, {'ssl': [5, 10]}, {'cpu': [10, 20]}, {'cpu': ['a', 90]}, {'cpu': [80]}, {'la': [1, 2]}, {'cpu': [True, 90]}):
        m.kt(f'mức sai bị từ chối {sai}', chu.post('/tt/api/suc-khoe/nguong', sai)[0] == 400)
    ma = chu.post('/tt/api/suc-khoe/nguong', {'cpu': [60, 85], 'ssl': [30, 10]})[0]
    ng = {g['khoa']: g for g in chu.get('/tt/api/suc-khoe')[1]['gs']['nguong']}
    m.kt('đổi mức cảnh báo, có ghi nhật ký', ma == 200 and ng['cpu']['canh'] == 60 and ng['ssl']['nguy'] == 10 and 'CPU: 75, 90 thành 60, 85' in json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False))
    m.kt('nhận cảnh báo không có thì 404', chu.post('/tt/api/suc-khoe/nhan', {'id': 9999})[0] == 404)
    for t in ('hr', 'a'):
        n = m.nguoi(t)
        m.kt(f'{t} không xem, không bấm kiểm được', n.get('/tt/api/suc-khoe')[0] == 403 and n.post('/tt/api/suc-khoe/kiem')[0] == 403)
    # Mỗi đường API đều có tên dễ hiểu ở màn này
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'suc-khoe.js'), encoding='utf-8') as f:
        ten_js = set(re.findall(r"[{,]\s*'?([\w-]+)'?: '", re.search(r'const SK_TEN = \{.*?\};', f.read(), re.S)[0]))
    thieu = set()
    for t in glob.glob(os.path.join(GOC, 'trung_tam', '*.py')) + glob.glob(os.path.join(GOC, 'loi', 'crm', '**', '*.py'), recursive=True) + glob.glob(os.path.join(GOC, 'du_an', '*', '*.py')):
        with open(t, encoding='utf-8') as f:
            thieu |= set(re.findall(r"@route\('\w+', '(?:/tt)?/api/([\w-]+)", f.read())) - ten_js
    m.kt('đường nào cũng có tên dễ hiểu', not thieu, sorted(thieu))
    # Bấm ô số mở bảng từng giờ: cộng lại đúng bằng số trên ô, có phân trang, Lãnh đạo không thấy lý do
    import datetime as dt
    gio = lambda n: (dt.datetime.now() - dt.timedelta(hours=n)).isoformat()[:13]  # noqa: E731
    c = sqlite3.connect(glob.glob(os.path.join(m.tam, '**', 'suc-khoe.db'), recursive=True)[0], timeout=9)
    for n in (*range(1, 24), 30, 24 * 40):
        c.execute('INSERT OR REPLACE INTO luu_luong VALUES(?,?,?,?,?,?)', (gio(n), 1000 + n, 10, n % 3, 1, 5000 * n))
    c.executemany('INSERT OR REPLACE INTO an_ninh VALUES(?,?,?,?)', [(gio(2), 'cam_nha', '203.0.113.5', 1), (gio(2), 'cam_nha', '203.0.113.6', 1), (gio(2), 'nuoc_ghi', '203.0.113.5', 7)])
    c.executemany('INSERT OR REPLACE INTO tu_choi VALUES(?,?,?,?)', [(gio(2), 901, 'GET /tt/api/thu-bang', 400), (gio(3), 902, 'GET /tt/api/thu-bang', 500), (gio(24 * 40), 903, 'GET /tt/api/cu', 9)])
    c.commit()
    c.close()
    lay = lambda ai, q: ai.get('/tt/api/suc-khoe/bang?' + q)  # noqa: E731
    luu = chu.get('/tt/api/suc-khoe?ky=1')[1]['gs']['luu']
    ma, kq = lay(chu, 'loai=tot&ky=1&moi=100')
    m.kt('bảng số: mỗi giờ một dòng, mới trước, không lấy giờ ngoài kỳ', ma == 200 and kq['tong'] == len(kq['ds']) == 24 and [r['gio'] for r in kq['ds']] == [gio(n) for n in range(24)], (ma, kq))
    if ma == 200:
        m.kt('bảng số: cộng các giờ đã qua đúng bằng số trên ô', [sum(r[k] for r in kq['ds'][1:]) for k in ('tot', 'tu_choi', 'hong', 'byte')] == [sum(h[0] + h[1] for h in luu[:-1]), *(sum(h[i] for h in luu[:-1]) for i in (2, 3, 4))], luu)
        t2 = lay(chu, 'loai=gui&ky=1&moi=10&trang=2')[1]
        m.kt('bảng số: trang sau nối tiếp trang trước', t2['tong'] == 24 and [r['gio'] for r in t2['ds']] == [gio(n) for n in range(10, 20)], t2)
        r = next((r for r in lay(chu, 'loai=tu_choi&ky=1&moi=100')[1]['ds'] if r['gio'] == gio(2)), {})
        m.kt('bảng số: lý do bị từ chối gộp theo loại, không tính hai lần dấu chỉ ghi lại', r.get('ly_do') == [['Người trong công ty mở phần chưa có quyền', 2]], r)
        cn = lay(chu, 'loai=tu_choi&ky=1&cach=chuc_nang')[1]
        m.kt('bảng số: theo chức năng, nhiều nhất trước, đếm số người', cn['ds'][0] == {'duong': 'GET /tt/api/thu-bang', 'lan': 900, 'nguoi': 2, 'cuoi': gio(2)} and not any('cu' == r['duong'][-2:] for r in cn['ds']), cn)
        gd = lay(m.nguoi('gd'), 'loai=tu_choi&ky=1')
        m.kt('bảng số: Lãnh đạo xem được số, không thấy lý do, chức năng', gd[0] == 200 and gd[1]['ds'] and not any('ly_do' in r for r in gd[1]['ds']) and lay(m.nguoi('gd'), 'loai=tu_choi&cach=chuc_nang')[0] == 403, gd)
        m.kt('bảng số: 7 ngày tính từ đầu ngày, bỏ giờ quá cũ', lay(chu, 'loai=tot&ky=7&moi=100')[1]['tong'] == 25)
        m.kt('bảng số: tham số lạ thì báo lỗi dễ hiểu', [lay(chu, q)[0] for q in ('loai=la', 'loai=tot&ky=9', 'loai=tot&cach=chuc_nang', 'loai=tot&moi=5000', 'loai=tot&trang=0', 'loai=tot&trang=a', '')] == [400] * 7)
    m.kt('bảng số: vai khác 403, chưa đăng nhập 401', [lay(m.nguoi(t), 'loai=tot')[0] for t in ('hr', 'a')] == [403] * 2 and lay(Nguoi(m.cong), 'loai=tot')[0] == 401)
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'suc-khoe.js'), encoding='utf-8') as f:
        m.kt('bảng số: ba ô là nút bấm được', re.findall(r'<button type="button" data-so="(\w+)"', f.read()) == ['tot', 'tu_choi', 'gui'])
    # Phần đầu màn: gộp cảnh báo với mục kiểm cùng chuyện, xếp nặng trước, câu kết luận đúng số việc
    import subprocess
    thu = """const c = (id, khoa, muc, tieu) => ({ id, khoa, muc, tieu, ct: 'ct' + id }), k = (nhom, muc, ten) => ({ nhom, muc, ten, ct: 'x', lam: 'lam ' + ten, man: 'm' });
const v = skGopViec([k('may_chu', 'nguy', 'RAM'), k('bao_mat', 'canh', 'Chặn theo nước'), k('du_lieu', 'tot', 'Sao lưu A')], [c(1, 'ram', 'canh', 'RAM máy chủ đang dùng 95%'), c(2, 'sao-a', 'canh', 'Sao lưu A chưa chạy'), c(3, 'hong-a', 'nguy', 'A: hỏng'), c(4, undefined, 'canh', 'Lạ')]);
console.log(JSON.stringify({ v: v.map(x => [x.muc, x.nhom, x.cb?.id || 0, x.lam]), nguy: skKetLuan(v, [k('a', 'tot', 'b')]), canh: skKetLuan(v.slice(2), []), tot: skKetLuan([], [k('a', 'tot', 'b')]),
  trung: ['canh', 'tot'].map(m => skGopViec([k('du_lieu', 'nguy', 'Sao lưu A'), k('du_lieu', m, 'Sao lưu A 2')], [c(1, 'sao-a2', 'canh', 'Sao lưu A 2 chưa chạy')]).map(x => [x.muc, x.ten])),
  moi: typeof skNguyMoi === 'undefined' ? null : [['nguy', 'CPU 91%'], ['canh', 'CPU 91%']].map(([muc, tieu]) => skNguyMoi([{ muc, tieu, mo: '1' }], [{ muc: 'nguy', mo: '1', tieu: 'CPU 97%' }, { muc: 'canh', mo: '2', tieu: 'RAM' }])) }));"""
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'suc-khoe-viec.js'), encoding='utf-8') as f:
        r = subprocess.run(['node', '-'], input=f.read() + thu, capture_output=True, text=True, encoding='utf-8', timeout=60)
    kq = json.loads(r.stdout) if r.returncode == 0 else {}
    m.kt('đầu màn: gộp một chuyện một dòng, lấy mức nặng hơn, giữ nút nhận việc', kq.get('v') == [['nguy', 'may_chu', 1, 'lam RAM'], ['nguy', 'du_lieu', 3, 'ct3'], ['canh', 'du_lieu', 2, 'ct2'], ['canh', 'van_hanh', 4, 'ct4'], ['canh', 'bao_mat', 0, 'lam Chặn theo nước']], (kq, r.stderr[-300:]))
    m.kt('đầu màn: câu kết luận theo việc nặng nhất', [kq.get(t, [''] * 2)[:2] for t in ('nguy', 'canh', 'tot')] == [['nguy', 'Có 2 việc cần xử lý ngay'], ['canh', 'Hệ thống đang chạy, có 3 việc nên xem'], ['tot', 'Hệ thống đang ổn']], kq)
    m.kt('đầu màn: hai dự án tên bắt đầu giống nhau, việc gấp của dự án này không bị cảnh báo của dự án kia nuốt', kq.get('trung') == [[['nguy', 'Sao lưu A'], ['canh', 'Sao lưu A 2 chưa chạy']]] * 2, kq.get('trung'))
    m.kt('đầu màn: nhận ra cảnh báo gấp mới, kể cả vừa nâng từ nên xem', kq.get('moi') == [False, True], kq.get('moi'))
    # Cải tiến mỗi ngày: hôm qua so với bảy ngày trước
    from trung_tam import cai_tien as ct
    from trung_tam.nen import lui_ngay
    c = sqlite3.connect(glob.glob(os.path.join(m.tam, '**', 'suc-khoe.db'), recursive=True)[0], timeout=9)
    o0 = json.dumps([0] * (len(sk.MOC) + 1))
    for ngay, duong, lan, tb, hong in ((1, 'len', 20, 600, 0), (3, 'len', 40, 200, 0), (1, 'nhanh', 20, 100, 0), (3, 'nhanh', 40, 400, 0), (1, 'hong', 2, 50, 1), (1, 'it', 3, 9000, 0), (1, 'deu', 50, 300, 0), (3, 'deu', 50, 300, 0)):
        c.execute('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', (lui_ngay(ngay)[:10] + 'T10', 'trung-tam', 'GET /api/' + duong, lan, lan * tb, tb, hong, o0))
    c.commit()
    c.close()
    ma, kq = chu.get('/tt/api/suc-khoe/cai-tien')
    m.kt('Cải tiến: xếp chỗ hỏng, chậm lên, tốn nhất', ma == 200 and [(v['duong'][9:], v['loai']) for v in kq['viec']] == [('hong', 'hong'), ('len', 'cham_len'), ('deu', 'ton')], kq)
    m.kt('Cải tiến: nêu chỗ đã nhanh hơn, có số trước và sau', [(v['duong'][9:], v['truoc'], v['tb']) for v in kq['tot']] == [('nhanh', 400, 100)], kq['tot'])
    m.kt('Cải tiến: mở lại lần hai ra đúng như cũ', chu.get('/tt/api/suc-khoe/cai-tien')[1] == kq)
    c = sqlite3.connect(glob.glob(os.path.join(m.tam, '**', 'suc-khoe.db'), recursive=True)[0], timeout=9)
    c.execute("UPDATE duong SET hong=7 WHERE duong='GET /api/hong'")
    c.commit()
    c.close()
    m.kt('Cải tiến: số đo của ngày cũ đổi thì không đưa kết quả đã nhớ', chu.get('/tt/api/suc-khoe/cai-tien')[1]['viec'][0]['hong'] == 7)
    # Gộp theo ngày ngay trong một lượt đọc: phải bằng đúng cách cộng từng giờ, tệp giao diện không lẫn vào
    c = sqlite3.connect(':memory:')
    c.row_factory = sqlite3.Row
    c.executescript(sk.SCHEMA)
    dong = [(f'2026-12-{n:02d}T{g:02d}', ma_, d_, n, n * 10.0, 100.0 + g, g % 2, json.dumps([n, g] + [0] * (len(sk.MOC) - 1))) for n in (1, 2) for g in (8, 9, 10) for ma_ in ('mot', 'hai') for d_ in ('GET /api/x', 'GET /api/hoi_quy', 'GET Tệp giao diện, ảnh')]
    c.executemany('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', dong)
    t10, t13 = sk._toc(c, '2026-12-01', dai=10), sk._toc(c, '2026-12-01')
    api = [d_ for d_ in dong if 'Tệp' not in d_[2]]
    m.kt('số đo theo ngày: đủ lượt, lâu nhất, không tính tệp giao diện', {k: (v['lan'], v['lau'], v['hong']) for k, v in t10['theo_gio'].items()} == {n: (sum(d_[3] for d_ in api if d_[0][:10] == n), 110, sum(d_[6] for d_ in api if d_[0][:10] == n)) for n in ('2026-12-01', '2026-12-02')}, t10['theo_gio'])
    m.kt('số đo theo ngày, theo giờ: các bảng khác y như nhau, tên cũ gộp vào tên mới', all(t10[k] == t13[k] for k in ('lan', 'hong', 'theo_ma', 'duong')) and len(t13['theo_gio']) == 6 and t10['lan'] == sum(d_[3] for d_ in api) and {r['duong'] for r in t10['duong']} == {'GET /api/x', 'GET /api/cham_lai_khach_hang', 'GET Tệp giao diện, ảnh'}, t10)
    c.close()
    m.kt('Cải tiến: chưa có số thì không lỗi', ct.xet({'duong': []}, {'duong': []}) == ([], []))
    m.kt('Cải tiến: chỉ Chủ hệ thống xem', all(m.nguoi(t).get('/tt/api/suc-khoe/cai-tien')[0] == 403 for t in ('gd', 'hr', 'a')))
    # Tăng tốc: chạy nền, không chồng, không đổi dữ liệu
    import time
    truoc = chu.get('/tt/api/nhan-su')[1]
    hai = [chu.post('/tt/api/suc-khoe/tang-toc', {})[0] for _ in range(2)]
    m.kt('Tăng tốc: bấm lần hai liền tay thì bị từ chối', hai[0] == 200 and hai[1] in (409, 429), hai)
    for _ in range(100):
        tt = chu.get('/tt/api/suc-khoe/tang-toc')[1]
        if not tt['dang']:
            break
        time.sleep(.1)
    m.kt('Tăng tốc: Trung tâm xong, có số đo', not tt['dang'] and tt['kq'][0]['ma'] == 'trung-tam' and 'loi' not in tt['kq'][0] and tt['kq'][0]['wal'][1] <= tt['kq'][0]['wal'][0], tt)
    m.kt('Tăng tốc: dữ liệu không đổi', chu.get('/tt/api/nhan-su')[1] == truoc)
    m.kt('Tăng tốc: người khác không xem, không bấm được', all(m.nguoi(t).get('/tt/api/suc-khoe/tang-toc')[0] == 403 and m.nguoi(t).post('/tt/api/suc-khoe/tang-toc', {})[0] == 403 for t in ('gd', 'hr', 'a')))
    m.kt('Tăng tốc: có ghi nhật ký', 'Tăng tốc hệ thống' in json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False))
    # Sa bàn điều hành: đếm đúng, không tự đếm lượt hỏi của mình, giữ quyền xem
    from trung_tam import nhip_song as ns
    nay = int(ns.time.time() // ns.O)
    for d, code, ms in (('/tt/api/toi', 200, 100), ('/tt/api/toi', 500, 300), ('/tt/api/toi', 403, 1), ('/tt/js/a.js', 200, 1), ('/healthz', 200, 1)):
        ns.dem(d, code, ms, 10)
    r = ns._gop(ns._o, nay, nay + 2)
    m.kt('sa bàn: tệp giao diện chỉ tính byte, lượt bị từ chối không kéo thời gian chờ xuống', r == [3, 1, 1, 40, 1, 100], r)
    for i in range(500):
        ns._o.setdefault(i, {})
    ns._o[nay + 1] = {}
    ns._o.pop(nay, None)
    ns.dem('/tt/api/toi', 200, 1, 1)
    m.kt('sa bàn: tủ máy chủ chỉ nhận chuyện của máy, lỗi phần mềm nằm ở dải dưới hình', ns.GAN.get('ram') == ns.GAN.get('tat') == 'may' and not {'loi', 'ssl', 'ma'} & set(ns.GAN), ns.GAN)
    m.kt('sa bàn: ô cũ quá 6 phút bị bỏ, bộ nhớ không phình', len(ns._o) <= ns.SO_O + 14, len(ns._o))
    ns.time.sleep(6)
    n0 = chu.get(ns.DUONG)[1]
    for _ in range(20):
        ma, kq = chu.get(ns.DUONG)
    ns.time.sleep(6)
    ma, kq = chu.get(ns.DUONG)
    m.kt('sa bàn: hỏi liên tục không làm tăng số lượt', ma == 200 and kq['phut'] <= n0['phut'], (n0['phut'], kq.get('phut')))
    m.kt('sa bàn: đủ 60 ô, ba đồng hồ, có Trung tâm và lượt bị từ chối', len(kq['vong']) == 60 and len(kq['may']) == 3 and kq['noi'][0]['ma'] == 'trung-tam' and sum(v[2] for v in kq['vong']) > 0, kq['vong'])
    m.kt('sa bàn: sự kiện không có tên người, địa chỉ mạng', not any(t in json.dumps(kq, ensure_ascii=False) for t in ('127.0.0.1', 'ten_dang_nhap')) and any(t['loai'] == 'mo' for t in kq['tin']) == bool([t for t in kq['tin'] if 'người mở' in t['chu']]))
    ma, gd = m.nguoi('gd').get(ns.DUONG)
    m.kt('sa bàn: Lãnh đạo không thấy dung lượng tệp, ai mở gì, bản đã lên', ma == 200 and not gd['chu'] and all(x['db'] is None and x['sao_byte'] is None for x in gd['noi']) and not any(t['loai'] in ('mo', 'ban') for t in gd['tin']), gd)
    m.kt('sa bàn: vai khác 403, chưa đăng nhập 401', [m.nguoi(t).get(ns.DUONG)[0] for t in ('hr', 'a')] == [403] * 2 and Nguoi(m.cong).get(ns.DUONG)[0] == 401)
    for t in ('js/sa-ban.js', 'js/sa-ban-ve.js', 'js/sa-ban-so.js', 'js/sa-ban-ai.js', 'js/sa-ban-canh.js', 'js/ket-noi-api.js', 'css/sa-ban.css', 'js/pm-ngang.js', 'js/pm-doc.js', *(f'img/phong-{k}{t}' for k in ('ngang', 'doc') for t in ('.webp', '-tot.webp', '-canh.webp', '-nguy.webp', '-cang.webp', '-dem.webp', '-vuon.webp')), *(f'img/phong-{c}-nho.webp' for c in ('goc', 'cang', 'dem', 'vuon'))):
        m.kt(f'sa bàn: người đăng nhập tải được {t}, người lạ thì không', (chu.get('/tt/' + t)[0], Nguoi(m.cong).get('/tt/' + t)[0]) == (200, 401))
    # Kết nối với hệ thống khác
    from trung_tam import ket_noi_api as kn
    g = lambda lan, hong, ms: dict(lan=lan, hong=hong, ms=ms, cot=[[0, 0]] * 23 + [[lan, hong]], tot='', xau=dict(luc='2027-01-01T01:00:00', chu='x') if hong else None, tong=lan)  # noqa: E731
    k = lambda muc, luc, noi=True, goi=None: dict(ma='pancake', ten='POS Cake', viec='', man='dong-bo', the='ket-noi', noi=noi, luc=luc, muc=muc, chu='', ct='', dong=[], goi=goi)  # noqa: E731
    r = kn._gop({'a': [k('tot', '2027-01-01T03:00:00', goi=g(30, 0, 100))], 'b': [k('canh', '2027-01-01T02:00:00', goi=g(10, 2, 500))], 'c': [k('tat', '', False)]})
    m.kt('kết nối: gộp nhiều dự án lấy mức xấu nhất, cộng lượt, chờ trung bình theo lượt', len(r) == 1 and (r[0]['muc'], r[0]['noi'], r[0]['tong_noi'], r[0]['lan'], r[0]['hong'], r[0]['ms'], r[0]['cot'][23], r[0]['luc'][11:13]) == ('canh', 2, 3, 40, 2, 200, [40, 2], '03'), r)
    m.kt('kết nối: đường mở đúng dự án, đúng màn', r[0]['ds'][1]['duong'] == '/b/#dong-bo?the=ket-noi', r[0]['ds'])
    m.kt('kết nối: nhịp có danh sách hệ thống, không có khóa, chưa nối thì không vào mục kiểm', any(h['ma'] == 'drive' for h in kq['api']) and 'refresh_token' not in json.dumps(kq['api']), kq['api'])
    # Lịch sử Golive
    from trung_tam import golive
    mau = '''| Phiên bản | Lên lúc | Nội dung chính | Tên gói |
|---|---|---|---|
| **9.2 (đang chạy)** | 01/01/2027 10:00 | Bản hai | gabc |
| 9.1 | 01/01/2027 09:00 | Bản một | gabd |

---

## 9.2, 01/01/2027 10:00

**Cập nhật**
- Thêm `màn` mới
- Chạy bằng len.sh

**Đã sửa lỗi**
- Hết **treo**

**Lỗi phát hiện, chưa sửa**
- Không có.

**Nguy cơ còn lại**
- chưa thử thật
- Bản quay lại: `/root/truoc-g.tgz`.

**Kiểm:** 12 phép đạt
- không hiện dòng này

## 9.1, 01/01/2027 09:00
- **Cập nhật:** gọn một dòng
- **Đã sửa lỗi:** lỗi cũ

---

## Lỗi nhỏ đang chờ sửa
1. Không phải một bản
'''
    b = golive.doc_chu(mau)
    m.kt('đọc đúng từng bản, từng nhóm, bỏ dòng kỹ thuật', b == [{'so': '9.2', 'luc': '01/01/2027 10:00', 'tom': 'Bản hai', 'moi': ['Thêm màn mới'], 'sua': ['Hết treo'], 'ton': [], 'nguy': ['Chưa thử thật']},
         {'so': '9.1', 'luc': '01/01/2027 09:00', 'tom': 'Bản một', 'moi': ['Gọn một dòng'], 'sua': ['Lỗi cũ'], 'ton': [], 'nguy': []}], b)
    with open(os.path.join(m.tam, 'trung-tam', 'lich-su-golive.md'), 'w', encoding='utf-8') as f:
        f.write(mau)
    ma, kq = chu.get('/tt/api/golive')
    m.kt('Chủ hệ thống xem được lịch sử Golive', ma == 200 and [r['so'] for r in kq['ds']] == ['9.2', '9.1'], kq)
    lap = [dict(so=so, moi=moi, sua=sua, ton=[], nguy=[]) for so, moi, sua in (('3', ['Mới', 'Thêm ô lọc', 'thêm  nút.'], ['Hết treo']), ('2', ['Thêm nút', 'Thêm ô lọc'], ['Hết treo']), ('1', ['Thêm ô lọc'], ['Thêm ô lọc']))]
    m.kt('dòng chép lại từ bản trước chỉ tính ở bản đầu tiên', golive.lan_dau(lap) == [{'moi': [0], 'sua': []}, {'moi': [0], 'sua': [0]}, {'moi': [0], 'sua': [0]}], golive.lan_dau(lap))
    m.kt('màn nhận vị trí dòng lần đầu có', [r['dau'] for r in kq['ds']] == [{'moi': [0], 'sua': [0]}] * 2, kq)
    m.kt('vai khác, chưa đăng nhập không xem được lịch sử', [m.nguoi(t).get('/tt/api/golive')[0] for t in ('hr', 'gd', 'a')] == [403] * 3 and Nguoi(m.cong).get('/tt/api/golive')[0] == 401)
    m.kt('chưa đăng nhập thì 401', Nguoi(m.cong).get('/tt/api/suc-khoe')[0] == 401)
    for ky in ('7', '30'):
        ma, kq = chu.get('/tt/api/suc-khoe?ky=' + ky)
        m.kt(f'xem {ky} ngày', ma == 200 and len(kq['moc']) == int(ky) and kq['lan'][-1] > 0, kq if ma != 200 else kq['lan'])
    m.kt('khoảng thời gian lạ bị từ chối', chu.get('/tt/api/suc-khoe?ky=99999')[0] == 400)

    # Sao lưu: một bản tốt, rồi một bản hỏng
    thu = os.path.join(m.tam, 'thu')
    os.makedirs(os.path.join(thu, 'sao-luu'))
    c = sqlite3.connect(os.path.join(thu, 'crm.db'))
    c.execute('CREATE TABLE a(b)')
    c.executemany('INSERT INTO a VALUES(?)', [('x' * 500,)] * 200)
    c.commit()
    c.close()
    tot = os.path.join(thu, 'sao-luu', 'crm-1.db')
    shutil.copy(os.path.join(thu, 'crm.db'), tot)
    m.kt('bấm Kiểm lại ngay', chu.post('/tt/api/suc-khoe/kiem')[0] == 200)
    kt = {k['ten']: k for k in chu.get('/tt/api/suc-khoe')[1]['kiem']}
    m.kt('bản sao tốt thì báo tốt', kt.get('Sao lưu thu', {}).get('muc') == 'tot', kt.keys())
    with open(tot, 'r+b') as f:
        f.seek(0)
        f.write(b'\0' * 9000)
    chu.post('/tt/api/suc-khoe/kiem')
    kt = {k['ten']: k for k in chu.get('/tt/api/suc-khoe')[1]['kiem']}
    m.kt('bản sao hỏng thì báo nguy', kt.get('Dữ liệu thu', {}).get('muc') == 'nguy', kt.keys())
