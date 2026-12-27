"""Gieo dữ liệu bịa cho nhóm bài Đơn và kho: hàng hoàn, tồn kho, combo, khuyến mại, đơn đẩy sang POS Cake.
Dự án mẫu 2 nhận phần POS nhưng kết nối để TẮT, không có khóa, nên máy mẫu không gọi ra ngoài. Chỉ chèn thêm, không xóa gì."""
import datetime as dt
import json
import os
import sqlite3

NAY = dt.datetime.now()
SHOP = 'mau'
MAU, SIZE = ('Xanh', 'Đen', 'Hồng', 'Be'), ('S', 'M', 'L', 'XL')
GIA = {'MAU01': 359000, 'MAU02': 329000, 'MAU03': 389000, 'MAU04': 200000, 'MAU05': 419000}


def luc(ngay, gio='09:15:00'):
    return (NAY + dt.timedelta(days=ngay)).strftime('%Y-%m-%d') + 'T' + gio


def them(c, bang, **cot):
    return c.execute(f"INSERT OR IGNORE INTO {bang}({','.join(cot)}) VALUES({','.join('?' * len(cot))})", list(cot.values())).lastrowid


def cai(c, khoa, d):
    c.execute('INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)', ('nguon_' + khoa, json.dumps(d, ensure_ascii=False)))


def ton(c):
    for k, t in (('k1', 'Kho chính'), ('k2', 'Kho cửa hàng')):
        them(c, 'pos_kho', id=k, ten=t)
    for i, ma in enumerate(GIA):
        for j, m in enumerate(MAU):
            for n, s in enumerate(SIZE):
                bt = f'{ma}-{j}{n}'
                them(c, 'pos_bt', id=bt, sp='sp' + ma, ma=f'{ma}-{m}-{s}', ma_sp=ma, ten=f'Mẫu áo 0{i + 1}', mau=m, size=s)
                them(c, 'sp_ngoai', nguon='pancake', ma_ngoai=bt, ma=ma, ten=f'Mẫu áo 0{i + 1}')
                so = (7 * i + 5 * j + 3 * n) % 9 + 6
                if ma == 'MAU02' and j == 1:
                    so = (0, -3, 2, 0)[n]  # hết, nợ khách, sắp hết
                if ma == 'MAU04':
                    so = 0 if n else -1
                ve = 2 if (ma, j) in (('MAU02', 1), ('MAU01', 2)) and n < 2 else 0
                them(c, 'pos_ton', bt=bt, kho='k1', ban=so, that=max(so, 0) + 1, ve=ve, giao=1, cho=max(-so, 0), sap=int(0 < so <= 5))
                if ma in ('MAU01', 'MAU03'):
                    them(c, 'pos_ton', bt=bt, kho='k2', ban=n + 1, that=n + 1)


def don(c, khach, ma, mau, size, sl, ngay, tt='Đang giao', **pos):
    ten, sdt, nv = c.execute('SELECT name,phone,owner_id FROM customers WHERE id=?', (khach,)).fetchone()
    so, tien, tao = ma[-2:], GIA[ma] * sl, luc(ngay, f'{9 + khach % 8:02d}:{khach * 7 % 60:02d}:00')
    ma_pos = f'{9000 + khach}'
    o = them(c, 'orders', customer_id=khach, user_id=nv, so_luong=sl, hang=f'Mẫu áo {so} {mau} {size} x{sl}', nguon='pancake', ma_ngoai=ma_pos, ma_vd=f'VDMAU{khach:04d}', subtotal=tien, total=tien,
             receiver=ten, phone=sdt, address='Địa chỉ mẫu', pay='COD', eta=luc(ngay + 3)[:10], status=tt, created=tao, created_by=nv, van_chuyen='Hãng giao mẫu', page='Page mẫu 1', cua_hang='Cửa hàng mẫu')
    them(c, 'don_dong', order_id=o, ma=ma, mau_sac=mau, size=size, so_luong=sl, gia=GIA[ma])
    them(c, 'nguon_don', nguon='pancake', shop=SHOP, ma_ngoai=ma_pos, order_id=o, so=ma_pos)
    them(c, 'don_pos', order_id=o, shop=SHOP, ma=ma_pos, kho_id='k1', kho='Kho chính', page='Page mẫu 1', gui_luc=luc(ngay + 1, '16:20:00'), **pos)
    return o


def hoan(c):
    ta = dict(buu_ta='Bưu tá mẫu', buu_ta_sdt='0000200001')
    for k, ma, m, s, sl, ngay, lan, ly in ((4, 'MAU03', 'Đen', 'L', 2, -6, 3, 'Khách không nghe máy'), (5, 'MAU01', 'Xanh', 'M', 1, -5, 2, 'Khách hẹn giao lại'), (8, 'MAU05', 'Be', 'XL', 1, -4, 1, 'Không liên lạc được'),
                                           (9, 'MAU02', 'Hồng', 'S', 2, -4, 1, 'Sai địa chỉ giao'), (10, 'MAU01', 'Đen', 'L', 1, -3, 1, 'Khách không nghe máy')):
        don(c, k, ma, m, s, sl, ngay, tt_goc=2, loi_giao=luc(-lan, '15:40:00'), lan_giao=lan, hut_luc=luc(-1, '15:40:00'), hut_ly_do=ly, hang_luc=luc(-1, '15:40:00'), hang_chu='Giao chưa thành công', **ta)
    don(c, 11, 'MAU03', 'Be', 'M', 1, -5, tt_goc=2, loi_giao=luc(-2, '14:20:00'), lan_giao=2, giao_lai=1, hang_luc=luc(0, '08:10:00'), hang_chu='Đang giao lại', **ta)
    for k, ma, m, s, ngay, ve in ((13, 'MAU01', 'Hồng', 'M', -20, -13), (14, 'MAU05', 'Xanh', 'L', -10, -4), (15, 'MAU02', 'Đen', 'S', -8, -2)):
        if c.execute('SELECT 1 FROM customers WHERE id=?', (k,)).fetchone():
            don(c, k, ma, m, s, 1, ngay, tt_goc=4, lan_giao=3, loi_giao=luc(ve - 1, '10:05:00'), hut_ly_do='Khách không nhận hàng', ve_luc=luc(ve, '10:05:00'), hang_luc=luc(ve, '10:05:00'), hang_chu='Đang chuyển hoàn')
    ly = ('Khách đổi ý', 'Không liên lạc được', 'Khách hẹn nhiều lần')
    for i, (o, ngay) in enumerate(c.execute("SELECT id, closed_at FROM orders WHERE status='Hoàn hàng' ORDER BY id").fetchall()):
        them(c, 'don_pos', order_id=o, shop=SHOP, ma=f'h{o}', tt_goc=5, kho_id='k1', kho='Kho chính', page='Page mẫu 1', ly_do_hoan=ly[i % 3], hoan_luc=ngay, lan_giao=3)
    for i, (tt, ngay, l) in enumerate(((0, -1, 'Đổi size'), (1, -3, 'Hàng lỗi đường may'), (2, -2, 'Đổi màu'))):
        them(c, 'pos_phieu_tra', shop=SHOP, ma=f'p{i}', so=f'PT{101 + i}', tt=tt, ten=f'Khách mẫu 0{20 + i}', sdt=f'00001000{20 + i}', ly_do=l, hang=json.dumps([dict(ten='Mẫu áo 01', mau_sac='Xanh', size='M', so_luong=1)], ensure_ascii=False), so_mon=1, tien=359000, tao=luc(ngay), cap_nhat=luc(ngay))
    # Vận đơn của màn Hàng hoàn nạp từ tệp
    for i, (k, ma, tt, ngay, goi, ghi) in enumerate(((20, 'MAU05', 'Đang chuyển hoàn', -1, '', ''), (21, 'MAU03', 'Kiện vấn đề', -1, '', ''), (22, 'MAU01', 'Giao không thành công', -2, '', ''), (23, 'MAU02', 'Đang chuyển hoàn', -2, 'Không nghe máy', 'Gọi lại sau 18 giờ'),
                                                     (24, 'MAU01', 'Kiện vấn đề', -3, 'Đã gọi, giao lại', 'Khách nhận sáng mai'), (25, 'MAU04', 'Đang chuyển hoàn', -4, 'Khách không nhận', 'Khách đã mua chỗ khác'))):
        them(c, 'van_don', ma_vd=f'VDHOAN{i + 1:03d}', ngay=luc(ngay)[:10], noi_dung=f'{ma} x1', san_pham=f'Mẫu áo {ma[-2:]}', ma=ma, tinh='Tỉnh mẫu', cod=GIA[ma], cuoc=25000, tt_goc=tt, tt='Đang hoàn', page='Page mẫu 1', tk='TK mẫu 1',
             customer_id=k, cuu_tt=goi, cuu_ghi=ghi, cuu_boi=2 if goi else None, cuu_luc=luc(0, '08:45:00') if goi else '')


def uu_dai(c):
    nay, chung = luc(-10), dict(created=luc(-10), created_by=1)
    j = lambda d: json.dumps(d, ensure_ascii=False)
    for r in (dict(loai='combo', ten='Combo 2 áo cùng mẫu', kieu='gia', gia_tri=650000, dong=j({'MAU01': 2})),
              dict(loai='combo', ten='Combo 3 áo khác mẫu', kieu='tien', gia_tri=120000, dong=j({'MAU01': 1, 'MAU02': 1, 'MAU03': 1})),
              dict(loai='combo', ten='Combo cuối năm', kieu='pt', gia_tri=10, dong=j({'MAU04': 1, 'MAU05': 1}), tu=luc(3)[:10], den=luc(20)[:10]),
              dict(loai='km', ten='Miễn phí giao đơn từ 700.000đ', kieu='ship', tu_tien=700000, cong=1),
              dict(loai='km', ten='Giảm 5% cho khách mua lại', kieu='pt', gia_tri=5, toi_da=50000, khach='cu', tu=nay[:10], den=luc(12)[:10]),
              dict(loai='km', ten='Giảm 30.000đ khi mua từ 3 món', kieu='tien', gia_tri=30000, tu_mon=3, bat=0)):
        them(c, 'uu_dai', **r, **chung)


def day(c):
    ds = [r[0] for r in c.execute("SELECT id FROM orders WHERE status='Chờ giao' ORDER BY id DESC LIMIT 5")]
    loi = (('loi', 'Địa chỉ giao chưa đủ phường, xã', 1, ''), ('loi', 'POS Cake có đơn trông giống hệt đơn này', 1, 'x|9120'), ('cho', '', 0, ''), ('cho', '', 0, ''), ('loi', 'Mẫu áo 02 Hồng S chưa khớp với POS Cake', 2, ''))
    for i, (o, (tt, chu, lan, giong)) in enumerate(zip(ds, loi)):
        them(c, 'pos_day', order_id=o, viec='tao', tt=tt, loi=chu, lan=lan, giong=giong, luc=luc(0, f'0{8 - i % 2}:{50 - 7 * i}:00'))


def gieo(du_lieu):
    c = sqlite3.connect(os.path.join(du_lieu, 'msmile', 'crm.db'))
    gan = (NAY - dt.timedelta(minutes=6)).strftime('%Y-%m-%dT%H:%M:%S')
    cai(c, 'pancake', dict(bat=False, shop=SHOP, ten_shop='Cửa hàng mẫu', tu_ngay=luc(-60)[:10]))
    cai(c, 'pancake_kho', dict(shop=SHOP, luc=gan))
    for lam in (ton, day, hoan, uu_dai):
        lam(c)
    c.commit()
    c.close()
    # Dự án mẫu: vài khách đang chờ giao từng hoàn hàng ở nơi khác
    c = sqlite3.connect(os.path.join(du_lieu, 'an-cung', 'crm.db'))
    ds = [r[0] for r in c.execute("SELECT DISTINCT c.phone FROM orders o JOIN customers c ON c.id=o.customer_id WHERE o.status='Chờ giao' ORDER BY o.id")]
    for sdt, (nhan, tra, canh) in zip(ds, ((2, 4, 0), (3, 2, 0), (1, 3, 1))):
        them(c, 'pos_sdt', sdt=sdt, nhan=nhan, hoan=tra, canh_bao=canh, cap_nhat=gan, gop=1)
    c.commit()
    c.close()
