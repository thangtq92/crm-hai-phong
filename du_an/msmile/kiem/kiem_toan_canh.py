"""Kiểm số Msmile cho Tổng quan 360 trên dữ liệu bịa, thư mục tạm. Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_toan_canh.py"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiem_msmile import chay_ma, ok, so  # noqa: E402

MA = """import json, random
from crm import core, du_an, noi_bo
du_an.nap_api()
from da import api_phan_tich as p
db = core.db(); ng = lambda n: core.cong_ngay(core.hom_nay(), n); R = random.Random(7)
for i, ten in enumerate(('Nguyễn Thu Thảo', 'Trần Đào', 'Lê Hoa', 'Phạm Hoa'), 1): db.execute("INSERT INTO users(id,name,username,role) VALUES(?,?,?,'sale')", (i, ten, f'u{i}'))
for i in range(1, 121): db.execute("INSERT INTO customers(id,name,phone,created,updated) VALUES(?,?,?,?,?)", (i, 'K', f'0900{i:06d}', ng(-60), ng(-60)))
def sheet(n, sale, tien, chot=1, doi=0, kh=1, camp=''): db.execute("INSERT INTO ds_dong(dong_so,ngay,sdt,sale,doanh_thu,chot,doi,camp,tk) VALUES(1,?,?,?,?,?,?,?,'TK 1')", (ng(n), f'0900{kh:06d}', sale, tien, chot, doi, camp))
oid = [0]
def don(n, ai, tien, kh, loai='Bán', st='Chờ giao', qc=''):
    oid[0] += 1
    db.execute("INSERT INTO orders(id,customer_id,user_id,loai,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,discount) VALUES(?,?,?,?,'BD1',0,?,'x','0','x','COD','',?,?,1000)", (oid[0], kh, ai, loai, tien, st, ng(n) + 'T09:00:00'))
    db.execute("INSERT INTO don_pos(order_id,shop,ma,tt_goc,quang_cao) VALUES(?,'1',?,1,?)", (oid[0], str(oid[0]), qc))
# Bảng Doanh số cũ có ngày -9..-4, sau đó là đơn trong CRM
sheet(-9, 'Thảo', 100, kh=1); sheet(-5, 'thảo ', 200, kh=1); sheet(-5, 'NGUYỄN THU THẢO', 300, kh=2); sheet(-5, 'dao', 400, kh=3); sheet(-4, 'Hoa', 500, kh=4); sheet(-4, 'hoa', 50, 0, 1, 4)
sheet(-4, 'Người Cũ', 600, kh=5); sheet(-4, '', 700, kh=6); sheet(-4, 'Thảo', 999, 0, 0, 7); sheet(-9, 'Người  cũ', 60, kh=8)
don(-5, 1, 77777, 9)   # ngày đã có trong bảng: không cộng hai nguồn
don(-2, 1, 1000, 1); don(-2, None, 2000, 2); don(-1, 2, 3000, 2); don(-1, 2, 40, 2, 'Đổi'); don(-1, 2, 5000, 3, st='Hủy đơn'); don(0, 1, 6000, 10)
db.commit()
def goi(duong, **q):
    db.commit(); core.xoa_nho()
    with core.doc() as d: return noi_bo.DUONG['GET', duong](d, {}, q)
ky = dict(tu=ng(-5), den=ng(0), ttu=ng(-11), tden=ng(-6))
kq = {'a': goi('/noi-bo/toan-canh', **ky), 'a_ngay': goi('/noi-bo/so-ngay', tu=ky['tu'], den=ky['den']), 'cu': goi('/noi-bo/toan-canh', tu=ng(-11), den=ng(-6))}
kq['vp'] = [goi('/noi-bo/van-phong', ngay=ng(-i)) for i in range(12)]; kq['vp_ngay'] = [goi('/noi-bo/so-ngay', tu=ng(-i), den=ng(-i))['ngay'][ng(-i)] for i in range(12)]
# Quảng cáo: chỉ có Sheet, rồi có thêm Facebook; so với chính màn Phân tích Ads
for i in range(60): db.execute("INSERT INTO ads_ngay(ngay,tk,camp,ma,chi,tin_nhan,mess) VALUES(?,'TK 1',?,'BD1',?,?,?)", (ng(-(i % 12)), f'c{i % 5}', R.randint(10, 90) * 1000, i % 7, i % 9 > 0))
for i in range(30): sheet(-(4 + i % 6), 'Thảo', R.randint(1, 9) * 100000, camp=f'c{i % 5}', kh=20 + i)
db.commit()
def so_tong(k, g, tu, den):
    t = p.tinh(db, tu, den, {}, g=g); c = t['chung']['hoa_hong']; t = t['tong']; a = k['ads']
    return [[a['chi'], a['dt'], a['don'], a['tin'], a['roas'], k['hoa_hong'], a['hoa_von']], [t['chi'], t['dt'], t['don'], t['tin_nhan'], t['roas'], c, round(p.hoa_von(.82), 2)]]
x = goi('/noi-bo/toan-canh', **ky); kq['sheet'] = [so_tong(x['nay'], p.SHEET, ky['tu'], ky['den']), so_tong(x['truoc'], p.SHEET, ky['ttu'], ky['tden']), x['ads_nguon']]
db.execute("INSERT INTO settings(key,value) VALUES('nguon_ads_that',?)", (json.dumps(dict(luc=ng(0) + 'T10:20:00')),))
for i in range(4): db.execute('INSERT INTO fb_camp(id,ten,tk,mess) VALUES(?,?,?,?)', (f'k{i}', f'camp {i}', 'TK 1', i < 3)); db.execute('INSERT INTO fb_qc(id,camp_id) VALUES(?,?)', (f'q{i}', f'k{i}'))
for i in range(20): db.execute("INSERT INTO fb_qc_ngay(ngay,qc_id,camp_id,chi,tin_nhan) VALUES(?,?,?,?,?)", (ng(-(i // 4)), f'q{i % 4}', f'k{i % 4}', R.randint(10, 90) * 1000, i))
for i in range(40): don(-(i % 6), 1 + i % 3, R.randint(1, 9) * 100000, 60 + i % 30, ['Bán', 'Bán', 'Đổi'][i % 3], ['Chờ giao', 'Đang giao', 'Hoàn hàng'][i % 7 % 3], f'q{i % 5}')
db.commit()
x = goi('/noi-bo/toan-canh', **ky); kq['fb'] = [so_tong(x['nay'], p.THAT, ky['tu'], ky['den']), x['ads_nguon']]
s = goi('/noi-bo/so-ngay', tu=ky['tu'], den=ky['den'])['ngay'].values()
kq['khop'] = [[x['nay'][k], sum(n[k] for n in x['nguoi']) + x['chua_gan'][k], sum(n[v] for n in s)] for k, v in (('tien', 'doanh_so'), ('don', 'don_moi'))]
m, t = du_an.luat().ads_ma(db, 'bd1', ng(-11), ng(0)), p.tinh(db, ng(-11), ng(0), {'ma': 'BD1'}, cap='ma')['tong']
kq['mot_ma'] = [[m['chi'], m['dt'], m['don']], [t['chi'], t['dt'], t['don']], du_an.luat().ads_ma(db, 'KHONGCO', ng(-11), ng(0))]
db.execute("UPDATE fb_qc_ngay SET nguon='pos'"); kq['tam'] = goi('/noi-bo/toan-canh', **ky)['ads_nguon']
# Khách mẫu có đơn: số nộp Trung tâm, số từng người không được đổi; màn trong dự án (ca_mau) thì vẫn thấy
L, k5 = du_an.luat(), (ng(-5), ng(0)); ky_ = lambda **k: [sum(n[v] for n in L.so_ngay(db, *k5, **k)['ngay'].values()) for v in ('doanh_so', 'don_moi')]
ng_ = lambda: [sum(n[v] for n in L.ban_theo_nguoi(db, *k5)) for v in ('tien', 'don')]
truoc = [ky_(), ng_()]; db.execute("INSERT INTO customers(id,name,phone,created,updated,mau) VALUES(900,'Mẫu','0900900900',?,?,1)", (ng(-1), ng(-1))); don(-1, 1, 7000000, 900); db.commit(); core.xoa_nho()
kq['mau'] = [truoc, [ky_(), ng_()], ky_(ca_mau=True)]
print(json.dumps(kq))"""

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
    r = chay_ma(os.path.join(tam, 't.db'), MA)
if r.returncode:
    print(r.stderr[-2500:])
    sys.exit(1)
d = json.loads(r.stdout)
a, nay = d['a'], d['a']['nay']
p = {n['id'] or n['ten']: n for n in a['nguoi']}
ok('doanh số khớp so_ngay, không cộng hai nguồn', [nay['tien'], nay['don']] == [sum(n[k] for n in d['a_ngay']['ngay'].values()) for k in ('doanh_so', 'don_moi')] == [14790, 10], nay)
vp = [[len(x['don']) + sum(r[1] for r in x['khong_gio']), sum(r[2] for k in ('don', 'doi', 'khong_gio') for r in x[k])] for x in d['vp']]
ok('màn Văn phòng: từng ngày bằng doanh số, không cộng hai nguồn', vp == [[n['don_moi'], n['doanh_so']] for n in d['vp_ngay']] and sum(v[0] for v in vp[:6]) == 10 and not d['vp'][5]['don'] and d['vp'][5]['khong_gio'], (vp, d['vp_ngay']))
ok('chia theo người cộng chưa gán bằng tổng', [sum(n[k] for n in a['nguoi']) + a['chua_gan'][k] for k in ('tien', 'don')] == [14790, 10], (a['nguoi'], a['chua_gan']))
ok('tên trong bảng khớp không dấu, không phân biệt hoa thường, khớp tên gọi', (p[1]['tien'], p[1]['don'], p[1]['tien_truoc'], p[2]['tien'], p[2]['don']) == (7500, 4, 100, 3440, 2), p)
ok('hai người cùng tên gọi thì không gán bừa, giữ tên', p['Hoa']['id'] is None and p['Hoa']['tien'] == 550 and p['Hoa']['don'] == 1 and p[3]['tien'] == p[4]['tien'] == 0, p)
ok('người không còn trong CRM giữ tên, gộp cách viết', p['Người Cũ']['tien'] == 600 and p['Người Cũ']['tien_truoc'] == 60, p)
ok('không tên, không người bán thì chưa gán', a['chua_gan'] == dict(don=2, tien=2700, viec=0), a['chua_gan'])
ok('khách cũ theo người', p[1]['lai'] == 1 and p[2]['lai'] == 1, p)
ok('tái mua đếm trên bảng đơn, mẫu số riêng', (nay['don_dem'], nay['don_cu'], nay['tien_cu'], nay['khach_mua']) == (5, 1, 3000, 4), nay)
ok('kỳ nằm trọn trong bảng cũ: không biết tiền giảm', d['cu']['nay']['giam'] is None and nay['giam'] == 6000, (d['cu']['nay'], nay['giam']))
ok('kỳ có ngày nằm trong bảng cũ: không đoán số đã giao, hoàn, hủy', all(nay[k] is None for k in ('da_giao', 'da_thu', 'hoan', 'tien_hoan', 'huy', 'tien_huy')), nay)
ok('chưa có bảng Ads nào thì None', nay['ads'] is None and nay['hoa_hong'] is None and a['ads_nguon'] == '', nay)
ok('trang một sản phẩm: quảng cáo của mã bằng màn Phân tích Ads lọc mã đó', d['mot_ma'][0] == d['mot_ma'][1] and d['mot_ma'][0][0] > 0 and d['mot_ma'][2] is None, d['mot_ma'])
ok('chỉ có Google Sheet: khớp tổng của màn Phân tích Ads', all(x == y for x, y in d['sheet'][:2]) and 'Google Sheet' in d['sheet'][2] and d['sheet'][0][0][0] > 0 and d['sheet'][0][0][2] > 0, d['sheet'])
ok('có Facebook: khớp tổng của màn Ads từ POS, Facebook', d['fb'][0][0] == d['fb'][0][1] and d['fb'][0][0][2] > 0, d['fb'])
ok('nói rõ nguồn, giờ cập nhật, kỳ trước khác nguồn', d['fb'][1].startswith('Facebook, cập nhật 10:20') and 'Kỳ trước: Google Sheet' in d['fb'][1] and d['tam'].startswith('Chi phí tạm từ POS Cake'), (d['fb'][1], d['tam']))
ok('thêm nhiều đơn vẫn khớp', all(len(set(x)) == 1 for x in d['khop']), d['khop'])
ok('đơn của khách mẫu không vào số nộp Trung tâm, số từng người; màn trong dự án vẫn thấy', d['mau'][0] == d['mau'][1] and d['mau'][0][0] == d['mau'][0][1] and d['mau'][2] == [d['mau'][0][0][0] + 7000000, d['mau'][0][0][1] + 1], d['mau'])
print(f'Đúng {so[0]}, sai {so[1]}')
sys.exit(bool(so[1]))
