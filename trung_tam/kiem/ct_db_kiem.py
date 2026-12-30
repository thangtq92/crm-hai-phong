"""Kiểm cách xem Cơ sở dữ liệu: đo đúng dòng và dung lượng, không sửa tệp, bảng nào nhớ đệm, bảng nào mã không khai, và chỉ Chủ hệ thống xem được.
Chạy: python -X utf8 -B trung_tam/kiem/ct_db_kiem.py"""
import contextlib
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

DAN = '/tt/api/cau-truc/db'


def bam(t):
    with open(t, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


with May(0) as m:
    kt = m.kt
    os.environ['HP_DU_LIEU'] = m.tam
    sys.path.insert(0, GOC)
    from trung_tam import ct_db as D, ct_db_loai as L
    t = os.path.join(m.tam, 'x #1.db')
    c = sqlite3.connect(t)
    c.executescript('CREATE TABLE orders(id INTEGER PRIMARY KEY, a TEXT); CREATE INDEX i_a ON orders(a); CREATE TABLE don_so(id INTEGER PRIMARY KEY); CREATE TABLE cu_ky(id INTEGER); CREATE TABLE xoa(a TEXT);')
    c.executemany('INSERT INTO orders(a) VALUES(?)', [('khach %d' % i,) for i in range(3000)])
    c.executemany('INSERT INTO xoa VALUES(?)', [('x' * 900,) for _ in range(300)])
    c.commit()
    c.execute('DROP TABLE xoa')
    c.commit()
    c.close()
    truoc = bam(t)
    r = D.do_tep(t)
    o = r['bang']
    try:
        with contextlib.closing(sqlite3.connect(t)) as c:
            co_dbstat = bool(c.execute('SELECT 1 FROM dbstat LIMIT 1').fetchone())
    except sqlite3.OperationalError:  # Python trên Windows; GitHub và máy chủ đều có
        co_dbstat = False
    kt('đếm đúng dòng, dung lượng tính cả chỉ mục' + ('' if co_dbstat else ' (máy này thiếu dbstat, chỉ đếm dòng)'), o['orders'][0] == 3000 and (o['orders'][1] > o['orders'][2] > 4096 if co_dbstat else o['orders'][1:] == [0, 0]) and o['cu_ky'][0] == 0, o)

    class Thieu(sqlite3.Connection):
        def execute(self, sql, *a):
            if 'dbstat' in sql:
                raise sqlite3.OperationalError(LOI_GIA)
            return super().execute(sql, *a)
    goc, nk = sqlite3.connect, []
    with mock.patch.object(D.sqlite3, 'connect', lambda *a, **k: goc(*a, factory=Thieu, **k)), mock.patch.object(D.logging, 'warning', lambda *a, **k: nk.append(a)):
        LOI_GIA = 'no such table: dbstat'
        r0 = D.do_tep(t)
        n0 = len(nk)
        LOI_GIA = 'database disk image is malformed'
        r1 = D.do_tep(t)
    kt('thiếu dbstat thì vẫn đếm dòng, không ghi lỗi', r0['bang']['orders'] == [3000, 0, 0] and r0['bang']['cu_ky'][0] == 0 and not r0['loi'] and not n0 and r0['trong'] == r['trong'], r0)
    kt('lỗi khác khi đo thì vẫn báo và ghi nhật ký', r1['loi'] and len(nk) == 1, r1)
    kt('thấy chỗ trống chưa trả lại, đo không sửa tệp', r['trong'] > 200_000 and bam(t) == truoc, r['trong'])
    with open(os.path.join(m.tam, 'hong.db'), 'wb') as f:
        f.write(b'khong phai du lieu' * 500)
    kt('tệp hỏng thì ghi lỗi, không làm hỏng cả lượt', D.do_tep(os.path.join(m.tam, 'hong.db'))['loi'] and D.do_tep(os.path.join(m.tam, 'khong-co.db'))['loi'])
    tep = {'loi/a.py': dict(vung='loi', lop='trong', dong=10), 'trung_tam/b.py': dict(vung='tt', lop='api', dong=5)}
    d = dict(tep=tep, bang={'orders': 'loi/a.py', 'don_so': 'loi/a.py', 'im': 'loi/a.py', 'tt:nhat_ky': 'trung_tam/b.py'}, chu=['im'], mang=dict(ten=['Hằng ngày'], cua={'loi/a.py': 0, 'orders': 0}),
             day=[['loi/a.py', 'orders', 'doc', 1], ['loi/a.py', 'orders', 'ghi', 1], ['trung_tam/b.py', 'tt:nhat_ky', 'doc', 1], ['loi/a.py', 'don_so', 'doc', 1]],
             phep=[dict(k='ham_thua', ds=[dict(tep='du_an/x/r.py', so=7)]), dict(k='css_thua', ds=[dict(tep='loi/web/a.css', so=3)])], chay={'loi GET /api/don/12': {}, 'loi GET /api/im': {}, 'tt GET /tt/api/nao': {}})
    g = D.dung(d, dict(luc='2026-01-01T00:00:00', noi={'x': [r], 'la': [r]}, lich={'2026-01-01': {'x': 5}}), [['x', 'Dự án X', {}], ['tt', 'Trung tâm', {}]], {('x', 'GET /api/don/#'), ('x', 'GET /api/nao')}, lambda t: 100)
    b = {x['b']: x for x in g['bang']}
    kt('xếp đúng loại, đúng tình trạng', (b['orders']['vai'], b['orders']['tinh'], b['don_so']['vai'], b['im']['tinh'], b['im']['nhac'], b['cu_ky']['tinh'], b['nhat_ky']['vai']) == ('chinh', 'dung', 'dem', 'im', True, 'la', 'nhat_ky'), b)
    kt('thư mục không phải dự án thì không đưa ra', [n['ma'] for n in g['noi']] == ['x'] and list(b['orders']['o']) == ['x'])
    kt('mã gộp đúng, phần nghi thừa về đúng vùng', sum(x['dong'] for x in g['ma']) == 15 and g['thua']['x'] == dict(ham=1, css=0, api=0, tep=0, dong=7) and g['thua']['loi']['css'] == 3, g['thua'])
    kt('đường API ở dự án không tính nhầm cho Trung tâm', dict(g['api']) == {'loi': [2, 1], 'tt': [1, 0]}, dict(g['api']))
    that = json.loads(subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'trung_tam', 'ct_quet.py'), *(os.path.join(GOC, x) for x in ('loi', 'trung_tam', 'du_an'))], capture_output=True, check=True).stdout)
    het = {('tt', k[3:]) if k.startswith('tt:') else ('da', k) for k in that['bang']}
    kt('bảng đã xếp loại đều còn trong mã (bỏ bảng thì bỏ tên ở ct_db_loai.py)', not L.BANG.keys() - het - {('da', 'nhip_bang')}, sorted(L.BANG.keys() - het))
    kt('chữ trong mã không bị nhận nhầm thành bảng', not [k for k in that['bang'] if re.fullmatch(r'(tt:)?(if|not|exists)', k)])
    kt('người khác không xem, không đo được', [m.nguoi(n).get(DAN)[0] for n in ('gd', 'a')] + [m.nguoi('gd').get(DAN + '/ram')[0], m.nguoi('gd').post(DAN + '/do', {})[0]] == [403] * 4)
    q = m.nguoi('chu')

    def dat_luc(luc):
        """Đặt giờ của lần đo trước: máy chậm thì lượt đo tự chạy chen vào, phép kiểm không được tùy vào nhanh chậm."""
        with open(D.TEP + '.kiem', 'w', encoding='utf-8') as f:
            json.dump(D.da_do() | {'luc': luc}, f)
        os.replace(D.TEP + '.kiem', D.TEP)
    dat_luc('')
    kt('bấm Đo lại thì chạy nền', q.post(DAN + '/do', {})[0] == 200)
    han = time.monotonic() + 200  # lượt đọc mã đầu tiên được phép tới 180 giây (cau_truc.quet)
    while time.monotonic() < han:
        ma, r = q.get(DAN)
        if ma == 200 and r['do']['luc'] and not r['do']['dang']:
            break
        time.sleep(.5)
    tt = {x['b']: x for x in r['bang'] if x['kho'] == 'tt'} if ma == 200 else {}
    kt('đo thật: có số của Trung tâm, đủ các tệp', ma == 200 and tt['tai_khoan']['o']['trung-tam'][0] >= 3 and any(n['ma'] == 'trung-tam' and len(n['tep']) >= 2 for n in r['noi']) and len(r['lich']) == 1, str(r)[:300])
    dat_luc(D.bay_gio())
    kt('vừa đo xong thì không đo dồn dập', q.post(DAN + '/do', {})[0] == 400)
    ma, r = q.get(DAN + '/ram')
    kt('nhớ đệm trong RAM', ma == 200 and r['ds'][0]['ma'] == 'trung-tam' and 'trung' in r['ds'][0], r)
