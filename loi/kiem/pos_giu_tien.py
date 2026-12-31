"""Giữ đúng tiền và món khi một lệnh sang POS Cake hỏng giữa chừng, khách đã cọc, hoặc nhân viên sửa cùng lúc ở POS Cake."""
from .pos_gia_ghi import GiaGhi, cho, noi_day

DO = dict(ma='AO', mau_sac='Đỏ', size='M')


class G2(GiaGhi):
    hong_sau = None  # số lệnh sửa cho qua rồi hỏng đúng một lệnh

    def _chan(self, loai, q, than):
        if loai == 'sua' and self.hong_sau is not None:
            if self.hong_sau == 0:
                self.hong_sau = None
                return 500, {'success': False, 'message': 'x'}
            self.hong_sau -= 1
        return super()._chan(loai, q, than)


def kiem(t):
    ok, q, ql, s1 = t.ok, t.sql, t.ql, t.s1
    if not t.kb.get('ket_noi', {}).get('pancake', {}).get('day'):
        return
    gia = G2()
    gia.them_bt('AO', 'Đỏ', 'M', ton=100)
    gia.them_bt('MU', '', '', ton=100, gia=100000)
    gia.them['/combo_products'] = lambda _: {'success': True, 'data': [dict(id=4, name='Tặng mũ', is_value_combo=True, value_combo=450000, variations=[{'count': 2, 'product_id': 'p-AO'}], bonus_products=[{'variation_id': 'v-MU', 'quantity': 1}])]}
    lay = noi_day(t, gia)
    crm = lambda o, c='subtotal,discount,ship,total,pay,paid_at,status,ma_vd': q(f'SELECT {c} FROM orders WHERE id=?', o)[0]
    viec = lambda o: q('SELECT viec,tt,loi,tien,hen FROM pos_day WHERE order_id=?', o)[0]
    xong = lambda o, tt='xong', g=12: cho(lambda: viec(o)[1] == tt, g)
    P = lambda p: {k: p.get(k) for k in ('total_discount', 'shipping_fee', 'cod', 'transfer_money', 'prepaid', 'status')}

    def don(**k):
        c = t.khach()
        sdt = q('SELECT phone FROM customers WHERE id=?', c)[0][0]
        return t.don(c, **{'phone': sdt, 'dong': [dict(DO, so_luong=2)], **k})[1]['id']

    def moi(**k):
        o = don(**k)
        xong(o)
        return o, gia.tim(crm(o, 'ma_ngoai')[0])

    di = lambda o: q('SELECT tt,loi,ma_vd FROM pos_di WHERE order_id=?', o)[0]
    dung = lambda o: cho(lambda: viec(o)[1] == 'cho' and viec(o)[4] > 0, 10)
    dong_crm = lambda o: q('SELECT ma,so_luong,tang FROM don_dong WHERE order_id=? ORDER BY id', o)
    tong = lambda o: crm(o, 'total,discount')

    # Khách đã cọc ở POS Cake
    o, p = moi()
    gia.doi(p, prepaid=200000, cod=330000)
    s1.post('don/sua', id=o, note='giao chiều')
    xong(o)
    ok('sửa đơn không xóa tiền cọc ở POS Cake', (p['prepaid'], p['cod']) == (200000, 330000) and viec(o)[1] == 'xong', P(p))
    lay()
    ql.post('di-don/gui', ids=[o], hang='15', tk='11')
    cho(lambda: di(o)[0] in ('xong', 'loi'), 15)
    ok('gửi hãng không xóa tiền cọc', di(o)[0] == 'xong' and (p['prepaid'], p['cod']) == (200000, 330000), (P(p), di(o)))
    o, p = moi(pay='Chuyển khoản')
    gia.doi(p, prepaid=100000, cod=430000)
    s1.post('don/thu_tien', id=o)
    xong(o)
    ok('đã cọc rồi bấm Đã thu tiền: chỉ ghi thêm phần còn thiếu', cho(lambda: (p['prepaid'], p['cod']) == (530000, 0), 5) and tong(o) == (530000, 0), P(p))

    # Lệnh sửa ngay sau lệnh tạo bị hỏng
    gia.hong_sau = 0
    o = don(dong=[dict(DO, so_luong=2)], combo=[{'id': '4', 'so_luong': 1}])
    dung(o)
    p = gia.tim(crm(o, 'ma_ngoai')[0])
    s1.post('don/sua', id=o, note='gọi trước')
    xong(o)
    ok('đơn combo tạo dở rồi sửa ghi chú: vẫn đủ quà, đúng tiền', dong_crm(o) == [('AO', 2, 0), ('MU', 1, 1)] and len(p['items']) == 2 and p['cod'] == 480000 == tong(o)[0], (P(p), dong_crm(o)))
    gia.combo, gia.hong_sau = [('v-AO-Đỏ-M', 2, 72000)], 0
    o = don()
    dung(o)
    p = gia.tim(crm(o, 'ma_ngoai')[0])
    s1.post('don/sua', id=o, note='gọi trước')
    xong(o)
    gia.combo = []
    ok('POS Cake tự áp combo rồi lệnh gỡ hỏng: lần sau vẫn gỡ, tổng giữ nguyên', p['cod'] == 530000 == tong(o)[0], (P(p), tong(o)))
    gia.hong_sau = 0
    o = don(dong=[dict(DO, so_luong=2)], combo=[{'id': '4', 'so_luong': 1}])
    dung(o)
    p = gia.tim(crm(o, 'ma_ngoai')[0])
    gia.doi(p, items=[{**i, 'discount_each_product': 50000, 'total_discount': 100000} for i in p['items']], cod=p['total_price'] - 100000 + 30000)
    s1.post('dong-bo/gui_lai', ids=[o])
    ok('nhân viên vừa sửa ở POS Cake khi đơn còn dở: không đè, báo người so', xong(o, 'loi') and 'vừa được sửa ở POS Cake' in viec(o)[2] and p['items'][0]['discount_each_product'] == 50000, viec(o))

    # Giảm giá cả đơn bị POS Cake làm mất, lệnh trả lại cũng hỏng
    gia.giam_web_mat = True
    o, p = moi()
    gia.doi(p, total_discount=50000, cod=480000)
    lay()
    gia.hong_sau = 1
    s1.post('don/sua', id=o, note='giữ giảm')
    dung(o)
    lay()
    ok('vòng kéo không chép tổng sai về CRM', tong(o) == (480000, 50000), tong(o))
    s1.post('dong-bo/gui_lai', ids=[o])
    ok('gửi lại: không nhận tổng sai làm đúng, báo người so', xong(o, 'loi') and '480.000' in viec(o)[2] and tong(o) == (480000, 50000), (viec(o), tong(o)))
    o, p = moi()
    gia.doi(p, total_discount=50000, cod=480000)
    lay()
    gia.hong_sau = 1
    ql.post('di-don/gui', ids=[o], hang='15', tk='11')
    cho(lambda: di(o)[1] != '', 10)
    lay()
    ok('cùng ca lúc gửi hãng: dừng, không tạo vận đơn sai tiền thu hộ', cho(lambda: di(o)[0] == 'loi', 60) and gia.so_van_don(p['id']) == 0 and tong(o) == (480000, 50000), (di(o), tong(o)))
    gia.giam_web_mat = False

    # Có người thêm món ở POS Cake đúng lúc CRM đang gửi một lệnh không đụng tới món: không kéo tổng về số cũ
    VUA = 'Đơn vừa được sửa ở POS Cake'
    them = lambda p: gia.them_mon(p, 'v-MU', gia=200000)
    for giam in (0, 50000):
        o, p = moi()
        gia.doi(p, total_discount=giam, cod=530000 - giam)
        lay()
        gia.sau_sua, n = them, len(gia.lenh('sua'))
        s1.post('don/sua', id=o, note='giao chiều')
        xong(o, 'loi')
        ok(f'sửa ghi chú ở CRM, món vừa thêm ở POS Cake (giảm {giam}): giữ món, giữ tiền, báo người so', viec(o)[1] == 'loi' and VUA in viec(o)[2] and p['cod'] == 730000 - giam and len(p['items']) == 2 and len(gia.lenh('sua')) == n + 1, (viec(o), P(p), len(gia.lenh('sua')) - n))
        lay()
        ok('chưa chọn thì CRM giữ nguyên cả món lẫn tiền', tong(o)[0] == 530000 - giam and len(dong_crm(o)) == 1, (tong(o), dong_crm(o)))
        st, d = ql.post('dong-bo/lay', ids=[o])
        ok('chọn bản POS Cake: đủ món, đúng tiền', st == 200 and d['xong'] == [o] and tong(o)[0] == p['cod'] == 730000 - giam and viec(o)[1] == 'xong', (st, d, tong(o), viec(o)))
        o, p = moi()
        gia.doi(p, total_discount=giam, cod=530000 - giam)
        lay()
        gia.sau_sua, n = them, len(gia.lenh('sua'))
        ql.post('di-don/gui', ids=[o], hang='15', tk='11')
        cho(lambda: di(o)[0] in ('loi', 'xong'), 15)
        ok(f'đi đơn, món vừa thêm ở POS Cake (giảm {giam}): không sửa tiền, chưa tạo vận đơn, báo người so', di(o)[0] == 'loi' and VUA in di(o)[1] and p['cod'] == 730000 - giam and len(gia.lenh('sua')) == n + 1 and gia.so_van_don(p['id']) == 0, (di(o), P(p), len(gia.lenh('sua')) - n))
        lay()
        st, d = ql.post('dong-bo/lay', ids=[o])
        ql.post('di-don/gui', ids=[o], hang='15', tk='11')
        ok('chọn bản POS Cake rồi đi đơn lại: gửi đúng tiền mới', st == 200 and cho(lambda: di(o)[0] == 'xong', 15) and tong(o)[0] == p['cod'] == 730000 - giam and gia.so_van_don(p['id']) == 1, (st, d, di(o), tong(o), P(p)))

    for giam in (0, 50000):
        o, p = moi()
        gia.doi(p, total_discount=giam, cod=530000 - giam)
        lay()
        x = s1.get('don/sua_xem', id=o)[1]
        gia.sau_sua, d = them, x['don']
        st, r = s1.post('don/sua_hang', id=o, dau=x['dau'], dong=[{**x['dong'][0], 'so_luong': 3}], discount=d['discount'], ship=x['phi'], giu_ud=True, **{c: d[c] for c in ('receiver', 'phone', 'address', 'eta', 'note', 'pay')})
        xong(o, 'loi')
        sl = lambda: [(i['variation_id'], i['quantity']) for i in p['items']]
        ok(f'chủ ý đổi món ở CRM đúng lúc POS Cake thêm món khác (giảm {giam}): không xóa món đó, báo người so', st == 200 and viec(o)[1] == 'loi' and VUA in viec(o)[2] and sl() == [('v-AO-Đỏ-M', 3), ('v-MU', 1)], (r, viec(o), sl()))
        s1.post('dong-bo/gui_lai', ids=[o])
        ok('bấm Gửi lại mà chưa so: vẫn không xóa món', xong(o, 'loi') and not cho(lambda: len(sl()) == 1, 1.5), (viec(o), sl()))

    # Hủy, mã vận đơn, trả hàng
    o, p = moi()
    s1.post('don/trang_thai', id=o, status='Hủy đơn', reason='khách đổi ý')
    cho(lambda: p['status'] == 6)
    xong(o)
    gia.doi(p, status=0)
    lay()
    ok('hủy rồi mở lại ở POS Cake: phí giao còn nguyên', p['shipping_fee'] == 30000 and tong(o)[0] == 530000, P(p))
    o, p = moi()
    gia.hang_tu_choi = 'Ward invalid'
    ql.post('di-don/gui', ids=[o], hang='3', tk='31')
    cho(lambda: di(o)[0] in ('loi', 'cho_ma'), 10)
    gia.doi(p, partner={**p['partner'], 'extend_code': f"PKE{p['system_id']}", 'system_created': True})
    lay()
    gia.hang_tu_choi = ''
    ok('Viettel Post chưa cấp mã: không lấy số nội bộ làm mã vận đơn, gửi lại được', crm(o, 'ma_vd')[0] == '' and len(ql.post('di-don/xem', ids=[o])[1]['duoc']) == 1, (crm(o, 'ma_vd'), di(o)))
    o, p = moi()
    a = p['items'][0]
    gia.doi(p, items=[{**a, 'id': 1, 'quantity': 1, 'returned_count': 0}, {**a, 'id': 2, 'quantity': 1, 'returned_count': 1, 'variation_info': {**a['variation_info'], 'retail_price': 200000}}], total_price=450000, cod=480000)
    lay()
    gia.doi(p, note='z')
    lay()
    ok('hai dòng cùng loại khác giá: số trả không nhân đôi', q('SELECT gia,so_luong,tra FROM don_dong WHERE order_id=? ORDER BY id', o) == [(250000, 1, 0), (200000, 1, 1)])
    gia.sv.shutdown()
