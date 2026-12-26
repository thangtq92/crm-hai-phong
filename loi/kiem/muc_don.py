"""Mục trạng thái ở màn Đơn hàng: mỗi đơn đúng một mục, tổng bằng Tất cả, ghi tay chặng giao khi không nối POS Cake."""


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    from crm import muc_don
    ds = lambda m=ql, **q: m.get('don', **q)[1]
    khop = lambda d: sum(d['muc'].values()) == sum(d['dem'].values()) and all(sum(d['muc'][m] for m, g in muc_don.MUC.items() if g == s) == n for s, n in d['dem'].items())
    a, b, c = (t.don(t.khach(s1))[1]['id'] for _ in range(3))
    d = ds()
    ok('đủ chín mục đúng thứ tự', [muc_don.TEN[m] for m in d['muc']] == ['Chờ chuyển hàng', 'Đang vận chuyển', 'Đang giao hàng', 'Đã nhận', 'Kiện vấn đề', 'Đang chuyển hoàn', 'Hoàn 1 phần', 'Đã hoàn', 'Đã hủy'], list(d['muc']))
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
    t.giao(b, st='Hủy đơn', reason='đổi ý')
    t.giao(c, st='Đang giao')
    t.giao(c, st='Hoàn hàng', reason='bom')
    d = ds()
    ok('hủy và hoàn vào đúng mục', b in [o['id'] for o in ds(status='huy')['ds']] and c in [o['id'] for o in ds(status='hoan')['ds']] and khop(d), d['muc'])
    ok('chọn cả danh sách đang lọc theo mục', {o['id'] for o in ds(status='hoan', chi_id=1)['ds']} == {o['id'] for o in ds(status='hoan', moi_trang=200)['ds']})
    ok('mục lạ báo lỗi', ql.get('don', status='abc')[0] == 400)
