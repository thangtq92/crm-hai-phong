"""Kiểm phần RAM và lưu trữ của Trung tâm: kết nối dùng chung không sót, bản sao nén kiểu mới và cũ đều khôi phục được, bản tuần dùng chung tệp vẫn khôi phục được,
số đo gộp theo ngày không mất lượt nào, tệp nhiều chỗ trống tự nhỏ lại. Chạy: python -X utf8 -B trung_tam/kiem/ram_luu_tru_kiem.py"""
import contextlib
import gc
import glob
import gzip
import json
import lzma
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
tam = tempfile.mkdtemp(prefix='hp-ram-')
os.environ['HP_DU_LIEU'] = os.path.join(tam, 'du-lieu')
os.makedirs(os.path.join(tam, 'du-lieu', 'trung-tam'))
from trung_tam import kho_sao, nen, noi, suc_khoe  # noqa: E402

so, sai, MB, nt = 0, [], 2**20, noi.nen_tep


def kt(ten, dung, ct=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('SAI ', ten, ct)


# ---------- Kết nối dùng chung ----------
tep = [os.path.join(tam, f'{i}.db') for i in range(3)]
for t in tep:
    with contextlib.closing(sqlite3.connect(t)) as c:
        c.execute('PRAGMA journal_mode=WAL')
        c.execute('CREATE TABLE a(v)')
        c.execute('INSERT INTO a VALUES(1)')
        c.commit()


def dang_mo():
    gc.collect()
    n = 0
    for g in (o for o in gc.get_objects() if isinstance(o, sqlite3.Connection)):
        with contextlib.suppress(sqlite3.ProgrammingError):  # đã đóng
            g.total_changes
            n += 1
    return n


def lam(tra):
    for t in tep:
        noi.muon(t).execute('SELECT v FROM a').fetchone()
    if tra:
        noi.nha()


goc = dang_mo()
for _ in range(10):
    ds = [threading.Thread(target=lam, args=(True,)) for _ in range(20)]
    [t.start() for t in ds]
    [t.join() for t in ds]
kt('200 lượt mở màn trên ba tệp: chỉ còn vài kết nối để sẵn', dang_mo() - goc <= noi.SAN * len(tep), (goc, dang_mo()))
ds = [threading.Thread(target=lam, args=(False,)) for _ in range(20)]
[t.start() for t in ds]
[t.join() for t in ds]
kt('luồng quên trả thì tắt luồng là đóng, không sót', dang_mo() - goc <= noi.SAN * len(tep), dang_mo())
c = noi.muon(tep[0])
c.execute('BEGIN')
c.execute('INSERT INTO a VALUES(2)')
noi.nha()
kt('việc đứt giữa chừng: phần dở bị bỏ, không lẫn sang lượt sau', noi.muon(tep[0]).execute('SELECT COUNT(*) FROM a').fetchone()[0] == 1 and not noi.muon(tep[0]).in_transaction)
a, b = noi.muon(tep[1]), noi.muon(tep[1])
kt('một luồng xin hai lần vẫn là một kết nối', a is b)
noi.nha()
d1 = noi.dau(tep[2])
kt('chưa ai lưu thì dấu giữ nguyên', noi.dau(tep[2]) == d1)
subprocess.run([sys.executable, '-c', f"import sqlite3; c = sqlite3.connect({tep[2]!r}); c.execute('INSERT INTO a VALUES(3)'); c.commit(); c.close()"], check=True)
d2 = noi.dau(tep[2])
kt('chương trình khác lưu vào tệp thì dấu đổi ngay', d2 != d1, (d1, d2))
noi.rut()
kt('dọn hết thì không còn kết nối nào, dấu cũ không dùng lại được', dang_mo() == goc and noi.dau(tep[2]) not in (d1, d2), dang_mo())
noi.rut()

# ---------- Bản sao lưu: kiểu cũ, kiểu mới, bản tuần dùng chung tệp ----------
ma = next(d for d in sorted(glob.glob(os.path.join(GOC, 'du_an', '*'))) if os.path.isfile(d + '/du_an.json') and not os.path.basename(d).startswith('_') and json.load(open(d + '/du_an.json', encoding='utf-8')).get('loai') != 'dich_vu')
sao = os.path.join(tam, 'du-lieu', 'mot', 'sao-luu')
os.makedirs(sao)


def ban(ten, khach):
    f = os.path.join(sao, ten)
    with contextlib.closing(sqlite3.connect(f)) as c:
        c.executescript('CREATE TABLE users(id INTEGER PRIMARY KEY, pw TEXT); CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT); CREATE TABLE orders(id INTEGER PRIMARY KEY); INSERT INTO users VALUES(1, \'x\')')
        c.executemany('INSERT INTO customers(name) VALUES(?)', [(f'Khách mẫu {i}',) for i in range(khach)])
        c.commit()
    os.utime(f, (time.time() - 7200,) * 2)
    return f


def khoi_phuc(f, khach):
    """Chạy đúng lệnh khôi phục của dự án vào một chỗ trống, đếm lại số khách."""
    dich = os.path.join(tam, 'kp', f'{so}', 'crm.db')
    os.makedirs(os.path.dirname(dich))
    with contextlib.closing(sqlite3.connect(dich)) as c:
        c.execute('CREATE TABLE cu(v)')
    p = subprocess.run([sys.executable, '-B', os.path.join(GOC, 'loi', 'khoi_phuc.py'), f], capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'CRM_DU_AN': ma, 'CRM_DB': dich, 'CRM_PORT': '1', 'PYTHONUTF8': '1'})
    with contextlib.closing(sqlite3.connect(dich)) as c:
        n = c.execute('SELECT COUNT(*) FROM customers').fetchone()[0] if p.returncode == 0 else -1
    return n == khach and any('.truoc-khoi-phuc-' in t for t in os.listdir(os.path.dirname(dich))), (n, p.stdout[-200:], p.stderr[-300:])


kt('bản cũ chưa nén vẫn khôi phục được', *khoi_phuc(ban('crm-2026-12-01.db', 11), 11))
f = ban('crm-2026-12-02.db', 12)
with open(f, 'rb') as a, gzip.open(f + '.gz', 'wb') as b:
    b.write(a.read())
os.remove(f)
kt('bản .gz của phần mềm trước khôi phục được', *khoi_phuc(f + '.gz', 12))
f = ban('crm-2026-12-03.db', 13)
with open(f, 'rb') as a, lzma.open(f + '.xz', 'wb') as b:
    b.write(a.read())
os.remove(f)
kt('bản .xz khôi phục được', *khoi_phuc(f + '.xz', 13))
try:
    from compression import zstd
    f = ban('crm-2026-12-04.db', 14)
    with open(f, 'rb') as a, zstd.open(f + '.zst', 'wb') as b:
        b.write(a.read())
    os.remove(f)
    kt('bản .zst khôi phục được', *khoi_phuc(f + '.zst', 14))
except ImportError:
    pass  # Python dưới 3.14 không có zstd; phần mềm cũng không ghi kiểu này
f = ban('crm-2026-12-05.db', 15)
os.link(f, os.path.join(sao, 'tuan-2026-49.db'))
nang = os.path.getsize(f)
bot = nt.nen_sot(nt.ds_ban(sao))
tuan = os.path.join(sao, 'tuan-2026-49.db.xz')
kt('nén xong bản ngày và bản tuần vẫn là một tệp', os.path.samefile(f + '.xz', tuan) and not os.path.exists(f), os.listdir(sao))
kt('báo đúng số byte bớt được, hai tên chỉ tính một lần', 0 < bot < nang * 2.01, (bot, nang))
os.remove(f + '.xz')
kt('bản ngày hết hạn bị dọn, bản tuần vẫn khôi phục được', *khoi_phuc(tuan, 15))
# Hai bản giống hệt nén riêng từ trước (đúng tình trạng máy chủ 28/12): gộp về một tệp, còn đủ hai tên
shutil.copy2(tuan, os.path.join(sao, 'crm-2026-12-05.db.xz'))
n0 = len(os.listdir(sao))
bot = kho_sao.nen_cu()
kt('hai bản giống hệt gộp về một tệp, không mất tên nào', os.path.samefile(tuan, os.path.join(sao, 'crm-2026-12-05.db.xz')) and len(os.listdir(sao)) == n0 and bot >= os.path.getsize(tuan), (bot, os.listdir(sao)))
kt('làm lại lần nữa thì không còn gì để bớt', kho_sao.nen_cu() == 0)
f, that = ban('crm-2026-12-06.db', 16), lzma.open
nt.lzma.open = lambda t, m='rb', **k: that(tuan) if m == 'rb' else that(t, m, **k)  # giả ổ đĩa ghi sai: đọc lại không khớp bản gốc
try:
    nt.nen(f)
    loi = False
except nt.Lech:
    loi = True
nt.lzma.open = that
kt('nén ra tệp sai thì giữ nguyên bản gốc, không để lại tệp dở', loi and os.path.isfile(f) and not glob.glob(sao + '/*.tam') and not os.path.exists(f + nt.GHI))
with open(os.path.join(sao, 'crm-2026-12-07.db.gz'), 'wb') as o:
    o.write(b'\x1f\x8b hong')
kt('bản bị hỏng thì từ chối, dữ liệu đang có giữ nguyên', not khoi_phuc(os.path.join(sao, 'crm-2026-12-07.db.gz'), 0)[0])
with open(tuan, 'rb') as a, open(os.path.join(sao, 'crm-2026-12-08.db.xz'), 'wb') as b:
    b.write(a.read()[:-200])
kt('bản .xz bị cụt đuôi thì từ chối', not khoi_phuc(os.path.join(sao, 'crm-2026-12-08.db.xz'), 0)[0])

# ---------- Mở dự án: không bung bản sao ra đọc khi chạy sau Trung tâm ----------
MO = """import os, sys
sys.path.insert(0, sys.argv[1])
import server
from crm import sao_luu
sao_luu.doc_ban_sao = lambda f: print('DOC-BAN-SAO') or dict(tai_khoan=0)
sao_luu.vong_lap = server.bao_duong = server.don_may.vong_gon = server.kiem_so.vong_lap = lambda *a: None
server.S.serve_forever = lambda *a, **k: None
os._exit(server.main())"""


def mo_du_an(khoa):
    d = os.path.join(tam, 'mo' + khoa[:1])
    os.makedirs(os.path.join(d, 'sao-luu'))
    shutil.copy2(tuan, os.path.join(d, 'sao-luu', 'crm-2026-12-05.db.xz'))
    p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MO, os.path.join(GOC, 'loi')], capture_output=True, text=True, encoding='utf-8', timeout=60,
                       env={**os.environ, 'CRM_DU_AN': ma, 'CRM_DB': os.path.join(d, 'crm.db'), 'CRM_PORT': '0', 'CRM_HOST': '127.0.0.1', 'CRM_KHOA': khoa})
    return p.returncode == 0 and 'đang chạy' in p.stdout, p.stdout.count('DOC-BAN-SAO'), p.stderr[-400:]


r = mo_du_an('ab' * 32)
kt('mở dự án sau Trung tâm: không đọc bản sao lưu nào, vào ngay', r[:2] == (True, 0), r)
r = mo_du_an('')
kt('chạy riêng một dự án, dữ liệu trống: vẫn tìm bản sao để nhắc khôi phục', r[:2] == (True, 1), r)

# ---------- Số đo cũ gộp theo ngày ----------
c = suc_khoe.mo()
o = [0] * (len(suc_khoe.MOC) + 1)
ngay = [nen.lui_ngay(n)[:10] for n in (20, 15, 3)]
for i, n in enumerate(ngay):
    for g in range(24):
        v = o[:]
        v[g % 5] = g + 1
        c.execute('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', (f'{n}T{g:02d}', 'mot', 'GET /api/thu', g + 1, (g + 1) * 10.0, 100 + g, g == 5, json.dumps(v)))
c.commit()
tong = lambda: [tuple(r) for r in c.execute('SELECT substr(gio,1,10),SUM(lan),SUM(tong),MAX(lau),SUM(hong) FROM duong GROUP BY 1 ORDER BY 1')]  # noqa: E731
truoc, p95 = tong(), suc_khoe._toc(c, ngay[0], ngay[1])['duong'][0]
n = suc_khoe.gop_ngay(c)
kt('gộp số đo: từng ngày giữ đúng số lượt, thời gian, lâu nhất, lượt hỏng', n == 2 and tong() == truoc, (n, truoc, tong()))
kt('mốc 95% của ngày đã gộp không đổi', suc_khoe._toc(c, ngay[0], ngay[1])['duong'][0] == p95, p95)
dem = dict(c.execute('SELECT substr(gio,1,10),COUNT(*) FROM duong GROUP BY 1').fetchall())
kt('ngày cũ còn một dòng, ngày gần đây giữ từng giờ', (dem[ngay[0]], dem[ngay[1]], dem[ngay[2]]) == (1, 1, 24), dem)
kt('gộp rồi thì lần sau không làm lại', suc_khoe.gop_ngay(c) == 0)
c.close()

# ---------- Tệp dữ liệu nhiều chỗ trống ----------
f = os.path.join(tam, 'to.db')
with contextlib.closing(sqlite3.connect(f)) as c:
    c.execute('CREATE TABLE a(id INTEGER PRIMARY KEY, v)')
    c.executemany('INSERT INTO a(v) VALUES(?)', [('x' * 4000,) for _ in range(5000)])
    c.commit()
    day = os.path.getsize(f)
    kt('tệp đầy thì không đụng', noi.don_may.thu_nho(f) == 0 and os.path.getsize(f) == day)
    c.execute('DELETE FROM a WHERE id%5')
    c.commit()
    c.execute('BEGIN IMMEDIATE')
    kt('đang có người ghi thì để đêm sau', noi.don_may.thu_nho(f) == 0)
    c.rollback()
bot = noi.don_may.thu_nho(f)
with contextlib.closing(sqlite3.connect(f)) as c:
    con = c.execute('SELECT COUNT(*) FROM a').fetchone()[0]
kt('xóa nhiều thì tệp nhỏ lại thật, dữ liệu đủ', con == 1000 and bot > 14 * MB and day - os.path.getsize(f) == bot, (con, bot, day, os.path.getsize(f)))

noi.nha()
noi.rut()
shutil.rmtree(tam, ignore_errors=True)
print(f'ram_luu_tru_kiem.py: {so - len(sai)}/{so} đạt')
sys.stdout.flush()
os._exit(1 if sai else 0)
