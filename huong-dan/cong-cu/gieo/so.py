"""Dữ liệu bịa cho các bài số liệu và chăm khách: khách cũ chưa giao ai để chia, khách đã mua để khai thác. Chỉ chèn thêm.
Đơn đều đánh dấu đơn cũ (cu=1) nên không cộng vào doanh số của máy mẫu."""
import datetime as dt
import os
import sqlite3

NAY = dt.date.today()
GIA = {'MAU01': 359000, 'MAU02': 329000, 'MAU03': 389000, 'MAU04': 200000, 'MAU05': 419000}
TINH = ('TP. Hồ Chí Minh', 'Hà Nội', 'TP. Đà Nẵng', 'TP. Hải Phòng', 'TP. Cần Thơ')
MAU, SIZE = ('Đen', 'Xanh', 'Hồng', 'Be'), ('S', 'M', 'L', 'XL')


def _ng(lui, gio='T09:20:00'):
    return (NAY - dt.timedelta(lui)).isoformat() + gio


def _chen(c, bang, **d):
    return c.execute(f"INSERT INTO {bang}({','.join(d)}) VALUES({','.join('?' * len(d))})", list(d.values())).lastrowid


def _don(c, kh, ten, sdt, lui, hang, dong, nv=None, tinh='Tỉnh mẫu', **them):
    tien = sum(sl * gia for _, _, _, sl, gia in dong)
    o = _chen(c, 'orders', customer_id=kh, user_id=nv, so_luong=sum(d[3] for d in dong), hang=hang, subtotal=tien, total=tien, receiver=ten, phone=sdt, address=f'Số 1 đường Mẫu, {tinh}', pay='COD',
              eta=_ng(lui)[:10], status='Giao thành công', created=_ng(lui), delivered=_ng(lui), paid_at=_ng(lui), closed_at=_ng(lui), cu=1, **them)
    for ma, mau, size, sl, gia in dong:
        _chen(c, 'don_dong', order_id=o, ma=ma, mau_sac=mau, size=size, so_luong=sl, gia=gia)
    return tien


def chia(c):
    """Khách cũ chưa ai phụ trách, đủ các nhóm; một đợt đã chia hôm trước."""
    if c.execute("SELECT 1 FROM customers WHERE phone='0000000811'").fetchone():
        return
    lan_mua = [[6 + i % 12] for i in range(9)] + [[24 + 3 * i % 34] for i in range(16)] + [[15 + 5 * i, 70 + 4 * i] + ([130 + i] if i % 3 == 0 else []) for i in range(14)] + \
              [[80 + 6 * i] for i in range(15)] + [[190 + 9 * i] for i in range(10)] + [[] for _ in range(8)]
    for i, mua in enumerate(lan_mua):
        ten, sdt, tinh = f'Khách mẫu {811 + i}', f'0000000{811 + i}', TINH[i % len(TINH)]
        kh = _chen(c, 'customers', name=ten, phone=sdt, area=tinh, source='Facebook Ads', status='Đang CSKH' if mua else 'Đã liên hệ', created=_ng(max(mua, default=40) + 2), updated=_ng(20))
        for k, lui in enumerate(mua):
            sl = 1 + (i + k) % 3
            _don(c, kh, ten, sdt, lui, f'Sản phẩm A x{sl}', [('SP01', '', '', sl, 250000)], tinh=tinh)
    d = _chen(c, 'chia_dot', luc=_ng(6, 'T08:40:00'), user_id=1, moi_ngay=10, tu=_ng(6)[:10], den=_ng(5)[:10])
    for nv in (2, 3):
        for k, (kh,) in enumerate(c.execute("SELECT id FROM customers WHERE owner_id=? AND status='Đang CSKH' ORDER BY id DESC LIMIT 20", (nv,)).fetchall()):
            _chen(c, 'chia_khach', dot=d, customer_id=kh, owner_id=nv, nhom='keo' if k % 3 else 'quen', ngay=_ng(6 - k // 10)[:10])


def khai_thac(c):
    """Khách đã mua đủ bốn nhóm, có mẫu, màu, size; hai mẫu vừa có hàng về."""
    if c.execute("SELECT 1 FROM customers WHERE phone='0000100311'").fetchone():
        return
    ma = list(GIA)
    for i in range(72):
        so = (1, 1, 1, 2, 1, 3, 1, 2, 5)[i % 9]
        cuoi = (9, 26, 14, 38, 52, 45, 71, 110, 33, 64, 150, 220)[i % 12] + i % 7
        ten, sdt = f'Khách mẫu {311 + i}', f'0000100{311 + i}'
        size, nv = SIZE[(i * 3 + i // 5) % 4], 2 + i % 2
        kh = _chen(c, 'customers', name=ten, phone=sdt, area='Tỉnh mẫu', source='Facebook Ads', status='Giao hàng thành công', owner_id=nv, created=_ng(cuoi + 45 * so), updated=_ng(cuoi), size=size,
                   page=f'Page mẫu {1 + i % 2}')
        tien, bo, cac_ma, cac_mau, ngay = 0, 0, [], [], []
        for k in range(so):
            m, mau, sl, lui = ma[(i + 2 * k) % 5], MAU[(i // 2 + k * (i % 2)) % 4], 1 + (i + k) % 2, cuoi + 38 * k
            tien += _don(c, kh, ten, sdt, lui, f'Mẫu áo {m[-2:]} {mau} {size} x{sl}', [(m, mau, size, sl, GIA[m])], nv, page=f'Page mẫu {1 + i % 2}')
            bo += sl
            cac_ma += [m]
            cac_mau += [mau]
            ngay += [_ng(lui)[:10]]
        c.execute('UPDATE customers SET so_don_mua=?,so_bo=?,tien_mua=?,mua_dau=?,mua_cuoi=?,ma_hay_mua=?,mau_hay_mua=?,hang=? WHERE id=?',
                  (so, bo, tien, ngay[-1], ngay[0], ', '.join(dict.fromkeys(cac_ma[:3])), ', '.join(dict.fromkeys(cac_mau[:3])), ['Mới', 'Quen', 'Thân thiết', 'VIP'][min(so, 4) - 1], kh))
    for m, lui in (('MAU03', 1), ('MAU05', 3)):
        c.execute("UPDATE san_pham SET ngay_ve=? WHERE ma=? AND ngay_ve=''", (_ng(lui)[:10], m))


def gieo(du_lieu):
    for ma, ham in (('an-cung', chia), ('msmile', khai_thac)):
        tep = os.path.join(du_lieu, ma, 'crm.db')
        if os.path.exists(tep):
            c = sqlite3.connect(tep, timeout=20)
            with c:
                ham(c)
            c.close()
