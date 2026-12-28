"""Xử lý đơn hàng loạt, xóa và khôi phục đơn, lên đơn kèm khách mới trong một giao dịch."""
import datetime as dt


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    tt = lambda i: (t.sql('SELECT status FROM orders WHERE id=?', i) or [('mất',)])[0][0]
    lam = lambda m, viec, ids, **k: m.post('don/loat', viec=viec, ids=ids, **k)
    k1, k2, k3, k4 = (t.khach(name=n) for n in ('Lô Một', 'Lô Hai', 'Lô Ba', 'Lô Bốn'))
    a, b, c = (t.don(k)[1]['id'] for k in (k1, k2, k3))
    t.giao(c, st='Hủy đơn', reason='đổi ý')
    ql.post('khach/giao', ids=[k4], owner_id=t.id2)
    d = t.don(k4, s2)[1]['id']  # đơn của sale khác

    ok('việc, quyền gửi lên sai kiểu: báo lỗi gọn, không hỏng', [s1.post('don/loat', viec=v, ids=[a])[0] for v in ([[]], {'a': 1})] == [400, 400]
       and ql.post('vai_tro/luu', ten='Vai lạ', quyen=[[]])[0] == 400)
    # Xem trước không đổi gì
    truoc = t.sql('SELECT COUNT(*) FROM activities')[0][0]
    st, r = lam(s1, 'gui', [a, b, c, d, 99999], xem=True)
    ok('xem trước: làm được 2, bỏ qua 3 kèm lý do', st == 200 and [o['id'] for o in r['xong']] == [a, b] and [o['id'] for o in r['bo_qua']] == [c, d, 99999] and all(o['vi'] for o in r['bo_qua']), r)
    ok('không lộ tên khách của người khác', all(not o['ten'] for o in r['bo_qua'][1:]), r)
    ok('xem trước không ghi gì', (tt(a), tt(b), t.sql('SELECT COUNT(*) FROM activities')[0][0]) == ('Chờ giao', 'Chờ giao', truoc))

    # Gửi vận chuyển
    ok('gửi phải có hãng', lam(s1, 'gui', [a])[0] == 400 and tt(a) == 'Chờ giao')
    st, r = lam(s1, 'gui', [a, b, c, d], hang='Hãng Thử', ma_vd={str(a): 'VD1', str(b): 'VD1'})
    ok('trùng mã vận đơn: đơn sau bị bỏ qua, đơn trước vẫn gửi', [o['id'] for o in r['xong']] == [a] and len(r['bo_qua']) == 3 and (tt(a), tt(b)) == ('Đang giao', 'Chờ giao'), r)
    ok('lưu hãng và mã vận đơn', t.sql('SELECT van_chuyen,ma_vd FROM orders WHERE id=?', a) == [('Hãng Thử', 'VD1')])
    ok('khách sang Đang giao hàng như khi gửi từng đơn', t.tt(k1) == 'Đang giao hàng', t.tt(k1))
    ok('đơn của người khác không đổi', tt(d) == 'Chờ giao')
    r = lam(s1, 'gui', [a], hang='Hãng Thử', ma_vd={str(a): 'VD9'})[1]
    ok('đơn đang giao ghi thêm được mã vận đơn', len(r['xong']) == 1 and t.sql('SELECT ma_vd FROM orders WHERE id=?', a) == [('VD9',)], r)
    ok('nhớ hãng đã dùng', lam(s1, 'gui', [b], xem=True)[1]['hang'] == ['Hãng Thử'])

    # Đã giao, thu tiền
    r = lam(s1, 'giao', [a, c], ngay=ng(0))[1]
    ok('đã giao: lô dùng đúng hàm một đơn, có lịch chăm sóc', [o['id'] for o in r['xong']] == [a] and t.viec(k1, 'cskh') and len(r['bo_qua']) == 1, r)
    r = lam(s1, 'thu', [a, c])[1]
    ok('thu tiền: đơn hủy bị bỏ qua', [o['id'] for o in r['xong']] == [a] and len(r['bo_qua']) == 1, r)
    ok('thu lần nữa thì bỏ qua', not lam(s1, 'thu', [a])[1]['xong'])
    ok('người khác vừa đổi bước thì bỏ qua', 'người khác' in lam(s1, 'huy', [b], ly_do='x', tu={str(b): 'Đang giao'})[1]['bo_qua'][0]['vi'] and tt(b) == 'Chờ giao')

    # Hủy, hoàn tác
    ok('hủy phải có lý do', lam(s1, 'huy', [b])[0] == 400 and tt(b) == 'Chờ giao')
    r = lam(s1, 'huy', [a, b], ly_do='Đặt trùng đơn')[1]
    ok('hủy: đơn đã giao bị bỏ qua', [o['id'] for o in r['xong']] == [b] and tt(b) == 'Hủy đơn' and tt(a) == 'Giao thành công', r)
    ok('sale không hoàn tác hủy được', lam(s1, 'bo_huy', [b])[0] == 403)
    ok('quản lý hoàn tác hủy', len(lam(ql, 'bo_huy', [b], tu={str(b): 'Chờ giao'})[1]['xong']) == 1 and tt(b) == 'Chờ giao' and t.tt(k2) == 'Đã chốt đơn', t.tt(k2))
    lam(ql, 'gui', [b], hang='Hãng Thử')
    lam(ql, 'huy', [b], ly_do='nhầm')
    lam(ql, 'bo_huy', [b], tu={str(b): 'Đang giao'})
    ok('hoàn tác đưa về đúng bước Đang giao', tt(b) == 'Đang giao')

    # Xóa
    k5, k6 = t.khach(name='Lô Năm'), t.khach(name='Lô Sáu')
    cu5 = t.tt(k5)
    e, f = t.don(k5)[1]['id'], t.don(k6)[1]['id']
    ok('sale không xóa được đơn', lam(s1, 'xoa', [e])[0] == 403 and tt(e) == 'Chờ giao')
    s1.post('don/thu_tien', id=f)
    st, r = lam(ql, 'xoa', [a, b, c, e, f])
    ok('chỉ xóa đơn chưa gửi, chưa thu; đã thu, đã giao, đã hủy bị chặn', [o['id'] for o in r['xong']] == [e] and len(r['bo_qua']) == 4 and tt(e) == 'mất', r)
    ok('lý do chặn nói rõ đã thu tiền', 'thu tiền' in r['bo_qua'][-1]['vi'], r['bo_qua'])
    ok('xóa sạch dòng hàng, việc giao', not t.sql('SELECT 1 FROM don_dong WHERE order_id=?', e) and not t.sql("SELECT 1 FROM tasks WHERE order_id=?", e))
    ok('khách về lại trạng thái trước khi có đơn', t.tt(k5) == cu5, (cu5, t.tt(k5)))
    ok('danh sách đơn không còn đơn đã xóa', e not in [o['id'] for o in ql.get('don')[1]['ds']])
    d = t.sql("SELECT chi_tiet,customer_id FROM nhat_ky WHERE viec='Xóa đơn' ORDER BY id DESC LIMIT 1")[0]
    ok('nhật ký ghi mã khách, hàng, tiền; không ghi địa chỉ, số điện thoại', f'khách số {d[1]}, số đuôi ' in d[0] and 'tổng ' in d[0] and '1 Phố Mẫu' not in d[0] and t.sql('SELECT phone FROM customers WHERE id=?', d[1])[0][0] not in d[0], d)
    r = lam(ql, 'bo_xoa', [e])[1]
    ok('khôi phục đơn đã xóa: đủ dòng hàng, về Chờ giao', len(r['xong']) == 1 and tt(e) == 'Chờ giao' and len(ql.get('don/xem', id=e)[1]['dong']) == 3 and t.viec(k5, 'giao'), r)
    ok('khôi phục hai lần thì bỏ qua', not lam(ql, 'bo_xoa', [e])[1]['xong'])
    cuoi = t.don(t.khach())[1]['id']
    lam(ql, 'xoa', [cuoi])
    ok('đơn mới không lấy lại số đơn đã xóa', t.don(t.khach())[1]['id'] == cuoi + 1)

    ok('chặn danh sách rỗng, quá 500, việc lạ', [lam(ql, *v)[0] for v in (('huy', []), ('huy', list(range(1, 502))), ('lạ', [a]))] == [400] * 3)
    ok('chọn mọi đơn đang lọc', len(ql.get('don', chi_id=1, status='Đang giao')[1]['ds']) == 1 and all(o['id'] != d for o in s1.get('don', chi_id=1)[1]['ds']))
    ok('xuất danh sách giao cần quyền xuất', s1.get('don/xuat', ids=str(a))[0] == 403 and ql.goi('GET', '/api/don/xuat?ids=' + str(a), None)[0] == 200)

    # Lên đơn kèm khách mới
    dem = lambda: t.sql('SELECT (SELECT COUNT(*) FROM customers),(SELECT COUNT(*) FROM orders),(SELECT COUNT(*) FROM tasks)')[0]
    moi = dict(customer_id=None, khach_moi=dict(name='Khách Tại Chỗ', phone='0911222333', xung_ho='Cô'), phone='0911222333', receiver='Khách Tại Chỗ')
    n = dem()
    for ten, k in (('thiếu địa chỉ', dict(address='')), ('chưa xác nhận', dict(checklist=[])), ('sai tổng tiền', dict(tong=1)), ('không có hàng', dict(dong=[]))):
        ok(f'đơn hỏng ({ten}) thì không tạo khách', t.don(None, **moi, **k)[0] >= 400 and dem() == n, dem())
    st, r = t.don(None, **moi, ma_gui='lan-gui-1')
    kh = t.sql('SELECT id,name,xung_ho,owner_id,status FROM customers WHERE phone=?', '0911222333')
    ok('tạo khách và đơn cùng lúc, khách thuộc người lên đơn', st == 200 and len(kh) == 1 and kh[0][1:] == ('Khách Tại Chỗ', 'Cô', t.id1, 'Đã chốt đơn'), (r, kh))
    ok('gửi lại cùng lần bấm thì trả đơn cũ', t.don(None, **moi, ma_gui='lan-gui-1') == (200, r) and dem()[1] == n[1] + 1, r)
    ok('số đã có của mình: báo tên, không tạo đơn', 'Khách Tại Chỗ' in t.don(None, **moi)[1]['loi'] and dem()[1] == n[1] + 1)
    st, r = t.don(None, s2, **moi)
    ok('số của người khác: báo, không lộ tên', st == 400 and 'đã có' in r['loi'] and 'Khách Tại Chỗ' not in r['loi'], r)

    r = s1.get('don/len', q='0911222333', chay=1)[1]
    ok('tìm khách khi lên đơn: có địa chỉ, đơn gần nhất, mã bán chạy', len(r['ds']) == 1 and r['ds'][0]['address'] == '1 Phố Mẫu' and r['ds'][0]['don_id'] and set(r['chay']) == {'goi', 'xa', 'xit'}, r)
    r = s2.get('don/len', q='0911 222 333')[1]
    ok('sale khác gõ số đó: không thấy khách, có câu báo', not r['ds'] and 'đã có' in r['bao'], r)
    r = s1.get('don/len', q='0911222334')[1]
    ok('số chưa có thì cho thêm mới', not r['ds'] and r['so'] == '0911222334' and not r['bao'], r)

    # Xóa khách thì bản lưu đơn đã xóa (có tên, số, địa chỉ) cũng mất, của khách khác thì còn
    k1, k2 = t.khach(), t.khach()
    m1, m2 = t.don(k1)[1]['id'], t.don(k2)[1]['id']
    ok('xóa hai đơn tạo nhầm', len(lam(ql, 'xoa', [m1, m2])[1]['xong']) == 2)
    luu = lambda: {r[0] for r in t.sql("SELECT key FROM settings WHERE key IN(?,?)", f'don_xoa_{m1}', f'don_xoa_{m2}')}
    truoc = luu()
    ok('xóa khách dọn luôn bản lưu của khách đó', ql.post('khach/xoa', id=k1)[0] == 200 and truoc == {f'don_xoa_{m1}', f'don_xoa_{m2}'} and luu() == {f'don_xoa_{m2}'}, (truoc, luu()))
