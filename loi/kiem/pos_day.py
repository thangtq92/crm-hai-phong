"""Gửi đơn từ CRM sang POS Cake, thử với POS Cake giả nhận lệnh ghi. Mỗi đơn chỉ được có đúng một bản ở mỗi bên, dù mạng hỏng lúc nào."""
import json
import os
import threading
import time

from .pancake import don_gia, mo_may
from .pos_gia_ghi import DA_GUI, KHOA, GiaGhi, cho, cho_phep, noi_day

DO_M = dict(ma='AO', mau_sac='Đỏ', size='M')


def kiem(t):
    if not cho_phep(t):  # dự án không khai: chỉ cần chắc là không bật được
        t.ok('dự án không cho đẩy thì không bật được', t.ql.post('dong-bo/bat', bat=True, kho='kho-a')[0] != 200)
        return
    ok, ql, s1, q, gia = t.ok, t.ql, t.s1, t.sql, GiaGhi()
    gia.nguoi = [{'user': {'id': 'u-1', 'name': 'sale1'}}]
    for size in ('M', 'L'):
        gia.them_bt('AO', 'Đỏ', size, ton=50)
    gia.them_bt('QUA', ton=50, gia=50000)
    for chat in ('Lụa', 'Tơ'):  # hai loại chỉ khác nhau ở thứ CRM không theo dõi
        gia.them_bt('MO', 'Xanh', 'M', khac=[('Chất liệu', chat)])

    def len_don(cid=None, m=None, **k):
        """Lên một đơn ở CRM. Trả (mã HTTP, thân, SĐT khách, khách)."""
        cid = cid or t.khach()
        sdt = q('SELECT phone FROM customers WHERE id=?', cid)[0][0]
        st, d = t.don(cid, m=m, **{'phone': sdt, 'dong': [dict(DO_M, so_luong=2)], **k})
        return st, d, sdt, cid

    def viec(oid):
        """(viec, tt, loi) của đơn trong hàng đợi, () nếu không có."""
        r = q('SELECT viec,tt,loi FROM pos_day WHERE order_id=?', oid)
        return r[0] if r else ()

    crm = lambda oid, cot: (lambda r: r[0] if len(r) == 1 else r)(q(f'SELECT {cot} FROM orders WHERE id=?', oid)[0])
    so_crm = lambda cid: q('SELECT COUNT(*) FROM orders WHERE customer_id=?', cid)[0][0]
    xong = lambda oid, giay=15: cho(lambda: viec(oid)[1:2] == ('xong',), giay)
    het_dang = lambda oid: cho(lambda: viec(oid) and viec(oid)[1] != 'dang')
    pos_cua = lambda oid: gia.tim(crm(oid, 'ma_ngoai')) or {}

    def gui_lai(oid):
        return ql.post('dong-bo/gui_lai', ids=[oid])

    def ep_xong(oid, giay=20, sau=0):
        """Bấm gửi lại tới khi xong. sau: giả như đã qua từng ấy giây kể từ lần gửi trước."""
        het = time.monotonic() + giay
        while time.monotonic() < het:
            if sau:
                q("UPDATE pos_day SET hen=max(hen-?,0), luc=CASE WHEN luc='' THEN '' ELSE strftime('%Y-%m-%dT%H:%M:%S',luc,?) END WHERE order_id=? AND tt<>'dang'", sau, f'-{sau} seconds', oid)
            gui_lai(oid)
            if xong(oid, 2):
                return True
        return False

    def mot_ban(ten, oid, sdt, cid):
        """Đúng một đơn ở POS, một đơn ở CRM, nối đúng vào nhau."""
        p, noi = gia.cua(sdt), q('SELECT ma_ngoai FROM nguon_don WHERE order_id=?', oid)
        ok(ten + ': một đơn mỗi bên, nối đúng nhau', len(p) == 1 and so_crm(cid) == 1 and crm(oid, 'nguon,ma_ngoai') == ('pancake', str(p[0]['id'])) and noi == [(str(p[0]['system_id']),)],
           (len(p), so_crm(cid), crm(oid, 'nguon,ma_ngoai'), noi, viec(oid)))

    # ---------- Trước khi bật ----------
    k0 = t.khach()
    st, d = t.don(k0, dong=[dict(ma='goi', so_luong=1)])
    ok('đơn CRM có từ trước', st == 200, d)
    don_truoc = d['id']
    lay = noi_day(t, gia, day=False)
    st, d, _, _ = len_don()
    ok('nối mà chưa bật đẩy: không lên đơn được, như cũ', st == 400 and 'POS Cake' in d['loi'] and not ql.get('meta')[1]['don_ngoai'].get('day'), d)
    ok('sale không bật được', s1.post('dong-bo/bat', bat=True, kho='kho-a')[0] == 403)
    st, d = ql.post('dong-bo/bat', bat=True, kho='kho-a')
    ok('bật chiều đẩy', st == 200 and ql.get('meta')[1]['don_ngoai'].get('day') is True, d)
    s1.post('don/sua', id=don_truoc, address='Địa chỉ mới')
    time.sleep(1)
    ok('đơn có trước khi bật không tự đẩy, kể cả khi sửa', gia.lenh() == [] and viec(don_truoc) == () and crm(don_truoc, 'nguon') == '', gia.lenh())

    # ---------- Đơn thường ----------
    ton = lambda: (gia.ton('v-AO-Đỏ-M'), gia.ton('v-AO-Đỏ-L'))
    dau = ton()
    st, d, sdt, cid = len_don(m=ql, dong=[dict(DO_M, so_luong=2), dict(DO_M, size='L', so_luong=1)], discount=20000, ship=30000, note='Gọi trước khi giao', receiver='Chị Hoa', address='12 Phố Mẫu, Huế')
    ok('lên đơn ở CRM', st == 200, d)
    a = d.get('id')
    ok('đơn tự sang POS Cake', xong(a), viec(a))
    mot_ban('đơn thường', a, sdt, cid)
    p = (gia.cua(sdt) or [{}])[0]
    mon = lambda p: sorted((i['variation_id'], i['quantity'], i['variation_info']['retail_price'], i['is_bonus_product']) for i in p.get('items', []))
    ok('đúng món, số lượng, giá', mon(p) == [('v-AO-Đỏ-L', 1, 250000, False), ('v-AO-Đỏ-M', 2, 250000, False)], mon(p))
    ok('đúng tiền', [p.get(k) for k in ('total_price', 'shipping_fee', 'cod', 'transfer_money', 'prepaid')] == [750000, 30000, 760000, 0, 0] and gia.giam(p) == 20000 and crm(a, 'total') == 760000, p)
    ok('đúng người nhận, địa chỉ, ghi chú', (p.get('shipping_address', {}).get('full_name'), p.get('shipping_address', {}).get('phone_number'), p.get('shipping_address', {}).get('full_address'), p.get('note')) == ('Chị Hoa', sdt, '12 Phố Mẫu, Huế', 'Gọi trước khi giao'), p)
    ok('đúng người bán, kho, để trạng thái mới', (p.get('assigning_seller') or {}).get('id') == 'u-1' and p.get('warehouse_id') == 'kho-a' and p.get('status') == 0 and crm(a, 'user_id,status') == (t.id1, 'Chờ giao'), p)
    ok('mỗi đơn có mã riêng gửi kèm', p.get('custom_id') and q('SELECT custom,sinh FROM pos_day WHERE order_id=?', a) == [(p['custom_id'], 1)], p.get('custom_id'))
    r = lay()
    ok('kéo về không sinh bản hai, không đổi đơn', r[5] == '' and so_crm(cid) == 1 and crm(a, 'total,subtotal,discount,ship,pay,user_id,status,receiver,address') == (760000, 750000, 20000, 30000, 'COD', t.id1, 'Chờ giao', 'Chị Hoa', '12 Phố Mẫu, Huế'), (r, crm(a, 'total,subtotal,discount,ship,pay,user_id,status,receiver,address')))
    ok('dòng hàng ở CRM còn nguyên', q('SELECT ma,mau_sac,size,so_luong,gia FROM don_dong WHERE order_id=? ORDER BY size', a) == [('AO', 'Đỏ', 'L', 1, 250000), ('AO', 'Đỏ', 'M', 2, 250000)])
    ok('danh sách đơn có tình trạng gửi', next(o for o in ql.get('don', khach=cid)[1]['ds'] if o['id'] == a).get('day', {}).get('tt') == 'xong')

    st, d, sdt, cid = len_don(phone='0977000111')
    x = d.get('id')
    ok('giao cho số khác', xong(x), viec(x))
    lay()
    ok('người nhận khác số: vẫn của khách cũ, không thêm khách', [o['shipping_address'].get('phone_number') for o in gia.don if str(o['id']) == str(crm(x, 'ma_ngoai'))] == ['0977000111'] and so_crm(cid) == 1 and crm(x, 'customer_id,phone') == (cid, '0977000111')
       and not q("SELECT 1 FROM customers WHERE phone='0977000111'"), (crm(x, 'customer_id,phone'), cid))
    st, d, sdt, cid = len_don(t.khach(t.s2), m=t.s2)
    x = d.get('id')
    ok('người bán chưa nối: đơn vẫn sang, để trống người bán', st == 200 and xong(x) and not pos_cua(x).get('assigning_seller'), (d, viec(x)))

    # ---------- Ưu đãi, quà ----------
    def uu_dai(**k):
        st, d = ql.post('uu_dai/luu', loai='km', **k)
        ok('khai ' + k['ten'], st == 200, d)
        return d.get('id')
    u = uu_dai(ten='Bớt 50', kieu='tien', gia_tri=50000)
    st, d, sdt, _ = len_don(m=ql, discount=10000)
    p = xong(d.get('id')) and gia.cua(sdt)[0]
    ok('ưu đãi cộng vào giảm giá, tổng hai bên bằng nhau', p and (p['total_price'], gia.giam(p), p['cod']) == (500000, 60000, 470000) and crm(d['id'], 'total') == 470000, p or d)
    ok('lệnh tạo đúng tiền ngay từ đầu, không phải sửa lại', gia.lenh()[-1]['loai'] == 'tao' and gia.giam({'items': gia.lenh()[-1]['than']['items']}) == 60000, gia.lenh()[-1])
    lay()
    ok('kéo về tổng vẫn đúng', crm(d['id'], 'total') == 470000, crm(d['id'], 'subtotal,discount,ship,total'))
    ql.post('uu_dai/bat', id=u, bat=False)
    u = uu_dai(ten='Tặng quà', kieu='tang', dong=[dict(ma='QUA', so_luong=1)])
    st, d, sdt, _ = len_don()
    p = xong(d.get('id')) and gia.cua(sdt)[0]
    ok('quà sang POS là hàng tặng, không tính tiền', p and [(i[0], i[1], i[3]) for i in mon(p)] == [('v-AO-Đỏ-M', 2, False), ('v-QUA', 1, True)] and (p['total_price'], p['total_discount'], p['cod']) == (500000, 0, 530000), p or d)
    lay()
    ok('quà kéo về vẫn là quà', ('QUA', 1, 1) in q('SELECT ma,so_luong,tang FROM don_dong WHERE order_id=?', d['id']) and crm(d['id'], 'total') == 530000)
    ql.post('uu_dai/bat', id=u, bat=False)

    # ---------- Hàng không khớp ----------
    truoc, n = q('SELECT COUNT(*) FROM orders'), len(gia.lenh())
    for ten, dong in (('hàng POS không có', [dict(ma='goi', so_luong=1)]), ('chưa chọn size', [dict(ma='AO', mau_sac='Đỏ', so_luong=1)]), ('hai loại chỉ khác chất liệu', [dict(ma='MO', mau_sac='Xanh', size='M', so_luong=1)]),
                      ('một dòng đúng một dòng sai', [dict(DO_M, so_luong=1), dict(ma='goi', so_luong=1)])):
        st, d, _, _ = len_don(dong=dong)
        ok(ten + ': không lên được, nói rõ', st == 400 and d.get('loi'), (st, d))
    time.sleep(.5)
    ok('hàng không khớp thì không ghi gì ở cả hai bên', q('SELECT COUNT(*) FROM orders') == truoc and len(gia.lenh()) == n)

    # ---------- POS viết lại địa chỉ, xóa phí giao ----------
    gia.viet_lai_dc = lambda s: 'Số 12 Đường Mẫu, Phường Giữa, Hà Nội' if s.startswith('Số 12,') else 'Số 9 Phố Khác, Huế' if s.startswith('Sai') else s
    st, d, sdt, cid = len_don(ship=14000, address='Số 12, Đường Mẫu, Phường Giữa, Thành phố Hà Nội, Việt Nam')
    x = d.get('id')
    ok('POS viết lại địa chỉ cùng một nơi: vẫn xong, không báo lỗi', xong(x), viec(x))
    lay()
    ok('CRM giữ cách viết của mình', crm(x, 'address').startswith('Số 12, Đường Mẫu') and viec(x)[1] == 'xong', crm(x, 'address'))
    truoc = [pos_cua(x)[k] for k in ('shipping_fee', 'cod')]
    s1.post('don/sua', id=x, note='Chỉ sửa ghi chú')
    ok('sửa riêng ghi chú thì phí giao, thu hộ ở POS còn nguyên', cho(lambda: pos_cua(x)['note'] == 'Chỉ sửa ghi chú') and xong(x) and [pos_cua(x)[k] for k in ('shipping_fee', 'cod')] == truoc and truoc[0] == 14000, (truoc, pos_cua(x)))
    s1.post('don/sua', id=x, address='Sai 1, Huế')
    ok('POS ghi sang nơi khác thì vẫn báo', cho(lambda: viec(x)[1] == 'loi' and 'địa chỉ' in viec(x)[2]), viec(x))
    gia.viet_lai_dc = None
    ok('gửi lại thì xong', ep_xong(x), viec(x))

    # ---------- Bấm hai lần ----------
    cid, kq, gia.cham = t.khach(), [], .5
    luong = [threading.Thread(target=lambda: kq.append(len_don(cid, ma_gui='bam-doi'))) for _ in range(3)]
    [x.start() for x in luong], [x.join() for x in luong]
    b = kq[0][1].get('id')
    ok('bấm nhiều lần ra một đơn', {(k[0], k[1].get('id')) for k in kq} == {(200, b)}, kq)
    for _ in range(3):
        gui_lai(b)
    xong(b)
    gia.cham = 0
    gui_lai(b)
    time.sleep(1)
    mot_ban('bấm nhiều lần', b, kq[0][2], cid)

    # ---------- Mất phản hồi ----------
    gia.mat_tra_loi = {'tao': 1}
    st, d, sdt, cid = len_don()
    c = d.get('id')
    cho(lambda: gia.cua(sdt))
    het_dang(c)
    ok('mất phản hồi rồi gửi lại', ep_xong(c), viec(c))
    mot_ban('mất phản hồi', c, sdt, cid)
    gia.loi_500_nhan = {'tao': 1}
    st, d, sdt, cid = len_don()
    c = d.get('id')
    cho(lambda: gia.cua(sdt))
    het_dang(c)
    ok('POS báo 500 nhưng đã nhận, gửi lại', ep_xong(c), viec(c))
    mot_ban('báo 500 mà đã nhận', c, sdt, cid)

    gia.mat_tra_loi = {'tao': 1}
    st, d, sdt, cid = len_don()
    c = d.get('id')
    cho(lambda: gia.cua(sdt))
    het_dang(c)
    lay()
    ok('mất phản hồi, vòng kéo tự nhận ra đơn của CRM', so_crm(cid) == 1 and crm(c, 'ma_ngoai') == str(gia.cua(sdt)[0]['id']), (so_crm(cid), crm(c, 'ma_ngoai')))
    ok('sau đó gửi lại cũng không thêm đơn', ep_xong(c), viec(c))
    mot_ban('kéo về trước khi gửi lại', c, sdt, cid)

    gia.cham = 3
    st, d, sdt, cid = len_don()
    c = d.get('id')
    cho(lambda: gia.cua(sdt))
    r = lay()
    gia.cham = 0
    ok('vòng kéo xen giữa lúc đang gửi', r[5] == '' and xong(c), (r, viec(c)))
    lay()
    mot_ban('vòng kéo xen giữa', c, sdt, cid)

    # Tìm bằng chữ ở POS có độ trễ; rồi cả danh sách cũng trễ
    for ten, nut in (('tìm trễ', ('tre_tim',)), ('tìm và danh sách đều trễ', ('tre_tim', 'tre_ds'))):
        for x in nut:
            setattr(gia, x, 3600)
        gia.mat_tra_loi = {'tao': 1}
        st, d, sdt, cid = len_don()
        c = d.get('id')
        cho(lambda: gia.cua(sdt))
        het_dang(c)
        for _ in range(2):
            gui_lai(c)
            time.sleep(1)
            het_dang(c)
        ok(ten + ': không gửi thêm khi chưa chắc', len(gia.cua(sdt)) == 1, (len(gia.cua(sdt)), viec(c)))
        gia.tre_tim = gia.tre_ds = 0
        ok(ten + ': thấy rồi thì xong', ep_xong(c), viec(c))
        mot_ban(ten, c, sdt, cid)

    # POS thật sự chưa nhận: phải gửi lại, không nhận nhầm đơn khác của chính khách đó
    st, d, sdt, cid = len_don()
    c1 = d.get('id')
    xong(c1)
    gia.loi_500 = {'tao': 1}
    st, d, _, _ = len_don(cid, them_don=True)
    c2 = d.get('id')
    cho(lambda: gia.lenh('tao')[-1]['kq'] == 500)
    het_dang(c2)
    ok('POS chưa nhận thì cuối cùng vẫn gửi được', ep_xong(c2, 30, 1200), viec(c2))
    ok('không nhận nhầm đơn giống hệt trước đó', len(gia.cua(sdt)) == 2 and crm(c1, 'ma_ngoai') != crm(c2, 'ma_ngoai') and so_crm(cid) == 2, (len(gia.cua(sdt)), crm(c1, 'ma_ngoai'), crm(c2, 'ma_ngoai'), so_crm(cid)))

    # ---------- POS từ chối ----------
    gia.tu_choi = 'Số 0912345678 không hợp lệ, phường sai'
    st, d, sdt, cid = len_don()
    e = d.get('id')
    ok('POS từ chối: đơn CRM vẫn còn, báo lỗi', st == 200 and cho(lambda: viec(e)[1:2] == ('loi',)), (d, viec(e)))
    loi = next(o for o in s1.get('don', khach=cid)[1]['ds'] if o['id'] == e).get('day', {})
    ok('hiện lý do của POS, che số điện thoại', loi.get('tt') == 'loi' and 'phường sai' in loi.get('loi', '') and '0912345678' not in loi['loi'], loi)
    ds = ql.get('dong-bo/ds', tt='loi')[1]
    ok('màn Đồng bộ liệt kê đơn lỗi', [x['id'] for x in ds.get('ds', [])] == [e] and ds['dem']['loi'] == 1, ds)
    ok('POS chưa có đơn', gia.cua(sdt) == [])
    s1.post('don/sua', id=e, address='99 Phố Đúng')
    gia.tu_choi = ''
    ok('sửa rồi gửi lại được', ep_xong(e) and gia.cua(sdt)[0]['shipping_address']['full_address'] == '99 Phố Đúng', viec(e))
    mot_ban('từ chối rồi gửi lại', e, sdt, cid)

    gia.tu_choi = 'Chưa nhận'
    st, d, sdt, cid = len_don()
    e = d.get('id')
    cho(lambda: viec(e)[1:2] == ('loi',))
    n = len(gia.lenh())
    ok('hủy đơn POS chưa từng có', s1.post('don/trang_thai', id=e, status='Hủy đơn', reason='đổi ý')[0] == 200)
    gia.tu_choi = ''
    time.sleep(1)
    gui_lai(e)
    time.sleep(1)
    ok('thì không gửi gì nữa', gia.cua(sdt) == [] and len(gia.lenh()) == n and crm(e, 'status') == 'Hủy đơn' and viec(e)[1:2] != ('loi',), (gia.lenh()[n:], viec(e)))

    # ---------- Khóa chỉ đọc ----------
    gia.khong_quyen_ghi = True
    st, d, sdt, cid = len_don()
    f = d.get('id')
    ok('khóa không có quyền ghi: có báo', cho(lambda: ql.get('dong-bo')[1].get('dung')), ql.get('dong-bo')[1])
    kia = don_gia(gia, '0988000001')
    r = lay()
    ok('chiều lấy về vẫn chạy', r[5] == '' and r[2] == 1 and q('SELECT COUNT(*) FROM orders WHERE ma_ngoai=?', str(kia['id'])) == [(1,)] and ql.get('nguon/pancake')[1]['dung'] == '', r)
    n = len(gia.lenh())
    st, d, _, _ = len_don()
    f2 = d.get('id')
    time.sleep(1.5)
    ok('hàng đợi nghỉ, không gõ cửa mãi', len(gia.lenh()) - n <= 1, len(gia.lenh()) - n)
    gia.khong_quyen_ghi = False
    ql.post('dong-bo/bat', bat=True, kho='kho-a')
    ok('sửa quyền rồi bật lại: đơn chờ đi hết', ep_xong(f) and ep_xong(f2) and not ql.get('dong-bo')[1].get('dung'), (viec(f), viec(f2)))
    mot_ban('sau khi sửa quyền', f, sdt, cid)

    # ---------- Sửa ----------
    st, d, sdt, cid = len_don()
    g = d.get('id')
    xong(g)
    p, n = pos_cua(g), len(gia.lenh('sua'))
    gia.doi(p, note='POS sửa trước', shipping_address={**p['shipping_address'], 'address': 'POS', 'full_address': 'POS'})
    ok('sửa ở CRM', s1.post('don/sua', id=g, address='CRM 1', receiver='Anh Ba', phone='0966000111', note='CRM ghi')[0] == 200)
    dc = lambda p: tuple(p['shipping_address'].get(k) for k in ('full_name', 'phone_number', 'full_address')) + (p['note'],)
    ok('bản CRM ghi đè bản POS', cho(lambda: dc(p) == ('Anh Ba', '0966000111', 'CRM 1', 'CRM ghi')) and xong(g), (dc(p), viec(g)))
    than = [x['than'] for x in gia.lenh('sua')[n:]]
    ok('lệnh sửa không gửi món, không gửi trạng thái', than and not any({'items', 'status'} & set(x) for x in than), than)
    ok('sửa xong món và tiền ở POS còn nguyên', mon(p) == [('v-AO-Đỏ-M', 2, 250000, False)] and (p['cod'], p['total_price']) == (530000, 500000), p)
    lay()
    gia.doi(p, note='POS sửa sau')
    lay()
    ok('không còn gì chờ thì vẫn theo POS', crm(g, 'note') == 'POS sửa sau', crm(g, 'note'))

    gia.loi_500 = {'sua': True}
    s1.post('don/sua', id=g, address='CRM 2')
    cho(lambda: gia.lenh('sua')[-1]['kq'] == 500)
    gia.doi(p, status=9, partner={'extend_code': 'VD-POS', 'partner_name': 'GHTK'}, shipping_address={**p['shipping_address'], 'address': 'POS 2', 'full_address': 'POS 2'})
    r = lay()
    ok('đang chờ đẩy: vòng kéo không đè địa chỉ CRM, vẫn nhận mã vận đơn', r[5] == '' and crm(g, 'address,ma_vd') == ('CRM 2', 'VD-POS'), (r, crm(g, 'address,ma_vd')))
    gia.loi_500 = 0
    ok('mạng tốt lại thì CRM ghi đè', ep_xong(g) and p['shipping_address']['full_address'] == 'CRM 2' and p['partner']['extend_code'] == 'VD-POS' and p['status'] == 9, (p['shipping_address'], viec(g)))
    lay()
    ok('kéo về vẫn là bản CRM', crm(g, 'address') == 'CRM 2')

    # Đã có mã vận đơn: tờ vận đơn hãng cầm không đổi theo được nữa
    n, truoc = len(gia.lenh()), (dc(p), p['status'], crm(g, 'address,receiver,phone,note,status'))
    kq = [s1.post('don/sua', id=g, address='CRM muộn'), s1.post('don/trang_thai', id=g, status='Hủy đơn', reason='đổi ý')]
    time.sleep(1)
    lay()
    ok('có mã vận đơn rồi: không cho sửa, không cho hủy, có nói lý do', all(st == 400 and d.get('loi') for st, d in kq), kq)
    ok('bị từ chối thì hai bên không đổi, không gửi gì', len(gia.lenh()) == n and (dc(p), p['status'], crm(g, 'address,receiver,phone,note,status')) == truoc and viec(g)[1:2] == ('xong',), (gia.lenh()[n:], truoc, viec(g)))

    st, d, sdt, cid = len_don()  # đơn khác, chưa có mã vận đơn
    g = d.get('id')
    xong(g)
    p = pos_cua(g)
    gia.cham = 1.5
    s1.post('don/sua', id=g, address='CRM 3')
    cho(lambda: p['shipping_address']['full_address'] == 'CRM 3')
    s1.post('don/sua', id=g, address='CRM 4')
    lay()
    ok('sửa tiếp lúc đang gửi: bản cuối thắng', cho(lambda: p['shipping_address']['full_address'] == 'CRM 4', 10) and xong(g) and crm(g, 'address') == 'CRM 4', (p['shipping_address'], crm(g, 'address'), viec(g)))
    gia.cham = 0
    ok('sửa nhiều lần vẫn một đơn', len(gia.cua(sdt)) == 1 and so_crm(cid) == 1)

    gia.boc_data = True  # tài liệu và máy chủ thật có thể khác nhau ở chỗ này
    st, d, sdt, cid = len_don()
    x = d.get('id')
    ok('POS trả đơn bọc trong data vẫn hiểu', xong(x) and s1.post('don/sua', id=x, address='Bọc')[0] == 200 and cho(lambda: pos_cua(x)['shipping_address']['full_address'] == 'Bọc') and xong(x), viec(x))
    mot_ban('đơn bọc trong data', x, sdt, cid)
    gia.boc_data = False

    # ---------- Trạng thái giao, kho ----------
    ton_crm = lambda: next((o['ban'] for o in ql.get('pos/kho/ton', ma='AO')[1]['o'] if o['size'] == 'M'), None)

    def lay_kho():
        c = json.loads(q("SELECT value FROM settings WHERE key='nguon_pancake'")[0][0])
        c['phan']['kho']['thu'] = 0
        q("UPDATE settings SET value=? WHERE key='nguon_pancake'", json.dumps(c, ensure_ascii=False))
        return lay()
    lay_kho()
    ok('lên bao nhiêu đơn cũng chưa trừ kho', ton() == dau and ton_crm() == dau[0], (dau, ton(), ton_crm()))
    ok('CRM không tự chuyển đơn sang đang giao', s1.post('don/trang_thai', id=a, status='Đang giao')[0] == 400 and crm(a, 'status') == 'Chờ giao')
    p = pos_cua(a)
    gia.doi(p, status=2, partner={'extend_code': 'VD-A', 'partner_name': 'Viettel Post'})
    lay_kho()
    ok('POS gửi hàng: CRM đang giao, có mã, lúc này kho mới trừ', crm(a, 'status,ma_vd,van_chuyen') == ('Đang giao', 'VD-A', 'Viettel Post') and ton() == (dau[0] - 2, dau[1] - 1) and ton_crm() == dau[0] - 2, (crm(a, 'status,ma_vd'), ton(), ton_crm()))
    ok('đang giao thì không sửa ở CRM', s1.post('don/sua', id=a, address='x')[0] == 400 and s1.post('don/trang_thai', id=a, status='Hủy đơn', reason='x')[0] == 400)
    gia.doi(p, status=3)
    lay()
    ok('giao xong về CRM, có lịch chăm', crm(a, 'status') == 'Giao thành công' and t.viec(crm(a, 'customer_id'), 'cskh'), crm(a, 'status'))

    # ---------- Hủy ----------
    st, d, sdt, cid = len_don()
    h = d.get('id')
    xong(h)
    p = pos_cua(h)
    gia.loi_500 = {'sua': True}
    ok('hủy ở CRM', s1.post('don/trang_thai', id=h, status='Hủy đơn', reason='khách đổi ý')[0] == 200)
    cho(lambda: gia.lenh('sua')[-1]['kq'] == 500)
    gia.doi(p, note='POS đụng vào')
    lay()
    ok('đang chờ hủy: vòng kéo không làm đơn sống lại', crm(h, 'status') == 'Hủy đơn' and p['status'] == 0, crm(h, 'status'))
    gia.loi_500 = 0
    ok('hủy sang POS', ep_xong(h) and p['status'] == 6, (p['status'], viec(h)))
    lay()
    ok('vẫn một đơn, vẫn hủy', len(gia.cua(sdt)) == 1 and so_crm(cid) == 1 and crm(h, 'status') == 'Hủy đơn')

    st, d, sdt, cid = len_don()
    h = d.get('id')
    xong(h)
    p = pos_cua(h)
    gia.doi(p, status=2)  # POS vừa gửi hàng, chưa có mã vận đơn, CRM chưa kịp biết
    s1.post('don/trang_thai', id=h, status='Hủy đơn', reason='khách đổi ý')
    ok('POS đã giao cho hãng: không hủy, có báo', cho(lambda: viec(h)[1:2] == ('loi',)) and viec(h)[2] and p['status'] == 2 and not any(x['than'].get('status') == 6 for x in gia.lenh('sua') if x['id'] == str(p['id'])), (viec(h), p['status']))
    gia.doi(p, partner={'extend_code': 'VD-H', 'partner_name': 'GHTK'})
    st, d = ql.post('dong-bo/lay', ids=[h])
    ok('lấy bản POS về thì CRM theo POS', st == 200 and cho(lambda: crm(h, 'status') == 'Đang giao') and crm(h, 'ma_vd') == 'VD-H' and viec(h)[1:2] != ('loi',), (d, crm(h, 'status,ma_vd'), viec(h)))

    # ---------- Chuyển khoản ----------
    st, d, sdt, cid = len_don(pay='Chuyển khoản')
    i = d.get('id')
    xong(i)
    p = pos_cua(i)
    ok('chuyển khoản chưa thu: không ghi là đã trả', (p.get('cod'), p.get('transfer_money'), p.get('prepaid')) == (530000, 0, 0), p)  # POS Cake tự tính thu hộ; Đi đơn chặn tới khi ghi đã thu
    gia.doi(p, note='POS đụng vào')
    lay()
    ok('kéo về vẫn là chuyển khoản chưa thu', crm(i, 'pay,paid_at,total,note') == ('Chuyển khoản', '', 530000, 'POS đụng vào'), crm(i, 'pay,paid_at,total,note'))
    ok('ghi đã thu ở CRM', s1.post('don/thu_tien', id=i)[0] == 200 and cho(lambda: p['transfer_money'] == 530000) and xong(i) and p['cod'] == 0, (p.get('transfer_money'), viec(i)))
    lay()
    ok('kéo về vẫn là đã thu', crm(i, 'pay,total') == ('Chuyển khoản', 530000) and crm(i, 'paid_at') != '', crm(i, 'pay,paid_at,total'))

    # ---------- Máy tắt giữa chừng ----------
    gia.cham = 6
    st, d, sdt, cid = len_don()
    j = d.get('id')
    cho(lambda: gia.cua(sdt))
    ok('đang gửi dở', viec(j)[1:2] == ('dang',), viec(j))
    mo_may(t, gia.goc, t.thu_da)  # dừng ngang rồi mở lại
    gia.cham = 0
    ok('mở lại: gửi tiếp, không gửi hai lần', ep_xong(j), viec(j))
    lay()
    mot_ban('máy tắt giữa chừng', j, sdt, cid)

    # ---------- Tắt chiều đẩy ----------
    gia.loi_500 = {'tao': True}
    st, d, sdt, cid = len_don()
    x = d.get('id')
    cho(lambda: gia.lenh('tao')[-1]['kq'] == 500)
    het_dang(x)
    ok('tắt chiều đẩy', ql.post('dong-bo/bat', bat=False)[0] == 200 and ql.get('meta')[1]['don_ngoai'].get('day') is False)
    gia.loi_500, n = 0, len(gia.lenh())
    st, d, _, _ = len_don()
    ok('tắt rồi: khóa lên đơn, sửa đơn như cũ', st == 400 and 'POS Cake' in d['loi'] and s1.post('don/sua', id=i, address='x')[0] == 400 and s1.post('don/trang_thai', id=i, status='Hủy đơn', reason='x')[0] == 400, d)
    r = [ql.post('don/loat', viec=v, ids=[don_truoc, i], xem=True)[1] for v in ('gui', 'thu', 'huy')]
    ok('YC-115: đẩy tắt, thanh hàng loạt làm được đơn chỉ có ở CRM, đơn của POS bỏ qua kèm lý do', all([o['id'] for o in d['xong']] == [don_truoc] and [o['id'] for o in d['bo_qua']] == [i] and 'POS Cake' in d['bo_qua'][0]['vi'] for d in r), r)
    r = ql.post('don/loat', viec='thu', ids=[x])[1]
    ok('đẩy tắt, đơn COD còn chờ sang: không ghi đã thu, kẻo bật lại thì đơn sang vẫn đòi khách lần nữa', crm(x, 'pay') == 'COD' and not r['xong'] and 'đang chờ sang' in r['bo_qua'][0]['vi'] and not crm(x, 'paid_at'), r)
    gui_lai(x)
    r = lay()
    ok('tắt rồi: không gửi gì, vẫn lấy về', len(gia.lenh()) == n and r[5] == '', gia.lenh()[n:])
    ok('bật lại: đơn còn chờ được gửi', ql.post('dong-bo/bat', bat=True, kho='kho-b')[0] == 200 and ep_xong(x, 30, 1200), viec(x))
    mot_ban('tắt rồi bật lại', x, sdt, cid)

    # ---------- Soát cả lượt ----------
    ma = [o['custom_id'] for o in gia.don if o.get('custom_id')]
    ok('không đơn nào có hai bản ở POS', len(ma) == len(set(ma)))
    ok('CRM không bao giờ tự đặt đã gửi hàng', not [x for x in gia.lenh() if isinstance(x['than'], dict) and x['than'].get('status') in DA_GUI] and not gia.lenh('sap', 'khac'))
    ok('đơn có trước khi bật vẫn ở yên', crm(don_truoc, 'nguon') == '' and viec(don_truoc) == ())
    tep = os.path.join(os.path.dirname(t.db_path), 'loi.log')
    log = open(tep, encoding='utf-8').read() if os.path.exists(tep) else ''
    ok('nhật ký lỗi không có khóa, số điện thoại', KHOA not in log and not [s for (s,) in q('SELECT phone FROM customers') if s in log] and KHOA not in json.dumps(q('SELECT * FROM pos_day')))

    # ---------- Cửa hàng tính tiền nhân 100, dự án không cho phép ----------
    gia.tien_te = 'VND100'
    ql.post('nguon/pancake/bat', shop='77', ngay=0)
    cho(lambda: json.loads(q("SELECT value FROM settings WHERE key='nguon_pancake'")[0][0]).get('dm'), 30)
    st, d, sdt, _ = len_don()
    p = xong(d.get('id')) and gia.cua(sdt)[0]
    ok('đơn vị tiền nhân 100: gửi chia lại đúng', p and p['cod'] * 100 == crm(d['id'], 'total') and p['shipping_fee'] == 300 and p['total_price'] * 100 == crm(d['id'], 'subtotal'), p or (d, viec(d.get('id'))))
    n = len(gia.lenh())
    mo_may(t, gia.goc, _tat_khai(t.thu_da))
    st, d, _, _ = len_don()
    ok('dự án không cho phép: dù từng bật vẫn khóa như cũ', st == 400 and 'POS Cake' in d['loi'] and ql.post('dong-bo/bat', bat=True, kho='kho-a')[0] != 200 and len(gia.lenh()) == n, d)
    gia.sv.shutdown()


def _tat_khai(thu_muc):
    """Dự án thôi cho phép đẩy."""
    tep = os.path.join(thu_muc, 'du_an.json')
    with open(tep, encoding='utf-8') as f:
        d = json.load(f)
    d['ket_noi']['pancake']['day'] = False
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(d, f)
    return thu_muc
