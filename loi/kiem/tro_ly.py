"""Hàng chờ gọi của Trợ lý cuộc gọi: GET /api/viec/hom_nay?goi=1"""
import datetime as dt


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    hang = lambda m, **q: m.get('viec/hom_nay', goi=1, **q)[1]
    ten = lambda d: [v['customer_id'] for v in d['ds']]

    a, b, c, d, e, f = (t.khach() for _ in range(6))
    k2 = t.khach(s2)
    dat = lambda cid, due, gio='': t.sql("UPDATE tasks SET due=?,gio=? WHERE customer_id=? AND status='cho'", due, gio, cid)
    dat(a, ng(0))
    dat(b, ng(-3))
    dat(c, ng(0), '23:59')
    dat(d, ng(1))
    dat(e, ng(0), '00:00')
    dat(f, ng(-1))
    # một khách hai việc tới hạn chỉ hiện một dòng, lấy việc quá hạn
    s1.post('viec/them', customer_id=f, title='Gọi thêm', due=ng(0))
    h = hang(s1)
    if dt.datetime.now().strftime('%H:%M') < '23:59':
        ok('thứ tự: quá hạn lâu trước, có giờ đã tới, không giờ, hẹn giờ sau ở cuối', ten(h) == [b, f, e, a, c], ten(h))
        ok('số đếm', (h['tong'], h['qua_han'], h['hen_sau'], h['xong']) == (5, 2, 1, 0), {k: v for k, v in h.items() if k != 'ds'})
    ok('ba mục cộng lại bằng tổng', h['qua_han'] + h['hom_nay'] + h['hen_sau'] == h['tong'] == h['tong_loc'], h)
    for m in ('qua_han', 'hom_nay', 'hen_sau'):
        l = hang(s1, loc=m)
        ok(f'lọc {m}: danh sách khớp số trên ô, số khác giữ nguyên', len(l['ds']) == l['tong_loc'] == h[m] and l['tong'] == h['tong'] and ten(l) == [v['customer_id'] for v in h['ds'] if v['muc'] == m], l)
    ok('mục lọc lạ báo lỗi', s1.get('viec/hom_nay', goi=1, loc='x')[0] == 400)
    p = hang(s1, moi_trang=2, trang=2)
    ok('phân trang, tổng không đổi', ten(p) == ten(h)[2:4] and p['tong'] == 5, ten(p))
    ok('sale chỉ thấy khách mình, kể cả khi gửi mã người khác', ten(hang(s2)) == [k2] and ten(hang(s2, owner=t.id1)) == [k2])
    ok('quản lý thấy cả đội, lọc được theo người', hang(ql)['tong'] == 6 and ten(hang(ql, owner=t.id2)) == [k2])
    t.ghi(b, 'Đã nói chuyện', task_id=t.viec(b, 'goi')[0]['id'])
    h = hang(s1)
    ok('ghi kết quả xong thì ra khỏi hàng, tăng số đã xong', b not in ten(h) and h['xong'] == 1, h)
    t.ghi(a, 'Từ chối liên hệ', lost_reason='Khác')
    ok('khách từ chối không còn trong hàng', a not in ten(hang(s1)))
    ok('không gửi goi=1 thì giữ dạng cũ', {'qua_han', 'hom_nay', 'sap_toi', 'so', 'qua_nv', 'xin_giam', 'chua_lich'} <= set(s1.get('viec/hom_nay')[1]))
    # vai trò có màn Trợ lý nhưng không có quyền ghi: đọc được, không ghi được; không có màn thì bị chặn
    t.sql("INSERT INTO vai_tro(id,ten,mo_ta,quyen,thu_tu) VALUES('doc_kb','Đọc kịch bản','','[\"tro-ly\"]',90),('khong','Không màn','','[\"khach\"]',91)")
    ma = lambda u, r: ql.post('nhan_vien/luu', name=u, username=u, role=r, active=True, password=t.mk)
    n = type(ql)(ql.port)
    if ma('doc1', 'doc_kb')[0] == 200 and ma('khong1', 'khong')[0] == 200:
        n.post('login', username='doc1', password=t.mk)
        ok('chỉ đọc: xem hàng được, không ghi được', n.get('viec/hom_nay', goi=1)[0] == 200 and n.post('khach/ghi_nhan', customer_id=c, result='Đã nói chuyện')[0] == 403)
        n.post('login', username='khong1', password=t.mk)
        ok('không có màn Trợ lý thì bị chặn', n.get('viec/hom_nay', goi=1)[0] == 403)
    else:
        ok('tạo được nhân viên vai trò tự đặt', False)
    ok('chưa đăng nhập thì chặn', t.la.get('viec/hom_nay', goi=1)[0] == 401)
