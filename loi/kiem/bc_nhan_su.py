"""Báo cáo Nhân sự và Hội thoại: số tính tay, khớp báo cáo Tổng quan, và không lộ số của người khác."""
import datetime as dt
import json


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    ky = dict(tu=ng(-20), den=ng(0))
    ql.post('nhan_vien/luu', name='Người Ba Bí Mật', username='sale3', role='sale', active=True, password=t.mk)
    s3 = type(s1)(t.port)
    s3.post('login', username='sale3', password=t.mk)
    id3 = s3.get('me')[1]['user']['id']

    # ----- Nhân sự: sale1 nhận 3 khách, chốt 1; sale2 nhận 1 khách, chốt 1; sale3 chưa làm gì -----
    a, b, c = (t.khach(name=f'Khách A{i}') for i in range(3))
    d = t.khach(s2, name='Khách Của Hai')
    t.ghi(a, 'Đã nói chuyện', note='Khách hỏi giá và mùi thơm của dầu gội')
    t.ghi(b, 'Không nghe máy')
    t.ghi(c, 'Đã nói chuyện', channel='Zalo', note='ok')
    t.ghi(c, 'Từ chối liên hệ', note='Khách bảo thôi', lost_reason='Khác')
    don1, don2 = t.don(a)[1], t.don(d, s2, xit=0)[1]
    ok('tạo được đơn', don1.get('id') and don2.get('id'), (don1, don2))
    tong1, tong2 = (t.sql('SELECT total FROM orders WHERE id=?', i['id'])[0][0] for i in (don1, don2))
    st, r = ql.get('bao_cao/nhan_su', **ky)
    ds = {n['id']: n for n in r['ds']}
    n1, n2 = ds[t.id1], ds[t.id2]
    ok('sale1: nhận 3, chốt 1, tỷ lệ 33,3', (n1['nhan'], n1['chot'], n1['ty_le']) == (3, 1, 33.3), n1)
    ok('doanh thu mỗi khách chia theo khách nhận', n1['dt_khach'] == round(tong1 / 3) and n2['dt_khach'] == tong2, (n1['dt_khach'], n2['dt_khach']))
    ok('doanh thu, đơn, giá trị đơn', (n1['doanh_thu'], n1['so_don'], n1['tb_don']) == (tong1, 1, tong1) and n2['doanh_thu'] == tong2)
    ok('liên hệ mỗi ngày: 4 lần trong 1 ngày', (n1['lien_he'], n1['ngay_lam'], n1['lh_ngay']) == (4, 1, 4.0), n1)
    ok('trung bình đội chỉ tính người có số', r['so_nguoi'] == 2 and r['doi']['doanh_thu'] == round((tong1 + tong2) / 2) and r['doi']['ty_le'] == 50.0, r['doi'])
    ok('người chưa có số vẫn có tên trong danh sách', id3 in ds and not ds[id3]['nhan'])
    tq = {n['id']: n for n in ql.get('bao_cao', **ky)[1]['theo_sale']}
    ok('khớp báo cáo Tổng quan', all(tq[i][x] == ds[i][y] for i in (t.id1, t.id2) for x, y in (('data_moi', 'nhan'), ('chot', 'chot'), ('so_don', 'so_don'), ('doanh_thu', 'doanh_thu'),
                                                                                         ('lien_he', 'lien_he'), ('viec_qua_han', 'qua_han'))), (tq, ds))
    ql.post('don/trang_thai', id=don2['id'], status='Hủy đơn', reason='Khách đổi ý')
    n2 = next(n for n in ql.get('bao_cao/nhan_su', **ky)[1]['ds'] if n['id'] == t.id2)
    ok('đơn hủy không tính doanh thu, không tính chốt', (n2['doanh_thu'], n2['chot'], n2['tb_don']) == (0, 0, None), n2)

    # Đúng hẹn: 4 việc tới hạn, 2 đúng (đúng ngày, sớm), 1 trễ, 1 quá hạn chưa làm; việc hẹn hôm nay chưa làm thì chưa tính
    e = t.khach(s3, name='Khách Của Ba')
    t.sql('DELETE FROM tasks WHERE owner_id=?', id3)
    for han, tt, xong in ((-5, 'xong', -5), (-4, 'xong', -6), (-3, 'xong', -1), (-2, 'cho', None), (0, 'cho', None)):
        t.sql("INSERT INTO tasks(customer_id,owner_id,kind,title,due,status,done_at,created) VALUES(?,?,'goi','x',?,?,?,?)", e, id3, ng(han), tt, xong and ng(xong) + 'T10:00:00', ng(-9))
    n3 = ql.get('bao_cao/nhan_su', **ky, owner=id3)[1]['nay']
    ok('đúng hẹn 2/4, xong 3, quá hạn 1', (n3['dung_hen'], n3['viec_han'], n3['dung'], n3['viec_xong'], n3['qua_han']) == (2, 4, 50.0, 3, 1), n3)

    # Điểm: phiếu chưa chấm đủ không tính
    du = {str(i): m for i, m in enumerate((5, 15, 10, 10, 10, 10, 15, 0, 10, 5))}  # 90 điểm, mất hết ở tiêu chí 8
    ql.post('diem/luu', user_id=t.id1, call_date=ng(0), points=du, violation='Không')
    ql.post('diem/luu', user_id=t.id1, call_date=ng(0), points={'0': 1}, violation='Không')
    ql.post('giam/xin', customer_id=b, discount=1000, ly_do='x')
    t.sql("INSERT INTO xin_giam(customer_id,user_id,discount,ly_do,status,created) VALUES(?,?,50000,'Khách quen','duyet',?)", b, t.id1, ng(0) + 'T09:00:00')
    x1 = ql.get('bao_cao/nhan_su', **ky, owner=t.id1)[1]
    ok('điểm trung bình chỉ lấy phiếu chấm đủ', (x1['nay']['so_phieu'], x1['nay']['diem']) == (1, 90.0), x1['nay'])
    ok('giảm giá đã xin', x1['nay']['xin_lan'] == len(x1['xin']) == 1 and x1['nay']['xin_tien'] == 50000 and x1['nay']['xin_duyet'] == 1, x1['xin'])
    ok('lịch hoạt động đếm theo ngày', x1['lich']['ngay'] == {ng(0): 4} and x1['lich']['tu'] <= ng(-77), x1['lich'])
    ok('sáu tháng, tháng cuối khớp', len(x1['thang']) == 6 and x1['thang'][-1]['thang'] == ng(0)[:7])

    # ----- Quyền: không có xem_het thì chỉ có số của mình -----
    ok('sale mặc định không vào được Nhân sự', s1.get('bao_cao/nhan_su')[0] == 403)
    vt = next(v for v in ql.get('vai_tro')[1]['ds'] if v['id'] == 'sale')
    ql.post('vai_tro/luu', id='sale', ten=vt['ten'], mo_ta=vt['mo_ta'], quyen=[*vt['quyen'], 'bc_nhan_su'])
    for q in ({}, {'owner': t.id2}, {'owner': 0}, {'owner': ''}):
        st, r = s1.get('bao_cao/nhan_su', **ky, **q)
        ok(f'sale chỉ thấy mình {q}', st == 200 and r['nguoi']['id'] == t.id1 and r['nay']['doanh_thu'] == tong1 and not {'ds', 'nhip', 'tong', 'doi'} & set(r), list(r))
        chu = json.dumps(r, ensure_ascii=False)
        ok(f'không lộ tên ai {q}', 'sale2' not in chu and 'Bí Mật' not in chu and 'Khách Của' not in chu)
    ok('dưới 3 người góp số thì giấu trung bình', r['tb']['doanh_thu'] is None and r['tb']['diem'] is None and r['tb']['lh_ngay'] is None
       and all(m['tb_doanh_thu'] is None and m['tb_lien_he'] is None for m in r['thang']), r['tb'])
    t.don(e, s3)
    f = t.khach(s2, name='Khách Của Hai B')
    t.don(f, s2)
    r = s1.get('bao_cao/nhan_su', **ky)[1]
    ok('đủ 3 người thì có trung bình', r['tb']['doanh_thu'] is not None and r['tb']['ty_le'] == round(3 / 6 * 100, 1), r['tb'])
    ok('chỉ số mới 1 người có thì vẫn giấu', r['tb']['diem'] is None)
    t.sql('UPDATE customers SET owner_id=? WHERE id=?', t.id2, b)
    r = s1.get('bao_cao/nhan_su', **ky)[1]
    ok('khách đã chuyển người thì giấu tên', r['xin'] and r['xin'][0]['customer_id'] is None and 'Khách A1' not in json.dumps(r, ensure_ascii=False), r['xin'])
    ok('nhân viên không tồn tại thì báo lỗi', ql.get('bao_cao/nhan_su', owner=9999)[0] == 400)

    # ----- Hội thoại -----
    r = ql.get('bao_cao/hoi_thoai', **ky, owner=t.id1)[1]
    # chốt đơn không ghi thêm vì hôm nay đã nói chuyện
    ok('liên hệ 4, nói chuyện 2, gọi 3, nghe 2', (r['nay']['lan'], r['nay']['noi'], r['nay']['goi'], r['nay']['nghe'], r['nay']['khach']) == (4, 2, 3, 2, 3), r['nay'])
    ok('theo ngày cộng đúng', sum(n['lan'] for n in r['theo_ngay']) == 4 and len(r['theo_ngay']) == 21 and r['theo_ngay'][-1]['noi'] == 2)
    ok('theo giờ và thứ', sum(g['lan'] for g in r['gio']) == 4 and all(g['thu'] == dt.date.today().weekday() for g in r['gio']), r['gio'])
    ok('theo kênh và kết quả', {(k['kenh'], k['kq']): k['n'] for k in r['kenh']} == {('Gọi điện', 'Đã nói chuyện'): 1, ('Gọi điện', 'Không nghe máy'): 1, ('Gọi điện', 'Từ chối liên hệ'): 1, ('Zalo', 'Đã nói chuyện'): 1}, r['kenh'])
    ok('ghi chú: 1 đủ ý, 1 quá ngắn', (r['ghi_chu']['can'], r['ghi_chu']['vua'], r['ghi_chu']['ngan']) == (2, 1, 1), r['ghi_chu'])
    cd = {x['ten']: x['khach'] for x in r['chu_de']}
    ok('chủ đề trong ghi chú', cd == {'Giá, ưu đãi': 1, 'Mùi hương': 1}, cd)
    ok('tiêu chí mất điểm', r['tieu_chi']['so'] == 1 and r['tieu_chi']['pt'][7] == 0 and r['tieu_chi']['pt'][0] == 100, r['tieu_chi'])
    s1.post('khach/ghi_chu', id=a, note='Khách không bị ngứa, da đầu nổi mụn sau khi gội')
    s1.post('khach/ghi_chu', id=a, note='Nhờ đánh giá giúp')
    s1.post('khach/luu', id=a, concern='Giá cao')
    r = s1.get('bao_cao/hoi_thoai', **ky, owner=t.id2)[1]
    cd = {x['ten']: x['khach'] for x in r['chu_de']}
    ok('phủ định thì không đếm, "đánh giá" không phải giá', 'Gàu, ngứa, bết' not in cd and cd['Khó chịu, kích ứng'] == 1 and cd['Giá, ưu đãi'] == 1, cd)
    ok('nhắc khó chịu mà chưa có phiếu', [x['id'] for x in r['chua_phieu']] == [a], r['chua_phieu'])
    ok('lý do lấy từ điều băn khoăn, đếm khách đã mua', r['ly_do'] == [dict(ten='Giá cao', khach=1, chot=1), dict(ten='Khác', khach=1, chot=0)], r['ly_do'])
    chu = json.dumps(r, ensure_ascii=False)
    ok('sale không thấy bảng nhân viên và người khác', r['nay']['lan'] == 4 and r['nv'] == [] and 'sale2' not in chu and 'Khách Của' not in chu)
    s1.post('su_co/tao', customer_id=a, product='Dầu gội', lot='', occurred=ng(0), severity='Vừa', description='Nổi mụn')
    r = s1.get('bao_cao/hoi_thoai', **ky)[1]
    ok('có phiếu rồi thì hết nhắc', r['nay']['su_co'] == 1 and not r['chua_phieu'], (r['su_co'], r['chua_phieu']))
    ok('sự cố của khách người khác thì không thấy', s2.get('bao_cao/hoi_thoai', **ky)[1]['su_co'] == [])
    t.sql('UPDATE customers SET owner_id=? WHERE id=?', t.id2, a)
    ok('khách chuyển đi thì ghi chú cũ không còn hiện tên', 'Khách A0' not in json.dumps(s1.get('bao_cao/hoi_thoai', **ky)[1], ensure_ascii=False))
    r = ql.get('bao_cao/hoi_thoai', **ky)[1]
    ok('quản lý thấy từng nhân viên', {n['id'] for n in r['nv']} >= {t.id1, t.id2} and sum(n['lan'] for n in r['nv']) == r['nay']['lan'], r['nv'])
    ok('kỳ dài gộp theo tuần', ql.get('bao_cao/hoi_thoai', tu=ng(-90), den=ng(0))[1]['buoc'] == 7)
    ok('kỳ trống không lỗi', all(ql.get(p, tu=ng(-400), den=ng(-390))[0] == 200 for p in ('bao_cao/hoi_thoai', 'bao_cao/nhan_su')))
