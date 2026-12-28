"""Kiểm phần Chất lượng mã: mỗi phép có ví dụ xấu bị bắt, ví dụ tốt không bị bắt; không lộ giá trị khóa; chỉ Chủ hệ thống xem. Chạy: python -X utf8 -B trung_tam/kiem/ra_ma_kiem.py"""
import ast
import json
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

sys.path[:0] = [GOC, os.path.join(GOC, 'trung_tam')]
import ra_cay  # noqa: E402
import ra_ma  # noqa: E402
import ra_sql  # noqa: E402


def sql(than, them=''):
    return len(ra_sql.soi({'a/b.py': ast.parse(f"""{them}
def chen(db, bang, d):
    k = list(d)
    db.execute(f"INSERT INTO {{bang}}({{','.join(k)}}) VALUES({{','.join('?' * len(k))}})", [d[x] for x in k])


def ham(x):
{than}""")}))


XAU = {'nối chuỗi': "    x.db.execute('SELECT * FROM a WHERE t=' + x.q['t'])",
       'f-string qua biến': "    t = str(x.q.get('t') or '').strip()\n    lenh = f'SELECT * FROM a ORDER BY {t}'\n    x.db.execute(lenh)",
       'định dạng %': "    x.db.execute('SELECT 1 FROM a WHERE t=%s' % x.body['t'])",
       'điều kiện gom vào danh sách': "    dk = ['1=1']\n    dk.append(f\"t='{x.q.get('t')}'\")\n    x.db.execute('SELECT 1 FROM a WHERE ' + ' AND '.join(dk))",
       'cả gói gửi lên làm tên cột': "    chen(x.db, 'a', x.body)",
       'tên cột gửi lên ghép với giá trị': "    dk = [f'{c}=?' for c, v in zip(x.body['cot'], (1, 2)) if v]\n    x.db.execute('SELECT 1 FROM a WHERE ' + ' AND '.join(dk))",
       'chỉ kiểm ở một nhánh': "    t = x.q.get('t')\n    if x.q.get('k'):\n        if t not in ('a', 'b'):\n            raise ValueError\n    x.db.execute('SELECT ' + t)"}
TOT = {'tham số ?': "    x.db.execute('SELECT * FROM a WHERE t=?', (x.q['t'],))",
       'danh sách dấu ?': "    ids = x.body['ids']\n    x.db.execute(f\"SELECT * FROM a WHERE id IN({','.join('?' * len(ids))})\", ids)",
       'danh sách trắng': "    t = x.q.get('t') or 'ngay'\n    if t not in ('ngay', 'ten'):\n        raise ValueError\n    x.db.execute('SELECT * FROM a ORDER BY ' + t)",
       'tra bảng của mã': "    x.db.execute('SELECT * FROM a ORDER BY ' + {'a': 'ngay'}.get(x.q.get('t'), 'id'))",
       'đổi ra số': "    x.db.execute(f\"SELECT * FROM a LIMIT {int(x.q['n'])}\")",
       'điều kiện hằng, giá trị riêng': "    dk, ts = [], []\n    for c, v in (('a=?', x.q.get('a')), ('b=?', x.q.get('b'))):\n        if v:\n            dk.append(c)\n            ts.append(v)\n    x.db.execute('SELECT 1 FROM a WHERE ' + ' AND '.join(dk), ts)",
       'tên cột của mã ghép với giá trị gửi lên': "    gt = [x.q.get('a'), x.q.get('b')]\n    dk = [f'{c}=?' for c, v in zip(('a', 'b'), gt) if v]\n    x.db.execute('SELECT 1 FROM a WHERE ' + ' AND '.join(dk), gt)",
       'tên cột do mã đặt': "    chen(x.db, 'a', dict(ten=x.body['ten'], so=1))"}


def lap(than):
    return len(ra_cay.vong_lap({'a/b.py': ast.parse('def ham(db, ds):\n' + than)}))


def quyen(chu):
    return [m for _, _, m in ra_cay.quyen({'a/b.py': ast.parse(chu)})]


with May(8743) as m:
    for t, c in XAU.items():
        m.kt('SQL xấu bị bắt: ' + t, sql(c) == 1, sql(c))
    for t, c in TOT.items():
        m.kt('SQL tốt không bị bắt: ' + t, sql(c) == 0, sql(c))

    gia = 'q7' + 'Xk29' * 5  # ghép lúc chạy để chính tệp này không giống có khóa
    for t, d, bat in (('khóa gán thẳng', f"API_KEY = '{gia}'", True), ('mật khẩu trong dict', f"d = {{'mat_khau': '{gia}'}}", True), ('khóa của hãng', "k = 'sk-" + "ant-" + gia + "'", True),
                      ('đọc từ môi trường', "API_KEY = os.environ['API_KEY']", False), ('gọi hàm lấy khóa', "token = lay_khoa('pos_token_2026')", False), ('tên khóa, không phải giá trị', "KHOA_TOKEN = 'ms_ten_page_sheet'", False), ('so mã băm của sự kiện', "khoa = f'{ma}:{n1}'", False)):
        m.kt('khóa trong mã: ' + t, ra_ma.la_khoa(d) is bat, d[:12])

    m.kt('không khai quyền thì bắt', quyen("@route('GET', '/api/a')\ndef a(x):\n    return x.db.execute('SELECT 1')") == ['canh'])
    m.kt('chỉ ghi nhật ký thì chưa phải kiểm quyền', quyen("@route('POST', '/api/a')\ndef a(x):\n    nhat_ky(x.db, x.user['id'], 'Xóa')") == ['canh'])
    m.kt('mở cho người chưa đăng nhập thì báo nguy', quyen("@route('GET', '/tt/api/la', mo=True)\ndef a(x):\n    pass") == ['nguy'])
    m.kt('khai quyền, tự kiểm, kiểm qua hàm khác, đường đăng nhập: không bắt', quyen("""
def xet(x):
    if not x.co('don'):
        raise Loi('Không được', 403)
@route('GET', '/api/a', quyen='don')
def a(x): pass
@route('GET', '/api/b')
def b(x): return x.co('don')
@route('GET', '/api/c')
def c(x): xet(x)
@route('GET', '/api/d')
def d(x): return x.db.execute('SELECT 1 FROM t WHERE nv=?', (x.user['id'],))
@route('POST', '/api/login')
def e(x): pass""") == [])

    m.kt('truy vấn trong vòng lặp thì bắt', lap("    for i in ds:\n        db.execute('SELECT * FROM a WHERE id=?', (i,))") == 1 and lap("    return [db.execute('SELECT 1 FROM a WHERE id=?', (i,)) for i in ds]") == 1)
    m.kt('một truy vấn rồi lặp, lặp theo lô, lặp ít lần, chỉ ghi: không bắt', lap("    for r in db.execute('SELECT * FROM a'):\n        print(r)\n    for i in range(0, len(ds), 500):\n        db.execute('SELECT 1')\n    for b in ('a', 'b'):\n        db.execute('SELECT 2')\n    for i in ds:\n        db.execute('DELETE FROM a WHERE id=?', (i,))") == 0)

    c = sqlite3.connect(':memory:')
    c.executescript('CREATE TABLE to_(id INTEGER PRIMARY KEY, a_id INTEGER, b_id INTEGER, c_id INTEGER, d_id INTEGER); CREATE INDEX i1 ON to_(a_id, b_id); CREATE TABLE nho(id INTEGER PRIMARY KEY, a_id INTEGER);')
    c.executemany('INSERT INTO to_(a_id) VALUES(?)', [(i,) for i in range(1500)])
    c.execute('INSERT INTO nho(a_id) VALUES(1)')
    m.kt('thiếu chỉ mục: chỉ bắt cột ở bảng lớn, chỉ mục phải bắt đầu bằng cột đó', ra_ma.thieu_chi_muc(c) == ['to_.b_id', 'to_.c_id', 'to_.d_id'], ra_ma.thieu_chi_muc(c))
    tim = ra_cay.cot_tim({'a': ast.parse("""a='SELECT 1 FROM to_ WHERE c_id=?'\nb='SELECT 1 FROM to_ t WHERE t.a_id=? AND t.d_id=?'\nc='SELECT 1 FROM to_ WHERE ngay>=? AND b_id=?'""")})
    m.kt('chỉ xét cột mã có dùng để tìm', ra_ma.thieu_chi_muc(c, tim) == ['to_.c_id'], tim)
    c.close()

    # Cả đường đọc, trên một thư mục mã giả
    g = os.path.join(m.tam, 'gia')
    os.makedirs(os.path.join(g, 'kiem'))
    for ten, chu in (('dai.py', 'a = 1\n' * 301), ('vua.js', 'let a;\n' * 300), ('khoa.js', f"const token = '{gia}';\n"), ('kiem/bo.py', f"token = '{gia}'\n")):
        with open(os.path.join(g, ten), 'w', encoding='utf-8') as f:
            f.write(chu)
    kq = ra_ma.chay_rieng([g])
    m.kt('tệp quá 300 dòng thì bắt, đúng 300 thì không', kq['phep']['dai']['cho'] == ['gia/dai.py: 301 dòng'], kq)
    m.kt('chỉ trả tệp và dòng, không lộ giá trị khóa, bỏ thư mục kiểm', kq['phep']['khoa'] == {'so': 1, 'muc': 'nguy', 'cho': ['gia/khoa.js:1']} and gia not in json.dumps(kq), kq['phep']['khoa'])
    d1 = ra_ma.dau([g])
    with open(os.path.join(g, 'vua.js'), 'a', encoding='utf-8') as f:
        f.write('1')
    m.kt('mã đổi thì dấu đổi, không đổi thì giữ', d1 != ra_ma.dau([g]) and ra_ma.dau([g]) == ra_ma.dau([g]))
    with open(os.path.join(g, 'hong.py'), 'w', encoding='utf-8') as f:
        f.write('def (')
    m.kt('mã không đọc được thì bỏ qua êm', ra_ma.chay_rieng([g]) is None and ra_ma.chay_rieng([os.path.join(m.tam, 'khong-co')])['tep'] == 0)

    # Trên máy chủ thật
    chu = m.nguoi('chu')
    ma = chu.get('/tt/api/suc-khoe')[1]
    m.kt('chưa đọc mã thì khối trống, không báo gì', ma['ma']['ds'] == [] and ma['ma']['luc'] == '', ma['ma'])
    chu.post('/tt/api/suc-khoe/kiem')
    for _ in range(180):
        d = chu.get('/tt/api/suc-khoe')[1]
        if d['ma']['ds']:
            break
        time.sleep(1)
    ten = {r['ten'] for r in d['ma']['ds']}
    kiem = {k['ten']: k for k in d['kiem']}
    m.kt('đủ sáu phép, tối đa 10 chỗ mỗi phép', len(ten) == 6 and all(len(r['cho']) <= 10 and r['ct'] for r in d['ma']['ds']), d['ma'])
    m.kt('năm phép vào Sức khỏe, độ dài tệp chỉ nằm ở khối riêng', len(ten & set(kiem)) == 5 and not any('dài quá' in t for t in kiem), ten - set(kiem))
    m.kt('mã hiện tại không có lỗi bảo mật', all(r['muc'] == 'tot' for r in d['ma']['ds'] if r['nhom'] == 'bao_mat'), [r for r in d['ma']['ds'] if r['nhom'] == 'bao_mat'])
    ma_gd, gd = m.nguoi('gd').get('/tt/api/suc-khoe')
    m.kt('Giám đốc xem được màn nhưng không nhận phần Chất lượng mã, tên tệp', ma_gd == 200 and gd['ma'] is None and '.py' not in json.dumps(gd), gd.get('ma'))
    m.kt('vai khác, chưa đăng nhập không xem được', [m.nguoi(t).get('/tt/api/suc-khoe')[0] for t in ('hr', 'a')] == [403] * 2 and Nguoi(m.cong).get('/tt/api/suc-khoe')[0] == 401)
