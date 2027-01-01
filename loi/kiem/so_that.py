"""Số nộp về Trung tâm không lẫn khách mẫu: kho có cả thật lẫn mẫu thì mọi số gửi đi phải y như kho đã xóa sạch mẫu; kho mới chỉ có mẫu thì nói là chưa có số.
Kèm: ngày hẹn giao ước tính ở màn Đơn hàng dùng đúng số ngày của máy chủ."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOC = os.path.dirname(ROOT)
MA = r"""import sys, json; sys.path.insert(0, sys.argv[1])
from crm import ban_do, core, du_an, mau_kho, noi_bo, rules
du_an.nap_api()
nay, kq = core.hom_nay(), {}
tu = core.cong_ngay(nay, -29)
def hoi(db, ten, **q): return noi_bo.DUONG['GET', '/noi-bo/' + ten](db, {}, {'tu': tu, 'den': nay, 'ngay': nay, **q})
def chup(db):
    core.xoa_nho()
    d = {t: hoi(db, t) for t in ('so-ngay', 'toan-canh', 'quang-cao', 'van-phong', 'thanh-tich', 'bay-ngay', 'ban-do')}
    d['toan-canh'].pop('mau', None); d['ban-do'].pop('luc')  # cờ đang có mẫu và giờ trả lời: không phải số liệu
    return json.loads(json.dumps(d, default=str))
with core.LOCK:
    db = core.db()
    ql = core.chen(db, 'users', dict(name='Quản lý thử', username='ql@thu.vn', role='quanly')); db.commit()
    kq['trong'] = hoi(db, 'so-ngay').get('chi_mau')
    noi_bo.DUONG['POST', '/noi-bo/mau/tao'](db, {'nguoi': ql}, {}); db.commit()
    d, t = hoi(db, 'so-ngay'), hoi(db, 'toan-canh')
    kq['chi_mau'] = [d['chi_mau'], d['nay'], sum(v for o in d['ngay'].values() for v in o.values()), [v for v in t['nay'].values() if v], t['nay']['tien'], t['khach'], t['ton'], [n['ten'] for n in t['nguoi'] if n.get('mau')]]
    kq['don_mau'] = mau_kho.dem(db)['don']
    sale = core.chen(db, 'users', dict(name='Sale thật', username='sale@thu.vn', role='sale'))
    for i in range(3):
        c = core.chen(db, 'customers', dict(name=f'Khách {i}', phone=f'091122233{i}', owner_id=sale, created=nay + 'T08:00:00', updated=nay))
        o = core.chen(db, 'orders', dict(customer_id=c, user_id=sale, subtotal=100000, total=100000, receiver='x', phone='0', address='x', pay='COD', eta=nay, created=nay + 'T08:00:00'))
        core.chen(db, 'activities', dict(customer_id=c, user_id=sale, type='lien_he', content='x', created=nay + 'T08:00:00'))
    core.chen(db, 'tasks', dict(customer_id=c, owner_id=sale, due=core.cong_ngay(nay, -1), kind='goi', title='x', status='cho', created=nay))
    core.chen(db, 'incidents', dict(customer_id=c, user_id=sale, product='x', occurred=nay, severity='Nhẹ', description='x', status='Đang xử lý', created=nay)); db.commit()
    a = chup(db)
    n = a['so-ngay']['ngay'].values()
    kq['lan'] = [sum(o['don_moi'] for o in n), sum(o['doanh_so'] for o in n), sum(o['khach_moi'] for o in n), a['so-ngay']['nay'], a['so-ngay']['chi_mau'], a['toan-canh']['nay']['don'], a['toan-canh']['nay']['tien'], a['toan-canh']['khach']['tong'],
                 [x['ten'] for x in a['toan-canh']['nguoi'] if x.get('tien')]]
    kq['trong_da'] = len(json.dumps(hoi(db, 'ban-do'))) < len(json.dumps(ban_do.du_lieu(db, tu, nay), default=str))
    try: noi_bo.DUONG['POST', '/noi-bo/mau/tao'](db, {'nguoi': ql}, {}); kq['tao'] = 200
    except core.Loi as e: kq['tao'] = e.code
    mau_kho.xoa_het(db); db.commit()
    b = chup(db)
    lech = {}
    def so(x, y, ten):
        if isinstance(x, dict) and isinstance(y, dict):
            for k in {*x, *y}: so(x.get(k), y.get(k), f'{ten}.{k}')
        elif x != y: lech[ten] = (x, y)
    so(a, b, '')
    kq['lech'] = {k: str(v)[:300] for k, v in lech.items()}
    db.execute('UPDATE users SET mau=1 WHERE id=?', (sale,)); db.commit()
    kq['giu'] = [x.get('mau') for x in hoi(db, 'toan-canh')['nguoi'] if x['id'] == sale and x['tien']]
print('KQ' + json.dumps(kq, ensure_ascii=False, default=str))"""


def _doc(*p):
    with open(os.path.join(ROOT, *p), encoding='utf-8') as f:
        return f.read()


def kiem(t):
    ok, tam = t.ok, tempfile.mkdtemp(prefix='so-that-')
    try:
        da = os.path.join(tam, 'thu')
        shutil.copytree(os.path.join(GOC, 'du_an', '_mau'), da)
        p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, ROOT], capture_output=True, text=True, encoding='utf-8', timeout=300, env={**os.environ, 'CRM_DU_AN': da, 'CRM_DB': os.path.join(tam, 'thu.db')})
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    dong = next((d for d in p.stdout.splitlines() if d.startswith('KQ')), None)
    ok('kho thử chạy trọn', dong is not None, p.stderr[-1500:])
    if not dong:
        return
    k = json.loads(dong[2:])
    ok('kho trống thì số là 0 như trước, không báo là chỉ có mẫu', k['trong'] is False, k['trong'])
    ok('chỉ có khách mẫu: báo chi_mau, không nộp số nào, Tổng quan 360 là chưa có', k['chi_mau'] == [True, {}, 0, [], None, None, None, []] and k['don_mau'] > 200, k['chi_mau'])
    ok('3 đơn thật lẫn hàng trăm đơn mẫu: nộp đúng 3', k['lan'][:3] == [3, 300000, 3] and k['lan'][3] == dict(khach_tong=3, khach_kho=0, qua_han=1, su_co_mo=1, chua_giao_ai=0) and k['lan'][4:] == [False, 3, 300000, 3, ['Sale thật']], k['lan'])
    ok('mọi số gửi Trung tâm y như khi đã xóa sạch mẫu', not k['lech'], k['lech'])
    ok('bản đồ trong dự án vẫn thấy đơn mẫu', k['trong_da'])
    ok('đã có khách thật: Trung tâm cũng không tạo mẫu được', k['tao'] == 409, k['tao'])
    ok('người mẫu đang đứng tên đơn thật thì giữ dòng, có dấu mau', k['giu'] == [1], k['giu'])
    js, py = re.search(r"henTam = .*congNgay\(.*, (\d+)\)", _doc('web', 'js', 'don.js')), re.search(r'^HEN_GIAO = (\d+)', _doc('crm', 'nguon', 'pancake.py'), re.M)
    ok('số ngày hẹn giao ước tính ở màn và ở máy chủ là một', js and py and js[1] == py[1], (js, py))
