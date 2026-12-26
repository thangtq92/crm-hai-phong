"""Báo cáo Doanh số và Sản phẩm: số tính tay, khớp /api/bao_cao, quyền."""
import datetime as dt


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    GIA = 'goi', 'xa', 'xit'
    ky = dict(tu=ng(-9), den=ng(0))  # 10 ngày, kỳ trước là 10 ngày liền trước (trừ khi ng(-9) là mùng 1)

    def don(c, luc, m=None, goi=1, xa=0, xit=0, **k):
        dong = [dict(ma=ma, so_luong=n) for ma, n in zip(GIA, (goi, xa, xit))]
        st, d = (m or ql).post('don/tao', **{**dict(customer_id=c, dong=dong, discount=0, ship=0, receiver='Hoa', phone='0900000001', address='1 Phố Mẫu',
                                                   pay='COD', eta=ng(3), checklist=[True] * 8, them_don=True), **k})
        ok('tạo đơn', st == 200, d)
        t.sql('UPDATE orders SET created=? WHERE id=?', ng(luc) + 'T09:00:00', d['id'])
        return d['id']

    def giao(o, nhan, luc=None):
        ok('giao đơn', t.giao(o, ql)[0] == 200)
        t.sql('UPDATE orders SET delivered=?, closed_at=? WHERE id=?', ng(nhan), ng(nhan if luc is None else luc) + 'T10:00:00', o)

    st, x = ql.get('bao_cao/doanh_so', **ky)
    ok('kỳ trống không lỗi', st == 200 and x['tong']['nay']['doanh_thu'] == 0 and x['no']['so'] == 0 and x['lon'] == [], x)
    st, x = ql.get('bao_cao/san_pham', **ky)
    ok('sản phẩm kỳ trống không lỗi', st == 200 and x['tong']['nay']['mon'] == 0 and x['to_hop'] == [] and x['dung']['ngay'] is None, x)

    a = t.khach(source='Zalo', hair=['kho', 'rung'])          # của sale1
    b = t.khach(source='TikTok', hair=['kho'])
    c = t.khach(m=s2, source='Zalo')
    o1 = don(a, -45, goi=2)                                    # 640.000, ngoài cả hai kỳ
    giao(o1, -43)
    o2 = don(a, -3, goi=1, xa=1, xit=1, discount=100000, ship=30000)   # mua lại, 939.000 - 100.000 + 30.000 = 869.000; cách ngày nhận 40 ngày
    o3 = don(b, -2, goi=0, xa=2, pay='Chuyển khoản')            # đơn đầu, 640.000
    giao(o3, -1)
    ql.post('don/thu_tien', id=o3)
    o4 = don(c, -1, m=ql, goi=1, xa=1)                          # sale2, 640.000, rồi hủy
    ql.post('don/trang_thai', id=o4, status='Hủy đơn', reason='Khách đổi ý')
    o5 = don(c, -1, m=ql, goi=0, xit=1)                         # sale2, 299.000, chuyển khoản chưa thu
    t.sql("UPDATE orders SET pay='Chuyển khoản' WHERE id=?", o5)
    # đơn cũ nhập từ tệp: không vào doanh thu, nhưng làm đơn của khách này thành mua lại
    e = t.khach(source='Zalo')
    cot = "customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered,paid_at,closed_at,cu"
    t.sql(f"INSERT INTO orders({cot}) VALUES(?,?,900000,900000,'E','0900000001','x','COD',?,'Giao thành công',?,?,?,?,1)", e, t.id1, ng(-5), ng(-5) + 'T00:00:00', ng(-5), ng(-5), ng(-5))
    don(e, -1, goi=1)                                           # 320.000, mua lại

    x = ql.get('bao_cao/doanh_so', **ky)[1]
    n = x['tong']['nay']
    ok('tổng tính tay', (n['so_don'], n['doanh_thu'], n['so_lai'], n['tien_lai'], n['da_giao'], n['da_thu']) == (4, 2128000, 2, 1189000, 640000, 640000), n)
    ok('giảm giá, hủy', (n['giam'], n['don_giam'], n['tien_hang'], n['hoan_huy'], n['tien_hoan']) == (100000, 1, 2198000, 1, 640000), n)
    g = ql.get('bao_cao', **ky)[1]['tong']
    ok('khớp báo cáo tổng quan', (g['doanh_thu'], g['da_giao'], g['da_nhan_tien'], g['doanh_thu_mua_lai'], g['hoan_trong_ky'], g['tien_hoan'], g['so_don'], g['tb_don'])
       == (n['doanh_thu'], n['da_giao'], n['da_thu'], n['tien_lai'], n['hoan_huy'], n['tien_hoan'], n['so_don'], n['tb_don']), (g, n))
    ok('các phần cộng lại bằng tổng', all(sum(v) == n['doanh_thu'] for v in ([d[1] for d in x['duong']['nay']], [r['tien'] for r in x['nguon']], [r['tien'] for r in x['tra']], [r['tien'] for r in x['thu']])))
    ok('theo nguồn', {r['ten']: r['tien'] for r in x['nguon']} == {'Zalo': 1488000, 'TikTok': 640000}, x['nguon'])
    ok('số ngày mỗi thứ', sum(r['so_ngay'] for r in x['thu']) == 10)
    ok('lý do hủy', x['ly_do'] == [dict(ten='Khách đổi ý', huy=1, hoan=0, tien=640000)], x['ly_do'])
    ok('đơn lớn nhất đúng thứ tự', [d['total'] for d in x['lon']] == [869000, 640000, 320000, 299000], x['lon'])
    ok('chưa thu: COD chưa giao không tính', (x['no']['so'], x['no']['tien']) == (2, 939000), x['no'])  # o1 COD đã giao 43 ngày, o5 chuyển khoản
    ok('tuổi nợ', [r['so'] for r in x['no']['nhom']] == [1, 0, 0, 1] and [d['tuoi'] for d in x['no']['ds']] == [43, 1], x['no'])

    # Kỳ trước chỉ tính tiền đã thu tới cùng thời điểm
    tu, den = ng(-49), ng(-40)
    ky2 = dict(tu=ng(-39), den=ng(-30))
    if not tu.endswith('-01') and not ky2['tu'].endswith('-01'):
        y = ql.get('bao_cao/doanh_so', **ky2)[1]
        ok('kỳ trước', y['truoc'] == [tu, den] and y['tong']['truoc']['doanh_thu'] == 640000 and y['tong']['truoc']['da_giao'] == 640000, y['tong'])
    if not ky['tu'].endswith('-01'):
        o6 = don(b, -12)                                        # kỳ trước, giao và thu hôm nay: muộn hơn cùng thời điểm (10 ngày trước)
        giao(o6, 0)
        ql.post('don/thu_tien', id=o6)
        y = ql.get('bao_cao/doanh_so', **ky)[1]['tong']['truoc']
        ok('kỳ trước so cùng thời điểm', (y['doanh_thu'], y['da_giao'], y['da_thu']) == (320000, 0, 0), y)
        t.sql('DELETE FROM orders WHERE id=?', o6)

    # Phiếu xin giảm
    s1.post('giam/xin', customer_id=b, discount=50000, ly_do='Khách quen')
    x = ql.get('bao_cao/doanh_so', **ky)[1]['giam']
    ok('phiếu xin giảm', x['dem'].get('cho') == dict(so=1, tien=50000) and x['ds'][0]['ly_do'] == 'Khách quen', x)

    # Sản phẩm: đơn o2 tiền hàng 939.000 giảm 100.000
    x = ql.get('bao_cao/san_pham', **ky)[1]
    p, sp = x['tong']['nay'], {r['ma']: r for r in x['bang']}
    ok('số chai', {k: sp[k]['mon'] for k in GIA} == dict(goi=2, xa=3, xit=2) and p['mon'] == 7, p)
    ok('số đơn từng món', {k: sp[k]['don'] for k in GIA} == dict(goi=2, xa=2, xit=2), sp)
    ok('tiền chia theo giá trị', sp['goi']['tien'] == round(839000 * 320 / 939) + 320000 and sp['xit']['tien'] == 839000 - round(839000 * 640 / 939) + 299000, sp)
    ok('tiền sản phẩm cộng phí giao bằng doanh thu', sum(sp[k]['tien'] for k in GIA) == p['tien'] and p['tien'] + p['ship'] == n['doanh_thu'], p)
    ok('theo ngày cộng lại', [sum(d[i][0] for d in x['ngay']) for i in (1, 2, 3)] == [2, 3, 2])
    if t.kb.get('combo'):
      ok('kiểu mua và tổ hợp', [r['so_don'] for r in x['kieu']] == [1, 0, 3] and {tuple(r['mon']): r['so_don'] for r in x['to_hop']} == {GIA: 1, ('xa',): 1, ('xit',): 1, ('goi',): 1} and p['bo'] == 1 and x['ten_bo'] == 'Đơn mua Bộ ba'
       and {r['ten'] for r in x['to_hop']} == {'Bộ ba', 'Chỉ gội', 'Chỉ xả', 'Chỉ xịt'}, x['to_hop'])
    if 'hair' in t.truong:
        ok('theo tóc', {r['ten']: (r['so_don'], *(r['co'][k] for k in GIA)) for r in x['nhom']['ds']} == {'Khô xơ / dễ gãy': (2, 1, 2, 1), 'Rụng / tóc thưa': (1, 1, 1, 1)}, x['nhom'])
    ok('đơn đầu và mua lại', (x['dau'], x['lai']) == (dict(so_don=2, co=dict(goi=0, xa=1, xit=1)), dict(so_don=2, co=dict(goi=2, xa=1, xit=1))), (x['dau'], x['lai']))
    # a: nhận -43, đặt lại -3 = 40 ngày; e: đơn cũ nhận -5, đặt lại -1 = 4 ngày, đơn cũ không biết loại
    ok('thời gian mua lại', x['dung']['so'] == 2 and x['dung']['ngay'] == 22 and [r['so'] for r in x['dung']['khoang']] == [1, 0, 1, 0, 0, 0]
       and [(r['so'], r['ngay']) for r in x['dung']['sp']] == [(1, 40), (0, None), (0, None)], x['dung'])
    s1.post('su_co/tao', customer_id=b, product='Dầu xả', occurred=ng(-1), severity='Nặng', description='ngứa')
    s1.post('su_co/tao', customer_id=a, product='Nhiều sản phẩm', occurred=ng(0), severity='Nhẹ', description='rát')
    x = ql.get('bao_cao/san_pham', **ky)[1]
    p, sp = x['tong']['nay'], {r['ma']: r['su_co'] for r in x['bang']}
    ok('sự cố theo sản phẩm', p['su_co'] == 2 and sp['xa'] == dict(so=1, nang=1, dang_mo=1) and x['su_co_nhieu']['so'] == 1, sp)

    # Quyền
    x = s1.get('bao_cao/doanh_so', **ky, owner=t.id2)[1]
    ok('sale chỉ thấy số của mình', x['tong']['nay']['doanh_thu'] == 1829000 and x['no']['so'] == 1 and len(x['giam']['ds']) == 1, x['tong'])
    ok('quản lý lọc theo người', ql.get('bao_cao/doanh_so', **ky, owner=t.id2)[1]['tong']['nay']['doanh_thu'] == 299000)
    ok('sale không vào báo cáo sản phẩm, chưa đăng nhập bị chặn', s1.get('bao_cao/san_pham')[0] == 403 and t.la.get('bao_cao/doanh_so')[0] == 401)
    ql.post('khach/giao', ids=[b], owner_id=t.id2)
    x = s1.get('bao_cao/doanh_so', **ky)[1]
    r = next(d for d in x['lon'] if d['id'] == o3)
    ok('khách đã chuyển người khác: giữ số, không lộ tên', r['customer_id'] == 0 and 'chuyển' in r['name'] and 'owner_id' not in r, r)
    ok('ngày sai', ql.get('bao_cao/doanh_so', tu=ng(0), den=ng(-1))[0] == 400)
    ok('một ngày thì theo giờ', len(ql.get('bao_cao/doanh_so', tu=ng(-1), den=ng(-1))[1]['duong']['nay']) == 24)
