"""Phép kiểm khách, phân quyền, cấu hình (crm/kiem_so/khach.py, cau_hinh.py): mỗi phép có ca phải báo và ca không được báo.

Chạy riêng: python -X utf8 -B loi/kiem/kiem_so_khach.py        (KIEM_DU_AN=<mã> để đổi dự án)
Đo tốc độ:  python -X utf8 -B loi/kiem/kiem_so_khach.py do     (10.000 khách bịa, mọi phép đang có)"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DAU = '''import json, sys, random
sys.path.insert(0, sys.argv[1])
from crm import core, du_an, khach_cu, kiem_so, quyen, quy_trinh, rules
from crm.nguon import pancake as pc
import server
db = core.db()
core.LOCK.acquire()  # các vòng chạy nền của server ghi chung kết nối này, hủy lượt ghi của chúng là mất luôn dữ liệu bài kiểm
ng = lambda n: core.cong_ngay(core.hom_nay(), n)
kiem_so.nap()
def them(bang, **d): return core.chen(db, bang, d)
for i, ten, vai, mo in ((1, 'Quản', 'quanly', 1), (2, 'Sale A', 'sale', 1), (3, 'Sale nghỉ', 'sale', 0), (4, 'Trưởng', 'truong_nhom', 1), (5, 'Giám', 'giam_doc', 1), (6, 'Lạc', 'vai_da_xoa', 1), (7, 'Nghỉ sạch', 'sale', 0)):
    db.execute('INSERT OR REPLACE INTO users(id,name,username,role,active) VALUES(?,?,?,?,?)', (i, ten, f'thu{i}', vai, mo))
def khach(i, tt='Đã liên hệ', chu=2, ngay=-2, viec=True, **k):
    them('customers', **{**dict(id=i, name='Chị Hoa', phone=f'09{i:08d}', status=tt, owner_id=chu, created=ng(ngay) + 'T08:00:00', updated=ng(ngay) + 'T08:00:00', source='FB'), **k})
    if viec: them('tasks', customer_id=i, owner_id=chu, kind='goi', title='Gọi lại', due=ng(2), created=ng(-1))
def viec(kh, kind='goi', due=0, **k): return them('tasks', **{**dict(customer_id=kh, owner_id=2, kind=kind, title='Việc', due=ng(due), created=ng(-20)), **k})
def don(i, kh, tt, **k): return them('orders', **{**dict(id=i, customer_id=kh, user_id=2, hang='SP', subtotal=100, total=100, receiver='x', phone='0', address='x', pay='COD', eta=ng(0), status=tt, created=ng(-9) + 'T08:00:00', delivered=ng(-3) if tt == 'Giao thành công' else ''), **k})
def su_co(i, kh, muc, ngay, **k): them('incidents', **{**dict(id=i, customer_id=kh, assignee_id=1, product='SP', occurred=ng(ngay), severity=muc, description='x', created=ng(ngay) + 'T00:00:00'), **k})
def chay(ma):
    db.commit()
    tt, dong, so, tien, loi = kiem_so._tinh(kiem_so.SO[ma])
    return [tt, sorted(d[1] for d in dong), so, loi, ' | '.join(f'{d[4]} {d[5]}' for d in dong)]
'''

CA = DAU + '''
kq = {}
# 11
khach(10, 'Từ chối liên hệ', viec=False, dnc=1); a = viec(10); b = viec(10, 'cskh', status='tam_dung'); viec(10, 'giao'); viec(10, 'goi', status='huy')
db.execute('INSERT INTO chan_so VALUES(?,?)', ('0900000010', ng(-5)))
khach(11); db.execute('INSERT INTO chan_so VALUES(?,?)', ('0900000011', ng(-5)))
kq['tu_choi'] = [chay('tu_choi_con_viec'), sorted([f'viec:{a}', f'viec:{b}'])]; kq['chan_so'] = [chay('chan_so_con_goi'), ['khach:11']]
# 12: người 3 khóa còn giữ khách; người 7 khóa chỉ còn khách trong kho cũ; người 2 đang làm
khach(12, chu=3); khach(13, chu=7, viec=False, trong_kho=1); viec(13, owner_id=7)
kq['khoa'] = [chay('nguoi_khoa_con_giu'), ['nguoi:3']]
# 13
khach(20, chu=None, viec=False); khach(21, chu=None, viec=False, created=core.bay_gio()); khach(22, chu=None, viec=False, trong_kho=1); khach(23, 'Sai số', chu=None, viec=False); khach(24, 'Từ chối liên hệ', chu=None, viec=False, dnc=1)
kq['moi'] = [chay('khach_moi_chua_nhan'), ['khach:20']]
khach(25, viec=False); khach(26, 'Không nhu cầu', viec=False, lost_reason='Giá cao')
kq['lich'] = [chay('khach_trong_lich'), ['khach:25']]
khach(27, viec=False); viec(27, due=-9); viec(27, due=-8); khach(28, viec=False); viec(28, due=-7); khach(29); viec(29, 'giao', due=-30)
kq['han'] = [chay('khach_qua_han'), ['khach:27']]
import crm.api_quy_trinh as qt
with core.doc() as d: n = qt.ngoai_quy_trinh(d)
kq['chia'] = [chay('khach_cu_cho_chia'), [f"khach:{c['id']}" for c in khach_cu.doc(db)]]
kq['khop_man'] = [[n['cho_chia'], n['trong_lich'], n['tre_lau']], [chay(m)[2] for m in ('khach_cu_cho_chia', 'khach_trong_lich', 'khach_qua_han')]]
# 21
khach(30, 'Đang giao hàng'); don(30, 30, 'Hủy đơn')
khach(31, 'Đang CSKH'); don(31, 31, 'Đang giao')
khach(32, 'Đang CSKH'); don(32, 32, 'Chờ giao')
khach(33, 'Đang giao hàng'); don(33, 33, 'Đang giao')
khach(34, 'Đã chốt đơn'); don(34, 34, 'Chờ giao')
khach(35, 'Khiếu nại'); don(35, 35, 'Đang giao'); su_co(35, 35, 'Nhẹ', 0)
khach(36, 'Đang CSKH', trong_kho=1); don(36, 36, 'Đang giao')
khach(37, 'Data mới'); don(37, 37, 'Chờ giao', nguon='pancake', hang='', total=0)
khach(38, 'Đang CSKH'); don(38, 38, 'Giao thành công')
khach(39, 'Từ chối liên hệ', viec=False, dnc=1); don(39, 39, 'Đang giao')
kq['lech'] = [chay('trang_thai_lech_don'), ['khach:30', 'khach:31', 'khach:32']]
# 22
a = viec(38, 'giao', order_id=38); viec(33, 'giao', order_id=33); viec(38, 'giao', order_id=38, status='xong')
khach(40, 'Data mới'); don(40, 40, 'Hủy đơn', nguon='pancake', hang='', total=0); viec(40, 'giao', order_id=40)
kq['giao'] = [chay('viec_giao_lech_don'), [f'viec:{a}']]
# 23
khach(50, 'Khiếu nại'); su_co(50, 50, 'Nặng', -2); su_co(51, 50, 'Nặng', 0); su_co(52, 50, 'Nặng', -5, status='Đã xử lý'); su_co(53, 50, 'Vừa', -4); su_co(54, 50, 'Nhẹ', -2)
kq['nang'] = [chay('su_co_nang_lau'), ['su_co:50']]; kq['lau'] = [chay('su_co_lau'), ['su_co:53']]
khach(55, 'Khiếu nại'); kq['khieu_nai'] = [chay('khieu_nai_khong_su_co'), ['khach:55']]
# 34: ít khách thì chưa kết luận, đủ khách mà dưới ngưỡng cũng không báo
kq['nguon_it'] = [chay('khach_thieu_thong_tin'), []]
for i in range(60, 85): khach(i, 'Không nhu cầu', viec=False, source='' if i < 65 else 'FB', lost_reason='' if i < 63 else 'Xa')
kq['nguon_duoi'] = [chay('khach_thieu_thong_tin'), []]
db.execute("UPDATE customers SET source=' ',lost_reason=NULL WHERE id BETWEEN 60 AND 84")
kq['nguon'] = [chay('khach_thieu_thong_tin'), ['ly_do', 'nguon']]
# 33: quyền
q = json.loads(db.execute("SELECT quyen FROM vai_tro WHERE id='truong_nhom'").fetchone()[0]); q0 = [k for k in q if k != 'khach_xuat']
db.execute("UPDATE vai_tro SET quyen=? WHERE id='truong_nhom'", (json.dumps(q0),)); kq['tai_khong'] = [chay('tai_duoc_ca_kho_khach'), []]
db.execute("UPDATE vai_tro SET quyen=? WHERE id='truong_nhom'", (json.dumps([*q0, 'khach_xuat']),)); kq['tai'] = [chay('tai_duoc_ca_kho_khach'), ['nguoi:4']]
kq['khong_quyen'] = [chay('nguoi_khong_co_quyen'), ['nguoi:6']]
# 35: cấu hình
kq['nguoi_du'] = [chay('thieu_nguoi_nhan_viec'), []]
db.execute("UPDATE users SET active=0 WHERE id IN(1,2,4)"); db.execute("UPDATE users SET active=0 WHERE role IN('quanly','sale','truong_nhom','cskh')")
kq['nguoi_thieu'] = [chay('thieu_nguoi_nhan_viec'), ['nhan_khach', 'quan_ly']]
db.execute('UPDATE users SET active=1 WHERE id IN(1,2,4)')
from crm.api_cai_dat import CHU
def dat(**d):
    for k, v in d.items(): db.execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', (k, json.dumps(v)))
    db.commit(); core.xoa_nho()
dat(**{k: 'Có nội dung' for k in CHU}); kq['cs_du'] = [chay('chinh_sach_trong'), []]
dat(chinh_sach_doi_tra=' '); kq['cs'] = [chay('chinh_sach_trong'), ['chinh_sach_doi_tra']]
goc = quy_trinh.loi_nhan
quy_trinh.loi_nhan = lambda bo: {n: 'Lời' for n in quy_trinh.BO[bo]}; kq['moc_du'] = [chay('moc_khong_loi_nhan'), []]
m = min(quy_trinh.BO['cskh']); quy_trinh.loi_nhan = lambda bo: {n: '' if bo == 'cskh' and n == m else 'Lời' for n in quy_trinh.BO[bo]}; kq['moc'] = [chay('moc_khong_loi_nhan'), [f'cskh:{m}']]
quy_trinh.loi_nhan = goc
db.execute('UPDATE customers SET mau=0'); kq['mau_khong'] = [chay('con_du_lieu_mau'), []]
db.execute('UPDATE customers SET mau=1 WHERE id=20'); kq['mau'] = [chay('con_du_lieu_mau'), ['khach_mau']]
# Người bán ở POS: k1 chưa nối và có đơn, k2 đã nối, k3 chưa nối nhưng không có đơn
kiem_so.NGUON['pancake'] = lambda d: False; kq['pos_chua'] = [chay('nguoi_ban_pos_chua_noi'), []]
kiem_so.NGUON['pancake'] = lambda d: True
from crm.nguon import ghi_cau_hinh
ghi_cau_hinh(db, 'pancake_nv', {'k1': dict(uid=None, ten='Lan'), 'k2': dict(uid=2, ten='Mai'), 'k3': dict(uid=None, ten='Kho')})
for i, k in enumerate(('k1', 'k1', 'k2', None)): db.execute('INSERT INTO nguon_cho VALUES(?,?,?,?)', ('pancake', '1', str(i), json.dumps(dict(nv=k, nv_ten='Tên'))))
kq['pos'] = [chay('nguoi_ban_pos_chua_noi'), ['nv:k1']]
# Quá 500 dòng: chỉ trả 500 nhưng đếm đủ
for i in range(1000, 1620): khach(i, viec=False)
x = chay('khach_trong_lich'); kq['nhieu'] = [[len(x[1]), x[2]], [500, 621]]
for i in range(2000, 2620): khach(i, 'Đang giao hàng')
x = chay('trang_thai_lech_don'); kq['nhieu_lech'] = [[len(x[1]), x[2]], [500, 623]]
print(json.dumps(kq))
'''

DO = DAU + '''import time
R = random.Random(5); TT = ('Data mới', 'Đã liên hệ', 'Đang Follow', 'Đang CSKH', 'Khách mua lại', 'Không nhu cầu', 'Đã chốt đơn', 'Đang giao hàng', 'Hủy đơn')
for i in range(1, 10001):
    khach(i, R.choice(TT), R.choice((None, 2, 2, 3)), -R.randint(0, 300), R.random() < .6, trong_kho=int(R.random() < .3), dnc=int(R.random() < .02))
    for _ in range(R.randint(0, 3)): don(None, i, R.choice(('Giao thành công',) * 6 + ('Hủy đơn', 'Hoàn hàng', 'Chờ giao', 'Đang giao')))
    if R.random() < .3: viec(i, R.choice(('goi', 'cskh', 'giao')), -R.randint(0, 40), order_id=None)
    if i % 100 == 0: su_co(i, i, R.choice(('Nhẹ', 'Vừa', 'Nặng')), -R.randint(0, 9))
db.commit(); db.execute('ANALYZE')
for ma, p in kiem_so.SO.items():
    t = time.perf_counter(); r = kiem_so._tinh(p); ms = (time.perf_counter() - t) * 1000
    print(f"{ms:7.0f} ms  {'CHẬM ' if ms > 200 else ''}{ma}: {r[0]}, {r[2]} dòng {r[4]}")
'''


def _chay(du_an, ma):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
        return subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', ma, ROOT], env={**os.environ, 'CRM_DU_AN': du_an, 'CRM_DB': os.path.join(tam, 't.db')}, capture_output=True, text=True, encoding='utf-8')


def _so(ok, du_an):
    r = _chay(du_an, CA)
    ok('phép kiểm khách, cấu hình: chạy được', r.returncode == 0, r.stderr[-1500:])
    if r.returncode:
        return
    for ten, (co, can) in json.loads(r.stdout.strip().splitlines()[-1]).items():
        if ten in ('khop_man', 'nhieu', 'nhieu_lech'):
            ok(f'phép kiểm khách, {ten}', co == can, (co, can))
            continue
        tt, khoa, so, loi, chu = co
        ok(f'phép kiểm khách, {ten}: báo đúng dòng', khoa == sorted(can) and so == len(can) and tt == ('chua_nguon' if ten == 'pos_chua' else 'co' if can else 'dat'), (co, can))
        ok(f'phép kiểm khách, {ten}: không lộ tên, số của khách', 'Hoa' not in chu and '0900' not in chu, chu)


def kiem(t):
    _so(t.ok, t.du_an)  # dữ liệu riêng, chỉ mượn chỗ đếm và dự án đang kiểm


if __name__ == '__main__':
    da = os.path.join(os.path.dirname(ROOT), 'du_an', os.environ.get('KIEM_DU_AN') or 'an-cung')
    if 'do' in sys.argv[1:]:
        r = _chay(da, DO)
        print(r.stdout or r.stderr[-2000:])
        sys.exit(r.returncode)
    dem = [0, 0]

    def ok(ten, dk, them=''):
        dem[not dk] += 1
        if not dk:
            print('SAI ', ten, them)
    _so(ok, da)
    print(f'Đúng {dem[0]}, sai {dem[1]}')
    sys.exit(bool(dem[1]))
