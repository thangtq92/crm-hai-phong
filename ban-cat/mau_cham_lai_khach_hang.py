"""Dữ liệu giả lập cho báo cáo Chăm lại khách hàng của An Cung: khách, đơn, dòng đơn trải đủ nhiều tháng tới hôm nay.

Chạy: python -X utf8 -B mau_cham_lai_khach_hang.py <đường dẫn crm.db>
Dùng lại: from mau_cham_lai_khach_hang import tao; tao(db)

Chỉ ghi vào CSDL trống khách (đã mở bằng CRM một lần cho đủ bảng). Có khách thật, có khách mẫu cũ, hoặc đang nối POS thì từ chối.
Khách mang mau=1, SĐT 000000xxxx, tên có "(mẫu)" nên nút Xóa dữ liệu mẫu trong CRM dọn sạch.
Không nằm trong loi/kiem/ vì kiem_tra.py coi mọi tệp .py ở đó là bài kiểm.
"""
import datetime as dt
import json
import math
import os
import random
import sqlite3
import sys

SP = {'goi': ('Dầu gội', 'gội', 320000), 'xa': ('Dầu xả', 'xả', 320000), 'xit': ('Xịt dưỡng', 'xịt', 299000)}
G, X, T = ('goi',), ('xa',), ('xit',)
GX, GT, B3 = ('goi', 'xa'), ('goi', 'xit'), ('goi', 'xa', 'xit')

# Đơn đầu: (tỷ lệ, khả năng sẽ mua lần hai). Các hệ số nhân bên dưới tạo khác biệt giữa các nhóm khách
DAU = {G: (.42, .235), GX: (.25, .32), GT: (.13, .37), B3: (.20, .47)}
NGUON = {'Facebook Ads': (.44, 1.0), 'TikTok': (.24, .68), 'Zalo': (.13, 1.32), 'Giới thiệu': (.09, 1.45), 'Website': (.07, 1.05), 'Khác': (.03, .95)}
TINH = {'Hà Nội': (.20, 1.10), 'Hải Phòng': (.15, 1.12), 'TP.HCM': (.15, .92), 'Quảng Ninh': (.07, 1.05), 'Bắc Ninh': (.07, 1.0), 'Nghệ An': (.07, .95),
        'Thanh Hóa': (.07, .95), 'Đà Nẵng': (.06, 1.0), 'Đồng Nai': (.05, .88), 'Hưng Yên': (.04, 1.0), 'Cần Thơ': (.04, .90), 'Lâm Đồng': (.03, 1.0)}
SALE = [('Hà Vy', 1.10), ('Minh Thư', 1.0), ('Quốc Bảo', .92), ('Ngọc Diệp', 1.05), ('Đức Anh', .93)]
# Lần sau mua gì, theo lần trước
TIEP = {G: {G: .38, GX: .24, GT: .15, X: .13, T: .05, B3: .05}, GX: {GX: .42, G: .20, B3: .18, X: .10, T: .10},
        GT: {GT: .42, G: .22, B3: .18, T: .10, X: .08}, B3: {B3: .45, GX: .20, G: .15, GT: .12, T: .08},
        X: {GX: .45, G: .35, X: .20}, T: {GT: .40, G: .30, T: .20, B3: .10}}
HE_CU, HE_MOI, HE_KM = .86, 1.34, .52  # đợt cũ; đợt trong khoảng 6 tháng gần đây (chăm lại tốt hơn); đợt khuyến mãi lớn

HO = ['Nguyễn', 'Trần', 'Lê', 'Phạm', 'Hoàng', 'Vũ', 'Đặng', 'Bùi', 'Đỗ', 'Ngô', 'Dương', 'Lý', 'Phan', 'Đinh', 'Mai']
DEM_NU, DEM_NAM = ['Thị', 'Thu', 'Ngọc', 'Thanh', 'Kim', 'Bích', 'Diệu', 'Khánh', 'Mỹ'], ['Văn', 'Đức', 'Quang', 'Hữu', 'Minh', 'Tiến']
TEN_NU = ['Hoa', 'Lan', 'Hương', 'Trang', 'Mai', 'Nga', 'Yến', 'Oanh', 'Thảo', 'Hiền', 'Nhung', 'Loan', 'Phượng', 'Vân', 'Quyên', 'Linh', 'Hạnh', 'Thúy']
TEN_NAM = ['Hùng', 'Dũng', 'Tuấn', 'Long', 'Sơn', 'Hải', 'Nam', 'Phong', 'Thành', 'Kiên']


class TuChoi(Exception):
    """CSDL không phải chỗ để tạo dữ liệu giả lập."""


def _kiem(db):
    def dem(cau):
        return db.execute(cau).fetchone()[0]

    cot = {b: {r[1] for r in db.execute(f'PRAGMA table_info({b})')} for b in ('customers', 'orders', 'don_dong', 'users', 'san_pham')}
    if not all(cot.values()) or not {'mau', 'hair', 'scalp_ok'} <= cot['customers']:
        raise TuChoi('CSDL chưa đủ bảng của CRM An Cung. Mở bằng CRM (dự án an-cung) một lần rồi chạy lại.')
    that = dem('SELECT COUNT(*) FROM customers WHERE mau=0')
    if that:
        raise TuChoi(f'CSDL đang có {that} khách thật (mau=0). Không trộn dữ liệu giả lập vào dữ liệu thật.')
    if dem('SELECT COUNT(*) FROM orders'):
        raise TuChoi('CSDL đã có đơn hàng. Chỉ tạo trên CSDL trống; nếu là đơn mẫu thì xóa dữ liệu mẫu trước.')
    if dem('SELECT COUNT(*) FROM customers'):
        raise TuChoi('CSDL đã có khách mẫu. Xóa dữ liệu mẫu trước rồi chạy lại.')
    for r in db.execute("SELECT key,value FROM settings WHERE key LIKE 'nguon\\_%' ESCAPE '\\'"):
        try:
            d = json.loads(r[1])
        except (TypeError, ValueError):
            continue
        if isinstance(d, dict) and d.get('bat'):
            raise TuChoi('CSDL đang nối lấy đơn thật từ nơi bán. Không tạo dữ liệu giả lập ở đây.')


def _chon(rd, bang, trong=lambda v: v):
    return rd.choices(list(bang), [trong(v) for v in bang.values()])[0]


def _cac_thang(nay, so_thang):
    """Ngày đầu các tháng, cũ trước, tháng cuối là tháng này."""
    so = nay.year * 12 + nay.month - 1
    return [dt.date(i // 12, i % 12 + 1, 1) for i in range(so - so_thang + 1, so + 1)]


def _so_moi(thang, nay, tong):
    """Chia tổng khách cho các tháng: tăng dần, tháng 11 và 12 cao điểm, đợt khuyến mãi tháng 11 năm trước đông nhất năm đó."""
    can = []
    for i, d in enumerate(thang):
        w = 1 + .32 * i / max(len(thang) - 1, 1)
        w *= {11: 1.12, 12: 1.08}.get(d.month, 1)
        if (d.year, d.month) == (nay.year - 1, 11):
            w *= 1.18
        if d == thang[-1]:
            cuoi = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
            w *= nay.day / (cuoi - d).days
        can.append(w)
    dau = [int(tong * w / sum(can)) for w in can]
    dau[-1] += tong - sum(dau)
    return dau


def tao(db, so_khach=4200, so_thang=18, hat=7):
    """Tạo khách, đơn giả lập trong một giao dịch. Trả số dòng đã ghi. Cùng ngày, cùng hạt giống thì ra cùng dữ liệu (trừ giờ của đơn hôm nay)."""
    if not 1 <= so_khach <= 9999:
        raise ValueError('so_khach phải từ 1 tới 9999 (SĐT mẫu chỉ có 4 số cuối)')
    if so_thang < 1:
        raise ValueError('so_thang phải từ 1')
    rd, luc_nay = random.Random(hat), dt.datetime.now().replace(microsecond=0)
    nay = luc_nay.date()
    if not db.in_transaction:
        db.execute('BEGIN IMMEDIATE')  # giữ quyền ghi từ lúc kiểm, không ai kịp chen khách thật vào giữa
    try:
        _kiem(db)
        kq = _ghi(db, rd, luc_nay, *_dung(rd, nay, luc_nay, so_khach, so_thang))
        db.commit()
        return kq
    except BaseException:
        db.rollback()
        raise


def _dung(rd, nay, luc_nay, so_khach, so_thang):
    khach, don = [], []
    thang = _cac_thang(nay, so_thang)

    def luc(ngay, som=8 * 60, muon=21 * 60):
        t = dt.datetime.combine(ngay, dt.time()) + dt.timedelta(minutes=rd.randint(som, muon), seconds=rd.randint(0, 59))
        if ngay >= nay:
            dau = dt.datetime.combine(nay, dt.time())
            t = dau + (luc_nay - dau) * rd.random()
        return t.isoformat(sep='T', timespec='seconds')

    def mot_don(k, ngay, mon, km, lan):
        """Một đơn, kèm trạng thái hợp với tuổi của đơn. Trả trạng thái."""
        cach = (nay - ngay).days
        sl = {m: 1 for m in mon}
        if rd.random() < .10:
            sl[mon[0]] = 2
        tam, n = sum(SP[m][2] * s for m, s in sl.items()), sum(sl.values())
        if km:
            giam = round(tam * .2, -4)
        elif len(mon) == 3:
            giam = 50000
        else:
            giam = 30000 if lan > 1 and rd.random() < .35 else 0
        giam, ship = int(giam), 0 if n >= 3 else 30000
        d = dict(k=k, dong=sl, subtotal=tam, discount=giam, ship=ship, total=tam - giam + ship, created=luc(ngay), pay='COD' if rd.random() < .78 else 'Chuyển khoản',
                 eta=(ngay + dt.timedelta(days=3)).isoformat(), status='Giao thành công', reason='', delivered='', closed='', paid='')
        r, di = rd.random(), rd.randint(2, 4)
        if r < .04 and cach >= 1:
            d.update(status='Hủy đơn', reason=rd.choice(['Khách đổi ý', 'Đặt trùng đơn', 'Không liên lạc được']), closed=luc(ngay + dt.timedelta(days=1)))
        elif .04 <= r < .071 and cach >= 7:
            d.update(status='Hoàn hàng', reason=rd.choice(['Khách không nhận hàng', 'Không liên lạc được khi giao']), closed=luc(ngay + dt.timedelta(days=6)))
        elif cach < 2:
            d['status'] = 'Chờ giao'
        elif cach < di + 1:
            d['status'] = 'Đang giao'
        else:
            xong = ngay + dt.timedelta(days=di)
            d.update(delivered=xong.isoformat(), closed=luc(xong))
            if d['pay'] == 'COD' and cach >= di + 4:
                d['paid'] = luc(xong + dt.timedelta(days=3))
        if d['pay'] != 'COD' and d['status'] not in ('Hủy đơn', 'Hoàn hàng'):
            d['paid'] = d['created']
        don.append(d)
        return d['status'], n / len(mon)

    for dau, so in zip(thang, _so_moi(thang, nay, so_khach)):
        km = (dau.year, dau.month) == (nay.year - 1, 11)
        sau = (dau.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        so_ngay = ((min(sau, nay + dt.timedelta(days=1))) - dau).days
        for _ in range(so):
            ngay = dau + dt.timedelta(days=rd.randrange(so_ngay))
            nu = rd.random() < .84
            ten = f'{rd.choice(HO)} {rd.choice(DEM_NU if nu else DEM_NAM)} {rd.choice(TEN_NU if nu else TEN_NAM)} (mẫu)'
            nguon, tinh, s = _chon(rd, NGUON, lambda v: v[0]), _chon(rd, TINH, lambda v: v[0]), rd.randrange(len(SALE))
            mon = _chon(rd, DAU, lambda v: v[0])
            toc = rd.choices(['rung', 'kho', 'bet', 'gau', 'viem', 'bac'], [34, 22, 18, 14, 4, 8])[0]
            tao_ = max(ngay - dt.timedelta(days=rd.choice([0, 0, 0, 1, 2, 4, 8])), dau)
            k = dict(ten=ten, xung=rd.choice(['Chị', 'Chị', 'Chị', 'Cô', 'Em'] if nu else ['Anh', 'Anh', 'Chú']), tinh=tinh, nguon=nguon, sale=s, toc=toc,
                     tuoi=str(rd.randint(23, 58)), cd='Khuyến mãi tháng 11' if km else {'Facebook Ads': 'Thảo mộc cung đình', 'TikTok': 'Video gội đầu thảo mộc'}.get(nguon, ''),
                     diachi=f'Số {rd.randint(1, 199)} đường Mẫu {rd.randint(1, 30)}, {tinh}', created=luc(tao_, 7 * 60, 8 * 60 - 1), don=[])
            khach.append(k)
            he = NGUON[nguon][1] * TINH[tinh][1] * SALE[s][1] * (HE_KM if km else HE_MOI if (nay - ngay).days <= 185 else HE_CU)
            p, lan = min(DAU[mon][1] * he, .85), 1
            while True:
                tt, he_sl = mot_don(k, ngay, mon, km and lan == 1, lan)
                if tt in ('Hủy đơn', 'Hoàn hàng'):  # chưa có hàng dùng: ít người đặt lại, đặt lại thì đặt sớm
                    if rd.random() >= (.4 if tt == 'Hủy đơn' else .15):
                        break
                    ngay += dt.timedelta(days=rd.randint(2, 9) + (7 if tt == 'Hoàn hàng' else 0))
                else:
                    if rd.random() < .012:  # quên món, đặt thêm đơn nữa ngay trong ngày
                        mot_don(k, ngay, rd.choice([X, T]), False, lan)
                    if rd.random() >= p:
                        break
                    giua, rong = (50, .30) if rd.random() < .82 else (100, .45)  # phần lớn hết chai rồi mua, số ít lâu mới quay lại
                    ngay += dt.timedelta(days=max(7, round(giua * math.exp(rd.gauss(0, rong)) * (1 + .35 * (he_sl - 1)))))
                    mon, lan = _chon(rd, TIEP[mon]), lan + 1
                    p = min(max(p, .30) + (.14 if lan == 2 else .11), .80)
                if ngay > nay:
                    break
    return khach, don


def _tinh_trang(ds, nay):
    """Trạng thái khách suy từ các đơn, như phần mềm vẫn đặt."""
    con = [d for d in ds if d['status'] not in ('Hủy đơn', 'Hoàn hàng')]
    if not con:
        return ds[-1]['status']
    if con[-1]['status'] != 'Giao thành công':
        return {'Chờ giao': 'Đã chốt đơn', 'Đang giao': 'Đang giao hàng'}[con[-1]['status']]
    if len(con) > 1:
        return 'Khách trung thành' if len(con) >= 3 else 'Khách mua lại'
    return 'Đang CSKH' if (nay - dt.date.fromisoformat(con[-1]['delivered'])).days < 45 else 'Đến kỳ Resale'


def _ghi(db, rd, luc_nay, khach, don):
    nay = luc_nay.date()
    db.executemany('INSERT OR IGNORE INTO san_pham(ma,ten,ngan,gia,gia_duyet,thu_tu) VALUES(?,?,?,?,1,?)',
                   [(m, *v, i) for i, (m, v) in enumerate(SP.items())])
    sale = [db.execute("INSERT INTO users(name,role,active,mau) VALUES(?,'sale',1,1)", (f'{t} (mẫu)',)).lastrowid for t, _ in SALE]
    for d in don:  # khách mua ngay hôm nay: giờ của đơn là ngẫu nhiên, hồ sơ không được tạo sau đơn
        d['k']['created'] = min(d['k']['created'], d['created'])
    khach.sort(key=lambda k: k['created'])
    don.sort(key=lambda d: d['created'])
    for i, k in enumerate(khach, 1):
        k['id'], k['sdt'] = i, f'{i:010d}'
    for i, d in enumerate(don, 1):
        d['id'] = i
        d['k']['don'].append(d)
    db.executemany("""INSERT INTO customers(id,xung_ho,name,phone,area,age,source,campaign,dia_chi,consent,status,owner_id,created,updated,hair,scalp_ok,mau)
        VALUES(?,?,?,?,?,?,?,?,?,'Đồng ý',?,?,?,?,?,?,1)""",
                   [(k['id'], k['xung'], k['ten'], k['sdt'], k['tinh'], k['tuoi'], k['nguon'], k['cd'], k['diachi'], _tinh_trang(k['don'], nay), sale[k['sale']], k['created'],
                     max(x for d in k['don'] for x in (d['created'], d['closed'], d['paid'])), json.dumps([k['toc']]), int(k['toc'] == 'viem')) for k in khach])
    db.executemany("""INSERT INTO orders(id,customer_id,user_id,created_by,so_luong,hang,subtotal,discount,ship,total,receiver,phone,address,pay,eta,status,reason,
        created,delivered,paid_at,closed_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                   [(d['id'], d['k']['id'], sale[d['k']['sale']], sale[d['k']['sale']], sum(d['dong'].values()), ', '.join(f'{SP[m][0]} x{n}' for m, n in d['dong'].items()),
                     d['subtotal'], d['discount'], d['ship'], d['total'], d['k']['ten'], d['k']['sdt'], d['k']['diachi'], d['pay'], d['eta'], d['status'], d['reason'],
                     d['created'], d['delivered'], d['paid'], d['closed']) for d in don])
    dong = [(d['id'], m, n, SP[m][2]) for d in don for m, n in d['dong'].items()]
    db.executemany('INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,?,?,?)', dong)
    return dict(khach=len(khach), don=len(don), dong=len(dong), sale=len(sale))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Cách chạy: python -X utf8 -B mau_cham_lai_khach_hang.py <đường dẫn crm.db>')
    if not os.path.isfile(sys.argv[1]):  # sqlite3 tự tạo tệp mới khi gõ nhầm đường dẫn
        sys.exit(f'Không thấy tệp: {sys.argv[1]}')
    _db = sqlite3.connect(sys.argv[1], timeout=15)
    try:
        _k = tao(_db)
    except TuChoi as e:
        sys.exit(f'Từ chối: {e}')
    finally:
        _db.close()
    print(f"Đã tạo {_k['khach']} khách, {_k['don']} đơn, {_k['dong']} dòng đơn, {_k['sale']} nhân viên mẫu.")
