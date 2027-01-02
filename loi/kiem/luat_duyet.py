"""Các luật tính chủ dự án duyệt ngày 02/01/2027, phía dự án: một luật thì mọi màn ra cùng một số.

YC-205 tỷ lệ hoàn, hủy trên đơn tạo trong kỳ."""
from .toan_canh import goi


def kiem(t):
    ng = lambda n: t.sql("SELECT date('now','localtime',?)", f'{n:+d} day')[0][0]  # noqa: E731
    tao(t, ng)


def dat_don(t, kh, tien, ngay, tt='Chờ giao', xong=None, nv=0, **k):
    """Một đơn viết thẳng vào kho thử, qua dấu của sổ nên các màn đọc được ngay."""
    o = dict(customer_id=kh, user_id=nv or t.id1, loai='Bán', so_luong=1, hang='x', subtotal=tien, total=tien, receiver='A', phone='0900000000', address='x', pay='COD', eta=ngay, status=tt,
             created=ngay + 'T08:00:00', closed_at='' if xong is None else xong + 'T07:00:00', delivered=xong if tt == 'Giao thành công' else '', cu=0) | k
    t.sql(f"INSERT INTO orders({','.join(o)}) VALUES({','.join('?' * len(o))})", *o.values())
    return t.sql('SELECT MAX(id) FROM orders')[0][0]


def tao(t, ng):
    """YC-205."""
    ok, ql, a, b = t.ok, t.ql, t.khach(), t.khach()
    ky = dict(tu=ng(-6), den=ng(0))
    dat_don(t, a, 500000, ng(-3), 'Giao thành công', ng(-1))
    dat_don(t, a, 300000, ng(-2))
    dat_don(t, b, 200000, ng(-2), 'Hủy đơn', ng(-1))
    dat_don(t, b, 110000, ng(-20), 'Hoàn hàng', ng(-1))   # lên từ kỳ trước, hoàn trong kỳ này: không thuộc lô đơn này
    dat_don(t, b, 120000, ng(-21), 'Hoàn hàng', ng(-2))
    dat_don(t, b, 50000, ng(-2), 'Hoàn hàng', ng(-1), loai='Đổi')
    nay = goi(t, ['/noi-bo/toan-canh', dict(ky, ttu=ng(-13), tden=ng(-7))])[0]['nay']
    bang, tong = ql.get('dashboard', **ky)[1]['nay']['tong'], ql.get('bao_cao', **ky)[1]['tong']
    don, tra = ql.get('don', **ky)[1]['tinh'], ql.get('bao_cao/doanh_so', **ky)[1]['tra']
    so = dict(tong_quan=(nay['hoan'] + nay['huy'], nay['don']), dashboard=(bang['hoan_huy'], bang['so_don']), bao_cao=(tong['hoan_huy'], tong['so_don']),
              don=(don['huy'] + don['hoan'], don['so_don']), doanh_so=(sum(r['hoan_huy'] for r in tra), sum(r['so_don'] for r in tra)))
    ok('YC-205: Tổng quan, Dashboard, Báo cáo, Đơn hàng, Doanh số cùng ra 1 đơn hủy trên 3 đơn lên trong kỳ', set(so.values()) == {(1, 2)}, so)
    ok('YC-205: tách hủy và hoàn đúng, tiền hoàn vẫn theo ngày hoàn', (nay['huy'], nay['hoan'], nay['tien_huy'], nay['tien_hoan']) == (1, 0, 200000, 280000), nay)
