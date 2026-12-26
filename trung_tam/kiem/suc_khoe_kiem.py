"""Kiểm Sức khỏe hệ thống: đo đúng, tính mốc 95%, đếm dấu hiệu dò phá, soi bản sao lưu hỏng, chỉ Chủ hệ thống xem được. Chạy: python -X utf8 -B trung_tam/kiem/suc_khoe_kiem.py"""
import json
import os
import shutil
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import suc_khoe as sk  # noqa: E402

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
    m.kt('bộ nhớ đo có trần dù bị dò nhiều nơi', len(sk._duong) <= sk.TOI_DA and len(sk._an_ninh) <= sk.TOI_DA + 1, (len(sk._duong), len(sk._an_ninh)))
    m.kt('quá trần vẫn đếm đủ lượt dò', sum(sk._an_ninh.values()) == sk.TOI_DA + 200, sum(sk._an_ninh.values()))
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
    dem = {r['loai']: r['lan'] for r in kq['la']}
    m.kt('đếm sai mật khẩu và lượt bị chặn', dem.get('sai_mk') == 8 and dem.get('bi_chan') == 1, dem)
    m.kt('đếm dò đường dẫn lạ', dem.get('do_duong') == 3, dem)
    m.kt('đếm gọi chức năng không được phép', dem.get('cam') == 1, dem)
    m.kt('có lượt đo của Trung tâm', any(r['ma'] == 'trung-tam' and r['lan'] for r in kq['duong']), kq['duong'][:3])
    m.kt('không giữ tham số, số điện thoại trên đường dẫn', '0912' not in json.dumps(kq) and 'tim=' not in json.dumps(kq))
    muc = {k['ten']: k for k in kq['kiem']}
    m.kt('có người bị chặn thì báo Dò mật khẩu', muc['Dò mật khẩu']['muc'] == 'canh', muc['Dò mật khẩu'])
    m.kt('chưa có bản sao ngoài máy chủ thì báo nguy', muc['Bản sao để ngoài máy chủ']['muc'] == 'nguy')
    m.kt('mục nguy, cảnh báo đều có cách làm', all(k['lam'] for k in kq['kiem'] if k['muc'] != 'tot'), [k for k in kq['kiem'] if k['muc'] != 'tot'])
    for t in ('hr', 'gd', 'a'):
        n = m.nguoi(t)
        m.kt(f'{t} không xem, không bấm kiểm được', n.get('/tt/api/suc-khoe')[0] == 403 and n.post('/tt/api/suc-khoe/kiem')[0] == 403)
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
