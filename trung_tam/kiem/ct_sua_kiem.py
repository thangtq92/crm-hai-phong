"""Kiểm nút Giao Claude sửa ở thẻ Cấu trúc mã: kế hoạch tổng thể duyệt cả gói, giao riêng chỗ đang hỏng, ai được làm, không trùng.
Chạy: python -X utf8 -B trung_tam/kiem/ct_sua_kiem.py"""
import json
import os
import sqlite3
import sys
import time
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

A, D = '/tt/api/cau-truc', '/tt/api/so-yeu-cau/duyet'
with May(8769) as m:
    kt = m.kt
    chu, nv = m.nguoi('chu'), m.nguoi('a')
    han = time.time() + 90
    while chu.get(A)[1].get('cho') and time.time() < han:
        time.sleep(.5)
    d = chu.get(A)[1]
    xem = lambda q, loai, muc: q.get(f'{A}/sua?loai={loai}&muc={quote(muc)}')  # noqa: E731
    KE = A + '/ke-hoach'
    # Dựng một chức năng đang hỏng và chậm: đường của chính màn này
    chu.get('/tt/api/suc-khoe')
    s = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'suc-khoe.db'), timeout=20, isolation_level=None)
    o = [0] * 14
    o[9] = 60
    s.execute('INSERT OR REPLACE INTO duong VALUES(?,?,?,?,?,?,?,?)', (time.strftime('%Y-%m-%dT%H'), 'trung-tam', 'GET /api/cau-truc/ds', 60, 60000, 3000, 4, json.dumps(o)))
    muc = 'tt|suc-khoe'
    han = time.time() + 40
    while not (r := xem(chu, 'cn', muc)[1]).get('viec') and time.time() < han:  # số chạy được nhớ một lúc; máy bận thì bản đọc mã chưa xong, trả câu báo chứ chưa có viec
        time.sleep(1)
    # Một đường hỏng dùng ở nhiều chức năng, một lỗi, một lần báo chậm, một lỗi cũ: số tổng chỉ đếm một lần
    s.execute('INSERT OR REPLACE INTO duong VALUES(?,?,?,?,?,?,?,?)', (time.strftime('%Y-%m-%dT%H'), 'trung-tam', 'GET /api/toi', 60, 600, 30, 16, json.dumps([60] + [0] * 13)))
    s.execute('INSERT OR REPLACE INTO duong VALUES(?,?,?,?,?,?,?,?)', (time.strftime('%Y-%m-%dT%H'), 'trung-tam', 'GET /api/khong-man-nao', 60, 600, 30, 3, json.dumps([60] + [0] * 13)))
    sl = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'so-loi.db'), timeout=20, isolation_level=None)
    for i, muc_, cuoi in ((9001, 'loi', time.strftime('%Y-%m-%dT%H:%M:%S')), (9002, 'cham', time.strftime('%Y-%m-%dT%H:%M:%S')), (9003, 'loi', '2026-01-01T00:00:00')):
        sl.execute("INSERT INTO su_co(id,van,ma,nguon,muc,loai,noi,loi,dau,kem,dau_tien,cuoi,lan,ban,tt) VALUES(?,?,'trung-tam','trinh-duyet',?,'TypeError','Màn suc-khoe','thu','[]','{}',?,?,1,'','moi')", (i, f'thu{i}', muc_, cuoi, cuoi))
    han = time.time() + 40
    while (da := chu.get(A + '/du-an?ma=tt')[1])['tong']['hong'] < 20 and time.time() < han:
        time.sleep(1)
    cn = [f for _, ds in da['nhom'] for f in ds]
    dung = [f for f in cn if 'GET /api/toi' in f['goc']]
    kt('đường hỏng dùng ở nhiều chức năng: tổng chỉ đếm một lần, đường lạ để riêng', len(dung) > 1 and sum(f['hong'] for f in cn) > da['tong']['hong'] == 20 and da['tong']['duong'] == 2 and da['tong']['ngoai']['hong'] == 3, (len(dung), da['tong']))
    sk = next(f for f in cn if f['id'] == 'suc-khoe')
    kt('lỗi phần mềm tách khỏi báo chậm, lỗi lâu không gặp để riêng', (sk['loi'], sk['bao'], da['tong']['loi'], da['tong']['cu']) == (1, 1, 1, 1) and {9001, 9002} <= set(sk['goc']), (sk, da['tong']))
    v = {x['k']: ' '.join(x['cho']) for x in xem(chu, 'cn', muc)[1]['viec']}
    kt('câu giao việc: lỗi và báo chậm nằm ở hai bước khác nhau', 'Lỗi số 9001' in v['cn_loi'] and '9002' not in v['cn_loi'] and 'Mục số 9002' in v['cn_cham'], v)
    sl.execute('DELETE FROM su_co WHERE id>9000')
    s.execute("DELETE FROM duong WHERE duong IN('GET /api/toi','GET /api/khong-man-nao')")
    than = {'loai': 'cn', 'muc': muc, 'hoi': r['hoi'], 'uu': 1}
    kt('nhân viên không xem, không giao, không duyệt được', [nv.get(A + '/sua')[0], nv.post(A + '/sua', than)[0], nv.get(KE)[0], nv.post(KE, {})[0]] == [403] * 4)
    kh = chu.get(KE)[1]
    kt('Chủ hệ thống khác xem được nhưng không giao, không duyệt được', r['giao'] is False and kh['giao'] is False and [chu.post(A + '/sua', than)[0], chu.post(KE, {'dau': kh['dau']})[0]] == [403] * 2)
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    # sổ thật đã có việc xong mang mã nhỏ như YC-1: cho mã ở đây bắt đầu từ số lớn để không trùng
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(900000,'tay:mau','tay','Việc mẫu','loai','2026-01-01T00:00:00')")
    q = m.nguoi('quyetthang')

    # ---------- Kế hoạch tổng thể ----------
    dot = kh['dot']
    kt('các đợt đúng thứ tự, đủ mục tiêu, lý do, điều kiện sang đợt', [x['so'] for x in dot] == sorted(x['so'] for x in dot) and len(dot) >= 4 and all(x['dich'] and x['vi'] and x['qua'] and x['viec'] and x['tep'] for x in dot), [x['ma'] for x in dot])
    phep = {k for k, _ in d['phep']}
    kt('không sót nhóm nào nên sửa ở các thẻ khác', {v['k'] for x in dot for v in x['viec']} == phep and set(d['dot']) >= phep, phep)
    ten = [(x['ma'], t) for x in dot for cum in x['cum'] for t in cum]
    kt('mỗi tệp chỉ nằm một cụm trong một đợt, tệp gốc tách riêng', len(ten) == len(set(ten)) and all(not set(x['goc']) & {t for cum in x['cum'] for t in cum} for x in dot))
    kt('câu giao việc vừa cỡ, nhắc đợt trước và điều kiện xong', all(len(x['chu']) <= 2000 and x['qua'] in x['chu'] for x in dot) and all('Chỉ bắt đầu khi đợt' in x['chu'] for x in dot[1:]), [len(x['chu']) for x in dot])
    kt('tệp quyền, tài khoản thì ghi phải hỏi trước', any('trung_tam/tai_khoan.py' in x['hoi'] for x in dot) and all('Hỏi chủ dự án trước' in x['chu'] for x in dot if x['hoi']))
    kt('đợt đầu chỉ viết phép kiểm nên rủi ro thấp', dot[0]['ma'] == 'luoi' and dot[0]['rui'] == 'thap' and not dot[0]['goc'])
    truoc = q.get(D + '?tt=hang')[1]['tong']
    kt('kế hoạch đã đổi so với bản đang đọc thì không duyệt được', [q.post(KE, {'dau': v})[0] for v in ('cu', None)] == [409] * 2 and q.get(D + '?tt=hang')[1]['tong'] == truoc)
    g = q.post(KE, {'dau': kh['dau']})
    hang = [x for x in q.get(D + '?tt=hang&moi=50')[1]['ds'] if x['id'] in g[1]['ids']]
    kt('duyệt một lần, đủ các đợt vào ngăn Chờ đội nhận, đúng thứ tự', g[0] == 200 and [x['hoi'] for x in hang] == [x['chu'] for x in dot], g)
    kt('duyệt lần nữa thì từ chối, không tạo trùng', q.post(KE, {'dau': kh['dau']})[0] == 409 and q.get(D + '?tt=hang')[1]['tong'] == truoc + len(dot))
    kt('màn biết từng đợt đang ở đâu', {k: v['tt'] for k, v in q.get(KE)[1]['da'].items()} == {x['ma']: 'hang' for x in dot})
    q.post(D, {'viec': 'dat', 'ids': g[1]['ids'], 'tt': 'loai'})
    kt('loại trừ cả gói thì duyệt lại được', q.post(KE, {'dau': kh['dau']})[0] == 200)

    # ---------- Giao riêng: chỉ chỗ đang hỏng, đang chậm ----------
    kt('chức năng hỏng: có bước làm, đúng tệp, rủi ro, thử lại gì', {v['k'] for v in r['viec']} == {'cn_loi', 'cn_cham'} and 'cau_truc.py' in r['viec'][0]['cho'][0] and r['uu'] == 1 and r['vi_rui'] and 'không tái cấu trúc kèm theo' in r['hoi'] and len(r['hoi']) <= 2000, r['viec'])
    kt('cả dự án cũng giao được', xem(q, 'da', 'tt')[1]['viec'] != [])
    la = [xem(q, *x)[0] for x in (('cn', 'tt|x'), ('cn', 'x'), ('da', '../x'), ('phep', 'lap'), ('tep', 'trung_tam/nen.py'), ('o', 'tt/api'))]
    kt('mục lạ thì từ chối; tệp, nhóm, ô không còn đường giao lẻ', la == [404] * 3 + [400] * 3, la)
    g = q.post(A + '/sua', than)
    kt('giao xong có mã, vào thẳng ngăn Chờ đội nhận, báo chưa có khóa đọc', g[0] == 200 and g[1]['khoa_doc'] is False and any(x['id'] == g[1]['id'] for x in q.get(D + '?tt=hang&moi=50')[1]['ds']), g)
    lai = q.post(A + '/sua', than)
    kt('giao lần nữa thì báo mã cũ', lai[0] == 409 and g[1]['ma'] in lai[1]['loi'], lai)
    # Ca thật 02/01/2027: một đường hỏng giao thành bốn việc ở bốn màn. Dựng hai màn cùng chạy qua GET /api/toi
    viec_ = {f"tt|{f['id']}": [c.split(',')[0] for v_ in xem(q, 'cn', f"tt|{f['id']}")[1]['viec'] for c in v_['cho']] for f in dung}
    hai = [k for k, c in viec_.items() if c == ['GET /tt/api/toi']][:2]
    gui_ = lambda mu: q.post(A + '/sua', {'loai': 'cn', 'muc': mu, 'hoi': xem(q, 'cn', mu)[1]['hoi'], 'uu': 1})  # noqa: E731
    mot, hai_ = gui_(hai[0]), gui_(hai[1])
    kt('chỗ hỏng đã nằm trong việc đang mở thì màn khác không giao thành việc thứ hai', mot[0] == 200 and hai_[0] == 409 and mot[1]['ma'] in hai_[1]['loi'], (hai, mot, hai_))
    sys.path.insert(0, GOC)
    from trung_tam import ct_sua as CS  # noqa: E402
    cho_ = lambda d, k='hỏng 2 trong 5 lượt', t='loi/x.py', n=3: f'{d}, {t} dòng {n}: {k}'  # noqa: E731
    trung = lambda cu, moi: bool(CS._dau_cho(moi).search('   Ở: ' + cu))  # noqa: E731
    kt('so chỗ hỏng: cùng đường khác dòng là một; khác phương thức, khác đường, khác kiểu thì không', [trung(a, b) for a, b in ((cho_('GET /api/don'), cho_('GET /api/don', n=9)), (cho_('POST /api/don'), cho_('GET /api/don')), (cho_('GET /api/don-hang'), cho_('GET /api/don')), (cho_('GET /api/don.csv'), cho_('GET /api/don')), (cho_('GET /api/don', 'lúc chậm 3000 ms'), cho_('GET /api/don')), ('Lỗi số 51, x, gặp 1 lần', 'Lỗi số 5, x, gặp 1 lần'), ('Lỗi số 5, x, gặp 1 lần', 'Lỗi số 5, x, gặp 9 lần'))] == [True] + [False] * 5 + [True])
    q.post(D, {'viec': 'dat', 'ids': [mot[1]['id']], 'tt': 'loai'})
    sau = gui_(hai[1])
    kt('việc trước bị loại trừ thì giao được', sau[0] == 200, sau)
    q.post(D, {'viec': 'dat', 'ids': [sau[1]['id']], 'tt': 'loai'})
    kt('màn biết mục nào đã giao', q.get(A + '/sua')[1]['da']['cn:' + muc]['ma'] == g[1]['ma'])
    kt('lấy được lệnh cho Claude', g[1]['ma'] in q.post(D, {'viec': 'gui', 'ids': [g[1]['id']]})[1]['chu'])
    q.post(D, {'viec': 'dat', 'ids': [g[1]['id']], 'tt': 'loai'})
    xau = [q.post(A + '/sua', {**than, **v})[0] for v in ({'uu': 9}, {'uu': '1'}, {'hoi': ''}, {'hoi': 'x' * 2001}, {'loai': None})]
    kt('dữ liệu sai thì từ chối, đúng thì giao lại được', xau == [400] * 5 and q.post(A + '/sua', than)[0] == 200, xau)
