"""Kiểm tệp Word, Excel, PDF trong hồ sơ nhân viên và hợp đồng lao động. Chạy: python -X utf8 -B trung_tam/kiem/ns_tep_kiem.py"""
import http.client
import json
import os
import sys
from urllib.parse import quote

from ns_chung import GOC, May

sys.path.insert(0, os.path.join(GOC, 'loi'))
from kiem import dv_tep as F  # noqa: E402

A = '/tt/api/ns/ho-so'


def gui(n, ten, d, loai, id_, dau=None):
    c = http.client.HTTPConnection('127.0.0.1', n.cong, timeout=60)
    c.request('POST', f'{A}/tep?loai={loai}&id={id_}&ten={quote(ten)}', d, {'Cookie': n.ck, 'X-CRM': '1', 'Content-Type': 'application/octet-stream', **(dau or {})})
    r = c.getresponse()
    kq = r.status, json.loads(r.read())
    c.close()
    return kq


with May(8733) as m:
    chu, hr, gd, tn, a, b, la = (m.nguoi(i) for i in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'la'))
    nv, kt = m.nv, m.kt
    mot = lambda ai, i=None: ai.get(f'{A}/mot' + (f'?id={i}' if i else ''))[1]  # noqa: E731
    tai = lambda ai, i: ai.get(f'{A}/tep/tai?id={i}')  # noqa: E731

    # ---------- Hợp đồng lao động ----------
    kt('thêm hợp đồng', hr.post(A + '/hop-dong', {'nv_id': nv['a'], 'loai': 'Xác định thời hạn', 'tu': '2026-01-01', 'den': '2026-12-31'})[0] == 200)
    hd = mot(hr, nv['a'])['hop_dong'][0]
    kt('hợp đồng chưa có tệp', hd['tep'] == [], hd)
    r = gui(hr, 'HĐLĐ An.pdf', F.pdf(chu=b'hd'), 'hd', hd['id'])
    kt('nhân sự tải hợp đồng lên', r[0] == 200, r)
    thd = r[1]['id']
    for ten, d in (('a.docx', F.docx()), ('b.xlsx', F.xlsx()), ('c.doc', F.doc), ('d.xls', F.xls)):
        r = gui(chu, ten, d, 'hd', hd['id'])
        kt(f'nhận {ten}', r[0] == 200, r)
    r = gui(hr, 'HĐLĐ An.pdf', F.pdf(chu=b'hd'), 'hd', hd['id'])
    kt('gửi lại đúng tệp thì không thành hai dòng', r == (200, {'id': thd, 'da_co': True}) and len(mot(hr, nv['a'])['hop_dong'][0]['tep']) == 5, r)
    r = gui(hr, 'nặng.pdf', F.pdf(10 * F.MB + 1), 'hd', hd['id'])
    kt('hơn 10 MB thì từ chối, nói rõ mức', r[0] == 413 and '10 MB' in r[1]['loi'], r)
    kt('đúng 10 MB thì nhận', gui(hr, 'vừa.pdf', F.pdf(10 * F.MB), 'hd', hd['id'])[0] == 200)
    for ten, d, chu_ in (('a.exe', b'MZ', 'Word'), ('a.pdf', b'<html>', 'không phải'), ('a.docx', F.docm(), 'macro'), ('a.xlsx', F.khoa, 'mật khẩu'), ('a.pdf', b'', 'trống')):
        r = gui(hr, ten, d, 'hd', hd['id'])
        kt(f'từ chối {ten}: {chu_}', r[0] == 400 and chu_ in r[1]['loi'], r)
    kt('chính người đó thấy và tải được hợp đồng của mình', [t['id'] for t in mot(a)['hop_dong'][0]['tep']][-1] == thd and tai(a, thd) == (200, F.pdf(chu=b'hd')))
    kt('tải về luôn là tệp đính kèm, không mở trong trang', a.td['content-disposition'].startswith('attachment') and a.td['content-type'].startswith('application/octet-stream') and a.td.get('x-content-type-options') == 'nosniff', a.td)
    for ten, ai in (('trưởng phòng', tn), ('lãnh đạo', gd), ('đồng nghiệp', b), ('người không có hồ sơ', la)):
        kt(f'{ten} không tải được hợp đồng của người khác', tai(ai, thd)[0] == 404)
        kt(f'{ten} không tải lên, không bỏ được', gui(ai, 'x.pdf', F.pdf(), 'hd', hd['id'])[0] == 403 and ai.post(A + '/tep/bo', {'id': thd})[0] == 403)
    kt('chính mình cũng không tự tải lên, không tự bỏ được', gui(a, 'x.pdf', F.pdf(), 'hd', hd['id'])[0] == 403 and a.post(A + '/tep/bo', {'id': thd})[0] == 403)
    kt('chưa đăng nhập thì không tải được', type(a)(m.cong).get(f'{A}/tep/tai?id={thd}')[0] == 401)
    kt('thiếu dấu riêng của CRM thì chặn', gui(hr, 'x.pdf', F.pdf(), 'hd', hd['id'], {'X-CRM': '0'})[0] == 403)

    # ---------- Hồ sơ nhân viên ----------
    r = gui(hr, 'Sơ yếu lý lịch.docx', F.docx('b'), 'nv', nv['a'])
    kt('tải tệp vào hồ sơ', r[0] == 200, r)
    tnv = r[1]['id']
    kt('nhân sự thấy tệp hồ sơ, không lộ mã nội dung', [t['ten'] for t in mot(hr, nv['a'])['tep']] == ['Sơ yếu lý lịch.docx'] and 'ma' not in mot(hr, nv['a'])['tep'][0])
    kt('nhân viên không thấy, không tải được tệp hồ sơ của mình', mot(a)['tep'] is None and tai(a, tnv)[0] == 404)
    kt('trưởng phòng, lãnh đạo không tải được', tai(tn, tnv)[0] == tai(gd, tnv)[0] == 404)
    r = gui(chu, 'Đánh giá.pdf', F.pdf(chu=b'dg'), 'nv', nv['hr'])
    kt('Chủ hệ thống gắn tệp cho Quản trị nhân sự', r[0] == 200, r)
    kt('Quản trị nhân sự không xem, không sửa tệp hồ sơ của chính mình', mot(hr, nv['hr'])['tep'] is None and tai(hr, r[1]['id'])[0] == 404 and gui(hr, 'x.pdf', F.pdf(), 'nv', nv['hr'])[0] == 403 and hr.post(A + '/tep/bo', {'id': r[1]['id']})[0] == 403)
    kt('mã lạ, loại lạ', gui(hr, 'x.pdf', F.pdf(), 'nv', 99999)[0] == 404 and gui(hr, 'x.pdf', F.pdf(), 'la', 1)[0] == 400 and gui(hr, 'x.pdf', F.pdf(), 'hd', 99999)[0] == 404 and tai(hr, 99999)[0] == 404 and tai(hr, 'x')[0] == 400)

    # ---------- Bỏ, kho ----------
    kho = os.path.join(m.tam, 'trung-tam', 'anh', 'tai-lieu')
    so = len(os.listdir(kho))
    kt('tên trên đĩa không lộ gì, không sót tệp tạm', so and all(len(f) == 64 and f.isalnum() for f in os.listdir(kho)), os.listdir(kho))
    kt('không lấy được qua đường ảnh', all(chu.get('/tt/anh?ma=' + quote(i, safe=''))[0] in (400, 404) for i in ('tai-lieu/' + os.listdir(kho)[0], os.listdir(kho)[0], os.listdir(kho)[0][:24])))
    kt('bỏ tệp: hết hiện, không tải được, còn trên đĩa', hr.post(A + '/tep/bo', {'id': tnv})[0] == 200 and mot(hr, nv['a'])['tep'] == [] and tai(hr, tnv)[0] == 404 and len(os.listdir(kho)) == so)
    hr.post(A + '/hop-dong/bo', {'id': hd['id']})
    kt('hợp đồng đã bỏ: nhân viên không tải được nữa, nhân sự còn xem lại được, không thêm được', tai(a, thd)[0] == 404 and tai(hr, thd)[0] == 200 and gui(hr, 'x.pdf', F.pdf(), 'hd', hd['id'])[0] == 404)
