"""Mục trạng thái ở màn Đơn hàng: mỗi đơn đúng một mục, tổng bằng Tất cả, ghi tay chặng giao khi không nối POS Cake."""
from .pancake import Gia, don_gia, mon, noi

LUI = -3 * 1440


def tu_pos(t):
    """Đơn từ POS Cake: phiếu đổi và lý do đổi hàng vào Hoàn Đổi; tiền cọc, đã chuyển khoản đủ, chưa biết."""
    ok, ql, gia = t.ok, t.ql, Gia()
    goc = don_gia(gia, '0900000101', 3, tao=LUI)
    don_gia(gia, '0900000102', 5, tao=LUI, returned_reason_name='Đổi hàng')
    don_gia(gia, '0900000103', 5, tao=LUI, returned_reason_name='Khách không nhận')
    don_gia(gia, '0900000104', 15, [mon('goi', 2, returned_count=1)], tao=LUI, returned_reason_name='Khách đổi ý')
    don_gia(gia, '0900000105', 15, [mon('goi', 2, returned_count=1)], tao=LUI, returned_reason_name='Đổi hàng sang size khác')
    moi = don_gia(gia, '0900000101', 0)
    don_gia(gia, '0900000106', 0, cod=170000, prepaid=50000)
    don_gia(gia, '0900000107', 0, cod=0, prepaid=220000)
    don_gia(gia, '0900000108', 0)
    tom = lambda o: {'id': o['id'], 'system_id': o['system_id']}
    gia.tra_hang = [{'id': 1, 'status': 0, 'order': tom(moi), 'order_to_returned': tom(goc), 'inserted_at': moi['inserted_at'], 'updated_at': moi['updated_at']}]
    noi(t, gia)
    d = ql.get('don', moi_trang=200)[1]
    o = {(x['phone'], x['loai']): x for x in d['ds']}
    muc = {k[0][-3:] + ('d' if k[1] == 'Đổi' else ''): x['muc'] for k, x in o.items() if k[0].startswith('09000001')}
    ok('POS: đơn có phiếu đổi, đơn trả vì đổi hàng vào Hoàn Đổi', muc == {'101': 'doi', '101d': 'cho', '102': 'doi', '103': 'hoan', '104': 'phan', '105': 'doi', '106': 'cho', '107': 'cho', '108': 'cho'}, muc)
    ok('POS: tổng các mục bằng tổng trạng thái, bằng số đơn', sum(d['muc'].values()) == sum(d['dem'].values()) == d['tong'] and d['muc']['doi'] == 3 == ql.get('don', status='doi')[1]['tong'], (d['muc'], d['tong']))
    tien = lambda so: tuple(o[(so, 'Bán')][k] for k in ('total', 'da_ck', 'cod'))
    ok('POS: đặt cọc thì COD đã trừ cọc; chuyển khoản đủ thì không còn thu', (tien('0900000106'), tien('0900000107'), tien('0900000108')) == ((220000, 50000, 170000), (220000, 220000, 0), (220000, 0, 220000)), [tien(f'090000010{i}') for i in (6, 7, 8)])
    t.sql("UPDATE don_pos SET da_tra=-1, cod=-1 WHERE order_id=?", o[('0900000108', 'Bán')]['id'])
    x = next(i for i in ql.get('don', moi_trang=200)[1]['ds'] if i['phone'] == '0900000108')
    ok('POS: chưa biết thì để trống, không thành 0', x['da_ck'] is None and x['cod'] is None, (x['da_ck'], x['cod']))
    gia.sv.shutdown()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    from crm import muc_don
    ds = lambda m=ql, **q: m.get('don', **q)[1]
    def khop(d):
        """Tổng các mục bằng tổng trạng thái. Riêng Hoàn Đổi có thể lấy từ hai trạng thái nên hai trạng thái đó so gộp."""
        hai = ('Giao thành công', 'Hoàn hàng')
        gop = lambda s: sum(d['muc'][m] for m, g in muc_don.MUC.items() if g in s)
        return sum(d['muc'].values()) == sum(d['dem'].values()) and gop(hai) == sum(d['dem'][s] for s in hai) and all(gop((s,)) == n for s, n in d['dem'].items() if s not in hai)
    a, b, c = (t.don(t.khach(s1))[1]['id'] for _ in range(3))
    d = ds()
    ok('đủ mười mục đúng thứ tự', [muc_don.TEN[m] for m in d['muc']] == ['Chờ chuyển hàng', 'Đang vận chuyển', 'Đang giao hàng', 'Đã nhận', 'Kiện vấn đề', 'Đang chuyển hoàn', 'Hoàn 1 phần', 'Hoàn Đổi', 'Đã hoàn', 'Đã hủy'], list(d['muc']))
    ok('tổng các mục bằng tổng trạng thái', khop(d) and d['muc']['cho'] >= 3, d['muc'])
    ghi = lambda o, m, ai=s1, **k: ai.post('don/buoc_giao', id=o, buoc=m, **k)
    ok('chưa gửi hàng thì chưa ghi chặng được', ghi(a, 'giao')[0] == 400)
    t.giao(a, st='Đang giao')
    dem = lambda: ds()['muc']
    truoc, thu = dem(), ds()['tinh']
    ok('gửi hàng xong: Đang vận chuyển', any(o['id'] == a and o['muc'] == 'van_chuyen' for o in ds(status='van_chuyen')['ds']))
    for m in ('giao', 'van_de', 've'):
        st = ghi(a, m)[0]
        d = ds(status=m)
        ok(f'ghi tay {muc_don.TEN[m]}: lọc ra đúng đơn, số khớp', st == 200 and a in [o['id'] for o in d['ds']] and d['tong'] == len(d['ds']) == d['muc'][m] == truoc[m] + 1 and khop(d), (st, d['muc']))
    ok('ghi chặng không đổi trạng thái gốc, doanh thu', ds()['tinh'] == thu and t.sql('SELECT status FROM orders WHERE id=?', a)[0][0] == 'Đang giao')
    ok('mã lạ, mục của trạng thái khác, màn cũ', [ghi(a, 'xyz')[0], ghi(a, ['ve'])[0], ghi(a, 'phan')[0], ghi(a, 'giao', tu_trang_thai='Chờ giao')[0]] == [400, 400, 400, 409])
    ok('sale khác không ghi được', ghi(a, 'giao', s2)[0] == 404)
    t.giao(a)
    ok('khách nhận: về Đã nhận, không dính chặng cũ', ql.get('don/xem', id=a)[1]['muc'] == 'xong')
    ok('hoàn một phần', ghi(a, 'phan')[0] == 200 and a in [o['id'] for o in ds(status='phan')['ds']] and a not in [o['id'] for o in ds(status='xong')['ds']] and a in [o['id'] for o in ds(status='Giao thành công')['ds']])
    ok('bỏ hoàn một phần', ghi(a, 'xong')[0] == 200 and ql.get('don/xem', id=a)[1]['muc'] == 'xong')
    # ---------- Hoàn Đổi ----------
    muc = lambda o: ql.get('don/xem', id=o)[1]['muc']
    ok('ghi tay Hoàn Đổi', ghi(a, 'doi')[0] == 200 and [o['id'] for o in ds(status='doi')['ds']] == [a] and khop(ds()))
    ghi(a, 'xong')
    g, e = t.don(t.khach(s1))[1]['id'], t.don(t.khach(s1))[1]['id']  # đơn đổi có thể đứng tên khách khác: sổ vẫn phải tính lại đơn gốc
    t.giao(g)
    truoc, thu = dem(), ds()['tinh']
    t.sql("UPDATE orders SET loai='Đổi', goc_id=? WHERE id=?", g, e)
    d = ds()
    ok('có đơn đổi thì đơn gốc sang Hoàn Đổi, đơn đổi vẫn theo chặng của nó', (muc(g), muc(e)) == ('doi', 'cho') and d['muc']['doi'] == truoc['doi'] + 1 and d['muc']['xong'] == truoc['xong'] - 1 and d['muc']['cho'] == truoc['cho'] and khop(d), (truoc, d['muc']))
    ok('doanh thu không đổi vì mục mới', d['tinh']['doanh_thu'] == thu['doanh_thu'], (thu, d['tinh']))
    ok('đang có đơn đổi thì không ghi tay về Đã nhận, không ghi nửa chừng', ghi(g, 'phan')[0] == 409 and muc(g) == 'doi' and t.sql('SELECT buoc_giao FROM orders WHERE id=?', g)[0][0] == '')
    ok('ghi về đúng mục mặc định cũng báo thật, không nói đã ghi mà đơn vẫn ở Hoàn Đổi', ghi(g, 'xong')[0] == 409 and muc(g) == 'doi', ghi(g, 'xong'))
    t.sql("UPDATE orders SET status='Hoàn hàng' WHERE id=?", g)
    ok('trả cả đơn để đổi: vẫn Hoàn Đổi, tổng khớp', muc(g) == 'doi' and [o['id'] for o in ds(status='doi')['ds']] == [g] and khop(ds()), ds()['muc'])
    t.sql("UPDATE orders SET status='Hủy đơn' WHERE id=?", e)
    d = ds()
    ok('hủy đơn đổi: đơn gốc về lại Đã hoàn', muc(g) == 'hoan' and d['muc']['doi'] == 0 and khop(d), d['muc'])
    t.giao(b, st='Hủy đơn', reason='đổi ý')
    t.giao(c, st='Đang giao')
    t.giao(c, st='Hoàn hàng', reason='bom')
    d = ds()
    ok('hủy và hoàn vào đúng mục', b in [o['id'] for o in ds(status='huy')['ds']] and c in [o['id'] for o in ds(status='hoan')['ds']] and khop(d), d['muc'])
    ok('chọn cả danh sách đang lọc theo mục', {o['id'] for o in ds(status='hoan', chi_id=1)['ds']} == {o['id'] for o in ds(status='hoan', moi_trang=200)['ds']})
    ok('mục lạ báo lỗi', ql.get('don', status='abc')[0] == 400)
    tu_pos(t)
