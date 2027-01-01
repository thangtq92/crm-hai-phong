"""Chăm lại khách hàng: ca tính tay, rồi đối chiếu cả bảng với cách đếm thẳng từng khách, danh sách khớp con số, quyền."""
import datetime as dt
import random

NAY = dt.date.today()


def ng(n):
    return (NAY + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    tho = {}  # khách -> [(ngày, tiền)] các lần mua phải được tính

    def don(c, ngay, tien, dong=(('goi', 1),), tt='Giao thành công', cu=0, loai='Bán', tinh=True, gio='10:00:00'):
        t.sql("""INSERT INTO orders(customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered,cu,loai,hang)
            VALUES(?,?,?,?,'A','0','x','COD',?,?,?,?,?,?,'x')""", c, t.id1, tien, tien, ng(ngay), tt, f'{ng(ngay)}T{gio}', ng(ngay) if tt == 'Giao thành công' else '', cu, loai)
        o = t.sql('SELECT MAX(id) FROM orders')[0][0]
        for ma, n in dong:
            t.sql('INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,?,?,?)', o, ma, n, tien)
        if tinh:
            tho.setdefault(c, []).append((ng(ngay), tien))

    ok('chưa có đơn vẫn mở được', ql.get('cham_lai_khach_hang')[0] == 200 and ql.get('cham_lai_khach_hang')[1]['bat_dau'] == '' and ql.get('cham_lai_khach_hang')[1]['nhan_dinh'] == [])

    # Ca tính tay. a: mua 3 ngày khác nhau; b: hai đơn cùng ngày là một lần; c: lần hai bị hoàn, lần ba bị hủy; d: đơn đổi không phải lần mua; e: đơn cũ là lần đầu
    a, b, c, d, e = (t.khach(source=s) for s in ('Zalo', 'Zalo', 'TikTok', 'TikTok', 'TikTok'))
    don(a, -200, 500000, (('goi', 1), ('xa', 1)))
    don(a, -160, 300000, (('xa', 2),))
    don(a, -100, 200000)
    don(b, -200, 100000, gio='08:00:00')
    don(b, -200, 150000, (('xit', 1),), gio='18:00:00')
    don(c, -190, 400000)
    don(c, -150, 400000, tt='Hoàn hàng', tinh=False)
    don(c, -140, 400000, tt='Hủy đơn', tinh=False)
    don(d, -190, 400000)
    don(d, -170, 50000, loai='Đổi', tinh=False)
    don(e, -230, 250000, cu=1)
    don(e, -170, 250000)
    r = ql.get('cham_lai_khach_hang', so_thang=24)[1]
    sp = {s['ma']: s for s in r['sp']}
    ok('đếm khách và ngày bắt đầu', (r['khach'], r['bat_dau']) == (5, ng(-230)), (r['khach'], r['bat_dau']))
    n = r['kpi']['n']
    ok('món mua đầu gộp các đơn cùng ngày', sp['goi']['so'] == 5 and sp['xit']['so'] == 1 and sp['xa']['so'] == 1, sp)
    ok('mua đúng món cũ và món mua tiếp', sp['goi']['cung'] == [1, 2] and sp['xa']['cung'] == [1, 1] and sp['xa']['sau'][0][1] == 1, sp)
    g = {o['ten']: o for o in r['nhom']['nguon']}
    ok('nguồn', {k: o['so'] for k, o in g.items()} == {'Zalo': 2, 'TikTok': 3}, g)
    ok(f'quay lại trong {n} ngày', [sum(o[k] for o in g.values()) for k in ('du', 'lai')] == [5, (n >= 40) + (n >= 60)] == r['tb'][::-1], (n, g))
    ok('khoảng cách lần một tới lần hai', (r['kpi']['cach']['giua'], r['kpi']['cach']['so']) == (50, 2), r['kpi']['cach'])
    ok('ít khách thì không kết luận hơn kém', all(not o['chac'] for o in r['nhom']['nguon'] + r['sp']) and not r['kpi']['tl']['chac'])

    # Bốn trăm khách ngẫu nhiên, gồm cả người đã đủ và chưa đủ ngày
    rd = random.Random(5)
    ids = [t.khach(source=rd.choice(('Zalo', 'TikTok'))) for _ in range(120)]
    for i in ids:
        x = -rd.randint(0, 420)
        while x <= 0:
            don(i, x, rd.randrange(200, 900) * 1000, ((rd.choice(('goi', 'xa', 'xit')), 1),), cu=rd.random() < .3)
            if rd.random() < .45:
                break
            x += rd.randint(0, 70)
    mua = {}
    for k, ls in tho.items():
        ngay = {}
        for ngay_, tien in ls:
            ngay[ngay_] = ngay.get(ngay_, 0) + tien
        mua[k] = sorted(ngay.items())
    r = ql.get('cham_lai_khach_hang', so_thang=24)[1]
    cach = lambda p, q: (dt.date.fromisoformat(q) - dt.date.fromisoformat(p)).days
    ok('tổng khách', r['khach'] == len(mua) == sum(o['so'] for o in r['dot']))
    lech = []
    for o in r['dot']:
        g = [v for v in mua.values() if v[0][0][:7] == o['thang']]
        that = [len(g), sum(v[0][1] for v in g), sum(len(v) > 1 for v in g), sum(m for v in g for _, m in v[1:]), sum(len(v) - 1 for v in g)]
        if that != [o['so'], o['tien_dau'], o['lai'], o['tien_lai'], o['don_lai']]:
            lech.append((o['thang'], that))
        for th, v0 in zip(r['thang'], o['o']):
            that = [sum(any(n_[:7] == th for n_, _ in v[1:]) for v in g), sum(m for v in g for n_, m in v[1:] if n_[:7] == th), sum(n_[:7] == th for v in g for n_, _ in v[1:])]
            if (v0 is None) != (th < o['thang']) or (v0 is not None and v0 != that):
                lech.append((o['thang'], th, v0, that))
        for m, v0 in zip(r['moc'], o['tuoi']):
            du = [v for v in g if cach(v[0][0], ng(0)) >= m]
            that = [len(du), sum(len(v) > 1 and cach(v[0][0], v[1][0]) <= m for v in du), sum(q for v in du for n_, q in v[1:] if cach(v[0][0], n_) <= m), sum(v[0][1] for v in du)]
            if v0 != that:
                lech.append((o['thang'], m, v0, that))
    ok('mọi ô của bảng khớp cách đếm từng khách', not lech, lech[:3])
    tb = [v for v in r['tb_tuoi'] if v]
    ok('đường trung bình không đi xuống, mốc đầu bằng phép chia thẳng', all(p[k] <= q[k] for p, q in zip(tb, tb[1:]) for k in range(3)) and tb[0][0] == round(sum(o['tuoi'][0][1] for o in r['dot']) / sum(o['tuoi'][0][0] for o in r['dot']), 4), tb)
    ok('cột tổng = cộng các đợt khi khung chứa hết', all(tg['khach'] == sum(o['o'][i][0] for o in r['dot'] if o['o'][i]) and tg['tien'] == sum(o['o'][i][1] for o in r['dot'] if o['o'][i]) for i, tg in enumerate(r['tong_thang'])))
    ok('tiền trong tháng đủ mọi lần mua', sum(o['tien_thang'] for o in r['tong_thang']) == sum(m for v in mua.values() for _, m in v))
    r6 = ql.get('cham_lai_khach_hang', so_thang=6)[1]
    ok('khung ngắn: đợt giữ nguyên số, cột tổng vẫn đủ khách của đợt cũ', [o['so'] for o in r6['dot']] == [o['so'] for o in r['dot'][:6]] and r6['tong_thang'] == r['tong_thang'][:6])
    n = r['kpi']['n']
    vua = [v for v in mua.values() if n <= cach(v[0][0], ng(0)) < n + 90]
    ok('tỷ lệ chính', r['kpi']['tl']['nay'] == [sum(len(v) > 1 and cach(v[0][0], v[1][0]) <= n for v in vua), len(vua)], r['kpi'])
    ok('giá trị mỗi khách', r['kpi']['ltv']['nay'] == round(sum(q for v in vua for n_, q in v if cach(v[0][0], n_) <= n) / len(vua)), r['kpi']['ltv'])
    ok('các cách chia đều cộng lại đủ khách', all(sum(o['so'] for o in r['nhom'][k]) == len(mua) for k in r['nhom']), {k: sum(o['so'] for o in v) for k, v in r['nhom'].items()})

    # Bộ lọc và danh sách khách
    for chieu in ('nguon', 'sp', 'tinh', 'gia_tri', 'nguoi'):
        gt, _, so = r['lua_chon'][chieu][0]
        ok('lọc theo ' + chieu, ql.get('cham_lai_khach_hang', chieu=chieu, gt=gt)[1]['khach'] == so)
    o = max(r['dot'], key=lambda o: o['lai'])
    ds = lambda **k: ql.get('cham_lai_khach_hang/ds', moi_trang=100, **k)[1]
    ok('danh sách cả đợt, người quay lại', (ds(loai='o', dot=o['thang'])['tong'], ds(loai='o', dot=o['thang'], thang='lai')['tong']) == (o['so'], o['lai']))
    i = next(i for i, v in enumerate(o['o']) if v and v[0])
    ok('danh sách một ô', ds(loai='o', dot=o['thang'], thang=r['thang'][i])['tong'] == o['o'][i][0])
    ok('danh sách cột tổng', ds(loai='o', thang=r['thang'][i])['tong'] == r['tong_thang'][i]['khach'])
    ok('danh sách theo tuổi', ds(loai='tuoi', dot=o['thang'], n=60)['tong'] == o['tuoi'][1][1])
    for k in r['toi_ky']:
        ok('danh sách tới kỳ ' + k['khoa'], ds(loai='toi_ky', khoa=k['khoa'])['tong'] == k['so'])
    ok('ngày mua gần nhất', all(d['cuoi'] == mua[d['id']][-1][0] for d in ds(loai='o', dot=o['thang'])['ds']))
    dung = next(k for k in r['toi_ky'] if k['so'])
    x = ds(loai='toi_ky', khoa=dung['khoa'])['ds'][0]['id']
    t.sql('UPDATE customers SET dnc=1 WHERE id=?', x)
    ok('khách không muốn gọi thì không nằm trong danh sách gọi', ds(loai='toi_ky', khoa=dung['khoa'])['tong'] == dung['so'] - 1)

    # Khách mới có đơn đang đi: vẫn là một lần đặt mua, danh sách nói rõ là đơn đang đi
    f, co = t.khach(), ql.get('cham_lai_khach_hang')[1]['khach']
    don(f, -1, 100000, tt='Chờ giao')
    x = next(d for d in ds(loai='o', dot=ng(-1)[:7])['ds'] if d['id'] == f)
    ok('đơn đang đi: đếm là đã đặt mua, danh sách ghi đơn đang đi', ql.get('cham_lai_khach_hang')[1]['khach'] == co + 1 and (x['so_lan'], x['dang_di'], x['tien']) == (0, 1, 0), x)
    t.sql('DELETE FROM don_dong WHERE order_id IN(SELECT id FROM orders WHERE customer_id=?)', f)
    t.sql('DELETE FROM orders WHERE customer_id=?', f)

    # Quyền, đầu vào sai
    ok('chưa đăng nhập, sale không xem được', t.la.get('cham_lai_khach_hang')[0] == 401 and s1.get('cham_lai_khach_hang')[0] == s1.get('cham_lai_khach_hang/ds', loai='o')[0] == 403)
    ok('nhân viên khác không có khách', ql.get('cham_lai_khach_hang', owner=t.id2)[1]['khach'] == 0 and ql.get('cham_lai_khach_hang', owner=t.id1)[1]['khach'] == len(mua))
    ma = ql.post('vai_tro/luu', ten='Xem khách mình', quyen=['khach', 'bc_khach_hang'])[1]['id']
    t.sql('UPDATE users SET role=? WHERE id=?', ma, t.id2)
    ok('có quyền báo cáo nhưng không xem cả đội thì chỉ thấy khách của mình', t.s2.get('cham_lai_khach_hang', owner=t.id1)[1].get('khach') == 0, t.s2.get('cham_lai_khach_hang', owner=t.id1)[0])
    ok('đầu vào sai báo lỗi gọn', [ql.get('cham_lai_khach_hang', **k)[0] for k in (dict(so_thang=7), dict(so_thang='x'), dict(chieu='la'), dict(owner='x'))] == [400] * 4 and ql.get('cham_lai_khach_hang/ds', loai='la')[0] == 400)
