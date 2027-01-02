"""Kiểm màn Phân tích Ads trên dữ liệu bịa, thư mục tạm. Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_phan_tich.py"""
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiem_msmile import chay_ma, ok, so  # noqa: E402

MA = """import json
from crm import core, du_an
du_an.nap_api()
from da import api_phan_tich as p, api_nap_ads as na
db = core.db()
ng = lambda n: core.cong_ngay(core.hom_nay(), n)
NAY = ng(0)
DAU = ['Ngày','Tài khoản','Chiến dịch','Nhóm quảng cáo','Mã SP','Page','Trạng thái','Chi phí (đ)','Hiển thị','Click link','Tin nhắn mới','Đơn FB','Doanh thu FB (đ)']
def a(n, tk, camp, nhom, ma, page, tt, chi, ht=0, ck=0, tin=0, dfb=0, dtfb=0, ns=0): return [ng(n), tk, camp, nhom, ma, page, tt, str(chi), str(ht), str(ck), str(tin), str(dfb), str(dtfb)]
B, T = 'Đang chạy', 'Đã tắt'
# Tổng hôm nay dựng đúng bằng các con số trên ảnh chụp Sheet của người dùng
ads_ = [DAU, a(0,'TK 10','1-MSmile-BD577-CBO','n1','BD577','Page 2',B,84505,500,20,6,1,828667,300000), a(0,'TK 10','1-MSmile-BD577-CBO','n2','BD577','Page 2',B,20818,300,9,2,0,0,300000),
  a(0,'TK 2','2-MSmile-BD522-ABO','n1','BD522','Page 1',B,276561,1500,40,9,1,828667,100000), a(0,'TK 2','2-MSmile-BD522-ABO','n2','BD522','Page 1',B,108397,475,20,3,1,828666,150000),
  a(0,'TK 2','3-MSmile-BD533-CBO','n1','BD533','Page 2',T,138382,1000,20,5,0,0,200000), a(0,'TK Shopee','sp','n1','BD533','Shop',B,999999,1,1,1,1,1,1)]
for i in range(1, 9): ads_.append(a(-i,'TK 2','2-MSmile-BD522-ABO','n1','BD522','Page 1',B,100000))
na.ghi(db, 'ads', na.dich('ads', ads_))
# Đúng cách script của Sheet ghi tab Ngân sách Ads: dòng đầu mỗi camp là tổng, dòng nhóm của ABO chỉ là phần chia ra. Camp 4 mới bật, chưa tiêu
ns_ = [['Khóa (chiến dịch|nhóm)','Tài khoản','Chiến dịch','Nhóm quảng cáo','Ngân sách đặt ở','Ngân sách/ngày (đ)','Trạng thái','Cập nhật']]
def n_(tk, camp, nhom, kieu, tien): ns_.append([camp + '|' + nhom, tk, camp, nhom, kieu, str(tien), B, '26/12/2026 09:00'])
C1, C2 = 'Chiến dịch (CBO)', 'Nhóm QC (ABO)'
n_('TK 10','1-MSmile-BD577-CBO','',C1,300000); n_('TK 10','1-MSmile-BD577-CBO','n1',C1,''); n_('TK 10','1-MSmile-BD577-CBO','n2',C1,'')
n_('TK 2','2-MSmile-BD522-ABO','',C2,250000); n_('TK 2','2-MSmile-BD522-ABO','n1',C2,100000); n_('TK 2','2-MSmile-BD522-ABO','n2',C2,150000)
n_('TK 2','4-MSmile-BD577-Page 2-CBO','',C1,200000); n_('TK Shopee','sp','',C1,999)
ra_ns = [na.ghi(db, 'ns', na.dich('ns', ns_)) for _ in range(2)]
def d(i, n, sdt, ma, tien, camp='', tk='', page='', nhom='', qc='', chot=1, doi=0, sl=1, mess=1):
    db.execute('INSERT INTO ds_dong(dong_so,ngay,sdt,ma,doanh_thu,so_luong,camp,tk,page,nhom_qc,qc_id,chot,doi,mess) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)', (i, ng(n), sdt, ma, tien, sl, camp, tk, page, nhom, qc, chot, doi, mess))
d(1,0,'0900000001','BD577',1008000,'1-MSmile-BD577-CBO','TK 10','Page 2','n1','120000001',sl=2)
d(2,0,'0900000002','BD577',1008000,'1-MSmile-BD577-CBO','TK 10','Page 2','n1','120000001')
d(3,0,'0900000003','BD522',470000,'2-MSmile-BD522-ABO','TK 2','Page 1','n1','120000002')
d(4,0,'0900000004','BD522',1165000,'2-MSmile-BD522-ABO','TK 2','Page 1','n2','120000003',sl=2)
db.commit()
K = {k: '' for k in ('ma','tk','page','tt','tuoi','tim')}
t = lambda cap='camp', tu=NAY, **l: p.tinh(db, tu, NAY, K | l, cap)
def canh(chi=300000, don=0, dt=0, don_fb=0, dt_fb=0, bat=True, roas3=0, ngay=1):
    c = p.canh_tat(dict(chi=chi, don=don, dt=dt, don_fb=don_fb, dt_fb=dt_fb, bat=bat, roas=dt / chi if chi else None, ngan={p.NGAN[0]: dict(chi=500000, roas=roas3)}), dict(tot=6, toi_thieu=4, chi=150000), ngay, p.hoa_von(.82))
    return c and [c['loai'], c['giu']]
goc = t()
bang = [[round(p.ty_le_ads(c, d, .82) * 100, 2), p.hoa_hong(c, d, .82)] for d, c in ((20677000, 4810064), (12148000, 4624946), (17778000, 5752725), (15773000, 3036076), (427810000, 87685996))]
ra = dict(bang=bang, canh=[canh(don=2, dt=2000000), canh(don=2, dt=2000000, don_fb=1, dt_fb=1000000), canh(don=2, dt=2000000, don_fb=2, dt_fb=1500000), canh(don=1, dt=500000), canh(don=1, dt=1000000, don_fb=3, dt_fb=3000000), canh(don_fb=1, dt_fb=600000),
  canh(roas3=5), canh(roas3=3), canh(roas3=5, ngay=3), canh(chi=0, don=1, dt=500000, bat=False), canh(chi=0, don=1, dt=500000), canh()], goc=goc, ma=t('ma'), nhom=t('nhom'), loc={k: [r['tong']['chi'], r['tong']['don'], r['khac']] for k, r in dict(tat=t(tt='tat'), bat=t(tt='bat'), t1=t(tuoi='1'), t8=t(tuoi='8'), page2=t(page='Page 2'), tk2=t(tk='TK 2'), hai=t(tk='TK 2|TK 10'), ma2=t(ma='BD522')).items()},
          ns=dict(ma=t(ma='BD577')['ngan_sach'], tuan=t(tu=ng(-6))['ngan_sach']), trong=t(ma='BD999')['tong'], nap=[[m[k] for k in ('moi','doi','giu')] for m in ra_ns], nsp=t(page='Page 2')['ngan_sach'], kieu=json.dumps(goc) is not None)
d(5,0,'0900000005','BD600',500000)                                  # khách tự nhiên
d(6,0,'0900000006','BD600',300000,qc='120000999')                   # có ID nhưng không ra camp
d(7,0,'0900000007','BD600',200000,'camp la','TK 2','Page 1','x','120000888')  # camp không có trong bảng quảng cáo
d(8,0,'0900000008','BD600',50000,chot=0,doi=1)                      # thu thêm khi đổi
d(9,0,'0900000009','BD600',700000,chot=0)                           # chưa chốt
d(10,0,'0900000010','BD600',900000,'sp','TK Shopee','Shop','n1','120000777',mess=0)
d(11,-3,'0900000005','BD522',400000)                                # làm đơn 5 thành khách cũ
db.commit()
sau = t()
ra['sau'] = {k: sau[k] for k in ('dt_tong','don_tong','khac','sai_id','camp_la','doi','khach_cu')} | dict(dt=sau['tong']['dt'], don=sau['tong']['don'])
ra['sau_tk'] = {k: v for k, v in t(tk='TK 2').items() if k in ('dt_tong','khac','doi')}
class X:
    def __init__(s, q=None, body=None): s.db, s.q, s.body, s.user = db, q or {}, body or {}, {'id': None}
def loi(f):
    try: f(); return ''
    except core.Loi as e: return e.msg
ra['loi'] = [loi(lambda: p.phan_tich(X(dict(tt='x')))), loi(lambda: p.phan_tich(X(dict(cap='x')))), loi(lambda: p.phan_tich(X(dict(tuoi='x')))), loi(lambda: p.dat_nguong(X(body=dict(tot=3, toi_thieu=4, chi=1)))), loi(lambda: p.dat_nguong(X(body=dict(tot='abc', toi_thieu=4, chi=1)))), loi(lambda: p.dat_nguong(X(body=dict(tot='nan', toi_thieu=4, chi=1))))]
p.dat_nguong(X(body=dict(tot='5,5', toi_thieu='2', chi='100000')))
ra['nguong'] = [p.nguong(db), t()['tong']['danh_gia']]
# Theo dõi
gan = lambda loai, ten, bat=True: p.dat_sao(X(body=dict(loai=loai, ten=ten, bat=bat)))
dau = lambda cap, **l: [[r['ten'], r['sao'], r['chi']] for r in t(cap, **l)['ds']]
gan('camp','3-MSmile-BD533-CBO'); gan('camp','4-MSmile-BD577-Page 2-CBO'); gan('ma','BD999')
ra['sao'] = dict(camp=dau('camp'), nhom=dau('nhom')[0], ma=dau('ma')[0], loc=dau('camp', ma='BD522'), page2=dau('camp', page='Page 2')[0], tong=t()['tong']['chi'])
gan('camp','4-MSmile-BD577-Page 2-CBO', False); ra['bo_sao'] = p.sao(db)
ra['loi'].append(loi(lambda: gan('x','y')))
# Ô tìm và số lũy kế
tm = lambda chu, **l: [t(tim=chu, **l)['tong'][x] for x in ('chi', 'don')]
ra['tim'] = dict(ma=tm('bd522'), dau=tm('BD5'), page2=tm('page 2'), page=tm('Page 2 BD577'), tk=tm('tk 2'), tk1=tm('TK 1'), hoac=tm('BD577, BD522'), khong=tm('xyz'), rong=tm(' , '), nhom=tm('n2'), chon=tm('', ma='BD577|BD522'), ns=t(tim='bd577')['ngan_sach']['tong'])
p.ads.NGAY_CO_ID = ng(-5)
ra['luy'] = t()['luy']; ra['luy_loc'] = t(tim='bd533')['luy'][-1]; ra['luy_tat'] = t(tt='tat')['luy'][-1]
p.ads.NGAY_CO_ID = '2099-01-01'; ra['luy_thieu'] = t()['luy'][-1]
p.ads.NGAY_CO_ID = '2026-12-09'
# Tên Page, 4 số cuối ID tài khoản
h = na.hang
ra['ten_page'] = [h.ten_page(x) for x in ('Page 1 - Đồ Lụa', 'page 2: Lụa  Xinh', 'Page 3', 'Page 4 - ', 'Zalo', '', 'Page 5 (Lụa Mẹ)', 'Page 12 - 26.12')]
na.luu_ten_page(db, dict(ten_page=na._ten_page([dict(page='Page 1 - Đồ Lụa')] * 3 + [dict(page='Page 1 - Gõ nhầm'), dict(page='Page 2')])))
db.execute("UPDATE ads_ngay SET tk_id='act_9000001234' WHERE tk='TK 2'"); db.commit()
ra['goi'] = [t()['ten_goi'], t(tim='đồ lụa')['tong']['chi'], t(tim='1234')['tong']['chi']]
dat = lambda ten: p.dat_ten_page(X(body=dict(ten=ten)))['ten_goi']['page']
ra['tay'] = [dat({'Page 1': 'Tên Tay', 'Page 2': 'Hai'}), dat({'Page 1': '', 'Page 2': 'Hai'}), dat({'Page 1': 'Đồ Lụa', 'Page 2': ''}), json.loads(db.execute("SELECT value FROM settings WHERE key='ms_ten_page'").fetchone()[0])]
ra['loi'].append(loi(lambda: dat({'x': 'y'}))); ra['loi'].append(loi(lambda: p.phan_tich(X(dict(kq='x'))))); ra['loi'].append(loi(lambda: p.phan_tich(X(dict(chi='x'))))); ra['loi'].append(loi(lambda: p.phan_tich(X(dict(loai='x')))))
# Bộ lọc thêm
db.execute("UPDATE ads_ngay SET toi_uu='Tin nhắn mua hàng' WHERE tk='TK 2'")
db.execute("INSERT INTO ads_ngay(ngay,tk,camp,nhom_qc,ma,page,trang_thai,chi,tin_nhan) VALUES(?,'TK 2','9-MSmile-BD522-Hải-Mess-26.12.26-ABO-Page1','n1','BD522','Page 1','Đang chạy',160000,7)", (NAY,)); db.commit()
so_ = lambda **l: (lambda r: [r['tong']['chi'], r['tong']['don'], r['khac'], sorted(x['ten'][:1] for x in r['ds'])])(t(**l))
ra['them'] = dict(tat_ca=so_(), phi=so_(kq='phi'), tin=so_(kq='tin'), tot=so_(kq='tot'), dat=so_(kq='dat'), nen_tat=so_(tt='bat', kq='phi', chi='150'), duoi=so_(chi='d150'), abo=so_(loai='ABO'), cbo=so_(loai='CBO'), hai=so_(nguoi='Hải'), uu=so_(uu='Tin nhắn mua hàng'), moi=so_(tuoi='1-3'), ma=so_(kq='phi', ma='BD533'), chon=[t()['chon'][x] for x in ('nguoi', 'uu')])
db.execute("DELETE FROM ads_ngay WHERE camp LIKE '9-%'"); db.commit()
# 3, 5, 7 ngày: dựng đúng dòng 120 trên ảnh Sheet, ROAS 3 ngày 3,95, 7 ngày 4,03 (+2%)
p.ads.NGAY_CO_ID = ng(-13)
for i, (n, chi, tien) in enumerate(((0, 600000, 2915000), (-2, 391944, 1000000), (-4, 100000, 0), (-6, 100000, 889000), (-8, 200000, 500000), (-20, 9, 9))):
    db.execute("INSERT INTO ads_ngay(ngay,tk,camp,nhom_qc,ma,page,trang_thai,chi) VALUES(?,'TK 3','120-X','n','BD358','Page 3','Đang chạy',?)", (ng(n), chi))
    if tien: d(50 + i, n, f'09111{i}', 'BD358', tien, '120-X', 'TK 3', 'Page 3', 'n', f'33000{i}00')
db.commit()
lay = lambda **l: next(r['ngan'] for r in t(ma='BD358', **l)['ds'])
ra['ngan'] = [lay(), lay(cap='nhom'), lay(cap='ma'), lay(tu=ng(-6)), lay(kq='tot') if t(ma='BD358', kq='tot')['ds'] else None, 'ngan' in t(cap='ngay')['ds'][0]]
p.ads.NGAY_CO_ID = ng(-5); ra['ngan_cu'] = lay()
db.execute("DELETE FROM ads_ngay WHERE camp='120-X'"); db.execute("DELETE FROM ds_dong WHERE camp='120-X'"); db.commit(); p.ads.NGAY_CO_ID = '2026-12-09'
# Tab ngân sách chỉ còn dòng tiêu đề
na.ghi(db, 'ns', na.dich('ns', ns_[:1])); ra['khong_ns'] = t()['ngan_sach']
print(json.dumps(ra, ensure_ascii=False))
"""

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
    r = chay_ma(os.path.join(tam, 'pt.db'), MA)
    if r.returncode:
        ok('chạy được', False, r.stderr[-1800:])
    else:
        k = json.loads(r.stdout.strip().split('\n')[-1])
        g = k['goc']
        t = g['tong']
        gan = lambda a, b, s=1: a is not None and abs(a - b) <= s  # noqa: E731
        ok('khớp Sheet: chi, doanh thu, đơn, món', (t['chi'], t['dt'], t['don'], t['mon'], t['tin_nhan'], t['click'], t['hien_thi']) == (628663, 3651000, 4, 6, 25, 109, 3775), t)
        ok('khớp Sheet: ROAS 5,81 và 3,95', gan(t['roas'], 5.81, .005) and gan(t['roas_fb'], 3.95, .005), t)
        ok('khớp Sheet: chi mỗi đơn, mỗi tin, CPM', gan(t['chi_don'], 157166) and gan(t['chi_don_fb'], 209554) and gan(t['chi_tin'], 25147) and gan(t['cpm'], 166533), t)
        ok('khớp Sheet: tỷ lệ ads 22,68%, hoa hồng 572.721', gan(t['ty_le'], .2268, .00005) and gan(t['hoa_hong'], 572721, 2), (t['ty_le'], t['hoa_hong']))
        ok('khớp Sheet: tỷ lệ chốt 16%, trung bình đơn', t['chot'] == .16 and t['tb_don'] == 912750 and gan(t['tb_don_fb'], 828667), t)
        m = {x['ten']: x for x in k['ma']['ds']}
        tk = next(x for x in g['top'] if x['cap'] == 'tk')
        ok('mã chưa đủ chi thì không xếp', m['BD577']['danh_gia'] == 'it' and m['BD522']['danh_gia'] == 'dat', m)
        ok('dòng cộng lại bằng tổng', all(sum(x[c] for x in v['ds']) == t[c] for v in (g, k['ma'], k['nhom']) for c in ('chi', 'dt', 'don')))
        ok('hoa hồng: chi mà không đơn thì âm', m['BD533']['hoa_hong'] < 0 and m['BD533']['ty_le'] is None and m['BD533']['roas'] == 0, m['BD533'])
        ok('top, yếu bỏ dòng chi ít', tk['dong']['ten'] == 'TK 2' and next(x for x in g['yeu'] if x['cap'] == 'tk')['dong'] is None, (g['top'], g['yeu']))
        ok('lãng phí', g['lang_phi']['chi'] == 138382 and g['lang_phi']['camp'] == 1, g['lang_phi'])
        ok('cảnh báo tắt nhầm: Facebook báo 0, báo thiếu, lệch ít thì thôi, lỗ thì không bảo giữ, báo dư, POS chưa thấy đơn', k['canh'][:6] == [['khong', True], ['thieu', True], None, ['khong', False], ['du', False], ['pos', False]], k['canh'])
        ok('cảnh báo tắt nhầm: một ngày chưa đơn mà 3 ngày tốt thì giữ; camp tắt từ trước không gọi là tắt nhầm', k['canh'][6:] == [['nghi', True], None, None, ['khong', False], ['khong', True], None], k['canh'])
        ok('danh sách cảnh báo: đúng camp, lệch đúng tiền', g['so_fb'] and [(x['ten'], x['canh']['loai'], x['canh']['giu'], x['canh']['lech'], x['canh']['lech_don']) for x in g['canh']] == [('1-MSmile-BD577-CBO', 'thieu', True, 2016000 - 828667, 1)], g['canh'])
        ok('không lẫn Shopee', 'TK Shopee' not in g['chon']['tk'] and 'Shop' not in g['chon']['page'], g['chon'])
        c, dt = g['chon'], g['dt_chon']
        ok('lựa chọn xếp theo doanh số, Chưa rõ cuối cùng', all(c[x] == sorted(c[x], key=lambda v: (v == 'Chưa rõ', -dt[x].get(v, 0), v)) for x in ('ma', 'tk', 'page')) and dt['ma'][c['ma'][0]] == max(v for t, v in dt['ma'].items() if t != 'Chưa rõ') > 0, (c, dt))
        ok('doanh số cạnh lựa chọn cộng lại bằng mọi đơn chốt', sum(dt['ma'].values()) == sum(dt['page'].values()) == sum(dt['tk'].values()) == g['tong']['dt'] + g['khac']['dt'] + g['sai_id']['dt'], dt)
        ok('doanh số cạnh mã khớp bảng theo mã', all(dt['ma'].get(t, 0) >= x['dt'] for t, x in m.items()), dt['ma'])
        n = g['ngan_sach']
        ok('ngân sách: không cộng đôi dòng nhóm của ABO, tính cả camp chưa tiêu, bỏ camp tắt và Shopee', (n['tong'], n['camp'], n['tieu'], n['con']) == (750000, 3, 490281, 259719), n)
        ok('ngân sách theo bộ lọc, không đổi theo khoảng ngày', k['ns']['ma']['tong'] == 500000 and k['nsp']['tong'] == 500000 and k['ns']['tuan'] == n, (k['ns'], k['nsp']))
        ok('nạp ngân sách hai lần không nhân đôi', k['nap'] == [[8, 0, 0], [0, 0, 8]], k['nap'])
        ng_ = {x['ten'] + x['camp'][0]: x['ngan_sach'] for x in k['nhom']['ds']}
        ok('ngân sách từng nhóm', (ng_['n12'], ng_['n22'], ng_['n11']) == (100000, 150000, None), ng_)
        lc = k['loc']
        ok('lọc trạng thái', lc['tat'][0] == 138382 and lc['bat'][0] == 628663 - 138382 and lc['bat'][2] is None, lc)
        ok('lọc số ngày chạy', lc['t1'][0] == 105323 + 138382 and lc['t8'][0] == 384958, lc)
        ok('lọc Page, tài khoản, mã', lc['page2'][:2] == [243705, 2] and lc['tk2'][:2] == [523340, 2] and lc['ma2'][:2] == [384958, 2], lc)
        ok('chọn nhiều tài khoản cùng lúc', lc['hai'][:2] == [628663, 4], lc['hai'])
        s_ = k['sao']
        ok('theo dõi: nằm trên cùng, chưa tiêu vẫn hiện, không đổi tổng', [x[:2] for x in s_['camp'][:3]] == [['3-MSmile-BD533-CBO', True], ['4-MSmile-BD577-Page 2-CBO', True], ['2-MSmile-BD522-ABO', False]]
           and s_['ma'] == ['BD999', True, 0] and s_['nhom'][1] and s_['tong'] == 628663, s_)
        ok('theo dõi vẫn theo bộ lọc', [x[0] for x in s_['loc']] == ['2-MSmile-BD522-ABO'] and s_['page2'][1] is True, s_)
        ok('bỏ theo dõi', k['bo_sao'] == dict(camp=['3-MSmile-BD533-CBO'], ma=['BD999'], page=[], tk=[]), k['bo_sao'])
        ok('lọc ra rỗng thì là gạch, không phải 0%', k['trong']['chi'] == 0 and k['trong']['roas'] is None and k['trong']['hoa_hong'] is None, k['trong'])
        s = k['sau']
        ok('khách tự nhiên, sai ID, camp lạ, đổi hàng tách riêng', s['khac'] == dict(don=1, dt=500000) and s['sai_id'] == dict(don=1, dt=300000) and s['camp_la'] == 1 and s['doi'] == 50000, s)
        ok('tổng doanh thu gồm đủ các phần, không cộng đôi', s['dt'] == 3851000 and s['dt_tong'] == 3851000 + 500000 + 300000 + 50000 and s['don'] == 5 and s['don_tong'] == 7, s)
        ok('khách cũ đặt lại', s['khach_cu'] == 1, s)
        ok('lọc tài khoản thì không gồm đơn không rõ camp', k['sau_tk']['khac'] is None and k['sau_tk']['doi'] == 0 and k['sau_tk']['dt_tong'] == 1635000 + 200000, k['sau_tk'])
        ok('chọn sai thì báo', all(k['loi']), k['loi'])
        ok('ngưỡng lưu được và áp ngay', k['nguong'] == [dict(tot=5.5, toi_thieu=2, chi=100000), 'tot'], k['nguong'])
        tm = k['tim']
        ok('ô tìm: theo mã, gõ dở, không ra', tm['ma'][0] == 384958 and tm['dau'][0] == 628663 and tm['khong'] == [0, 0] and tm['rong'][0] == 628663, tm)
        ok('ô tìm: số phải trùng hẳn, TK 1 không ra TK 10', tm['tk'][0] == 523340 and tm['tk1'] == [0, 0] and tm['page2'][0] == 243705, tm)
        ok('ô tìm: đủ các chữ, dấu phẩy là hoặc, tìm cả nhóm', tm['page'][0] == 105323 and tm['hoac'][0] == 490281 and tm['nhom'][0] == 20818 + 108397, tm)
        ok('chọn nhiều mã; ngân sách theo ô tìm', tm['chon'][0] == 490281 and tm['ns'] == 500000, tm)
        lk = {m['ma']: m for m in k['luy']}
        l = min(k['luy'], key=lambda m: m['tu'])  # kỳ dài nhất. Ngày đầu tháng thì mục cuối là tháng mới, chỉ có một ngày
        ok('lũy kế: chỉ từ ngày đơn đủ ID, không thiếu ngày', len(l['ngay']) == 6 and l['chi'] == 628663 + 5 * 100000 and l['dt'] == 3851000, l)
        ok('lũy kế lãng phí: cộng từng ngày không ra đơn', l['phi'] == 138382 + 5 * 100000 and l['phi_chac'] == 138382 and l['camp_chac'] == 1 and l['camp'] == 3 and [(x['ten'], x['chi'], x['bat']) for x in l['ds_chac']] == [('3-MSmile-BD533-CBO', 138382, False)], l)
        ok('tỷ lệ ads, hoa hồng đúng từng đồng với bảng Báo cáo hằng ngày của chủ dự án, tỷ lệ hoàn 18%', k['bang'] == [[30.64, 1907218], [50.14, -803139], [42.62, -89307], [25.35, 2131940], [27.0, 52115731]], k['bang'])
        ok('lũy kế: tỷ lệ ads, hoa hồng tính trên tổng doanh số cộng dồn, cả đơn Shopee', gan(l['ty_le'], l['chi'] / (l['ds'] / 1.08 * .82), .0001) and gan(l['hoa_hong'], l['ds'] / 1.01 * .82 * (.42 - l['chi'] / (l['ds'] / 1.08 * .82)), 2) and l['ds'] == l['dt_tong'] + 900000, l)
        ok('lũy kế: ngày cuối bằng tổng, doanh thu gồm đơn tự nhiên', l['ngay'][-1]['luy']['phi'] == l['phi'] and l['dt_tong'] == 3851000 + 400000 + 500000 + 300000 + 50000, l)
        ok('lũy kế theo bộ lọc', k['luy_loc']['chi'] == k['luy_loc']['phi'] == 138382 and k['luy_tat']['chi'] == 138382 and k['luy_loc']['ty_le'] is None, (k['luy_loc'], k['luy_tat']))
        ok('khoảng cũ thiếu ID thì báo', k['luy_thieu']['thieu_id'] and not l['thieu_id'], k['luy_thieu'])
        ok('Sheet thiếu ngân sách: báo chưa có, không ra 0', k['khong_ns']['tong'] is None and k['khong_ns']['camp'] == 2, k['khong_ns'])
        ok('tách tên Page', k['ten_page'] == [['Page 1', 'Đồ Lụa'], ['Page 2', 'Lụa Xinh'], None, None, None, None, ['Page 5', 'Lụa Mẹ'], None], k['ten_page'])
        ok('tên Page lấy tên gặp nhiều, ID còn 4 số cuối, tìm được theo cả hai', k['goi'][0] == dict(page={'Page 1': 'Đồ Lụa'}, tk={'TK 2': '1234'}) and k['goi'][1] == 384958 and k['goi'][2] == 523340, k['goi'])
        ok('tên gõ tay thắng, để trống thì về tên tự lấy, trùng thì không lưu', k['tay'] == [{'Page 1': 'Tên Tay', 'Page 2': 'Hai'}, {'Page 1': 'Đồ Lụa', 'Page 2': 'Hai'}, {'Page 1': 'Đồ Lụa'}, {}], k['tay'])
        th = k['them']
        ok('lọc kết quả: không ra đơn, có tin mà chưa có đơn', th['phi'][:2] == [138382 + 160000, 0] and th['phi'][3] == ['3', '9'] and th['tin'][3] == ['3', '9'] and th['phi'][2] is None, th)
        ok('lọc kết quả theo ngưỡng của đội', (th['tot'][3], th['dat'][3]) == (['1'], ['2']), th)
        ok('nên tắt: đang bật, chi đủ, chưa có đơn', th['nen_tat'][3] == ['9'] and th['duoi'][3] == ['1', '3'], th)
        ok('lọc loại camp, người chạy, mục tiêu, camp mới', th['abo'][3] == ['2', '9'] and th['cbo'][3] == ['1', '3', 'c'] and th['hai'][0] == 160000 and th['uu'][3] == ['2', '3'] and th['moi'][3] == ['1', '3', '9'], th)
        ok('lọc kết quả đi cùng lọc mã', th['ma'][3] == ['3'] and th['chon'] == [['Hải', 'Chưa rõ'], ['Tin nhắn mua hàng', 'Chưa rõ']], th)
        a, *khac = k['ngan']
        ok('3, 7 ngày khớp Sheet: ROAS 3,95 và 4,03, tăng 2%', round(a['3']['roas'], 2) == 3.95 and round(a['7']['roas'], 2) == 4.03 and round(a['7']['ss'], 2) == .02 and a['3']['ss'] is None, a)
        ok('chi, doanh số, đơn từng khoảng', [(a[n]['chi'], a[n]['dt'], a[n]['don']) for n in '357'] == [(991944, 3915000, 2), (1091944, 3915000, 2), (1191944, 4804000, 3)], a)
        ok('so với số ngày liền trước', round(a['3']['ss_chi'], 2) == 8.92 and a['3']['ss_dt'] is None and round(a['7']['ss_chi'], 2) == 4.96 and round(a['7']['ss_dt'], 2) == 8.61, a)
        ok('cấp nhóm, mã, đổi khoảng xem vẫn cùng số', khac[0] == a and khac[1] == a and khac[2] == a and khac[4] is False, khac)
        c = k['ngan_cu']
        ok('ngày đơn chưa đủ ID thì không so', c['7']['ss'] is None and c['5']['ss'] is not None and c['3']['ss_chi'] is not None and c['5']['ss_dt'] is None, c)
with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'phan-tich.js'), encoding='utf-8') as f:
    js = f.read()
cot = js[js.index('const cotCua ='):js.index('const anhMau =')]
nhom = list(dict.fromkeys(re.findall(r"nhom: '?(\w+)'?,", cot)))
ok('bảng Chi tiết: nhóm cột Tin nhắn đứng ngay trước nhóm Facebook báo, mỗi nhóm liền một khối', nhom == ['xem', 'tin', 'fb', 'n', 'hq'] and re.findall(r"nhom: '(tin|fb)'", cot) == ['tin'] * 3 + ['fb'] * 3, nhom)
print(f'Đúng {so[0]}, sai {so[1]}')
sys.exit(bool(so[1]))
