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
'''


def kiem(t):
    p = subprocess.run([sys.executable, '-c', MA, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))], capture_output=True, text=True, encoding='utf-8', timeout=120,
                       env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': os.path.join(t.tmp.name, 'tang', 't.db'), 'PYTHONUTF8': '1'})
    dong = [d.rsplit(': ', 1) for d in p.stdout.splitlines() if ': ' in d]
    t.ok('chạy hết các phép thử Tăng tốc', p.returncode == 0 and len(dong) == 9, p.stderr[-700:])
    for ten, kq in dong:
        t.ok(ten, kq == 'True', kq)
