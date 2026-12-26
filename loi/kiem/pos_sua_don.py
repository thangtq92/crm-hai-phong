"""Nút Sửa đơn: đổi món, giá, giảm giá, phí giao, cách thanh toán của đơn còn Chờ giao; đơn đã sang POS Cake thì bên đó phải nhận đúng món và tiền mới."""
import json

from .pos_gia_ghi import cho, cho_phep, noi_day
from .pos_giu_tien import G2


def _tai_cho(t):
    """Phần chạy ở mọi dự án, không cần nối nơi bán nào."""
    ok, q, ql, s1, s2 = t.ok, t.sql, t.ql, t.s1, t.s2
    muc = int(q("SELECT value FROM settings WHERE key='giam_toi_da_sale'")[0][0]) if q("SELECT 1 FROM settings WHERE key='giam_toi_da_sale'") else 0
    cid = t.khach()
    st, r = t.don(cid)
    ok('tạo đơn để sửa', st == 200, r)
    o = r['id']
    don = lambda: dict(zip(('subtotal', 'discount', 'ship', 'total', 'pay', 'so_luong', 'address'), q('SELECT subtotal,discount,ship,total,pay,so_luong,address FROM orders WHERE id=?', o)[0]))
    xem = lambda m=s1: m.get('don/sua_xem', id=o)[1]

    def sua(m=s1, x=None, **k):
        x = x or xem()
        d = x['don']
        return m.post('don/sua_hang', **{'id': o, 'dau': x['dau'], 'dong': x['dong'], 'discount': d['discount'], 'ship': x['phi'], 'giu_ud': True,
                                         **{c: d[c] for c in ('receiver', 'phone', 'address', 'eta', 'note', 'pay')}, **k})
    a, x = don(), xem()
    ok('mở đơn ra đủ món và dấu bản đang xem', x['vi'] == '' and sum(d['so_luong'] for d in x['dong']) == a['so_luong'] and len(x['dau']) == 16, x)
    ok('lưu mà không đổi gì thì không ghi gì', sua()[1].get('doi') is False and don() == a)
    ok('sale khác không mở, không sửa được', s2.get('don/sua_xem', id=o)[0] in (403, 404) and sua(s2, x)[0] in (403, 404) and don() == a)

    dong = [{**x['dong'][0], 'so_luong': x['dong'][0]['so_luong'] + 1}, *x['dong'][1:]]
    ud = s1.get('don/uu_dai', dong=json.dumps(dong), ship=30000, sua=o)[1]
    dung = sum(d['so_luong'] * d['gia'] for d in dong) - ud['tien'] + 30000 - ud['ship']
    st, r = sua(dong=dong, ship=30000, giu_ud=False, tong=dung)
    ok('thêm món: tổng đúng như màn sửa tính trước', st == 200 and r['tong'] == dung == don()['total'] and don()['so_luong'] == a['so_luong'] + 1, (r, dung, don()))
    ok('bản đã cũ thì không ghi đè', sua(x=x, ship=0)[0] == 409)
    ok('tổng lệch thì báo lại', sua(tong=1)[0] == 409)
    truoc = don()
    st, r = sua(ship=0, pay='Chuyển khoản', address='9 Phố Đổi')
    ok('đổi phí giao, cách thanh toán, địa chỉ cùng lúc', st == 200 and (don()['total'], don()['pay'], don()['address']) == (truoc['total'] - truoc['ship'], 'Chuyển khoản', '9 Phố Đổi'), (r, don()))
    ls = [v['content'] for v in t.xem(cid)['lich_su'] if 'Sửa đơn' in (v.get('content') or '')]
    ok('lịch sử khách ghi trước và sau', len(ls) == 2 and any('Phí giao' in v and '→' in v for v in ls), ls)

    ok('sai dữ liệu thì chặn', all(sua(**k)[0] == 400 for k in ({'dong': []}, {'ship': ''}, {'ship': -1}, {'discount': -1}, {'discount': 10**9}, {'pay': 'x'}, {'address': ''}, {'phone': '12'})))
    ok('sale giảm quá mức phải xin duyệt', sua(discount=muc + 1)[0] == 400)
    x = xem()
    re_ = [{**x['dong'][0], 'gia': x['dong'][0]['gia'] - 5000}, *x['dong'][1:]]
    ok('sale không tự hạ đơn giá', sua(dong=re_)[0] == 400)
    truoc = don()
    st, r = sua(ql, dong=re_)
    ok('quản lý hạ đơn giá được', st == 200 and don()['total'] == truoc['total'] - 5000 * re_[0]['so_luong'], (r, don()))
    st, r = sua(note='giữ giá')
    ok('sale sửa ghi chú: giá quản lý đã cho còn nguyên', st == 200 and don()['total'] == truoc['total'] - 5000 * re_[0]['so_luong'], r)
    x = xem()
    ok('sale không lấy giá hạ cho món thêm vào', sua(dong=[{**x['dong'][0], 'so_luong': x['dong'][0]['so_luong'] + 1}, *x['dong'][1:]], giu_ud=False)[0] == 400)
    st, r = sua(ql, discount=muc + 7000)
    ok('quản lý giảm quá mức được', st == 200 and don()['discount'] == muc + 7000, r)
    ok('sale sửa tiếp giữ được mức đã duyệt', sua(note='lần nữa')[0] == 200 and don()['discount'] == muc + 7000)

    # Giá danh mục đổi sau khi lên đơn: khách vẫn theo giá đã báo
    ma, gia = q('SELECT ma,gia FROM don_dong WHERE order_id=? AND tang=0 ORDER BY id DESC LIMIT 1', o)[0]
    q('UPDATE san_pham SET gia=gia+10000 WHERE ma=?', ma)
    truoc = don()
    ok('giá danh mục tăng: đơn đã báo giữ giá cũ', sua(note='giá cũ')[0] == 200 and don()['total'] == truoc['total'])
    q('UPDATE san_pham SET gia=gia-10000 WHERE ma=?', ma)

    q("INSERT INTO uu_dai(loai,ten,kieu,gia_tri,created) VALUES('km','Mới chạy','tien',20000,'2026-12-25')")
    truoc = don()
    ok('khuyến mại mới bật không tự chen vào đơn chỉ sửa ghi chú', sua(note='sau khuyến mại')[0] == 200 and don()['total'] == truoc['total'], (truoc, don()))
    q('DELETE FROM uu_dai')
    q("UPDATE orders SET paid_at='2026-12-25' WHERE id=?", o)
    ok('đã thu tiền: không đổi tổng, vẫn sửa được địa chỉ', sua(ship=15000)[0] == 400 and sua(address='10 Phố Thu')[0] == 200 and don()['address'] == '10 Phố Thu')
    q("UPDATE orders SET paid_at='' WHERE id=?", o)
    q("UPDATE orders SET status='Đang giao' WHERE id=?", o)
    st, r = s1.get('don/sua_xem', id=o)
    ok('đơn đã gửi: nói rõ vì sao, không cho lưu', (st == 400 or bool(r.get('vi'))) and sua(x=x)[0] in (400, 409), r)


def kiem(t):
    _tai_cho(t)
    if not cho_phep(t):
        return
    ok, q, ql, s1 = t.ok, t.sql, t.ql, t.s1
    DO, XANH, MU = (dict(ma=m, mau_sac=c, size=s) for m, c, s in (('AO', 'Đỏ', 'M'), ('AO', 'Xanh', 'M'), ('MU', '', '')))
    gia = G2()
    for m, c, s in (('AO', 'Đỏ', 'M'), ('AO', 'Xanh', 'M'), ('MU', '', '')):
        gia.them_bt(m, c, s, ton=100, gia=250000 if m == 'AO' else 100000)
    gia.them['/combo_products'] = lambda _: {'success': True, 'data': [dict(id=4, name='Tặng mũ', is_value_combo=True, value_combo=450000, variations=[{'count': 2, 'product_id': 'p-AO'}], bonus_products=[{'variation_id': 'v-MU', 'quantity': 1}])]}
    lay = noi_day(t, gia)
    cho(lambda: s1.get('don/len', chay=1)[1].get('combo_pos'))
    crm = lambda o, c='subtotal,discount,ship,total,pay': q(f'SELECT {c} FROM orders WHERE id=?', o)[0]
    dong_crm = lambda o: sorted(q('SELECT ma,mau_sac,so_luong,gia,tang FROM don_dong WHERE order_id=?', o))
    viec = lambda o: q('SELECT viec,tt,loi,tien FROM pos_day WHERE order_id=?', o)[0]
    xong = lambda o, tt='xong': cho(lambda: viec(o)[1] == tt, 12)
    tien = lambda p: (p['total_price'], gia.giam(p), p['shipping_fee'], p['cod'])
    mon = lambda p: sorted((i['variation_id'], i['quantity'], i['is_bonus_product']) for i in p['items'])

    def don(dong=None, **k):
        c = t.khach()
        st, r = t.don(c, **{'phone': q('SELECT phone FROM customers WHERE id=?', c)[0][0], 'dong': dong or [dict(DO, so_luong=2)], **k})
        ok('tạo đơn thử', st == 200, r)
        return r['id']

    def moi(*a, **k):
        o = don(*a, **k)
        xong(o)
        return o, gia.tim(crm(o, 'ma_ngoai')[0])

    def sua(o, m=s1, **k):
        x = m.get('don/sua_xem', id=o)[1]
        if x.get('vi') or 'don' not in x:
            return 400, x
        d = x['don']
        return m.post('don/sua_hang', **{'id': o, 'dau': x['dau'], 'dong': x['dong'], 'discount': d['discount'], 'ship': x['phi'], 'giu_ud': True,
                                         **{c: d[c] for c in ('receiver', 'phone', 'address', 'eta', 'note', 'pay')}, **k})

    # ---------- Đổi món, giá, phí: POS Cake nhận đúng ----------
    o, p = moi()
    st, r = sua(o, dong=[dict(DO, so_luong=1), dict(XANH, so_luong=1), dict(MU, so_luong=2)], ship=20000)
    ok('đổi màu, thêm món, đổi phí', st == 200 and crm(o) == (700000, 0, 20000, 720000, 'COD'), (r, crm(o)))
    ok('POS Cake đúng món, đúng thu hộ', xong(o) and mon(p) == [('v-AO-Xanh-M', 1, False), ('v-AO-Đỏ-M', 1, False), ('v-MU', 2, False)] and tien(p) == (700000, 0, 20000, 720000), (mon(p), tien(p), viec(o)))
    lay()
    ok('lượt kéo sau không đổi lại', crm(o) == (700000, 0, 20000, 720000, 'COD') and len(dong_crm(o)) == 3 and len(gia.cua(p['bill_phone_number'])) == 1, dong_crm(o))
    st, r = sua(o, ql, discount=33333)
    ok('giảm lẻ khớp tới từng đồng', st == 200 and xong(o) and tien(p) == (700000, 33333, 20000, 686667), (tien(p), viec(o)))
    x = s1.get('don/sua_xem', id=o)[1]
    st, r = sua(o, ql, dong=[{**d, 'gia': 240000} if d['ma'] == 'AO' else d for d in x['dong']], discount=13333)
    ok('hạ đơn giá mà tổng không đổi: POS Cake vẫn nhận giá mới', st == 200 and xong(o) and tien(p) == (680000, 13333, 20000, 686667), (r, tien(p), viec(o)))
    n = len(gia.lenh('sua'))
    o, p = moi([dict(DO, so_luong=1)])
    ok('đổi mẫu cùng giá, tổng giữ nguyên: POS Cake vẫn đổi mẫu', sua(o, dong=[dict(XANH, so_luong=1)])[0] == 200 and xong(o) and mon(p) == [('v-AO-Xanh-M', 1, False)] and len(gia.lenh('sua')) > n, (mon(p), viec(o)))

    # ---------- Combo, quà ----------
    o, p = moi(combo=[{'id': '4', 'so_luong': 1}])
    ok('đơn combo có quà', ('v-MU', 1, True) in mon(p) and p['cod'] == 480000, mon(p))
    ok('đổi phí giữ nguyên combo và quà', sua(o, ship=0)[0] == 200 and xong(o) and ('v-MU', 1, True) in mon(p) and p['cod'] == 450000 and crm(o, 'uu_dai')[0] == 50000, (tien(p), mon(p), viec(o)))
    st, r = sua(o, dong=[dict(DO, so_luong=1)], giu_ud=False, combo=[], ship=30000)
    ok('bỏ combo: hết quà, về giá lẻ', st == 200 and xong(o) and mon(p) == [('v-AO-Đỏ-M', 1, False)] and p['cod'] == 280000 and crm(o, 'uu_dai,uu_dai_ct') == (0, ''), (r, mon(p), tien(p), viec(o)))
    st, r = sua(o, dong=[dict(DO, so_luong=2)], giu_ud=False, combo=[{'id': '4', 'so_luong': 1}])
    ok('thêm lại combo', st == 200 and xong(o) and ('v-MU', 1, True) in mon(p) and p['cod'] == 480000, (r, mon(p), viec(o)))

    # ---------- Có người sửa ở POS Cake ----------
    o, p = moi()
    gia.doi(p, items=[{**p['items'][0], 'quantity': 3}], total_price=750000, cod=780000)
    sua(o, dong=[dict(DO, so_luong=1)])
    ok('POS Cake vừa đổi món: không đè, báo người so', xong(o, 'loi') and 'vừa được sửa ở POS Cake' in viec(o)[2] and p['items'][0]['quantity'] == 3, viec(o))
    lay()
    ok('lượt kéo không đè bản CRM đang chờ quyết', crm(o)[3] == 280000, crm(o))
    st, s = ql.post('dong-bo/so', ids=[o])
    st, r = ql.post('dong-bo/day', ids=[o], dau={str(o): s['ds'][0]['dau']})
    ok('chọn giữ bản CRM thì POS Cake theo cả món', cho(lambda: viec(o)[1] == 'xong', 12) and mon(p) == [('v-AO-Đỏ-M', 1, False)] and p['cod'] == 280000, (r, mon(p), viec(o)))
    o, p = moi()
    gia.doi(p, note='gọi trước khi giao')
    ok('POS Cake chỉ đổi ghi chú thì vẫn sửa món được', sua(o, dong=[dict(DO, so_luong=1)])[0] == 200 and xong(o) and p['cod'] == 280000, viec(o))
    o, p = moi()
    gia.doi(p, prepaid=200000, cod=330000)
    ok('khách đã cọc: thu hộ trừ cọc', sua(o, dong=[dict(DO, so_luong=1)])[0] == 200 and xong(o) and (p['prepaid'], p['cod']) == (200000, 80000), (p['prepaid'], tien(p), viec(o)))
    ok('tổng mới thấp hơn tiền cọc thì báo', sua(o, dong=[dict(MU, so_luong=1)], ship=0)[0] == 200 and xong(o, 'loi') and 'Khách đã trả' in viec(o)[2] and p['prepaid'] == 200000, viec(o))
    o, p = moi([dict(DO, so_luong=1)])
    gia.doi(p, status=2)
    st, r = sua(o, dong=[dict(XANH, so_luong=1)])
    ok('POS Cake đã gửi hàng: đổi mẫu cùng giá không im lặng bỏ qua', st == 400 or xong(o, 'loi') and 'không sửa được nữa' in viec(o)[2], (r, viec(o)))

    # ---------- Mạng hỏng, sửa dồn ----------
    gia.cham = 1.5
    o = don()
    cho(lambda: viec(o)[1] == 'dang', 5)
    st, r = sua(o, dong=[dict(XANH, so_luong=1)], ship=10000)
    gia.cham = 0
    ok('sửa đúng lúc đơn đang được tạo ở POS Cake', st == 200 and cho(lambda: viec(o)[1] in ('xong', 'loi'), 20), (r, viec(o)))
    p = gia.tim(crm(o, 'ma_ngoai')[0])
    ok('một đơn duy nhất, theo bản sửa sau', viec(o)[1] == 'xong' and p and mon(p) == [('v-AO-Xanh-M', 1, False)] and p['cod'] == 260000 and len(gia.cua(p['bill_phone_number'])) == 1, (viec(o), p and mon(p)))
    o, p = moi()
    gia.cham = 1
    sua(o, dong=[dict(DO, so_luong=3)])
    cho(lambda: viec(o)[1] == 'dang', 5)
    sua(o, dong=[dict(DO, so_luong=1)])
    gia.cham = 0
    ok('sửa hai lần liền: bản cuối thắng', cho(lambda: viec(o)[1] in ('xong', 'loi'), 20) and viec(o)[1] == 'xong' and p['cod'] == 280000, (viec(o), tien(p)))
    o, p = moi()
    gia.hong_sau = 0
    sua(o, dong=[dict(DO, so_luong=1)])
    cho(lambda: gia.hong_sau is None, 8)
    lay()
    ok('lệnh hỏng giữa chừng: CRM giữ bản mới', crm(o)[3] == 280000 and p['cod'] == 530000, (crm(o), tien(p)))
    s1.post('dong-bo/gui_lai', ids=[o])
    ok('gửi lại là đúng', xong(o) and p['cod'] == 280000, viec(o))

    # ---------- Đơn lên từ POS Cake ----------
    ok('chưa bật quyền gì thêm, không có lệnh tạo thừa', len({n['than'].get('custom_id') for n in gia.lenh('tao')}) == len(gia.lenh('tao')))
    gia.sv.shutdown()
