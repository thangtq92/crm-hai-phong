"""Kiểm quyền nhóm chat khi người và dự án thay đổi: hạ vai Chủ hệ thống, vào lại nhóm, chủ đề của tin cũ, dự án đang tắt, phiếu việc cũ, tin nhắc hạn, gỡ dự án, trưởng nhóm bị khóa.
Chạy: python -X utf8 -B trung_tam/kiem/trao_doi_quyen_kiem.py"""
import datetime as dt
import json
import os
import secrets
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402

T, V, DA = '/tt/api/tc/', '/tt/api/viec/', 'thu-nghiem'
lo = lambda r: 'mật' in json.dumps(r, ensure_ascii=False)  # noqa: E731
with May(8734) as m:
    kt = m.kt
    chu, a, b, c, la = (m.nguoi(t) for t in ('chu', 'a', 'b', 'c', 'la'))
    ID = {t: n.get(T + 'phong')[1]['toi'] for t, n in (('chu', chu), ('a', a), ('b', b), ('c', c), ('la', la))}

    def sql(lenh, *ts):
        d = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
        try:
            return d.execute(lenh, ts).fetchall()
        finally:
            d.close()

    def ok(r):
        assert r[0] == 200, r
        return r[1]

    gui = lambda u, p, nd, **k: ok(u.post(T + 'gui', {'p': p, 'nd': nd, 'khoa': secrets.token_hex(8), **k}))['tin']['id']  # noqa: E731
    phong = lambda u, p: next((i for i in u.get(T + 'phong')[1]['phong'] if i['id'] == p), None)  # noqa: E731
    nhom = lambda u, ten, *ai, **k: ok(u.post(T + 'nhom', {'ten': ten, 'nguoi': [ID[i] for i in ai], **k}))['phong']['id']  # noqa: E731
    them = lambda u, p, i, **k: ok(u.post(T + 'nhom/them', {'id': p, 'nguoi': [ID[i]], **k}))  # noqa: E731
    bot = lambda u, p, i: ok(u.post(T + 'nhom/bot', {'id': p, 'nguoi': ID[i]}))  # noqa: E731
    mai = (dt.datetime.now() + dt.timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
    giao = lambda u, p, nd, ai, **k: ok(u.post(T + 'viec', {'p': p, 'nd': nd, 'ai': [ID[ai]], **k}))['tin']['id']  # noqa: E731

    for i, ma in ((1, DA), (2, 'khac')):
        sql('INSERT INTO du_an(id,ma,ten,bat) VALUES(?,?,?,1)', i, ma, 'Dự án ' + ma)
        for t in ('a', 'b', 'c'):
            sql('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,?,?,1)', ID[t], i, 900 + ID[t])

    # 1. Hạ vai Chủ hệ thống
    P = nhom(chu, 'Nhóm dự án', 'a', 'b', da=DA)
    chung = nhom(chu, 'Nhóm chung', 'a')
    kt('Chủ hệ thống vào được nhóm dự án dù không ở dự án', phong(chu, P)['truong'] == 1)
    sql("UPDATE tai_khoan SET vai_he_thong='' WHERE id=?", ID['chu'])
    kt('hạ vai Chủ hệ thống: ra khỏi nhóm dự án ngay', chu.get(T + f'tin?p={P}')[0] == 404 and phong(chu, P) is None)
    kt('hạ vai: nhóm chung vẫn ở, nhóm dự án có trưởng nhóm mới', phong(chu, chung)['truong'] == 1 and phong(a, P)['truong'] == 1)
    sql("UPDATE tai_khoan SET vai_he_thong='chu' WHERE id=?", ID['chu'])
    sql('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,1,999,1)', ID['chu'])
    them(a, P, 'chu')
    sql("UPDATE tai_khoan SET vai_he_thong='' WHERE id=?", ID['chu'])
    kt('hạ vai nhưng có ở dự án thì vẫn trong nhóm', phong(chu, P) is not None)
    sql("UPDATE tai_khoan SET vai_he_thong='chu' WHERE id=?", ID['chu'])

    # 2. Rời nhóm rồi được thêm lại, không kèm tin cũ
    gui(a, P, 'Bí mật cũ')
    w = giao(a, P, 'Việc của B', 'b', han=mai)
    w2 = giao(a, P, 'Việc mật của chu', 'chu')
    bot(a, P, 'b')
    them(a, P, 'b')
    r = b.get(T + 'viec?cua=toi')[1]
    kt('vào lại: việc cũ của mình còn trong danh sách, đủ phần việc', [t['id'] for t in r['ds']] == [w] and 'viec' in r['ds'][0] and r['tong'] == 1 == b.get(T + 'phong')[1]['so']['viec'], r)
    kt('vào lại: chỉ thấy việc của mình, không thấy tin hay việc cũ của người khác', not lo(b.get(T + f'tin?p={P}')[1]) and b.get(T + f'chu-de?goc={w2}')[0] == 404 and b.get(T + f'chu-de?goc={w}')[0] == 200)
    kt('vào lại: việc của người khác không đụng được', b.post(T + 'icon', {'id': w2, 'icon': '👍', 'co': True})[0] == 404 and b.post(T + 'ghim', {'id': w2, 'co': True})[0] == 404)
    kt('vào lại: bấm Xong được', b.post(T + 'viec/xong', {'id': w, 'xong': True, 'kq': 'Đã làm'})[0] == 200 and b.get(T + 'phong')[1]['so']['viec'] == 0)
    kt('xong rồi xóa ở phía mình: mục đã xong vẫn giữ, đủ phần việc', b.post(T + 'xoa', {'id': w})[0] == 200 and all('viec' in t for t in b.get(T + 'viec?cua=toi&xong=1')[1]['ds']) and w not in [t['id'] for t in b.get(T + f'tin?p={P}')[1]['ds']])
    ok(a.post(T + 'viec/xong', {'id': w, 'nguoi': ID['b'], 'xong': False}))
    kt('người giao mở lại việc thì người làm thấy lại tin', w in [t['id'] for t in b.get(T + f'tin?p={P}')[1]['ds']] and [t['id'] for t in b.get(T + 'viec?cua=toi')[1]['ds']] == [w] and b.get(T + 'phong')[1]['so']['viec'] == 1)
    w3 = giao(b, P, 'Việc B giao', 'a')
    bot(a, P, 'b')
    kt('đang ở ngoài nhóm thì không thấy cả việc của mình', b.get(T + 'viec?cua=giao')[1]['ds'] == [] and b.get(T + f'chu-de?goc={w3}')[0] == 404)
    them(a, P, 'b')
    kt('vào lại: người giao cũng thấy việc mình giao', w3 in [t['id'] for t in b.get(T + 'viec?cua=giao')[1]['ds']] and b.post(T + 'viec/xong', {'id': w3, 'nguoi': ID['a'], 'xong': True, 'kq': 'Xong'})[0] == 200)

    # 3. Được nhắc tên trong chủ đề của tin gốc cũ
    goc = gui(a, P, 'Gốc bí mật')
    gui(a, P, 'Trả lời bí mật', goc=goc)
    them(a, P, 'c')
    kt('chưa có trả lời nào thấy được thì chủ đề vẫn đóng', c.get(T + f'chu-de?goc={goc}')[0] == 404 and c.post(T + 'gui', {'p': P, 'nd': 'x', 'goc': goc, 'khoa': secrets.token_hex(8)})[0] == 404)
    tl = gui(a, P, f"<@{ID['c']}> xem giúp", goc=goc)
    kt('có trả lời nhắc tên: báo một chủ đề mới', c.get(T + 'phong')[1]['so']['chu_de'] == 1)
    ma, r = c.get(T + f'chu-de?goc={goc}')
    kt('mở được chủ đề, chỉ thấy trả lời mới, nội dung gốc vẫn che', ma == 200 and [t['id'] for t in r['ds']] == [tl] and r['goc'].get('an') == 2 and 'nd' not in r['goc'] and not lo(r), r)
    kt('đọc xong thì số chủ đề về 0', c.post(T + 'xem', {'goc': goc, 'den': tl})[1]['so']['chu_de'] == 0)
    kt('trả lời được, vẫn không ghim hay chuyển tin gốc', c.post(T + 'gui', {'p': P, 'nd': 'Rồi nhé', 'goc': goc, 'khoa': secrets.token_hex(8)})[0] == 200 and c.post(T + 'ghim', {'id': goc, 'co': True})[0] == 404 and c.post(T + 'chuyen', {'id': goc, 'nguoi': [ID['b']]})[0] == 404)

    # 5. Phiếu việc của nhóm và phiếu chia sẻ vào nhóm
    G = nhom(a, 'Nhóm phiếu', 'b')
    t = giao(a, G, 'Phiếu mật của nhóm', 'b', han=mai, chi_tiet={'xong_khi': 'Có bản mật', 'con': [{'ten': 'Việc con mật'}]})
    cu = sql('SELECT viec_id FROM tc_viec WHERE tin_id=?', t)[0][0]
    con = sql('SELECT id FROM giao_viec WHERE cha_id=?', cu)[0][0]
    R = nhom(a, 'Nhóm riêng của a, b', 'b')
    t = giao(a, R, 'Phiếu mật chia sẻ', 'b', han=mai, chi_tiet={'xong_khi': 'Có bản mật'})
    chia = sql('SELECT viec_id FROM tc_viec WHERE tin_id=?', t)[0][0]
    sql("INSERT INTO giao_viec_nguoi VALUES(?,'phong',?,?,?)", chia, G, ID['a'], dt.datetime.now().isoformat(timespec='seconds'))
    kt('người trong nhóm đọc được phiếu', la.get(V + f'mot?id={cu}')[0] != 200 and b.get(V + f'mot?id={cu}')[0] == 200, b.get(V + f'mot?id={cu}'))
    time.sleep(1.1)
    them(a, G, 'la')
    kq = [la.get(V + f'mot?id={i}') for i in (cu, con, chia)]
    kt('người mới không đọc được phiếu, việc con, phiếu chia sẻ có từ trước', all(i[0] != 200 and not lo(i[1]) for i in kq), kq)
    kt('người mới không thấy phiếu cũ ở bảng việc của nhóm', not lo(la.get(V + f'bang?phong={G}')[1]))
    t = giao(a, G, 'Phiếu mới của nhóm', 'b', han=mai, chi_tiet={'xong_khi': 'Có bản mới'})
    moi = sql('SELECT viec_id FROM tc_viec WHERE tin_id=?', t)[0][0]
    kt('người mới đọc được phiếu từ lúc vào', la.get(V + f'mot?id={moi}')[0] == 200, la.get(V + f'mot?id={moi}'))
    bot(a, G, 'la')
    kt('ra khỏi nhóm thì thôi đọc phiếu', la.get(V + f'mot?id={moi}')[0] != 200)
    them(a, G, 'la', tin_cu=True)
    kt('được xem tin cũ thì đọc được cả phiếu cũ', all(la.get(V + f'mot?id={i}')[0] == 200 for i in (cu, con, chia)))

    # 6. Tin nhắc hạn không chép lời việc
    w = giao(a, P, 'Việc bí mật sắp hạn', 'b', han=mai)
    qua = (dt.datetime.now() - dt.timedelta(minutes=3)).strftime('%Y-%m-%dT%H:%M')
    sql('UPDATE tc_viec SET han=? WHERE tin_id=?', qua, w)
    nh = []
    for _ in range(80):
        nh = sql("SELECT id,nd FROM tc_tin WHERE phong_id=? AND kieu='ht' AND chuyen LIKE ?", P, f'%"viec": {w}}}%')
        if nh:
            break
        time.sleep(1)
    kt('tin nhắc hạn có người và giờ, không có lời việc', len(nh) == 1 and f"<@{ID['b']}>" in nh[0][1] and qua[11:] in nh[0][1] and 'mật' not in nh[0][1], nh)
    if nh:
        ok(a.post(T + 'sua', {'id': w, 'nd': 'Việc bí mật đổi tên'}))
        kt('đổi tên việc: tin nhắc giữ nguyên người và giờ', sql('SELECT nd FROM tc_tin WHERE id=?', nh[0][0])[0][0] == nh[0][1])

    # 4. Dự án đang tắt
    sql('UPDATE du_an SET bat=0 WHERE ma=?', DA)
    p, tin = phong(a, P), sql('SELECT COUNT(*) FROM tc_tin WHERE phong_id=?', P)
    kt('dự án tắt: nhóm vẫn gắn, vẫn có tên dự án và danh sách người để thêm', p['da'] == DA and p['da_ten'] == 'Dự án ' + DA and ID['b'] in a.get(T + 'phong')[1]['da_ai'][DA], p)
    kt('lưu lại đúng dự án đang có: không lỗi, không ghi gì', a.post(T + 'nhom/du-an', {'id': P, 'da': DA})[0] == 200 and phong(a, P)['da'] == DA and sql('SELECT COUNT(*) FROM tc_tin WHERE phong_id=?', P) == tin and sql('SELECT moc FROM tc_phong WHERE id=?', P) == [(0,)])
    sql('UPDATE du_an SET bat=1 WHERE ma=?', DA)

    # 7. Đổi, gỡ dự án: tin tới lúc đó không mở cho người thêm sau
    kt('thêm người ngoài dự án vẫn bị chặn', a.post(T + 'nhom/them', {'id': P, 'nguoi': [ID['la']], 'tin_cu': True})[0] == 400)
    ok(a.post(T + 'nhom/du-an', {'id': P, 'da': ''}))
    sau = gui(a, P, 'Tin sau khi gỡ')
    them(a, P, 'la', tin_cu=True)
    r = la.get(T + f'tin?p={P}')[1]
    kt('gỡ dự án rồi cho xem tin cũ: chỉ thấy từ lúc gỡ', not lo(r) and sau in [t['id'] for t in r['ds']], r)
    kt('gỡ dự án: người đang trong nhóm vẫn đọc như trước', lo(a.get(T + f'tin?p={P}')[1]))
    K = nhom(a, 'Nhóm đổi dự án', 'b', da=DA)
    gui(a, K, 'Bí mật dự án một')
    ok(a.post(T + 'nhom/du-an', {'id': K, 'da': 'khac'}))
    them(a, K, 'c', tin_cu=True)
    kt('đổi sang dự án khác cũng giữ mốc', not lo(c.get(T + f'tin?p={K}')[1]))

    # 8. Trưởng nhóm bị khóa tài khoản
    H = nhom(a, 'Nhóm trưởng bị khóa', 'b', 'c')
    sql('UPDATE tai_khoan SET hoat_dong=0 WHERE id=?', ID['a'])
    kt('khóa trưởng nhóm: người còn dùng CRM lên thay', phong(b, H)['truong'] == 1 and phong(c, H)['truong'] == 0)
    kt('trưởng mới thêm được người', b.post(T + 'nhom/them', {'id': H, 'nguoi': [ID['la']]})[0] == 200)
    kt('trưởng còn lại duy nhất không tự bỏ quyền được', b.post(T + 'nhom/truong', {'id': H, 'nguoi': ID['b'], 'co': False})[0] == 400)
    ok(b.post(T + 'nhom/roi', {'id': H}))
    kt('trưởng rời: chọn người còn hoạt động, không chọn người bị khóa', phong(c, H)['truong'] == 1)
    sql('UPDATE tai_khoan SET hoat_dong=1 WHERE id=?', ID['a'])
    n = sql('SELECT truong FROM tc_tv WHERE phong_id=? AND tk_id=?', K, ID['b'])
    kt('nhóm dự án cũng có người thay', n == [(1,)], n)
