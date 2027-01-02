"""Khách còn đứng tên tài khoản đã khóa: chia lại được ở màn Tài khoản. Dự án giả, số khách bịa trong kho tạm.
Chạy: python -X utf8 -B trung_tam/kiem/chia_khach_khoa_kiem.py"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_du_an import May360  # noqa: E402

N = '/tt/api/nhan-su'
I = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}
with May360(0) as m:
    kt = m.kt
    chu, hr, gd, tn, a, b = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b'))
    noi = lambda ma, nguoi, tk: chu.post(N + '/noi', {'ma': ma, 'nguoi_id': nguoi, 'tai_khoan_id': I[tk]})  # noqa: E731
    vao = lambda ma, tk, vai: chu.post(N + '/du-an', {'id': I[tk], 'ma': ma, 'vai_tro': vai})  # noqa: E731
    assert noi('mot', 2, 'a')[0] == noi('hai', 2, 'a')[0] == 200
    assert vao('mot', 'b', 'sale')[0] == 200, vao('mot', 'b', 'sale')
    ds = lambda ma: {n['id']: n for n in json.load(open(os.path.join(m.tam, ma, 'nguoi.json'), encoding='utf-8'))}  # noqa: E731, SIM115
    nhan = next(n['id'] for n in ds('mot').values() if n['name'] == 'Người b')
    chia = lambda u, tk='a', **g: u.post(N + '/chia-khach', {'id': I[tk], 'giao_cho': g})  # noqa: E731
    kt('tài khoản đang dùng thì không chia ở đây', chia(hr, mot=nhan, hai=0)[0] == 409 and ds('mot')[2]['so_khach'] == 7)
    kt('khóa, để khách lại chia sau', hr.post(N + '/khoa', {'id': I['a'], 'giao_cho': {'mot': 0, 'hai': 0}})[0] == 200 and ds('mot')[2]['so_khach'] == ds('hai')[2]['so_khach'] == 7)
    t = next(x for x in hr.get(N)[1]['ds'] if x['id'] == I['a'])
    kt('màn Tài khoản biết người đã khóa còn giữ bao nhiêu khách', not t['hoat_dong'] and [v['so_khach'] for v in t['du_an']] == [7, 7], t)
    r = hr.get(f"{N}/khach?id={I['a']}")
    kt('đọc được số khách và người nhận của tài khoản đã khóa', r[0] == 200 and [x['so_khach'] for x in r[1]['ds']] == [7, 7] and nhan in [n['id'] for x in r[1]['ds'] if x['ma'] == 'mot' for n in x['nguoi']], r)
    kt('chỉ Chủ hệ thống và Quản trị nhân sự', [chia(u, mot=nhan, hai=0)[0] for u in (gd, tn, b)] == [403] * 3 and type(a)(m.cong).post(N + '/chia-khach', {'id': I['a']})[0] == 401)
    kt('người nhận lạ, chưa chọn đủ, dữ liệu hỏng thì từ chối', [chia(hr, mot=999, hai=0)[0], chia(hr, mot=2, hai=0)[0], chia(hr, mot=nhan)[0], chia(hr, mot='x', hai=0)[0], chia(hr, mot=0, hai=0)[0], hr.post(N + '/chia-khach', {'id': I['a'], 'giao_cho': 'x'})[0], hr.post(N + '/chia-khach', {'id': 'x'})[0], hr.post(N + '/chia-khach', {'id': 9999})[0]]
       == [400, 400, 409, 400, 409, 409, 400, 404])
    kt('bị từ chối thì khách còn nguyên', ds('mot')[2]['so_khach'] == ds('hai')[2]['so_khach'] == 7)
    r = chia(hr, mot=nhan, hai=0)
    kt('chia một dự án, dự án kia để sau', r == (200, {'loi': [], 'con': 7}) and ds('mot')[2]['so_khach'] == 0 and ds('mot')[nhan]['so_khach'] == 7 and ds('hai')[2]['so_khach'] == 7, r)
    kt('người bị khóa vẫn khóa', ds('mot')[2]['active'] == 0 and m.crm('SELECT hoat_dong FROM tai_khoan WHERE id=?', I['a']) == [(0,)])
    kt('chia nốt', chia(hr, hai=1) == (200, {'loi': [], 'con': 0}) and ds('hai')[1]['so_khach'] == 7)
    r = chia(hr, mot=nhan, hai=1)
    kt('bấm lại lần nữa thì báo không còn khách, không chia hai lần', r[0] == 409 and 'không còn khách' in r[1]['loi'] and ds('mot')[nhan]['so_khach'] == 7, r)
    kt('nhật ký ghi số khách, người bị khóa', [x[0] for x in m.crm("SELECT chi_tiet FROM nhat_ky WHERE viec='Chia khách của người đã khóa' ORDER BY id")] == [f'Người a, 7 khách, hồ sơ nhận số {nhan}', 'Người a, 7 khách, hồ sơ nhận số 1'])
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'nhan-su.js'), encoding='utf-8') as f:
        js = f.read()
    kt('hộp tài khoản đã khóa có nút Chia khách, gọi đúng đường', 'data-chia-khach' in js and '/tt/api/nhan-su/chia-khach' in js)
