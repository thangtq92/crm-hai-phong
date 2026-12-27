"""Phép kiểm quảng cáo, tiền thu hộ của Msmile (kiem_so.py) trên dữ liệu bịa: ca phải báo, ca không được báo, chưa có nguồn.
Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_so_qc.py        thêm chữ do: đo tốc độ với 10.000 khách, đơn"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiem_msmile import chay_ma, ok, so  # noqa: E402

DAU = '''import json, random, sys, time
from crm import core, du_an, kiem_so
import server
kiem_so.nap()
from crm.nguon import ghi_cau_hinh
db = core.db(); ng = lambda n: core.cong_ngay(core.hom_nay(), n)
def them(bang, **d): return core.chen(db, bang, d)
def ghi(bang, **d): db.execute(f"INSERT INTO {bang}({','.join(d)}) VALUES({','.join('?' * len(d))})", list(d.values()))
def camp(k, ten, bat=1, mess=1):
    ghi('fb_camp', id=k, ten=ten, tk='TK 1', tk_id='1', bat=bat, mess=mess); ghi('fb_qc', id='q' + k, camp_id=k)
def chi(k, ngay, tien): ghi('fb_qc_ngay', ngay=ng(ngay), qc_id='q' + k, camp_id=k, chi=tien)
def don(ngay, qc='', st='Chờ giao', ma_vd='', total=300000, pay='COD', loai='Bán', tt=2, tra=0, da_tra=-1, kh=1, hang='BD1'):
    i = them('orders', customer_id=kh, user_id=1, loai=loai, hang=hang, subtotal=total, total=total, receiver='x', phone='0', address='x', pay=pay, eta='', status=st, created=ng(ngay) + 'T09:00:00', ma_vd=ma_vd)
    ghi('don_pos', order_id=i, shop='1', ma=str(i), tt_goc=tt, quang_cao=qc, da_tra=da_tra); ghi('don_dong', order_id=i, ma='BD1', tra=tra)
    return i
def vd(ma, cod, ngay=-5, tu_hang=1, **k): ghi('van_don', ma_vd=ma, ngay=ng(ngay), cod=cod, tu_hang=tu_hang, **k)
def nguon(gio=0, **k): ghi_cau_hinh(db, 'ads_that', dict(luc=(core.dt.datetime.now() - core.dt.timedelta(hours=gio)).isoformat(timespec='seconds'), kiem_luc=core.bay_gio(), **k))
def chay(ma):
    db.commit(); core.xoa_nho()
    tt, dong, n, tien, loi = kiem_so._tinh(kiem_so.SO[ma])
    return [tt, sorted(d[1] for d in dong), n, tien, loi, ' | '.join(f'{d[4]}: {d[5]}' for d in dong)]
'''

CA = DAU + '''
kq = {}
db.execute("INSERT INTO users(id,name,username,role) VALUES(1,'A','a','sale')")
them('customers', id=1, name='Chị Hoa', phone='0900000001', created=ng(-30), updated=ng(-30))
kq['trong'] = [chay(m)[0] for m in ('ads_khong_ra_don', 'ads_so_dung', 'don_khong_ghep_camp', 'cod_hang_khac_don')]
# Chỉ có Google Sheet: phải nhắc đúng camp mà màn Tăng, tắt, lên camp ra lệnh tắt vì chưa có đơn
def sheet(ngay, ten, tien): db.execute("INSERT INTO ads_ngay(ngay,tk,camp,ma,chi,trang_thai) VALUES(?,'TK 1',?,'BD1',?,'Đang chạy')", (ng(ngay), ten, tien))
for n in range(-4, 1): sheet(n, 'S tắt', 90000); sheet(n, 'S có đơn', 90000); sheet(n, 'S mới', 10000)
for n in range(-4, 1): db.execute("INSERT INTO ds_dong(dong_so,ngay,sdt,doanh_thu,chot,camp,tk) VALUES(1,?,'0900000001',500000,1,'S có đơn','TK 1')", (ng(n),))
kq['sheet'] = chay('ads_khong_ra_don')
from da.api_camp import So
with core.doc() as d: kq['sheet_man'] = sorted(f"camp:{r['tk']}:{r['camp']}" for r in So(d).dang_chay() if r['hanh_dong'] == 'tat' and 'chưa có đơn' in r['ly_do'])
# Có Facebook và đơn POS Cake
nguon()
for k, ten, *t in (('1', 'Tắt'), ('2', 'Có đơn'), ('3', 'Mới chi ít'), ('4', 'Đã tắt', 0), ('5', 'Để ý'), ('6', 'Đơn đã hủy'), ('7', 'Shopee', 1, 0), ('8', 'Chi lúc chưa có mã'), ('9', 'Ba ngày nay hết đơn')): camp(k, ten, *t)
for n in range(-10, 1):
    if n != -6: chi('2', n, 100000)
for n in (-3, -2, -1): chi('1', n, 100000); chi('4', n, 100000); chi('5', n, 55000); chi('6', n, 100000); chi('7', n, 100000); chi('9', n, 60000)
chi('3', -1, 60000); chi('3', 0, 900000)              # hôm nay còn dở: không tính
chi('8', -10, 900000)                                  # trước ngày đơn có mã quảng cáo: không tính
don(-8, 'q2'); don(-1, 'q2'); don(-2, 'q6', 'Hủy đơn'); don(-7, 'q9'); don(-1, '')
kq['camp'] = chay('ads_khong_ra_don')
don(-2, 'la1'); don(-3, 'la1'); don(0, 'la2'); don(-2, 'la3', 'Hủy đơn'); don(-2, 'la4', total=0, hang='')
kq['la'] = chay('don_khong_ghep_camp')
kq['thieu_ngay'] = [chay('ads_so_dung'), [f'ngay:{ng(-6)}']]
chi('2', -6, 1000); kq['du_ngay'] = [chay('ads_so_dung'), []]
nguon(gio=30, dung='Khóa hỏng', loi='TK 2: lỗi', hong=[dict(id='22', tk='TK 2', loai='quyen', ma=1, loi='x', lan=1)]); kq['dung'] = [chay('ads_so_dung'), ['dung', 'khoa', 'tk:22']]
nguon(gio=0, loi='', hong=[dict(id='22', tk='TK 2', loai='quyen', ma=1, loi='x', lan=1)]); kq['het_hong'] = [chay('ads_so_dung'), []]
# Số quảng cáo cũ quá, Sheet cũng cũ: nói chưa có nguồn, không nói đạt
nguon(gio=24 * 9); db.execute("UPDATE ads_ngay SET ngay=date(ngay,'-20 day')"); db.execute("UPDATE ds_dong SET ngay=date(ngay,'-20 day')"); kq['cu'] = chay('ads_khong_ra_don')[0]
# Tiền thu hộ
vd('V0', 1, tu_hang=0); don(-5, ma_vd='V0'); kq['cod_chua'] = chay('cod_hang_khac_don')[0]
lech = don(-5, ma_vd='V1'); vd('V1', 250000); khong_thu = don(-5, ma_vd='V2'); vd('V2', 0)
for i, (cod, k) in enumerate(((300000, {}), (300900, {}), (200000, dict(da_tra=100000)), (0, dict(pay='Chuyển khoản')), (100000, dict(tra=1)), (100000, dict(tt=15)), (100000, dict(loai='Đổi')), (100000, dict(st='Hủy đơn')))):
    don(-5, ma_vd=f'K{i}', **k); vd(f'K{i}', cod)
don(-5, ma_vd='C1'); don(-5, ma_vd='C1'); vd('C1', 600000)      # một vận đơn gửi chung hai đơn
don(-5, ma_vd='M1'); vd('M1', 100, mot_phan='Đã giao 1 phần'); don(-90, ma_vd='X1'); vd('X1', 100, ngay=-90)
kq['cod'] = [chay('cod_hang_khac_don'), sorted([f'don:{lech}', f'don:{khong_thu}'])]
print(json.dumps(kq))
'''

DO = DAU + '''
R = random.Random(3); db.execute("INSERT INTO users(id,name,username,role) VALUES(1,'A','a','sale')"); nguon()
db.executemany("INSERT INTO customers(id,name,phone,created,updated) VALUES(?,'K',?,?,?)", [(i, f'09{i:08d}', ng(-30), ng(-30)) for i in range(1, 10001)])
for k in range(300): camp(str(k), f'camp {k}')
for n in range(-60, 1):
    for k in range(300): chi(str(k), n, R.randint(1, 90) * 1000)
for i in range(1, 10001): don(-R.randint(0, 60), f'q{R.randint(0, 330)}', ma_vd=f'V{i}', kh=i); vd(f'V{i}', R.choice((300000,) * 9 + (200000,)), -R.randint(0, 60))
db.commit(); db.execute('ANALYZE')
for ma in ('ads_khong_ra_don', 'ads_khong_ra_don', 'ads_so_dung', 'don_khong_ghep_camp', 'cod_hang_khac_don'):
    t = time.perf_counter(); r = kiem_so._tinh(kiem_so.SO[ma]); print(f'{(time.perf_counter() - t) * 1000:7.0f} ms  {ma}: {r[0]}, {r[2]} dòng {r[4]}')
'''

do = 'do' in sys.argv[1:]
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
    r = chay_ma(os.path.join(tam, 't.db'), DO if do else CA)
if r.returncode or do:
    print(r.stdout[-3000:], r.stderr[-2500:])
    sys.exit(r.returncode)
d = json.loads(r.stdout.strip().splitlines()[-1])
c = d['camp']
ok('chưa có nguồn nào thì nói chưa có nguồn, không nói đạt', d['trong'] == ['chua_nguon'] * 4, d['trong'])
ok('chỉ có Google Sheet: đúng camp màn Tăng, tắt, lên camp bảo tắt vì chi mà chưa có đơn', d['sheet'][1] == d['sheet_man'] == ['camp:TK 1:S tắt'], (d['sheet'], d['sheet_man']))
ok('có Facebook: báo camp cần tắt, camp cần để ý, camp chỉ có đơn hủy, camp 3 ngày hết đơn', c[1] == sorted(f'camp:TK 1:{x}' for x in ('Tắt', 'Để ý', 'Đơn đã hủy', 'Ba ngày nay hết đơn')), c)
ok('tiền đã tiêu mà không ra đơn', c[3] == 300000 + 165000 + 300000 + 180000, c[3])
ok('câu chữ lấy từ luật khuyên có sẵn', 'mà chưa có đơn' in c[5] and 'thì tắt' in c[5] and '3 ngày chi' in c[5], c[5])
ok('đơn có mã quảng cáo lạ: gộp theo mã, bỏ đơn hủy, đơn chưa lên món, đơn hôm nay', d['la'][1:4] == [['qc:la1'], 1, 600000], d['la'])
ok('số cũ quá 3 ngày thì không kết luận', d['cu'] == 'chua_nguon', d['cu'])
ok('dòng vận đơn do POS Cake sinh ra không tính là số của hãng', d['cod_chua'] == 'chua_nguon', d['cod_chua'])
for k in ('thieu_ngay', 'du_ngay', 'dung', 'het_hong', 'cod'):
    ok(f'đúng dòng phải báo: {k}', d[k][0][1] == d[k][1], d[k])
ok('tiền lệch của hãng', d['cod'][0][3] == 350000, d['cod'])
print(f'Đúng {so[0]}, sai {so[1]}')
sys.exit(bool(so[1]))
