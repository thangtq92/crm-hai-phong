"""Dữ liệu mẫu cho Chia khách cũ và Hoàn hàng: 140 khách cũ chưa giao ai, đủ nhóm; 60 vận đơn đủ trạng thái. CHỈ dùng cho bản thử.
Chạy: python -X utf8 -B du_an/msmile/kiem/mau_cham_khach.py <tệp crm.db của bản thử>. Chạy lại không nhân đôi."""
import datetime as dt
import sqlite3
import sys

HO = ('Nguyễn', 'Trần', 'Lê', 'Phạm', 'Vũ', 'Đỗ', 'Bùi', 'Hoàng')
TEN = ('Thu Hà', 'Ngọc Lan', 'Minh Anh', 'Thanh Mai', 'Kim Oanh', 'Bích Thủy', 'Hồng Nhung', 'Phương Thảo', 'Lan Hương')
nay = dt.date.today()


def ng(n):
    return (nay - dt.timedelta(days=n)).isoformat()


def nap(tep):
    c = sqlite3.connect(tep, timeout=30)
    that = c.execute("SELECT COUNT(*) FROM customers WHERE phone NOT LIKE '0900%' AND phone NOT LIKE '0999%'").fetchone()[0]
    if that > 2000:
        raise SystemExit('Tệp này có nhiều khách thật, không nạp dữ liệu mẫu vào')
    sale = [r[0].split()[-1] for r in c.execute("SELECT name FROM users WHERE active=1 AND role='sale' ORDER BY id")] or ['']
    ma = [r[0] for r in c.execute("SELECT ma FROM san_pham WHERE ma LIKE 'BD%' ORDER BY ma LIMIT 4")] or ['BD901']
    # (số khách, số đơn đã nhận, mua cách đây từ, đến)
    nhom = ((30, 1, 6, 19), (35, 1, 20, 90), (25, 2, 10, 170), (8, 3, 15, 120), (6, 5, 20, 100), (16, 1, 91, 180), (15, 1, 190, 390), (5, 1, 1, 3))
    i = 0
    for so, n, a, b in nhom:
        for j in range(so):
            i += 1
            sdt, cach = f'0999{i:06d}', a + (b - a) * j // max(1, so - 1)
            if c.execute('SELECT 1 FROM customers WHERE phone=?', (sdt,)).fetchone():
                continue
            m, mau, size = ma[i % len(ma)], ('Xanh', 'Đen', 'Đỏ')[i % 3], ('M', 'L', 'XL')[i % 3]
            cid = c.execute("""INSERT INTO customers(name,phone,area,source,status,trong_kho,created,updated,so_don_mua,so_bo,tien_mua,mua_dau,mua_cuoi,hang,size,sale_cu,ma_hay_mua,mau_hay_mua)
                VALUES(?,?,'Hà Nội','Facebook Ads','Đang CSKH',1,?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (f'{HO[i % 8]} {TEN[i % 9]}', sdt, ng(cach), ng(cach), n, n * 2, n * 890000, ng(cach + 40 * (n - 1)), ng(cach), ['', 'Mới', 'Quen', 'Thân thiết', 'VIP'][min(n, 4)], size,
                             sale[i % len(sale)] if i % 3 == 0 else '', m, mau)).lastrowid
            for k in range(n):
                d = ng(cach + 40 * k)
                o = c.execute("""INSERT INTO orders(customer_id,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered,cu)
                    VALUES(?,2,?,890000,890000,'Khách mẫu',?,'Số 1, Hà Nội','COD',?,'Giao thành công',?,?,1)""", (cid, f'{m} {mau} {size} x2', sdt, d, d + 'T00:00:00', d)).lastrowid
                c.execute('INSERT INTO don_dong(order_id,ma,mau_sac,size,so_luong,gia) VALUES(?,?,?,?,2,445000)', (o, m, mau, size))
    A = 'Giao thành công'
    tt = [(A, '', 1)] * 38 + [(A, 'Đã giao 1 phần', 30000)] * 4 + [(A, 'Đã giao 1 phần', .5)] * 3 + [('Ký nhận chuyển hoàn', '', 1)] * 3 + [('Đăng ký chuyển hoàn', '', 1)] * 2 + [('Kiện vấn đề', '', 1)] * 3 + [('Đang giao hàng', '', 1)] * 5 + [('Hủy', '', 1)] * 2
    for i, (t, mp, thu) in enumerate(tt, 1):
        doi, cod = i in (5, 6), 890000 if i % 3 else 575000
        thuc = thu if thu > 1 else int(cod * thu)
        c.execute("""INSERT OR IGNORE INTO van_don(ma_vd,ngay,noi_dung,ma,tinh,cod,thuc_thu,cuoc,tt_goc,tinh_hoan,mot_phan,sdt,ten_nhan,page,tk,customer_id)
            VALUES(?,?,?,?,?,?,?,22000,?,?,?,?,'Khách mẫu',?,?,(SELECT id FROM customers WHERE phone=?))""",
                  (f'MAUVD{i:04d}', ng(i % 9 + 1), f'{ma[i % len(ma)]} Xanh L' + (' THU VỀ BD901 ĐEN L' if doi else ''), ma[i % len(ma)], ('Hà Nội', 'Hồ Chí Minh', 'Đồng Nai')[i % 3], 20000 if doi else cod, 20000 if doi else thuc,
                   t, int((t == A or 'chuyển hoàn' in t) and not doi), mp or 'Tick 1 phần', f'0999{i:06d}', f'Page mẫu {i % 2 + 1}', f'TK mẫu {i % 2 + 1}', f'0999{i:06d}'))
    c.commit()
    print('Khách chưa giao:', c.execute('SELECT COUNT(*) FROM customers WHERE owner_id IS NULL').fetchone()[0], '- vận đơn mẫu:', c.execute("SELECT COUNT(*) FROM van_don WHERE ma_vd LIKE 'MAUVD%'").fetchone()[0])


if __name__ == '__main__':
    nap(sys.argv[1])
