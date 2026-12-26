"""Lên đơn theo combo của POS Cake, chọn hãng vận chuyển và bảng phí: tiền phải đúng ở cả hai bên."""
import json
import time

from .pos_gia_ghi import GiaGhi, cho, cho_phep, noi_day

DO, XANH, MU = (dict(ma=m, mau_sac=c, size=s) for m, c, s in (('AO', 'Đỏ', 'M'), ('AO', 'Xanh', 'M'), ('MU', '', '')))


def kiem(t):
    if not cho_phep(t):
        s = t.ql.get('don/len', chay=1)[1]
        t.ok('dự án không đẩy đơn thì form lên đơn như cũ', 'combo_pos' not in s and 'hang' not in s, list(s))
        return
    ok, q, gia, ql, s1, nay = t.ok, t.sql, GiaGhi(), t.ql, t.s1, int(time.time())
    for m, c, s in (('AO', 'Đỏ', 'M'), ('AO', 'Xanh', 'M'), ('MU', '', '')):
        gia.them_bt(m, c, s, ton=50, gia=250000 if m == 'AO' else 100000)
    v = lambda n, **k: {'count': n, **k}
    ao, mu, han = v(2, product_id='p-AO'), v(1, variation_id='v-MU'), {'start_time': nay - 86400, 'end_time': nay + 86400}
    cb = [dict(id=1, name='Hai áo', is_value_combo=True, value_combo=400000, variations=[ao], **han),
          dict(id=2, name='Áo đỏ và mũ', discount_amount=50000, variations=[v(1, variation_id='v-AO-Đỏ-M'), mu]),
          dict(id=3, name='Giảm phần trăm', is_use_percent=True, discount_by_percent=20, max_discount_by_percent=30000, variations=[mu], is_free_shipping=True),
          dict(id=4, name='Tặng mũ', is_value_combo=True, value_combo=450000, variations=[ao], bonus_products=[{'variation_id': 'v-MU', 'quantity': 1}]),
          dict(id=5, name='Hết hạn', is_value_combo=True, value_combo=1000, variations=[ao], end_time=nay - 86400),
          dict(id=6, name='Rỗng', is_value_combo=True, value_combo=1000), dict(id=7, name='Đắt hơn lẻ', is_value_combo=True, value_combo=900000, variations=[ao]),
          dict(id=8, name='Không giá', variations=[ao]), dict(id=9, name='Hàng lạ', is_value_combo=True, value_combo=1000, variations=[ao, v(1, variation_id='v-la')]),
          dict(id=10, name='Kho khác', is_value_combo=True, value_combo=1000, variations=[ao], warehouse_ids=['kho-b'])]
    gia.them['/combo_products'] = lambda _: {'success': True, 'data': cb}
    lay = noi_day(t, gia)

    # ---------- Combo cho sale chọn ----------
    len_ = lambda m=s1: m.get('don/len', chay=1)[1]
    cho(lambda: len_(ql).get('combo_pos') and len_(ql).get('hang'))
    d, e = len_(ql), len_()
    c = {x['id']: x for x in d['combo_pos']}
    ok('chỉ hiện combo đang chạy và đủ thông tin', sorted(c) == ['1', '2', '3', '4'], d['combo_pos'])
    ok('giá trọn gói, giảm tiền, giảm phần trăm có mức tối đa', [(c[k]['gia'], c[k]['le']) for k in '1234'] == [(400000, 500000), (300000, 350000), (80000, 100000), (450000, 500000)], c)
    ok('món theo sản phẩm để trống màu, theo loại thì ghi sẵn', c['1']['mon'][0] == {'ma': 'AO', 'mau_sac': '', 'size': '', 'sl': 2} and c['2']['mon'][0]['mau_sac'] == 'Đỏ', c)
    ok('quản lý biết combo nào chưa bán được, sale không phải xem', {b['ten'] for b in d['combo_bo']} == {'Rỗng', 'Đắt hơn lẻ', 'Không giá', 'Hàng lạ', 'Kho khác'} and 'combo_bo' not in e and len(e['combo_pos']) == 4, d['combo_bo'])

    # ---------- Bảng phí ----------
    ok('hãng đang nối tài khoản, chưa khai phí thì để trống', [(h['id'], h['goi']) for h in e['hang']] == [('3', []), ('15', [])], e['hang'])
    bang = {'3': [{'ten': 'Tiêu chuẩn', 'phi': 30000, 'mien_tu': 500000}, {'ten': 'Hỏa tốc', 'phi': 45000}]}
    ok('sale không sửa được bảng phí', s1.post('di-don/phi', bang=bang)[0] == 403 and s1.get('di-don/phi')[0] == 200)
    ok('bảng phí sai thì báo', all(ql.post('di-don/phi', bang=b)[0] == 400 for b in ([], {'1': []}, {'3': [{'ten': '', 'phi': 1}]}, {'3': [{'ten': 'A', 'phi': ''}]}, {'3': [{'ten': 'A', 'phi': -5}]}, {'3': [{'ten': 'A', 'phi': 1}, {'ten': 'a', 'phi': 2}]})))
    st, r = ql.post('di-don/phi', bang=bang)
    goi = [{'ten': 'Tiêu chuẩn', 'phi': 30000, 'mien_tu': 500000}, {'ten': 'Hỏa tốc', 'phi': 45000, 'mien_tu': 0}]
    ok('khai phí từng hãng, form lên đơn thấy ngay', st == 200 and [h['goi'] for h in len_()['hang']] == [goi, []], r)

    # ---------- Tính tiền, đẩy sang ----------
    q("INSERT OR REPLACE INTO settings(key,value) VALUES('giam_toi_da_sale','20000')")

    def tao(dong, combo, tong, ship=30000, **k):
        cid = t.khach()
        sdt = q('SELECT phone FROM customers WHERE id=?', cid)[0][0]
        return t.don(cid, **{'phone': sdt, 'dong': dong, 'combo': [{'id': i, 'so_luong': n} for i, n in combo], 'ship': ship, 'tong': tong, **k})
    crm = lambda o: dict(zip(('subtotal', 'discount', 'ship', 'total', 'uu_dai', 'ct', 'vc', 'duyet'), q('SELECT subtotal,discount,ship,total,uu_dai,uu_dai_ct,van_chuyen,duyet_boi FROM orders WHERE id=?', o)[0]))
    ben_pos = lambda o: gia.tim(q('SELECT ma_ngoai FROM orders WHERE id=?', o)[0][0])
    xong = lambda o: cho(lambda: q('SELECT tt FROM pos_day WHERE order_id=?', o)[0][0] == 'xong')
    tien = lambda p: (p['total_price'], gia.giam(p), p['shipping_fee'], p['cod'])

    # 2 bộ hai áo + 1 bộ áo đỏ và mũ + 1 mũ lẻ, giảm tay thêm 10.000
    st, r = tao([dict(XANH, so_luong=3), dict(DO, so_luong=2), dict(MU, so_luong=2)], [('1', 2), ('2', 1)], 1200000 - 10000 + 30000, discount=10000, hang='3', dich_vu='Tiêu chuẩn')
    ok('lên đơn nhiều combo kèm món lẻ', st == 200, r)
    o, h = r['id'], crm(r['id'])
    ok('tiền hàng sau combo, giảm tay ghi riêng', (h['subtotal'], h['discount'], h['total'], h['uu_dai']) == (1200000, 10000, 1220000, 250000) and [(u['id'], u['so_luong'], u['tien']) for u in json.loads(h['ct'])] == [('pos-1', 2, 200000), ('pos-2', 1, 50000)], h)
    ok('đơn mang hãng đã chọn', h['vc'] == 'Viettel Post' and s1.post('di-don/xem', ids=[o])[1]['duoc' if xong(o) else 'bo_qua'][0].get('van_chuyen') == 'Viettel Post', h)
    p = ben_pos(o)
    ok('sang POS đúng tổng, giảm của combo nằm trong giảm giá', tien(p) == (1450000, 260000, 30000, 1220000), tien(p))
    gia.doi(p, note='xem lại')
    lay()
    ok('đơn quay về giữ nguyên cách tách tiền', {k: crm(o)[k] for k in h} == h, crm(o))
    gia.doi(p, total_discount=20000, cod=1200000)
    lay()
    h = crm(o)
    ok('POS giảm thêm: combo không bị tính giảm hai lần', (h['subtotal'], h['discount'], h['total'], h['uu_dai']) == (1200000, 30000, 1200000, 250000) and h['ct'], h)
    gia.doi(p, total_discount=100000, cod=1380000, items=[{**i, 'discount_each_product': 0, 'total_discount': 0} for i in p['items']])
    lay()
    h = crm(o)
    ok('POS bỏ combo: ghi theo POS', (h['subtotal'] - h['discount'] + h['ship'], h['total'], h['uu_dai'], h['ct']) == (1380000, 1380000, 0, ''), h)

    # Giảm của combo không ăn vào mức sale tự giảm, giảm tay quá mức vẫn phải xin
    muc = int(q("SELECT value FROM settings WHERE key='giam_toi_da_sale'")[0][0])
    st, r = tao([dict(DO, so_luong=2)], [('1', 1)], None, discount=muc + 1)
    ok('giảm tay quá mức vẫn phải xin duyệt', st == 400, r)
    st, r = tao([dict(DO, so_luong=2)], [('1', 1)], 400000 - muc + 30000, discount=muc)
    ok('combo giảm sâu không cần xin duyệt', st == 200 and crm(r['id'])['duyet'] is None, r)

    st, r = tao([dict(MU, so_luong=1)], [('3', 1)], 80000)
    ok('combo miễn phí giao', st == 200 and crm(r['id'])['ship'] == 0 and xong(r['id']) and tien(ben_pos(r['id'])) == (100000, 20000, 0, 80000), r)
    st, r = tao([dict(DO, so_luong=1), dict(XANH, so_luong=1)], [('4', 1)], 480000)
    ok('quà có mặt ở POS dù lệnh tạo làm mất', any(i['variation_id'] == 'v-MU' and i['is_bonus_product'] for i in ben_pos(r['id'])['items']) if xong(r['id']) else False, r)
    ok('combo có quà: quà vào đơn giá 0', st == 200 and q('SELECT ma,so_luong,gia FROM don_dong WHERE order_id=? AND tang=1', r['id']) == [('MU', 1, 0)] and xong(r['id']) and ben_pos(r['id'])['cod'] == 480000, r)

    gia.combo = [('v-AO-Đỏ-M', 4, 72000)]
    st, r = tao([dict(DO, so_luong=4)], [], 1030001 - 1, discount=0)
    ok('POS tự áp combo riêng: CRM gỡ ra, tiền đúng như sale báo khách', st == 200 and xong(r['id']) and tien(ben_pos(r['id'])) == (1000000, 0, 30000, 1030000), (r, st == 200 and tien(ben_pos(r['id']))))
    st, r = tao([dict(DO, so_luong=4)], [], 1022999, discount=7001)
    ok('giảm lẻ tới từng đồng vẫn khớp', st == 200 and xong(r['id']) and tien(ben_pos(r['id'])) == (1000000, 7001, 30000, 1022999), (r, st == 200 and tien(ben_pos(r['id']))))
    lay()
    ok('dòng bị tách ở POS không làm CRM thêm dòng', st == 200 and q('SELECT ma,so_luong FROM don_dong WHERE order_id=?', r['id']) == [('AO', 4)] and crm(r['id'])['total'] == 1022999, r)
    gia.combo = []

    # ---------- Chặn ----------
    ok('thiếu món của combo', tao([dict(DO, so_luong=1)], [('1', 1)], None)[0] == 400 and tao([dict(XANH, so_luong=1), dict(MU, so_luong=1)], [('2', 1)], None)[0] == 400)
    ok('một món không tính cho hai combo', tao([dict(DO, so_luong=2)], [('1', 1), ('4', 1)], None)[0] == 400)
    ok('combo hết hạn, không giá, không có', all(tao([dict(DO, so_luong=2)], [(i, 1)], None)[0] == 409 for i in ('5', '8', 'xx')))
    ok('dữ liệu combo sai kiểu', all(t.don(t.khach(), dong=[dict(DO, so_luong=2)], combo=x)[0] == 400 for x in ('a', [1], [{'id': '1', 'so_luong': 0}], [{'id': '1', 'so_luong': 'x'}])))
    ok('tổng lệch thì báo để đọc lại với khách', tao([dict(DO, so_luong=2)], [('1', 1)], 530000)[0] == 409)
    ok('hãng không còn nối', tao([dict(DO, so_luong=2)], [], 530000, hang='1')[0] == 409)
    st, r = tao([dict(DO, so_luong=2)], [], 530000)
    ok('không chọn combo thì bán giá lẻ', st == 200 and crm(r['id'])['uu_dai'] == 0 and crm(r['id'])['vc'] == '', r)
    gia.sv.shutdown()
