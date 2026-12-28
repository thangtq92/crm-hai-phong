"""Khung việc CRM làm thay với việc giả: một việc một dòng dù chạy cùng lúc, tắt giữa chừng, tình hình đổi trước khi chạy, việc cấm. Khách chặn, quyền, số đo, mức: tu_lam_muc.py."""
import datetime as dt
import json
import os
import secrets
import subprocess
import sys
import threading
import time

from kiem.hang import ROOT

# Việc giả đọc tình hình từ bảng settings, khóa tl_<mã>: {đối tượng: {...}}. Làm việc là ghi một dòng nhật ký
GIA = '''
import json
import os
import time

from crm import core, tu_lam
from crm.tu_lam import viec

tu_lam.vong_lap = lambda: None  # bài kiểm tự gọi quét, không để vòng nền chen vào


def _tt(ma):
    def doc(db, i):
        r = db.execute('SELECT value FROM settings WHERE key=?', ('tl_' + ma,)).fetchone()
        return (json.loads(r[0]) if r else {}).get(i)
    return doc


def _tim(ma):
    return lambda db: list(json.loads((db.execute('SELECT value FROM settings WHERE key=?', ('tl_' + ma,)).fetchone() or ['{}'])[0]))


def _soan(db, i, tt):
    return dict(ten='Việc ' + i, can_cu='Số đang là ' + str(tt.get('so')) + ', gọi 0900000123', mo_ta='Sẽ làm', lam={'chu': 'Chào khách', 'so': tt.get('so')}, giao=tt.get('giao'), duong=tt.get('duong', '#viec'))


def _ghi(ten):
    def lam(db, d):
        if d['lam']['so'] == 'loi':
            raise ValueError('Chị Hoa 0900000123')
        if d['lam']['so'] == 'lau':
            time.sleep(.4)
        core.nhat_ky(db, d['nguoi'], ten, d['doi_tuong'] + ':' + d['lam']['chu'])
    return lam


def _gui(d):
    with open(os.path.join(os.path.dirname(os.environ['CRM_DB']), 'gui.txt'), 'a') as f:
        f.write(d['doi_tuong'] + '\\\\n')
    if d['lam']['so'] == 'loi':
        raise OSError('mất mạng')
    return 'ma-1'


def _cam(db, d):
    try:
        db.execute(d['lam']['so'])
    except Exception:
        pass  # việc cố tình nuốt lỗi


khung = lambda db, d: True if (d['lam']['so'] or 0) != 9 else 'Quá 5 lần trong ngày'
viec('thu_lam', 'Việc thử', 'giao_viec', trang_thai=_tt('thu_lam'), soan=_soan, chay=_ghi('Thử chạy'), tim=_tim('thu_lam'), khung=khung, hoan=_ghi('Thử hoàn'), sua='chu', toi_da=3)
viec('thu_gui', 'Gửi thử', 'gui_tin', trang_thai=_tt('thu_gui'), soan=_soan, chay=_ghi('Thử gửi'), tim=_tim('thu_gui'), khung=khung, gui=_gui, toi_da=2,
     khach=lambda db, i: (_tt('thu_gui')(db, i).get('kh'), _tt('thu_gui')(db, i).get('sdt')))
viec('thu_cam', 'Lách rào', 'ghi_so', trang_thai=_tt('thu_cam'), soan=_soan, chay=_cam, tim=_tim('thu_cam'))
viec('thu_gia', 'Cần quyền giá', 'ghi_so', trang_thai=_tt('thu_gia'), soan=_soan, chay=_ghi('Thử giá'), tim=_tim('thu_gia'), quyen='cd_gia')
viec('thu_xem', 'Lỡ ghi lúc xem', 'ghi_so', trang_thai=lambda db, i: db.execute("UPDATE customers SET name='hỏng'") and {}, soan=_soan, chay=_ghi('x'), tim=lambda db: ['1'])

raise RuntimeError('tệp hỏng ở cuối')
'''.replace('\\\\n', '\\n')

DAU = """import sys, json; sys.path.insert(0, sys.argv[1])
from crm import core, du_an, tu_lam as tl
from crm.tu_lam import _chay, _do
core.db(); tl.nap(); V = tl.SO
"""
CAM = {'giảm giá': ("UPDATE orders SET discount=5", "UPDATE san_pham SET gia=1", "INSERT INTO orders(total) VALUES(1)", "UPDATE don_dong SET gia=0"), 'trả tiền': ("UPDATE orders SET paid_at='x'",),
       'xóa dữ liệu': ("DELETE FROM customers", "DROP TABLE tasks"), 'đổi quyền': ("UPDATE users SET role='quanly'", "UPDATE vai_tro SET quyen='[]'", "INSERT INTO settings(key,value) VALUES('a','1')"),
       'đổi mức tự làm': ("UPDATE tu_lam_viec SET muc=3",), 'tự lưu giữa chừng': ("COMMIT",)}


def _vi_du():
    """Đoạn mã mẫu trong TU-LAM.md, để tài liệu luôn chạy được."""
    with open(os.path.join(ROOT, 'TU-LAM.md'), encoding='utf-8') as f:
        return f.read().split('```python\n')[1].split('```')[0]


def _gia(d):
    with open(os.path.join(d, 'tu_lam.py'), 'w', encoding='utf-8') as f:
        f.write(GIA.replace('raise RuntimeError', _vi_du() + '\nraise RuntimeError'))


def _cho(fn, giay=15):
    het = time.time() + giay
    while time.time() < het:
        if fn():
            return True
        time.sleep(.05)
    return False


class Bo:
    """Thao tác hay dùng trên máy chủ thử."""
    def __init__(self, t):
        self.t = t

    def tt(self, ma, **ds):
        self.t.sql('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', 'tl_' + ma, json.dumps(ds))

    def may(self, ma, cho=True):
        """Chạy đoạn mã trong máy riêng, cùng dữ liệu với máy chủ thử."""
        p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', '-c', DAU + ma, ROOT], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', env={**os.environ, 'CRM_DU_AN': self.t.du_an, 'CRM_DB': self.t.db_path})
        if not cho:
            return p
        ra, loi = p.communicate(timeout=60)
        if p.returncode:
            raise RuntimeError(loi[-1500:])
        return ra.strip()

    def quet(self, ma):
        self.may(f"_chay.quet(V['{ma}'])")

    def dx(self, ma, i, cot='kq'):
        r = self.t.sql(f'SELECT {cot} FROM tu_lam_dx WHERE viec=? AND doi_tuong=? ORDER BY id DESC', ma, i)
        return (r[0][0] if len(r[0]) == 1 else r[0]) if r else None

    def bam(self, ma, i, m=None, **b):
        so, dau = self.dx(ma, i, 'id,dau')
        return (m or self.t.ql).post('tu_lam/chay', **{'id': so, 'dau': dau, **b})

    def lam(self, i, ten='Thử chạy'):
        return self.t.sql('SELECT COUNT(*) FROM nhat_ky WHERE viec=? AND chi_tiet LIKE ?', ten, i + ':%')[0][0]

    def muc(self, ma, m, ngay=0):
        self.t.sql('INSERT OR REPLACE INTO tu_lam_viec(ma,muc,muc_tu) VALUES(?,?,?)', ma, m, (dt.datetime.now() - dt.timedelta(days=ngay, minutes=1)).isoformat(timespec='seconds'))

    def nap_so(self, ma, m, n, kq, sai=0):
        """n dòng đã xong ở mức m, sai dòng đầu bị báo sai."""
        luc = dt.datetime.now().isoformat(timespec='seconds')
        goc = secrets.token_hex(3)
        for k in range(n):
            self.t.sql('INSERT INTO tu_lam_dx(viec,doi_tuong,dot,muc,kq,sai,tao,luc) VALUES(?,?,?,?,?,?,?,?)', ma, f'{goc}{k}', 'nạp', m, kq, int(k < sai), luc, luc)


def kiem(t):
    b = Bo(t)
    khai(t, b)
    soan_chay(t, b)
    cung_luc(t, b)
    tat_giua_chung(t, b)
    viec_cam(t, b)
    vi_du(t, b)


kiem.chep, kiem.sua_khai = True, _gia


def khai(t, b):
    ma = """def thu(**k):
    try: tl.viec(**{**dict(ma='a1', ten='A', loai='ghi_so', trang_thai=1, soan=1, chay=1), **k}); return ''
    except ValueError as e: return str(e)
print(json.dumps([thu(loai=l) for l in tl.CAM] + [thu(loai='la'), thu(ma='thu_lam'), thu(ma='A b'), thu(loai='gui_tin'), thu(loai='giao_goi'), thu(toi_da=2), thu(toi_da=3, khung=1, tim=1), thu(quyen='khong_co'), thu()]))"""
    r = json.loads(b.may(ma))
    t.ok('năm loại việc cấm không khai được', len(r) == 14 and all('không bao giờ tự' in x for x in r[:5]), r[:5])
    t.ok('khai thiếu, khai sai bị chặn ngay lúc nạp; khai đủ thì được', all(r[5:-1]) and r[-1] == '', r[5:])
    d = t.ql.get('tu_lam')[1]
    t.ok('tệp khai hỏng ở cuối: các việc khai trước vẫn chạy, màn báo có tệp hỏng', [x['ma'] for x in d['ds']][:2] == ['thu_lam', 'thu_gui'] and d['hong'] == 1, d)
    t.ok('mọi việc mới đều ở mức 1', all(x['muc'] == 1 for x in d['ds']))
    kho = os.path.join(ROOT, 'crm', 'tu_lam')
    t.ok('lõi chưa kèm việc thật nào', not [f for f in os.listdir(kho) if f.endswith('.py') and not f.startswith('_')])


def soan_chay(t, b):
    ok, ql = t.ok, t.ql
    b.tt('thu_lam', a={'so': 1}, h={'so': 'loi'}, c={'so': 1}, d={'so': 1}, e={'so': 1})
    b.quet('thu_lam')
    ok('mức 1 chỉ soạn, không chạy', b.dx('thu_lam', 'a') == 'cho' and b.lam('a') == 0)
    d = {x['doi_tuong']: x for x in ql.get('tu_lam/dx', ma='thu_lam')[1]['ds']}['a']
    ok('đề xuất đủ căn cứ, việc định làm; số điện thoại bị che', d['ten'] == 'Việc a' and d['mo_ta'] == 'Sẽ làm' and '(số)' in d['can_cu'] and '0900000123' not in json.dumps(d), d)
    b.quet('thu_lam')
    ok('quét lại không thêm dòng', t.sql("SELECT COUNT(*) FROM tu_lam_dx WHERE viec='thu_lam'") == [(5,)])

    # Tình hình đổi trước khi chạy
    b.tt('thu_lam', a={'so': 2}, h={'so': 'loi'}, d={'so': 1}, e={'so': 1})
    r = b.bam('thu_lam', 'a')
    ok('tình hình đổi: không chạy, soạn lại theo số mới', r[0] == 200 and r[1]['chay'] is False and 'đã đổi' in r[1]['ly_do'] and b.lam('a') == 0 and '2' in b.dx('thu_lam', 'a', 'can_cu') and b.dx('thu_lam', 'a', 'lan_soan') == 2, r)
    ok('gửi dấu của bản cũ thì không chạy', b.bam('thu_lam', 'a', dau='cu')[1]['chay'] is False and b.lam('a') == 0)
    r = b.bam('thu_lam', 'c')
    ok('không còn cần thì bỏ, không chạy', r[1]['chay'] is False and r[1]['dx'] is None and b.dx('thu_lam', 'c') == 'het' and b.lam('c') == 0, r)
    r = b.bam('thu_lam', 'a')
    ok('xem lại rồi bấm thì chạy, ghi là giữ nguyên, có người, có lúc', r[1]['chay'] is True and b.lam('a') == 1 and b.dx('thu_lam', 'a', 'kq')[:3] == 'giu' and b.dx('thu_lam', 'a', 'nguoi') and b.dx('thu_lam', 'a', 'luc'), r)
    ok('bấm lần nữa bị chặn, không làm hai lần', b.bam('thu_lam', 'a')[0] == 409 and b.lam('a') == 1)
    b.quet('thu_lam')
    ok('quét lại không mở lại việc đã xong trong đợt', b.dx('thu_lam', 'a') == 'giu')
    r = b.bam('thu_lam', 'd', chu='Chào anh')
    ok('sửa chữ rồi chạy: ghi là sửa, làm theo chữ mới', b.dx('thu_lam', 'd') == 'sua' and t.sql("SELECT chi_tiet FROM nhat_ky WHERE chi_tiet LIKE 'd:%'") == [('d:Chào anh',)], r)
    i = b.dx('thu_lam', 'e', 'id')
    ok('bỏ phải có lý do, bỏ rồi thì không chạy được', ql.post('tu_lam/bo', id=i)[0] == 400 and ql.post('tu_lam/bo', id=i, ly_do='Khách đã gọi')[0] == 200 and b.dx('thu_lam', 'e') == 'bo' and b.bam('thu_lam', 'e')[0] == 409)
    r = b.bam('thu_lam', 'h')
    ok('chạy lỗi: ghi hỏng, câu báo không lộ chi tiết', r[0] == 200 and r[1]['chay'] is False and b.dx('thu_lam', 'h') == 'hong' and 'Hoa' not in json.dumps(r[1], ensure_ascii=False), r)
    with open(os.path.join(t.tmp.name, 'loi.log'), encoding='utf-8') as f:
        nk = f.read()
    ok('Sổ lỗi có loại lỗi, không có tên, số khách', 'ValueError' in nk and 'Hoa' not in nk and '0900000123' not in nk, nk[-400:])
    # Dữ liệu đã hỏng thì quét không tự chạy lại dù ở mức 2
    b.muc('thu_lam', 2)
    b.quet('thu_lam')
    ok('dòng hỏng không bao giờ tự chạy lại', b.dx('thu_lam', 'h') == 'hong')
    b.muc('thu_lam', 1)
    b.quet('thu_xem')
    ok('hàm xem xét lỡ ghi dữ liệu thì bị chặn', b.dx('thu_xem', '1') is None and not t.sql("SELECT 1 FROM customers WHERE name='hỏng'"))


def cung_luc(t, b):
    ok = t.ok
    b.tt('thu_lam', c1={'so': 'lau'}, c2={'so': 'lau'})
    b.quet('thu_lam')
    kq = []
    ds = [threading.Thread(target=lambda: kq.append(b.bam('thu_lam', 'c1'))) for _ in range(4)]
    [x.start() for x in ds], [x.join() for x in ds]
    ok('bốn người bấm cùng lúc: một lần chạy', sorted(x[0] for x in kq) == [200, 409, 409, 409] and b.lam('c1') == 1, kq)
    b.tt('thu_lam', **{f'm{i}': {'so': 1} for i in range(12)}, c2={'so': 'lau'})
    b.muc('thu_lam', 2)
    ps = [b.may("_chay.quet(V['thu_lam'])", cho=False) for _ in range(3)]
    loi = [p.communicate(timeout=60)[1] for p in ps]
    r = t.sql("SELECT COUNT(*), COUNT(DISTINCT doi_tuong), SUM(kq='tu_chay') FROM tu_lam_dx WHERE viec='thu_lam' AND (doi_tuong LIKE 'm%' OR doi_tuong='c2')")[0]
    ok('ba máy quét cùng lúc: mỗi việc một dòng, chạy đúng một lần', r == (13, 13, 13) and all(b.lam(f'm{i}') == 1 for i in range(12)) and b.lam('c2') == 1, (r, loi))
    t.sql("INSERT OR IGNORE INTO tu_lam_dx(viec,doi_tuong,dot,tao) SELECT viec,doi_tuong,dot,tao FROM tu_lam_dx WHERE doi_tuong='m1'")
    ok('cơ sở dữ liệu tự chặn dòng trùng', t.sql("SELECT COUNT(*) FROM tu_lam_dx WHERE doi_tuong='m1'") == [(1,)])
    b.tt('thu_lam', k1={'so': 9}, k2={'so': 3})
    b.quet('thu_lam')
    ok('mức 2: trong giới hạn thì tự chạy, vượt thì để người bấm kèm lý do', b.dx('thu_lam', 'k2') == 'tu_chay' and b.dx('thu_lam', 'k1', 'kq,ly_do') == ('cho', 'Quá 5 lần trong ngày'), b.dx('thu_lam', 'k1', 'kq,ly_do'))
    b.muc('thu_lam', 3)
    b.quet('thu_lam')
    ok('mức 3: tự làm hẳn', b.dx('thu_lam', 'k1') == 'tu_chay')
    b.muc('thu_lam', 1)
    t.sql("INSERT INTO tu_lam_dx(viec,doi_tuong,dot,kq,tao,luc) VALUES('thu_lam','ket','x','dang','2026-01-01T00:00:00','2026-01-01T00:00:00')")
    b.may('_chay.don_ket()')
    ok('máy tắt giữa lúc chạy: ghi hỏng để người kiểm, không tự làm lại', b.dx('thu_lam', 'ket') == 'hong')


def tat_giua_chung(t, b):
    ok, ql = t.ok, t.ql
    b.muc('thu_lam', 2)
    b.tt('thu_lam', **{f't{i:02}': {'so': 'lau'} for i in range(12)})
    dem = lambda: t.sql("SELECT COUNT(*) FROM nhat_ky WHERE viec='Thử chạy' AND chi_tiet LIKE 't__:%'")[0][0]  # noqa: E731
    ql.post('tu_lam/quet', ma='thu_lam')  # quét ngay trong máy chủ, như lúc chạy thật
    _cho(lambda: dem() >= 2)
    r = ql.post('tu_lam/tat', ma='*', tat=True)
    luc_tat = dem()
    time.sleep(1.5)  # đủ cho ba việc nữa nếu lượt quét chưa dừng
    ok('nút tắt tất cả giữa lượt quét: không việc nào chạy tiếp', r[0] == 200 and 2 <= luc_tat < 12 and dem() == luc_tat, (r, luc_tat, dem()))
    ok('đang tắt: người bấm cũng không chạy, không quét được', ql.post('tu_lam/quet', ma='thu_lam')[0] == 409 and ql.get('tu_lam')[1]['tat_ca'] is True)
    b.quet('thu_gui')
    ok('tắt tất cả thì việc khác cũng dừng', b.may("db = core.db(); print([tl.tat(db, m) for m in V].count(False))") == '0')
    ok('bật lại', ql.post('tu_lam/tat', ma='*', tat=False)[0] == 200)
    b.muc('thu_lam', 1)
    b.quet('thu_lam')
    ql.post('tu_lam/tat', ma='thu_lam', tat=True)
    ok('tắt một việc: việc đó không chạy, việc khác vẫn bật', b.bam('thu_lam', 't11')[0] == 409 and [x['tat'] for x in ql.get('tu_lam')[1]['ds']][:2] == [True, False])
    ql.post('tu_lam/tat', ma='thu_lam', tat=False)
    # Việc phải gửi ra ngoài: tắt sau khi giữ dòng, trước khi gửi
    b.tt('thu_gui', g1={'so': 1, 'sdt': '0900000201'})
    b.quet('thu_gui')
    ra = b.may("""with _chay._ghi() as db:
    r = _chay.soan(db, V['thu_gui'], 'g1'); _chay._nhan(db, V['thu_gui'], r, None); _do.dat_tat(db, 'thu_gui', True, None)
_chay._chay_gui(V['thu_gui'], r['id'], 'tu_chay')
print(core.db().execute('SELECT kq FROM tu_lam_dx WHERE id=?', (r['id'],)).fetchone()[0])""")
    tep = os.path.join(t.tmp.name, 'gui.txt')
    ok('tắt ngay trước lúc gửi: không gửi, dòng về chờ', ra == 'cho' and not os.path.exists(tep), ra)
    ql.post('tu_lam/tat', ma='thu_gui', tat=False)


def viec_cam(t, b):
    ds = [(vi, s) for vi, l in CAM.items() for s in l]
    b.tt('thu_cam', **{f'x{i}': {'so': s} for i, (_, s) in enumerate(ds)}, y={'so': "UPDATE customers SET note='được' WHERE id=-1"})
    khach = t.khach()
    b.quet('thu_cam')
    kq = [b.bam('thu_cam', f'x{i}')[1] for i in range(len(ds))]
    t.ok('việc cấm bị chặn trong khung kể cả khi hàm nuốt lỗi', all(k['chay'] is False and k['ly_do'] == f'Đã chặn: CRM không được tự {vi}' for k, (vi, _) in zip(kq, ds)), [(s, k) for k, (vi, s) in zip(kq, ds) if vi not in k['ly_do']])
    t.ok('dữ liệu còn nguyên, câu lệnh thường vẫn chạy', t.ql.get('khach/xem', id=khach)[0] == 200 and t.sql("SELECT COUNT(*) FROM users WHERE role='quanly'") == [(1,)] and b.bam('thu_cam', 'y')[1]['chay'] is True)
    t.ok('chặn xong thì máy chủ vẫn ghi, xóa bình thường', t.khach() and [t.ql.post('tu_lam/gio', ma='thu_cam', buoc=x)[0] for x in ('bat_dau', 'bo')] == [200, 200])


def vi_du(t, b):
    """Việc mẫu trong tài liệu: soạn đúng khách, chạy ra đúng một việc, hết cần thì thôi."""
    k = t.khach(t.s1)
    t.sql('DELETE FROM tasks WHERE customer_id=?', k)
    t.sql("UPDATE customers SET owner_id=?, created=datetime('now','localtime','-2 day') WHERE id=?", t.id1, k)
    b.quet('goi_khach_moi')
    dem = lambda: t.sql('SELECT COUNT(*),MIN(owner_id) FROM tasks WHERE customer_id=?', k)[0]  # noqa: E731
    t.ok('mã mẫu trong tài liệu: soạn đúng người, chưa làm gì', b.dx('goi_khach_moi', str(k), 'kq,giao') == ('cho', t.id1) and dem()[0] == 0, b.dx('goi_khach_moi', str(k), 'kq,giao'))
    r = b.bam('goi_khach_moi', str(k), t.s1)
    t.ok('mã mẫu trong tài liệu: người phụ trách bấm thì ra một việc', r[1].get('chay') is True and dem() == (1, t.id1), (r, dem()))
