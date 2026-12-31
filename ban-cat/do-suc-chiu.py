"""Đo sức chịu tải bằng dữ liệu bịa trong thư mục tạm, không đụng dữ liệu thật. Số đo chỉ so được giữa các lần chạy trên cùng một máy.
  python3 -X utf8 -B ban-cat/do-suc-chiu.py don [số đơn có sẵn] [số người bấm cùng lúc]    tạo đơn qua HTTP thật, rồi mở các màn chính
  python3 -X utf8 -B ban-cat/do-suc-chiu.py khach [số bản] [giây chờ]                      RAM của bản riêng một khách thuê (Trung tâm + 1 dự án) sau khi chờ, rồi tạo đơn qua Trung tâm
Chỉ chạy trên Linux vì đọc RAM từ /proc. Dùng máy chủ thử của loi/kiem_tra.py nên đi đúng đường người dùng đi: đăng nhập, quyền, luật bán, sổ tính sẵn, nhật ký, ghi xuống đĩa."""
import contextlib
import hashlib
import http.client
import itertools
import json
import os
import re
import secrets
import shutil
import signal
import socket
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import threading
import time

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIAY = 20  # đo trong bấy nhiêu giây
MAN = (('Danh sách đơn', 'don', {}), ('Danh sách khách', 'khach', {}), ('Tìm khách theo số', 'khach', {'q': '0700000123'}), ('Tìm khách theo tên', 'khach', {'q': 'bịa 777'}), ('Việc hôm nay', 'viec/hom_nay', {}), ('Bàn điều hành', 'dashboard', {}), ('Báo cáo', 'bao_cao', {}))


def ram(pid):
    """MB RAM riêng của một tiến trình và mọi con cháu (Pss: phần dùng chung chia đều)."""
    tong, cho = 0, [pid]
    while cho:
        p = cho.pop()
        with contextlib.suppress(OSError, TypeError):
            with open(f'/proc/{p}/smaps_rollup') as f:
                tong += int(re.search(r'^Pss:\s+(\d+)', f.read(), re.M)[1])
            for t in os.listdir(f'/proc/{p}/task'):  # con có thể do luồng phụ sinh ra
                with contextlib.suppress(OSError), open(f'/proc/{p}/task/{t}/children') as f:
                    cho += map(int, f.read().split())
    return tong // 1024


def bom(t, n):
    """Chép thêm n đơn, n/4 khách có sẵn, rải đều 365 ngày qua. Ghi thẳng cho nhanh, sổ tính sẵn để máy chủ tự dựng lại lúc mở."""
    from crm import core
    c = sqlite3.connect(t.db_path, timeout=30)
    c.create_function('bo_dau', 1, core.bo_dau, deterministic=True)
    core._bo_dau_bang(c)
    c.execute('PRAGMA synchronous=OFF')
    k, day = max(1, n // 4), 'WITH RECURSIVE s(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM s WHERE i<?) '
    c.execute(day + """INSERT INTO customers(name,phone,source,status,owner_id,created,updated,area)
        SELECT 'Khách bịa '||i,'07'||printf('%08d',i),'Zalo','Đang CSKH',?+i%2,datetime('now','localtime','-'||(i%365)||' days'),datetime('now','localtime'),'Hà Nội' FROM s""", (k, min(t.id1, t.id2)))
    dau = c.execute("SELECT MIN(id) FROM customers WHERE phone LIKE '07%'").fetchone()[0]
    truoc = c.execute('SELECT COALESCE(MAX(id),0) FROM orders').fetchone()[0]
    c.execute(day + """INSERT INTO orders(id,customer_id,user_id,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered,closed_at)
        SELECT ?+i,?+i%?,?+i%2,1,'Dầu gội',320000,350000,'Khách bịa','07'||printf('%08d',1+i%?),'1 Phố Mẫu','COD',date('now','localtime','-'||(i%365)||' days'),'Giao thành công',
        strftime('%Y-%m-%dT%H:%M:%S','now','localtime','-'||(i%365+3)||' days'),date('now','localtime','-'||(i%365)||' days'),strftime('%Y-%m-%dT%H:%M:%S','now','localtime','-'||(i%365)||' days') FROM s""", (n, truoc, dau, k, min(t.id1, t.id2), k))
    c.execute('INSERT INTO don_dong(order_id,ma,so_luong,gia) SELECT id,?,1,320000 FROM orders WHERE id>?', ('goi', truoc))
    c.execute("INSERT INTO activities(customer_id,user_id,type,content,created) SELECT customer_id,user_id,'don','Tạo đơn #'||id,created FROM orders WHERE id>?", (truoc,))
    c.commit(), c.close()


def don(co_san=0, nguoi=8):
    os.environ.setdefault('KIEM_DU_AN', os.path.join(GOC, 'du_an', 'an-cung'))
    sys.path.insert(0, os.path.join(GOC, 'loi'))
    import kiem_tra as K
    with K.Nhom('do') as t:
        print(f'Máy chủ rỗng: {ram(t.sv.pid)} MB RAM')
        if co_san:
            t.sv.terminate(), t.sv.wait()
            g = time.time()
            bom(t, co_san)
            print(f'Bơm {co_san:,} đơn bịa: {time.time() - g:.0f} giây, tệp {os.path.getsize(t.db_path) >> 20} MB'.replace(',', '.'))
            env = {**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': t.db_path, 'CRM_PORT': str(t.port), 'CRM_HOST': '127.0.0.1', 'PYTHONUTF8': '1'}
            for lan in ('lần đầu, có dựng sổ tính sẵn', 'lần sau'):
                t.sv.terminate(), t.sv.wait()
                g, ma = time.time(), 503
                t.sv = subprocess.Popen([sys.executable, os.path.join(K.ROOT, 'server.py')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                while ma == 503 and time.time() - g < 600:
                    with contextlib.suppress(OSError):
                        ma = t.la.get('me')[0]
                    time.sleep(.05)
                print(f'Mở lại {lan}: {time.time() - g:.1f} giây, tệp {os.path.getsize(t.db_path) >> 20} MB, RAM {ram(t.sv.pid)} MB')
        for ten, p, q in MAN:
            tg = []
            for _ in range(4):  # thêm một khách, một đơn trước mỗi lần đọc để bộ nhớ đệm câu trả lời không che số thật
                t.don(t.khach())
                g, (ma, d) = time.perf_counter(), t.ql.get(p, **q)
                tg.append(time.perf_counter() - g)
            print(f'{ten}: lần đầu {tg[0] * 1000:.0f} ms, các lần sau {statistics.median(tg[1:]) * 1000:.0f} ms' + ('' if ma == 200 else f' HỎNG {ma} {d}'))
        may = [K.May(t.port) for _ in range(nguoi)]
        [m.post('login', username='sale1', password=t.mk) for m in may]
        so = cung_luc(may, 10, lambda m, i: m.get('khach', trang=1 + i))  # mỗi lượt một trang khác nhau: bộ nhớ đệm không trả lời thay được
        print(f'{nguoi} người lật danh sách khách: {so / 10:.0f} lượt đọc mỗi giây')
        bam(may, t.sv.pid, K.ng(3))
        if co_san:
            g = time.time()
            subprocess.run([sys.executable, '-c', 'from crm import sao_luu; print(sao_luu.tao())'], cwd=K.ROOT, env=env, check=True, stdout=subprocess.DEVNULL)
            print(f'Một lần sao lưu đủ: {time.time() - g:.0f} giây')


def cung_luc(may, giay, viec):
    """Mọi người trong may cùng làm viec(người, số thứ tự) liên tục trong giay. Trả tổng số lượt."""
    so, het = itertools.count(1), time.time() + giay

    def chay(m):
        while time.time() < het:
            viec(m, next(so))
    ds = [threading.Thread(target=chay, args=(m,)) for m in may]
    [x.start() for x in ds], [x.join() for x in ds]
    return next(so) - 1


def bam(may, pid, eta):
    """Mỗi người trong may bấm tạo đơn liên tục, mỗi đơn một khách mới. pid: tiến trình cần đo."""
    tg, hong = [], []

    def mot(m, i):
        g = time.perf_counter()
        ma, d = m.post('don/tao', khach_moi={'name': f'Người mua {i}', 'phone': f'08{i:08d}'}, ma_gui=f'do-suc-chiu-{i}', dong=[{'ma': 'goi', 'so_luong': 1}], discount=0, ship=30000,
                       receiver='Hoa', phone=f'08{i:08d}', address='1 Phố Mẫu', pay='COD', eta=eta, checklist=[True] * 8)
        (tg if ma == 200 else hong).append(time.perf_counter() - g if ma == 200 else d)

    def cpu():
        with open(f'/proc/{pid}/stat') as f:
            return sum(map(int, f.read().rsplit(')', 1)[1].split()[11:13])) / os.sysconf('SC_CLK_TCK')
    bd, c0 = time.time(), cpu()
    cung_luc(may, GIAY, mot)
    lau = time.time() - bd
    if hong:
        print('Lỗi đầu tiên:', hong[0])
    if not tg:
        sys.exit('Không tạo được đơn nào')
    tg.sort()
    print(f'{len(may)} người bấm tạo đơn: {len(tg) / lau:.0f} đơn mỗi giây, giữa {tg[len(tg) // 2] * 1000:.0f} ms, 95% dưới {tg[int(len(tg) * .95)] * 1000:.0f} ms, tiến trình đo dùng {(cpu() - c0) / lau * 100:.0f}% một nhân, hỏng {len(hong)}, RAM {ram(pid)} MB')


class QuaTrungTam:  # gọi vào dự án An Cung qua Trung tâm
    def __init__(self, cong, ck=''):
        self.c, self.ck = http.client.HTTPConnection('127.0.0.1', cong, timeout=60), ck

    def goi(self, duong, b):
        self.c.request('POST', duong, json.dumps(b), {'X-CRM': '1', 'Cookie': self.ck})
        r = self.c.getresponse()
        d = r.read()
        for k, v in r.getheaders():
            if k.lower() == 'set-cookie' and v.startswith('hp'):
                self.ck = v.split(';')[0]
        return r.status, d.decode('utf-8', 'replace')[:300] if r.status != 200 else d

    def post(self, p, **b):
        return self.goi('/an-cung/api/' + p, b)


def khach(so=3, cho=60):  # dòng tạo đơn ở cuối: RAM gồm cả dự án con, nhân máy chỉ tính Trung tâm
    with tempfile.TemporaryDirectory(prefix='do-khach-') as tam:
        ds, link = [], secrets.token_urlsafe(24)
        try:
            for i in range(so):
                d = os.path.join(tam, f'k{i}')
                shutil.copytree(os.path.join(GOC, 'du_an', 'an-cung'), os.path.join(d, 'du_an', 'an-cung'))
                with open(os.path.join(d, 'goi.json'), 'w', encoding='utf-8') as f, socket.socket() as s:
                    json.dump({'ma': f'k{i}', 'ten': 'Khách bịa', 'goi': 'thu', 'so_nguoi': 5, 'het_han': '2099-01-01', 'kich_hoat': {'bam': hashlib.sha256(link.encode()).hexdigest(), 'het': '2099-01-01T00:00:00'}}, f)
                    s.bind(('127.0.0.1', 0))
                    cong = s.getsockname()[1]
                env = {**os.environ, 'HP_KHACH': f'k{i}', 'HP_GOI': os.path.join(d, 'goi.json'), 'HP_DU_LIEU': os.path.join(d, 'du-lieu'), 'HP_DU_AN': os.path.join(d, 'du_an'), 'HP_HOST': '127.0.0.1', 'HP_PORT': str(cong), 'PYTHONUTF8': '1'}
                g, het = time.time(), time.time() + 60
                ds.append(subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'chay.py')], cwd=GOC, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True))
                csdl = os.path.join(d, 'du-lieu', 'an-cung', 'crm.db')
                while time.time() < het:  # /healthz nhớ câu trả lời 5 giây nên không dùng để bấm giờ: coi là xong khi dự án đã ghi xong bảng
                    with contextlib.suppress(sqlite3.Error), contextlib.closing(sqlite3.connect(f'file:{csdl}?mode=ro', uri=True)) as c:
                        if c.execute('SELECT 1 FROM so_dau LIMIT 1').fetchone():
                            break
                    time.sleep(.05)
                print(f'Bản {i + 1}: dự án có đủ bảng sau {time.time() - g:.1f} giây')
            time.sleep(cho)  # chờ máy trả bớt RAM sau lúc mở
            r = [ram(p.pid) for p in ds]
            tep = [os.path.getsize(os.path.join(a, x)) for a, _, f in os.walk(os.path.join(tam, 'k0', 'du-lieu')) for x in f]
            print(f'RAM mỗi bản sau {cho} giây: {r} MB. Kho dữ liệu lúc trống: {len(tep)} tệp, {sum(tep) >> 10} KB')
            print('Tiến trình mỗi bản:', len(subprocess.run(['ps', '-o', 'pid=', '--sid', str(ds[0].pid)], capture_output=True, text=True).stdout.split()))
            chu = QuaTrungTam(cong)
            chu.goi('/tt/api/cai', {'ten': 'Chủ', 'ten_dang_nhap': 'chu@thu.vn', 'mat_khau': secrets.token_urlsafe(12), 'link': link})
            with contextlib.closing(sqlite3.connect(os.path.join(tam, f'k{so - 1}', 'du-lieu', 'trung-tam', 'crm.db'))) as c:
                uid = c.execute("SELECT id FROM tai_khoan WHERE vai_he_thong='chu'").fetchone()[0]
            chu.goi('/tt/api/nhan-su/du-an', {'id': uid, 'ma': 'an-cung', 'vai_tro': 'quanly'})
            with contextlib.closing(sqlite3.connect(csdl, timeout=20, isolation_level=None)) as c:
                c.execute("INSERT OR REPLACE INTO san_pham(ma,ten,ngan,gia,gia_duyet) VALUES('goi','Dầu gội','Dầu gội',320000,1)")
            bam([QuaTrungTam(cong, chu.ck) for _ in range(8)], ds[-1].pid, time.strftime('%Y-%m-%d', time.localtime(time.time() + 3 * 86400)))
        finally:
            for p in ds:
                with contextlib.suppress(OSError, subprocess.TimeoutExpired):
                    os.killpg(p.pid, signal.SIGTERM)
                    p.wait(20)


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in ('don', 'khach'):
        sys.exit(__doc__)
    globals()[sys.argv[1]](*map(int, sys.argv[2:]))
