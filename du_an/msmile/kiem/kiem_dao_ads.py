"""Kiểm số và luật xếp việc của màn "Tăng, tắt, lên camp" trên dữ liệu bịa, thư mục tạm. Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_dao_ads.py"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiem_msmile import chay_ma, ok, so  # noqa: E402

MA = """import json
from crm import core, du_an
du_an.nap_api()
from da import api_dao_ads as da_, api_phan_tich as p
db = core.db()
ng = lambda n: core.cong_ngay(core.hom_nay(), n)
class X:
    def __init__(s, **q): s.db, s.q, s.body, s.user = db, q, {}, {'id': None}
def loi(f):
    try: f(); return ''
    except core.Loi as e: return e.msg
trong = da_.dao(X())
def a(n, tk, camp, nhom, ma, chi, mess=1):
    db.execute("INSERT INTO ads_ngay(ngay,tk,tk_id,camp,nhom_qc,nhom_id,ma,page,trang_thai,chi,mess) VALUES(?,?,?,?,?,?,?,'Page 1','Đang chạy',?,?)", (ng(n), tk, tk, camp, nhom, nhom + camp, ma, chi, mess))
def d(i, n, camp, tk, tien, chot=1, mess=1, qc=''):
    db.execute("INSERT INTO ds_dong(dong_so,ngay,sdt,ma,doanh_thu,so_luong,camp,tk,page,nhom_qc,qc_id,chot,doi,mess) VALUES(?,?,?,'BD1',?,1,?,?,'Page 1','n1',?,?,0,?)", (i, ng(n), '09000000%02d' % i, tien, camp, tk, qc, chot, mess))
for n in range(-9, 0): a(n, 'TK 1', 'A-ABO', 'n1', 'BD1', 100000); a(n, 'TK 1', 'A-ABO', 'n2', 'BD1', 50000)
a(-2, 'TK 2', 'A-ABO', 'n1', 'BD1', 70000)              # trùng tên camp, khác tài khoản
a(-3, 'TK 2', 'chi khong don', 'n1', 'BD2', 90000)
a(-20, 'TK 2', 'don khong chi', 'n1', 'BD3', 10000)     # chi ngoài khoảng, đơn trong khoảng
a(-1, 'TK S', 'sp', 'n1', 'BD1', 999999, 0)
d(1, -1, 'A-ABO', 'TK 1', 500000); d(2, -1, 'A-ABO', 'TK 1', 300000); d(3, -4, 'A-ABO', 'TK 1', 200000); d(4, -2, 'A-ABO', 'TK 2', 400000)
d(5, -2, 'don khong chi', 'TK 2', 600000)
d(6, -1, 'A-ABO', 'TK 1', 111, chot=0); d(7, -1, 'sp', 'TK S', 222, mess=0)
d(8, -1, '', '', 700000); d(9, -1, '', '', 800000, qc='120000999')
db.execute("INSERT INTO nap_ads(luc,tep,bang,so,tu,den) VALUES(?,'t','ads',1,'','')", (core.bay_gio(),))
db.commit()
p.dat_sao(type('Y', (), dict(db=db, user={'id': None}, body=dict(loai='camp', ten='chi khong don', bat=True)))())
r = da_.dao(X(tu=ng(-7), den=ng(-1)))
hai = da_.dao(X(tu=ng(-1), den=ng(-1)))
goc = p.tinh(db, ng(-7), ng(-1), p._loc({}), 'camp')
from da import ads
K1 = ads.ky(ng(0)); K0 = ads.ky(core.cong_ngay(K1['tu'], -1))
ra = dict(trong=trong, r=r, macdinh=[da_.dao(X())[k] for k in ('tu', 'den')], ky=[ng(-7), ng(-1)], hai=[len(hai['ngay']), len(hai['camp']), hai['tong']['chi']],
  tong={k: goc['tong'][k] for k in r['tong']}, dong=[[x['ten'], x['tk'], x['chi'], x['dt'], x['don']] for x in goc['ds'] if x['chi'] or x['don']],
  sql=[list(x) for x in db.execute('''SELECT n.ngay, (SELECT TOTAL(chi) FROM ads_ngay t WHERE t.mess=1 AND t.ngay=n.ngay), (SELECT TOTAL(doanh_thu) FROM ds_dong t WHERE t.chot=1 AND t.mess=1 AND t.camp<>'' AND t.ngay=n.ngay)
     FROM (SELECT DISTINCT ngay FROM ads_ngay WHERE ngay BETWEEN ? AND ?) n ORDER BY 1''', (ng(-7), ng(-1)))],
  rong=da_.dao(X(tu=ng(-60), den=ng(-58))), loi=[loi(lambda: da_.dao(X(tu=ng(-200), den=ng(0)))), loi(lambda: da_.dao(X(tu=ng(0), den=ng(-1))))], du200=loi(lambda: da_.dao(X(tu=ng(-199), den=ng(0)))),
  ba=[da_.dao(X(ky='30'))[k] for k in ('tu', 'den')], ba_dung=[ng(-30), ng(-1)], thang=[da_.dao(X(ky='thang'))[k] for k in ('tu', 'den')],
  kyms=[da_.dao(X(ky=n))[k] for n in ('ky_nay', 'ky_truoc') for k in ('tu', 'den')], kyms_dung=[K1['tu'], ng(-1) if ng(-1) >= K1['tu'] else ng(0), K0['tu'], K0['den']],
  thang_dung=[ng(0)[:8] + '01', ng(-1) if ng(-1) >= ng(0)[:8] + '01' else ng(0)],
  hv=p.hoa_hong(1000000, round(1000000 * p.hoa_von(.82)), .82), quyen=core.ROUTES[('GET', '/api/ads/dao')][1])
print(json.dumps(ra, ensure_ascii=False))
"""

MA2 = """import json
from crm import core, du_an
du_an.nap_api()
from da import api_camp as k, api_dao_ads as da_
db = core.db()
ng = lambda n: core.cong_ngay(core.hom_nay(), n)
class X:
    def __init__(s, body=None, **q): s.db, s.q, s.body, s.user = db, q, body or {}, {'id': None}
i = [0]
def a(n, camp, ma, chi, dt=0):
    db.execute("INSERT INTO ads_ngay(ngay,tk,tk_id,camp,nhom_qc,nhom_id,ma,page,trang_thai,chi,mess) VALUES(?,'TK 1','TK 1',?,'n1',?,?,'Page 1','Đang chạy',?,1)", (ng(n), camp, 'n' + camp, ma, chi))
    if dt:
        i[0] += 1
        db.execute("INSERT INTO ds_dong(dong_so,ngay,sdt,ma,doanh_thu,so_luong,camp,tk,page,nhom_qc,qc_id,chot,doi,mess) VALUES(?,?,?,?,?,1,?,'TK 1','Page 1','n1','',1,0,1)", (i[0], ng(n), '09000000%02d' % i[0], ma, dt, camp))
trong = k.api_quyet_dinh(X())
cau = []; db.set_trace_callback(cau.append); core.du_an.luat().ten_camp(db, ['123']); db.set_trace_callback(None)
ke_camp = [d[3] for d in db.execute('EXPLAIN QUERY PLAN ' + cau[0])]
from crm import bao_tin as bt0
from crm.nguon import ghi_cau_hinh
from da import bao_tin as bt
def bao(moc={}): bt._nho.clear() if moc is None else None; return bt.tin(db, moc or {}, bt0.Nguoi(db))
db.execute("INSERT INTO users(id,name,username,role,active) VALUES(1,'Q','q','quanly',1),(2,'S','s','sale',1)")
b = {'trong': bao()}
for n in (-4, -3, -2, -1):
    a(n, '1-tot', 'BD1', 150000, 1500000)
    a(n, '2-hoan', 'BD2', 150000, 1500000)
    a(n, '3-lo', 'BD3', 150000, 150000)
    a(n, '4-khong-don', 'BD4', 100000)
for n in (-3, -2):
    a(n, '7-da-nghi', 'BD1', 1500000, 9000000)          # hôm qua không chạy: chỉ góp vào trần, không ra lời khuyên
a(-1, '5-it', 'BD1', 100000, 1000000)
a(-1, '6-sap-cat', 'BD1', 160000)
for ma, tt in (('BD1', 'giao thanh cong'), ('BD2', 'dang chuyen hoan')):
    for j in range(8):
        db.execute("INSERT INTO van_don(ma_vd,ngay,ma,cod,thuc_thu,tt_goc,tinh_hoan) VALUES(?,?,?,500000,?,?,1)", (ma + str(j), ng(-2), ma, 500000 if ma == 'BD1' else 0, tt))
db.execute("INSERT INTO ngan_sach_ads(tk,camp,nhom_qc,ngan_sach,mess) VALUES('TK 1','1-tot','',200000,1)")
db.execute("INSERT INTO nap_ads(luc,tep,bang,so,tu,den) VALUES(?,'t','ads',1,'','')", (core.bay_gio(),))
db.commit()
r = k.api_quyet_dinh(X()); cu = dict(ds=k.So(db).dang_chay()); dao = da_.dao(X())
dem = [k.dem_viec(db)]
x_ = lambda t: {i['khoa']: [i['ai'], i['ids'], i['tieu'], i['chu']] for i in t['tin']}
b['tat'] = x_(bao()); goc_ = bt._dung_tat; bt._dung_tat = lambda db: [('3-lo', 'TK 1')]; b['giu'] = x_(bao(None)); bt._dung_tat = goc_; bt._nho.clear()
k.api_da_lam(X(dict(camp='4-khong-don', tk='TK 1', hanh_dong='tat'))); b['lam'] = x_(bao())
db.execute("DELETE FROM camp_lenh WHERE camp='4-khong-don'")
moc = bao()['moc']
for i, (tt, u, buoc) in enumerate((('xong', 1, '{}'), ('xong', 1, '{}'), ('hong', 1, '{}'), ('xong', None, '{}'))):
    db.execute("INSERT INTO fb_lenh(ma,loai,cap,doi_tuong,ten,tt,user_id,buoc,luc,xong_luc) VALUES(?,'nhan_ban','camp','9','Tên camp riêng',?,?,?,?,?)", (str(i), tt, u, buoc, core.bay_gio(), core.bay_gio()))
t = bao(moc); b['nb'] = [[i['ai'], i['n'], i['nhieu'], i['nd']] for i in t['su_kien']]; b['nb2'] = [bao()['su_kien'], bao(t['moc'])['su_kien']]
ghi_cau_hinh(db, 'ads_that', {'tk': [{'id': '1', 'ten': 'TK 1'}], 'nguon': 'fb', 'dung': 'Hết hạn'}); b['khoa'] = x_(bao())
db.execute("DELETE FROM fb_lenh"); db.execute("DELETE FROM settings WHERE key='nguon_ads_that'"); db.execute('DELETE FROM users'); db.commit(); bt._nho.clear()
k.api_da_lam(X(dict(camp='1-tot', tk='TK 1', hanh_dong='tang')))
k.api_lap(X({})); sau = k.api_quyet_dinh(X()); dem.append(k.dem_viec(db))
db.execute("UPDATE camp_ke_hoach SET sua_luc='2020-01-01T00:00:00'")
tq = {n: da_.tong_quan(X(ky=n)) for n in ('nay', 'qua', 'ba', 'bay')}
def khop(n):
    t = tq[n]; p = da_.pt.tinh(db, t['tu'], t['den'], da_.pt._loc({}), 'camp')
    return [t['dt_tong'], t['tong']['chi'], t['tong']['hoa_hong'], t['lang_phi']['chi']] == [p['dt_tong'], p['tong']['chi'], p['tong']['hoa_hong'], p['lang_phi']['chi']]
a(0, '1-tot', 'BD1', 70000); cd = da_.tong_quan(X(ky='nay')); db.execute('DELETE FROM ads_ngay WHERE ngay=?', (ng(0),))
tq = [[cd['co'], cd['co_don'], cd['tong']['chi']], tq['nay']['co'], [tq[n]['co'] and khop(n) for n in ('qua', 'ba', 'bay')], [tq['ba']['tu'], tq['ba']['den']] == [ng(-3), ng(-1)], tq['qua']['tong']['chi'], tq['qua']['lang_phi']['camp']]
du = {n: [t[c] for c in ('tu', 'den')] for n, t in ((n, da_.dao(X(ky=n))) for n in ('nay', 'qua', '3'))}
print(json.dumps(dict(dem=dem, dem_dung=[[[x['nhom'] for x in v['chay'] if not x['da_lam']], sum(x['da_lam'] for x in v['chay'])] for v in (r, sau)], cho_duyet=sum(not x['du_phong'] and x['tt'] == 'de_xuat' for x in sau['ds']), ke_camp=ke_camp, b=b, tq=tq, du=du, dung=dict(nay=[ng(0)] * 2, qua=[ng(-1)] * 2, **{'3': [ng(-3), ng(-1)]}), moc=r['moc'], trong=trong, chay={x['camp']: x for x in r['chay']}, thu=[x['nhom'] for x in r['chay']], cu={x['camp']: [x['hanh_dong'], x['pt']] for x in cu['ds']}, dao={x['ten']: x['khuyen'] for x in dao['camp']},
  tien=[r['tran_ngan_sach'], r['dang_chi'], r['tong_ngan_sach'], r['con_lai']], tre=r['tre'], lap_cu=[r['lap_cu'], sau['lap_cu'], k.api_quyet_dinh(X())['lap_cu']], sau=[len(sau['ds']), sum(x['ngan_sach'] for x in sau['ds'] if not x['du_phong']), sau['tong_ngan_sach'], sau['con_lai'], sau['tran_ngan_sach'], sau['dang_chi']],
  lam=[x['camp'] for x in sau['chay'] if x['da_lam']], quyen=core.ROUTES[('GET', '/api/camp/quyet_dinh')][1]), ensure_ascii=False))
from crm import noi_bo; i = [500]
qc = lambda: {k_: v for k_, v in noi_bo.so_quang_cao(db, {}, {}).items() if k_ in ('den', 'cu', 'du', 'du_truoc', 'nay', 'viec')}
for t_ in ('ads_ngay', 'ds_dong', 'camp_ke_hoach'):
    db.execute('DELETE FROM ' + t_)
for n in range(-14, 0):
    a(n, 'deu', 'BD1', 1000000, 2000000)
db.commit(); pqc = [qc()]
nap_ = db.execute('SELECT luc FROM nap_ads').fetchone()[0]
db.execute('UPDATE nap_ads SET luc=?', (ng(-1) + 'T01:00:00',)); db.commit(); do_dang = qc()['den']; db.execute('UPDATE nap_ads SET luc=?', (nap_,)); db.commit()
db.execute('DELETE FROM ads_ngay WHERE ngay>?', (ng(-4),)); db.commit(); pqc.append(qc())      # đơn vẫn về, tiền chi dừng ba ngày
db.execute('DELETE FROM ads_ngay WHERE ngay>?', (ng(-6),)); db.commit(); pqc.append(qc())
db.execute('DELETE FROM ads_ngay WHERE ngay=?', (ng(-8),)); db.commit(); pqc.append(qc())
luat2 = [k.lenh(dict(chi_tu_dau=180000, don_tu_dau=1, hoan=h, mau_nho=False, lo_2_ngay=True, bien=.5, hang='Thử thêm', roas3=1, hoa_von=3))['hanh_dong'] for h in (0, 20)]
print(json.dumps(dict(do_dang=[do_dang, ng(-2)], pqc=pqc, luat2=luat2, ng4=[ng(-1), ng(-4), ng(-6)])))
"""

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
    kq = chay_ma(os.path.join(tam, 'dao.db'), MA)
    if kq.returncode:
        ok('chạy được', False, kq.stderr[-1800:])
    else:
        k = json.loads(kq.stdout.strip().split('\n')[-1])
        r, c = k['r'], {(x['ten'], x['tk']): x for x in k['r']['camp']}
        ok('chưa nạp số thì báo chưa có', k['trong']['co_du_lieu'] is False, k['trong'])
        ok('mặc định là 7 ngày gần nhất đủ số', k['macdinh'] == k['ky'], k['macdinh'])
        ok('Kỳ này dừng ở ngày cuối đủ số, Kỳ trước lấy trọn 15 tới 14', k['kyms'] == k['kyms_dung'], (k['kyms'], k['kyms_dung']))
        ok('30 ngày, Tháng này cũng dừng ở ngày cuối đủ số', k['ba'] == k['ba_dung'] and k['thang'] == k['thang_dung'], (k['ba'], k['thang']))
        ok('đủ mọi ngày trong khoảng, cột nào cũng dài bằng nhau', len(r['ngay']) == 7 and all(len(x[t]) == 7 for x in r['camp'] for t in ('chi', 'dt', 'don')), r['ngay'])
        ok('tổng đúng tính tay', (r['tong']['chi'], r['tong']['dt'], r['tong']['don']) == (150000 * 7 + 70000 + 90000, 2000000, 5), r['tong'])
        ok('tổng bằng Phân tích Ads', r['tong'] == k['tong'], (r['tong'], k['tong']))
        ok('từng camp bằng Phân tích Ads', sorted([x['ten'], x['tk'], sum(x['chi']), sum(x['dt']), sum(x['don'])] for x in r['camp']) == sorted(k['dong']), k['dong'])
        ok('từng ngày bằng phép tính riêng trên bảng gốc', [[n, sum(x['chi'][i] for x in r['camp']), sum(x['dt'][i] for x in r['camp'])] for i, n in enumerate(r['ngay'])] == k['sql'], k['sql'])
        ok('trùng tên khác tài khoản thì tách riêng', c[('A-ABO', 'TK 1')]['dt'] == [0, 0, 0, 200000, 0, 0, 800000] and sum(c[('A-ABO', 'TK 2')]['chi']) == 70000, list(c))
        ok('camp chỉ có chi, camp chỉ có đơn đều có mặt', sum(c[('chi khong don', 'TK 2')]['don']) == 0 and sum(c[('don khong chi', 'TK 2')]['chi']) == 0 and sum(c[('don khong chi', 'TK 2')]['dt']) == 600000, list(c))
        ok('chi nhiều đứng trước', [sum(x['chi']) for x in r['camp']] == sorted((sum(x['chi']) for x in r['camp']), reverse=True))
        ok('không lẫn Shopee, đơn chưa chốt; đơn không gắn camp tách riêng', ('sp', 'TK S') not in c and r['khac'] == dict(don=1, dt=700000) and r['sai_id'] == dict(don=1, dt=800000), (r['khac'], r['sai_id']))
        ok('có số tin nhắn từng camp, tên gọi Page và tài khoản', all('tin_nhan' in x for x in r['camp']) and set(r['ten_goi']) == {'page', 'tk'}, r['ten_goi'])
        ok('một ngày', k['hai'] == [1, 1, 150000], k['hai'])
        ok('khoảng không có số thì rỗng, không ra 0% giả', k['rong']['camp'] == [] and k['rong']['tong']['roas'] is None and len(k['rong']['ngay']) == 3, k['rong'])
        ok('quá 200 ngày, ngày ngược thì báo; đúng 200 ngày được', all(k['loi']) and '200' in k['loi'][0] and not k['du200'], (k['loi'], k['du200']))
        ok('ở mức hòa vốn thì hoa hồng bằng 0', abs(k['hv']) <= 2 and abs(r['hoa_von'] - 1.08 / (.82 * .42)) < 1e-4, (k['hv'], r['hoa_von']))
        ok('chỉ người có quyền quảng cáo', k['quyen'] == ['ms_ads'], k['quyen'])
    kq = chay_ma(os.path.join(tam, 'qd.db'), MA2)
    if kq.returncode:
        ok('phần quyết định chạy được', False, kq.stderr[-1800:])
    else:
        k, k2 = map(json.loads, kq.stdout.strip().split('\n')[-2:])
        k |= k2
        c = k['chay']
        nhom = {x: c[x]['nhom'] for x in c}
        b = k['b']
        ok('màn Đơn hàng tra tên camp theo mã quảng cáo, không đọc hết bảng đơn sheet', any('ds_qc' in d for d in k['ke_camp']) and not any('SCAN ds_dong' in d for d in k['ke_camp']), k['ke_camp'])
        ok('chuông: chưa có số thì không tin', b['trong']['tin'] == [] and b['trong']['su_kien'] == [], b['trong'])
        ok('chuông: camp nên tắt đúng nhóm Cắt của màn Quyết định, chỉ người có quyền', b['tat'] == {'camp_tat': [[1], b['tat']['camp_tat'][1], '2 camp nên tắt hôm nay', False]} and sorted(b['tat']['camp_tat'][1]) == ['3-lo|TK 1', '4-khong-don|TK 1'], b['tat'])
        ok('chuông: đơn thật còn lãi thì không xúi tắt', b['giu']['camp_tat'][1] == ['4-khong-don|TK 1'] and b['giu']['camp_giu'][1] == ['3-lo|TK 1'], b['giu'])
        ok('chuông: đánh dấu đã làm thì bớt', b['lam']['camp_tat'][1] == ['3-lo|TK 1'], b['lam'])
        ok('chuông: nhân bản báo người bấm, gộp theo kết quả, không báo lại', sorted(i[:2] for i in b['nb']) == [[[1], 1], [[1], 2]] and any('hỏng' in i[2] for i in b['nb']) and b['nb2'] == [[], []], (b['nb'], b['nb2']))
        ok('chuông: khóa Facebook hỏng báo cả Chủ', b['khoa'].get('khoa_fb', [0, 0, 0, 0])[3] is True, b['khoa'])
        ok('chưa nạp số thì không khuyên gì', k['trong']['co_du_lieu'] is False and k['trong']['chay'] == [], k['trong'])
        ok('mỗi camp đúng nhóm việc', nhom == {'1-tot': 'tang', '2-hoan': 'canh', '3-lo': 'cat', '4-khong-don': 'cat', '5-it': 'cho', '6-sap-cat': 'canh'}, {x: (c[x]['nhom'], c[x]['noi']) for x in c})
        ok('ROAS cao mà hoàn cao thì cảnh báo, không khuyên tăng', c['2-hoan']['roas3'] == 10 and 'hoàn 100' in c['2-hoan']['noi'] and c['2-hoan']['pt'] == 0, c['2-hoan'])
        ok('sắp chạm mức tắt thì nói rõ', '160.000đ' in c['6-sap-cat']['noi'] and '250.000đ' in c['6-sap-cat']['noi'], c['6-sap-cat']['noi'])
        ok('đang tốt nhưng ít số thì chờ, nói còn thiếu bao nhiêu', c['5-it']['trien_vong'] and '150.000đ' in c['5-it']['noi'], c['5-it']['noi'])
        ok('cùng lệnh với luật chung', {x: [c[x]['hanh_dong'], c[x]['pt']] for x in c} == k['cu'], k['cu'])
        ok('thẻ Tra cứu khuyên y như thẻ Quyết định', {x: v and v['nhom'] for x, v in k['dao'].items()} == {**nhom, '7-da-nghi': None}, k['dao'])
        ok('ngân sách mới tính từ ngân sách đang đặt, tắt thì về 0', c['1-tot']['da_dat'] and c['1-tot']['ngan_sach'] == 200000 and c['1-tot']['ngan_sach_moi'] == 200000 * (100 + c['1-tot']['pt']) // 100 and c['4-khong-don']['ngan_sach_moi'] == 0, (c['1-tot'], c['4-khong-don']))
        ok('việc mất tiền đứng trước', k['thu'] == sorted(k['thu'], key=['cat', 'tang', 'canh', 'giu', 'cho'].index), k['thu'])
        ok('số camp gửi Phòng Quảng cáo khớp màn Tăng, tắt, lên camp, bỏ camp đã làm', all([sorted(g), n] == [sorted(m for m, s in d['nhom'].items() for _ in range(s)), d['da_lam']] and d['chay'] == len(g) + n for d, (g, n) in zip(k['dem'], k['dem_dung'])) and k['dem'][1]['cho_duyet'] == k['cho_duyet'] > 0 and k['dem'][1]['da_lam'] == 1, (k['dem'], k['dem_dung'], k['cho_duyet']))
        q = k['pqc']
        ok('Phòng Quảng cáo: tiền chi dừng ba ngày thì kỳ lùi theo, ROAS không đẹp lên', [x['den'] for x in q] == [*k['ng4'], k['ng4'][2]] and [x['nay']['roas'] for x in q] == [2.0] * 3 + [q[3]['nay']['roas']] and [x['cu'] for x in q] == [False, True, True, True], q)
        ok('Phòng Quảng cáo: ngày mới lấy số dở thì chưa tính là đủ', k['do_dang'][0] == k['do_dang'][1], k['do_dang'])
        ok('Phòng Quảng cáo: kỳ thủng ngày thì nói rõ thiếu', [x['du'] for x in q] == [7, 7, 7, 6], [(x['du'], x['du_truoc']) for x in q])
        ok('luật ghi ở Phòng Quảng cáo đúng thứ tự: lỗ hai ngày thì tắt dù mới chi ít, hoàn cao thì chỉ giữ', k['luat2'] == ['tat', 'giu'], k['luat2'])
        ok('tiền còn lại = trần trừ đang chạy trừ camp mới', k['tien'][3] == k['tien'][0] - k['tien'][1] - k['tien'][2] and k['sau'][3] == k['sau'][4] - k['sau'][5] - k['sau'][2] and k['sau'][1] == k['sau'][2] and k['sau'][0] > 0 and k['sau'][3] >= 0, (k['tien'], k['sau']))
        ok('số đủ tới hôm qua thì không báo trễ; lập trước lần nạp số thì nhắc lập lại', k['tre'] == 0 and k['lap_cu'] == [False, False, True], (k['tre'], k['lap_cu']))
        th = c['1-tot']['theo']
        ok('bốn mốc theo dõi đúng tính tay', [[th[m][x] for x in ('chi', 'dt', 'don')] for m in ('nay', 'qua', 'ba', 'bay')] == [[0, 0, 0], [150000, 1500000, 1], [450000, 4500000, 3], [600000, 6000000, 4]], th)
        ok('mốc 3 ngày trùng số dùng để khuyên', all(x['theo']['ba']['chi'] == x['chi3'] and x['theo']['ba']['don'] == x['don3'] for x in c.values()))
        ok('hôm nay chưa nạp số thì nói chưa có, không ra 0', not k['moc']['nay']['co'] and k['moc']['qua']['co'], k['moc'])
        ok('dải số tổng quan bằng Phân tích Ads ở mọi mốc; hôm nay chưa nạp thì nói chưa có', k['tq'][1:] == [False, [True] * 3, True, 810000, 2], k['tq'])
        ok('có chi mà chưa nạp đơn thì báo chờ đơn, không gọi là lỗ', k['tq'][0] == [True, False, 70000], k['tq'][0])
        ok('Tra cứu: Hôm nay, Hôm qua, 3 ngày đúng ngày', k['du'] == k['dung'], (k['du'], k['dung']))
        ok('đánh dấu đã làm còn nguyên', k['lam'] == ['1-tot'], k['lam'])
        ok('chỉ người có quyền lên camp', k['quyen'] == ['ms_camp'], k['quyen'])
print(f'Đúng {so[0]}, sai {so[1]}')
sys.exit(bool(so[1]))
