"""Kiểm người phối hợp, ảnh và link, chia sẻ việc, kết quả bắt buộc khi báo xong, hạn phản hồi và báo cáo chậm. Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/viec_phoi_hop_kiem.py"""
import http.client
import json
import os
import sys
import time

os.environ['HP_TB_NHIP'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_du_an import May360  # noqa: E402

T, V, C = '/tt/api/', '/tt/api/viec', '/tt/api/tc/'
JPG = b'\xff\xd8\xff\xe0\0\x10JFIF\0' + b'\0' * 9 + b'\xff\xc0\0\x11\x08\0\x32\0\x64\x03' + b'anh bia' * 20  # 100 x 50
# Thứ Hai tuần sau: ngày làm việc, không phụ thuộc hôm chạy
_t = time.time() + 86400 * (7 - time.localtime().tm_wday)
HAI, BA = (time.strftime('%Y-%m-%d', time.localtime(_t + 86400 * i)) for i in (0, 1))

with May360(0) as m:
    kt = m.kt
    m.gio(HAI + 'T09:00:00')
    chu, gd, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    I = {t: u.get(T + 'toi')[1]['user']['id'] for t, u in dict(chu=chu, gd=gd, tn=tn, a=a, b=b, c=c, la=la).items()}
    han = time.strftime('%Y-%m-%d', time.localtime(_t + 86400 * 10))

    def tin(u, loai):
        return [i for i in u.get(T + 'tb?loc=chua&moi=100')[1]['ds'] if i['loai'] == loai]

    def giao(u, ai, **k):
        return u.post(V, {'ten': 'Dựng video mẫu', 'xong_khi': 'Có file video', 'han': han, 'ai': I[ai], 'uu': False, 'duyet': True} | k)

    def buoc(u, i, v, **k):
        return u.post(V + '/buoc', {'id': i, 'viec': v} | k)[0]

    def mot(u, i):
        return u.get(f'{V}/mot?id={i}')[1]

    def anh(u, duong=V + '/anh', data=JPG):
        h = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=30)
        h.request('POST', duong, data, {'Cookie': u.ck, 'X-CRM': '1'})
        r = h.getresponse()
        return r.status, json.loads(r.read())

    def cho(dk, giay=12):
        for _ in range(giay * 4):
            if dk():
                return True
            time.sleep(0.25)
        return False

    # ---------- Người phối hợp ----------
    s, r = giao(tn, 'a', phoi=[I['b'], I['a']], muc=['Viết kịch bản'])
    p, D = r['id'], mot(b, r['id'])
    kt('một người phụ trách chính, nhiều người phối hợp, không lặp người phụ trách', s == 200 and D['viec']['ai']['id'] == I['a'] and [i['id'] for i in D['viec']['phoi']] == [I['b']], D)
    kt('người phối hợp có chuông, thấy ở việc của mình', len(tin(b, 'viec_moi')) == 1 and [i['id'] for i in b.get(V + '/toi')[1]['phoi']] == [p])
    kt('người phối hợp tích việc cần làm, bình luận được', b.post(V + '/muc', {'id': p, 'viec': 'tich', 'muc': D['muc'][0]['id'], 'xong': True})[0] == 200 and b.post(V + '/loi', {'id': p, 'nd': 'Đã viết xong'})[0] == 200)
    kt('người phối hợp không nhận thay, không báo xong thay, không sửa', D['viec']['lam'] == [] and buoc(b, p, 'nhan') == 403 and b.post(V, {'id': p, 'ten': 'Đổi', 'xong_khi': 'x', 'han': han, 'uu': False, 'duyet': True})[0] in (403, 404))
    kt('không kéo người ngoài quyền vào phối hợp', giao(tn, 'a', phoi=[I['la']])[0] == 403 and giao(tn, 'a', phoi='x')[0] == 400 and giao(tn, 'a', phoi=list(range(1, 25)))[0] == 400)
    kt('người ngoài không thấy', c.get(f'{V}/mot?id={p}')[0] == 404)
    # ---------- Ảnh, link ----------
    ma = anh(a)[1]['ma']
    kt('ảnh chưa gắn vào việc nào thì không ai xem', a.get(f'{V}/anh?ma={ma}')[0] == 404)
    s, r = a.post(V + '/tep', {'id': p, 'viec': 'them', 'anh': [[ma, 100, 50]], 'link': [{'url': 'https://vi-du.vn/a'}, {'url': 'https://vi-du.vn/b'}]})
    kt('đính kèm ảnh và nhiều link', s == 200 and len(r['tep']) == 3, r)
    kt('người thấy việc thì xem được ảnh, người ngoài không', b.get(f'{V}/anh?ma={ma}') == (200, JPG) and c.get(f'{V}/anh?ma={ma}')[0] == 404)
    kt('không lấy ảnh việc qua đường ảnh khác', a.get(f'/tt/anh?ma={ma}')[0] == 404 and a.get(C + f'anh?ma={ma}')[0] == 404)
    kt('link lạ, ảnh lạ bị từ chối', [a.post(V + '/tep', {'id': p, 'viec': 'them', **k})[0] for k in ({'link': [{'url': 'javascript:alert(1)'}]}, {'link': [{'url': 'https://a b'}]}, {'anh': [['../../x', 1, 1]]}, {'anh': [['a' * 24, 1, 1]]}, {})] == [400] * 5)
    nam = [[anh(a, data=JPG + bytes([i]))[1]['ma'], 9, 9] for i in range(5)]
    kt('tối đa 5 ảnh một việc', a.post(V + '/tep', {'id': p, 'viec': 'them', 'anh': nam})[0] == 400)
    kt('video không gửi được', anh(a, data=b'\x00\x00\x00\x18ftypmp42' + b'0' * 50)[0] == 400)
    tep = r['tep'][0]['id']
    kt('chỉ xóa tệp mình gửi, người giao xóa được', b.post(V + '/tep', {'id': p, 'viec': 'xoa', 'tep': tep})[0] == 403 and c.post(V + '/tep', {'id': p, 'viec': 'xoa', 'tep': tep})[0] == 404 and tn.post(V + '/tep', {'id': p, 'viec': 'xoa', 'tep': tep})[0] == 200)
    # ---------- Danh sách việc cần làm ----------
    s, r = b.post(V + '/muc', {'id': p, 'viec': 'them', 'ds': 'Trước khi quay', 'nd': ['Mượn máy', '', 'Đặt lịch']})
    kt('thêm cả danh sách một lần', s == 200 and [(i['ds'], i['nd']) for i in r['muc'][-2:]] == [('Trước khi quay', 'Mượn máy'), ('Trước khi quay', 'Đặt lịch')], r)
    kt('quá 60 việc cần làm thì từ chối', b.post(V + '/muc', {'id': p, 'viec': 'them', 'nd': ['x'] * 60})[0] == 400)
    # ---------- Chia sẻ ----------
    nhom = tn.post(C + 'nhom', {'ten': 'Nhóm media', 'nguoi': [I['a'], I['c']]})[1]['phong']['id']
    kt('danh bạ chia sẻ chỉ có nhóm của mình', [i['id'] for i in a.get(V + '/chia')[1]['nhom']] == [nhom] and b.get(V + '/chia')[1]['nhom'] == [] and I['a'] not in [i['id'] for i in a.get(V + '/chia')[1]['nguoi']])
    kt('người phối hợp, người ngoài không chia sẻ được', b.post(V + '/chia', {'id': p, 'nguoi': [I['la']]})[0] == 403 and c.post(V + '/chia', {'id': p, 'nguoi': [I['la']]})[0] == 404)
    kt('chia sẻ vào nhóm và cho một người', a.post(V + '/chia', {'id': p, 'phong': [nhom], 'nguoi': [I['la']], 'kem': 'Nhờ góp ý'}) == (200, {'so': 2}))
    kt('người được chia sẻ xem, bình luận được, không đổi được gì', all(u.get(f'{V}/mot?id={p}')[0] == 200 and mot(u, p)['viec']['lam'] == [] and not mot(u, p)['chia_duoc'] and u.post(V + '/loi', {'id': p, 'nd': 'Góp ý'})[0] == 200 and u.post(V + '/muc', {'id': p, 'viec': 'them', 'nd': 'x'})[0] == 403 for u in (c, la)))
    kt('tin chia sẻ nằm trong nhóm', any('Dựng video mẫu' in t['nd'] and json.loads(t['chuyen'])['phieu'] == p if isinstance(t.get('chuyen'), str) else (t.get('chuyen') or {}).get('phieu') == p for t in c.get(f'{C}tin?p={nhom}')[1]['ds']))
    kt('không gửi vào nhóm mình không ở trong', gd.post(V + '/chia', {'id': p, 'phong': [nhom]})[0] in (403, 404))
    kt('thôi chia sẻ thì hết xem', a.post(V + '/chia/bo', {'id': p, 'loai': 'chia', 'ma': I['la']})[0] == 200 and a.post(V + '/chia/bo', {'id': p, 'loai': 'phong', 'ma': nhom})[0] == 200 and [u.get(f'{V}/mot?id={p}')[0] for u in (c, la)] == [404] * 2)
    # ---------- Kết quả bắt buộc ----------
    kt('báo xong mà không gửi kết quả thì từ chối', buoc(a, p, 'nhan') == 200 and buoc(a, p, 'xong') == 400 and buoc(a, p, 'xong', ly_do=' ') == 400)
    for i in mot(a, p)['muc']:
        a.post(V + '/muc', {'id': p, 'viec': 'tich', 'muc': i['id'], 'xong': True})
    kt('gửi kết quả bằng ảnh, link', buoc(a, p, 'xong', anh=nam[:2], link=[{'url': 'https://vi-du.vn/kq'}]) == 200)
    kq = mot(tn, p)['ket_qua']
    kt('người duyệt thấy kết quả', len(kq['tep']) == 3 and kq['ai'] == 'Người a' and mot(tn, p)['tep'] and len(mot(tn, p)['tep']) == 2, kq)
    kt('đã gửi duyệt thì không đổi tệp', a.post(V + '/tep', {'id': p, 'viec': 'them', 'link': [{'url': 'https://vi-du.vn/c'}]})[0] == 409)
    t1 = tn.post(C + 'viec', {'p': nhom, 'nd': 'Gọi khách cũ', 'ai': [I['a'], I['c']], 'han': han + 'T17:00'})[1]
    kt('giao nhanh trong chat', 'tin' in t1, t1)
    t1 = t1['tin']
    kt('tích xong trong chat cũng phải gửi kết quả', a.post(C + 'viec/xong', {'id': t1['id'], 'xong': True})[0] == 400 and a.post(C + 'viec/xong', {'id': t1['id'], 'xong': True, 'kq': 'Đã gọi 12 khách'})[0] == 200)
    r = next(t for t in tn.get(f'{C}tin?p={nhom}')[1]['ds'] if t['id'] == t1['id'])['viec']['ai']
    kt('kết quả hiện trên thẻ việc', next(i for i in r if i[0] == I['a'])[5] == 'Đã gọi 12 khách' and next(i for i in r if i[0] == I['c'])[4], r)
    # ---------- Hạn phản hồi ----------
    P = V + '/phan-hoi'

    def nguoi(u, ai):
        return next((n for n in u.get(P + '?thang=' + HAI[:7])[1]['nguoi'] if n['ai']['id'] == I[ai]), None)
    m.gio(HAI + 'T09:10:00')
    x1 = giao(tn, 'b')[1]['id']
    kt('hạn phản hồi sau 30 phút giờ làm', mot(b, x1)['viec']['ph'] == HAI + 'T09:40:00', mot(b, x1)['viec'])
    x2 = giao(tn, 'b')[1]['id']
    b.post(V + '/loi', {'id': x2, 'nd': 'Hạn này gấp quá, em hỏi lại'})
    kt('bình luận cũng là phản hồi', not mot(b, x2)['viec']['ph'])
    kt('tự giao cho mình thì không tính', not mot(a, giao(a, 'a')[1]['id'])['viec']['ph'])
    m.gio(HAI + 'T09:32:00')
    kt('còn 10 phút thì nhắc', cho(lambda: len(tin(b, 'viec_cham')) == 1), tin(b, 'viec_cham'))
    kt('chưa quá hạn thì chưa ghi chậm', nguoi(tn, 'b')['cham'] == 0)
    m.gio(HAI + 'T09:41:00')
    kt('quá hạn: báo cả người làm và người giao', cho(lambda: len(tin(b, 'viec_cham')) == 2 and any('chưa phản hồi việc bạn giao' in i['tieu'] for i in tin(tn, 'viec_cham'))), (tin(b, 'viec_cham'), tin(tn, 'viec_cham')))
    kt('ghi một lần chậm', nguoi(tn, 'b')['cham'] == 1 and b.get(V + '/toi')[1]['cham']['cham'] == 1, nguoi(tn, 'b'))
    buoc(b, x1, 'nhan')
    kt('phản hồi muộn vẫn là lần chậm', nguoi(tn, 'b')['cham'] == 1)
    m.gio(HAI + 'T21:00:00')
    x3 = giao(tn, 'b')[1]['id']
    h = mot(b, x3)['viec']['ph']
    kt('giao buổi tối thì tính từ đầu giờ làm hôm sau', h.startswith(BA) and h[11:16] < '10:00', h)
    x4 = giao(tn, 'b')[1]['id']
    buoc(tn, x4, 'bo')
    kt('hủy việc thì thôi chờ', cho(lambda: nguoi(tn, 'b')['cho'] == 1), nguoi(tn, 'b'))
    # ---------- Không ghi chậm oan ----------
    def ph(u, i):
        return mot(u, i)['viec']['ph']
    buoc(b, x3, 'nhan')
    m.gio(BA + 'T09:00:00')
    cha = giao(tn, 'b')[1]['id']
    con1 = giao(tn, 'b', cha_id=cha)[1]['id']
    buoc(b, cha, 'nhan')
    kt('nhận việc cha là nhận cả việc con của mình; việc con thêm sau không bắt chờ', not ph(b, con1) and not ph(b, giao(tn, 'b', cha_id=cha)[1]['id']))
    t2 = tn.post(C + 'viec', {'p': nhom, 'nd': 'Chụp ảnh hàng', 'ai': [I['a'], I['c']], 'han': han + 'T17:00'})[1]['tin']['id']
    x5 = tn.post(V, {'ten': 'Chụp ảnh hàng', 'xong_khi': 'Có ảnh', 'han': han, 'ai': I['a'], 'uu': False, 'duyet': True, 'tin': t2})[1]['id']
    co = bool(ph(a, x5))
    a.post(C + 'icon', {'id': t2, 'icon': '👀', 'co': True})
    kt('người giao đã mở phiếu, người làm thả icon trong chat vẫn là phản hồi', co and not ph(a, x5))
    kt('việc đã có phiếu không hiện hai lần', t2 not in [i['id'] for i in a.get(C + 'viec?cua=toi')[1]['ds']] and x5 in [i['id'] for i in a.get(V + '/gon?cua=toi')[1]['ds']])
    t3 = tn.post(C + 'viec', {'p': nhom, 'nd': 'Dán nhãn hàng', 'ai': [I['a']], 'han': han + 'T17:00'})[1]['tin']['id']
    x6 = tn.post(V, {'ten': 'Dán nhãn hàng', 'xong_khi': 'Dán đủ', 'han': han, 'ai': I['a'], 'uu': False, 'duyet': True, 'tin': t3})[1]['id']
    buoc(tn, x6, 'bo')
    q = next(t for t in a.get(f'{C}tin?p={nhom}')[1]['ds'] if t['id'] == t3)['viec']['ai'][0]
    kt('hủy phiếu thì việc trong chat còn hạn phản hồi', q[3] is None and q[4], q)
    a.post(C + 'icon', {'id': t3, 'icon': '👀', 'co': True})
    d = m.db()
    d.execute("INSERT INTO don(nv_id,loai,tu,den,gio_vao,trang_thai,tao) VALUES(?,'muon',?,?,'10:00','duyet','x')", (m.nv['b'], BA, BA))
    d.commit()
    d.close()
    h = ph(b, giao(tn, 'b')[1]['id'])
    kt('được duyệt đi muộn thì tính từ giờ được đến', h == BA + 'T10:30:00', h)
    m.crm("UPDATE tc_tv SET ra='x' WHERE phong_id=? AND tk_id=?", nhom, I['c'])
    m.gio(BA + 'T09:45:00')
    kt('đã ra khỏi nhóm thì không bị ghi chậm', cho(lambda: not m.crm("SELECT id FROM viec_phan_hoi WHERE ai=? AND loai='chat' AND ma=?", I['c'], t2)), m.crm('SELECT loai,ma,luc,han,tra,tre,nhac FROM viec_phan_hoi WHERE ai=?', I['c']))
    # ---------- Báo cáo, quyền ----------
    kt('nhân viên chỉ xem của mình; người phòng khác không thấy', {i['ai']['id'] for i in b.get(P + '?thang=' + HAI[:7])[1]['nguoi']} == {I['b']} and not any(i['ai']['id'] == I['b'] for i in la.get(P + '?thang=' + HAI[:7])[1]['nguoi']))
    lan = tn.get(P + f"?thang={HAI[:7]}&ai={I['b']}")[1]['ds'][0]
    kt('không tự bỏ lần chậm của mình, phải có lý do', b.post(P + '/bo', {'id': lan['id'], 'bo': True, 'ly_do': 'bận họp'})[0] == 403 and tn.post(P + '/bo', {'id': lan['id'], 'bo': True, 'ly_do': ''})[0] == 400 and la.post(P + '/bo', {'id': lan['id'], 'bo': True, 'ly_do': 'bận họp'})[0] == 404)
    kt('quản lý bỏ rồi tính lại', tn.post(P + '/bo', {'id': lan['id'], 'bo': True, 'ly_do': 'Đang họp khách'})[0] == 200 and nguoi(tn, 'b')['cham'] == 0 and nguoi(tn, 'b')['bo'] == 1 and tn.post(P + '/bo', {'id': lan['id'], 'bo': False})[0] == 200 and nguoi(tn, 'b')['cham'] == 1)
    kt('chỉ Giám đốc, Chủ hệ thống đặt hạn', tn.post(P + '/cai', {'bat': True, 'phut': 60, 'lan': 1})[0] == 403 and [gd.post(P + '/cai', k)[0] for k in ({'bat': True, 'phut': 4, 'lan': 1}, {'bat': 1, 'phut': 30, 'lan': 1}, {'bat': True, 'phut': '30', 'lan': 1})] == [400] * 3 and gd.post(P + '/cai', {'bat': True, 'phut': 60, 'lan': 1})[0] == 200)
    kt('đổi mức nhiều lần thì báo cáo theo mức mới', nguoi(tn, 'b')['nhieu'] is True)
    x7 = giao(tn, 'b')[1]['id']
    gd.post(P + '/cai', {'bat': False, 'phut': 30, 'lan': 3})
    kt('tắt theo dõi thì thôi chờ việc cũ, bật lại không ghi dồn', not ph(b, x7))
    kt('tắt theo dõi thì việc mới không chờ phản hồi', not mot(b, giao(tn, 'b')[1]['id'])['viec']['ph'])
    r = b.get(V + '/gon?cua=toi')[1]
    kt('danh sách gọn cho chat, nút Giao việc chỉ quản lý có', not r['quan_ly'] and tn.get(V + '/gon?cua=giao')[1]['quan_ly'] and x3 in [i['id'] for i in r['ds']])
