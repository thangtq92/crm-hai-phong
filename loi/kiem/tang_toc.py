"""Nút Tăng tốc phía dự án (/noi-bo/tang-toc): chạy nền, không chồng, không đổi dữ liệu, màn vừa mở được tính sẵn, người bị khóa thì không tính."""
import os
import subprocess
import sys

MA = r'''
import sys, time, hashlib
sys.path.insert(0, sys.argv[1])
import server
from crm import core, du_an, quyen, tang_toc
db = core.db()
with core.LOCK:
    for ten, vai, song in (('thu_ql', 'quanly', 1), ('thu_sale', 'sale', 1), ('thu_nghi', 'sale', 0)):
        db.execute("INSERT INTO users(username,name,role,active,pw) VALUES(?,?,?,?,'x')", (ten, ten, vai, song)) if 'pw' in {r[1] for r in db.execute('PRAGMA table_info(users)')} else db.execute("INSERT INTO users(username,name,role,active) VALUES(?,?,?,?)", (ten, ten, vai, song))
    db.commit()


def van_tay():
    return hashlib.sha1(repr([(t, db.execute(f'SELECT * FROM "{t}"').fetchall().__len__()) for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY 1").fetchall() if not t.startswith('sqlite_')]).encode()).hexdigest()  # bỏ bảng thống kê chỉ mục của SQLite: cập nhật chúng là đúng việc của Tăng tốc


with core.doc() as c:
    ng = tang_toc._nguoi(c)
print('người bị khóa không được tính sẵn:', all(u['username'] != 'thu_nghi' for u in ng.values()))
ql = next(u for u in ng.values() if u['username'] == 'thu_ql')
duong = '/api/bao_cao/doanh_so'
q = {'ky': 'thang'}
tang_toc._mo(duong, ql, q)
khoa = [k for k in core._nho_chung[duong]][0]
print('khóa nhớ đúng dạng của máy chủ:', khoa[1] == (ql['id'], 'quanly', tuple(sorted(ql['quyen'])), core.hom_nay(), (('ky', 'thang'),)))
from crm import man_hay
nay = core.hom_nay()
for _ in range(3):
    man_hay.dem(duong, ql['id'], {'tu': core.cong_ngay(nay, -6), 'den': nay})
man_hay.dem(duong, ql['id'], {'tim': 'Nguyễn Thị A'})
man_hay.dem(duong, ql['id'], {'tim': '0912345678'})
man_hay.dem(duong, ql['id'], {'tu': '2026-13-45'})
h = man_hay.hay_mo()
print('nhớ màn hay mở, đúng kỳ:', h == [(duong, ql['id'], {'tu': core.cong_ngay(nay, -6), 'den': nay})])
man_hay._dem = None
man_hay.dem(duong, ql['id'], {'ky': 'thang'})
chu = open(man_hay._tep(), encoding='utf-8').read()
print('không ghi chữ người dùng gõ, không ghi số điện thoại:', 'tim' not in chu and '0912' not in chu and duong in chu)
man_hay._dem = None
print('máy chủ mở lại vẫn nhớ:', man_hay.hay_mo()[0][0] == duong)
goc, core.hom_nay = core.hom_nay, lambda: core.cong_ngay(nay, 1)
print('hôm sau kỳ tự dời một ngày:', man_hay.hay_mo()[0][2].get('den') == core.hom_nay())
core.hom_nay = goc
core._nho_chung.clear()
with core.doc() as c:
    v = tang_toc._viec(tang_toc._nguoi(c))
print('bộ nhớ trống vẫn biết màn cần tính sẵn:', any(d == duong for d, _, _ in v))
truoc = van_tay()
a, b = tang_toc.chay_nen(), tang_toc.chay_nen()
print('bấm hai lần chỉ chạy một lượt:', a['dang'] and b['dang'] and sum(t.name == 'tang-toc' for t in __import__('threading').enumerate()) <= 1)
for _ in range(300):
    if not tang_toc.tinh_trang()['dang']:
        break
    time.sleep(.1)
kq = tang_toc.tinh_trang()
print('xong, có số đo:', not kq['dang'] and kq['kq'] and kq['kq']['man'] >= 2 and kq['xong'] == kq['tong'])
print('màn đã tính sẵn mở nhanh hơn lần đầu:', kq['kq']['sau'] <= kq['kq']['truoc'])
print('nhật ký ghi không phình thêm:', kq['kq']['wal'][1] <= kq['kq']['wal'][0])
print('dữ liệu không đổi:', van_tay() == truoc)
import logging
loi = []
bat = logging.Handler()
bat.emit = lambda r: loi.append(r.getMessage() + str(r.exc_info and r.exc_info[1]))
logging.getLogger().addHandler(bat)
with core.LOCK:
    kh = db.execute("INSERT INTO customers(name,phone,created,updated) VALUES('Khách mốc','0900000008','2020-05-06','2020-05-06')").lastrowid
    for ngay in ('2020-05-07', '2020-05-08'):
        db.execute("INSERT INTO tasks(customer_id,kind,title,due,status,created) VALUES(?,'cskh','Chăm',?,'cho','2020-05-06')", (kh, ngay))
    db.commit()
con = lambda: [t for t, in db.execute('SELECT status FROM tasks WHERE customer_id=? ORDER BY id', (kh,))]
core._nho_chung.clear()
kq = tang_toc._lam()
print('có mốc chăm chờ gộp: bỏ qua màn đó, không ghi vào dữ liệu, không báo lỗi giả vào Sổ lỗi:', con() == ['cho', 'cho'] and tang_toc._kq.get('can_ghi', 0) >= 1 and not loi)
core.ROUTES[('GET', duong)], giu_ham = (lambda x: 1 / 0, *core.ROUTES[('GET', duong)][1:]), core.ROUTES[('GET', duong)]
core._nho_chung.clear()
tang_toc._lam()
core.ROUTES[('GET', duong)] = giu_ham
print('lỗi thật vẫn vào Sổ lỗi:', any('ZeroDivision' in d or 'division' in d for d in loi))
logging.getLogger().removeHandler(bat)
with core.LOCK:
    db.execute('DELETE FROM tasks WHERE customer_id=?', (kh,))
    db.execute('DELETE FROM customers WHERE id=?', (kh,))
    db.commit()
with core.LOCK:
    db.execute('UPDATE users SET active=0 WHERE id=?', (ql['id'],))
    db.commit()
with core.doc() as c:
    v = tang_toc._viec(tang_toc._nguoi(c))
print('khóa người thì thôi tính màn của người đó:', all(u['id'] != ql['id'] for _, u, _ in v))
giu = __import__('sqlite3').connect(core.DB_PATH)
giu.execute('BEGIN IMMEDIATE')
t = time.monotonic()
tang_toc.gop_nhat_ky(core.DB_PATH)
giu.rollback()
print('đang có người ghi thì không treo:', time.monotonic() - t < 5)
from crm import api_bao_cao, don_pos
if don_pos.co():  # đơn POS chưa gắn tài khoản: đếm theo tên người bán ở POS, không lẫn đơn đã có chủ
    with core.LOCK:
        kh = db.execute("INSERT INTO customers(name,phone,created,updated) VALUES('Khách thử','0900000009','2020-05-06','2020-05-06')").lastrowid
        for i, (chu, tien) in enumerate(((None, 100), (None, 250), (ql['id'], 900))):
            o = db.execute("INSERT INTO orders(customer_id,user_id,loai,status,subtotal,total,created,receiver,phone,address,pay,eta) VALUES(?,?,'Bán','Chờ giao',?,?,'2020-05-06 08:00:00','','','','COD','')", (kh, chu, tien, tien)).lastrowid
            db.execute("INSERT INTO don_pos(order_id,shop,ma,tt_goc) VALUES(?,'s',?,1)", (o, f'np{i}'))
            db.execute("INSERT INTO nguon_cho VALUES('pancake','s',?,?)", (f'np{i}', '{"nv_ten": " Người bán thử "}'))
        cau = []
        db.set_trace_callback(cau.append)
        r = [dict(d) for d in api_bao_cao._nv_pos(db, None, ('2020-05-01', '2020-06-01'))]
        db.set_trace_callback(None)
        ke = [d[3] for d in db.execute('EXPLAIN QUERY PLAN ' + cau[0])]
        db.rollback()
    print('xếp hạng người bán ghi ở POS, không cộng trùng:', r == [{'ten': 'Người bán thử', 'so_don': 2, 'doanh_thu': 350}])
    print('người bán ở POS lọc đơn theo ngày trước, không đọc hết đơn chờ của nguồn:', ke[0].startswith('SEARCH o ') and 'created>' in ke[0])
    print('nhân viên không thấy bảng này:', api_bao_cao._nv_pos(db, ql['id'], ('2020-05-01', '2020-06-01')) == [])
from crm import khach_vang
with core.LOCK:
    for ma in ('KEM1', 'KEM2', 'KEM3'):
        db.execute("INSERT INTO san_pham(ma,ten,dang_ban) VALUES(?,?,1)", (ma, 'Món ' + ma))
    def mua(i, *ma):
        kh = db.execute("INSERT INTO customers(name,phone,created,updated) VALUES('Khách thử',?,'2020-05-06','2020-05-06')", (f'09000001{i:02}',)).lastrowid
        o = db.execute("INSERT INTO orders(customer_id,loai,status,subtotal,total,created,receiver,phone,address,pay,eta) VALUES(?,'Bán','Giao thành công',1,1,'2020-05-06 08:00:00','','','','COD','')", (kh,)).lastrowid
        db.executemany('INSERT INTO don_dong(order_id,ma) VALUES(?,?)', [(o, m) for m in ma])
    for i in range(khach_vang.IT_KEM):
        mua(i, 'KEM1', 'KEM2', 'KEM3')
    db.commit()
def kem(*a):
    with core.doc() as c:
        cau = []
        c.set_trace_callback(cau.append)
        try:
            return [d[0] for d in khach_vang.mon_kem(c, *a)], sum('FROM orders o JOIN don_dong d' in s for s in cau)
        finally:
            c.set_trace_callback(None)
print('món mua kèm: khách sau mua cùng bộ mã thì không đọc lại đơn của mọi khách:', [kem(['KEM1', 'KEM2']), kem(['KEM2', 'KEM1', 'KEM2']), kem(['KEM1', 'KEM2'], ('KEM3',))] == [(['KEM3'], 1), (['KEM3'], 0), ([], 0)])
with core.LOCK:
    db.execute("UPDATE san_pham SET dang_ban=0 WHERE ma='KEM3'")
    db.commit()
print('món mua kèm: ngừng bán là thôi gợi ý ngay:', kem(['KEM1', 'KEM2']) == ([], 1))
'''


def kiem(t):
    p = subprocess.run([sys.executable, '-c', MA, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))], capture_output=True, text=True, encoding='utf-8', timeout=120,
                       env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': os.path.join(t.tmp.name, 'tang', 't.db'), 'PYTHONUTF8': '1'})
    dong = [d.rsplit(': ', 1) for d in p.stdout.splitlines() if ': ' in d]
    t.ok('chạy hết các phép thử Tăng tốc', p.returncode == 0 and len(dong) >= 9, p.stderr[-700:])
    for ten, kq in dong:
        t.ok(ten, kq == 'True', kq)
