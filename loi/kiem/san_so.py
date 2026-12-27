"""Sổ tính sẵn (san_so): sửa dữ liệu kiểu nào thì sổ cũng phải bằng đúng kết quả tính lại từ đầu, và lưu việc của người dùng không bao giờ hỏng vì sổ."""
import os
import subprocess
import sys
import tempfile

MA = r'''
import os, random, sys
sys.path.insert(0, sys.argv[1])
import server
from crm import core, don_so, san_so
R = random.Random(5)
db = core.db()
core.LOCK.acquire()  # các vòng chạy nền của phần mềm cũng ghi qua kết nối này
co = lambda b: {r[1] for r in db.execute(f'PRAGMA table_info({b})')}
CO = {b: co(b) for b in ('orders', 'customers', 'don_pos')}
TT = core.DON_TT


def sua(c, b, khoa, i, **d):
    d = {k: v for k, v in d.items() if k in CO.get(b, d)}
    c.execute(f"UPDATE {b} SET {','.join(k + '=?' for k in d)} WHERE {khoa}=?", [*d.values(), i])


def don(c, i):
    tt = R.choice(TT)
    sua(c, 'orders', 'id', i, status=tt, total=R.choice([0, 350000, 3000000]), created=f'2026-{R.randint(1, 12):02d}-1{R.randint(0, 9)}T08:00:0{R.randint(0, 9)}', eta='2026-10-10', loai=R.choice(['Bán', 'Bán', 'Đổi']),
        hang=R.choice(['', 'A']), nguon=R.choice(['', 'pancake']), paid_at=R.choice(['', '2026-10-10']), pay=R.choice(['COD', 'Chuyển khoản']), cu=R.choice([0, 0, 1]), receiver=R.choice(['Đào', 'Bình']), page=R.choice(['', 'P1']),
        customer_id=R.randint(1, 30), user_id=R.choice([None, 1]), buoc_giao=R.choice(['', 've', 'van_de']))


def pos(c, i):
    c.execute('INSERT INTO don_pos(order_id,shop,ma,tt_goc,page_id,utm_nguon,the,gui_luc,da_tra,cod,tinh) VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(order_id) DO UPDATE SET tt_goc=excluded.tt_goc, page_id=excluded.page_id, the=excluded.the, gui_luc=excluded.gui_luc, cod=excluded.cod',
              (i, '1', f'P{i}', R.choice([0, 2, 4, 15]), R.choice(['', '9']), R.choice(['', 'google']), R.choice(['', '["Đổi size"]']), R.choice(['', '2026-10-01T00:00:00']), R.choice([-1, 0]), R.choice([-1, 100]), 'Hà Nội'))


def chup():
    n = {r[0]: r[1] for r in db.execute('SELECT id, khoa FROM don_nhom')}
    kq = {'don_so': sorted((*tuple(r)[1:], n[r[0]]) for r in db.execute('SELECT nhom, id, customer_id, user_id, cua_hang, created, han, total, di, cod, so_don FROM don_so'))}
    return kq | {b: sorted(map(tuple, db.execute(f'SELECT * FROM {b}'))) for b in san_so.BANG if b not in ('don_so', 'don_nhom')}


def dung_lai():
    """Tính lại mọi khách từ đầu rồi bỏ, để so với sổ đang có."""
    db.execute('SAVEPOINT thu')
    for b in san_so.BANG:
        db.execute(f'DELETE FROM {b}')
    ids = [r[0] for r in db.execute('SELECT id FROM customers UNION SELECT customer_id FROM orders')]
    for tinh in san_so.PHAN:
        tinh(db, ids)
    moi = chup()
    db.execute('ROLLBACK TO thu')
    db.execute('RELEASE thu')
    return moi


def khop():
    a, b = chup(), dung_lai()
    lech = [k for k in a if a[k] != b[k]]
    return 'KHỚP' if not lech else f'LỆCH {lech} ' + str([(x, y) for k in lech for x, y in zip(a[k], b[k]) if x != y][:1])[:500]


for i in range(1, 31):
    db.execute("INSERT INTO customers(id,name,phone,source,created,updated) VALUES(?,?,?,?,'2026-01-01','2026-01-01')", (i, f'Đỗ Đào {i}', f'09{i:08d}', R.choice(['Facebook', 'Zalo', ''])))
for i in range(1, 121):
    db.execute("INSERT INTO orders(id,customer_id,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,status,created) VALUES(?,?,1,'A',1,1,'x','0911111111','Số 1, Hà Nội','COD','','Chờ giao','2026-01-01T00:00:00')", (i, R.randint(1, 30)))
    don(db, i)
    db.execute("INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,?,1,100000)", (i, R.choice(['A', 'B', 'C'])))
db.commit()
print('thêm khách, đơn', khop(), sep='|')
for luot in range(6):
    for i in R.sample(range(1, 121), 15):
        don(db, i)
        if R.random() < .6:
            pos(db, i)
    for i in R.sample(range(1, 121), 8):
        db.execute("INSERT INTO don_xl(order_id,goi_tt,no_hang,the,kenh,di_luc) VALUES(?,?,?,?,?,?) ON CONFLICT(order_id) DO UPDATE SET goi_tt=excluded.goi_tt, no_hang=excluded.no_hang, the=excluded.the, kenh=excluded.kenh", (i, R.choice(['chua', 'hen_lai']), R.choice([None, 1]), R.choice(['[]', '["hoan"]']), R.choice(['', 'zalo']), ''))
        db.execute('UPDATE don_dong SET ma=?, tra=?, tang=? WHERE order_id=?', (R.choice('ABC'), R.randint(0, 1), R.randint(0, 1), i))
    for i in R.sample(range(1, 31), 5):
        sua(db, 'customers', 'id', i, name=R.choice(['Lê Ánh', 'Phạm Đức']), source=R.choice(['Hotline', 'Facebook Ads']), so_don_mua=R.randint(0, 6), tien_mua=R.choice([0, 6000000]))
    db.commit()
print('sửa đơn, khách, thẻ, món, đơn nơi bán', khop(), sep='|')
d = db.execute("SELECT MIN(id) FROM orders WHERE receiver<>''").fetchone()[0]
db.execute("INSERT INTO pos_sdt(sdt,nhan,hoan,canh_bao) SELECT phone,1,3,1 FROM customers WHERE id<9 ON CONFLICT DO NOTHING")
db.execute("INSERT INTO pos_nguon(shop,id,ten) VALUES('1','9','Page Chín')")
db.commit()
print('tên Page, uy tín số điện thoại đổi', khop(), sep='|')
db.execute("UPDATE pos_nguon SET ten='Page Chín mới' WHERE id='9'")
db.execute('DELETE FROM don_pos WHERE order_id<9')
db.execute('DELETE FROM don_dong WHERE order_id=20')
db.execute('DELETE FROM orders WHERE id=20')
db.commit()
print('xóa đơn, đổi tên Page', khop(), sep='|')
if 'van_don' in san_so.THEO:
    db.execute("UPDATE orders SET ma_vd='V'||id WHERE id<60")
    db.execute("INSERT INTO van_don(ma_vd,ngay,tt_goc,cod,thuc_thu,tinh_hoan) SELECT ma_vd,'2026-10-10','Giao thành công',5,1,1 FROM orders WHERE id<60")
    db.commit()
    db.execute("UPDATE van_don SET thuc_thu=5 WHERE ma_vd<'V3'")
    db.commit()
print('vận đơn thu thiếu tiền', khop(), sep='|')

# Công cụ ngoài ghi thẳng vào tệp: lượt đọc sau tự tính nốt
c = core.sqlite3.connect(core.DB_PATH, timeout=5)
don(c, 7), c.execute("UPDATE customers SET name='Vũ Ngoài' WHERE id=3"), c.commit(), c.close()
with core.doc() as r:
    ten, cho = r.execute('SELECT ten FROM khach_so WHERE id=3').fetchone()[0], r.execute('SELECT COUNT(*) FROM so_cho').fetchone()[0]
print('ghi từ ngoài phần mềm', khop() if ten == 'vu ngoai' and not cho else (ten, cho), sep='|')

# Hàm tính hỏng thì việc của người dùng vẫn được lưu, sau đó tính bù
hong = lambda db, ids: 1 / 0
san_so.PHAN.insert(0, hong)
db.execute("UPDATE customers SET name='Trần Lưu' WHERE id=4")
db.commit()
san_so.PHAN.remove(hong)
luu = core.sqlite3.connect(core.DB_PATH).execute('SELECT name, (SELECT COUNT(*) FROM so_cho) FROM customers WHERE id=4').fetchone()
with core.doc() as r:
    ten = r.execute('SELECT ten FROM khach_so WHERE id=4').fetchone()[0]
print('sổ hỏng vẫn lưu được, sau tính bù', khop() if luu[0] == 'Trần Lưu' and luu[1] and ten == 'tran luu' else (tuple(luu), ten), sep='|')

# Đổi ý giữa chừng: sổ lùi cùng dữ liệu
truoc = chup()
don(db, 9), san_so.lam_moi(db), db.rollback()
print('hủy giữa chừng', 'KHỚP' if chup() == truoc else 'LỆCH', sep='|')
db.execute("UPDATE customers SET note='ghi chú', updated='2026-12-01'")
n = db.execute('SELECT COUNT(*) FROM so_cho').fetchone()[0]
db.commit()
print('đổi thứ không liên quan thì khỏi tính lại', n or 'KHỚP', sep='|')

# Cách tính đổi thì dựng lại cả sổ khi mở
db.execute("UPDATE so_dau SET gt='cũ' WHERE khoa='dau'")
db.execute('UPDATE don_so SET total=-1')
san_so.mo(db)
db.commit()
print('cách tính đổi thì dựng lại', khop(), sep='|')
core._bo_dau_bang(db)
db.execute("UPDATE orders SET status='Hủy đơn' WHERE id<30")
db.commit()
db.close()
core.LOCK.release()
db = core.mo_db(core.DB_PATH)
print('sửa lúc trigger bị gỡ thì mở lại dựng lại', khop(), sep='|')
truoc = db.execute("SELECT gt FROM so_dau WHERE khoa='dau'").fetchone()[0]
db.execute('UPDATE don_so SET total=total')
db.commit()
db.execute('CREATE TEMP TRIGGER dem AFTER DELETE ON don_so BEGIN SELECT RAISE(ABORT, "dựng lại thừa"); END')
san_so.dat_trigger(db, san_so.con_du(db)), san_so.mo(db)
print('mở lại bình thường thì không dựng lại', 'KHỚP' if san_so.con_du(db) else 'mất trigger', sep='|')
tre = db.execute("SELECT COUNT(*) FROM orders o WHERE o.status IN('Chờ giao','Đang giao') AND o.eta<?", (core.hom_nay(),)).fetchone()[0]
print('số trễ hẹn cộng từ sổ', 'KHỚP' if sum(g[4] for g in don_so.cong(db, ['1'], [])) == tre else tre, sep='|', flush=True)
os._exit(0)
'''


def kiem(t):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))], capture_output=True, text=True, encoding='utf-8',
                           timeout=120, env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': os.path.join(d, 'crm.db')})
    dong = [x.split('|', 1) for x in r.stdout.splitlines() if '|' in x]
    for ten, ra in dong:
        t.ok('sổ tính sẵn: ' + ten, ra == 'KHỚP', ra)
    t.ok('sổ tính sẵn: chạy đủ các bước', len(dong) == 13, r.stderr[-1500:])
