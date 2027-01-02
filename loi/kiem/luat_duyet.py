"""Các luật tính chủ dự án duyệt ngày 02/01/2027, phía dự án: một luật thì mọi màn ra cùng một số.

YC-205 tỷ lệ hoàn, hủy trên đơn tạo trong kỳ. YC-210 số của nhân viên theo người bán đơn."""
from .toan_canh import goi


def kiem(t):
    ng = lambda n: t.sql("SELECT date('now','localtime',?)", f'{n:+d} day')[0][0]  # noqa: E731
    tao(t, ng)
    nguoi_ban(t, ng)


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


def nguoi_ban(t, ng):
    """YC-210: khách đổi người phụ trách thì số của người đã bán đơn không đổi."""
    ok, ql, s1, s2, c = t.ok, t.ql, t.s1, t.s2, t.khach()
    ky = dict(tu=ng(-6), den=ng(0))

    def so(m, i):
        """Số của một nhân viên ở từng màn: tiền bán, số đơn và tiền chưa thu, số món 14 ngày."""
        d, r = m.get('dashboard', **ky)[1], m.get('bao_cao/doanh_so', **ky)[1]
        don = m.get('don', hinh=1, **ky)[1]
        sp = m.get('san_pham', hinh=1)[1]['hinh']
        cua = next((n for n in ql.get('bao_cao/nhan_su', **ky)[1]['ds'] if n['id'] == i), dict(doanh_thu=0))
        return dict(tien={k: v for k, v in dict(dashboard=d['nay']['tong']['doanh_thu'], doanh_so=r['tong']['nay']['doanh_thu'], don=don['tinh']['doanh_thu'], cot_don=sum(n['tien'] for n in don['hinh']['ngay']), nhan_su=cua['doanh_thu']).items()},
                    chua_thu=dict(dashboard=(d['can']['chua_thu'], d['can']['tien_chua_thu']), doanh_so=(r['no']['so'], r['no']['tien'])),
                    mon=dict(san_pham=sp['tong'], bao_cao=ql.get('bao_cao/san_pham', owner=i, tu=ng(-13), den=ng(0))[1]['tong']['nay']['mon']))
    truoc = so(s1, t.id1), so(s2, t.id2)
    o = dat_don(t, c, 400000, ng(-1), 'Giao thành công', ng(0))
    t.sql("INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,'goi',3,0)", o)
    t.sql('UPDATE customers SET owner_id=? WHERE id=?', t.id2, c)
    a, b = so(s1, t.id1), so(s2, t.id2)
    them = lambda m, cu, nhom: {k: m[nhom][k] - cu[nhom][k] for k in m[nhom]}  # noqa: E731
    ok('YC-210: tiền bán của người bán ra một số ở Dashboard, Doanh số, Đơn hàng, Nhân sự', set(them(a, truoc[0], 'tien').values()) == {400000} and set(them(b, truoc[1], 'tien').values()) == {0}, (a['tien'], b['tien']))
    ok('YC-210: đơn chưa thu ở Dashboard bằng báo cáo Doanh số, theo người bán', len(set(a['chua_thu'].values())) == len(set(b['chua_thu'].values())) == 1 and a['chua_thu']['dashboard'][0] == truoc[0]['chua_thu']['dashboard'][0] + 1
       and b['chua_thu'] == truoc[1]['chua_thu'], (a['chua_thu'], b['chua_thu']))
    ok('YC-210: biểu đồ Sản phẩm bằng báo cáo Sản phẩm, theo người bán', len(set(a['mon'].values())) == 1 and them(a, truoc[0], 'mon')['san_pham'] == 3 and b['mon'] == truoc[1]['mon'], (a['mon'], b['mon']))
    ds = s1.get('don', **ky)[1]['ds']
    ok('YC-210: quyền xem không đổi, người bán cũ không thấy đơn của khách đã chuyển', o not in [d['id'] for d in ds] and s1.get('don/xem', id=o)[0] in (403, 404) and o in [d['id'] for d in s2.get('don', **ky)[1]['ds']], ds)
