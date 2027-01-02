"""Cần thu ở dự án để riêng đơn chờ xác nhận: đơn chuyển khoản còn chờ nằm ở dòng riêng, mọi màn cùng một số, hai dòng cộng lại bằng Cần thu cũ."""
from .cho_rieng import N, mo
from .pancake import Gia, don_gia
from .pos_ban import ng
from .toan_canh import goi

KY = dict(tu=ng(-6), den=ng(0))
# Điều kiện Cần thu trước khi tách, viết tay ở đây để so: có đổi chỗ nào trong mã thì phép cộng vẫn phải ra đúng số này
CU = """SELECT COUNT(*), COALESCE(SUM(total),0) FROM orders WHERE paid_at='' AND cu=0 AND status NOT IN('Hủy đơn','Hoàn hàng') AND (pay='Chuyển khoản' OR status='Giao thành công')
    AND NOT (nguon='pancake' AND status='Chờ giao' AND hang='' AND total=0)"""


def _cac_man(t):
    """{màn: ((số đơn, tiền) cần thu, (số đơn, tiền) chờ xác nhận chuyển khoản)}; thiếu dòng nào thì None."""
    ql, doi = t.ql, lambda d, a, b: None if d.get(a) is None else (d[a], d[b])  # noqa: E731
    cap = lambda d, tien='tien_': (doi(d, 'chua_thu', tien + 'chua_thu'), doi(d, 'cho_ck', tien + 'cho_ck'))  # noqa: E731
    don = ql.get('don')[1]
    no = ql.get('bao_cao/doanh_so', **KY)[1]['no']
    ton = goi(t, ['/noi-bo/toan-canh', dict(KY, ttu=ng(-13), tden=ng(-7))])[0]['ton']
    hai = lambda d: d and (d['so'], d['tien'])  # noqa: E731
    return {'Đơn hàng, việc cần làm': cap(don['can_lam']), 'Đơn hàng, danh sách đang xem': cap(don), 'Dashboard': cap(ql.get('dashboard', **KY)[1]['can']),
            'Báo cáo Doanh số': (hai(no), hai(no.get('cho_ck'))), 'Trung tâm': (hai(ton['chua_thu']), hai(ton.get('cho_ck')))}


def kiem(t):
    _khong_rieng(t)
    ok, ql, gia = t.ok, t.ql, Gia()
    lay = mo(t, gia)
    for sdt, buoc in (('0916000001', 1), ('0916000002', 17), ('0916000003', 0), ('0916000004', 17), ('0916000005', 3)):
        don_gia(gia, sdt, buoc, tao=-1 * N)
    lay(doi_chieu=True)
    # cu=0: đơn lên sau lúc nối. Ví dụ trong phiếu: một đơn thường còn thu 500.000đ, một đơn chờ xác nhận 300.000đ. Thêm đơn chờ nhưng trả khi nhận, và đơn đã thu: không vào dòng nào
    for sdt, pay, tien, thu in (('0916000001', 'Chuyển khoản', 500000, ''), ('0916000002', 'Chuyển khoản', 300000, ''), ('0916000003', 'COD', 700000, ''), ('0916000004', 'Chuyển khoản', 900000, ng(0)), ('0916000005', 'COD', 800000, ng(0))):
        t.sql('UPDATE orders SET pay=?, total=?, paid_at=?, cu=0 WHERE phone=?', pay, tien, thu, sdt)
    cu = t.sql(CU)[0]
    ok('số Cần thu trước khi tách', cu == (2, 800000), cu)
    for ten, (thu, cho) in _cac_man(t).items():
        ok(f'{ten}: Cần thu 500.000đ, Chờ xác nhận chuyển khoản 300.000đ', (thu, cho) == ((1, 500000), (1, 300000)), (thu, cho))
        ok(f'{ten}: hai dòng cộng lại bằng Cần thu cũ', thu and cho and (thu[0] + cho[0], thu[1] + cho[1]) == cu, (thu, cho, cu))
    ma = lambda loc, m=ql: {d['id'] for d in m.get('don', loc=loc)[1].get('ds', [])}  # noqa: E731
    dung = lambda sdt: {r[0] for r in t.sql('SELECT id FROM orders WHERE phone=?', sdt)}  # noqa: E731
    ok('bấm vào ra đúng danh sách', (ma('chua_thu'), ma('cho_ck')) == (dung('0916000001'), dung('0916000002')), (ma('chua_thu'), ma('cho_ck')))
    d = ql.get('don', loc='cho_ck')[1]
    ok('số trên nút bằng số dòng mở ra', d['tong'] == d['can_lam']['cho_ck'] == 1, (d['tong'], d['can_lam']))
    ok('doanh số giữ nguyên cách tính: không cộng đơn chờ', ql.get('don')[1]['tinh']['doanh_thu'] == 500000 + 800000, ql.get('don')[1]['tinh'])
    # Khách đổi người phụ trách: số của nhân viên vẫn theo người bán, cả dòng chờ xác nhận (YC-210), và màn nói rõ phần không mở được
    t.sql('UPDATE orders SET user_id=? WHERE phone=?', t.id1, '0916000002')
    t.sql('UPDATE customers SET owner_id=? WHERE id=(SELECT customer_id FROM orders WHERE phone=?)', t.id2, '0916000002')
    a, b, v = (m.get('don', loc='cho_ck')[1] for m in (t.s1, t.s2, ql))
    so = lambda d: (d['can_lam']['cho_ck'], d['can_lam']['tien_cho_ck'])  # noqa: E731
    bang = t.s1.get('dashboard', **KY)[1]['can']
    ok('nhân viên: dòng chờ xác nhận theo người bán, nút, Dashboard cùng số', so(a) == (1, 300000) == (bang['cho_ck'], bang['tien_cho_ck']) and so(b) == (0, 0) and so(v) == (1, 300000), (a['can_lam'], b['can_lam'], bang))
    ok('danh sách chỉ mở khách mình phụ trách, kèm câu nói rõ phần chênh', (a['tong'], b['tong']) == (0, 1) and [a['chua_thu_ban'][c] for c in ('so', 'khac', 'nguoi_khac')] == [1, 1, 0] and b['chua_thu_ban']['nguoi_khac'] == 1, (a.get('chua_thu_ban'), b.get('chua_thu_ban')))
    t.sql('UPDATE orders SET user_id=NULL WHERE phone=?', '0916000002')
    t.sql('UPDATE customers SET owner_id=NULL WHERE id=(SELECT customer_id FROM orders WHERE phone=?)', '0916000002')
    t.sql('UPDATE don_pos SET tt_goc=1 WHERE order_id IN(SELECT id FROM orders WHERE phone=?)', '0916000002')
    s = _cac_man(t)
    ok('xác nhận xong thì đơn sang Cần thu ở mọi màn', all(v == ((2, 800000), (0, 0)) for v in s.values()), s)
    ok('sale chỉ thấy đơn khách của mình', t.s2.get('don', loc='cho_ck')[1]['tong'] == 0 and t.la.get('don', loc='cho_ck')[0] == 401)


def _khong_rieng(t):
    """Dự án không để riêng đơn chờ: Cần thu như cũ, không có dòng mới. Dự án có để riêng mà không có đơn chờ: dòng mới là 0, Cần thu cũng như cũ."""
    rieng = bool(t.kb.get('ket_noi', {}).get('pancake', {}).get('cho_rieng'))
    o = t.don(t.khach(), pay='Chuyển khoản')
    t.ok('tạo đơn chuyển khoản', o[0] == 200, o)
    d, cu = t.ql.get('don')[1], t.sql(CU)[0]
    can = t.ql.get('dashboard', **KY)[1]['can']
    t.ok('không để riêng thì giữ nguyên', (d['can_lam']['chua_thu'], d['can_lam']['tien_chua_thu']) == cu == (can['chua_thu'], can['tien_chua_thu']) and cu[0] == 1 and [x.get('cho_ck') for x in (d['can_lam'], can)] == [0 if rieng else None] * 2, (cu, d['can_lam'], can))
    t.sql("DELETE FROM don_dong")
    t.sql("DELETE FROM orders")
