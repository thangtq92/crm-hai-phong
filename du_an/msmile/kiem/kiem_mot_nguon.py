"""Kiểm mọi màn cùng một nguồn: từ ngày tinh_tu là đơn POS Cake và chi Facebook, bảng Google Sheet cũ không lẫn vào. Dữ liệu bịa, thư mục tạm.
Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_mot_nguon.py"""
import datetime as dt
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiem_msmile import chay_ma, ok, so  # noqa: E402

MA = """import json
from crm import core, du_an, noi_bo, quyen
du_an.nap_api(); import crm.api_bao_cao, crm.api_don, crm.api_nguon
from crm import don_xl, nguon_so as ns
from da import ads, api_camp, api_dao_ads, api_phan_tich as p, nguon_so
db = core.db(); ng = lambda n: core.cong_ngay(core.hom_nay(), n)
db.execute("INSERT INTO users(id,name,username,role) VALUES(1,'Hải','u1','quanly')"); db.execute("INSERT INTO users(id,name,username,role) VALUES(2,'Ngọc','u2','sale')")
n = 0
def don(ngay, tien, qc='', tt=1, cu=1, pos=1, st='Chờ giao', nguon='', loai='Bán'):
    global n; n += 1
    k = db.execute("INSERT INTO customers(name,phone,source,created,updated) VALUES('K',?,?,?,?)", (f'0900{n:06d}', nguon, ng(ngay), ng(ngay))).lastrowid
    o = db.execute("INSERT INTO orders(customer_id,user_id,hang,so_luong,loai,subtotal,total,receiver,phone,address,pay,eta,status,created,cu,nguon,ma_ngoai) VALUES(?,2,'BD1',1,?,?,?,'x','0','x','COD','',?,?,?,'pancake',?)", (k, loai, tien, tien, st, ng(ngay) + 'T09:00:00', cu, str(n))).lastrowid
    if pos: db.execute("INSERT INTO don_pos(order_id,shop,ma,tt_goc,quang_cao) VALUES(?,'1',?,?,?)", (o, str(n), tt, qc))
    return o
for d in range(-3, 1):   # Sheet ghi khác hẳn: từ mốc trở đi không được lẫn vào
    db.execute("INSERT INTO ads_ngay(ngay,tk,camp,ma,chi,mess) VALUES(?,'TK 1','c','BD1',7777,1)", (ng(d),))
    for i in range(3): db.execute("INSERT INTO ds_dong(dong_so,ngay,sdt,sale,doanh_thu,chot,camp,tk) VALUES(1,?,?,'Hải',500,1,'c','TK 1')", (ng(d), f'0911{d + 9}{i:05d}'))
db.execute("INSERT INTO fb_camp(id,ten,tk,mess) VALUES('k','c','TK 1',1)"); db.execute("INSERT INTO fb_qc(id,camp_id) VALUES('100000001','k')")
for d in range(-1, 1): db.execute("INSERT INTO fb_qc_ngay(ngay,qc_id,camp_id,chi,tin_nhan) VALUES(?,'100000001','k',4000,3)", (ng(d),))
db.execute("INSERT INTO settings(key,value) VALUES('nguon_ads_that',?)", (json.dumps(dict(luc=ng(0) + 'T10:20:00', tu=ng(-1))),))
don(0, 1000, '100000001'); don(0, 2000, '100000001', cu=0); fbkh = don(0, 3000, nguon='Facebook Ads'); zl = don(0, 400, nguon='Zalo'); tay = don(0, 60, cu=0)
db.execute("INSERT INTO don_xl(order_id,kenh) VALUES(?,'ads_fb')", (tay,))
don(0, 90000, '100000001', tt=0); don(0, 0, tt=17); don(0, 80000, '100000001', st='Hủy đơn', tt=6); don(0, 5, cu=0, pos=0); don(-1, 700, '100000001'); don(-3, 99999, '100000001')
for i in range(3): db.execute("UPDATE orders SET hang='' WHERE id=?", (don(0, 0, tt=0, cu=0),))   # khách vừa để lại số
db.commit(); core.xoa_nho()
class X:
    def __init__(s, q, u=1, body=None): s.db, s.q, s.body, s.user = db, q, body or {}, dict(db.execute('SELECT * FROM users WHERE id=?', (u,)).fetchone())
    def co(s, *k): return quyen.co(s.user, *k)
def api(d, u=1, **q): return core.ROUTES['GET', d][0](X(q, u))
def nb(d, **q): return noi_bo.DUONG['GET', d](db, {}, q)
H = dict(tu=ng(0), den=ng(0)); kq = {}
sn = nb('/noi-bo/so-ngay', **H); v = sn['ngay'][ng(0)]; tc = nb('/noi-bo/toan-canh', **H); vp = nb('/noi-bo/van-phong', ngay=ng(0))
a = tc['nay']['ads']; tong = lambda t: [t['don_tong'], t['dt_tong'], t['tong']['chi'], t['tong']['don'], t['tong']['dt']]
ds = api('/api/don', **H); db_ = api('/api/dashboard', **H)['nay']['tong']; bc = api('/api/bao_cao', **H)['nay']['tong'] if 'nay' in api('/api/bao_cao', **H) else None
kq['man'] = {'so-ngay': [v['don_moi'], v['doanh_so']], 'toan-canh': [tc['nay']['don'], tc['nay']['tien']], 'nguoi': [sum(r[k] for r in tc['nguoi']) + tc['chua_gan'][k] for k in ('don', 'tien')],
  'van-phong': [len(vp['don']), sum(r[2] for r in vp['don'])], 'dashboard': [db_['so_don'], db_['doanh_thu']], 'don': [ds['tinh']['so_don'], ds['tinh']['doanh_thu']], 'bay-ngay': nb('/noi-bo/bay-ngay', id=2, den=ng(0))['ngay'][-1][1:],
  'phan-tich': tong(api('/api/ads/phan_tich', **H))[:2], 'ads-pos': tong(p.tinh(db, ng(0), ng(0), p._loc({}), 'camp', p.THAT))[:2]}
dao = api('/api/ads/dao', ky='nay')['tong']
kq['ads'] = {'toan-canh': [a['chi'], a['don'], a['dt']], 'phan-tich': tong(api('/api/ads/phan_tich', **H))[2:], 'ads-pos': tong(p.tinh(db, ng(0), ng(0), p._loc({}), 'camp', p.THAT))[2:], 'tang-tat': [dao['chi'], dao['don'], dao['dt']]}
g = api('/api/nguon_so', **H); kq['nguon'] = g; kq['nguon_sale'] = api('/api/nguon_so', 2, **H); kq['de_so'] = ds['de_so']; kq['bang_cu'] = [api('/api/nguon_so', tu=ng(a), den=ng(0)) for a in (-3, -1)]; kq['nb'] = [sn['nay']['nguon'], tc['nguon']]
kq['cu'] = [nb('/noi-bo/so-ngay', tu=ng(-3), den=ng(-3))['ngay'][ng(-3)][k] for k in ('don_moi', 'doanh_so')], tong(api('/api/ads/phan_tich', tu=ng(-3), den=ng(-3)))[:3]
kq['hai'] = [sum(d[k] for d in nb('/noi-bo/so-ngay', tu=ng(-3), den=ng(0))['ngay'].values()) for k in ('don_moi', 'doanh_so')], tong(api('/api/ads/phan_tich', tu=ng(-3), den=ng(0)))[:3]
kq['kenh'] = {d['id']: d['kenh'] for d in ds['ds']}; kq['ma'] = [fbkh, zl, tay]
kq['xem_don'] = sorted(r['doanh_thu'] for r in api('/api/ads/phan_tich/don', tu=ng(-3), den=ng(0))['ds'])
db.execute("INSERT INTO fb_camp(id,ten,tk,mess) VALUES('k2','lâu rồi','TK 1',1)"); db.execute("INSERT INTO fb_qc(id,camp_id) VALUES('100000002','k2')")
db.execute("INSERT INTO fb_qc_ngay(ngay,qc_id,camp_id,chi,tin_nhan) VALUES(?,'100000002','k2',900,1)", (ng(-20),))
r = p.tinh(db, ng(-25), ng(0), p._loc({}), 'camp', p.THAT); kq['lau'] = [(x['chi'], x['roas3']) for x in r['lang_phi']['ds'] if x['ten'] == 'lâu rồi']
print(json.dumps(kq))"""

moc = (dt.date.today() - dt.timedelta(days=1)).isoformat()
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
    r = chay_ma(os.path.join(tam, 't.db'), MA, moc)
if r.returncode:
    print(r.stderr[-2500:])
    sys.exit(1)
d = json.loads(r.stdout)
ok('một ngày: mọi màn cùng số đơn, cùng số tiền', all(v == [6, 6465] for v in d['man'].values()), d['man'])
ok('một ngày: mọi màn cùng chi ads Facebook, cùng số đơn từ ads', all(v == [4000, 2, 3000] for v in d['ads'].values()), d['ads'])
n = d['nguon']
ok('dòng nguồn: tên, tổng doanh thu, từ ads, chờ xác nhận tách riêng', (n['ten'], n['don'], n['tien'], n['ads'], (n['cho']['so'], n['cho']['tien']), len(n['dong'])) == ('POS', 6, 6465, dict(don=2, dt=3000, chi=4000), (2, 90000), 4), n)
ok('để lại số: màn Đơn hàng đếm riêng, không nằm trong chờ xác nhận', (d['de_so'], n['cho']['so']) == (3, 2), (d['de_so'], n['cho']))
ok('kỳ chạm bảng cũ thì dòng nguồn ghi rõ, kỳ từ mốc thì không', ['gồm bảng Doanh số cũ' in x['dong'][1] for x in d['bang_cu']] == [True, False] and 'bảng' not in str(n['dong']), d['bang_cu'])
ok('người chỉ xem phần mình: dòng nguồn không có số của cả đội', set(d['nguon_sale']) == {'ten', 'luc', 'chu', 'dong'}, d['nguon_sale'])
ok('số gửi Trung tâm có nguồn và phần chờ', all(x['ten'] == 'POS' and (x['cho']['so'], x['cho']['tien']) == (2, 90000) for x in d['nb']), d['nb'])
ok('trước mốc vẫn là bảng cũ', d['cu'] == [[3, 1500], [3, 1500, 7777]], d['cu'])
ok('khoảng nằm qua mốc: mỗi ngày một nguồn, không cộng hai lần', d['hai'] == [[3 * 2 + 1 + 6, 3000 + 700 + 6465], [13, 10165, 7777 * 2 + 8000]], d['hai'])
k = {str(i): v for i, v in d['kenh'].items()}
ok('không có ID quảng cáo thì là tự nhiên hoặc Zalo, kể cả khi hồ sơ hay người sửa ghi Facebook', [k[str(i)] for i in d['ma']] == ['tu_nhien', 'zalo', 'tu_nhien'], (d['kenh'], d['ma']))
ok('danh sách đơn đứng sau con số cộng đúng bằng tổng', sum(d['xem_don']) == 10165, d['xem_don'])
ok('camp ngừng chạy hơn 14 ngày: xem khoảng dài vẫn ra số, ROAS 3 ngày để trống', d['lau'] == [[900, None]], d['lau'])
print(f'Đúng {so[0]}, sai {so[1]}')
sys.exit(so[1] > 0)
