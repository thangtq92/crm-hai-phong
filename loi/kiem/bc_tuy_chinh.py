"""Báo cáo Phân tích (tự chỉnh, đề xuất), Chăm khách và dòng gợi ý trong hồ sơ, trên đơn từ POS Cake giả."""
import json

from .pancake import Gia, don_gia, mon, noi
from .pos_ban import ng

P, V, N = 'bao_cao/tuy_chinh', 'bao_cao/khach_vang', 60 * 24


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    gia = Gia()
    # (số máy, trạng thái POS, đặt mấy ngày trước, món). 3 đã nhận, 6 hủy, 5 hoàn, 0 mới. Mỗi đơn goi x2 = 220.000
    HAI = [mon('goi', 2), mon('xa', 1, 200000)]  # 420.000
    don = [('0912000001', 3, 20, HAI), ('0912000002', 3, 20, HAI), ('0912000003', 3, 8, HAI),
           ('0912000004', 3, 8, None), ('0912000005', 3, 22, None), ('0912000005', 3, 10, None),  # 05 mua lại sau 12 ngày
           ('0912000006', 6, 5, None), ('0912000006', 3, 4, None),  # 06 đặt trùng: hủy một, nhận một
           ('0912000007', 6, 6, None),                              # 07 mất thật
           ('0912000008', 5, 9, None), ('0912000008', 0, 1, None),  # 08 từng hoàn, đang có đơn chờ
           ('0912000009', 6, 3, None), ('0912000010', 0, 0, None)]
    for sdt, tt, n, dong in don:
        don_gia(gia, sdt, tt, dong, tao=-n * N, p_utm_source='FB', assigning_seller=None)
    noi(t, gia)
    kh = lambda duoi: t.sql('SELECT id FROM customers WHERE phone LIKE ?', '%' + duoi)[0][0]
    t.sql("UPDATE orders SET delivered=substr(created,1,10)||'T10:00:00', closed_at=substr(created,1,10)||'T10:00:00' WHERE status='Giao thành công' AND phone LIKE '09120000%'")
    # 09 chỉ để lại số: đơn hủy không có món, không có tiền
    so9 = t.sql('SELECT id FROM orders WHERE customer_id=?', kh('0912000009'))[0][0]
    t.sql('DELETE FROM don_dong WHERE order_id=?', so9)
    t.sql("UPDATE orders SET subtotal=0,discount=0,ship=0,total=0,hang='' WHERE id=?", so9)
    ky = dict(tu=ng(-29), den=ng(0))
    xem = lambda m=ql, **ch: m.get(P, **ky, ch=json.dumps(dict(dict(dong='nguoi_ban', cot='', so=['tao'], o='', loc={}, moc='len', kieu=''), **ch)))

    # ---------- Số liệu ----------
    ma, khai = ql.get(P + '/khai')
    ok('mở được phần khai báo', ma == 200 and len(khai['mau']) >= 15 and khai['chieu'] and khai['chi_so'], ma)
    ds = ql.get('bao_cao/doanh_so', **ky)[1]['tong']['nay']
    hong = []
    for m in khai['mau']:
        ma, r = ql.get(P, **ky, ch=json.dumps(m['ch']))
        if ma != 200 or (m['ch']['moc'] == 'len' and not m['ch']['loc'] and 'tien' in r['tong'] and r['tong']['tien'] != ds['doanh_thu']):
            hong.append((m['id'], ma, r if ma != 200 else r['tong'].get('tien')))
    ok('mọi mẫu chạy được, tổng tiền khớp báo cáo Doanh số', not hong, hong)
    r = xem(so=['tao', 'trung', 'mat', 'tl_mat', 'so_don', 'tien'])[1]['tong']
    ok('đơn hủy vì đặt trùng không tính là mất', (r['tao'], r['trung'], r['mat'], r['tl_mat']) == (12, 1, 1, 9.1), r)
    r = xem(dong='san_pham', so=['tien', 'so_don'], o='tien')[1]
    ok('chia theo sản phẩm: cộng dòng bằng tổng tiền', sum(d['so']['tien'] for d in r['dong']) == r['tong']['tien'] == ds['doanh_thu'], r['tong'])
    r = xem(dong='so_mon', so=['tl_hoan', 'hoan'])[1]
    ok('đơn hoàn vẫn xếp đúng số món lúc đặt', {d['ten']: d['so']['hoan'] for d in r['dong'] if d['so']['hoan']} == {'2 món': 1}, r['dong'])
    r = xem(dong='trang_thai', cot='tuan', so=['tao'], o='tao')[1]
    ok('chia hai chiều: cộng các cột bằng tổng', sum(v or 0 for v in r['cheo']['tong']) == r['tong']['tao'], r['cheo'])
    ma, r = ql.get(P + '/don', **ky, ch=json.dumps(dict(dong='trang_thai', cot='', so=['tao'], o='', loc={'trang_thai': ['Hoàn hàng']}, moc='len', kieu='')))
    ok('bấm một dòng ra đúng đơn', ma == 200 and r['tong'] == 1 and r['ds'][0]['kh'] == kh('0912000008'), r)
    ok('cấu hình sai thì báo lỗi, không hỏng máy', [xem(**k)[0] for k in (dict(dong='x'), dict(cot='x'), dict(loc={'x': ['1']}))] == [400] * 3 and [xem(**k)[0] for k in (dict(so=['x']), dict(loc=[1]), dict(moc='x'))] == [200] * 3 and ql.get(P, ch='{')[0] == 400)
    ok('đề xuất chạy được khi ít đơn', ql.get(P + '/de_xuat', **ky)[0] == 200)

    # ---------- Lưu báo cáo ----------
    ch = khai['mau'][0]['ch']
    ma, r = ql.post(P + '/luu', ten='<b>Của tôi</b>', ch=ch, chung=True)
    ok('lưu được', ma == 200 and r['id'], r)
    ok('trùng tên thì báo', ql.post(P + '/luu', ten='<b>Của tôi</b>', ch=ch)[0] == 400)
    ok('người khác không xóa được', s1.post(P + '/xoa', id=r['id'])[0] in (403, 404))
    ok('xóa được, xóa lần hai thì báo', [ql.post(P + '/xoa', id=r['id'])[0] for _ in '12'] == [200, 404])
    ok('chưa đăng nhập thì không xem được', [t.la.get(p)[0] for p in (P, P + '/khai', P + '/de_xuat', V, V + '/ds')] == [401] * 5)

    # ---------- Chăm khách ----------
    ma, d = ql.get(V, **ky)
    dem = lambda d: {n['k']: n['so'] for n in d['nhom']}
    ds_nhom = lambda k, m=ql, **q: m.get(V + '/ds', **ky, nhom=k, **q)
    ma_kh = lambda k: {c['id'] for c in ds_nhom(k, moi_trang=100)[1]['ds']}
    cho = {'can_than': ['0912000008'], 'de_so': ['0912000009'], 'huy': ['0912000007'], 'hoi_tham': ['0912000003', '0912000004', '0912000005', '0912000006'], 'moi_them': ['0912000001', '0912000002']}
    ok('mỗi khách vào đúng nhóm', ma == 200 and all({kh(s) for s in v} <= ma_kh(k) for k, v in cho.items()), {k: ma_kh(k) for k in cho})
    ok('không khách nào ở hai nhóm', sum(len(ma_kh(k)) for k in dem(d)) == len(set().union(*(ma_kh(k) for k in dem(d)))))
    ok('số trên thẻ bằng số trong danh sách', all(ds_nhom(k)[1]['tong'] == n for k, n in dem(d).items()), dem(d))
    n = d['nay']
    ok('sáu chỉ số', (n['len_'], n['mat'], n['trung'], n['nhieu'], n['don_mon']) == (11, 1, 1, 3, 9) and n['gt_don'] == round(ds['doanh_thu'] / n['so_don']), n)
    ok('khách hụt lượt đầu mà sau vẫn mua', (n['hut'], n['cuu']) == (3, 1), n)
    m = {i['ten']: i for i in d['mon']}
    ok('món hay mua kèm cần từ 3 khách', any(i['kem'] and i['kem'][0][1] == 3 for i in d['mon']), m)
    ok('nhóm lạ thì báo lỗi', ds_nhom('x')[0] == 400)
    c1 = kh('0912000001')
    t.sql("INSERT INTO activities(customer_id,user_id,type,result,created) VALUES(?,?,'lien_he','Nghe máy',?)", c1, t.id1, ng(0) + 'T08:00:00')
    ok('vừa liên hệ thì không nhắc lại', c1 not in ma_kh('moi_them') and dem(ql.get(V, **ky)[1])['moi_them'] == dem(d)['moi_them'] - 1)
    c2 = kh('0912000002')
    t.sql('UPDATE customers SET dnc=1 WHERE id=?', c2)
    ok('khách từ chối liên hệ không bao giờ hiện', c2 not in ma_kh('moi_them') and ql.get('khach/xem', id=c2)[1]['goi_y'] is None)
    t.sql('UPDATE customers SET dnc=0 WHERE id=?', c2)
    ma, r = ds_nhom('moi_them', s1)
    ok('nhân viên chỉ thấy khách của mình', ma == 403 or c2 not in {c['id'] for c in r['ds']}, (ma, r))

    # ---------- Gợi ý trong hồ sơ ----------
    g = lambda s: ql.get('khach/xem', id=kh(s))[1]['goi_y']
    ok('hồ sơ: đúng nhóm, nói rõ vì sao', g('0912000008')['nhom'] == 'can_than' and 'Từng hoàn 1 đơn' in g('0912000008')['vi'] and g('0912000010')['nhom'] == 'dang', g('0912000008'))
    ok('hồ sơ: khách quen', any('đã mua 2 lần' in v for v in g('0912000005')['vi']), g('0912000005'))
    ok('hồ sơ: mời món chưa mua, không mời lại món đã mua', len(g('0912000004')['moi']) == 1 and not g('0912000001')['moi'], (g('0912000004'), g('0912000001')))
    truoc, c1 = g('0912000004'), kh('0912000004')
    ql.post('su_co/tao', customer_id=c1, product='Món thử', occurred=ng(0), severity='Vừa', description='lỗi')
    ok('đang có sự cố: nhắc xử lý sự cố trước, không mời mua', truoc['moi'] and g('0912000004')['nhom'] == 'su_co' and g('0912000004')['gap'] == 1 and not g('0912000004')['moi'], g('0912000004'))
    ql.post('su_co/xong', id=t.xem(c1)['su_co'][0]['id'], resolution='đã ổn')
    ok('xong sự cố thì gợi ý trở lại như cũ', g('0912000004')['nhom'] == truoc['nhom'] and g('0912000004')['moi'] == truoc['moi'], g('0912000004'))
    ok('khách chưa có đơn thì không gợi ý', ql.get('khach/xem', id=t.khach(phone='0912000099'))[1]['goi_y'] is None)
