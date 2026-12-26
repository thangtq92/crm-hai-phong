"""Chỗ nhớ kết quả của các kết nối đọc (core.nho): dùng chung một bản, không bao giờ trả số cũ, dữ liệu đổi thì bỏ bản cũ khỏi RAM."""
import os
import subprocess
import sys

MA = r'''
import sys, threading
sys.path.insert(0, sys.argv[1])
from crm import core
db = core.db()
core._bo_dau_bang(db)
db.execute('CREATE TABLE thu(v INTEGER)')
db.execute('CREATE TABLE khac(v INTEGER)')
db.execute('INSERT INTO thu VALUES(0)')
core._dat_dau_bang(db)
db.commit()
dem = []


def hoi(c, khoa=None):
    return core.nho(c, 'thu', khoa, lambda: dem.append(1) or [c.execute('SELECT v FROM thu').fetchone()[0]])


def ghi():
    with core.LOCK:
        db.execute('UPDATE thu SET v=v+1')
        db.commit()


with core.doc() as a, core.doc() as b:
    x, y = hoi(a), hoi(b)
    print('hai kết nối dùng chung một bản:', x is y and a is not b and len(dem) == 1)
    ghi()
    print('lượt đang mở vẫn thấy số của lượt mình:', hoi(a) == [0] and a.execute('SELECT v FROM thu').fetchone()[0] == 0)
    with core.doc() as c:
        z = hoi(c)
        print('ghi xong thì tính lại:', z == [1])
        print('lượt cũ không lấy số mới:', hoi(b) == [0])
        moi = hoi(c)
        for i in range(5):
            hoi(c, i)
        print('mỗi tên giữ có hạn:', moi == [1] and len(core._nho_chung['thu']) == 1)
with core.LOCK:
    db.execute('INSERT INTO khac VALUES(1)')
    db.commit()
with core.doc() as c:
    n0 = len(dem)
    hoi(c, 4)
    print('bảng khác đổi thì không phải tính lại:', len(dem) == n0)
core.xoa_nho()
print('nút Làm mới xóa hết:', not core._nho_chung)
print('kết nối ghi không nhớ:', hoi(db) is not hoi(db))

lech, het, n = [], threading.Event(), [0]


def doc():
    while not het.is_set():
        with core.doc() as c:
            truoc = hoi(c)[0]
            that = c.execute('SELECT v FROM thu').fetchone()[0]
            if not truoc == that == hoi(c)[0]:
                lech.append((truoc, that))
            n[0] += 1


ds = [threading.Thread(target=doc) for _ in range(5)]
[t.start() for t in ds]
for _ in range(400):
    ghi()
het.set()
[t.join() for t in ds]
print('vừa ghi vừa đọc không lệch lần nào:', not lech and n[0] > 50)
'''


def kiem(t):
    p = subprocess.run([sys.executable, '-c', MA, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))], capture_output=True, text=True, encoding='utf-8', timeout=120,
                       env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': os.path.join(t.tmp.name, 'nho', 't.db'), 'PYTHONUTF8': '1'})
    dong = [d.rsplit(': ', 1) for d in p.stdout.splitlines()]
    t.ok('chạy hết các phép thử chỗ nhớ', p.returncode == 0 and len(dong) == 9, p.stderr[-500:])
    for ten, kq in dong:
        t.ok(ten, kq == 'True', kq)
