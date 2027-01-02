"""Danh sách đơn: số đếm, dải số theo bộ lọc, phân trang, đơn của một khách, quyền."""
import datetime as dt
import os
import re


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    lay = lambda m=ql, **q: m.get('don', **q)[1]
    # sale1: a chờ giao COD trễ hẹn 969.000; b đang giao chuyển khoản trễ hẹn 350.000; c đã giao COD chưa thu 969.000; d đã giao COD đã thu 640.000; e hủy 969.000
    # sale2: f chờ giao chuyển khoản, chưa tới hẹn 299.000
    a, b, c, d, e, f = (t.khach(name=n) for n in ('An Bình', 'Bảo', 'Cúc', 'Dung', 'Én', 'Phượng'))
    ql.post('khach/giao', ids=[f], owner_id=t.id2)
    oa, ob, oc, od, oe = t.don(a)[1]['id'], t.don(b, goi=1, xa=0, xit=0, pay='Chuyển khoản')[1]['id'], t.don(c)[1]['id'], t.don(d, xit=0, ship=0)[1]['id'], t.don(e)[1]['id']
    of = t.don(f, s2, goi=0, xa=0, ship=0, pay='Chuyển khoản')[1]['id']
    t.giao(ob, st='Đang giao')
    t.giao(oc)
    t.giao(od)
    s1.post('don/thu_tien', id=od)
    t.giao(oe, st='Hủy đơn', reason='đổi ý')
    t.sql('UPDATE orders SET eta=? WHERE id=?', ng(-2), oa)
    t.sql('UPDATE orders SET eta=? WHERE id=?', ng(-5), ob)
    t.sql('UPDATE orders SET eta=? WHERE id IN(?,?)', ng(-9), oc, oe)  # đã xong thì không tính trễ

    x = lay()
    ok('tất cả: số đơn, tổng tiền trừ đơn hủy', (x['tong'], x['tien']) == (6, 969000 * 2 + 350000 + 640000 + 299000), x)
    ok('trễ hẹn, chưa thu', (x['tre'], x['chua_thu'], x['tien_chua_thu']) == (2, 3, 350000 + 969000 + 299000), x)
    ok('đếm theo trạng thái', x['dem'] == {'Chờ giao': 2, 'Đang giao': 1, 'Giao thành công': 2, 'Hủy đơn': 1, 'Hoàn hàng': 0}, x['dem'])
    ket = lambda d: (sum(r['so'] for r in d['hinh']['ket']), sum(r['tre'] for r in d['hinh']['ket']))
    h = lay(hinh=1)
    ok('phần hình: đơn chưa xong, trễ hẹn, tiền hôm nay khớp danh sách', 'hinh' not in x and ket(h) == (3, h['can_lam']['tre']) == (3, 2) and len(h['hinh']['ngay']) == 14 and sum(r['tien'] for r in h['hinh']['ngay']) == h['tinh']['doanh_thu'] and sum(r['so'] for r in h['hinh']['ngay']) == h['tinh']['so_don'], h.get('hinh'))
    ok('phần hình: từng chặng bằng số đơn bấm vào sẽ thấy', all(lay(status=r['muc'])['tong'] == r['so'] for r in h['hinh']['ket']), h['hinh']['ket'])
    ok('phần hình: sale chỉ thấy phần khách của mình, quản lý lọc nhân viên thì theo người đó', ket(lay(s1, hinh=1)) == (2, 2) and ket(lay(s2, hinh=1)) == ket(lay(owner=t.id2, hinh=1)) == (1, 0) and sum(r['tien'] for r in lay(s2, hinh=1)['hinh']['ngay']) == 299000)
    kenh = [k for k in x['loc_moi']['kenh'] if k['so']]
    ok('đơn đến từ đâu: số đơn bỏ đơn hủy như tiền, số trên ô lọc vẫn là số dòng', sum(k['so'] for k in kenh) == 6 and (sum(k.get('so_don', k['so']) for k in kenh), sum(k['tien'] for k in kenh)) == (5, x['tien']) == (x['tinh']['so_don'], x['tinh']['doanh_thu']), kenh)
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'don.js'), encoding='utf-8') as g:
        js = g.read()
    hinh = js[js.index('const veHinh'):js.index('const tai = async')]
    ok('thẻ nguồn hiện số đơn cùng cách với tiền, cột 14 ngày ghi rõ không theo nguồn đang lọc', 'so: x.so_don' in hinh and 'fmt.so(x.so)} đơn</small>' not in hinh and 'Cột: 14 ngày gần nhất, mọi nguồn' in hinh)
    ok('chú thích của người bán nói đúng doanh thu theo đơn bạn bán, danh sách theo khách phụ trách', 'Doanh thu tính theo đơn bạn bán. Danh sách bên dưới là đơn của khách bạn đang phụ trách' in js and "d.tinh_theo === 'ban'" in js)
    x = lay(loc='tre')
    ok('lọc trễ hẹn: trễ lâu nhất trước, tab và tiền theo bộ lọc', [o['id'] for o in x['ds']] == [ob, oa] and x['tien'] == 1319000 and x['dem']['Chờ giao'] == 1 and x['dem']['Giao thành công'] == 0, x)
    ok('đang lọc trễ hẹn vẫn thấy số chưa thu sẽ có khi bấm sang', (x['tre'], x['chua_thu']) == (2, 3), x)
    x = lay(loc='chua_thu', status='Giao thành công')
    ok('chưa thu trong đơn đã giao', [o['id'] for o in x['ds']] == [oc] and (x['tien'], x['chua_thu'], x['tien_chua_thu'], x['tre']) == (969000, 1, 969000, 0), x)
    ok('lọc kèm trạng thái: tab khác vẫn đủ số', x['dem']['Chờ giao'] == 1 and x['dem']['Đang giao'] == 1, x['dem'])
    x = lay(q='an binh')
    ok('tìm không dấu, dải số theo kết quả tìm', [o['id'] for o in x['ds']] == [oa] and (x['tre'], x['chua_thu'], x['tien']) == (1, 0, 969000), x)
    x = lay(owner=t.id2)
    ok('lọc nhân viên', (x['tong'], x['tien'], x['chua_thu'], x['tre']) == (1, 299000, 1, 0), x)
    x = lay(tu=ng(1))
    ok('không có đơn thì mọi số bằng 0', (x['tong'], x['tien'], x['tre'], x['chua_thu'], x['tien_chua_thu'], x['ds']) == (0, 0, 0, 0, 0, []), x)

    x = lay(moi_trang=4, trang=2)
    ok('trang 2', len(x['ds']) == 2 and x['trang'] == 2 and x['tong'] == 6, x)
    ok('các trang không trùng, không sót', {o['id'] for p in (1, 2, 3) for o in lay(moi_trang=2, trang=p)['ds']} == {oa, ob, oc, od, oe, of})
    ok('quá trang cuối thì về trang cuối', (lay(moi_trang=4, trang=99)['trang'], len(lay(moi_trang=4, trang=99)['ds'])) == (2, 2))

    # Quá 500 đơn thì chỉ chọn 500 đơn đầu, nên thứ tự phải đúng như bảng đang xếp
    lech = [q for q in ({}, dict(loc='tre'), *(dict(xep=k, giam=g) for k in ('tien', 'cod', 'so_don', 'di') for g in (0, 1))) if [o['id'] for o in lay(chi_id=1, **q)['ds']] != [o['id'] for o in lay(**q)['ds']]]
    ok('chọn mọi đơn đang lọc: đúng thứ tự đang xếp trên bảng', not lech, lech)
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'don.js'), encoding='utf-8') as g:
        nut = re.search(r"'\[data-ca-loc\]'.*?\n      \}\)\);", g.read(), re.S)
    ok('đổi bộ lọc lúc đang lấy danh sách chọn thì bỏ kết quả cũ', nut and re.search(r'const n = luot.*await api\.get.*if \(n !== luot\) return;.*chonDon\.set', nut[0], re.S), nut and nut[0])

    t.don(a, them_don=True)
    x = lay(khach=a)
    ok('đơn của một khách', x['tong'] == 2 and {o['customer_id'] for o in x['ds']} == {a} and x['khach'] == {'id': a, 'name': 'An Bình', 'dnc': 0}, x['khach'])
    ok('sale khác không xem đơn của khách đó', s2.get('don', khach=a)[0] == 404)
    ok('sale chỉ thấy số của mình', (lay(s2)['tong'], lay(s2)['chua_thu'], lay(s2)['tre']) == (1, 1, 0) and lay(s1)['tong'] == 6)
    ok('sale không lọc sang người khác', lay(s2, owner=t.id1)['tong'] == 1)
    ok('bộ lọc lạ', ql.get('don', loc='x')[0] == 400 and ql.get('don', status='x')[0] == 400)

    ql.post('nhan_vien/luu', name='GĐ', username='giamdoc', role='giam_doc', active=True, password=t.mk)
    t.la.post('login', username='giamdoc', password=t.mk)
    ok('giám đốc xem được, không ghi được', t.la.get('don')[1]['tong'] == 7 and t.la.post('don/thu_tien', id=oc)[0] == 403 and t.la.post('don/trang_thai', id=oa, status='Đang giao')[0] == 403)
