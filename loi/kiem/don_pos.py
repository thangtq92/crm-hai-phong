"""Thông tin POS Cake ở màn Đơn hàng: ghi chú do form ghi, lượt khách để lại số, giao vướng, người bán chưa nối, quyền xem."""
import json

from .pancake import Gia, don_gia, mon, noi, utc

LINK = 'https://ban.example.vn/choi-co-inox?utm_source=Facebook_TK1&fbclid=' + 'x' * 380


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    if not t.kb.get('ket_noi'):
        ok('dự án không nối POS Cake: không có bộ lọc và số riêng', ql.get('don', loc='de_so')[0] == 400 and 'de_so' not in ql.get('don')[1] and 'giao_vuong' not in ql.get('don')[1]['can_lam'])
    gia = Gia()
    form = f'address: 12 Ngõ Mẫu, Hà Nội,\ncheckbox_group_1: [Combo 2 chổi giá 99k + 30k ship],\nlink: {LINK}\nlink: javascript:alert(1)\nOrder ID: 441'
    ban = {'id': 'u-9', 'name': 'Người bán Chín'}
    trong = dict(items=[], total_price=0, total_discount=0, shipping_fee=0, cod=0)
    de = don_gia(gia, '0905000001', 6, note=form, account_name='Chổi cọ inox', p_utm_source='Facebook_TK1', p_utm_campaign='Camp A', assigning_seller=ban, **trong)
    cho = don_gia(gia, '0905000002', 0, note=f'link: {LINK}', account_name='Vòi sen', p_utm_source='Google', **trong)
    huy = don_gia(gia, '0905000003', 6, note='Khách dặn gọi trước: 5 giờ chiều')
    vuong = don_gia(gia, '0905000004', 2, partner={'extend_code': 'VD123', 'partner_name': 'VTP', 'count_of_delivery': 2, 'first_undeliverable_at': utc(-60)}, tags=[{'name': 'Giao không thành'}], partner_fee=22000,
                    note=f'Nhân viên ghi thêm\nlink: {LINK}')
    ve = don_gia(gia, '0905000005', 4)
    xong = don_gia(gia, '0905000001', 3)
    lay = noi(t, gia)
    crm = lambda o: t.sql("SELECT id FROM orders WHERE nguon='pancake' AND ma_ngoai=?", str(o['id']))[0][0]
    ds = lambda m=ql, **q: m.get('don', **q)[1]
    ma = lambda d: {o['id'] for o in d['ds']}
    d = ds()
    ok('lượt để lại số không lẫn vào đơn', d['tong'] == 4 and d['de_so'] == 2 and d['dem']['Hủy đơn'] == 1 and d['dem']['Chờ giao'] == 0 and not {crm(de), crm(cho)} & ma(d), (d['tong'], d['de_so'], d['dem']))
    e = ds(loc='de_so')
    ok('tab Để lại số: cả lượt đang chờ và lượt đã hủy', ma(e) == {crm(de), crm(cho)} and e['tong'] == 2 and e['tien'] == 0 and e['dem'] == d['dem'], e['dem'])
    ok('đổi sang trạng thái khác khi đang ở Để lại số: số và danh sách khớp nhau', all(ma(r) == {crm(m)} and r['tong'] == 1 for m, r in ((cho, ds(loc='de_so', status='Chờ giao')), (de, ds(loc='de_so', status='Hủy đơn')))) and ds(loc='de_so', status='Đang giao')['tong'] == 0)
    o = next(x for x in e['ds'] if x['id'] == crm(de))
    ok('ghi chú gốc còn đủ cho ô sửa đơn', o['note_goc'].startswith('address: 12 Ngõ Mẫu'))
    ok('form tách thành địa chỉ, món khách chọn, trang; bỏ link dài', o['note'] == '' and o['pos']['dat'] == {'dia_chi': '12 Ngõ Mẫu, Hà Nội', 'chon': 'Combo 2 chổi giá 99k + 30k ship', 'trang': 'https://ban.example.vn/choi-co-inox'}, o['note'][:80])
    ok('nguồn, kênh, chiến dịch, người bán chưa nối', (o['pos']['nguon'], o['pos']['kenh'], o['pos']['utm_camp'], o['pos']['nv'], o['pos']['de_so']) == ('Chổi cọ inox', 'Facebook', 'Camp A', 'Người bán Chín', 1), o['pos'])
    ok('tìm chữ, xem một khách thì vẫn thấy lượt để lại số', crm(de) in ma(ds(q='0905000001')) and ds(khach=o['customer_id'])['tong'] == 2 and 'de_so' not in ds(q='0905000001'))
    theo = {x['id']: x for x in d['ds']}
    ok('ghi chú người ghi giữ nguyên', theo[crm(huy)]['note'] == 'Khách dặn gọi trước: 5 giờ chiều' and theo[crm(vuong)]['note'] == 'Nhân viên ghi thêm')
    v = ds(loc='giao_vuong')
    ok('giao vướng: chưa giao được và đang quay về', ma(v) == {crm(vuong), crm(ve)} and d['can_lam']['giao_vuong'] == 2, d['can_lam'])
    ok('Giao vướng = Kiện vấn đề + Đang chuyển hoàn', ma(ds(status='van_de')) == {crm(vuong)} and ma(ds(status='ve')) == {crm(ve)} and (d['muc']['van_de'], d['muc']['ve']) == (1, 1) and sum(d['muc'].values()) == d['tong'], d['muc'])
    for tt, hang, lai, mong in ((2, 'on_the_way', 0, 'van_chuyen'), (2, 'out_for_delivery', 0, 'giao'), (2, '', 1, 'giao'), (4, 'out_for_delivery', 0, 've')):
        t.sql("UPDATE don_pos SET tt_goc=?, hang_tt=?, giao_lai=? WHERE order_id=?", tt, hang, lai, crm(vuong))
        ok(f'mục theo hãng báo: {tt} {hang} {lai}', ql.get('don/xem', id=crm(vuong))[1]['muc'] == (mong if (tt, lai) != (2, 0) else 'van_de'))
    t.sql("UPDATE don_pos SET tt_goc=2, hang_tt='out_for_delivery', giao_lai=0, loi_giao='' WHERE order_id=?", crm(ve))
    ok('bưu tá đang đi giao', ql.get('don/xem', id=crm(ve))[1]['muc'] == 'giao')
    t.sql("UPDATE don_pos SET hang_tt='on_the_way' WHERE order_id=?", crm(ve))
    ok('đang trên đường', ql.get('don/xem', id=crm(ve))[1]['muc'] == 'van_chuyen')
    t.sql("UPDATE don_pos SET tt_goc=15 WHERE order_id=?", crm(xong))
    ok('POS Cake báo hoàn một phần', ql.get('don/xem', id=crm(xong))[1]['muc'] == 'phan')
    t.sql("UPDATE don_pos SET tt_goc=3 WHERE order_id=?", crm(xong))
    t.sql("UPDATE don_pos SET tt_goc=4, hang_tt='' WHERE order_id=?", crm(ve))
    t.sql("UPDATE don_pos SET tt_goc=2, hang_tt='', giao_lai=0 WHERE order_id=?", crm(vuong))
    ok('đơn của POS Cake không ghi tay được', ql.post('don/buoc_giao', id=crm(ve), buoc='giao')[0] == 400)
    p = theo[crm(vuong)]['pos']
    ok('vận chuyển', (p['lan_giao'], bool(p['loi_giao']), p['the'], p['phi_vc'], p['tinh']) == (2, True, ['Giao không thành'], 22000, 'Huế'), p)
    x = ql.get('don/xem', id=crm(de))[1]
    ok('hộp xem đơn: lịch mua không đếm lượt để lại số', x['lich_mua'] == {'tong': 1, 'nhan': 1, 'hoan': 0, 'huy': 0} and x['note'] == '' and x['pos']['dat']['chon'], x.get('lich_mua'))
    h = ql.get('khach/xem', id=o['customer_id'])[1]['don']
    ok('hồ sơ khách cũng không còn link dài', len(h) == 2 and not any('http' in y['note'] for y in h) and all('pos' in y for y in h))
    t.sql('UPDATE customers SET owner_id=?, trong_kho=0 WHERE id=?', t.id1, theo[crm(vuong)]['customer_id'])
    s = ds(s1)
    ok('sale chỉ thấy đơn của mình, không thấy phí vận chuyển', ma(s) == {crm(vuong)} and 'phi_vc' not in s['ds'][0]['pos'] and s['de_so'] == 0 and s['can_lam']['giao_vuong'] == 1, s['can_lam'])
    ok('chọn mọi đơn đang lọc theo đúng tab', ma(ds(loc='de_so', chi_id=1)) == {crm(de), crm(cho)} and len(ds(chi_id=1)['ds']) == 4)
    de.update(items=[mon('goi', 1)], total_price=100000, cod=100000, status=0, updated_at=utc())
    lay()
    ok('khách để lại số mà chốt được thì về lại danh sách đơn', ds()['de_so'] == 1 and crm(de) in ma(ds()))
    don_gia(gia, '0905000006', 0, total_price=10**30, cod=10**30)
    lanh = don_gia(gia, '0905000007', 0)
    lay()
    ok('một đơn lạ không làm dừng cả lượt', t.sql("SELECT COUNT(*) FROM orders WHERE nguon='pancake' AND ma_ngoai=?", str(lanh['id']))[0][0] == 1
       and t.sql("SELECT loi FROM nguon_chay ORDER BY id DESC LIMIT 1")[0][0] == '')
    gia.sv.shutdown()
