"""Gợi ý nhập hàng: mức bán bỏ ngày hết hàng, khi nào cần đặt, thiếu số thì không khuyên, tiền chỉ người thấy giá vốn, phiếu do người duyệt. Thử với POS Cake giả."""
import json
import os

from kiem.pancake import Gia, noi
from kiem.pos_kho import bt

H, G, NAY = 'kho-hn', 'nhap_hang', 14
VON = 91234  # giá vốn mà mẫu hàng giả đang khai


def gieo(t, cid):
    """14 ngày trước hôm nay. A1 đỏ M bán 2 cái mỗi ngày trong 10 ngày có hàng, 4 ngày hết. A1 đỏ L mỗi ngày 1 cái. B1 mỗi ngày 1 cái."""
    ngay = [r[0] for r in t.sql("WITH n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<14) SELECT date('now','localtime','-'||i||' days') FROM n")]

    def don(ngay_, ma, mau, size, sl, tt='Giao thành công'):
        t.sql("INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,created,status) VALUES(?,1,1,'x','0900000001','x','COD','',?,?)", cid, ngay_ + 'T09:00:00', tt)
        t.sql('INSERT INTO don_dong(order_id,ma,mau_sac,size,so_luong) SELECT MAX(id),?,?,?,? FROM orders', ma, mau, size, sl)
    for i, n in enumerate(ngay):
        t.sql('INSERT INTO pos_ton_luot(ngay,so) VALUES(?,144)', n)
        for v, _ in t.sql("SELECT id,sp FROM pos_bt"):
            t.sql('INSERT INTO pos_ton_ngay(ngay,bt,co) VALUES(?,?,?)', n, v, 0 if v == 'v-A1-DM' and i < 4 else 1)
        if i >= 4:
            don(n, 'A1', 'Đỏ', 'M', 2)
        don(n, 'A1', 'Đỏ', 'L', 1)
        don(n, 'B1', '', '', 1)
        don(n, 'B1', '', '', 50, 'Hủy đơn')
    return ngay, don


def kiem(t):
    ok, ql, s1, gia = t.ok, t.ql, t.s1, Gia()
    hang = [bt('A1', 'A1-DM', 'đỏ', 'M', {H: 20}), bt('A1', 'A1-DL', 'đỏ', 'L', {H: 100}), bt('B1', 'B1-T', '', '', {H: 5}), bt('C1', 'C1-T', '', '', {H: 7}),
            bt('D1', 'D1-T', '', '', {H: 4, 'kho-an': {'not_permission_view_quantity': True}})]
    gia.them['/products/variations'] = lambda q: {'success': True, 'data': hang, 'total_pages': 1, 'total_entries': len(hang)}
    gia.them['/warehouses'] = lambda q: {'success': True, 'data': [{'id': H, 'name': 'Kho thử'}, {'id': 'kho-an', 'name': 'Kho kín'}]}
    lay = noi(t, gia)
    nay = t.sql("SELECT date('now','localtime')")[0][0]
    xem = lambda m=ql, **q: m.get(G, moi_trang=100, **q)[1]
    ma = lambda k, m=ql: next(r for r in xem(m)['ds'] if r['ma'] == k)
    mot = lambda k, size='': next(b for b in ma(k)['bt'] if b['size'] == size)

    # ---------- Ghi lịch sử tồn mỗi lượt lấy ----------
    co = lambda: dict(t.sql('SELECT bt,co FROM pos_ton_ngay WHERE ngay=?', nay))
    ok('mỗi lượt lấy tồn ghi mẫu nào còn hàng', co() == {f'v-{h["display_id"]}': 1 for h in hang} and t.sql('SELECT so FROM pos_ton_luot') == [(1,)], co())

    def lay_ton():
        c = json.loads(t.sql("SELECT value FROM settings WHERE key='nguon_pancake'")[0][0])
        c['phan']['kho']['thu'] -= 700
        t.sql("UPDATE settings SET value=? WHERE key='nguon_pancake'", json.dumps(c, ensure_ascii=False))
        lay()
    hang[3]['variations_warehouses'][0]['remain_quantity'] = 0
    lay_ton()
    ok('trong ngày đã có lúc còn hàng thì không ghi thành ngày hết', co()['v-C1-T'] == 1 and t.sql('SELECT so FROM pos_ton_luot') == [(2,)])
    t.sql('DELETE FROM pos_ton_ngay')
    t.sql("INSERT INTO pos_ton_ngay(ngay,bt,co) VALUES('2020-01-01','cu',1)")
    t.sql('DELETE FROM pos_ton_luot')
    hang[4]['variations_warehouses'][0]['remain_quantity'] = 0
    lay_ton()
    ok('hết hàng ghi 0; kho kia không xem được số thì không ghi là hết; dọn sổ quá hạn', co().get('v-C1-T') == 0 and 'v-D1-T' not in co() and not t.sql("SELECT 1 FROM pos_ton_ngay WHERE bt='cu'"), co())
    hang[3]['variations_warehouses'][0]['remain_quantity'], hang[4]['variations_warehouses'][0]['remain_quantity'] = 7, 4
    lay_ton()

    # ---------- Chưa nhập nhà cung cấp thì không khuyên ----------
    ngay, don = gieo(t, t.khach(ql))
    d = xem()
    ok('chưa có nhà cung cấp: không khuyên mã nào, nói rõ thiếu gì', d['dem']['can'] == 0 and d['sl'] == 0 and {r['ma'] for r in xem(tt='thieu_ncc')['ds']} == {'A1', 'B1', 'C1', 'D1'} and ma('B1')['tt'] == 'thieu_ncc' and ma('B1')['thieu'] == ['ncc'], d['dem'])
    st, r = ql.post(G + '/ncc/luu', ten='Xưởng Một', cho_ngay='', toi_thieu='')
    n1 = r['id']
    ok('gán nhà cung cấp cho mã', st == 200 and ql.post(G + '/ncc/gan', ncc=n1, ma=['A1', 'B1', 'C1', 'D1'])[1]['so'] == 4)
    ok('ô để trống là chưa có, không phải 0', t.sql('SELECT cho_ngay,toi_thieu FROM nh_ncc') == [(None, None)] and ma('A1')['thieu'] == ['cho_ngay', 'toi_thieu'] and xem()['dem']['can'] == 0)
    ql.post(G + '/ncc/luu', id=n1, ten='Xưởng Một', cho_ngay=7, toi_thieu='')
    ok('còn thiếu mức tối thiểu thì vẫn chưa khuyên', ma('A1')['thieu'] == ['toi_thieu'] and xem()['dem']['can'] == 0 and ql.post(G + '/phieu/soan', ncc=n1)[0] == 400)
    ql.post(G + '/ncc/luu', id=n1, ten='Xưởng Một', cho_ngay=7, toi_thieu=100)

    # ---------- Phép tính ----------
    a = mot('A1', 'M')
    ok('bỏ 4 ngày hết hàng: 20 món trong 10 ngày là 2 món mỗi ngày, còn 10 ngày, cần đặt 2 x (7+5+14) - 20 = 32', (a['tb'], a['bo'], a['la'], a['ngay'], a['tt'], a['sl']) == (2, 4, 0, 10, 'can', 32), a)
    b = mot('A1', 'L')
    ok('còn 100 ngày thì chưa cần đặt', (b['tb'], b['ngay'], b['tt'], b['sl']) == (1, 100, 'du', 0), b)
    b = mot('B1')
    ok('đơn hủy không tính vào mức bán', (b['tb'], b['ngay'], b['tt'], b['sl']) == (1, 5, 'can', 21), b)
    ok('không bán được thì không khuyên; kho không xem được số thì ghi chưa rõ', mot('C1')['tt'] == 'khong_ban' and mot('D1')['tt'] == 'an' and xem()['biet'] == NAY == xem()['so_ngay'])
    t.sql("UPDATE pos_ton SET ban=24 WHERE bt='v-A1-DM'")
    ok('đúng bằng 12 ngày thì cần đặt', (mot('A1', 'M')['ngay'], mot('A1', 'M')['tt']) == (12, 'can'))
    t.sql("UPDATE pos_ton SET ban=25 WHERE bt='v-A1-DM'")
    ok('hơn 12 ngày thì chưa cần', mot('A1', 'M')['tt'] == 'du')
    ql.post(G + '/luat', du_phong=6, ban_them=10)
    a = mot('A1', 'M')
    ok('đổi số ngày dự phòng, số ngày bán thêm thì tính lại', (a['tt'], a['sl']) == ('can', 2 * (7 + 6 + 10) - 25) and ql.post(G + '/luat', du_phong=-1, ban_them=10)[0] == 400 and ql.post(G + '/luat', du_phong=5, ban_them=0)[0] == 400, a)
    ql.post(G + '/luat', du_phong=5, ban_them=14)
    t.sql("UPDATE pos_ton SET ban=20 WHERE bt='v-A1-DM'")
    t.sql("UPDATE pos_ton SET dat=10 WHERE bt='v-A1-DM'")
    ok('đang đặt mua đủ rồi thì không khuyên đặt nữa', mot('A1', 'M')['tt'] == 'dang_ve' and xem()['dem']['dang_ve'] == 1, mot('A1', 'M'))
    t.sql("UPDATE pos_ton SET dat=0 WHERE bt='v-A1-DM'")

    # ---------- Thiếu lịch sử tồn thì nói rõ, không đoán ----------
    t.sql('UPDATE pos_ton_luot SET so=47 WHERE ngay=?', ngay[0])
    a = mot('A1', 'M')
    ok('ngày đọc chưa đủ lượt: không dám nói là hết, giữ trong mẫu', (a['bo'], a['la'], a['tb']) == (3, 1, 1.82) and xem()['biet'] == 13, a)
    t.sql('UPDATE pos_ton_luot SET so=144')
    t.sql('DELETE FROM pos_ton_ngay WHERE ngay<?', nay)
    a, b, c = mot('A1', 'M'), mot('A1', 'L'), mot('C1')
    ok('không có lịch sử: hàng còn nhiều ghi chưa rõ chứ không ghi chưa cần', (a['tb'], a['la'], a['tt'], b['tt'], c['tt']) == (1.43, 14, 'chua_ro', 'chua_ro', 'chua_ro'), (a, b, c))
    ok('mức thấp nhất đã cần đặt thì vẫn báo cần đặt', mot('B1')['tt'] == 'can')
    do = ql.get(G + '/do')[1]
    ok('số đo hết hàng: chưa biết ngày nào thì không nói 0 ngày hết', all(r['biet'] == 0 for r in do['het_hang']['ds']) and len(do['het_hang']['ds']) == 2, do)
    for i, n in enumerate(ngay):
        for v, in t.sql('SELECT id FROM pos_bt'):
            t.sql('INSERT INTO pos_ton_ngay(ngay,bt,co) VALUES(?,?,?)', n, v, 0 if v == 'v-A1-DM' and i < 4 or v == 'v-B1-T' and i < 12 else 1)
    b = mot('B1')
    ok('hết hàng gần cả kỳ thì chưa tính mức bán', (b['tt'], b['tb'], b['sl']) == ('it_ngay', None, 0), b)
    do = {r['ma']: r for r in ql.get(G + '/do')[1]['het_hang']['ds']}
    ok('số đo: B1 hết sạch 12 ngày, A1 thiếu size 4 ngày nhưng chưa hết sạch', [(do[m]['biet'], do[m]['het'], do[m]['thieu']) for m in ('B1', 'A1')] == [(14, 12, 12), (14, 0, 4)] and do['A1']['so'] == 34, do)
    t.sql("UPDATE pos_ton_ngay SET co=1 WHERE bt='v-B1-T'")
    don(ngay[5], 'B1', 'Tím', 'S', 3)
    ok('món bán không khớp màu, size nào: báo số món', ma('B1')['lac'] == 3)
    t.sql("DELETE FROM don_dong WHERE mau_sac='Tím'")

    # ---------- Hàng quá 60 ngày chưa bán ----------
    ok('có đơn chưa đủ 60 ngày thì nói chưa đủ', ql.get(G + '/do')[1]['nam_lau']['du'] is False)
    c = json.loads(t.sql("SELECT value FROM settings WHERE key='nguon_pancake'")[0][0])
    t.sql("UPDATE settings SET value=? WHERE key='nguon_pancake'", json.dumps({**c, 'tu_ngay': '2020-01-01'}, ensure_ascii=False))
    cu = t.sql("SELECT date('now','localtime','-70 days')")[0][0]
    don(cu, 'C1', '', '', 1)
    n = ql.get(G + '/do')[1]['nam_lau']
    ok('C1 còn 9 cái trong kho, đơn cuối 70 ngày trước; D1 chưa từng bán thì chỉ đếm riêng', (n['du'], n['so'], n['tien'], n['thieu_von'], n['chua_ro']) == (True, 9, 9 * VON, 0, 1) and [r['ma'] for r in n['ds']] == ['C1'], n)
    t.sql("UPDATE san_pham SET gia_von=NULL WHERE ma='C1'")
    n = ql.get(G + '/do')[1]['nam_lau']
    ok('thiếu giá vốn thì ghi thiếu', (n['tien'], n['thieu_von'], n['ds'][0]['tien']) == (0, 1, None), n)

    # ---------- Tiền và quyền ----------
    d = xem(tt='can')
    ok('tiền dự kiến = số nên đặt nhân giá vốn', {r['ma']: r['tien'] for r in d['ds']} == {'A1': 32 * VON, 'B1': 21 * VON} and [(n['id'], n['so_ma'], n['sl'], n['tien'], n['thieu_von']) for n in d['ncc']] == [(n1, 2, 53, 53 * VON, 0)], d)
    t.sql("UPDATE san_pham SET gia_von=0 WHERE ma='B1'")
    d = xem(tt='can')
    ok('mã thiếu giá vốn: không coi là 0đ', {r['ma']: r['tien'] for r in d['ds']} == {'A1': 32 * VON, 'B1': None} and (d['ncc'][0]['tien'], d['ncc'][0]['thieu_von']) == (32 * VON, 1), d['ncc'])
    chu = json.dumps([xem(s1), s1.get(G + '/do')[1]], ensure_ascii=False)
    ok('sale thấy mã cần đặt, không thấy tiền, giá vốn, nhà cung cấp', xem(s1)['dem']['can'] == 2 and not any(k in chu for k in ('"tien"', 'gia_von', 'thieu_von', 'Xưởng', str(VON), str(32 * VON), 'ds_ncc')), chu[:300])
    ok('sale tìm theo tên nhà cung cấp không ra gì để dò', xem(s1, q='xuong mot')['tong'] == 0 and xem(q='xuong mot')['tong'] == 4)
    ok('sale không xem, không sửa được phiếu, nhà cung cấp, mức', all(s1.get(f'{G}/{p}')[0] == 403 for p in ('ncc', 'phieu', 'phieu/mot?id=1')) and all(s1.post(f'{G}/{p}', id=1, ncc=n1, ban=1, ma=['A1'])[0] == 403 for p in ('luat', 'ncc/luu', 'ncc/gan', 'phieu/soan', 'phieu/sua', 'phieu/duyet', 'phieu/bo', 'phieu/ve')))
    ok('chưa đăng nhập thì bị chặn', all(t.la.get(p)[0] == 401 for p in (G, G + '/do', G + '/phieu')))

    # ---------- Phiếu đặt ----------
    st, r = ql.post(G + '/phieu/soan', ncc=n1)
    p1 = r.get('id')
    p = ql.get(G + '/phieu/mot', id=p1)[1]
    ok('soạn phiếu theo màu, size, chờ người duyệt', st == 200 and p['tt'] == 'nhap' and [(r['ma'], r['mau'], r['size'], r['sl'], r['ton']) for r in p['dong']] == [('A1', 'Đỏ', 'M', 32, 20), ('B1', '', '', 21, 5)] and (p['sl'], p['tien'], p['thieu_von'], p['toi_thieu']) == (53, 32 * VON, 1, 100), p)
    ok('không soạn hai phiếu cho một nhà cung cấp', ql.post(G + '/phieu/soan', ncc=n1)[0] == 409 and xem()['ds_ncc'][0]['phieu'] == p1)
    ok('phiếu chưa duyệt không làm mất lời khuyên', mot('A1', 'M')['tt'] == 'can')
    id_a, id_b = (r['id'] for r in p['dong'])
    n2 = ql.post(G + '/ncc/luu', ten='Xưởng Hai', cho_ngay=7, toi_thieu=0)[1]['id']
    ql.post(G + '/ncc/gan', ncc=n2, ma=['B1'])
    p2 = ql.post(G + '/phieu/soan', ncc=n2)[1]['id']
    la = ql.get(G + '/phieu/mot', id=p2)[1]['dong'][0]['id']
    ok('dòng của phiếu khác, số âm, chữ thì từ chối', [ql.post(G + '/phieu/sua', id=p1, ban=1, dong=[{'id': i, 'sl': s}])[0] for i, s in ((la, 1), (id_a, -1), (id_a, 'x'))] == [400] * 3 and t.sql('SELECT sl FROM nh_dong WHERE id=?', la) == [(21,)])
    st, r = ql.post(G + '/phieu/sua', id=p1, ban=1, dong=[{'id': id_a, 'sl': 40}, {'id': id_b, 'sl': 0}], ghi_chu='Gọi trước')
    ok('người sửa số lượng', st == 200 and r['ban'] == 2 and ql.get(G + '/phieu/mot', id=p1)[1]['tien'] == 40 * VON)
    ok('duyệt theo bản cũ thì không cho', ql.post(G + '/phieu/duyet', id=p1, ban=1)[0] == 409)
    ok('duyệt đúng bản', ql.post(G + '/phieu/duyet', id=p1, ban=2)[0] == 200 and ql.post(G + '/phieu/duyet', id=p1, ban=3)[0] == 409 and ql.post(G + '/phieu/sua', id=p1, ban=3, dong=[])[0] == 409)
    ok('màn còn mở bản chờ duyệt thì không bỏ được phiếu người khác vừa duyệt', ql.post(G + '/phieu/bo', id=p1, ban=2)[0] == 409 and t.sql('SELECT tt FROM nh_phieu WHERE id=?', p1) == [('duyet',)])
    t.sql("UPDATE san_pham SET gia_von=5 WHERE ma='A1'")
    ok('phiếu đã duyệt giữ giá vốn lúc duyệt', ql.get(G + '/phieu/mot', id=p1)[1]['tien'] == 40 * VON)
    a = mot('A1', 'M')
    ok('đã duyệt thì tính là đang đặt, không khuyên lại', (a['tt'], a['dang_dat']) == ('dang_ve', 40), a)
    t.sql("UPDATE nh_phieu SET chot_luc=date('now','localtime','-13 days') WHERE id=?", p1)
    ok('quá ngày chờ cộng dự phòng mà chưa báo hàng về thì khuyên lại', mot('A1', 'M')['tt'] == 'can')
    t.sql("UPDATE nh_phieu SET chot_luc=date('now','localtime') WHERE id=?", p1)
    ok('hàng đã về thì thôi tính là đang đặt', ql.post(G + '/phieu/ve', id=p1)[0] == 200 and mot('A1', 'M')['tt'] == 'can' and ql.post(G + '/phieu/bo', id=p1, ban=4)[0] == 409)
    ql.post(G + '/phieu/sua', id=p2, ban=1, dong=[{'id': la, 'sl': 0}])
    ok('phiếu không còn món nào thì không duyệt được, bỏ được', ql.post(G + '/phieu/duyet', id=p2, ban=2)[0] == 400 and ql.post(G + '/phieu/bo', id=p2, ban=2)[0] == 200 and ql.get(G + '/phieu', tt='bo')[1]['tong'] == 1)
    ok('phân trang phiếu ở máy chủ', (lambda r: (r['tong'], r['trang'], len(r['ds'])))(ql.get(G + '/phieu', moi_trang=1, trang=9)[1]) == (2, 2, 1))
    ok('id lạ, trùng tên, mã lạ', ql.get(G + '/phieu/mot', id=999)[0] == 404 and ql.post(G + '/ncc/luu', ten='xưởng hai')[0] == 400 and ql.post(G + '/ncc/luu', id=999, ten='La')[0] == 404
       and ql.post(G + '/ncc/gan', ncc=n1, ma=['khong-co'])[0] == 400 and ql.post(G + '/ncc/gan', ncc=999, ma=['A1'])[0] == 404 and ql.get(G, tt='la')[0] == 400)
    ok('nhật ký có người duyệt, không ghi giá vốn', any(v == 'Duyệt phiếu đặt hàng' for v, in t.sql('SELECT viec FROM nhat_ky')) and str(VON) not in json.dumps(t.sql('SELECT chi_tiet FROM nhat_ky')))

    nk = json.dumps(t.sql("SELECT viec,chi_tiet FROM nhat_ky WHERE viec LIKE '%nhà cung cấp%' OR viec LIKE '%phiếu đặt%'"), ensure_ascii=False)
    ok('nhật ký không ghi tên, điều kiện của nhà cung cấp: người xem nhật ký có thể không có quyền giá', 'Lưu nhà cung cấp' in nk and not any(k in nk for k in ('Xưởng', 'chờ hàng', 'tối thiểu')), nk)

    if os.environ.get('NHAP_HANG_MAN'):  # chụp màn thử: lệnh nhận cổng và cookie, chạy khi máy chủ này còn mở
        import subprocess
        t.sql("UPDATE san_pham SET gia_von=91234 WHERE ma='A1'")
        ql.post(G + '/ncc/gan', ncc=n1, ma=['B1'])
        ql.post(G + '/ncc/gan', ncc='', ma=['C1', 'D1'])
        ql.post(G + '/phieu/soan', ncc=n1)
        r = subprocess.run(['node', os.environ['NHAP_HANG_MAN'], str(t.port), ql.ck, s1.ck], capture_output=True, text=True)
        ok('chụp màn', r.returncode == 0, r.stdout[-300:] + r.stderr[-300:])
        print(r.stdout)

    # ---------- Số cũ, chưa nhập tồn ----------
    ql.post('nguon/pancake/tat')
    ok('số tồn đang cũ thì không soạn phiếu', ql.post(G + '/phieu/soan', ncc=n1)[0] == 400)
    t.sql('UPDATE pos_ton SET ban=0,that=0,dat=0,ve=0,giao=0,an=0')
    ok('cửa hàng chưa nhập tồn: không coi là hết hàng', xem()['chua_nhap'] and xem()['ds'] == [] and ql.get(G + '/do')[1] == {'co': False})
    ok('không gọi lệnh ghi nào lên POS Cake', not any(g[1] == 'POST' for g in gia.goi))
    gia.sv.shutdown()
