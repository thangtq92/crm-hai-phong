"""RAM và nhịp hỏi: chỗ nhớ có trần byte, mở màn hàng trăm lượt không sót kết nối, ghi nhân lượt đọc không giữ khóa, hỏi lặp trả nhẹ mà có số mới là biết ngay."""
import http.client
import json
import os
import subprocess
import sys

MA = r'''
import gc, sys, threading, time
sys.path.insert(0, sys.argv[1])
from crm import core, don_may
db = core.db()
core._bo_dau_bang(db)
db.execute('CREATE TABLE thu(v INTEGER)')
db.execute('INSERT INTO thu VALUES(0)')
core._dat_dau_bang(db)
db.commit()
core.NHO_MB = 2
dem = []


def hoi(c, i, co=300_000):
    return core.nho(c, f'man{i}', None, lambda: dem.append(i) or [c.execute('SELECT v FROM thu').fetchone()[0], 'x' * co])


with core.doc() as c:
    for i in range(30):
        hoi(c, i)
        hoi(c, 0)  # màn 0 có người xem suốt
    mb = core.bo_nho()['nho_mb']
    print('ba mươi màn nặng vẫn dưới trần:', 1 < mb <= 2 and core.bo_nho()['nho_tran'] == 2)
    print('màn đang có người xem không bị bỏ:', dem.count(0) == 1)
    dem.clear()
    hoi(c, 29)
    hoi(c, 1)
    print('bỏ màn lâu không ai xem trước:', dem == [1])
    hoi(c, 99, 5_000_000)
    print('một màn nặng hơn cả trần vẫn dùng được:', hoi(c, 99)[0] == 0 and len(core._so_nho) == 1)
tong = sum(b for b, _ in core._so_nho.values())
print('tổng byte không lệch sổ:', tong == core._nho_byte[0])
core.don_nho(0)
print('lâu không ai xem thì trả hết:', core._nho_byte[0] == 0 and not core._so_nho and not any(core._nho_chung.values()))
c = None  # biến ở trên còn giữ một kết nối, bỏ ra mới đếm đúng
co = core.co_byte(['x' * 1000] * 5000)
print('ước lượng cỡ sát thật:', 5_000_000 < co < 5_500_000)
chung = core.DaCan([['x' * 1000]] * 5000)
truoc, chung.nang = core.co_byte(chung), 50_000
print('danh sách tự khai cỡ thì tin số đó, chưa khai thì vẫn cân:', truoc > 5_000_000 and core.co_byte(chung) == 50_000 and core.co_byte({'a': chung}) < 60_000)


def ket_noi():
    gc.collect()
    return sum(isinstance(o, core.KetNoiDoc) for o in gc.get_objects())


def mo_man():
    with core.doc() as c:
        c.execute('SELECT v FROM thu').fetchone()


for _ in range(20):
    ds = [threading.Thread(target=mo_man) for _ in range(10)]
    [t.start() for t in ds]
    [t.join() for t in ds]
print('mở màn 200 lượt không sót kết nối:', ket_noi() <= core.DOC_CUNG_LUC + 1 and len(core._kho_doc) <= core.DOC_CUNG_LUC)
core.nghi_bot()
print('vắng người thì đóng hết kết nối đọc:', ket_noi() == 0 and not core._kho_doc)
with core.doc() as c:
    print('đóng rồi mở lại vẫn đọc được:', c.execute('SELECT v FROM thu').fetchone()[0] == 0)
    core.ghi_kem(c, [('INSERT INTO thu VALUES(?)', (7,))])
    ds, c.cho_ghi = c.cho_ghi, ()
    print('đang đọc thì chỉ xếp lại, chưa ghi:', len(ds) == 1 and c.execute('SELECT COUNT(*) FROM thu').fetchone()[0] == 1)
core.ghi_sau(ds)
print('đọc xong mới ghi, không mất dòng nào:', db.execute('SELECT COUNT(*) FROM thu WHERE v=7').fetchone()[0] == 1)
r = don_may.Ranh(.2)
a = r.den()
time.sleep(.3)
b = r.den(), r.den()
r.lam()
print('rảnh thì báo đúng một lần, có người dùng thì đếm lại:', (a, b, r.den()) == (False, (True, False), False))
print('trần bộ đệm dữ liệu theo cỡ tệp:', (don_may.tran_dem(core.DB_PATH), don_may.tran_dem('khong-co')) == (8, 8))
'''


def _hoi(t, m, dau=None):
    """(mã, dấu, số byte, nội dung) của một lượt hỏi nhịp."""
    c = http.client.HTTPConnection('127.0.0.1', t.port, timeout=30)
    c.request('GET', '/api/nhip', headers={'X-CRM': '1', 'Cookie': m.ck, **({'If-None-Match': dau} if dau else {})})
    r = c.getresponse()
    d = r.read()
    c.close()
    return r.status, r.getheader('ETag'), len(d), json.loads(d) if d else None


def kiem(t):
    p = subprocess.run([sys.executable, '-c', MA, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))], capture_output=True, text=True, encoding='utf-8', timeout=120,
                       env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': os.path.join(t.tmp.name, 'ram', 't.db'), 'PYTHONUTF8': '1'})
    dong = [d.rsplit(': ', 1) for d in p.stdout.splitlines()]
    t.ok('chạy hết các phép thử RAM', p.returncode == 0 and len(dong) == 15, (len(dong), p.stderr[-700:]))
    for ten, kq in dong:
        t.ok(ten, kq == 'True', kq)
    ma, dau, n, d = _hoi(t, t.ql)
    t.ok('nhịp chung trả đủ một câu ngắn', ma == 200 and dau and n < 700 and {'v', 'ban'} <= set(d), (ma, dau, n, d))
    lan = [_hoi(t, t.ql, dau) for _ in range(3)]
    t.ok('không có gì mới thì trả 304, không gửi nội dung', all(r[0] == 304 and r[2] == 0 for r in lan), lan)
    if 'viec' in d:
        t.ok('số việc trong nhịp khớp đường riêng', d['viec'] == t.ql.get('viec/dem')[1], (d['viec'], t.ql.get('viec/dem')))
    t.sql("INSERT INTO nhat_ky(created,user_id,action,detail) VALUES('2026-01-01','1','x','x')") if {'created', 'user_id', 'action', 'detail'} <= {r[1] for r in t.sql('PRAGMA table_info(nhat_ky)')} else None
    t.ok('ghi nhật ký không làm mọi trang tải lại', _hoi(t, t.ql, dau)[0] == 304)
    t.ql.post('nhan_vien/luu', name='Người mới', username='nguoimoi', role=t.s1.get('me')[1]['user']['role'], active=True, password=t.mk)
    ma, dau2, _, d2 = _hoi(t, t.ql, dau)
    t.ok('vừa có dữ liệu mới thì lượt hỏi kế tiếp biết ngay', ma == 200 and dau2 != dau and d2['v'] != d['v'], (ma, dau, dau2))
    t.ok('chưa đăng nhập thì không có gì', _hoi(t, t.la, dau2)[0] == 401)
    a, b = _hoi(t, t.ql), _hoi(t, t.s1)
    t.ok('mỗi người một câu riêng, không lấy nhầm dấu của nhau', _hoi(t, t.s1, a[1])[0] == (304 if a[3] == b[3] else 200))


kiem.dich_vu = True
