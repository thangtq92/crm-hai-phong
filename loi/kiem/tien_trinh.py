"""Bảng tiến trình (/api/bang) và lịch (/api/viec/thang)."""
import datetime as dt


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    bang = lambda m=s1, **k: {c['status']: c for c in m.get('bang', **k)[1]['cot']}

    # ---- Bảng: số khách, giá trị, tải thêm ----
    ds = [t.khach() for _ in range(23)]
    b = bang(giai_doan=0)
    ok('đủ 19 cột, chỉ cột đang xem có thẻ', len(b) == 19 and b['Data mới']['tong'] == 23 and len(b['Data mới']['ds']) == 20, b['Data mới']['tong'])
    them = s1.get('bang', status='Data mới', bo_qua=20)[1]['cot']
    ok('tải thêm chỉ trả đúng cột đó, không trùng, không sót', len(them) == 1 and them[0]['tong'] == 23
       and sorted(k['id'] for k in b['Data mới']['ds'] + them[0]['ds']) == sorted(ds), them)
    ok('giai đoạn khác thì cột này chỉ có số', bang(giai_doan=1)['Data mới'] == dict(status='Data mới', tong=23, gia_tri=0, ds=[]))
    for q in ({'giai_doan': 4}, {'status': 'Lạ'}, {'xep': 'x;'}, {'bo_qua': -1}, {'moi_trang': 9999}):
        ok(f'tham số sai {q}', s1.get('bang', **q)[0] == 400)

    # mua 1 đơn 969.000đ đã nhận, rồi đặt thêm đơn 649.000đ... giá đơn thứ hai: gội + xả + ship = 670.000đ
    a = t.da_mua(1)
    b = bang()
    ok('khách đã mua: giá trị là tiền đã mua', b['Giao hàng thành công']['gia_tri'] == 969000 == b['Giao hàng thành công']['ds'][0]['gia_tri'] and b['Giao hàng thành công']['ds'][0]['so_don'] == 1)
    o = t.don(a, xit=0)[1]['id']
    b = bang()
    ok('đang có đơn: chỉ tính đơn chưa giao xong', b['Đã chốt đơn']['gia_tri'] == 670000 == b['Đã chốt đơn']['ds'][0]['gia_tri'] and b['Giao hàng thành công']['gia_tri'] == 0, b['Đã chốt đơn'])
    t.giao(o, st='Hủy đơn', reason='đổi ý')
    ok('đơn hủy không tính', sum(c['gia_tri'] for c in bang().values()) == 969000)

    # ---- Ngày vào cột, cách xếp ----
    x, y = ds[0], ds[1]
    t.sql('UPDATE customers SET created=? WHERE id=?', ng(-9) + 'T08:00:00', x)
    s1.post('khach/trang_thai', id=y, status='Đã liên hệ')
    t.sql("UPDATE activities SET created=? WHERE customer_id=? AND type='trang_thai'", ng(-4) + 'T08:00:00', y)
    b = bang(xep='lau')
    ok('vào cột: ngày đổi trạng thái, chưa đổi thì ngày tạo; ở lâu nhất lên đầu', b['Data mới']['ds'][0]['id'] == x
       and b['Data mới']['ds'][0]['vao_cot'][:10] == ng(-9) and b['Đã liên hệ']['ds'][0]['vao_cot'][:10] == ng(-4))
    t.sql('UPDATE tasks SET due=? WHERE customer_id=?', ng(-2), ds[5])
    s1.post('viec/huy', id=t.viec(ds[6])[0]['id'])
    d = bang(moi_trang=50)['Data mới']['ds']
    ok('xếp theo việc: quá hạn lên đầu, chưa có lịch xuống cuối', d[0]['id'] == ds[5] and d[0]['next_due'] == ng(-2) and d[-1]['id'] == ds[6] and d[-1]['next_due'] is None)

    tre = lambda m=s1, **k: m.get('bang', **k)[1]['tre']
    ok('số khách trễ theo cột: tính mọi khách, đúng phạm vi người xem', tre() == {'Data mới': 1} == tre(giai_doan=2) and tre(ql, owner=t.id1) == {'Data mới': 1} and tre(s2) == {}, tre())
    ok('tải thêm một cột thì không kèm số trễ', 'tre' not in s1.get('bang', status='Data mới')[1])

    # ---- Lọc ngày: khách mới hoặc có dòng lịch sử trong khoảng ----
    nay = dict(tu=ng(0), den=ng(0))
    tong = lambda b: sum(c['tong'] for c in b.values())
    het = tong(bang())
    # x tạo 9 ngày trước, y đổi trạng thái 4 ngày trước: dời nốt dòng lịch sử và ngày tạo để cả hai rời khỏi hôm nay
    t.sql('UPDATE activities SET created=? WHERE customer_id=?', ng(-9) + 'T08:00:00', x)
    t.sql('UPDATE customers SET created=? WHERE id=?', ng(-9) + 'T08:00:00', y)
    t.sql('UPDATE activities SET created=? WHERE customer_id=?', ng(-4) + 'T23:59:59', y)
    b = bang(**nay)
    ok('hôm nay: bỏ khách không có cập nhật, báo đủ số ngoài khoảng', tong(b) == het - 2 and b['Data mới']['ngoai'] == 1 and b['Đã liên hệ'] == dict(status='Đã liên hệ', tong=0, gia_tri=0, ds=[], ngoai=1)
       and x not in [k['id'] for k in b['Data mới']['ds']], (het, tong(b)))
    ok('đúng ngày cập nhật, tới hết ngày', [tong(bang(tu=ng(n), den=ng(n))) for n in (-4, -5, -9)] == [1, 0, 2])
    ok('khoảng ngắn và khoảng dài ra cùng số', tong(bang(tu=ng(-20), den=ng(0))) == het == tong(bang(tu=ng(-300), den=ng(0))))
    ok('không truyền ngày: toàn bộ phễu, không có số ngoài khoảng', tong(bang()) == het and 'ngoai' not in bang()['Data mới'])
    n = b['Data mới']['tong']
    them = s1.get('bang', status='Data mới', bo_qua=20, **nay)[1]['cot'][0]
    ok('tải thêm theo đúng khoảng ngày', them['tong'] == n and len(them['ds']) == n - 20 and {'anh', 'xung_ho'} <= set(b['Data mới']['ds'][0]), (n, len(them['ds'])))
    s1.post('khach/ghi_chu', id=x, note='khách nhắn lại')
    ok('ghi chú hôm nay là có cập nhật', x in [k['id'] for k in bang(moi_trang=50, **nay)['Data mới']['ds']], tong(bang(**nay)))
    for q in (dict(tu='x', den=ng(0)), dict(tu=ng(0)), dict(tu=ng(0), den=ng(-1))):
        ok(f'khoảng ngày sai {q}', s1.get('bang', **q)[0] == 400)
    ok('sale khác: số ngoài khoảng chỉ tính khách của mình', sum(c['ngoai'] for c in bang(s2, **nay).values()) == 0)

    # ---- Quyền ----
    z = t.khach(s2)
    ok('sale chỉ thấy khách của mình, lọc owner cũng không vượt', bang(s2, owner=t.id1)['Data mới']['tong'] == 1 and bang(s2)['Data mới']['ds'][0]['id'] == z
       and s2.get('bang', status='Data mới', bo_qua=0)[1]['cot'][0]['tong'] == 1)
    ok('quản lý lọc theo người', bang(ql, owner=t.id2)['Data mới']['tong'] == 1 and bang(ql)['Data mới']['tong'] == 23)

    # ---- Lịch ----
    dem = lambda m=s2, **k: m.get('viec/thang', **k)[1]
    for n, ten in ((-3, 'a'), (0, 'b'), (0, 'c'), (40, 'd')):
        s2.post('viec/them', customer_id=z, title=ten, due=ng(max(n, 0)))
        if n < 0:
            t.sql('UPDATE tasks SET due=? WHERE title=? AND customer_id=?', ng(n), ten, z)
    d = dem(tu=ng(-1), den=ng(40))
    ok('đếm theo ngày và loại', d['ngay'] == {ng(0): dict(tong=3, follow=0, cskh=0, goi=1, khac=2), ng(40): dict(tong=1, follow=0, cskh=0, goi=0, khac=1)}, d)
    ok('quá hạn đếm cả việc ngoài khoảng đang xem', d['qua_han'] == dict(tong=1, follow=0, cskh=0, goi=0, khac=1), d['qua_han'])
    ok('lọc loại', dem(tu=ng(0), den=ng(0), kind='goi')['ngay'][ng(0)]['tong'] == 1 and dem(tu=ng(0), den=ng(0), kind='goi')['qua_han']['tong'] == 0)
    th = dem(thang=ng(0)[:7])['ngay']
    ok('theo tháng vẫn dùng được', th[ng(0)]['tong'] == 3 and all(k[:7] == ng(0)[:7] for k in th))
    ok('khoảng ngày sai', s2.get('viec/thang', tu=ng(0), den=ng(62))[0] == 400 and s2.get('viec/thang', tu=ng(1), den=ng(0))[0] == 400 and s2.get('viec/thang', tu=ng(1))[0] == 400)
    ok('số khớp danh sách', len(s2.get('viec', den=ng(-1))[1]['ds']) == 1 and len(s2.get('viec', tu=ng(0), den=ng(0))[1]['ds']) == 3)
    trang = lambda **k: s2.get('viec', tu=ng(0), den=ng(0), trang=1, moi_trang=10, **k)[1]
    ok('danh sách theo loại gộp của lịch khớp số đếm', [trang(loai=k)['tong'] for k in ('follow', 'cskh', 'goi', 'khac')] == [0, 0, 1, 2] and s2.get('viec', loai='x')[0] == 400)
    ok('trang quá cuối thì lùi về trang cuối, có ảnh khách', (lambda r: (r['trang'], len(r['ds'])) == (2, 1) and 'anh' in r['ds'][0])(s2.get('viec', tu=ng(0), den=ng(0), trang=9, moi_trang=2)[1]))

    # ---- Vai trò chỉ xem ----
    vt = ql.post('vai_tro/luu', ten='Chỉ xem lịch', quyen=['lich', 'tien-trinh', 'xem_het'])[1]['id']
    ql.post('nhan_vien/luu', name='xem', username='xemlich', role=vt, active=True, password=t.mk)
    t.la.post('login', username='xemlich', password=t.mk)
    ok('không có quyền ghi: xem được, không đổi được', t.la.get('bang')[0] == 200 and t.la.get('viec/thang')[0] == 200
       and t.la.post('khach/trang_thai', id=z, status='Đã liên hệ')[0] == 403 and t.la.post('viec/doi', id=t.viec(z)[0]['id'], due=ng(1))[0] == 403)
    ql.post('vai_tro/luu', id=vt, ten='Chỉ xem lịch', quyen=['khach'])
    ok('không có quyền màn thì bị chặn', t.la.get('bang')[0] == 403 and t.la.get('viec/thang')[0] == 403)
