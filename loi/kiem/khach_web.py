"""Khách từ landing do Trung tâm gửi sang (/noi-bo/khach-web): khách mới, số đã có, gửi lại, số từ chối, dự án Dịch vụ."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MA = """import sys, json; sys.path.insert(0, sys.argv[1])
from crm import core, du_an, noi_bo
du_an.nap_api()
kq = []
with core.LOCK:
    db = core.db()
    for b in json.loads(sys.argv[2]):
        try:
            kq.append(noi_bo.DUONG['POST', '/noi-bo/khach-web'](db, b, {}))
            db.commit()
        except core.Loi as e:
            db.rollback()
            kq.append({'loi': e.msg, 'ma': e.code})
print(json.dumps(kq))"""


def gui(t, *ds):
    p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, ROOT, json.dumps(ds)], capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': t.db_path, 'PYTHONUTF8': '1'})
    if p.returncode:
        raise RuntimeError(p.stderr[-1500:])
    return json.loads(p.stdout)


def phieu(so, sdt, **k):
    return {'ma_gui': f'kw:{so}', 'ten': 'Khách Landing', 'sdt': sdt, 'nhu_cau': 'Cần tư vấn', 'trang': 'crm.html', 'utm_campaign': 'camp-thu', **k}


def kiem_dv(t):
    kq = gui(t, phieu(1, '0977000001'))[0]
    t.ok('dự án Dịch vụ không nhận khách landing, báo dễ hiểu', kq.get('ma') == 400 and 'Dịch vụ' in kq.get('loi', ''), kq)


def kiem(t):
    from crm import du_an
    if du_an.DV:
        return kiem_dv(t)
    ok, sql = t.ok, t.sql
    dem = lambda bang: sql(f'SELECT COUNT(*) FROM {bang}')[0][0]

    m = gui(t, phieu(1, '+84 977 000 001'))[0]
    k = dict(zip(('ten', 'sdt', 'nguon', 'camp', 'can', 'chu', 'tt'), sql('SELECT name,phone,source,campaign,wish,owner_id,status FROM customers WHERE id=?', m['id'])[0]))
    ok('số chưa có: thêm khách mới, nguồn Landing, chưa giao ai', m['moi'] is True and k == dict(ten='Khách Landing', sdt='0977000001', nguon='Landing', camp='camp-thu', can='Cần tư vấn', chu=None, tt='Data mới'), k)
    ok('khách mới có việc Gọi lần đầu như thêm tay', [tuple(r) for r in sql("SELECT kind,title,owner_id FROM tasks WHERE customer_id=?", m['id'])] == [('goi', 'Gọi lần đầu', None)])
    ds = t.ql.goi('GET', '/api/khach?owner=0')[1]
    ok('hiện ở Khách chưa giao ai', m['id'] in [r['id'] for r in ds['ds']], str(ds)[:200])
    ok('nhân viên bán không thấy khách chưa giao', m['id'] not in [r['id'] for r in t.s1.goi('GET', '/api/khach')[1]['ds']])

    truoc = [dem(b) for b in ('customers', 'activities', 'tasks')]
    ok('gửi lại cùng mã: trả đúng câu lần trước, không ghi thêm', gui(t, phieu(1, '0977000001'), phieu(1, '0977000009')) == [m, m] and [dem(b) for b in ('customers', 'activities', 'tasks')] == truoc)

    cu = t.khach(t.s1, name='Khách Cũ')
    ho_so = tuple(sql('SELECT * FROM customers WHERE id=?', cu)[0])
    so = sql('SELECT phone FROM customers WHERE id=?', cu)[0][0]
    truoc = [dem(b) for b in ('customers', 'activities', 'tasks')]
    kq = gui(t, phieu(2, so, ten='Tên Khác'))[0]
    ok('số đã có: không tạo trùng, chỉ thêm một dòng', kq == {'id': cu, 'moi': False} and [dem(b) for b in ('customers', 'activities', 'tasks')] == [truoc[0], truoc[1] + 1, truoc[2]], kq)
    ok('người phụ trách và cả hồ sơ giữ nguyên', tuple(sql('SELECT * FROM customers WHERE id=?', cu)[0]) == ho_so)
    ls = sql('SELECT type,content,user_id FROM activities WHERE customer_id=? ORDER BY id DESC LIMIT 1', cu)[0]
    ok('dòng ghi chú nói khách cần gì, từ trang nào', ls[0] == 'ghi_chu' and ls[2] is None and all(c in ls[1] for c in ('landing', 'Cần tư vấn', 'crm.html', 'camp-thu')), ls[1])

    sql("INSERT INTO chan_so(phone,created) VALUES('0977000003',datetime('now'))")
    truoc = dem('customers'), dem('khach_web_nhan')
    hong = gui(t, phieu(3, '0977000003'), phieu(4, '12'), phieu(5, '0977000005', ten=' '), phieu(6, '0977000006', ma_gui=''), phieu(7, '0977000007', ma_gui='x' * 61))
    ok('số từng từ chối, số sai, thiếu tên, mã trống hay quá dài: báo rõ, không ghi gì', all(h.get('ma') == 400 for h in hong) and 'từ chối' in hong[0]['loi'] and (dem('customers'), dem('khach_web_nhan')) == truoc, hong)
    ok('lượt bị từ chối sửa xong gửi lại được', gui(t, phieu(4, '0977000004'))[0]['moi'] is True)

    ok('xóa khách rồi gửi lại cùng mã: không tự tạo lại', t.ql.goi('POST', '/api/khach/xoa', {'id': m['id']})[0] == 200 and gui(t, phieu(1, '0977000001')) == [{'id': None, 'moi': True}])
    ok('trình duyệt không gọi được đường này', t.ql.goi('POST', '/noi-bo/khach-web', phieu(8, '0977000008'))[0] in (403, 404))


kiem.dich_vu = True
