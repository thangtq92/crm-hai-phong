"""Phép kiểm Tiền và đơn (kiem_so/tien.py, tien_don.py): mỗi phép có ca phải báo và ca không được báo. Dữ liệu bịa trong thư mục tạm.
Chạy riêng: python -X utf8 -B loi/kiem/kiem_so_tien.py [mã dự án ...]"""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
nay = dt.date.today()
ngay = lambda n: (nay + dt.timedelta(days=n)).isoformat()  # noqa: E731
luc = lambda n, gio='08:00:00': f'{ngay(n)}T{gio}'  # noqa: E731
BANG = ('orders', 'don_dong', 'don_pos', 'don_xl', 'pos_day', 'pos_di', 'pos_nghi', 'pos_sp', 'pos_bt', 'pos_ton', 'pos_sdt', 'san_pham', 'sp_ngoai', 'nguon_don', 'nguon_cho', 'nguon_chay', 'xin_giam', 'activities', 'nhat_ky', 'customers')


class Tam:
    """Cơ sở dữ liệu tạm ngay trong tiến trình này. CRM_DU_AN, CRM_DB phải đặt trước."""
    def __init__(self):
        sys.path.insert(0, ROOT)
        cu, threading.Thread.start = threading.Thread.start, lambda s: None  # nạp API thì các vòng nền tự chạy: bài này không cần, và không được gọi mạng
        try:
            from crm import core, don_pos, du_an, kiem_so
            du_an.nap_api()
            import crm.api_don  # noqa: F401
            import crm.api_cai_dat  # noqa: F401
            if don_pos.co():
                import crm.api_nguon, crm.api_pos_hoan, crm.api_pos_kho  # noqa: E401, F401
            kiem_so.nap()
        finally:
            threading.Thread.start = cu
        self.ks, self.pos, self.db, self.kq = kiem_so, don_pos.co(), core.db(), []
        self.co = {r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.sql("INSERT OR REPLACE INTO users(id,name,username,role,active) VALUES(1,'Quản lý','ql','quanly',1),(2,'Sale Một','s1','sale',1),(3,'Sale Hai','s2','sale',1)")
        self.dat('nguon_pancake', {'bat': True, 'shop': 'S1', 'moc': dt.datetime.now().timestamp()} if self.pos else {})
        self.dat('nguon_pancake_day', {'bat': True})

    def sql(self, s, *a):
        return self.db.execute(s, a).fetchall()

    def dat(self, k, v):
        self.sql('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', k, json.dumps(v))

    def them(self, bang, **d):
        return self.db.execute(f"INSERT INTO {bang}({','.join(d)}) VALUES({','.join('?' * len(d))})", list(d.values())).lastrowid

    def moi(self):
        for b in BANG:
            if b in self.co:
                self.sql(f'DELETE FROM {b}')
        self.n = 0

    def khach(self, chu=2, **d):
        self.n += 1
        return self.them('customers', **{**dict(name='Khách thử', phone=f'09{self.n:08d}', owner_id=chu, created=luc(-90), updated=luc(-90)), **d})

    def don(self, mon=(('KS1', 1, 500000),), kh=None, dp=None, **d):
        """mon: (mã, số lượng, giá[, màu, size]). dp: các cột don_pos, có thì là đơn POS Cake."""
        tien = sum(m[1] * m[2] for m in mon)
        d = {**dict(customer_id=kh or self.khach(), user_id=2, so_luong=sum(m[1] for m in mon), hang=', '.join(f'{m[0]} x{m[1]}' for m in mon), subtotal=tien, receiver='x', phone='0', address='x', pay='COD', eta=ngay(3), created=luc(-1)), **d}
        d.setdefault('total', d['subtotal'] - d.get('discount', 0) + d.get('ship', 0))
        if dp is not None:
            d.setdefault('nguon', 'pancake')
        oid = self.them('orders', **d)
        for m in mon:
            self.them('don_dong', order_id=oid, ma=m[0], so_luong=m[1], gia=m[2], mau_sac=m[3] if len(m) > 3 else '', size=m[4] if len(m) > 4 else '')
        if dp is not None:
            self.them('don_pos', **{**dict(order_id=oid, shop='S1', ma=f'P{oid}', tt_goc=1), **dp})
        return oid

    def chay(self, ma):
        """(trạng thái, {khóa: dòng}) qua đúng đường chạy của khung, kể cả kết nối chỉ đọc."""
        self.db.commit()
        tt, dong, so, tien, loi = self.ks._tinh(self.ks.SO[ma])
        self.tt, self.so, self.tien, self.loi = tt, so, tien, loi
        return {d[1]: dict(zip(('ten', 'ct', 'tien', 'chu', 'duong'), d[4:])) for d in dong}

    def ok(self, ten, dk, them=''):
        self.kq.append((ten, bool(dk), str(them)[:400]))

    def xet(self, ma, can, ten=''):
        """Phép ma phải báo đúng các khóa can, không thừa không thiếu."""
        r = self.chay(ma)
        self.ok(f"{ma}: {ten or 'đúng dòng phải báo'}", set(r) == set(can) and self.tt == ('co' if can else 'dat'), f'ra {self.tt} {self.loi} {r}, cần {can}')
        self.ok(f'{ma}: đường mở là #, không có số điện thoại', all(d['duong'].startswith('#') and '09000' not in d['ten'] + d['ct'] for d in r.values()), r)
        return r


D = lambda *ds: {f'don:{i}' for i in ds}  # noqa: E731


def cac_ca(t):
    x = 'Giao thành công'
    xong = lambda n, **k: dict(status=x, created=luc(n - 4), closed_at=luc(n), delivered=ngay(n), **k)  # noqa: E731

    t.moi()
    a, b = t.don(**xong(-9)), t.don(pay='Chuyển khoản', created=luc(-10))
    t.don(**xong(-3)), t.don(**xong(-9, paid_at=luc(-1))), t.don(**xong(-9, cu=1)), t.don(created=luc(-10)), t.don(**xong(-9, total=0)), t.don(status='Hủy đơn', pay='Chuyển khoản', created=luc(-10))
    r = t.xet('chua_thu', D(a, b))
    t.ok('chua_thu: tiền, người giữ khách, số ngày', t.tien == 1000000 and r[f'don:{a}']['chu'] == 2 and '9 ngày' in r[f'don:{a}']['ct'], r)
    if t.pos:
        p = t.don(dp=dict(tt_goc=3), **xong(-20))
        t.don(dp=dict(tt_goc=3), **xong(-9))
        t.xet('chua_thu', D(a, b), 'đơn POS Cake không nằm chung')
        t.xet('chua_thu_pos', D(p))

    t.moi()
    a, b = (t.don(status=s, paid_at=luc(-1)) for s in ('Hủy đơn', 'Hoàn hàng'))
    t.don(status='Hủy đơn'), t.don(paid_at=luc(-1)), t.don(status='Hủy đơn', paid_at=luc(-1), cu=1)
    t.xet('huy_da_thu', D(a, b))

    t.moi()
    a = t.don(discount=50000, ship=30000, total=500000)
    t.don(discount=50000, ship=30000), t.don(total=1, cu=1), t.don(total=1, nguon='pancake')
    t.xet('tong_lech', D(a))
    t.ok('tong_lech: tiền là phần lệch', t.tien == 20000, t.tien)

    t.moi()
    a, b = t.don(so_luong=3), t.don(subtotal=400000)
    ud = json.dumps([dict(id='1', loai='combo', ten='C', tien=100000, ship=20000, tang=[])])
    t.don(subtotal=400000, uu_dai=120000, uu_dai_ct=ud)  # ưu đãi 100.000 tiền hàng, 20.000 phí giao
    c = t.don(subtotal=300000, uu_dai=120000, uu_dai_ct=ud)
    d = t.don(so_luong=2)
    t.them('don_dong', order_id=d, ma='KS2', so_luong=1, gia=90000, tang=1)  # quà: đếm món, không tính tiền
    t.don(), t.don(so_luong=3, loai='Đổi'), t.don(so_luong=3, cu=1), t.don(so_luong=3, nguon='pancake')
    r = t.xet('mon_lech', D(a, b, c))
    t.ok('mon_lech: nói rõ lệch gì, bao nhiêu', '3 món' in r[f'don:{a}']['ct'] and r[f'don:{a}']['tien'] == 0 and r[f'don:{c}']['tien'] == 100000, r)

    t.moi()
    t.sql("INSERT OR REPLACE INTO settings(key,value) VALUES('giam_toi_da_sale','50000')")
    k, k2 = t.khach(3), t.khach()
    t.don(kh=k, discount=30000), t.don(kh=k, discount=30000, created=luc(-1, '10:00:00'))  # từng đơn trong mức, cộng ngày thì quá
    t.don(discount=50000), t.don(discount=90000, duyet_boi=1), t.don(discount=90000, status='Hủy đơn'), t.don(kh=k2, discount=30000), t.don(kh=k2, discount=30000, created=luc(-2)), t.don(discount=90000, nguon='pancake')
    r = t.xet('giam_qua_muc', {f'giam:{k}:{ngay(-1)}'})
    t.ok('giam_qua_muc: tiền vượt, người giữ khách', t.tien == 10000 and [d['chu'] for d in r.values()] == [3], r)
    from crm.api_cai_dat import SO
    t.them('nhat_ky', viec='Đổi cài đặt', chi_tiet=f"{SO['giam_toi_da_sale'][0]}: 100000 → 50000", created=luc(0, '00:00:01'))
    t.xet('giam_qua_muc', set(), 'đơn trước lần đổi mức thì không xét lại')
    if t.pos:
        o = t.don(discount=90000, dp={}, created=luc(0, '00:00:02'))
        t.them('pos_day', order_id=o, viec='tao', tt='xong', sinh=1)
        t.ok('giam_qua_muc: đơn CRM đã sang POS Cake vẫn xét', len(t.chay('giam_qua_muc')) == 1, t.loi)

    t.moi()
    k = t.khach(3)
    a = t.them('xin_giam', customer_id=k, user_id=2, discount=90000, ly_do='x', created=luc(-2))
    t.them('xin_giam', customer_id=k, user_id=2, discount=90000, ly_do='x', created=luc(0)), t.them('xin_giam', customer_id=k, user_id=2, discount=90000, ly_do='x', created=luc(-2), status='duyet')
    t.xet('xin_giam_treo', {f'xin:{a}'})

    t.moi()
    a, b = t.don(mon=(('KS1', 1, 0),)), t.don(mon=(), subtotal=300000)
    t.don(), t.don(mon=(), subtotal=0, status='Hủy đơn'), t.don(mon=(), subtotal=300000, cu=1), t.don(mon=(('KS1', 1, 0),), loai='Đổi')
    can = D(a, b)
    if t.pos:
        c = t.don(mon=(), subtotal=300000, dp={})
        t.them('nguon_cho', nguon='pancake', shop='S1', ma_ngoai=f'P{c}', du_lieu='{}')
        t.don(mon=(), subtotal=300000, dp={})  # chỉ có món cố ý không theo dõi
        can |= D(c)
    r = t.xet('don_trong', can)
    t.ok('don_trong: món chưa khớp mở mục Sản phẩm', not t.pos or r[f'don:{c}']['duong'] == '#ket-noi?tab=sp', r)

    t.moi()
    a, b, c = t.don(created=luc(2)), t.don(**{**xong(-3), 'closed_at': luc(-9)}), t.don(paid_at=luc(-5))
    d, e, f = t.don(**{**xong(-3), 'delivered': ''}), t.don(**{**xong(-3), 'delivered': ngay(5)}), t.don(**{**xong(-3), 'delivered': ngay(-30)})
    t.don(**xong(-3, paid_at=luc(-3))), t.don(paid_at=luc(-1, '07:00:00')), t.don(created=luc(2), cu=1)
    t.xet('ngay_vo_ly', D(a, b, c, d, e, f))

    t.moi()
    a = t.don(status='Đang giao', eta=ngay(-5), created=luc(-9))
    t.don(eta=ngay(-2)), t.don(eta=ngay(-5), status='Giao thành công'), t.don()
    t.xet('don_tre', D(a))

    t.moi()
    k = t.khach(3)
    a, b = t.don(kh=k), t.don(kh=k, created=luc(-1, '09:00:00'))
    t.don(), t.don(kh=k, created=luc(-5)), t.don(kh=k, mon=(('KS2', 1, 500000),)), t.don(kh=k, status='Hủy đơn'), t.don(kh=k, loai='Đổi')
    t.xet('don_trung', {f'trung:{a}:{b}'})
    if t.pos:
        c, d = t.don(created=luc(-50)), t.don(dp={})
        t.them('pos_nghi', order_id=d, cu_id=c), t.them('pos_nghi', order_id=b, cu_id=a)
        r = t.xet('don_trung', {f'trung:{a}:{b}', f'trung:{c}:{d}'}, 'cặp chờ gộp không bị kể hai lần')
        t.ok('don_trung: cặp chờ gộp mở mục Trùng', all(d['duong'] == '#ket-noi?tab=trung' for d in r.values()), r)

    t.moi()
    a = t.don(user_id=None)
    t.don(), t.don(user_id=None, created=luc(-90)), t.don(user_id=None, cu=1), t.don(user_id=None, status='Hủy đơn')
    t.xet('chua_gan_ban', D(a))

    if not t.pos:
        for ma in ('chua_thu_pos', 'don_dung_yen', 'giao_vuong', 'cho_giao_so_hoan', 'hoan_cao'):
            t.chay(ma)
            t.ok(f'{ma}: dự án không nối POS Cake thì nói chưa có nguồn', t.tt == 'chua_nguon', (t.tt, t.loi))
        return

    t.moi()
    a = t.don(dp=dict(tt_goc=1, buoc_luc=luc(-4)))
    t.don(dp=dict(tt_goc=1, buoc_luc=luc(0))), t.don(dp=dict(tt_goc=1)), t.don(dp=dict(tt_goc=2, buoc_luc=luc(-4)), status='Đang giao')
    r = t.xet('don_dung_yen', D(a))
    t.ok('don_dung_yen: nêu tên bước', 'Đã xác nhận 4 ngày' in r[f'don:{a}']['ct'], r)

    t.moi()
    di = dict(status='Đang giao', created=luc(-6))
    hut = dict(tt_goc=2, loi_giao=luc(-3), hut_luc=luc(-3), lan_giao=2)
    a, b, c, g = t.don(dp=hut, **di), t.don(dp=dict(tt_goc=4, ve_luc=luc(-2)), **di), t.don(dp=hut, **di), t.don(dp=hut, **di)
    t.don(dp={**hut, 'giao_lai': 1}, **di), t.don(dp=dict(tt_goc=2), **di), t.don(dp={**hut, 'loi_giao': luc(0), 'hut_luc': luc(0)}, **di)
    kh = lambda o: t.sql('SELECT customer_id FROM orders WHERE id=?', o)[0][0]  # noqa: E731
    t.them('activities', customer_id=kh(c), type='lien_he', created=luc(-1))       # đã gọi sau lúc vướng
    t.them('activities', customer_id=kh(a), type='lien_he', created=luc(-5))       # gọi từ trước lúc vướng: chưa tính
    t.them('don_xl', order_id=g, goi_tt='hen_lai', goi_luc=luc(-1))
    r = t.xet('giao_vuong', D(a, b))
    t.ok('giao_vuong: đơn quay về mở đúng mục', r[f'don:{b}']['duong'] == '#pos-hoan?tab=ve' and '2 lần' in r[f'don:{a}']['ct'], r)

    t.moi()
    k, k2 = t.khach(), t.khach()
    for s in ('Hoàn hàng', 'Hoàn hàng', x):
        t.don(kh=k, status=s, created=luc(-40), dp=dict(tt_goc=5))
    a, b = t.don(kh=k, dp={}), t.don(kh=k2, dp={})
    t.them('pos_sdt', sdt=t.sql('SELECT phone FROM customers WHERE id=?', k2)[0][0], canh_bao=1)
    t.don(dp={})
    r = t.xet('cho_giao_so_hoan', D(a, b))
    t.ok('cho_giao_so_hoan: nêu số đơn đã hoàn', 'hoàn 2 trên 3' in r[f'don:{a}']['ct'] and 'cảnh báo' in r[f'don:{b}']['ct'], r)

    t.moi()
    k = t.khach()
    for i in range(60):  # mã KSX của Sale Hai hoàn 10 trên 25, mã KS1 của Sale Một hoàn 1 trên 35
        xau = i < 25
        s = 'Hoàn hàng' if i < 10 or i == 30 else x
        t.don(mon=(('KSX' if xau else 'KS1', 1, 500000),), kh=k, user_id=3 if xau else 2, status=s, created=luc(-20), closed_at=luc(-10), delivered=ngay(-10) if s == x else '', dp=dict(tt_goc=5 if s != x else 3))
    r = t.xet('hoan_cao', {'ma:KSX', 'nv:3'})
    t.ok('hoan_cao: đúng số của báo cáo hoàn', 'Hoàn 10 trên 25 đơn, 40%' in r['ma:KSX']['ct'], r)
    t.sql("INSERT INTO users(id,name,username,role,active) VALUES(4,'Người Bốn','s4','quanly',1)")  # báo cáo gom cấp quản lý một dòng, phép kiểm vẫn phải chỉ đúng người
    t.sql('UPDATE orders SET user_id=4 WHERE user_id=3')
    t.xet('hoan_cao', {'ma:KSX', 'nv:4'}, 'người bán là quản lý vẫn được nêu đúng tên')
    t.sql('DELETE FROM users WHERE id=4')
    t.sql('UPDATE orders SET closed_at=? WHERE id IN(SELECT order_id FROM don_dong WHERE ma=?)', luc(-90), 'KSX')
    t.xet('hoan_cao', set(), 'ngoài kỳ thì không tính')

    t.moi()
    for i in range(505):
        t.don(kh=k if i else None, total=1)
    t.chay('tong_lech')
    t.ok('quá 500 dòng: giữ đúng tổng số, tổng tiền', t.so == 505 and t.tien == 505 * 499999, (t.so, t.tien))


# ---------- Chạy ở tiến trình riêng: mỗi dự án một cấu hình, nạp một lần ----------
def goi(tep, du_an):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        p = subprocess.run([sys.executable, '-X', 'utf8', '-B', tep, '--trong'], capture_output=True, text=True, encoding='utf-8',
                           env={**os.environ, 'CRM_DU_AN': du_an, 'CRM_DB': os.path.join(d, 'crm.db'), 'PANCAKE_GOC': 'http://127.0.0.1:9', 'PYTHONUTF8': '1'})
    if p.returncode:
        raise RuntimeError(p.stderr[-1500:])
    return json.loads(p.stdout.splitlines()[-1])


def kiem(t):
    for ten, dk, them in goi(os.path.abspath(__file__), t.du_an):
        t.ok(ten, dk, them)


def chinh(tep, ham):
    if sys.argv[1:] == ['--trong']:
        t = Tam()
        ham(t)
        print(json.dumps(t.kq))
        return
    sys.stdout.reconfigure(encoding='utf-8')
    goc, hong = os.path.join(os.path.dirname(ROOT), 'du_an'), 0
    for ma in sys.argv[1:] or ('an-cung', 'msmile', '_mau'):
        kq = goi(tep, os.path.join(goc, ma))
        sai = [k for k in kq if not k[1]]
        for ten, _, them in sai:
            print(f'  HỎNG [{ma}] {ten}: {them}')
        print(f'{os.path.basename(tep)} [{ma}] Đạt {len(kq) - len(sai)}, hỏng {len(sai)}')
        hong += len(sai)
    sys.exit(1 if hong else 0)


if __name__ == '__main__':
    chinh(os.path.abspath(__file__), cac_ca)
