"""Việc trực chia đủ 15 vai Phòng Công nghệ: số nào ra việc nấy, không đo được thì không nói là hết, người trống nhận trước, thẻ hiện việc trực. Chạy: python3 -X utf8 -B trung_tam/kiem/nv_ai_ca_cn_kiem.py"""
import json
import os
import sqlite3
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

DAU = f'''import sys, os, json
sys.path.insert(0, {GOC!r})
from trung_tam import nen, nv_ai_ca as CA, nv_ai_ca_cn as CN, nv_ai_phong as PH, pl_hang as H, suc_khoe as SK, doi_lap_trinh as DOI
v = lambda ds: {{i['khoa']: [i['ma'], i['so']] for i in ds}}
'''


with May(8818) as m:
    kt = m.kt
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    chu = m.nguoi('quyetthang')

    def chay(lenh):
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', DAU + lenh, m.tam], capture_output=True, text=True, encoding='utf-8', timeout=60, env={**os.environ, 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an')})
        if r.returncode:
            raise SystemExit(r.stderr[-1500:])
        return json.loads(r.stdout.strip().splitlines()[-1])
    r = chay('''c = SK.mo()
c.execute('DELETE FROM may'); c.execute('DELETE FROM duong'); c.execute('DELETE FROM an_ninh'); c.execute('DELETE FROM tu_choi')
a = v(CN._suc_khoe(CA._v))
nay = nen.bay_gio()
c.execute("INSERT INTO may VALUES(?,1,1,1,1,'{}')", (nay[:16],))
b = v(CN._suc_khoe(CA._v))
c.executemany("INSERT OR IGNORE INTO may VALUES(?,1,1,1,1,'{}')", [(nen.lui_ngay(i / 1440)[:16],) for i in range(1430)])
c.execute("INSERT INTO duong VALUES(?,'trung-tam','GET /api/nhanh',50,500,20,0,?)", (nay[:13], json.dumps([50] + [0] * 9)))
b2 = v(CN._suc_khoe(CA._v))
c.execute("INSERT INTO duong VALUES(?,'trung-tam','GET /api/z',5,9000,2900,0,?)", (nay[:13], json.dumps([0] * 7 + [5, 0, 0])))
b3 = v(CN._suc_khoe(CA._v))
o = json.dumps([0] * 7 + [30, 0, 0])
c.execute("INSERT INTO duong VALUES(?,'trung-tam','GET /api/x',30,60000,2900,2,?)", (nay[:13], o))
c.execute("INSERT INTO duong VALUES(?,'trung-tam','GET /api/it',3,9000,2900,0,?)", (nay[:13], json.dumps([0] * 7 + [3, 0, 0])))
c.execute("INSERT INTO tu_choi VALUES(?,1,'GET /tt/api/y',4)", (nay[:13],))
c.execute("INSERT INTO an_ninh VALUES(?,'bi_chan','1.1.1.1',77)", (nay[:13],))
ds = CN._suc_khoe(CA._v)
print(json.dumps([a, b, v(ds), {i['khoa']: i['ten'] for i in ds}, b2, b3]))''')
    kt('phần đo đang ngừng: không sinh việc, không nói là đã hết', r[0] == {}, r[0])
    kt('máy vừa mở lại, chưa đủ 24 giờ: không nói là đã hết', r[1] == {}, r[1])
    kt('đo đủ 24 giờ mà không có gì: so = 0', len(r[4]) == 4 and not any(x[1] for x in r[4].values()), r[4])
    kt('chỗ chậm mới có vài lượt: chưa biết, không khép việc cũ', 'sk:cham' not in r[5] and len(r[5]) == 3, r[5])
    kt('chậm, hỏng, thiếu quyền, đoán mật khẩu giao đúng bốn vai', {k: r[2][k] for k in ('sk:cham', 'sk:hong', 'sk:cam', 'sk:chan')} == {'sk:cham': ['trai-nghiem', 1], 'sk:hong': ['lap-trinh-may', 1], 'sk:cam': ['thiet-ke', 1], 'sk:chan': ['bao-mat', 1]}, r[2])
    kt('tên việc có số thật, so chỉ là có hay không để nhóm không bị nhắn dồn; chỗ ít lượt không gọi là chậm', r[3]['sk:chan'].startswith('77 ') and r[3]['sk:cham'].startswith('1 '), r[3])
    r = chay('''H.co_viec = lambda tu: {'kiem-thu'}
nen.db().execute("INSERT INTO ai_viec(phien,luong,ma,ten,tt,tu,luc) VALUES('p','l','dua-len','x','lam',?,?)", (nen.bay_gio(),) * 2); nen.db().commit()
print(json.dumps([v(CN._im(CA._v)), sorted(CN.GOI) == sorted(i['ma'] for i in DOI.VAI), sorted({i['ma'] for i in CA.do('cn')}), len(DOI.VAI)]))''')
    kt('bảy ngày không có việc ghi tên thì có gợi ý; có trong Sổ hoặc sổ việc thì thôi', r[0]['im:dieu-phoi'] == ['dieu-phoi', 1] and r[0]['im:kiem-thu'][1] == 0 and r[0]['im:dua-len'][1] == 0, r[0])
    kt('cả 15 vai đều có phần việc trực', r[1] and len(r[2]) == r[3] == 15, r)
    r = chay('''x = nen.lui_ngay(3); g = nen.bay_gio()
nh = {'viec/a': {'kq': 'dat', 'luc': x}, 'viec/b': {'kq': 'dat', 'luc': g}, 'viec/c': {'kq': 'hong', 'luc': x}, 'viec/d': {'kq': 'dat', 'luc': x}, 'viec/e': {'kq': 'dat', 'luc': x}}
print(json.dumps(v(CN.nhanh(CA._v, {'so': {'viec/a': {'hon': 2}, 'viec/b': {'hon': 2}, 'viec/c': {'hon': 2}, 'viec/d': {'hon': 0}}}, nh))))''')
    kt('chờ gộp: kiểm đạt, quá một ngày, còn hơn bản chính; đã gộp hay chưa biết thì không đếm', r == {'gop:cho': ['pho-xay-dung', 1]}, r)
    r = chay('''d = nen.db()
i = lambda k, ma, gap=0: CA._v(k, ma, 1, k, 'c', '/', gap)
mo = [{'khoa': 'z', 'ma': 'kiem-thu', 'nhe': 0}]
print(json.dumps([[x['khoa'] for x in PH._chon_moi(d, 'cn', [i('1', 'kiem-thu'), i('2', 'thiet-ke'), i('3', 'bao-mat')], mo)], [x['khoa'] for x in PH._chon_moi(d, 'cn', [i('1', 'kiem-thu', 1), i('2', 'thiet-ke'), i('3', 'bao-mat')], mo)]]))''')
    kt('người đang trống nhận trước; việc gấp vẫn đi đầu', r == [['2', '3'], ['1', '2']], r)
    r = chay('''d = nen.db()
d.execute('DELETE FROM ai_ca')
def ngay(ds, con):
    mo = []
    for _ in range(80):
        mo += PH._chon_moi(d, 'cn', [x for x in ds if x['khoa'] not in {y['khoa'] for y in mo}], mo, con)
    return sorted({x['ma'] for x in mo})
H.co_viec = lambda tu: set()
nen.db().execute('DELETE FROM ai_viec')
het = {i['ma'] for i in DOI.VAI}
im = CN._im(CA._v)
nhieu = [CA._v(f'k{i}', 'kiem-thu', 1, 'x', 'c', '/', 0) for i in range(6)] + im
gap = [CA._v('g1', 'bao-mat', 1, 'x', 'c', '/', 1), CA._v('g2', 'lap-trinh-may', 1, 'x', 'c', '/', 1)] + im
print(json.dumps([len(ngay(im, het)), len(ngay(nhieu, het)), ngay(gap, het - {'bao-mat', 'lap-trinh-may'})]))''')
    kt('hết một ngày cả 15 người đều có việc, dù có người nhiều việc; vai bị mời ra không làm kẹt người khác', r[:2] == [15, 15] and len(r[2]) == 13, r)
    chay('''d = nen.db(); g = nen.bay_gio()
for ma, ten, tt, x in (('thiet-ke', 'Việc đang giữ', 'lam', ''), ('thiet-ke', 'cũ', 'xong', g), ('kien-truc', 'xong lâu', 'xong', nen.lui_ngay(9)), ('dieu-phoi', 'vừa khép', 'xong', g)):
    d.execute("INSERT INTO ai_ca(doi,phong,khoa,ma,ten,so,tt,tu,luc,xong) VALUES('cn',1,?,?,?,1,?,?,?,?)", (ten, ma, ten, tt, g, g, x))
d.commit(); print(1)''')
    ca = {v['ma']: v['ca'] for v in chu.get('/tt/api/phong-lap-trinh')[1]['vai']}
    kt('thẻ nhận đúng việc trực đang giữ và đã khép trong 7 ngày', ca['thiet-ke'] == {'mo': 1, 'xong': 1, 'ten': 'Việc đang giữ'} and ca['dieu-phoi']['xong'] == 1 and ca['kien-truc'] is None, ca)
