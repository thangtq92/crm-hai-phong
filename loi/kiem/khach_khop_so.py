"""Khách và việc giao: hai màn cùng một số lần mua, hẹn lại không làm mất mốc chăm, khóa tài khoản thì chuyển hết việc, sửa phiếu điểm có dấu vết."""
import datetime as dt
import sqlite3

NAY = dt.date.today()


def ng(n):
    return (NAY + dt.timedelta(days=n)).isoformat()


def kiem(t):
    _lan_mua(t)
    _hen_lai(t)
    _khoa_nguoi(t, lambda cu, moi: t.ql.post('nhan_vien/luu', id=cu, name='sale1', username='sale1', role='sale', active=0, giao_cho=moi), 'dự án khóa')
    _khoa_nguoi(t, lambda cu, moi: _trung_tam(t, cu, moi), 'Trung tâm khóa')
    _nguoi_nhan_sai(t)
    _phieu_diem(t)
    _ban_giao_mot_luot(t)


def _tim(o, k):
    """Giá trị đầu tiên của khóa k trong kết quả lồng nhau."""
    return o[k] if k in o else next((v for x in o.values() if isinstance(x, dict) and (v := _tim(x, k)) is not None), None)


def _lan_mua(t):
    """Một khách tách hai đơn trong một ngày là một lần mua, ở cả báo cáo Khách hàng, Tổng quan và Chăm lại khách hàng."""
    def don(c, tao, nhan, tien):
        t.sql("""INSERT INTO orders(customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered,hang)
            VALUES(?,?,?,?,'A','0','x','COD',?,'Giao thành công',?,?,'x')""", c, t.id1, tien, tien, ng(tao), ng(tao) + 'T10:00:00', ng(nhan))
        t.sql("INSERT INTO don_dong(order_id,ma,so_luong,gia) SELECT MAX(id),'goi',1,? FROM orders", tien)
    a, b, c = (t.khach(source='Zalo') for _ in range(3))
    t.sql('UPDATE customers SET created=?', ng(-60) + 'T08:00:00')
    don(a, -50, -48, 300000)   # hai đơn cùng ngày lên, khác ngày nhận: một lần mua
    don(a, -50, -46, 200000)
    don(b, -50, -48, 300000)   # hai ngày khác nhau: hai lần
    don(b, -40, -38, 300000)
    don(c, -50, -48, 900000)
    ky = dict(tu=ng(-90), den=ng(0))
    r, lai, tq = t.ql.get('bao_cao/khach_hang', **ky)[1], t.ql.get('cham_lai_khach_hang', so_thang=24)[1], t.ql.get('bao_cao', **ky)[1]['tong']
    lan = {o['khoa']: (o['so'], o['tien']) for o in r['so_lan']}
    t.ok('hai đơn cùng ngày là một lần mua, tiền vẫn cộng đủ', lan == {1: (2, 1400000), 2: (1, 600000), 3: (0, 0)}, lan)
    quay = sum(o['o'][0][1] for o in r['quay_lai']['hang'])
    t.ok('ba màn cùng số người quay lại', (quay, sum(o['lai'] for o in lai['dot']), tq['khach_mua_lai'], lan[2][0]) == (1, 1, 1, 1), (quay, [o['lai'] for o in lai['dot']], tq['khach_mua_lai'], lan))
    d = {o['id']: o['so_lan'] for k in (1, 2) for o in t.ql.get('bao_cao/khach_hang/ds', **ky, loai='so_lan', khoa=k)[1]['ds']}
    t.ok('thẻ Khách mua lại đếm theo ngày như khối Số lần mua: chỉ người mua hai ngày', r['nay']['mua_lai'] == 1, r['nay'])
    ds = t.ql.get('bao_cao/doanh_so', **ky)[1]
    t.ok('tiền mua lại chỉ tính đơn lên ở ngày sau, không tính đơn tách trong ngày đầu', (tq['doanh_thu_mua_lai'], _tim(ds, 'tien_lai')) == (300000, 300000), (tq['doanh_thu_mua_lai'], str(ds)[:300]))
    don(c, -50, -45, 100000)   # khách c cũng tách đơn trong ngày: cả ba màn vẫn không đổi
    if 'so_don_mua' in {r[1] for r in t.sql('PRAGMA table_info(customers)')}:  # dự án tự gộp số đơn vào hồ sơ khách: gộp theo đơn, hai đơn cùng ngày là 2
        t.sql('UPDATE customers SET so_don_mua=2 WHERE id IN(?,?)', a, c)
    m = t.ql.get('bao_cao/khach_hang', **ky)[1]
    t.ok('hai đơn cùng ngày: thẻ không đếm, khối ghi Mua 1 lần', (m['nay']['mua_lai'], m['so_lan'][0]['so'], t.ql.get('bao_cao', **ky)[1]['tong']['khach_mua_lai']) == (1, 2, 1), (m['nay'], m['so_lan']))
    t.ok('danh sách ghi đúng số lần như nhóm vừa bấm', d == {a: 1, b: 2, c: 1}, d)
    p = t.ql.get('bao_cao/hieu_qua', **ky)[1]['nay']['pheu']
    t.ok('bước Mua lại của phễu cũng đếm theo lần', p[4:] == [3, 3, 1], p)


def _hen_lai(t):
    """Không nghe máy mà chọn ngày hẹn: cuộc nhỡ vẫn đếm, mốc chăm dời tới ngày hẹn chứ không thành xong."""
    k = t.khach()
    t.ghi(k, 'Đã nói chuyện', status='Đang Follow')
    v = min(t.viec(k, 'follow'), key=lambda v: (v['due'], v['id']))
    st, d = t.ghi(k, 'Không nghe máy', task_id=v['id'], next_due=ng(5), next_gio='09:30')
    kh = t.xem(k)['khach']
    t.ok('hẹn lại khi không nghe máy: đếm cuộc nhỡ', st == 200 and kh['miss_count'] == 1, (st, d, kh['miss_count']))
    m = t.sql('SELECT status,due,gio,done_at FROM tasks WHERE id=?', v['id'])[0]
    t.ok('mốc theo dõi dời đúng ngày giờ hẹn, chưa tính xong', m == ('cho', ng(5), '09:30', None), m)
    con = [(x['kind'], x['due']) for x in t.viec(k, 'goi', 'follow') if x['status'] == 'cho' and x['due'] <= ng(5)]
    t.ok('không đẻ thêm việc trùng trong ngày hẹn', con == [('follow', ng(5))], con)

    k = t.khach()
    st, d = t.ghi(k, 'Không nghe máy', next_due=ng(2), next_gio='10:00')
    kh, viec = t.xem(k)['khach'], [(x['kind'], x['due'], x['gio']) for x in t.viec(k) if x['status'] == 'cho']
    t.ok('khách mới không nghe máy, có hẹn: trạng thái và số nhỡ như khi không hẹn', (kh['status'], kh['miss_count']) == ('Không nghe máy', 1), (kh['status'], kh['miss_count']))
    t.ok('việc gọi đúng ngày hẹn, chỉ một việc', viec == [('goi', ng(2), '10:00')], viec)

    k = t.da_mua()
    v = min(t.viec(k, 'cskh'), key=lambda v: (v['due'], v['id']))
    t.sql('UPDATE tasks SET due=? WHERE id=?', ng(0), v['id'])
    t.ghi(k, 'Không nghe máy', task_id=v['id'], next_due=ng(0), next_gio='23:30')
    m = t.sql('SELECT status,due,gio FROM tasks WHERE id=?', v['id'])[0]
    t.ok('mốc sau bán hẹn lại ngay hôm nay cũng không mất', m == ('cho', ng(0), '23:30') and not [x for x in t.viec(k, 'goi') if x['status'] == 'cho'], m)


def _trung_tam(t, cu, moi):
    """Chạy đúng hàm Trung tâm gọi khi khóa người, trên kho tạm."""
    from crm import noi_bo
    db = sqlite3.connect(t.db_path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        kq = noi_bo.luu_nguoi(db, dict(id=cu, active=0, giao_cho=moi), {})
        db.commit()
        return 200, kq
    finally:
        db.close()


def _khoa_nguoi(t, khoa, ten):
    """Khóa nhân viên có chọn người nhận: việc sự cố, phiếu sự cố đang xử lý phải sang người nhận. Hội thoại: xem chat_gui_nhan.py."""
    k = t.khach(t.s2)
    t.sql("INSERT INTO incidents(customer_id,user_id,assignee_id,product,severity,description,status,occurred,created) VALUES(?,?,?,'Xịt','Vừa','ngứa','Đang xử lý',?,?)", k, t.id2, t.id1, ng(0), ng(0) + 'T08:00:00')
    sc = t.sql('SELECT MAX(id) FROM incidents')[0][0]
    t.sql("INSERT INTO incidents(customer_id,user_id,assignee_id,product,severity,description,status,occurred,created) VALUES(?,?,?,'Xịt','Vừa','cũ','Đã xử lý',?,?)", k, t.id2, t.id1, ng(-9), ng(-9) + 'T08:00:00')
    for loai, tt in (('su_co', 'cho'), ('goi', 'tam_dung'), ('goi', 'xong')):
        t.sql("INSERT INTO tasks(customer_id,owner_id,kind,title,due,status,created) VALUES(?,?,?,'thu-khoa',?,?,?)", k, t.id1, loai, ng(0), tt, ng(0))
    st, d = khoa(t.id1, t.id2)
    t.ok(f'{ten}: khóa được', st == 200, d)
    v = t.sql("SELECT status, owner_id FROM tasks WHERE title='thu-khoa' ORDER BY id")
    t.ok(f'{ten}: việc còn dở sang người nhận, việc đã xong giữ tên người làm', v == [('cho', t.id2), ('tam_dung', t.id2), ('xong', t.id1)], v)
    s = t.sql('SELECT id=?, assignee_id FROM incidents WHERE customer_id=? ORDER BY id', sc, k)
    t.ok(f'{ten}: phiếu sự cố đang xử lý sang người nhận, phiếu cũ giữ nguyên', s == [(1, t.id2), (0, t.id1)], s)
    t.sql("UPDATE users SET active=1, khoa_boi='' WHERE id=?", t.id1)
    t.sql("DELETE FROM tasks WHERE title='thu-khoa'")
    t.sql('DELETE FROM incidents')
    t.s1.post('login', username='sale1', password=t.mk)


def _nguoi_nhan_sai(t):
    """Người nhận không có thật hoặc đã khóa: từ chối, không khóa ai, không việc nào đổi chủ. Cả khi người nghỉ không giữ khách nào."""
    k = t.khach(t.s2)
    t.sql("INSERT INTO tasks(customer_id,owner_id,kind,title,due,status,created) VALUES(?,?,'goi','thu-nhan',?,'cho',?)", k, t.id1, ng(0), ng(0))
    khoa = t.sql("INSERT INTO users(name,username,role,active) VALUES('Đã nghỉ','danghi','sale',0) RETURNING id")[0][0]
    chup = lambda: t.sql("SELECT (SELECT active FROM users WHERE id=?), (SELECT owner_id FROM tasks WHERE title='thu-nhan'), (SELECT COUNT(*) FROM customers WHERE owner_id=?)", t.id1, t.id1)  # noqa: E731
    t.sql('UPDATE customers SET owner_id=? WHERE owner_id=?', t.id2, t.id1)
    truoc = chup()
    for ten, moi in (('không có thật', 987654), ('đã khóa', khoa)):
        st, d = t.ql.post('nhan_vien/luu', id=t.id1, name='sale1', username='sale1', role='sale', active=0, giao_cho=moi)
        t.ok(f'dự án: người nhận {ten} thì từ chối, không đổi gì', st == 400 and 'nhận' in d.get('loi', '') and chup() == truoc == [(1, t.id1, 0)], (st, d, chup()))
        from crm.core import Loi
        try:
            d = _trung_tam(t, t.id1, moi)
        except Loi as e:
            d = str(e)
        t.ok(f'Trung tâm: người nhận {ten} thì từ chối, không đổi gì', isinstance(d, str) and chup() == truoc, (d, chup()))
        t.sql("UPDATE users SET active=1, khoa_boi='' WHERE id=?", t.id1)
        t.sql("UPDATE tasks SET owner_id=? WHERE title='thu-nhan'", t.id1)
    t.sql("DELETE FROM tasks WHERE title='thu-nhan'")
    t.sql('DELETE FROM users WHERE id=?', khoa)
    t.s1.post('login', username='sale1', password=t.mk)


def _phieu_diem(t):
    """Sửa, xóa phiếu điểm phải để lại ai làm, phiếu của ai, điểm cũ. Chuyện tính thưởng dựa vào điểm này."""
    from crm.diem import TOI_DA
    n = len(TOI_DA)
    d = dict(user_id=t.id2, call_date=ng(0), points={str(i): 1 for i in range(n)}, violation='Không')
    st, p = t.ql.post('diem/luu', **d)
    t.ok('chấm được phiếu', st == 200, p)
    st, p2 = t.ql.post('diem/luu', id=p['id'], points={str(i): 2 for i in range(n)})
    so = lambda: t.sql("SELECT user_id, viec, chi_tiet FROM nhat_ky WHERE viec LIKE '%phiếu điểm%' ORDER BY id")
    ten = t.sql('SELECT name FROM users WHERE id=?', t.id2)[0][0]
    s = so()
    t.ok('sửa phiếu điểm ghi nhật ký: ai, của ai, điểm cũ sang mới', st == 200 and len(s) == 1 and s[0][0] == 1 and ten in s[0][2] and f"{p['total']} sang {p2['total']}" in s[0][2], s)
    t.ok('sale không xóa được', t.s1.post('diem/xoa', id=p['id'])[0] in (401, 403) and len(so()) == 1)
    st, _ = t.ql.post('diem/xoa', id=p['id'])
    s = so()
    t.ok('xóa phiếu điểm ghi nhật ký kèm điểm đã xóa', st == 200 and len(s) == 2 and 'Xóa' in s[1][1] and ten in s[1][2] and str(p2['total']) in s[1][2], s)


def _ban_giao_mot_luot(t):
    """Giao một phiếu chỉ soạn lại danh sách việc một lần."""
    from crm import ban_giao
    dem, goc = [], ban_giao.soan
    db = sqlite3.connect(t.db_path, timeout=10)
    db.row_factory = sqlite3.Row
    ban_giao.soan = lambda *a: dem.append(1) or goc(*a)
    try:
        pid = ban_giao.giao(db, t.id2, t.id1, 'Trông giúp', {})
        db.rollback()
    finally:
        ban_giao.soan = goc
        db.close()
    t.ok('giao ca: soạn danh sách một lần', pid and len(dem) == 1, len(dem))
