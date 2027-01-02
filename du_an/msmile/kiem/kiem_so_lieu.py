"""Kiểm phép tính quảng cáo (So hòa vốn) và lọc ngày của các màn số liệu, trên dữ liệu bịa trong thư mục tạm. Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_so_lieu.py"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiem_msmile import chay_ma, ng, ok, so  # noqa: E402

MA = """import json, sqlite3
from crm import core, du_an
du_an.nap_api()
from da import ads, api_ads, api_hoan, api_camp, api_khai_thac
from da.ads import *
db = core.db()
ng = lambda n: cong_ngay(core.hom_nay(), n)
def qc(ngay, ma, chi, dt, page='Page 1', tk='TK 1'):
    camp = f'1-MSmile-{ma}'
    db.execute('INSERT INTO ads_ngay(ngay,tk,camp,ma,page,chi) VALUES(?,?,?,?,?,?)', (ngay, tk, camp, ma, page, chi))
    if dt: db.execute('INSERT INTO ds_dong(dong_so,ngay,ma,so_luong,doanh_thu,camp,tk,page,chot) VALUES(1,?,?,1,?,?,?,?,1)', (ngay, ma, dt, camp, tk, page))
def vd(ma, giao, hoan):
    for i in range(giao + hoan):
        db.execute('INSERT INTO van_don(ma_vd,ngay,ma,cod,thuc_thu,tinh_hoan,page,tk) VALUES(?,?,?,100000,?,1,?,?)', (f'{ma}-{i}', ng(-1), ma, 100000 if i < giao else 0, 'Page 1', 'TK 1'))
for i in range(-7, 0):
    qc(ng(i), 'BD101', 1000000, 3000000)   # hoàn 10%: lãi mỏng
    qc(ng(i), 'BD102', 1000000, 2700000)   # hoàn 10%: lỗ thật
    qc(ng(i), 'BD103', 1000000, 2600000)   # không hoàn: vừa trên hòa vốn
vd('BD101', 9, 1); vd('BD102', 9, 1); vd('BD103', 10, 0)
db.commit()
class X:
    def __init__(s, **q): s.db, s.q = db, q
c = {d['ma']: d for d in ads.cham(db, 'ma')}
loi = None
try: api_ads._khoang(dict(tu=ng(0), den=ng(-1)))
except core.Loi as e: loi = str(e)
print(json.dumps(dict(cham={k: {x: v[x] for x in ('hoan','hoa_von','bien','roas_sau_hoan','hang','cong','ly_do')} for k, v in c.items()},
  tay=[ads.bien_loi(3, 10), ads.bien_loi(None, 10), ads.bien_loi(5, 100), ads.bien_loi(1.08 / 0.42, 0)], loi=loi,
  nd=ads.ngay_du(db),
  hoan=[api_hoan.tong(X())['tong']['don'], api_hoan.tong(X())['moi_nhat'], api_hoan.tong(X(tu=ng(-1), den=ng(-1)))['tong']['don']],
  trang=[api_khai_thac._trang(X(trang=t, moi=m), list(range(25))) for t, m in ((1, 10), (3, 10), (9, 20))]), ensure_ascii=False))
"""


def lai_that(roas, hoan, chi=1_000_000):
    """Tính tay, không dùng công thức hòa vốn: tiền thu được sau hoàn × lãi gộp 42% − tiền chạy × 1,08."""
    return roas * chi * (1 - hoan / 100) * 0.42 - chi * 1.08


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
    r = chay_ma(os.path.join(tam, 'so.db'), MA)
    if r.returncode:
        ok('chạy được', False, r.stderr[-1500:])
    else:
        k = json.loads(r.stdout.strip().split('\n')[-1])
        c = k['cham']
        ok('hoàn đọc đúng', [c[m]['hoan'] for m in ('BD101', 'BD102', 'BD103')] == [10, 10, 0], c)
        ok('So hòa vốn = ROAS ÷ hòa vốn, chỉ tính hoàn một lần', abs(c['BD101']['bien'] - 3 / (1.08 / (0.42 * 0.9))) < 1e-3, c['BD101'])
        for m, roas in (('BD101', 3), ('BD102', 2.7), ('BD103', 2.6)):
            ok(f'{m}: trên hay dưới 1 khớp với lãi lỗ tính tay', (c[m]['bien'] >= 1) == (lai_that(roas, c[m]['hoan']) >= 0), c[m])
        ok('mã lãi mỏng không bị báo lỗ', not any('lỗ' in t for t in c['BD101']['cong']) and 'Lãi mỏng' in c['BD101']['ly_do'] and c['BD101']['hang'] not in 'DE', c['BD101'])
        ok('mã lỗ thật vẫn bị báo', any('lỗ' in t for t in c['BD102']['cong']) and c['BD102']['hang'] in 'DE', c['BD102'])
        ok('ROAS sau hoàn vẫn đúng', abs(c['BD101']['roas_sau_hoan'] - 2.7) < 1e-3)
        ok('biên từng trường hợp', abs(k['tay'][0] - 1.05) < 1e-6 and k['tay'][1:3] == [None, 0.0] and abs(k['tay'][3] - 1) < 1e-9, k['tay'])
        ok('từ ngày sau đến ngày thì báo', 'trước' in (k['loi'] or ''), k['loi'])
        ok('hôm nay chưa có số ads: nói được ngày đủ số', k['nd'] == ng(-1), k['nd'])
        ok('Tỷ lệ hoàn theo ngày gửi', k['hoan'] == [0, ng(-1), 30], k['hoan'])
        ok('phân trang ở máy chủ', [[t, len(d)] for t, d in k['trang']] == [[1, 10], [3, 5], [2, 5]], k['trang'])

VD = """import json
from crm import core, du_an
du_an.nap_api()
from da import ads, api_hoan, api_nap_ads as na
db = core.db()
ng = lambda n: core.cong_ngay(core.hom_nay(), n)
DAU = ['Mã vận đơn', 'Trạng thái vận đơn', 'SĐT người nhận', 'Địa chỉ người nhận', 'Tên người nhận', 'Địa chỉ hành chính', 'Nội dung hàng hóa', 'Thời gian tạo đơn', 'Trọng lượng tính phí', 'Cước phí', 'Phương thức kết toán', 'Giao một phần', 'Tiền thu hộ COD', 'COD thực thu']
def d(ma, tt, nd, cod, thu, mp='Tick 1 phần', sdt='0912000001'):
    return [ma, tt, sdt, 'Số 1', 'Người nhận', 'Phường X, Hà Nội', nd, ng(-1) + ' 09:34', '0.5', '22000', 'x', mp, str(cod), str(thu)]
A, B = 'Giao thành công', 'Đã giao 1 phần'
tep = [DAU, d('1', A, 'BD522XAL,', 1000000, 1000000), d('2', A, 'BD522XAL,', 1000000, 30000, B), d('3', A, 'BD522XAL+BD533DOS,', 1200000, 600000, B), d('4', A, 'BD522XAL,', 20000, 20000),
  d('5', 'Ký nhận chuyển hoàn', 'BD522XAL,', 500000, 0), d('6', 'Đăng ký chuyển hoàn', 'BD522XAL,', 300000, 300000), d('7', A, 'BD571 XANH L THU VỀ BD361 XANH L,', 575000, 0, B),
  d('8', 'Hủy', 'BD522XAL,', 900000, 900000), d('9', 'Đang giao hàng', 'BD522XAL,', 900000, 900000), d('10', 'Kiện vấn đề', 'BD522XAL,', 700000, 700000), d('11', A, 'BD522XAL,', 1000000, 30000)]
db.execute("INSERT INTO customers(id,name,phone,created,updated) VALUES(1,'K','0912000001','2026-01-01','2026-01-01')")
db.execute("INSERT INTO van_don(ma_vd,ngay,ma,tt_goc,cod,thuc_thu,tinh_hoan) VALUES('3',?,'BD533','Đang vận chuyển',1200000,1200000,0)", (ng(-1),))
db.execute("INSERT INTO ds_dong(dong_so,ngay,noi_dung,doanh_thu,sdt,page,tk,chot) VALUES(1,?,'BD522XAL',300000,'0912000001','Page A','TK A',1)", (ng(-1),))
class X:
    def __init__(s, **q): s.db, s.q = db, q
xem = na.xem_truoc(db, 'vd', na.dich('vd', tep))
truoc = db.execute('SELECT COUNT(*) FROM van_don').fetchone()[0]
m = na.ghi(db, 'vd', na.dich('vd', tep))
t = api_hoan.tong(X(tu=ng(-1), den=ng(-1)))
pt = ads.hoan(db, None, ng(-1), ng(-1))['']
lai = na.ghi(db, 'vd', na.dich('vd', tep))
cu = [DAU, d('2', 'Đang vận chuyển', 'BD522XAL,', 1000000, 1000000), d('10', A, 'BD522XAL,', 700000, 700000)]
na.ghi(db, 'vd', na.dich('vd', cu))
q = lambda s: [list(r) for r in db.execute(s)]
# Bảng tổng (không có cột SĐT người nhận) còn trạng thái cũ, nạp sau tệp của hãng
SH = ['Mã vận đơn', 'Ngày tạo', 'Nội dung hàng hóa', 'Tiền thu hộ (COD)', 'COD thực thu', 'Trạng thái gốc']
s = lambda ma, tt, cod, thu: [ma, ng(-1), 'BD522XAL', str(cod), str(thu), tt]
truoc_sheet = q("SELECT ma_vd,tt_goc,thuc_thu FROM van_don WHERE ma_vd IN('2','5','6','9') ORDER BY ma_vd")
na.ghi(db, 'vd', na.dich('vd', [SH, s('2', A, 1000000, 1000000), s('5', 'Đang vận chuyển', 500000, 500000), s('6', 'Đang giao hàng', 300000, 300000), s('9', 'Đã lấy hàng', 900000, 900000), s('99', 'Đã lấy hàng', 100000, 100000)]), None, 'Google Sheet')
sau_sheet = q("SELECT ma_vd,tt_goc,thuc_thu FROM van_don WHERE ma_vd IN('2','5','6','9') ORDER BY ma_vd")
na.ghi(db, 'vd', na.dich('vd', [SH, s('6', 'Ký nhận chuyển hoàn', 300000, 0), s('99', 'Đợi lấy hàng', 100000, 100000)]), None, 'Google Sheet')
tien = q("SELECT ma_vd,tt_goc,sdt<>'' FROM van_don WHERE ma_vd IN('6','99') ORDER BY ma_vd")
print(json.dumps(dict(sheet=[truoc_sheet, sau_sheet, tien], truoc=truoc, xem=[xem['moi'], xem['doi']], m=[m['moi'], m['doi'], m['giu']], lai=[lai['moi'], lai['doi'], lai['giu']], tong=t['tong'], tinh=[r['khoa'] for r in t['theo_tinh']], pt=pt,
  sau=q("SELECT ma_vd,tt_goc,thuc_thu FROM van_don WHERE ma_vd IN('2','10') ORDER BY ma_vd"), ma3=q("SELECT ma,sdt,customer_id FROM van_don WHERE ma_vd='3'"), noi=q("SELECT page,tk,ds_id IS NOT NULL FROM van_don WHERE ma_vd='6'")), ensure_ascii=False))
"""
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
    r = chay_ma(os.path.join(tam, 'vd.db'), VD)
    if r.returncode:
        ok('vận đơn: chạy được', False, r.stderr[-1500:])
    else:
        k = json.loads(r.stdout.strip().split('\n')[-1])
        t = k['tong']
        # Tính tay: đơn 2 mất 970.000, đơn 5 mất 500.000, đơn 6 mất 300.000 (tệp vẫn ghi thực thu đủ). Mẫu số: đơn 1, 2, 3, 4, 5, 6, 11
        ok('hoàn: số đơn vào mẫu số', t['don'] == 7 and t['cod'] == 5020000, t)
        ok('hoàn: tiền hoàn đúng quy tắc', t['chenh'] == 1770000 and t['pt'] == round(1770000 * 100 / 5020000, 2), t)
        ok('hoàn: bom, trả hết, nhận một phần đếm riêng', (t['bom'], t['tra_het'], t['doi']) == (2, 1, 1), t)
        ok('hoàn: nhận một phần không tính là hoàn', t['tra_bot'] >= 600000, t)
        ok('hoàn: đơn đang đi gồm đang giao, kiện vấn đề', t['dang_di'] == 2, t)
        ok('hoàn: quảng cáo dùng cùng con số', k['pt']['pt'] == t['pt'], k['pt'])
        ok('vận đơn: xem trước không ghi', k['truoc'] == 1 and k['xem'] == [10, 1], k['xem'])
        ok('vận đơn: nạp rồi nạp lại không nhân đôi', k['m'] == [10, 1, 0] and k['lai'] == [0, 0, 11], (k['m'], k['lai']))
        ok('vận đơn: lấy tỉnh từ địa chỉ hành chính', k['tinh'] == ['Hà Nội'], k['tinh'])
        ok('vận đơn: tệp cũ hơn không kéo đơn đã xong về đang giao', k['sau'] == [['10', 'Giao thành công', 700000], ['2', 'Giao thành công', 30000]], k['sau'])
        ok('vận đơn: bảng tổng còn trạng thái cũ không ghi lại lên tệp của hãng', k['sheet'][0] == k['sheet'][1] and len(k['sheet'][0]) == 4, k['sheet'])
        ok('vận đơn: bảng tổng vẫn đưa được đơn tới kết quả, đơn chỉ có ở bảng tổng vẫn sửa bình thường', k['sheet'][2] == [['6', 'Ký nhận chuyển hoàn', 1], ['99', 'Đợi lấy hàng', 0]], k['sheet'][2])
        ok('vận đơn: giữ mã chính, có số điện thoại, nối khách', k['ma3'] == [['BD533', '0912000001', 1]], k['ma3'])
        ok('vận đơn: Page, tài khoản lấy theo dòng doanh số đã nối', k['noi'] == [['Page A', 'TK A', 1]], k['noi'])
# YC-217: đơn khách trả trước (không có tiền thu hộ) cũng được đếm, nên các dòng theo mã, Page, tài khoản, tỉnh cộng lại bằng ô tổng
TRA_TRUOC = """import json
from crm import core, du_an
du_an.nap_api()
from da import ads, api_hoan
from da.ads import *
db = core.db()
ng = lambda n: cong_ngay(core.hom_nay(), n)
def vd(ma, n, cod, hoan=0):
    for i in range(n):
        db.execute("INSERT INTO van_don(ma_vd,ngay,ma,tt_goc,cod,thuc_thu,tinh_hoan,page,tk,tinh) VALUES(?,?,?,?,?,?,1,?,?,?)",
                   (f'{ma}-{i}', ng(-1), ma, 'Ký nhận chuyển hoàn' if i < hoan else 'Giao thành công', cod, 0 if i < hoan else cod, 'P ' + ma, 'T ' + ma, 'Tỉnh ' + ma))
vd('BD1', 8, 100000, 2); vd('BD2', 6, 0); vd('BD3', 2, 0, 1)
db.commit()
class X:
    def __init__(s, **q): s.db, s.q = db, q
t = api_hoan.tong(X(tu=ng(-1), den=ng(-1)))
h = ads.hoan(db, 'ma', ng(-1), ng(-1))
print(json.dumps(dict(tong=[t['tong'][k] for k in ('don', 'cod', 'chenh', 'pt')], cong={k: [sum(r[c] for r in t['theo_' + k]) for c in ('don', 'cod', 'chenh')] for k in ('ma', 'page', 'tk', 'tinh')},
  ma={r['khoa']: [r['don'], r['pt']] for r in t['theo_ma']}, tinh={r['khoa']: r['pt'] for r in t['theo_tinh']}, cham={k: v['pt'] for k, v in h.items()}), ensure_ascii=False))
"""
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
    r = chay_ma(os.path.join(tam, 'tt.db'), TRA_TRUOC)
    if r.returncode:
        ok('đơn trả trước: chạy được', False, r.stderr[-1500:])
    else:
        k = json.loads(r.stdout.strip().split('\n')[-1])
        ok('YC-217: các dòng theo mã, Page, tài khoản, tỉnh cộng lại bằng ô tổng, kể cả đơn trả trước', k['tong'][:3] == [16, 800000, 200000] and all(v == k['tong'][:3] for v in k['cong'].values()), k)
        ok('YC-217: mã toàn đơn trả trước không hoàn là 0%, có đơn hoàn thì chưa tính được, không ghi bừa 0%', k['ma'] == {'BD1': [8, 25.0], 'BD2': [6, 0.0], 'BD3': [2, None]} and k['tinh'] == {'Tỉnh BD1': 25.0, 'Tỉnh BD2': 0.0, 'Tỉnh BD3': None}, k)
        ok('YC-217: chấm camp dùng số riêng của mã trả trước, mã chưa tính được thì bỏ qua để lấy mức chung', k['cham'] == {'BD1': 25.0, 'BD2': 0.0}, k['cham'])
print(f'Đúng {so[0]}, sai {so[1]}')
sys.exit(bool(so[1]))
