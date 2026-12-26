"""Kiểm số của màn "Nên tăng, nên tắt" trên dữ liệu bịa, thư mục tạm. Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_dao_ads.py"""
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
ra = dict(trong=trong, r=r, macdinh=[da_.dao(X())[k] for k in ('tu', 'den')], ky=[ng(-7), ng(-1)], hai=[len(hai['ngay']), len(hai['camp']), hai['tong']['chi']],
  tong={k: goc['tong'][k] for k in r['tong']}, dong=[[x['ten'], x['tk'], x['chi'], x['dt'], x['don']] for x in goc['ds'] if x['chi'] or x['don']],
  sql=[list(x) for x in db.execute('''SELECT n.ngay, (SELECT TOTAL(chi) FROM ads_ngay t WHERE t.mess=1 AND t.ngay=n.ngay), (SELECT TOTAL(doanh_thu) FROM ds_dong t WHERE t.chot=1 AND t.mess=1 AND t.camp<>'' AND t.ngay=n.ngay)
     FROM (SELECT DISTINCT ngay FROM ads_ngay WHERE ngay BETWEEN ? AND ?) n ORDER BY 1''', (ng(-7), ng(-1)))],
  rong=da_.dao(X(tu=ng(-60), den=ng(-58))), loi=[loi(lambda: da_.dao(X(tu=ng(-200), den=ng(0)))), loi(lambda: da_.dao(X(tu=ng(0), den=ng(-1))))], du200=loi(lambda: da_.dao(X(tu=ng(-199), den=ng(0)))),
  ba=[da_.dao(X(ky='30'))[k] for k in ('tu', 'den')], ba_dung=[ng(-30), ng(-1)], thang=[da_.dao(X(ky='thang'))[k] for k in ('tu', 'den')],
  thang_dung=[ng(0)[:8] + '01', ng(-1) if ng(-1) >= ng(0)[:8] + '01' else ng(0)],
  hv=p.hoa_hong(1000000, round(1000000 * da_.HOA_VON)), quyen=core.ROUTES[('GET', '/api/ads/dao')][1])
print(json.dumps(ra, ensure_ascii=False))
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
print(f'Đúng {so[0]}, sai {so[1]}')
sys.exit(bool(so[1]))
