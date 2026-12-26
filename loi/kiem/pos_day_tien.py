"""Đẩy đơn sang POS Cake: không đè sai tiền, không để việc lỗi làm kẹt số, không lộ khách của người khác."""
import json
import time

from .pancake import don_gia, mon
from .pos_gia_ghi import GiaGhi, cho, cho_phep, noi_day

DO_M = dict(ma='AO', mau_sac='Đỏ', size='M')


def kiem(t):
    if not cho_phep(t):
        return
    ok, q, gia, ql, s1 = t.ok, t.sql, GiaGhi(), t.ql, t.s1
    gia.them_bt('AO', 'Đỏ', 'M', ton=50)
    lay = noi_day(t, gia)

    def len_don(**k):
        cid = t.khach()
        sdt = q('SELECT phone FROM customers WHERE id=?', cid)[0][0]
        return t.don(cid, **{'phone': sdt, 'dong': [dict(DO_M, so_luong=2)], **k})[1]['id']
    viec = lambda o: q('SELECT viec,tt,loi FROM pos_day WHERE order_id=?', o)[0]
    cho_tt = lambda o, tt: cho(lambda: viec(o)[1] == tt, 15)
    crm = lambda o, c: q(f'SELECT {c} FROM orders WHERE id=?', o)[0]
    tien = lambda p: (p['total_price'], p['total_discount'], p['shipping_fee'], p['cod'], p['transfer_money'])

    def moi(**k):
        o = len_don(**k)
        cho_tt(o, 'xong')
        return o, gia.tim(crm(o, 'ma_ngoai')[0])

    def them_mon(p):
        gia.doi(p, items=p['items'] + [{**p['items'][0], 'quantity': 1}], total_price=750000, cod=p['cod'] and 780000)

    def so(ai, o):
        return ai.post('dong-bo/so', ids=[o])[1]['ds'][0]

    def de(o):
        return ql.post('dong-bo/day', ids=[o], dau={str(o): so(ql, o)['dau']})[1]

    # Nhân viên thêm món ở POS, CRM chưa kịp lấy về thì sale sửa ghi chú
    o, p = moi()
    them_mon(p)
    truoc = tien(p)
    s1.post('don/sua', id=o, note='giao chiều')
    ok('sửa ghi chú không đụng tiền ở POS', cho(lambda: p.get('note') == 'giao chiều') and cho_tt(o, 'xong') and tien(p) == truoc, (truoc, tien(p), viec(o)))
    ok('xong việc thì CRM theo món, tiền mới của POS', cho(lambda: crm(o, 'total,so_luong') == (780000, 3)), crm(o, 'total,so_luong'))

    # Món khác nhau thì không đè tiền được, kể cả tự chọn
    o, p = moi()
    them_mon(p)
    truoc, r = tien(p), so(ql, o)
    ok('bảng so khóa ô tiền khi món khác nhau', [x['day_duoc'] for x in r['o'] if x['k'] in ('ship', 'total')] == [False, False], r)
    d = de(o)
    time.sleep(1)
    ok('chọn giữ bản CRM vẫn không đè tiền', not d['xong'] and tien(p) == truoc, (d, tien(p)))

    # Chuyển khoản: tổng lệch thì không ghi đã thu
    o, p = moi(pay='Chuyển khoản')
    them_mon(p)
    truoc = tien(p)
    s1.post('don/thu_tien', id=o)
    ok('tổng lệch thì không ghi đã thu sang POS', cho_tt(o, 'loi') and tien(p) == truoc and 'Tổng tiền' in viec(o)[2], (viec(o), tien(p)))

    # Phụ thu ở POS
    o, p = moi()
    gia.doi(p, surcharge=20000, cod=p['cod'] + 20000)
    truoc = tien(p)
    s1.post('don/sua', id=o, note='x')
    ok('phụ thu ở POS còn nguyên', cho(lambda: p.get('note') == 'x') and cho_tt(o, 'xong') and tien(p) == truoc and cho(lambda: crm(o, 'total')[0] == truoc[3]), (truoc, tien(p), viec(o)))
    # Giảm giá sửa ở POS, người dùng chọn giữ bản CRM: đè được, đúng một lần
    o, p = moi()
    gia.doi(p, total_discount=100000, cod=430000)
    de(o)
    ok('giảm giá cả đơn POS không cho đổi: báo rõ, tiền không sai thêm', cho_tt(o, 'loi') and 'giảm giá cả đơn' in viec(o)[2] and tien(p)[3] == 430000, (tien(p), viec(o)))
    gia.giam_web_mat = True
    o, p = moi()
    gia.doi(p, total_discount=100000, cod=430000)
    d = de(o)
    ok('chọn giữ bản CRM thì tiền về đúng CRM', d['xong'] == [o] and cho(lambda: p['cod'] == 530000 and p['total_discount'] == 0) and cho_tt(o, 'xong'), (d, tien(p), viec(o)))
    gia.doi(p, total_discount=50000, cod=480000)
    s1.post('don/sua', id=o, note='giữ giảm')
    ok('lệnh sửa làm mất giảm giá trên web thì CRM trả lại', cho(lambda: p.get('note') == 'giữ giảm') and cho_tt(o, 'xong') and p['cod'] == 480000 and gia.giam(p) == 50000, (tien(p), viec(o)))
    gia.giam_web_mat = False
    gia.doi(p, items=[{**i, 'discount_each_product': 0, 'total_discount': 0} for i in p['items']])
    gia.doi(p, total_discount=50000, cod=480000)
    s1.post('don/sua', id=o, note='lần sau')
    ok('lần sửa sau không đè tiền nữa', cho(lambda: p.get('note') == 'lần sau') and cho_tt(o, 'xong') and p['cod'] == 480000, (tien(p), viec(o)))

    # POS đã gửi hàng, việc sửa bị lỗi: tiền thu vẫn phải về CRM
    o, p = moi()
    gia.doi(p, status=2)
    s1.post('don/sua', id=o, note='y')
    ok('đơn đã gửi thì báo lỗi', cho_tt(o, 'loi'), viec(o))
    for s in (3, 16):
        gia.doi(p, status=s)
        lay()
    ok('việc lỗi không chặn trạng thái và tiền đã thu', crm(o, 'status')[0] == 'Giao thành công' and crm(o, 'paid_at')[0], crm(o, 'status,paid_at'))

    # Bỏ việc sửa bị lỗi thì lượt đọc sau chép lại theo POS
    o, p = moi()
    gia.tu_choi = {'sua': 'không cho'}
    s1.post('don/sua', id=o, note='chỉ có ở CRM')
    cho_tt(o, 'loi')
    d = ql.post('dong-bo/bo', ids=[o])[1]
    ok('bỏ được việc sửa, sổ để trống giờ cập nhật', d['xong'] == [o] and q('SELECT cap_nhat FROM nguon_don WHERE order_id=?', o) == [('',)], d)
    # Việc hủy bị POS từ chối thì không cho bỏ
    s1.post('don/trang_thai', id=o, status='Hủy đơn', reason='khách đổi ý')
    ok('hủy bị từ chối', cho_tt(o, 'loi') and viec(o)[0] == 'huy', viec(o))
    d = ql.post('dong-bo/bo', ids=[o])[1]
    ok('không bỏ được việc hủy còn dở', not d['xong'] and viec(o)[1] == 'loi' and p['status'] != 6, (d, viec(o)))
    gia.tu_choi = ''
    ql.post('dong-bo/gui_lai', ids=[o])
    ok('gửi lại thì POS hủy theo', cho(lambda: p['status'] == 6) and cho_tt(o, 'xong'), viec(o))

    # Đơn giống của khách người khác: sale không thấy người nhận, quản lý thấy
    la = don_gia(gia, '09****1234', dong=[{**mon('x', 2, 250000), 'variation_id': 'v-AO-Đỏ-M'}], total_discount=0, cod=530000)
    la['shipping_address'].update(phone_number='09****1234', full_name='KHACH KHAC', full_address='DIA CHI KHAC')
    gia.loi_500 = {'tao': 1}
    o = len_don()
    cho(lambda: gia.lenh('tao')[-1]['kq'] == 500)
    for _ in range(12):
        q("UPDATE pos_day SET hen=0 WHERE order_id=? AND tt<>'dang'", o)
        s1.post('dong-bo/gui_lai', ids=[o])
        if cho(lambda: q('SELECT giong FROM pos_day WHERE order_id=?', o)[0][0], 1):
            break
    a, b = (json.dumps(so(x, o), ensure_ascii=False) for x in (s1, ql))
    ok('sale không thấy khách của người khác', 'KHACH KHAC' not in a and 'DIA CHI KHAC' not in a and '1234' not in a and 'Ẩn' in a, a[:600])
    ok('quản lý vẫn so được', 'KHACH KHAC' in b and 'DIA CHI KHAC' in b, b[:600])
    gia.sv.shutdown()