"""Kiểm Chat nội bộ: nhóm, nhắn riêng, quyền xem, đã nhận, đã xem, chủ đề, icon, chuyển tiếp, ảnh, giao việc, nhắc việc, tin hệ thống, chờ tin tức thời. Dữ liệu bịa.
Chạy: python -X utf8 -B trung_tam/kiem/trao_doi_kiem.py"""
import json
import os
import secrets
import sqlite3
import subprocess
import sys
import threading
import time

os.environ['HP_TB_NHIP'] = '3600'  # nhắc việc gọi tay ở dưới
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

T = '/tt/api/tc/'
JPG = b'\xff\xd8\xff\xe0\0\x10JFIF\0' + b'\0' * 9 + b'\xff\xc0\0\x11\x08\0\x32\0\x64\x03' + b'anh bia' * 20  # 100 x 50
with May(8731) as m:
    kt = m.kt
    chu, hr, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'hr', 'tn', 'a', 'b', 'c', 'la'))
    ID = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}

    def sql(lenh, *ts):
        d = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
        try:
            return d.execute(lenh, ts).fetchall()
        finally:
            d.close()

    def gui(u, p, nd, **k):
        return u.post(T + 'gui', {'p': p, 'nd': nd, 'khoa': secrets.token_hex(8), **k})

    def cho(u, tu, lau=0):
        return u.get(T + f'cho?tu={tu}&lau={lau}')[1]

    def phong(u, p):
        return next((i for i in u.get(T + 'phong')[1]['phong'] if i['id'] == p), None)

    def tai(u, data, q=''):
        import http.client
        h = http.client.HTTPConnection('127.0.0.1', u.cong, timeout=30)
        h.request('POST', T + 'anh' + q, data, {'Cookie': u.ck, 'X-CRM': '1'})
        r = h.getresponse()
        kq = r.status, json.loads(r.read())
        h.close()
        return kq

    # ---------- Tạo, quyền ----------
    d = a.get(T + 'phong')[1]
    kt('mở lần đầu: chưa có phòng, có danh bạ, nhóm chọn nhanh', d['phong'] == [] and sum(not i.get('ai') for i in d['nguoi']) == 8 and all(i.get('nghi') for i in d['nguoi'] if i.get('ai')) and any(i['ten'] == 'Sale' for i in d['nhanh']) and d['toi'] == ID['a'], d)
    kt('danh bạ không lộ tên đăng nhập, vai', not any({'ten_dang_nhap', 'vai_he_thong', 'mk'} & set(i) for i in d['nguoi']))
    ma, kq = a.post(T + 'nhom', {'ten': 'Nhóm thử', 'nguoi': [ID['b'], ID['tn']]})
    P = kq['phong']['id']
    kt('tạo nhóm, người tạo là trưởng nhóm', ma == 200 and kq['phong']['truong'] == 1 and len(kq['phong']['tv']) == 3)
    kt('nhóm không người, tên trống bị từ chối', [a.post(T + 'nhom', i)[0] for i in ({'ten': 'X y', 'nguoi': []}, {'ten': ' ', 'nguoi': [2]}, {'ten': 'X y', 'nguoi': [999]}, {'ten': 'X y', 'nguoi': 'abc'}, {'ten': 'X y', 'nguoi': [{}]})] == [400] * 5)
    R = a.post(T + 'rieng', {'nguoi': ID['b']})[1]['phong']['id']
    kt('nhắn riêng: hai người mở chung một phòng', b.post(T + 'rieng', {'nguoi': ID['a']})[1]['phong']['id'] == R)
    ma, kq = gui(a, P, 'Chào cả nhóm')
    t1 = kq['tin']['id']
    ngoai = [c.get(T + f'tin?p={P}')[0], gui(c, P, 'x')[0], c.get(T + f'chu-de?goc={t1}')[0], c.post(T + 'icon', {'id': t1, 'icon': '👍', 'co': True})[0], c.post(T + 'chuyen', {'id': t1, 'nguoi': [ID['la']]})[0],
             c.post(T + 'xem', {'p': P, 'den': t1})[0], c.post(T + 'viec', {'p': P, 'nd': 'x', 'ai': [ID['a']]})[0], c.post(T + 'viec/xong', {'id': t1, 'xong': True, 'kq': 'Đã làm'})[0], c.post(T + 'nhom/them', {'id': P, 'nguoi': [ID['c']]})[0],
             c.post(T + 'nhom/roi', {'id': P})[0], c.post(T + 'thu-hoi', {'id': t1})[0], c.post(T + 'sua', {'id': t1, 'nd': 'x'})[0], c.get(T + f'tim?q=chao&p={P}')[0], c.post(T + 'tuy', {'id': P, 'tat': True})[0], c.post(T + 'nhom/tin-ht', {'id': P, 'ds': []})[0]]
    kt('người ngoài không đọc, không đụng được gì', ngoai == [404] * 15, ngoai)
    kt('Chủ hệ thống không ở trong phòng cũng không đọc được', chu.get(T + f'tin?p={P}')[0] == 404 and chu.get(T + f'tin?p={R}')[0] == 404 and chu.get(T + 'tim?q=chao')[1]['ds'] == [])
    kt('chưa đăng nhập thì 401', [Nguoi(m.cong).get(T + i)[0] for i in ('phong', 'cho', 'tin?p=1', 'anh?ma=1')] == [401] * 4)
    # ---------- Chưa đọc, đã nhận, đã xem ----------
    s = b.get(T + 'phong')[1]
    kt('người nhận thấy số chưa đọc, dòng tạo nhóm không tính', phong(b, P)['chua'] == 1 and s['so']['chua'] == 1, s['so'])
    kt('người gửi không có tin chưa đọc', phong(a, P)['chua'] == 0)
    tv = lambda u, ai: next(i for i in phong(u, P)['tv'] if i[0] == ID[ai])  # noqa: E731
    kt('chưa mở CRM thì chưa nhận', tv(a, 'b')[2] < t1)
    n = s['stt']
    cho(b, n)
    kt('máy người nhận hỏi tin: đã nhận, chưa xem', tv(a, 'b')[2] >= t1 > tv(a, 'b')[3], tv(a, 'b'))
    kq = b.post(T + 'xem', {'p': P, 'den': t1})[1]
    kt('mở đọc: đã xem, số chưa đọc về 0', tv(a, 'b')[3] == t1 and kq['so']['chua'] == 0)
    b.post(T + 'xem', {'p': P, 'den': 10 ** 9})
    kt('không đánh dấu quá tin cuối', tv(a, 'b')[3] <= t1)
    b.post(T + 'xem', {'p': P, 'den': t1, 'chua': True})
    kt('đánh dấu chưa đọc', phong(b, P)['chua'] == 1)
    b.post(T + 'xem', {'p': P, 'den': t1})
    cu = tv(a, 'b')[4]
    b.post(T + 'xem', {'p': P, 'den': t1})
    cho(b, b.get(T + 'phong')[1]['stt'])
    kt('mở lại hay máy tự nhận tin thì thứ tự xem đứng yên', tv(a, 'b')[4] == cu, tv(a, 'b'))
    # ---------- Tức thời ----------
    n, ra = b.get(T + 'phong')[1]['stt'], []
    b2 = m.nguoi('b')
    luong = threading.Thread(target=lambda: ra.append((time.time(), cho(b2, n, 1))))
    luong.start()
    time.sleep(1)
    luc = time.time()
    t2 = gui(a, P, 'Tin tức thời <@%d>' % ID['b'])[1]['tin']['id']
    luong.join(10)
    kt('đang chờ thì có tin là nhận ngay, dưới nửa giây', ra and ra[0][0] - luc < .5 and [i['id'] for i in ra[0][1]['tin']] == [t2], ra)
    kt('nhắc tên: phòng báo có 1 tin nhắc mình', ra[0][1]['phong'][0]['nhac'] == 1 and ra[0][1]['so']['nhac'] == 1)
    kt('hỏi lại từ số mới thì không có gì', not cho(b, ra[0][1]['stt']).get('tin'))
    luc = time.time()
    kq = cho(la, la.get(T + 'phong')[1]['stt'], 0)
    kt('không chờ thì về ngay, người ngoài không thấy tin của nhóm', time.time() - luc < 1 and 'tin' not in kq, kq)
    kt('số lạ (vừa khôi phục bản sao) thì bảo tải lại', cho(b, 10 ** 8).get('lai') is True and b.get(T + 'cho?tu=abc')[0] == 400)
    u = m.nguoi('b')
    ra, n = [], u.get(T + 'phong')[1]['stt']
    ls = [threading.Thread(target=lambda: ra.append(_moi(u).get(T + f'cho?tu={n}'))) for _ in range(8)]

    def _moi(goc):
        k = Nguoi(m.cong)
        k.ck = goc.ck
        return k
    [i.start() for i in ls]
    han_ = time.time() + 12  # máy đang bận thì đợi thêm, đủ hai lượt là thôi
    while len(ra) < 2 and time.time() < han_:
        time.sleep(.1)
    time.sleep(.5)
    kt('một người mở quá nhiều thẻ: thẻ cũ nhường chỗ, được dặn nghỉ', len(ra) == 2 and all(i[1].get('nghi') for i in ra), ra)
    gui(a, P, 'đánh thức')
    [i.join(8) for i in ls]
    kt('các thẻ còn lại cùng nhận tin', len(ra) == 8)
    # ---------- Gửi đôi, chặn dữ liệu bậy ----------
    k = secrets.token_hex(8)
    x1, x2 = (a.post(T + 'gui', {'p': P, 'nd': 'một lần', 'khoa': k})[1]['tin']['id'] for _ in range(2))
    kt('gửi lại cùng khóa thì vẫn một tin', x1 == x2)
    bay = [gui(a, P, v)[0] for v in ('', '   ', 'x' * 20001, None, [], {})] + [a.post(T + 'gui', {'p': P, 'nd': 'x', 'khoa': v})[0] for v in (None, 'a b', '', 5)] + [gui(a, P, 'x', anh=v)[0] for v in ('x', [['../..', 1, 1]], [['a' * 24, 1, 1]], [1], [['a' * 24, 1, 1]] * 7)]
    kt('nội dung bậy bị từ chối, không có lỗi 500', bay == [400] * 15, bay)
    kt('giữ xuống dòng, bỏ ký tự điều khiển', gui(a, P, 'dòng 1\r\ndòng 2\x07')[1]['tin']['nd'] == 'dòng 1\ndòng 2')
    # ---------- Icon ----------
    kq = b.post(T + 'icon', {'id': t1, 'icon': '👍', 'co': True})[1]['tin']
    a.post(T + 'icon', {'id': t1, 'icon': '👍', 'co': True})
    b.post(T + 'icon', {'id': t1, 'icon': '👍', 'co': True})
    kt('thả icon, thả lại không cộng đôi', kq['icon'] == {'👍': [ID['b']]} and sorted(b.get(T + f'chu-de?goc={t1}')[1]['goc']['icon']['👍']) == [ID['a'], ID['b']])
    doi = b.post(T + 'icon', {'id': t1, 'icon': '🎉', 'co': True})[1]['tin']['icon']
    kt('mỗi người một icon: thả icon khác là thay icon cũ, icon người khác giữ nguyên', doi == {'👍': [ID['a']], '🎉': [ID['b']]}, doi)
    sql('INSERT INTO tc_icon VALUES(?,?,?,?)', t1, '🔥', ID['b'], '2020-01-01T00:00:00')
    kt('tin cũ từng thả nhiều icon chỉ hiện cái sau cùng', b.get(T + f'chu-de?goc={t1}')[1]['goc']['icon'] == doi)
    kt('bỏ icon không phải của mình thì không đổi gì', b.post(T + 'icon', {'id': t1, 'icon': '👍', 'co': False})[1]['tin']['icon'] == doi)
    b.post(T + 'icon', {'id': t1, 'icon': '👍', 'co': True})
    kt('thay icon thì dọn cả icon thừa từ trước', sql('SELECT icon FROM tc_icon WHERE tin_id=? AND tk_id=?', t1, ID['b']) == [('👍',)])
    dai_ = 'Dòng rất dài ' * 1500
    kt('tin dài gần 20.000 chữ gửi được, giữ đủ chữ', gui(a, P, dai_)[1]['tin']['nd'] == dai_.strip())
    kt('bỏ icon', b.post(T + 'icon', {'id': t1, 'icon': '👍', 'co': False})[1]['tin']['icon'] == {'👍': [ID['a']]})
    kt('icon lạ bị từ chối', [a.post(T + 'icon', {'id': t1, 'icon': v, 'co': True})[0] for v in ('<b>', 'abc', None, {})] == [400] * 4)
    # ---------- Chủ đề ----------
    r1 = gui(b, P, 'Trả lời trong chủ đề', goc=t1)[1]['tin']
    kt('trả lời nằm trong chủ đề, không ra dòng chính', r1['goc_id'] == t1 and r1['id'] not in [i['id'] for i in a.get(T + f'tin?p={P}')[1]['ds']])
    kt('người viết tin gốc được báo có trả lời', a.get(T + 'phong')[1]['so']['chu_de'] == 1 and a.get(T + 'chu-de-cua-toi')[1]['ds'][0]['chua'] == 1)
    kt('người không tham gia thì không bị báo', tn.get(T + 'phong')[1]['so']['chu_de'] == 0)
    kq = a.get(T + f'chu-de?goc={t1}')[1]
    kt('tin gốc đếm trả lời', kq['goc']['tl']['n'] == 1 and [i['id'] for i in kq['ds']] == [r1['id']])
    a.post(T + 'xem', {'goc': t1, 'den': r1['id']})
    kt('đọc chủ đề thì hết báo, người trả lời biết đã xem', a.get(T + 'phong')[1]['so']['chu_de'] == 0 and b.get(T + f'chu-de?goc={t1}')[1]['goc']['tl']['doc'][str(ID['a'])] == r1['id'])
    thu = b.get(T + f'chu-de?goc={t1}')[1]['goc']['tl']['thu']
    kt('chủ đề: người viết trả lời đứng trước người xem sau', thu.index(ID['b']) < thu.index(ID['a']), thu)
    r2 = gui(a, P, 'Gửi cả nhóm', goc=r1['id'], ca_nhom=True)[1]['tin']
    kt('trả lời của trả lời vẫn về tin gốc; gửi cả vào nhóm thì ra dòng chính', r2['goc_id'] == t1 and r2['id'] in [i['id'] for i in b.get(T + f'tin?p={P}')[1]['ds']])
    kt('chủ đề của phòng khác bị từ chối', gui(a, R, 'x', goc=t1)[0] == 400)
    # ---------- Sửa, thu hồi ----------
    kt('sửa tin của mình', a.post(T + 'sua', {'id': t2, 'nd': 'Đã sửa'})[1]['tin']['sua'] and b.post(T + 'sua', {'id': t2, 'nd': 'x'})[0] == 403)
    kt('sửa bỏ nhắc tên thì hết nhắc', phong(b, P)['nhac'] == 0)
    kt('thành viên không gỡ được tin người khác, trưởng nhóm gỡ được', tn.post(T + 'thu-hoi', {'id': r1['id']})[0] == 403 and a.post(T + 'thu-hoi', {'id': r1['id']})[0] == 200)
    x_ = b.get(T + f'chu-de?goc={t1}')[1]
    kt('tin thu hồi không còn nội dung, cả trong dữ liệu', x_['ds'][0].get('xoa') == 1 and 'nd' not in x_['ds'][0] and sql('SELECT nd,tim FROM tc_tin WHERE id=?', r1['id']) == [('', '')])
    # ---------- Tìm ----------
    gui(a, P, 'Báo giá 100%_đặc biệt')
    kt('tìm không dấu, ký tự đặc biệt không phá câu tìm', len(b.get(T + 'tim?q=bao%20gia%20100%25_dac')[1]['ds']) == 1 and b.get(T + 'tim?q=%25%25')[1]['ds'] == [])
    # ---------- Ảnh ----------
    ma, kq = tai(a, JPG)
    A = kq['ma']
    kt('gửi ảnh, bản thu nhỏ', ma == 200 and tai(a, JPG, f'?nho={A}')[0] == 200)
    kt('chưa gắn vào tin thì không ai xem được', a.get(T + f'anh?ma={A}')[0] == 404)
    ta = gui(a, P, '', anh=[[A, 100, 50]])[1]['tin']
    kt('tin chỉ có ảnh; thành viên xem được, người ngoài không', ta['anh'] == [[A, 100, 50]] and b.get(T + f'anh?ma={A}') == (200, JPG) and c.get(T + f'anh?ma={A}')[0] == 404)
    kt('không lấy được qua đường ảnh avatar', c.get(f'/tt/anh?ma={A}')[0] == 404 and c.get(f'/tt/anh?ma=chat/{A}')[0] == 404)
    kt('ảnh quá 1 MB bị chặn', tai(a, JPG + b'0' * 1024 * 1024)[0] == 413)
    kt('video, svg, tệp khác bị chặn', [tai(a, v)[0] for v in (b'\0\0\0\x18ftypmp42' + b'0' * 50, b'\x1aE\xdf\xa3webm', b'<svg onload=1>', b'GIF89a', b'')] == [400] * 5 and 'Video' in tai(a, b'\0\0\0\x18ftypisom')[1]['loi'])
    # ---------- Chuyển tiếp ----------
    kq = b.post(T + 'chuyen', {'id': ta['id'], 'nguoi': [ID['c']], 'kem': 'Xem giúp'})
    pc = kq[1]['phong'][0]['id']
    ds = c.get(T + f'tin?p={pc}')[1]['ds']
    kt('chuyển tiếp sang người khác kèm ảnh, ghi nguồn', len(ds) == 2 and json.loads(ds[0]['chuyen'])['ten'] == 'Người a' and c.get(T + f'anh?ma={A}')[0] == 200, ds)
    kt('không chuyển vào phòng mình không ở', c.post(T + 'chuyen', {'id': ds[0]['id'], 'phong': [P]})[0] == 404 and c.post(T + 'chuyen', {'id': ds[0]['id']})[0] == 400)
    a.post(T + 'thu-hoi', {'id': ta['id']})
    kt('thu hồi tin gốc: nhóm hết xem ảnh, bản đã chuyển vẫn còn', tn.get(T + f'anh?ma={A}')[0] == 404 and c.get(T + f'anh?ma={A}')[0] == 200)
    # ---------- Quản lý nhóm ----------
    kt('thành viên thường không đổi tên, mời ra, đóng nhóm, phong trưởng', [b.post(T + 'nhom/' + i, {'id': P, 'ten': 'Khác', 'nguoi': ID['tn'], 'co': True})[0] for i in ('sua', 'bot', 'dong', 'truong')] == [403] * 4)
    kt('thành viên thường không thêm được người', b.post(T + 'nhom/them', {'id': P, 'nguoi': [ID['c']]})[0] == 403)
    kt('trưởng nhóm cho người mới xem cả tin cũ', a.post(T + 'nhom/them', {'id': P, 'nguoi': [ID['c'], ID['la']], 'tin_cu': True})[0] == 200 and phong(c, P)['chua'] == 0 and len(c.get(T + f'tin?p={P}')[1]['ds']) > 3)
    n = c.get(T + 'phong')[1]['stt']
    a.post(T + 'nhom/bot', {'id': P, 'nguoi': ID['c']})
    kq = cho(c, n)
    kt('bị mời ra: biết ngay và không đọc được nữa', kq.get('ra') == [P] and not kq.get('tin') and c.get(T + f'tin?p={P}')[0] == 404, kq)
    kt('trưởng nhóm duy nhất không tự bỏ quyền', a.post(T + 'nhom/truong', {'id': P, 'nguoi': ID['a'], 'co': False})[0] == 400)
    a.post(T + 'nhom/roi', {'id': P})
    kt('trưởng nhóm rời thì có người lên thay', sum(i[1] for i in phong(b, P)['tv']) == 1 and phong(a, P) is None)
    kt('phòng riêng không sửa như nhóm', a.post(T + 'nhom/roi', {'id': R})[0] == 400)
    # ---------- Giao việc, nhắc việc ----------
    truong = next(u for u, t in ((b, 'b'), (tn, 'tn')) if phong(u, P)['truong'])
    kt('hạn đã qua, người ngoài nhóm bị từ chối', [b.post(T + 'viec', {'p': P, 'nd': 'v', **i})[0] for i in ({'ai': [ID['a']]}, {'ai': [ID['tn']], 'han': '2020-01-01T08:00'}, {'ai': [ID['tn']], 'han': 'mai'}, {'ai': []}, {'ai': 'x'})] == [400] * 5)
    han = time.strftime('%Y-%m-%dT%H:%M', time.localtime(time.time() + 7200))
    V = b.post(T + 'viec', {'p': P, 'nd': 'Gọi lại khách', 'ai': [ID['tn'], ID['la']], 'han': han})[1]['tin']
    kt('giao việc: thành thẻ việc, người nhận được nhắc', V['kieu'] == 'viec' and len(V['viec']['ai']) == 2 and phong(tn, P)['nhac'] == 1 and tn.get(T + 'viec?cua=toi')[1]['tong'] == 1 and b.get(T + 'viec?cua=giao')[1]['tong'] == 1)

    def nhac(phut):
        subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f"import sys,datetime as dt;sys.path.insert(0,{GOC!r});from trung_tam import thong_bao,trao_doi_viec as v;v.nhac(dt.datetime.now()+dt.timedelta(minutes={phut}))"], env={**os.environ, 'HP_DU_LIEU': m.tam}, check=True)
    ht = lambda: [i for i in b.get(T + f'tin?p={P}')[1]['ds'] if i['kieu'] == 'ht']  # noqa: E731
    nhac(0)
    kt('chưa tới giờ thì chưa nhắc', not ht())
    kt('người ngoài không đánh dấu xong, người nhận thì được', truong.post(T + 'viec/xong', {'id': V['id'], 'nguoi': ID['la'], 'xong': True, 'kq': 'Đã làm'})[0] in ((200,) if truong is b else (403,)) and la.post(T + 'viec/xong', {'id': V['id'], 'xong': True, 'kq': 'Đã làm'})[1]['tin']['viec']['ai'][1][1])
    nhac(95)
    nhac(96)
    kt('trước hạn 30 phút nhắc một lần, chỉ người chưa xong', len(ht()) == 1 and f"<@{ID['tn']}>" in ht()[0]['nd'] and f"<@{ID['la']}>" not in ht()[0]['nd'], ht())
    nhac(121)
    nhac(125)
    kt('tới hạn nhắc thêm một lần; chuông có đủ lúc giao, sắp tới hạn, tới hạn', len(ht()) == 2 and [i['loai'] for i in tn.get('/tt/api/tb?loc=chua')[1]['ds']].count('viec_chat') == 3)
    tn.post(T + 'viec/xong', {'id': V['id'], 'xong': True, 'kq': 'Đã làm'})
    kt('làm xong thì chuông tự hết, việc sang mục đã xong', not any(i['loai'] == 'viec_chat' for i in tn.get('/tt/api/tb?loc=chua')[1]['ds']) and tn.get(T + 'viec?cua=toi')[1]['tong'] == 0 and tn.get(T + 'viec?cua=toi&xong=1')[1]['tong'] == 1 and b.get(T + 'viec?cua=giao&xong=1')[1]['tong'] == 1)
    # ---------- Sửa, thu hồi việc; gửi lại không thành hai ----------
    k_ = secrets.token_hex(8)
    V = [b.post(T + 'viec', {'p': P, 'nd': 'Lời việc cũ', 'ai': [ID['tn']], 'han': han, 'khoa': k_})[1]['tin']['id'] for _ in range(2)]
    kt('giao việc bấm lại cùng khóa vẫn là một việc', V[0] == V[1])
    nhac(95)
    b.post(T + 'sua', {'id': V[0], 'nd': 'Lời việc mới'})
    tb = [i for i in tn.get('/tt/api/tb?loc=chua')[1]['ds'] if i['loai'] == 'viec_chat']
    kt('sửa lời việc: chuông đổi theo, tin nhắc hạn không chép lời việc, người nhận vẫn có dấu nhắc', tb and all(i['nd'] == 'Lời việc mới' for i in tb) and 'Lời việc' not in ht()[-1]['nd'] and f"<@{ID['tn']}>" in ht()[-1]['nd'] and sql('SELECT 1 FROM tc_nhac WHERE tin_id=? AND tk_id=?', V[0], ID['tn']), (tb, ht()))
    b.post(T + 'thu-hoi', {'id': V[0]})
    kt('thu hồi việc: chuông và tin nhắc hạn cũng gỡ', 'Lời việc' not in str(tn.get('/tt/api/tb?loc=tat')[1]['ds']) and not sql("SELECT 1 FROM tc_tin WHERE nd LIKE '%Lời việc%'"))
    t_ = gui(b, P, 'Tin để chuyển')[1]['tin']['id']
    for u in (tn, la):  # để sau phần chuông: người vừa xem được coi là đang mở CRM nên chuông không báo
        u.post(T + 'xem', {'p': P, 'den': t_})
    kt('ai xem trước có số thứ tự nhỏ hơn', 0 < tv(b, 'tn')[4] < tv(b, 'la')[4], (tv(b, 'tn'), tv(b, 'la')))
    truoc = sql('SELECT COUNT(*) FROM tc_tin')[0][0]
    kq = [b.post(T + 'chuyen', {'id': t_, 'nguoi': [ID['hr']], 'kem': f"<@{ID['hr']}> xem", 'khoa': k_[::-1] + 'c'}) for _ in range(2)]
    nhac = lambda: any(i['loai'] == 'nhac_ten' for i in hr.get('/tt/api/tb?loc=chua')[1]['ds'])  # noqa: E731
    for _ in range(30):  # chuông ghi ở luồng riêng sau khi đã trả lời (trao_doi_bao.lam_sau)
        if nhac():
            break
        time.sleep(.1)
    kt('chuyển tiếp bấm lại không thành hai; nhắc tên trong lời kèm có báo chuông', [i[0] for i in kq] == [200, 200] and sql('SELECT COUNT(*) FROM tc_tin')[0][0] == truoc + 2 and nhac(), kq)
    g_ = gui(b, P, 'Gốc')[1]['tin']['id']
    r_ = gui(b, P, 'trả lời', goc=g_)[1]['tin']['id']
    b.post(T + 'sua', {'id': r_, 'nd': f"<@{ID['tn']}> trả lời"})
    kt('sửa trả lời để thêm tên thì người đó theo dõi chủ đề; tin gốc cho biết trả lời cuối', sql('SELECT 1 FROM tc_chu_de WHERE goc_id=? AND tk_id=?', g_, ID['tn']) and b.get(T + f'chu-de?goc={g_}')[1]['goc']['tl']['cuoi'] == r_)
    # ---------- Dọn ảnh thừa ----------
    kho_ = os.path.join(m.tam, 'trung-tam', 'anh', 'chat')
    con = {r[0] for r in sql('SELECT ma FROM tc_anh')}
    thua = [secrets.token_hex(12), secrets.token_hex(12)]
    for f in thua:
        open(os.path.join(kho_, f), 'wb').write(JPG)
    for f in os.listdir(kho_):
        if f != thua[1]:
            os.utime(os.path.join(kho_, f), (time.time() - 90000,) * 2)
    subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f"import sys;sys.path.insert(0,{GOC!r});from trung_tam import trao_doi_anh as a;a.don()"], env={**os.environ, 'HP_DU_LIEU': m.tam}, check=True)
    lai = {f[:24] for f in os.listdir(kho_)}
    kt('dọn ảnh: bỏ ảnh không tin nào mang và cũ hơn một ngày, giữ ảnh đang dùng và ảnh vừa tải', con and con <= lai and thua[0] not in lai and thua[1] in lai, (con, lai, thua))
    # ---------- Nhắc tên khi người đó không mở CRM ----------
    gui(b, P, '<@all> họp lúc 3 giờ')
    sql('DELETE FROM tb_tin')
    pg = b.post(T + 'nhom', {'ten': 'Có giám đốc', 'nguoi': [ID['gd']]})[1]['phong']['id']
    gui(b, pg, f"<@{ID['gd']}> xem giúp")
    gui(b, pg, f"<@{ID['gd']}> xem giúp nữa")
    gd = m.nguoi('gd')
    tb = gd.get('/tt/api/tb?loc=chua')[1]['ds']
    kt('người vắng được báo ở chuông, gộp một dòng, không kèm nội dung', len(tb) == 1 and '2 tin nhắc tên' in tb[0]['tieu'] and 'xem giúp' not in str(tb), tb)
    gd.post(T + 'xem', {'p': pg, 'den': 10 ** 6})
    kt('đọc trong chat thì chuông tự hết', gd.get('/tt/api/tb/dem')[1]['chua'] == 0)
    # ---------- Tin hệ thống ----------
    sql("INSERT INTO du_an(id,ma,ten,bat) VALUES(1,'thu-nghiem','Thử nghiệm',1)")
    sql("INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id) VALUES(?,1,7)", ID['b'])
    sql("INSERT INTO tb_du_an VALUES('thu-nghiem','{}',?)", json.dumps({'chua_nhan': [7], 'tom_tat': []}))
    kt('chỉ bày loại mình được nhận', b.get(T + 'phong')[1]['ht'] == [{'ma': 'thu-nghiem', 'ten': 'Thử nghiệm', 'loai': [['chua_nhan', 'Khách mới chưa có ai nhận']]}])
    kt('không đưa vào nhóm loại mình không có quyền', b.post(T + 'nhom/tin-ht', {'id': pg, 'ds': [['thu-nghiem', 'tom_tat']]})[0] == 403 and b.post(T + 'nhom/tin-ht', {'id': pg, 'ds': [['la', 'chua_nhan']]})[0] == 403)
    kt('bật tin hệ thống cho nhóm', b.post(T + 'nhom/tin-ht', {'id': pg, 'ds': [['thu-nghiem', 'chua_nhan']]})[1]['phong']['ht'] == [['thu-nghiem', 'chua_nhan']])

    def du_an(*dot):
        tin = [{'tin': [{'khoa': 'chua_nhan', 'loai': 'chua_nhan', 'ids': i, 'tieu': 't', 'nd': 'n', 'duong': '#khach', 'nut': 'Chia khách'}] if i else [], 'hong': []} for i in dot]
        subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f"import sys,json;sys.path.insert(0,{GOC!r});from trung_tam import thong_bao,trao_doi_ht as h;[h.du_an('thu-nghiem','Thử nghiệm',i) for i in json.loads(sys.argv[1])]", json.dumps(tin)], env={**os.environ, 'HP_DU_LIEU': m.tam}, check=True)
    ht = lambda: [i for i in gd.get(T + f'tin?p={pg}')[1]['ds'] if i['kieu'] == 'ht']  # noqa: E731
    du_an(['1', '2'], ['1', '2'], ['1', '2', '3'])
    kt('có việc mới thì gửi một tin, không dội', len(ht()) == 1 and ht()[0]['nd'] == '2 khách mới chưa có ai nhận' and json.loads(ht()[0]['chuyen'])['duong'] == '/thu-nghiem/#khach', ht())
    sql("UPDATE tc_ht SET luc='2020-01-01T00:00:00'")
    du_an(['1', '2', '3'])
    kt('hết giờ nghỉ mà có thêm việc thì báo tiếp', len(ht()) == 2)
    # ---------- Tóm tắt sáng: một ngày một lần, đúng quyền người bật ----------
    sql("UPDATE tb_du_an SET nhan=? WHERE ma='thu-nghiem'", json.dumps({'chua_nhan': [7], 'tom_tat': [7]}))
    b.post(T + 'nhom/tin-ht', {'id': pg, 'ds': [['thu-nghiem', 'chua_nhan'], ['thu-nghiem', 'tom_tat']]})

    def tom_tat():
        subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f"import sys;sys.path.insert(0,{GOC!r});from trung_tam import thong_bao,trao_doi_ht as h;h.tom_tat('thu-nghiem','Thử nghiệm','Hôm qua 5 triệu','','/thu-nghiem/#dashboard')"], env={**os.environ, 'HP_DU_LIEU': m.tam}, check=True)
    tom_tat()
    tom_tat()
    kt('tóm tắt sáng: mở lại máy chủ cũng chỉ gửi một lần trong ngày', sum('5 triệu' in i['nd'] for i in ht()) == 1, ht())
    kt('nhóm có doanh số: chỉ trưởng nhóm thêm được người', gd.post(T + 'nhom/them', {'id': pg, 'nguoi': [ID['la']]})[0] == 403)
    sql("UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=?", ID['b'])
    sql("UPDATE tc_ht SET luc=''")
    tom_tat()
    kt('người bật mất quyền ở dự án: thôi gửi, tắt và báo cho nhóm', sum('5 triệu' in i['nd'] for i in ht()) == 1 and 'Đã ngừng' in ht()[-1]['nd'] and ['thu-nghiem', 'tom_tat'] not in phong(b, pg)['ht'], ht())
    b.post(T + 'nhom/dong', {'id': pg})
    kt('đóng nhóm: không ai mở được nữa', gd.get(T + f'tin?p={pg}')[0] == 404 and phong(b, pg) is None)
    # ---------- Dồn, khóa tài khoản ----------
    kt('gửi dồn bị chặn', 429 in [gui(a, R, f'n{i}')[0] for i in range(27)])
    pk = a.post(T + 'nhom', {'ten': 'Nhóm khóa', 'nguoi': [ID['c'], ID['b']]})[1]['phong']['id']
    n, ra = c.get(T + 'phong')[1]['stt'], []
    luong = threading.Thread(target=lambda: ra.append(c.get(T + f'cho?tu={n}')))
    luong.start()
    time.sleep(.6)
    sql('UPDATE tai_khoan SET hoat_dong=0 WHERE id=?', ID['c'])
    gui(b, pk, 'nhắn sau khi khóa')
    kt('không nhắn riêng được cho người đã khóa', gui(b, pc, 'x')[0] == 400)
    luong.join(5)
    kt('bị khóa trong lúc chờ thì không nhận thêm gì', ra and (ra[0][0] == 401 or not ra[0][1].get('tin')), ra)
