"""Trung tâm xóa dữ liệu mẫu (/noi-bo/mau/xoa) và bản sao nén: dữ liệu thật nguyên vẹn, người thật đang dùng hồ sơ mẫu không mất đường vào."""
import gzip
import json
import lzma
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MA = """import os, sys, json; sys.path.insert(0, sys.argv[1])
from crm import core, du_an, noi_bo, sao_luu
du_an.nap_api()
q = json.loads(sys.argv[2])
if q['viec'] == 'nen':
    kq = [sao_luu.doc_ban_sao(q['tep']), [os.path.basename(f) for f in sao_luu.danh_sach()]]
else:
    with core.LOCK:
        db = core.db()
        kq = noi_bo.DUONG[q['viec'], q['duong']](db, q.get('b') or {}, {})
        db.commit()
print(json.dumps(kq))"""


def goi(t, **q):
    p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, ROOT, json.dumps(q)], capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': t.db_path, 'PYTHONUTF8': '1'})
    if p.returncode:
        raise RuntimeError(p.stderr[-1500:])
    return json.loads(p.stdout)


def kiem(t):
    ok, ql = t.ok, t.ql
    that = t.khach(t.s1)
    ok('chưa có mẫu: đếm bằng 0', {k: v for k, v in goi(t, viec='GET', duong='/noi-bo/mau').items() if k not in ('that', 'giu', 'giu_khach', 've_chua_giao')} == dict(khach=0, nv=0, phieu=0, don=0))
    for i in range(1, 4):
        t.sql("INSERT INTO users(name,role,active,mau) VALUES(?,'sale',1,1)", f'Mẫu {i}')
    m1, m2, m3 = (r[0] for r in t.sql('SELECT id FROM users WHERE mau=1 ORDER BY id'))
    t.sql("INSERT INTO customers(name,phone,owner_id,mau,created,updated) VALUES('Khách giả (mẫu)','0000000001',?,1,datetime('now'),datetime('now'))", m1)
    k = t.sql('SELECT MAX(id) FROM customers')[0][0]
    t.sql("INSERT INTO orders(customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,created) VALUES(?,?,0,0,'x','0000000001','x','COD','2026-01-01',datetime('now'))", k, m1)
    t.sql('UPDATE customers SET owner_id=? WHERE id=?', m2, that)
    dem = goi(t, viec='GET', duong='/noi-bo/mau')
    ok('đếm đúng', (dem['khach'], dem['don'], dem['nv']) == (1, 1, 3) and dem['that'] >= 1, dem)
    ok('đường thường không gọi được', ql.goi('POST', '/noi-bo/mau/xoa', {})[0] in (403, 404))

    goi(t, viec='POST', duong='/noi-bo/sao-luu')
    d = os.path.join(os.path.dirname(t.db_path), 'sao-luu')
    ngay = next(f for f in sorted(os.listdir(d), reverse=True) if f.startswith('crm-') and f.endswith('.db.xz'))
    tuan = next(f for f in os.listdir(d) if f.startswith('tuan-'))
    ok('sao lưu trước khi xóa, bản tuần dùng chung tệp với bản ngày', os.path.samefile(os.path.join(d, ngay), os.path.join(d, tuan)))
    cu = [os.path.join(d, f'crm-2020-01-0{i}.db{duoi}') for i, duoi in ((1, ''), (2, '.gz'), (3, '.xz'))]  # bản để nguyên của phần mềm cũ, bản .gz, bản .xz
    with lzma.open(os.path.join(d, ngay)) as a, open(cu[0], 'wb') as b:
        shutil.copyfileobj(a, b)
    for f, nen in ((cu[1], gzip), (cu[2], lzma)):
        with open(cu[0], 'rb') as a, nen.open(f, 'wb') as b:
            shutil.copyfileobj(a, b)
    for f in cu:
        os.utime(f, (0, 1577836800))
    for f in cu:
        kq = goi(t, viec='nen', tep=f)
        ok(f"bản {f.rpartition('.')[2]} đọc được, bản mới nhất đứng đầu", kq[0]['tot'] and kq[0]['khach'] == dem['that'] + 1 and kq[1][0] in (ngay, tuan) and kq[1][-1].startswith('crm-2020'), kq)
    with open(cu[1], 'r+b') as f:
        f.truncate(os.path.getsize(cu[1]) // 2)
    ok('bản nén bị cụt thì báo hỏng, không văng lỗi', goi(t, viec='nen', tep=cu[1])[0]['tot'] is False)
    ok('mở bản nén xong không sót tệp tạm', not [f for f in os.listdir(d) if f.startswith('mo-')])
    for f in cu:
        os.remove(f)

    so = goi(t, viec='POST', duong='/noi-bo/mau/xoa', b={'giu': [m3]})
    ok('trả đúng số đã xóa', (so['khach'], so['don'], so['nv']) == (1, 1, 2), so)
    ok('khách, đơn mẫu hết; khách thật còn, về mục chưa giao', t.sql('SELECT COUNT(*) FROM customers WHERE id=?', k)[0][0] == 0 and t.sql('SELECT COUNT(*) FROM orders WHERE customer_id=?', k)[0][0] == 0
       and t.sql('SELECT owner_id FROM customers WHERE id=?', that)[0][0] is None)
    ok('hồ sơ mẫu có người thật dùng được giữ, hết dấu mẫu', [tuple(r) for r in t.sql('SELECT id,mau FROM users WHERE id IN(?,?,?)', m1, m2, m3)] == [(m3, 0)])
    ok('xóa lần hai không đụng gì', goi(t, viec='POST', duong='/noi-bo/mau/xoa')['khach'] == 0 and t.sql('SELECT COUNT(*) FROM customers WHERE id=?', that)[0][0] == 1)
