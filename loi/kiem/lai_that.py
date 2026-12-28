"""Lãi thật theo đơn và hàng chậm bán: đơn tính tay từng đồng, đơn thiếu từng khoản, đơn hoàn, người không có quyền."""
import datetime as dt
import json

import server
from crm import quyen as Q


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


KY = dict(tu=ng(-6), den=ng(0))
MAN = ('lai/don', 'lai/cham')


def _don(t, kh, tong, phi, mon=(('goi', 1, 0),), tt='Giao thành công', loai='Bán', so_luong=None):
    """mon: (mã, số lượng, trả lại). phi None = đơn không có ở POS Cake."""
    t.sql("""INSERT INTO orders(customer_id,user_id,loai,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,closed_at,delivered)
        VALUES(?,?,?,?,'x',?,?,'A','0900000000','x','COD',?,?,?,?,?)""", kh, t.id1, loai, sum(m[1] for m in mon) if so_luong is None else so_luong, tong, tong, ng(3), tt, ng(-3) + 'T08:00:00',
          ng(-1) + 'T07:00:00', ng(-1) if tt == 'Giao thành công' else '')
    i = t.sql('SELECT MAX(id) FROM orders')[0][0]
    for ma, sl, tra in mon:
        t.sql('INSERT INTO don_dong(order_id,ma,so_luong,gia,tra) VALUES(?,?,?,?,?)', i, ma, sl, 320000, tra)
    if phi is not None:
        t.sql("INSERT INTO don_pos(order_id,shop,ma,tt_goc,phi_vc,gui_luc) VALUES(?,'77',?,3,?,?)", i, f'thu-{i}', phi, ng(-3) + 'T10:00:00')
    return i


def _bo(r):
    return tuple(r[k] for k in ('thu', 'von', 'phi_giao', 'phi_hoan', 'lai'))


def _nguoi(t, ten, quyen):
    st, d = t.ql.post('vai_tro/luu', ten=ten, quyen=[k for k in quyen if k in Q.TEN])  # có dự án không dùng mkt_tien
    t.ok('tạo vai trò ' + ten, st == 200, d)
    u = 'lt' + str(len(t.sql('SELECT 1 FROM users')))
    t.ql.post('nhan_vien/luu', name=u, username=u, role=t.sql('SELECT id FROM vai_tro WHERE ten=?', ten)[0][0], active=True, password=t.mk)
    m = type(t.ql)(t.port)
    m.post('login', username=u, password=t.mk)
    return m


def _theo_don(t):
    ok, ql = t.ok, t.ql
    lay = lambda **k: ql.get('lai/don', **{**KY, 'moi_trang': 100, **k})[1]  # noqa: E731
    phan_tich = lambda: ql.get('bao_cao/tuy_chinh', **KY, ch=json.dumps(dict(dong='trang_thai', so=['tien', 'von', 'phi', 'lai', 'giao_tien'], loc={'trang_thai': ['Giao thành công', 'Hoàn hàng']})))  # noqa: E731
    kh = t.khach()
    d = lay()
    ok('chưa có đơn: mọi số là 0, không hỏng', (d['du']['so'], d['thieu']['so'], d['du']['lai'], d['ds']) == (0, 0, 0, []), d)

    # Đơn đủ khoản, tính tay: giá vốn dầu gội 60.000
    a = _don(t, kh, 500000, 25000, (('goi', 2, 0),))                 # 500.000 - 120.000 - 25.000 = 355.000
    b = _don(t, kh, 70000, 30000)                                    # 70.000 - 60.000 - 30.000 = -20.000
    c = _don(t, kh, 250000, 35000, tt='Hoàn hàng')                   # hoàn: chỉ mất phí 35.000
    e = _don(t, kh, 50000, 20000, loai='Đổi')                        # 50.000 - 60.000 - 20.000 = -30.000
    _don(t, kh, 900000, 11000, tt='Đang giao')
    _don(t, kh, 800000, None, tt='Chờ giao')
    _don(t, kh, 700000, None, tt='Hủy đơn')
    d = lay()
    r = {i['id']: i for i in d['ds']}
    ok('chỉ liệt kê đơn đã có kết quả', set(r) == {a, b, c, e} and d['cho'] == 2, (list(r), d['cho']))
    for ten, i, dung in (('đơn lãi', a, (500000, 120000, 25000, 0, 355000)), ('đơn lỗ', b, (70000, 60000, 30000, 0, -20000)), ('đơn hoàn', c, (0, 0, 0, 35000, -35000)), ('đơn đổi', e, (50000, 60000, 20000, 0, -30000))):
        ok(f'{ten} đúng từng đồng', _bo(r[i]) == dung and r[i]['thieu'] == [], r[i])
    du = dict(so=4, hoan=1, lo=3, thu=620000, von=240000, phi_giao=75000, phi_hoan=35000, lai=270000)
    ok('tổng đúng từng đồng', d['du'] == du and d['thieu']['so'] == 0, d['du'])
    st, p = phan_tich()
    ok('khớp màn Phân tích', st == 200 and [p['tong'][k] for k in ('tien', 'von', 'phi', 'lai')] == [620000, 240000, 110000, 270000], p.get('tong', p))
    ok('nói rõ chưa trừ quảng cáo, hoa hồng', d['chua_tru'] == ['quang_cao', 'hoa_hong'], d['chua_tru'])

    # Đơn thiếu từng khoản: không có lãi, khoản thiếu để trống, tổng đơn đủ không đổi
    thieu = {}
    for ten, khoan, tham in (
            ('mã chưa khai giá vốn', ['gia_von'], (400000, 22000, (('goi', 1, 0), ('xa', 1, 0)))), ('giá vốn bằng 0', ['gia_von'], (300000, 21000, (('xit', 1, 0),))),
            ('món chưa nối với sản phẩm', ['gia_von'], (640000, 23000, (('goi', 1, 0),), 'Giao thành công', 'Bán', 2)), ('không có dòng hàng, không có phí', ['gia_von', 'phi_giao'], (200000, None, ())),
            ('phí giao bằng 0', ['phi_giao'], (320000, 0)), ('đơn không có ở POS Cake', ['phi_giao'], (320000, None)), ('đơn hoàn chưa có phí', ['phi_hoan'], (260000, 0, (('goi', 1, 0),), 'Hoàn hàng')),
            ('đơn bán 0đ', ['tien_thu'], (0, 20000)), ('khách trả lại một phần', ['tien_tra'], (640000, 24000, (('goi', 2, 1),)))):
        thieu[_don(t, kh, *tham)] = ten, khoan
    d = lay()
    r = {i['id']: i for i in d['ds']}
    cot = {'gia_von': 'von', 'phi_giao': 'phi_giao', 'phi_hoan': 'phi_hoan', 'tien_thu': 'thu'}
    for i, (ten, khoan) in thieu.items():
        ok(f'thiếu khoản, {ten}', r[i]['thieu'] == khoan and r[i]['lai'] is None and all(r[i][cot[k]] is None for k in khoan if k in cot), r[i])
    ok('đơn thiếu không lẫn vào tổng đơn đủ', d['du'] == du, d['du'])
    ok('đếm riêng đơn thiếu và từng khoản', d['thieu'] == dict(so=9, thu=2820000, khoan=dict(tien_thu=1, tien_tra=1, gia_von=4, phi_giao=3, phi_hoan=1)), d['thieu'])
    p = phan_tich()[1]
    ok('tiền đơn đủ cộng tiền đơn thiếu bằng tiền đã giao ở Phân tích', d['du']['thu'] + d['thieu']['thu'] == p['tong']['giao_tien'], p['tong'])
    for loc, so in (('du', 4), ('thieu', 9), ('lo', 3), ('hoan', 2), ('gia_von', 4), ('tien_tra', 1)):
        x = lay(loc=loc)
        ok(f'lọc {loc}', x['tong'] == so == len(x['ds']) and x['du'] == du and x['hoan'] == 2, x['tong'])
    ds = [ql.get('lai/don', **KY, moi_trang=5, trang=i)[1] for i in (1, 2, 3, 99)]
    ok('phân trang đủ, không trùng, quá trang thì về trang cuối', [len(x['ds']) for x in ds] == [5, 5, 3, 3] and len({i['id'] for x in ds[:3] for i in x['ds']}) == 13, [len(x['ds']) for x in ds])
    ok('sai mục lọc, sai số dòng, sai ngày thì báo lỗi', [ql.get('lai/don', **{**KY, **k})[0] for k in (dict(loc='bay'), dict(moi_trang=1000), dict(trang='x'), dict(tu='x'))] == [400] * 4)
    t.sql("UPDATE san_pham SET gia_von=NULL WHERE ma='goi'")
    d = lay()
    ok('bỏ giá vốn thì chỉ đơn hoàn còn đủ khoản', (d['du']['so'], d['du']['lai']) == (1, -35000), d['du'])
    t.sql("UPDATE san_pham SET gia_von=60000 WHERE ma='goi'")
    i = _don(t, kh, 640000, 25000, (('goi', 2, 0),))
    t.sql('UPDATE don_pos SET tt_goc=15 WHERE order_id=?', i)
    d = lay()
    r = next(r for r in d['ds'] if r['id'] == i)
    ok('POS Cake báo hoàn một phần mà không ghi món nào trả: vẫn là thiếu tiền trả khách, không ra lãi', (r['thieu'], r['lai']) == (['tien_tra'], None) and d['du'] == du, r)
    ok('đọc cả kỳ đơn nên xếp hàng cùng các báo cáo nặng', '/api/lai/don'.startswith(server.NANG), server.NANG)


def _cham_ban(t):
    ok, ql = t.ok, t.ql
    ok('chưa có số tồn thì nói chưa có, không bịa', (ql.get('lai/cham')[1]['co'], ql.get('lai/cham')[1]['ds']) == (False, []))
    hang = (('l-du', 200000, 60000, 10), ('l-thieu', 200000, None, 4), ('l-khong', 200000, 0, 4), ('l-lo', 100000, 120000, 3), ('l-sat', 100000, 99500, 3), ('l-chua-gia', 0, 50000, 2), ('l-het', 200000, 60000, 0))
    for ma, gia, von, ton in hang:
        t.sql('INSERT INTO san_pham(ma,ten,ngan,gia,gia_von,gia_duyet) VALUES(?,?,?,?,?,1)', ma, 'Hàng ' + ma, ma, gia, von)
        t.sql('INSERT INTO pos_bt(id,sp,ma,ma_sp,ten) VALUES(?,?,?,?,?)', 'v-' + ma, 'p-' + ma, ma, ma, ma)
        t.sql('INSERT INTO pos_ton(bt,kho,ban,that) VALUES(?,?,?,?)', 'v-' + ma, 'k1', ton, ton)
        t.sql("INSERT INTO sp_ngoai(nguon,ma_ngoai,ma) VALUES('pancake',?,?)", 'v-' + ma, ma)
    for k, v in (('nguon_pancake', dict(shop='77', bat=1)), ('nguon_pancake_kho', dict(shop='77', luc=ng(0) + 'T00:00:01'))):
        t.sql('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', k, json.dumps(v))
    truoc = t.sql('SELECT ma,gia,gia_von,gia_duyet FROM san_pham ORDER BY ma')
    d = ql.get('lai/cham', moi_trang=100)[1]
    r = {i['ma']: i for i in d['ds']}
    ok('liệt kê mã còn hàng mà không bán được, bỏ mã đã hết', set(r) == {h[0] for h in hang} - {'l-het'}, list(r))
    # 200.000 giảm 69% còn 62.000, hơn vốn 2.000; giảm 70% là đúng 60.000, hòa vốn nên không lấy
    ok('mức giảm tính tay', r['l-du']['giam'] == dict(pt=69, gia=62000, con=2000) and r['l-du']['nam'] == 600000, r['l-du'])
    ok('thiếu giá vốn hay thiếu giá bán thì không gợi ý, nói lý do', [r[k]['giam'] for k in ('l-thieu', 'l-khong', 'l-chua-gia')] == [{'vi': 'gia_von'}, {'vi': 'gia_von'}, {'vi': 'gia_ban'}] and r['l-khong']['von'] is None, r)
    ok('giá đã sát hoặc dưới vốn thì không gợi ý', r['l-lo']['giam'] == r['l-sat']['giam'] == {'vi': 'sat_von'}, r)
    ok('đếm và lọc', d['dem'] == dict(tat_ca=6, goi_y=1, khong=5) and d['thieu_von'] == 2 and [i['ma'] for i in ql.get('lai/cham', loc='goi_y')[1]['ds']] == ['l-du'], d['dem'])
    ok('phân trang', [len(ql.get('lai/cham', moi_trang=4, trang=i)[1]['ds']) for i in (1, 2)] == [4, 2])
    ok('xem xong giá không đổi', t.sql('SELECT ma,gia,gia_von,gia_duyet FROM san_pham ORDER BY ma') == truoc)
    ok('không có đường ghi', all(ql.post(p)[0] in (404, 405) for p in MAN))


def _quyen(t):
    ok = t.ok
    ok('chưa đăng nhập thì chặn', [t.la.get(p, **KY)[0] for p in MAN] == [401, 401])
    for ten, quyen, mong in (('Có tiền quảng cáo', ['dashboard', 'xem_het', 'mkt_tien', 'don', 'ghi'], [403, 403]), ('Có giá, không xem cả đội', ['don', 'cd_gia', 'ghi'], [403, 200]), ('Đủ quyền', ['don', 'cd_gia', 'xem_het', 'ghi'], [200, 200])):
        m = _nguoi(t, ten, quyen)
        kq = [m.get(p, **KY) for p in MAN]
        ok(f'{ten}: đúng quyền', [r[0] for r in kq] == mong, [r[0] for r in kq])
        ok(f'{ten}: bị chặn thì không lộ số nào', all(set(r[1]) == {'loi'} for r in kq if r[0] == 403), kq)
        if ten == 'Đủ quyền':
            ok('không có màn khách thì không nhận mã khách', all(i['kh'] is None for i in kq[0][1]['ds']) and kq[0][1]['ds'])
    kq = [t.s1.get(p, **KY) for p in MAN]
    ok('sale gọi thẳng cũng không thấy giá vốn, lãi', [r[0] for r in kq] == [403, 403] and all(set(r[1]) == {'loi'} for r in kq), kq)


def kiem(t):
    t.ok('có màn Lãi thật', t.ql.co_man('lai-that'))
    t.sql("UPDATE san_pham SET gia_von=60000 WHERE ma='goi'")
    t.sql("UPDATE san_pham SET gia_von=NULL WHERE ma='xa'")
    t.sql("UPDATE san_pham SET gia_von=0 WHERE ma='xit'")
    _theo_don(t)
    _cham_ban(t)
    _quyen(t)
