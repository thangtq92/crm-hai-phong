"""Dashboard và Báo cáo Tổng quan: số từng ngày, kỳ trước, tiền chưa thu, khách của người đã khóa, quyền."""
import datetime as dt
import os


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    a, b, c, d = t.khach(source='TikTok'), t.khach(source='Zalo'), t.khach(), t.khach(s2)
    # a: hai đơn (đơn hai là mua lại), đơn đầu đã giao và đã thu; b: đã giao chưa thu; c: hủy; d (sale2): chờ giao, chuyển về tuần trước
    o1 = t.don(a)[1]['id']
    t.giao(o1)
    ok('thu tiền', s1.post('don/thu_tien', id=o1, da_thu=True)[0] == 200)
    o2 = t.don(a, goi=2, xa=0, xit=0)[1]['id']
    o3 = t.don(b)[1]['id']
    t.giao(o3)
    t.giao(t.don(c)[1]['id'], st='Hủy đơn', reason='đổi ý')
    o4 = t.don(d, s2)[1]['id']
    t.sql('UPDATE orders SET created=? WHERE id=?', ng(-7) + 'T23:59:59', o4)
    t.sql('UPDATE customers SET created=? WHERE id=?', ng(-7) + 'T00:00:00', d)
    tien = {r[0]: r[1] for r in t.sql('SELECT id,total FROM orders')}

    q = dict(tu=ng(-6), den=ng(0))
    m = ql.get('bao_cao', **q)[1]
    ok('khách có hai đơn lên cùng ngày: chưa có tiền mua lại', (sum(m['tia']['mua_lai']), m['tong']['doanh_thu_mua_lai']) == (0, 0), m['tia'])
    t.sql('UPDATE orders SET created=? WHERE id=?', ng(-1) + 'T09:00:00', o1)  # từ đây hai đơn cách nhau một ngày
    x = ql.get('bao_cao', **q, so_sanh=1)[1]
    tg, tia = x['tong'], x['tia']
    ok('ba phần tiền', (tg['doanh_thu'], tg['da_nhan_tien'], tg['giao_chua_thu']) == (tien[o1] + tien[o2] + tien[o3], tien[o1], tien[o3]), tg)
    ok('số chai bỏ đơn hủy và đơn kỳ khác', {r['ma']: r['so'] for r in x['san_pham']} == dict(goi=4, xa=2, xit=2), x['san_pham'])
    ok('từng ngày cộng lại bằng tổng', (sum(tia['da_thu']), sum(tia['mua_lai']), sum(tia['chot']), sum(tia['hoan']), sum(tia['so_don']))
       == (tg['da_nhan_tien'], tien[o2], 2, 1, 3) and all(len(v) == len(x['theo_ngay']) == 7 for v in tia.values()), tia)
    if dt.date.today().day != 7:  # ngày 7 thì "từ ngày 1" so với tháng trước
        tr = x['truoc']
        ok('kỳ trước lấy đủ cả ngày đầu và giây cuối', (tr['tu'], tr['den'], tr['tong']['doanh_thu'], tr['tong']['data_moi']) == (ng(-13), ng(-7), tien[o4], 1), tr)
        ok('sale: kỳ trước cũng chỉ là số của mình', s1.get('bao_cao', **q, so_sanh=1)[1]['truoc']['tong']['doanh_thu'] == 0
           and s2.get('bao_cao', **q, so_sanh=1)[1]['truoc']['tong']['doanh_thu'] == tien[o4])
    ok('không xin so sánh thì không kèm', 'truoc' not in ql.get('bao_cao', **q)[1])

    h = ql.get('dashboard', **q)[1]
    ok('dashboard cùng số với báo cáo', h['nay']['tong'] == tg and h['truoc'] == x['truoc'] and h['nay']['tia'] == tia)
    ok('chưa thu', (h['can']['chua_thu'], h['can']['tien_chua_thu']) == (1, tien[o3]), h['can'])
    t.sql('UPDATE orders SET eta=? WHERE id IN(?,?)', ng(-1), o2, o4)
    t.sql('UPDATE users SET active=0 WHERE id=?', t.id2)
    can = ql.get('dashboard', **q)[1]['can']
    ok('đơn trễ, khách của người đã khóa', can['don_tre'] == 2 and can['khoa'] == [dict(id=t.id2, name='sale2', so=1)], can)
    t.sql('UPDATE customers SET owner_id=?,trong_kho=1 WHERE id=?', t.id2, t.khach(ql))
    so = ql.get('dashboard', **q)[1]['can']['khoa'][0]['so']
    ok('khách của người đã khóa: số trên thẻ bằng danh sách mở ra, không đếm khách cũ còn trong kho', so == ql.get('khach', owner=t.id2)[1]['tong'] == 1, so)

    ql.post('nhan_vien/luu', name='GD', username='giamdoc', role='giam_doc', active=True, password=t.mk)
    gd = type(ql)(t.port)
    gd.post('login', username='giamdoc', password=t.mk)
    ok('giám đốc xem được cả đội', gd.get('dashboard', **q)[1]['nay']['tong'] == tg)

    # Không có xem_het: chỉ số của mình, kể cả khi cố xin số người khác hay của chưa giao
    t.sql('UPDATE users SET active=1 WHERE id=?', t.id2)
    r = s1.get('dashboard', **q)[1]
    ok('sale: cùng số với báo cáo của mình', r['rieng'] and r['nay']['tong'] == s1.get('bao_cao', **q)[1]['tong'], r['nay']['tong'])
    for o in (t.id2, 0, ''):
        ok(f'sale xin owner={o!r} vẫn là số mình', s1.get('dashboard', **q, owner=o)[1] == r)
    ok('sale không nhận tên, số của người khác', {n['id'] for n in r['nay']['theo_sale']} <= {t.id1} and r['can']['khoa'] == [] and r['can']['chua_giao'] == 0 and 'sale2' not in str(r))
    ok('việc tồn chỉ tính đơn của mình', (r['can']['don_tre'], r['can']['chua_thu']) == (1, 1), r['can'])
    for k in (b, c):
        ok('báo sự cố', s1.post('su_co/tao', customer_id=k, product='Xịt', occurred=ng(0), severity='Nhẹ', description='ngứa')[0] == 200)
    t.sql("UPDATE customers SET dnc=1, status='Từ chối liên hệ' WHERE id=?", b)
    can, x = s1.get('dashboard', **q)[1]['can'], s1.get('khach', loc='su_co')[1]
    ok('sale: thẻ khách có sự cố bằng danh sách mở ra, đủ cả khách đã từ chối liên hệ', can['su_co'] == x['tong'] == 2 and {k['id'] for k in x['ds']} == {b, c}, (can, x['tong']))
    ok('sale khác không thấy khách có sự cố của người này', s2.get('khach', loc='su_co')[1]['tong'] == s2.get('dashboard', **q)[1]['can']['su_co'] == 0)
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'dashboard.js'), encoding='utf-8') as f:
        js = f.read()
    ok('thẻ của sale: mở đúng lối lọc sự cố, ghi rõ đơn chưa thu là đơn mình bán', "man('khach', '?loc=su_co')" in js and "rieng ? 'đơn bạn bán chưa thu tiền'" in js)
    t.sql('UPDATE orders SET created=? WHERE id=?', ng(0) + 'T00:00:01', o1)
    m = s1.get('dashboard', tu=ng(0), den=ng(0))[1]['mot']
    m7 = ql.get('dashboard', tu=ng(-7), den=ng(-7))[1]
    ok('một ngày: theo giờ và 7 ngày nền cũng của mình', sum(m['gio']['nay']) == tien[o1] + tien[o2] + tien[o3] and sum(s1.get('dashboard', tu=ng(-7), den=ng(-7))[1]['mot']['gio']['nay']) == 0
       and sum(m7['mot']['gio']['nay']) == tien[o4])

    def vai(ten, *quyen_):
        ma = ql.post('vai_tro/luu', ten=ten, quyen=['dashboard', *quyen_])[1]['id']
        t.sql('UPDATE users SET role=? WHERE id=?', ma, t.id1)
        return s1.get('dashboard', tu=ng(0), den=ng(0))[1]
    r = vai('Chỉ khách', 'khach')
    ok('chỉ có màn Khách: không lộ tiền', r['phan'] == ['khach'] and r['nay']['tong']['data_moi'] == 3 and str(tien[o1]) not in str(r) and r['nay']['tong']['doanh_thu'] == 0 and r['nay']['tong']['chot'] == 0 and not any(r['can'].values()), r)
    r = vai('Chỉ đơn', 'don')
    ok('chỉ có màn Đơn: có tiền, không có số khách', r['phan'] == ['don'] and r['nay']['tong']['doanh_thu'] > 0 and r['nay']['tong']['data_moi'] == 0 and r['nay']['pheu'][0]['so'] == 0, r)
    ok('không có phần nào thì không trả số', vai('Không gì', 'cham-diem') == {'phan': [], 'rieng': True})
