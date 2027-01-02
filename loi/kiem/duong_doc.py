"""Đường đọc nhanh của danh sách đơn, danh sách khách, Bàn điều hành: đổi cách đọc mà số không đổi, số đang nhớ không cũ và không lẫn giữa hai người, chỉ mục vẫn được dùng."""
import os
import subprocess
import sys
import tempfile

MA = r'''
import json, os, random, sys
from collections import Counter
sys.path.insert(0, sys.argv[1])
import server
from crm import api_bao_cao, core, don_so, rules
R, n = random.Random(7), core.bay_gio()
db = core.db()
core.LOCK.acquire()
db.executemany("INSERT INTO users(id,name,username,role) VALUES(?,?,?,'sale')", [(91, 'A', 'a91'), (92, 'B', 'b92')])
db.executemany("INSERT INTO customers(id,name,phone,owner_id,trong_kho,status,created,updated) VALUES(?,?,?,?,?,'Đang CSKH',?,?)",
               [(i, f'K{i}', f'09{i:08d}', R.choice([91, 92, None]), int(i % 9 == 0), n, n) for i in range(1, 301)])
# đơn rải ba ngày: có khách mua hai đơn một ngày, có khách mua hai ngày
db.executemany("INSERT INTO orders(id,customer_id,user_id,hang,subtotal,total,receiver,phone,address,pay,eta,status,created) VALUES(?,?,91,'A',1,1,'','','','COD',?,?,?)",
               [(i, R.randint(1, 300), n[:10], R.choice(['Giao thành công', 'Giao thành công', 'Chờ giao', 'Hủy đơn']), core.cong_ngay(n[:10], -(i % 3)) + n[10:]) for i in range(1, 901)])
# một đơn có thể có hai dòng cùng mã (khác màu), có dòng tặng kèm
db.executemany('INSERT INTO don_dong(order_id,ma,mau_sac,tang) VALUES(?,?,?,?)', [(i, f'M{R.randint(1, 12)}', str(k), int(R.random() < .25)) for i in range(1, 901) for k in range(R.randint(0, 4))])
db.commit()


def in_ra(ten, dung, them=''):
    print(ten, 'KHỚP' if dung else f'LỆCH {them}', sep='|', flush=True)


def dem_tay(c, nhom):
    d = {(r[0], r[1]) for r in c.execute('SELECT d.ma, d.order_id FROM don_dong d JOIN don_so o ON o.id=d.order_id WHERE d.tang=0 AND o.nhom IN(SELECT value FROM json_each(?))', (json.dumps(nhom),))}
    return sorted(Counter(m for m, _ in d).items(), key=lambda t: (-t[1], t[0]))


gon = lambda ds: [(d['ma'], d['so']) for d in ds]
g = don_so.cong(db, don_so.CA_SO, [])
moi = [d[1] for d in g]
for ten, nhom in (('mọi đơn', moi), ('một phần đơn', moi[::2]), ('không đơn nào', [])):
    hai = [gon(don_so.ma_ban(db, don_so.CA_SO, [], nhom, False, rong=r)) for r in (False, True)]
    in_ra(f'số đơn theo mã, {ten}: hai đường đọc bằng đếm tay', hai[0] == hai[1] == dem_tay(db, nhom), hai)
cau = []
with core.doc() as c:
    c.set_trace_callback(cau.append)
    don_so.dem_loc(c, don_so.CA_SO, [], g, {}, '', '', False, [])
    dai = [s for s in cau if 'COUNT(DISTINCT' in s][0]
    cau.clear()
    don_so.dem_loc(c, [*don_so.CA_SO, 'o.created>=?'], ['2000-01-01'], g, {}, '', '', False, [])
    ngan = [s for s in cau if 'COUNT(DISTINCT' in s][0]
    c.set_trace_callback(None)
    ke = lambda s, *a: ' / '.join(r[3] for r in c.execute('EXPLAIN QUERY PLAN ' + s, a))
    in_ra('xem mọi đơn thì đọc theo chỉ mục dòng hàng, khỏi xếp lại', 'COVERING INDEX d_ma2' in ke(dai) and 'FOR count(DISTINCT)' not in ke(dai), ke(dai))
    in_ra('lọc ngày thì vẫn đi từ sổ đơn', ke(ngan).index(' d ') > ke(ngan).index(' o '), ke(ngan))
    k = ke('SELECT c.status,COUNT(*) FROM customers c WHERE c.owner_id=? AND c.trong_kho=0 GROUP BY c.status', 91)
    in_ra('đếm khách của một người chỉ đọc chỉ mục', 'COVERING INDEX c_nv2' in k, k)
    k = ke('SELECT c.id FROM customers c WHERE c.owner_id=? AND c.trong_kho=0 ORDER BY c.updated DESC,c.id DESC LIMIT 50', 91)
    in_ra('trang khách của một người vẫn đi theo thứ tự chỉ mục', 'c_nv2' in k and 'TEMP B-TREE FOR ORDER BY' not in k, k)
    k = ke('SELECT c.id FROM customers c WHERE c.trong_kho=0 ORDER BY c.updated DESC,c.id DESC LIMIT 50')
    in_ra('trang khách của quản lý vẫn đi theo c_moi', 'c_moi' in k, k)
in_ra('không để lại chỉ mục cũ trùng việc', not db.execute("SELECT 1 FROM sqlite_master WHERE name IN('c_nv','d_ma')").fetchone())


def mua(c, ai):
    return tuple(api_bao_cao._chung(c, ai)['mua'])


def that(c, ai):  # mỗi ngày mua là một lần, như màn Chăm lại khách hàng
    so = Counter(r[0] for r in c.execute("SELECT DISTINCT o.customer_id, COALESCE(c.owner_id,0), substr(o.created,1,10) FROM orders o JOIN customers c ON c.id=o.customer_id WHERE o.status='Giao thành công' AND o.loai='Bán'") if ai is None or r[1] == ai)
    return len(so), sum(v > 1 for v in so.values())


def khop():
    with core.doc() as c:  # hỏi hai lượt: lượt sau lấy từ chỗ nhớ
        ds = [(ai, mua(c, ai), that(c, ai)) for ai in (None, 91, 92, 0) * 2]
    return [d for d in ds if d[1] != d[2]]


def ghi(s):
    db.execute(s)
    db.commit()


with core.doc() as c:
    bon = {mua(c, ai) for ai in (None, 91, 92, 0)}
in_ra('khách đã mua: mỗi người một số, không lẫn', not khop() and len(bon) == 4, bon)
for ten, s in (('hủy đơn', "UPDATE orders SET status='Hủy đơn' WHERE id%7=0"), ('chuyển khách sang người khác', 'UPDATE customers SET owner_id=92 WHERE owner_id=91 AND id%2=0'),
               ('xóa đơn', 'DELETE FROM orders WHERE id%11=0'), ('thêm đơn', "INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,status,created) SELECT id,1,1,'','','','COD','','Giao thành công',created FROM customers WHERE id<40")):
    ghi(s)
    in_ra(f'khách đã mua: {ten} xong là số mới', not khop(), khop())
with core.doc() as c:
    mua(c, None)
ghi("INSERT INTO tasks(customer_id,owner_id,kind,title,due,created) VALUES(1,91,'goi','Gọi','2020-01-01','2020-01-01')")
cau.clear()
with core.doc() as c:
    c.set_trace_callback(cau.append)
    qua = api_bao_cao._chung(c, None)['qua_han']
    c.set_trace_callback(None)
in_ra('thêm việc: số quá hạn mới, không đếm lại mọi đơn', qua == {91: 1} and not any('mua_lai' in s for s in cau), (qua, cau))
os._exit(0)
'''
SO_PHEP = 15


def kiem(t):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))], capture_output=True, text=True, encoding='utf-8',
                           timeout=120, env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': os.path.join(d, 'crm.db')})
    dong = [x.split('|', 1) for x in r.stdout.splitlines() if '|' in x]
    for ten, ra in dong:
        t.ok('đường đọc: ' + ten, ra == 'KHỚP', ra)
    t.ok('đường đọc: chạy đủ các bước', len(dong) == SO_PHEP, (len(dong), r.stderr[-1500:]))
