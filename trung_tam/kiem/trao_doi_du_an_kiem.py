"""Kiểm nhóm chat của dự án: chỉ người trong dự án vào được, người mới không thấy tin cũ ở mọi đường đọc, rút khỏi dự án là mất quyền ngay.
Chạy: python -X utf8 -B trung_tam/kiem/trao_doi_du_an_kiem.py"""
import http.client
import json
import os
import secrets
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402

T, DA = '/tt/api/tc/', 'thu-nghiem'
JPG = b'\xff\xd8\xff\xe0\0\x10JFIF\0' + b'\0' * 9 + b'\xff\xc0\0\x11\x08\0\x32\0\x64\x03' + b'anh bia' * 20
with May(8733) as m:
    kt = m.kt
    chu, a, b, c, la = (m.nguoi(t) for t in ('chu', 'a', 'b', 'c', 'la'))
    ID = {t: n.get(T + 'phong')[1]['toi'] for t, n in (('chu', chu), ('a', a), ('b', b), ('c', c), ('la', la))}

    def sql(lenh, *ts):
        d = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
        try:
            return d.execute(lenh, ts).fetchall()
        finally:
            d.close()

    def gui(u, p, nd, **k):
        r = u.post(T + 'gui', {'p': p, 'nd': nd, 'khoa': secrets.token_hex(8), **k})
        assert r[0] == 200, r
        return r[1]['tin']['id'] if 'tin' in r[1] else r[1]['id']

    def phong(u, p):
        return next((i for i in u.get(T + 'phong')[1]['phong'] if i['id'] == p), None)

    sql("INSERT INTO du_an(id,ma,ten,bat) VALUES(1,?,'Thử nghiệm',1)", DA)  # a, b, c trong dự án, la ở ngoài
    for t in ('a', 'b', 'c'):
        sql('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,1,?,1)', ID[t], 900 + ID[t])
    d = a.get(T + 'phong')[1]
    kt('chỉ thấy dự án của mình để gắn', DA in d['da_ai'] and ID['c'] in d['da_ai'][DA] and ID['la'] not in d['da_ai'][DA] and la.get(T + 'phong')[1]['da_ai'].get(DA) is None, d['da_ai'])
    kt('không tạo nhóm dự án có người ngoài', a.post(T + 'nhom', {'ten': 'Việc dự án', 'da': DA, 'nguoi': [ID['b'], ID['la']]})[0] == 400)
    kt('người ngoài không tạo được nhóm của dự án', la.post(T + 'nhom', {'ten': 'Việc dự án', 'da': DA, 'nguoi': [ID['b']]})[0] == 403 and a.post(T + 'nhom', {'ten': 'Việc dự án', 'da': 'khong-co', 'nguoi': [ID['b']]})[0] == 403)
    ma, r = a.post(T + 'nhom', {'ten': 'Việc dự án', 'da': DA, 'nguoi': [ID['b']]})
    P = r['phong']['id']
    kt('tạo nhóm của dự án', ma == 200 and r['phong']['da'] == DA, r)
    h = http.client.HTTPConnection('127.0.0.1', a.cong, timeout=30)
    h.request('POST', T + 'anh', JPG, {'Cookie': a.ck, 'X-CRM': '1'})
    anh = json.loads(h.getresponse().read())['ma']
    h.close()
    cu = gui(a, P, 'Bí mật cũ của dự án', anh=[[anh, 100, 50]])
    tl = gui(b, P, 'Trả lời cũ bí mật', goc=cu)
    a.post(T + 'ghim', {'id': cu, 'co': True})
    kt('không thêm người ngoài dự án', a.post(T + 'nhom/them', {'id': P, 'nguoi': [ID['la']]})[0] == 400)
    kt('thành viên thường không thêm được người', b.post(T + 'nhom/them', {'id': P, 'nguoi': [ID['c']]})[0] == 403)
    stt = c.get(T + 'phong')[1]['stt']
    kt('thêm người trong dự án', a.post(T + 'nhom/them', {'id': P, 'nguoi': [ID['c']]})[0] == 200)

    # Người mới không thấy tin cũ ở bất cứ đường nào
    lo = lambda r: 'bí mật' in json.dumps(r, ensure_ascii=False).lower()  # noqa: E731
    for ten, dg in (('mở nhóm', f'tin?p={P}'), ('danh sách phòng', 'phong'), ('tìm', 'tim?q=bi%20mat'), ('chủ đề', f'chu-de?goc={cu}'), ('trả lời trong chủ đề', f'chu-de?goc={tl}'), ('chủ đề của tôi', 'chu-de-cua-toi'), ('chờ tin', f'cho?tu={stt}&lau=0'), ('quanh một tin', f'tin?p={P}&quanh={cu}')):
        kq = c.get(T + dg)
        kt('người mới không đọc được tin cũ qua ' + ten, not lo(kq[1]), kq)
    kt('người mới không xem được ảnh cũ', c.get(T + f'anh?ma={anh}')[0] == 404 and b.get(T + f'anh?ma={anh}')[0] == 200)
    for ten, dg, th in (('chuyển tiếp', 'chuyen', {'id': cu, 'nguoi': [ID['b']]}), ('trả lời', 'gui', {'p': P, 'nd': 'x', 'goc': cu, 'khoa': secrets.token_hex(8)}), ('ghim', 'ghim', {'id': cu, 'co': True}), ('thả icon', 'icon', {'id': cu, 'icon': '👍'})):
        kt(f'người mới không {ten} được tin cũ', c.post(T + dg, th)[0] in (400, 403, 404), c.post(T + dg, th))
    moi = gui(a, P, 'Tin sau khi C vào')
    kt('người mới thấy tin từ lúc vào', 'Tin sau khi C vào' in json.dumps(c.get(T + f'tin?p={P}')[1], ensure_ascii=False) and phong(c, P)['chua'] == 1)
    sau = gui(b, P, 'Trả lời mới', goc=cu)
    kq = c.get(T + f'cho?tu={stt}&lau=0')
    kt('có trả lời mới vào tin cũ thì tin gốc vẫn không lộ', not lo(kq[1]) and not lo(c.get(T + f'chu-de?goc={sau}')[1]), kq)

    # Chuyển tin ra ngoài dự án
    ngoai = a.post(T + 'nhom', {'ten': 'Nhóm chung', 'nguoi': [ID['b'], ID['la']]})[1]['phong']['id']
    kt('không chuyển tin dự án cho người ngoài hay nhóm có người ngoài', a.post(T + 'chuyen', {'id': moi, 'nguoi': [ID['la']]})[0] == 403 and a.post(T + 'chuyen', {'id': moi, 'phong': [ngoai]})[0] == 403 and a.post(T + 'chuyen', {'id': moi, 'nguoi': [ID['b']]})[0] == 200)

    # Gắn dự án cho nhóm đã có
    kt('chỉ trưởng nhóm gắn dự án', b.post(T + 'nhom/du-an', {'id': ngoai, 'da': DA})[0] == 403)
    r = a.post(T + 'nhom/du-an', {'id': ngoai, 'da': DA})
    kt('có người ngoài thì hỏi lại, chưa đổi gì', [n['id'] for n in r[1].get('ngoai', [])] == [ID['la']] and phong(la, ngoai) and not phong(a, ngoai)['da'], r)
    kt('đồng ý thì gắn và mời người ngoài ra', a.post(T + 'nhom/du-an', {'id': ngoai, 'da': DA, 'moi_ra': True})[1]['phong']['da'] == DA and phong(la, ngoai) is None and la.get(T + f'tin?p={ngoai}')[0] == 404)
    kt('nhóm dự án không nhận tin hệ thống dự án khác', a.post(T + 'nhom/tin-ht', {'id': P, 'ds': [['khac', 'camp']]})[0] == 400)

    # Mở Chat trong một dự án: chỉ nhóm của dự án đó, nhóm chung và nhắn riêng
    sql("INSERT INTO du_an(id,ma,ten,bat) VALUES(2,'du-an-hai','Dự án Hai',1)")
    for t in ('a', 'la'):
        sql('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,2,?,1)', ID[t], 950 + ID[t])
    d = {t: n.get(T + 'phong')[1] for t, n in (('a', a), ('b', b), ('la', la), ('chu', chu))}
    nhanh = {t: {i['ten'] for i in v['nhanh']} & {'Thử nghiệm', 'Dự án Hai'} for t, v in d.items()}
    kt('chọn nhanh chỉ có dự án của mình', nhanh['a'] == {'Thử nghiệm', 'Dự án Hai'} and nhanh['b'] == {'Thử nghiệm'} and nhanh['la'] == {'Dự án Hai'}, nhanh)
    kt('không gửi tên dự án khác ra máy người ngoài', 'Dự án Hai' not in json.dumps(d['b'], ensure_ascii=False) and 'Thử nghiệm' not in json.dumps(d['la'], ensure_ascii=False))
    hai = a.post(T + 'nhom', {'ten': 'Việc bên kia', 'da': 'du-an-hai', 'nguoi': [ID['la']]})[1]['phong']['id']
    quen = a.post(T + 'nhom', {'ten': 'Sale DỰ ÁN HAI ca tối', 'nguoi': [ID['la']]})[1]['phong']
    cty = a.post(T + 'nhom', {'ten': 'Cả công ty', 'nguoi': [ID['b'], ID['la']]})[1]['phong']
    kt('nhóm chưa gắn mà tên nhắc dự án thì đánh dấu', quen.get('nen') == ['du-an-hai'] and 'nen' not in cty and 'nen' not in phong(a, hai), (quen, cty))
    goc_ = {p: gui(a, p, 'dưa hấu') for p in (P, hai, quen['id'], cty['id'])}
    tim = lambda da: {t['p'] for t in a.get(T + f'tim?q=dua+hau&da={da}')[1]['ds']}  # noqa: E731
    kt('tìm ở Trung tâm thấy mọi nhóm của mình', tim('') == set(goc_), tim(''))
    kt('tìm trong dự án không ra nhóm dự án khác', tim(DA) == {P, cty['id']} and tim('du-an-hai') == {hai, quen['id'], cty['id']}, (tim(DA), tim('du-an-hai')))
    for p, i in goc_.items():
        gui(a, p, 'trả lời', goc=i)
    cd = lambda da: {r['goc']['p'] for r in a.get(T + f'chu-de-cua-toi?da={da}')[1]['ds']} & set(goc_)  # noqa: E731
    kt('chủ đề trong dự án cũng vậy', cd('') == set(goc_) and cd(DA) == {P, cty['id']} and cd('du-an-hai') == {hai, quen['id'], cty['id']}, (cd(''), cd(DA)))
    for p in (hai, cty['id']):
        a.post(T + 'viec', {'p': p, 'nd': 'Việc ở ' + str(p), 'ai': [ID['la']]})
    vi = lambda da: (lambda r: (r['tong'], {t['p'] for t in r['ds']}))(a.get(T + f'viec?cua=giao&da={da}')[1])  # noqa: E731
    kt('việc giao trong dự án cũng vậy, tổng số khớp', hai in vi('')[1] and hai not in vi(DA)[1] and cty['id'] in vi(DA)[1] and vi('')[0] == vi(DA)[0] + 1, (vi(''), vi(DA)))
    kt('mã dự án lạ không mở thêm gì', la.get(T + "tim?q=dua+hau&da=x'%20OR%201=1")[0] == 200 and P not in {t['p'] for t in la.get(T + 'tim?q=dua+hau&da=thu-nghiem')[1]['ds']})
    gui(a, hai, f"<@{ID['la']}> xem giúp")
    # Chuông ghi ở luồng nền (trao_doi_bao, chat-sau): máy bận thì tới chậm hơn câu trả lời, nên chờ tối đa 5 giây
    for _ in range(50):
        if sql("SELECT 1 FROM tb_tin WHERE loai='nhac_ten' LIMIT 1"):
            break
        time.sleep(0.1)
    tb = sql("SELECT * FROM tb_tin WHERE loai='nhac_ten' ORDER BY id DESC LIMIT 1") if 'loai' in {r[1] for r in sql('PRAGMA table_info(tb_tin)')} else []
    kt('chuông không nêu tên nhóm của dự án', bool(tb) and 'Việc bên kia' not in str(tb) and 'một nhóm chat' in str(tb), tb)
    for t in ('a', 'la'):
        sql('DELETE FROM thanh_vien WHERE tai_khoan_id=? AND du_an_id=2', ID[t])

    # Rút khỏi dự án: ra khỏi mọi nhóm của dự án ngay, trưởng nhóm có người thay
    stt = a.get(T + 'phong')[1]['stt']
    sql('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=? AND du_an_id=(SELECT id FROM du_an WHERE ma=?)', ID['a'], DA)
    kt('rút khỏi dự án: không đọc, không gửi được nữa', a.get(T + f'tin?p={P}')[0] == 404 and a.post(T + 'gui', {'p': P, 'nd': 'x', 'khoa': secrets.token_hex(8)})[0] == 404 and a.get(T + f'anh?ma={anh}')[0] == 404 and phong(a, P) is None)
    kt('máy đang mở nhận tin là đã ra', set(a.get(T + f'cho?tu={stt}&lau=0')[1].get('ra', [])) == {P, ngoai})
    kt('nhóm còn trưởng nhóm', phong(b, P)['truong'] == 1, phong(b, P))
    kt('nhắn riêng không bị ảnh hưởng', a.post(T + 'rieng', {'nguoi': ID['b']})[0] == 200)
    sql('UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id=?', ID['a'])
    kt('vào lại dự án không tự vào lại nhóm', phong(a, P) is None)
    sql('DELETE FROM thanh_vien WHERE tai_khoan_id=?', ID['c'])
    kt('xóa khỏi dự án cũng ra khỏi nhóm', c.get(T + f'tin?p={P}')[0] == 404)
