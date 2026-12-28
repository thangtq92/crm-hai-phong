"""Cấp quản lý không đứng trong danh sách, bộ lọc, xếp hạng sale. Tổng doanh số giữ nguyên, đơn của họ vẫn mở và lọc được."""
import datetime as dt
import json
import os


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    ky = dict(tu=ng(-6), den=ng(0))
    for u, vai in (('giamdoc1', 'giam_doc'), ('truong1', 'truong_nhom')):
        ql.post('nhan_vien/luu', name=f'Người {u}', username=u, role=vai, active=True, password=t.mk)
    ma = {r[0]: r[1] for r in t.sql('SELECT username,id FROM users')}
    idql = ql.get('me')[1]['user']['id']
    cap = {u['id']: u['ql'] for u in ql.get('meta')[1]['users']}
    ok('Quản lý, Giám đốc là cấp quản lý; Trưởng nhóm được chia khách, sale thì không', (cap[idql], cap[ma['giamdoc1']], cap[ma['truong1']], cap[t.id1]) == (True, True, False, False), cap)

    kh = [t.khach(phone=f'090000015{i}') for i in range(5)]

    def don(k, nv, tien):
        t.sql("""INSERT INTO orders(customer_id,user_id,loai,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,closed_at,delivered,cu)
            VALUES(?,?,'Bán',1,'x',?,?,'A','0900000000','x','COD',?,'Giao thành công',?,?,?,0)""", k, nv, tien, tien, ng(3), ng(-1) + 'T08:00:00', ng(0) + 'T07:00:00', ng(0))
        i = t.sql('SELECT MAX(id) FROM orders')[0][0]
        t.sql("INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,'goi',1,?)", i, tien)
        return i
    cua = [don(kh[0], t.id1, 100000), don(kh[1], idql, 900000), don(kh[2], ma['giamdoc1'], 50000), don(kh[3], ma['truong1'], 200000), don(kh[4], None, 30000)]
    tong, cua_ql = 1280000, 950000

    n = ql.get('bao_cao/nhan_su', **ky)[1]
    ten = {r['id'] for r in n['ds']}
    ok('Nhân sự: không có tên cấp quản lý, Trưởng nhóm vẫn có', not {idql, ma['giamdoc1']} & ten and {t.id1, ma['truong1']} <= ten, ten)
    ok('Nhân sự: một dòng Quản lý gom hai người', (n['quan_ly']['name'], n['quan_ly']['doanh_thu'], n['quan_ly']['so_don'], n['quan_ly']['tb_don']) == ('Quản lý', cua_ql, 2, 475000), n['quan_ly'])
    ok('Nhân sự: các dòng cộng lại bằng tổng, tổng không đổi', sum(r['doanh_thu'] for r in n['ds']) + n['quan_ly']['doanh_thu'] + n['chua_ro']['doanh_thu'] == n['tong']['doanh_thu'] == tong, n['tong'])
    ok('Nhân sự: biểu đồ sáu tháng cũng gom', {r['name'] for r in n['thang']['nguoi'] if r['id'] < 1} == {'Quản lý', 'Chưa rõ người bán'} and sum(sum(r['so']) for r in n['thang']['nguoi']) == tong, n['thang'])
    ok('Nhân sự: nhịp liên hệ không có cấp quản lý', not {idql, ma['giamdoc1']} & {r['id'] for r in n['nhip']['ds']})
    ok('trang riêng của một quản lý vẫn mở được', ql.get('bao_cao/nhan_su', **ky, owner=idql)[1]['nay']['doanh_thu'] == 900000)
    b = ql.get('dashboard', **ky)[1]['nay']
    ok('Dashboard: tổng không đổi', b['tong']['doanh_thu'] == sum(r['doanh_thu'] for r in b['theo_sale']) == tong, b['tong'])

    ds = lambda p, **k: ql.get(p, **k)  # noqa: E731
    r = ds('don', **ky, owner='ql')[1]
    ok('Đơn hàng: lọc Quản lý ra đúng đơn của cả nhóm', {d['id'] for d in r['ds']} == {cua[1], cua[2]} and r['tinh']['doanh_thu'] == cua_ql, r['tinh'])
    ok('Đơn hàng: đường dẫn cũ lọc theo một quản lý vẫn chạy', {d['id'] for d in ds('don', **ky, owner=idql)[1]['ds']} == {cua[1]})
    ok('Đơn hàng: tài khoản quản lý đã khóa vẫn nằm trong nhóm', t.sql('UPDATE users SET active=0 WHERE id=?', ma['giamdoc1']) == [] and len(ds('don', **ky, owner='ql')[1]['ds']) == 2)
    ok('lọc sai kiểu vẫn báo lỗi', ds('don', owner='abc')[0] == 400)
    t.sql('UPDATE customers SET owner_id=? WHERE id=?', idql, kh[1])
    x = [{d['id'] for d in s1.get('don', **ky, **o)[1]['ds']} for o in ({}, {'owner': 'ql'})]
    ok('sale gửi owner=ql vẫn chỉ thấy đúng những đơn vốn được xem', x[0] == x[1] and cua[1] not in x[1], x)

    t.sql('UPDATE tasks SET owner_id=? WHERE customer_id=?', idql, kh[1])
    r = ds('khach', owner='ql', trang=1)[1]
    ok('Khách hàng: lọc Quản lý', {k['id'] for k in r['ds']} == {kh[1]}, r['ds'])
    x = [ds('viec', owner=o, trang=1, moi_trang=50, muc='can_lam') for o in ('ql', idql)]
    ok('Việc hôm nay: lọc Quản lý ra việc như lọc đúng người', x[0][0] == x[1][0] == 200 and x[0][1] == x[1][1], x[0][1])
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'viec.js'), encoding='utf-8') as f:
        ok('Việc hôm nay: dòng Quản lý ở khối dồn việc có hình, không lệch cột', "${ddNV(x.id) || chuDau(x.name, 'be')}<span>${x.name}</span><i>" in f.read())
    ok('Trợ lý, Lịch nhận lọc Quản lý', ds('viec/hom_nay', goi=1, owner='ql')[0] == 200 and ds('viec', tu=ng(-1), den=ng(3), owner='ql')[0] == 200)

    s, r = ds('bao_cao/tuy_chinh', ch=json.dumps(dict(dong='nguoi_ban', so=['tien', 'so_don'])), **ky)
    if s == 200:  # chỉ dự án có kết nối
        hang = {d['ten']: d['so']['tien'] for d in r['dong']}
        ok('Phân tích theo người bán: quản lý một dòng, tổng khớp', hang.get('Quản lý') == cua_ql and 'Người giamdoc1' not in hang and sum(hang.values()) == tong, hang)
        r = ds('bao_cao/tuy_chinh', ch=json.dumps(dict(dong='nguoi_ban', so=['tien'], loc={'nguoi_ban': [f'u{idql}']})), **ky)[1]
        ok('Phân tích: báo cáo cũ lọc theo một quản lý nay là nhóm Quản lý', r['tong']['tien'] == cua_ql and r['ten_loc']['nguoi_ban'] == [['ql', 'Quản lý']], r['ten_loc'])
        r = ds('bao_cao/tuy_chinh/don', ch=json.dumps(dict(dong='nguoi_ban', loc={'nguoi_ban': ['ql']})), **ky)[1]
        ok('Phân tích: danh sách đơn vẫn ghi đúng tên người chốt', 'Người giamdoc1' in {d['nguoi'] for d in r['ds']} and r['tien'] == cua_ql, r['ds'])
    for i in cua:
        t.sql("INSERT INTO don_pos(order_id,shop,ma,tt_goc) VALUES(?,'1',?,3)", i, str(i))
    t.sql("UPDATE orders SET status='Hoàn hàng' WHERE id IN(?,?)", cua[0], cua[1])
    s, r = ds('pos/hoan/bao_cao', **ky)
    if s == 200:
        ok('Hàng hoàn theo nhân viên: quản lý một dòng', [d['ten'] for d in r['nhan_vien']].count('Quản lý') == 1 and not {'Người giamdoc1'} & {d['ten'] for d in r['nhan_vien']}, r['nhan_vien'])
        x = ds('pos/hoan/bao_cao', owner='ql', **ky)[1]
        ok('Hàng hoàn: báo cáo lọc Quản lý', (x['tong']['don'], x['tong']['hoan']) == (2, 1), x['tong'])
        x = ds('pos/hoan', tab='da', owner='ql', **ky)
        ok('Hàng hoàn: lọc Quản lý chỉ còn đơn của nhóm', x[0] == 200 and [d.get('id', d.get('order_id')) for d in x[1]['ds']] == [cua[1]], x)
    ok('Chăm lại, Hội thoại, Chăm khách vẫn mở', [ds(p, **ky)[0] for p in ('cham_lai', 'bao_cao/hoi_thoai')] == [200, 200] and ds('cham_lai_khach_hang')[0] in (200, 403, 404))
