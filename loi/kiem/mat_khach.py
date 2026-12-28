"""Vì sao mất khách: mọi đường đóng khách đều đòi lý do, đường nạp ngoài thì không; dữ liệu cũ giữ nguyên; báo cáo đúng số, đúng quyền."""
import datetime as dt

NAY = dt.date.today()
B, N = 'bao_cao/mat_khach', 'bao_cao/mat_khach/ds'
KN, TC = 'Không nhu cầu', 'Từ chối liên hệ'


def ng(n):
    return (NAY + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ly = t.ql.get('meta')[1]['ly_do']
    _luat(t, ly)
    _nap_ngoai(t)
    _bao_cao(t, ly)
    _quyen(t)


def _luat(t, ly):
    ok, s1, s2, ql = t.ok, t.s1, t.s2, t.ql

    def hs(c):
        return t.sql('SELECT status, dnc, lost_reason, dong_ghi, dong_luc FROM customers WHERE id=?', c)[0]
    duong = {  # mọi đường gọi được từ ngoài
        'ghi nhận, từ chối': lambda c, **k: t.ghi(c, TC, **k),
        'ghi nhận, không nhu cầu': lambda c, **k: t.ghi(c, KN, **k),
        'ghi nhận kèm trạng thái đóng': lambda c, **k: t.ghi(c, 'Đã nói chuyện', status=KN, **k),
        'đổi trạng thái, từ chối': lambda c, **k: s1.post('khach/trang_thai', id=c, status=TC, **k),
        'đổi trạng thái, không nhu cầu': lambda c, **k: s1.post('khach/trang_thai', id=c, status=KN, **k),
        'sửa hồ sơ thành từ chối': lambda c, **k: s1.post('khach/luu', id=c, consent='Từ chối', **k),
    }
    for ten, goi in duong.items():
        c = t.khach()
        truoc = hs(c)
        kq = [goi(c)[0], goi(c, lost_reason=' ')[0], goi(c, lost_reason='Lý do tự chế')[0], goi(c, lost_reason=['x'])[0]]
        ok(f'{ten}: thiếu hoặc sai lý do thì không đóng, không ghi dở', kq == [400] * 4 and hs(c) == truoc and t.viec(c), (kq, hs(c)))
        st, d = goi(c, lost_reason=ly[0], lost_note='chữ này bỏ vì không chọn Khác')
        r = hs(c)
        ok(f'{ten}: có lý do thì đóng', st == 200 and r[0] in (KN, TC) and r[2:4] == (ly[0], '') and r[4][:10] == ng(0), (d, r))
    c = t.khach()
    ok('chọn Khác, không ghi thêm vẫn được', t.ghi(c, KN, lost_reason='Khác')[0] == 200 and hs(c)[2:4] == ('Khác', ''))
    c = t.khach()
    s1.post('khach/trang_thai', id=c, status=TC, lost_reason='Khác', lost_note='chuyển nhà')
    ok('chọn Khác có ghi thêm: lưu và hiện trong lịch sử', hs(c)[2:4] == ('Khác', 'chuyển nhà')
       and t.sql("SELECT COUNT(*) FROM activities WHERE customer_id=? AND content LIKE '%Từ chối liên hệ: Khác: chuyển nhà'", c)[0][0] == 1)
    ok('thêm khách mới đã từ chối cũng phải có lý do', s1.post('khach/luu', name='A', phone='0900000901', consent='Từ chối')[0] == 400
       and not t.sql("SELECT 1 FROM customers WHERE phone='0900000901'") and s1.post('khach/luu', name='A', phone='0900000901', consent='Từ chối', lost_reason=ly[0])[0] == 200)

    c = t.khach()
    ok('lý do cũ trong hồ sơ không tự thành lý do đóng', s1.post('khach/luu', id=c, lost_reason=ly[1])[0] == 200 and t.ghi(c, KN)[0] == 400)
    ok('khách của người khác thì không đóng được', s2.post('khach/trang_thai', id=c, status=KN, lost_reason=ly[0])[0] == 404 and hs(c)[0] != KN)
    t.ghi(c, KN, lost_reason=ly[0])
    ok('khách đã đóng: đổi được lý do, không xóa được', s1.post('khach/luu', id=c, lost_reason='')[0] == 400 and s1.post('khach/luu', id=c, lost_reason=ly[1])[0] == 200 and hs(c)[2] == ly[1])
    k = t.khach()
    t.ghi(k, KN, lost_reason='Khác', lost_note='chuyển nhà')
    ok('đổi từ Khác sang lý do khác: chữ ghi thêm cũ không dính theo', s1.post('khach/luu', id=k, lost_reason=ly[0])[0] == 200 and hs(k)[2:4] == (ly[0], ''), hs(k))
    ok('sai số không cần lý do', s1.post('khach/trang_thai', id=t.khach(), status='Sai số')[0] == 200)
    ok('chăm lại thì đóng lần nữa phải chọn lại', s1.post('khach/trang_thai', id=c, status='Đang Follow')[0] == 200 and t.ghi(c, KN)[0] == 400)
    c = t.khach()
    t.ghi(c, TC, lost_reason=ly[0])
    ok('từ chối chuyển sang không nhu cầu: cần cả lý do mở lại và lý do dừng', ql.post('khach/trang_thai', id=c, status=KN, ly_do='Khách nhắn lại')[0] == 400
       and ql.post('khach/trang_thai', id=c, status=KN, ly_do='Khách nhắn lại', lost_reason=ly[1])[0] == 200 and hs(c)[:3] == (KN, 0, ly[1]))


def _nap_ngoai(t):
    st, d = t.ql.goi('POST', '/api/nhap/xem?ten=a.csv', raw='Tên,SĐT,Nguồn,Trạng thái\nNạp Vào,0900000911,Zalo,Từ chối liên hệ\n'.encode('utf-8-sig'))
    r = t.ql.post('nhap/luu', dong=[x for x in d.get('dong', ()) if x['tt'] == 'moi'], chia_deu=[t.id1])
    k = t.sql("SELECT id, status, COALESCE(lost_reason,''), dong_luc FROM customers WHERE phone='0900000911'")
    t.ok('nạp từ tệp: vẫn vào được, ghi rõ chưa có lý do', r[0] == 200 and k and k[0][1:3] == (TC, '') and k[0][3]
         and t.sql("SELECT COUNT(*) FROM activities WHERE customer_id=? AND content LIKE '%(chưa có lý do)'", k[0][0])[0][0] == 1, (st, d, r, k))


def _bao_cao(t, ly):
    ok, ql = t.ok, t.ql
    # Dữ liệu cũ: đóng trước khi có luật, không ghi giờ đóng. Đưa mọi khách ở trên ra khỏi kỳ thử
    t.sql("UPDATE customers SET dong_luc='2020-01-01T09:00:00' WHERE dong_luc<>''")
    ky = dict(tu=ng(-40), den=ng(-10))

    def dong(n, ly_do, luc=-20, chu=None, tt=KN):
        ra = []
        for _ in range(n):
            c = t.khach()
            t.sql('UPDATE customers SET status=?, lost_reason=?, dong_luc=?, owner_id=? WHERE id=?', tt, ly_do, ng(luc) + 'T09:00:00', chu or t.id1, c)
            ra.append(c)
        return ra
    sp = t.sql('SELECT ma, ten FROM san_pham ORDER BY ma LIMIT 1')[0]

    def don(c, gia, tao=-30, tang=0):
        t.sql("INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,status,created,hang) VALUES(?,?,?,'A','0','x','COD',?,'Hủy đơn',?,'x')", c, gia, gia, ng(tao), ng(tao) + 'T08:00:00')
        t.sql('INSERT INTO don_dong(order_id,ma,so_luong,gia,tang) SELECT MAX(id),?,1,?,? FROM orders', sp[0], gia, tang)
    a = dong(15, ly[0])
    b = dong(5, ly[1])
    dong(3, 'Khác', chu=t.id2)
    ngoai = dong(1, ly[0], luc=-5) + dong(1, ly[0], luc=-60)
    cu = dong(1, '', tt=TC)[0]
    t.sql("UPDATE customers SET dong_luc='', updated=? WHERE id=?", ng(0) + 'T01:00:00', cu)
    t.sql("INSERT INTO activities(customer_id,type,content,created) VALUES(?,'trang_thai','Đã liên hệ → Từ chối liên hệ',?)", cu, ng(-15) + 'T10:00:00')
    nap = dong(1, '')[0]
    for c in a[:4]:
        don(c, 150000)
    don(a[0], 90000, tao=-35)      # đơn cũ hơn: không lấy
    don(b[0], 700000)
    r = ql.get(B, **ky)[1]
    ok('tổng, khách chưa ghi, chưa có lý do', (r['tong'], r['co'], r['chua_ghi'], r['chua_co'], r['du']) == (25, 23, 1, 1, True), r)
    ok('lý do đúng số, Khác nằm cuối', [(o['ten'], o['so']) for o in r['ly_do']] == [(ly[0], 15), (ly[1], 5), ('Khác', 3)], r['ly_do'])
    s = {o['khoa']: o for o in r['sale']}
    ok('sale đủ số thì có lý do, chưa đủ thì không', s[str(t.id1)]['du'] and s[str(t.id1)]['co'] == 20 and s[str(t.id1)]['ly_do'][0] == dict(ten=ly[0], so=15)
       and not s[str(t.id2)]['du'] and s[str(t.id2)]['ly_do'] == [] and s[str(t.id2)]['tong'] == 3, r['sale'])
    ok('sale xếp theo tên, không theo số khách mất', [o['ten'].lower() for o in r['sale']] == sorted(o['ten'].lower() for o in r['sale']))
    g, m = ({o['ten']: o['tong'] for o in r[x]} for x in ('gia', 'san_pham'))
    ok('mức giá lấy đơn gần nhất', g == {'Từ 100 tới dưới 200 nghìn': 4, 'Từ 500 nghìn tới dưới 1 triệu': 1, 'Chưa rõ giá': 20}, g)
    ok('sản phẩm', m == {sp[1]: 5, 'Chưa rõ sản phẩm': 20}, m)
    t.sql('UPDATE customers SET solution=? WHERE id=?', sp[1], a[9])
    r = ql.get(B, **ky)[1]
    ok('chưa có đơn thì lấy món đã tư vấn', {o['ten']: o['tong'] for o in r['san_pham']}[sp[1]] == 6)
    ok('mỗi cách chia cộng lại bằng tổng', all(sum(o['tong'] for o in r[x]) == r['tong'] for x in ('sale', 'gia', 'san_pham')))

    def ds(m_=ql, **k):
        return m_.get(N, **{**ky, **k})
    lech = [(x, o['ten']) for x in ('sale', 'gia', 'san_pham') for o in r[x] if ds(loai=x, khoa=o['khoa'])[1].get('tong') != o['tong']]
    lech += [o['ten'] for o in r['ly_do'] if ds(loai='ly_do', khoa=o['ten'])[1].get('tong') != o['so']]
    ok('bấm vào số nào ra đúng ngần ấy khách', not lech, lech)
    ok('khách cũ hiện chưa ghi, khách nạp hiện chưa có', [[o['id'] for o in ds(loai='ly_do', khoa=k)[1]['ds']] for k in ('Chưa ghi lý do', 'Chưa có lý do')] == [[cu], [nap]])
    ok('danh sách phân trang, loại lạ báo lỗi', len(ds(loai='ly_do', khoa=ly[0], moi_trang=4)[1]['ds']) == 4 and ds(loai='x')[0] == 400 and ds()[0] == 400)
    ok('lọc thời gian', ql.get(B, tu=ng(-7), den=ng(0))[1]['tong'] == 1 and ql.get(B, tu=ng(-9), den=ng(-8))[1]['tong'] == 0 and ngoai)
    t.sql("UPDATE customers SET status='Đang Follow' WHERE id=?", a[1])
    ok('khách quay lại thì không còn tính', ql.get(B, **ky)[1]['tong'] == 24)
    t.ky_mat = ky


def _quyen(t):
    ok, ql, s1, s2, ky = t.ok, t.ql, t.s1, t.s2, t.ky_mat
    r = s2.get(B, **ky, owner=t.id1)
    ok('sale chỉ thấy của mình dù gửi mã người khác', r[0] == 200 and [o['khoa'] for o in r[1]['sale']] == [str(t.id2)] and r[1]['tong'] == 3, r)
    ok('danh sách cũng chỉ của mình', s2.get(N, **ky, owner=t.id1, loai='sale', khoa=t.id1)[1]['tong'] == 0 and s2.get(N, **ky, loai='sale', khoa=t.id2)[1]['tong'] == 3)
    ok('quản lý lọc theo người', ql.get(B, **ky, owner=t.id2)[1]['tong'] == 3)
    ok('chưa đăng nhập bị chặn', t.la.get(B)[0] == 401 and t.la.get(N)[0] == 401)
    for quyen, cho in ((['khach', 'bc_doanh_so'], (403, 403)), (['viec', 'bc_khach_hang'], (200, 403))):
        ma = ql.post('vai_tro/luu', ten=f'Thử {cho[0]}', quyen=quyen)[1]['id']
        t.sql('UPDATE users SET role=? WHERE id=?', ma, t.id1)
        kq = s1.get(B, **ky)[0], s1.get(N, **ky, loai='sale', khoa=t.id1)[0]
        ok(f'vai trò {quyen}', kq == cho, kq)
