"""Kiểm báo cáo Ads từ POS, Facebook: Facebook giả trên máy này, dữ liệu bịa, thư mục tạm. Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_ads_that.py"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiem_msmile import chay_ma, ok, so  # noqa: E402

MA = r"""import contextlib, json, os, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from crm import core
NAY = core.hom_nay(); ng = lambda n: core.cong_ngay(NAY, n)
KH, DEM = threading.Lock(), [0, 0]
ANH = []
HOI, TT = [], dict(loi=None, chi_hai=False)
KHOA = 'EAA' + 'x' * 60
def dong(n, ad, chi, camp='88001', nhom='g1', tin=0, mua=0, tien=0):
    return dict(date_start=ng(n), ad_id=ad, ad_name='qc ' + ad, adset_id=nhom, adset_name='nhom ' + nhom, campaign_id=camp, campaign_name={'88001': '1-MSmile-BD577-An-Mess-CBO-Page2', 'c2': '2-MSmile-BD522-An-Mess-ABO-Page3'}[camp], spend=str(chi), impressions='1000',
      inline_link_clicks='10', actions=[dict(action_type='onsite_conversion.messaging_conversation_started_7d', value=str(tin)), dict(action_type='omni_purchase', value=str(mua)), dict(action_type='onsite_conversion.purchase', value=str(mua))], action_values=[dict(action_type='omni_purchase', value=str(tien))])
SO = {'111': [dong(-1, '100000001', 200000, tin=9, mua=1, tien=900000), dong(-1, '100000002', 50000, tin=2), dong(-2, '100000001', 100000)], '222': [dong(-1, '100000003', 300000, 'c2', 'g2', tin=6)]}
class Gia(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        u = urlsplit(s.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}; HOI.append((u.path, q, s.headers.get('Authorization')))
        ma, d = 200, {'data': []}
        tk = u.path.split('/')[1].replace('act_', '')
        if TT['loi'] and TT['loi'][2] in u.path and (len(TT['loi']) < 4 or TT['loi'][3](q)): ma, d = TT['loi'][0], {'error': TT['loi'][1]}
        elif u.path == '/me/adaccounts': d = {'data': [dict(id='act_111', name='TK3 MSmile', account_status=1, currency='VND'), dict(id='act_222', name='TK3 Tường Vi Msmile', account_status=1, currency='VND'), dict(id='act_333', name='TK An Cung', account_status=1, currency='VND'), dict(id='act_444', name='USD Msmile', account_status=1, currency='USD')]}
        elif u.path.endswith('/insights'):
            with KH: DEM[0] += 1; DEM[1] = max(DEM)
            time.sleep(TT.get('cho', 0))
            with KH: DEM[0] -= 1
            r = json.loads(q['time_range']); ds = [x for x in SO[tk] if r['since'] <= x['date_start'] <= r['until']]
            if TT['chi_hai'] and r['since'] != r['until']: ma, d = 400, {'error': dict(code=100, error_subcode=1487534, message='Please reduce the amount of data')}
            elif 'after' not in q and len(ds) > 1: d = {'data': ds[:1], 'paging': dict(cursors=dict(after='A2'), next='http://x/?access_token=lo')}
            else: d = {'data': ds[1:] if 'after' in q else ds, 'paging': dict(cursors=dict(after='A2'))}
        elif u.path.endswith('/campaigns'): d = {'data': [dict(id='88001', name='1-MSmile-BD577-An-Mess-CBO-Page2', daily_budget='400000')] if tk == '111' else [dict(id='c2', name='2-MSmile-BD522-An-Mess-ABO-Page3')]}
        elif u.path.endswith('/adsets'): d = {'data': [dict(id='g1', name='nhom g1', campaign_id='88001', optimization_goal='CONVERSATIONS')] if tk == '111' else [dict(id='g2', name='nhom g2', campaign_id='c2', daily_budget='150000', optimization_goal='CONVERSATIONS')]}
        elif u.path == '/88001/ads':
            if TT.get('hep') and 'object_story_spec' in q['fields']: ma, d = 400, {'error': dict(code=100, message='Tried accessing nonexisting field ' + KHOA)}
            else: d = {'data': [dict(id='100000001', name='qc 100000001', effective_status='ACTIVE', preview_shareable_link='https://fb.me/abc', adset=dict(id='g1', name='ten moi tren fb', effective_status='ACTIVE', daily_budget='150000'), creative=dict(body='Chu that', title='Tieu de', call_to_action_type='MESSAGE_PAGE', object_type='VIDEO', video_id='777777', effective_object_story_id='12_34')),
                dict(id='100000077', name='chua chay', effective_status='PAUSED', preview_shareable_link='https://xau.example/x', adset=dict(id='g7', name='nhom g7'), creative=dict(asset_feed_spec=dict(bodies=[dict(text='Ban 1'), dict(text='Ban 2')], call_to_action_types=['SHOP_NOW'], videos=[dict(video_id='888888')]))),
                dict(id='100000002', name='bai co san', effective_status='ACTIVE', adset=5, creative=dict(effective_object_story_id='12_35'))]}
        elif q.get('fields') == 'message': d = {i: dict(id=i, message='Chu cua bai') for i in q['ids'].split(',')}
        elif u.path == '/anh.jpg': b = b'\xff\xd8\xff' + b'j' * 200; ANH.append(s.headers.get('Authorization')); s.send_response(200); s.end_headers(); s.wfile.write(b); return
        elif 'ids' in q and 'creative' in q.get('fields', ''): d = {i: dict(id=i, creative=dict(thumbnail_url=TT.get('anh') or f'http://127.0.0.1:{sv.server_port}/anh.jpg')) for i in q['ids'].split(',')}
        elif 'ids' in q:
            ids = q['ids'].split(',')
            if '999999999' in ids: ma, d = 400, {'error': dict(code=100, message='Unsupported get request ' + KHOA)}
            else: d = {i: dict(name='qc cu', account_id='111', campaign=dict(id='c0', name='0-MSmile-BD398-An-Mess-CBO-Page2'), adset=dict(id='g0', name='nhom g0')) for i in ids}
        b = json.dumps(d).encode(); s.send_response(ma); [s.send_header(k, json.dumps(v)) for k, v in TT.get('dau', lambda u: {})(u.path).items()]; s.end_headers(); s.wfile.write(b)
sv = ThreadingHTTPServer(('127.0.0.1', 0), Gia); threading.Thread(target=sv.serve_forever, daemon=True).start()
os.environ['FACEBOOK_GOC'] = f'http://127.0.0.1:{sv.server_port}'
from crm import du_an
du_an.nap_api()
from da import api_phan_tich as p, ads_that as t
from crm.nguon import facebook as fb, pancake as pc, cau_hinh, ghi_cau_hinh, lay_khoa
db = core.db()
class X:
    def __init__(s, q=None, body=None, quyen=True): s.db, s.q, s.body, s.user, s.quyen = db, q or {}, body or {}, {'id': None, 'chu': True, 'mk': True}, quyen
    def co(s, *k): return s.quyen
def loi(f):
    try: f(); return ''
    except core.Loi as e: return e.msg
from da import ads_cay
GET = (p.phan_tich_that, p.don_that, t.xem_nguon, t.ds_tk)
def goi(f, *a, **k):  # như máy chủ thật: API ghi chạy khi đang giữ khóa ghi, API GET thì không
    with contextlib.nullcontext() if f in GET else core.LOCK:
        kq = f(X(*a, **k)); db.commit(); return kq
n = 0
def don(ngay, qc, tien, tt='Chờ giao', hang='BD577 Xanh L', loai='Bán', kh=None, page='Lụa Đẹp', ma='BD577'):
    global n; n += 1
    kh = kh or db.execute("INSERT INTO customers(name,phone,created,updated) VALUES('Khách thử',?,?,?)", (f'09000{n:05d}', ng(ngay), ng(ngay))).lastrowid
    o = db.execute("INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,status,created,hang,so_luong,loai,nguon,cu) VALUES(?,?,?,'A','0','x','COD',?,?,?,?,1,?,'pancake',1)", (kh, tien, tien, ng(3), tt, ng(ngay) + 'T09:00:00', hang, loai)).lastrowid
    if hang: db.execute("INSERT INTO don_dong(order_id,ma,mau_sac,size,so_luong,gia) VALUES(?,?,'','',1,?)", (o, ma, tien))
    db.execute("INSERT INTO don_pos(order_id,shop,ma,tt_goc,quang_cao,page) VALUES(?,'1',?,0,?,?)", (o, str(o), qc, page)); return kh
k1 = don(-1, '100000001', 900000); don(-1, '100000001', 600000); don(-1, '100000002', 500000, 'Giao thành công'); don(-1, '100000003', 400000, ma='BD522', page='Page khác')
don(-1, '100000001', 700000, 'Hủy đơn'); don(-1, '100000001', 700000, 'Hoàn hàng'); don(-1, '100000001', 0, hang=''); don(-1, '', 300000, kh=k1); don(-1, '100000009', 250000); don(-1, '999999999', 100000); don(-1, '100000001', 80000, loai='Đổi')
don(-40, '', 1000000, kh=k1)
db.commit()
ra = {}
K = {}
ra['trong'] = goi(p.phan_tich_that)
ra['ng0'] = goi(t.xem_nguon)['nguon']
ra['sai'] = [loi(lambda: goi(t.dat_khoa, body=dict(khoa='abc'))), loi(lambda: goi(t.dong_bo, body=dict(phan='fb'))), loi(lambda: goi(t.dong_bo, body=dict(phan='x')))]
TT['loi'] = (400, dict(code=190, message='expired ' + KHOA), '/me'); ra['het'] = loi(lambda: goi(t.dat_khoa, body=dict(khoa=KHOA))); ra['het_luu'] = lay_khoa('facebook'); TT['loi'] = None
ra['tk'] = goi(t.dat_khoa, body=dict(khoa=KHOA))['tk']
ra['tk_get'] = [len(goi(t.ds_tk)['tk']), core.LOCK.acquire(blocking=False)]; core.LOCK.release()
t.chay_nen = lambda *a: True  # tự gọi lượt lấy ở dưới cho chắc thứ tự
ra['usd'] = loi(lambda: goi(t.chon_tk, body=dict(tk=['444', '555'])))
goi(t.chon_tk, body=dict(tk=['111', '222']))
from crm import khoa_ket_noi as kk
def tu_tt(**b):  # đổi khóa từ Trung tâm
    with core.LOCK:
        kq = kk.dat(db, dict(ma='facebook', **b), {}); db.commit(); return kq
cu_ads = cau_hinh(db, 'ads_that')
ghi_cau_hinh(db, 'ads_that', {**cu_ads, 'tk': cu_ads['tk'] + [dict(id='999', ten='TK cũ')]}); db.commit()
ra['tt'] = [loi(lambda: tu_tt(viec='thu')), loi(lambda: tu_tt(viec='luu', khoa=KHOA))]
ghi_cau_hinh(db, 'ads_that', cu_ads); db.commit()
ra['tt'] += [tu_tt(viec='thu')['chu'], tu_tt(viec='luu', khoa=KHOA)['chu'], loi(lambda: tu_tt(viec='luu', khoa='abc')), lay_khoa('facebook') == KHOA]
ra['lay'] = t.lay_so()
ch = cau_hinh(db, 'ads_that'); ra['ch'] = [ch['nguon'], ch['dau'] == ng(-29), ch['cuoi'] == NAY, ch['loi']]
from da import anh_qc
ra['anh'] = [sorted(anh_qc.cua_ma(db)), len(ANH), [x for x in ANH if x], db.execute("SELECT COUNT(*) FROM san_pham WHERE anh NOT IN('','[]')").fetchone()[0]]
anh_qc.lay(fb.Goi(KHOA)); ra['anh_nho'] = len(ANH)  # có ảnh rồi thì không tải lại
db.execute('DELETE FROM fb_anh'); db.commit(); TT['anh'] = 'https://xau.example/a.jpg'; anh_qc.lay(fb.Goi(KHOA)); ra['anh_la'] = [anh_qc.cua_ma(db), len(ANH), db.execute('SELECT COUNT(*) FROM fb_anh').fetchone()[0]]; TT['anh'] = None
db.execute('DELETE FROM fb_anh'); db.commit(); TT['loi'] = (400, dict(code=17, message='x'), '', lambda q: 'creative' in q.get('fields', '')); ra['anh_loi'] = [t.lay_so(), cau_hinh(db, 'ads_that')['loi'], anh_qc.cua_ma(db)]; TT['loi'] = None
ra['dau_thu'] = all(h[2] == 'Bearer ' + KHOA for h in HOI if h[0] != '/anh.jpg') and not any(KHOA in json.dumps(h[1]) for h in HOI)
xem = lambda cap='camp', tu=ng(-1), den=ng(-1), **l: p.tinh(db, tu, den, l, cap, p.THAT)
g = xem(); ra['goc'] = {k: g[k] for k in ('dt_tong', 'don_tong', 'khac', 'sai_id', 'camp_la', 'doi', 'khach_cu', 'dt_cu', 'nguoi_cu', 'ngan_sach')} | dict(tong=g['tong'], ds=[[d['ten'], d['tk'], d['ma'], d['page'], d['chi'], d['don'], d['dt'], d['bat']] for d in g['ds']], goi=g['ten_goi'], luy=g['luy'][0]['tu'], thieu=g['lang_phi']['thieu_id'])
q1 = dict(tu=ng(-1), den=ng(-1)); ra['don'] = goi(p.don_that, q1)['ds']; ra['don_loc'] = [[x['loai'] for x in goi(p.don_that, q1 | l)['ds']] for l in (dict(tk='TK3 MSmile'), dict(ma='BD522'))]; ra['don_kin'] = goi(p.don_that, q1, quyen=False)
ra['nhom'] = [[d['ten'], d['chi'], d['don']] for d in xem('nhom')['ds']]; ra['page'] = [[d['ten'], d['don']] for d in xem('page')['ds']]; ra['loc'] = [xem(tk='TK3 MSmile')['tong']['don'], xem(ma='BD522')['tong']['chi'], xem(uu='Tin nhắn')['tong']['chi']]
tr = lambda cap, **v: p.tinh(db, ng(-1), ng(-1), {}, cap, p.THAT, ben_trong=v)['ds']; tg = lambda ds: [sum(x[k] for x in ds) for k in ('chi', 'don', 'dt')]
ra['trong_so'] = []
for c in g['ds']:
    v = dict(camp=c['ten'], tk=c['tk']); nh = tr('nhom', **v); ra['trong_so'].append([[c[k] for k in ('chi', 'don', 'dt')], tg(nh), tg(tr('qc', **v)), all(tg([x]) == tg(tr('qc', nhom=x['ten'], **v)) for x in nh)])
ra['tk_so'] = all(tg([x]) == tg(tr('camp', tk=x['ten'])) for x in xem('tk')['ds']); ra['page_so'] = all(tg([x]) == tg(tr('camp', page=x['ten'])) for x in xem('page')['ds'])
ra['qc'] = sorted([x['id'], x['ten'], x['chi'], x['don']] for x in xem('qc')['ds']); ra['trong_sai'] = [loi(lambda v=v: goi(p.phan_tich_that, dict(tu=ng(-1), den=ng(-1), cap='qc', trong=v))) for v in ('{', '[]', '{"xau":"a"}', '{"camp":1}')] + [loi(lambda: p.tinh(db, ng(-1), ng(-1), {}, 'qc'))]
C1 = '1-MSmile-BD577-An-Mess-CBO-Page2'; cay = lambda ten=C1, tk='TK3 MSmile': goi(ads_cay.cay, body=dict(ten=ten, tk=tk))
HOI.clear(); c = cay(); so = len(HOI); cay(); ra['cay'] = [c['loi'], [x['id'] for x in c['camp']], so, len(HOI)]; ra['cay_qc'] = [{k: x[k] for k in ('id', 'bat', 'chu', 'tieu_de', 'nut', 'video', 'bai', 'xem', 'nhom', 'so_ban')} for x in c['qc']]; ra['cay_la'] = cay('khong co')
ads_cay._nho.clear(); TT['hep'] = True; c = cay(); ra['cay_hep'] = [c['loi'], len(c['qc'])]; TT['hep'] = False
ads_cay._nho.clear(); TT['loi'] = (400, dict(code=17, message=KHOA), '/88001/ads'); c = cay(); ra['cay_loi'] = [c['loi'], c['qc'], KHOA in json.dumps(c)]; TT['loi'] = None; ads_cay._nho.clear()
m = goi(t.mau, body=dict(ids=['100000001', '100000002', '123456789'])); a0 = len(ANH); m2 = goi(t.mau, body=dict(ids=['100000001'])); ra['mau'] = [sorted(m['anh']), len(ANH) == a0, bool(m2['anh'])]
TT['loi'] = (400, dict(code=17, message='limit'), ''); t._bat_nho.clear(); ra['mau_loi'] = sorted(goi(t.mau, body=dict(ids=['100000001', '100000003']))['anh']); TT['loi'] = None; ra['mau_sai'] = [bool(loi(lambda v=v: goi(t.mau, body=dict(ids=v)))) for v in ([], ['a'], 'x', ['1' * 9] * 61)]
db.execute('DELETE FROM fb_mau'); db.commit(); ANH.clear()
ra['api'] = {k: goi(p.phan_tich_that, dict(tu=ng(-2), den=NAY))[k] for k in ('co_du_lieu', 'that', 'ngay_du')}
s = goi(t.xem_nguon); ra['nguon'] = [s['nguon'], s['fb']['khoa'], s['fb']['tk'], s['pos']['don'], s['pos']['co_id'], s['pos']['khop']]; ra['giau'] = KHOA not in json.dumps(s) and goi(t.xem_nguon, quyen=False)['fb']['khoa'] == ''
ra['sheet'] = [db.execute(f'SELECT COUNT(*) FROM {b}').fetchone()[0] for b in ('ads_ngay', 'ds_dong', 'ngan_sach_ads')]
dem = lambda: [tuple(r) for r in db.execute('SELECT ngay,qc_id,chi FROM fb_qc_ngay ORDER BY 1,2')]
truoc = dem(); t.lay_so(ng(-1), ng(-1)); ra['lai'] = dem() == truoc and len(truoc) == 4
SO['111'][0]['spend'] = '210000'; SO['111'].pop(1); t.lay_so(ng(-1), ng(-1)); ra['sua'] = [x[1:] for x in dem()]  # Facebook sửa số, mẩu bị bỏ thì mất dòng
TT['chi_hai'] = True; ra['chia'] = [t.lay_so(ng(-4), NAY), len(dem())]; TT['chi_hai'] = False
TT['loi'] = (400, dict(code=17, message='limit'), 'act_222'); ra['mot_hong'] = t.lay_so(); TT['loi'] = None
TT['loi'] = (400, dict(code=190, message=KHOA), 'act_'); ra['khoa_hong'] = t.lay_so(); c = cau_hinh(db, 'ads_that'); ra['dung'] = [bool(c['dung']), t.den_luot(c, 'fb'), KHOA in json.dumps(c), len(dem())]; ra['tu_sua'] = [t.tu_sua(db, '2020-01-01T00:00:00')[0]]; TT['loi'] = None
ghi_ch = lambda **k: (core.LOCK.acquire(), ghi_cau_hinh(db, 'ads_that', {**cau_hinh(db, 'ads_that'), **k}), db.commit(), core.LOCK.release())
ghi_ch(dung=''); SC = dict(code=2, message='Service temporarily unavailable ' + KHOA)
TT['loi'] = (500, SC, 'act_222/insights', lambda q: json.loads(q['time_range'])['since'] != json.loads(q['time_range'])['until']); a = dem(); ra['nang'] = [t.lay_so(), dem() == a, goi(t.xem_nguon)['fb']['hong']]
TT['loi'] = (500, SC, 'act_222'); l = [t.lay_so(), t.lay_so()]; s = goi(t.xem_nguon)['fb']; ra['su_co'] = [l[1], [[h[k] for k in ('tk', 'loai', 'ma', 'lan')] for h in s['hong']], bool(s['hong'] and s['hong'][0]['luc']), bool(s['thu_lai']), dem() == a, KHOA in json.dumps(cau_hinh(db, 'ads_that'))]
LUOT = [0]
TT['loi'] = (500, SC, 'act_222/campaigns', lambda q: (LUOT.__setitem__(0, LUOT[0] + 1), LUOT[0] <= 3)[1]); ra['thu_lai'] = [t.lay_so(), goi(t.xem_nguon)['fb']['hong'], LUOT[0]]; TT['loi'] = None
BUC = lambda pct, cho=0: {'X-Business-Use-Case-Usage': {'77': [dict(type='ads_insights', call_count=pct, total_time=3, total_cputime=2, estimated_time_to_regain_access=cho)]}}
bam = lambda: (HOI.clear(), goi(t.dong_bo, body=dict(phan='fb')))[1]; han = lambda: goi(t.xem_nguon)['fb']['han']
TT['dau'] = lambda u: {'X-App-Usage': dict(call_count=12, total_time=5, total_cputime=5)}; t.lay_so(); ra['han_on'] = [han()['tt'], han()['pct'], bam()['dang_lay'], [h[0] for h in HOI]]
TT['dau'] = lambda u: BUC(82) if 'act_111' in u else {}; t.lay_so(); s = bam(); ra['han_gan'] = [s['dang_lay'], s['han']['tt'], s['han']['pct'], s['han']['tk']]
TT['loi'] = (400, dict(code=80000, error_subcode=2446079, message='limit'), 'act_222'); TT['dau'] = lambda u: BUC(100, 30) if 'act_222' in u else BUC(9); t.lay_so(); s = goi(t.xem_nguon)['fb']; HOI.clear(); t.lay_so()
ra['han_mot'] = [[h['tk'] for h in s['hong']], s['hong'][0]['loai'], s['han']['tt'], s['han']['tk'], s['han']['het'] > core.bay_gio(), any('act_222' in h[0] for h in HOI), any('act_111' in h[0] for h in HOI), bam()['dang_lay']]
ghi_ch(han={}); TT['loi'] = (400, dict(code=4, message='limit'), '/me'); TT['dau'] = lambda u: {'X-App-Usage': dict(call_count=100, total_time=5, total_cputime=5)}; s = bam(); ra['han_chan'] = [s['dang_lay'], s['han']['tt'], s['han']['het'], [h[0] for h in HOI], han()['tt']]
TT['loi'] = None; ra['han_het'] = [bam()['dang_lay'], han()['tt']]
sau = (__import__('datetime').datetime.now() + __import__('datetime').timedelta(minutes=20)).isoformat(timespec='seconds'); ghi_ch(han=dict(luc=core.bay_gio(), chan=True, muc={'': dict(pct=100, luc=core.bay_gio(), het=sau)})); s = bam(); ra['han_hen'] = [s['dang_lay'], s['han']['het'] == sau, len(HOI), t.den_luot({**cau_hinh(db, 'ads_that'), 'kiem_luc': '2020-01-01T00:00:00'}, 'fb')]; ra['tu_sua'] += t.tu_sua(db, '2020-01-01T00:00:00')
from email.message import Message
rac = Message(); [rac.add_header(k, v) for k, v in (('X-App-Usage', '[1]'), ('X-Ad-Account-Usage', 'hỏng'), ('X-Business-Use-Case-Usage', '{"1":[{"type":"ads_insights","call_count":"x"}, 5], "2": 3}'), ('X-FB-Ads-Insights-Throttle', '{"app_id_util_pct":null,"acc_id_util_pct":"a"}'))]; ra['han_rac'] = fb.doc_muc(rac, '1')
TT['dau'] = lambda u: {}; ghi_ch(han={}); t.lay_so(); chay_cu, t.chay_nen = t.chay_nen, lambda *a: ra['tu_sua'].append('lay lai'); ra['tu_sua'] += [t.tu_sua(db, '2020-01-01T00:00:00')[0], t.tu_sua(db, '2099-01-01T00:00:00')[0]]; t.chay_nen = chay_cu
ra['moc'] = [t.den_luot({}, 'fb'), t.den_luot({}, ''), t.den_luot(dict(kiem_luc=core.bay_gio()), 'fb')]
c0 = cau_hinh(db, 'ads_that'); goc_keo = t.ghi_fb; GHI = []; t.ghi_fb = lambda db, i, *a: GHI.append((i, threading.get_ident()))
SO.update({f'9{i}': [] for i in range(10)}); tk10 = [dict(id=f'9{i}', ten=f'TK {i} MSmile') for i in range(10)]
with core.LOCK: ghi_cau_hinh(db, 'ads_that', {**c0, 'tk': tk10, 'dung': ''}); db.commit()
DEM[:] = [0, 0]; TT['cho'] = 2.4; td = time.time(); l = t.lay_so(ng(-1), ng(-1)); ra['song_song'] = [l, DEM[1], time.time() - td < 19.5, len(set(GHI)), len({x[1] for x in GHI})]
TT['cho'] = 0; HOI.clear(); TT['loi'] = (400, dict(code=17, message='limit'), 'act_'); ra['gioi_han'] = [t.lay_so(ng(-1), ng(-1)), len(HOI)]; TT['loi'] = None
t.ghi_fb = goc_keo
with core.LOCK: ghi_cau_hinh(db, 'ads_that', {**c0, 'dung': ''}); db.commit()
# Một tài khoản hỏng lâu: chạy đúng vòng nền, mỗi lượt cách nhau 16 phút
class HetVong(BaseException): pass
def vong(phut=16):
    lui = lambda s: (__import__('datetime').datetime.fromisoformat(s) - __import__('datetime').timedelta(minutes=phut)).isoformat(timespec='seconds') if s else s
    c = cau_hinh(db, 'ads_that'); ghi_ch(kiem_luc=lui(c.get('kiem_luc', '')), luc_tk={i: lui(l) for i, l in c.get('luc_tk', {}).items()}); HOI.clear(); dem_ngu, that = [0], t.time
    class Gio:
        time = staticmethod(that.time)
        @staticmethod
        def sleep(s):
            dem_ngu[0] += s == 60
            if dem_ngu[0] > 1: raise HetVong
    t.time = Gio
    try: t._vong_lap()
    except HetVong: pass
    finally: t.time = that
    hoi = {}
    for h in HOI:
        if h[0].endswith('/insights') and 'after' not in h[1]:
            r = json.loads(h[1]['time_range']); hoi.setdefault(h[0][5:8], set()).add((core.dt.date.fromisoformat(r['until']) - core.dt.date.fromisoformat(r['since'])).days + 1)
    return {k: max(v) for k, v in hoi.items()}
TT['loi'] = (400, dict(code=100, message='x'), 'act_222'); t.lay_so(); ghi_ch(dem='', dem_tk={})
ra['vong_hong'] = [vong() for _ in range(5)]; c = cau_hinh(db, 'ads_that'); ra['vong_loi'] = [c['loi'], [(h['id'], h['lan']) for h in c['hong']], t.ngay_du(db) == ng(-1)]
TT['loi'] = None; ra['vong_lai'] = [vong(), cau_hinh(db, 'ads_that')['loi'], cau_hinh(db, 'ads_that')['hong'], vong(61), vong(16)]
ghi_ch(dem=ng(-1), dem_tk={'111': ng(-1), '222': ng(-1)}); ra['vong_mai'] = [vong(61), vong(61)]
t.lay_so(ng(-50), ng(-45)); ra['lui'] = cau_hinh(db, 'ads_that')['dau'] == ng(-50) and json.loads([h for h in HOI if h[0].endswith('/insights')][-1][1]['time_range'])['until'] >= ng(-30)
goi(t.chon_tk, body=dict(tk=['111'])); ra['bo_tk'] = [db.execute("SELECT COUNT(*) FROM fb_qc_ngay WHERE camp_id='c2'").fetchone()[0], db.execute("SELECT bat FROM fb_camp WHERE id='c2'").fetchone()[0]]
# Tạm dùng số của POS Cake khi không có khóa Facebook
goi(t.xoa_khoa); from crm.nguon import luu_khoa
luu_khoa('pancake', 'k' * 20); ghi_cau_hinh(db, 'pancake', dict(bat=True, shop='1')); db.execute('DELETE FROM fb_qc_ngay'); db.commit()
class PosGia:
    def __init__(s, k): pass
    def doc_het(s, d, tr, start_time, end_time): return [dict(id='88001', name='1-MSmile-BD577-An-Mess-CBO-Page2', status='ACTIVE', ad_account=dict(id='act_111', name='TK3 MSmile', currency='VND'), insights=dict(spend=1000, ad_ids=['100000001', 100000002]))]
goc_pos, pc.Goi = pc.Goi, PosGia
ra['pos'] = [t.lay_so(), len(dem()), xem()['tong']['chi'], xem()['tong']['don'], goi(t.xem_nguon)['nguon']]; ra['so_fb'] = [xem()['so_fb'], xem()['canh']]
from da import bao_tin as _bt; _c = _bt.pt.tinh(core.db(), ng(-2), NAY, _bt.pt._loc({}), 'camp', _bt.pt.THAT); ra['bao'] = [_bt._dung_tat(core.db()), [[d['ten'], d['tk']] for d in _c['canh'] if d['bat'] and d['canh']['giu'] and (d['roas_fb'] or 0) < _c['hoa_von']], _c['canh']]
pc.Goi = goc_pos
luu_khoa('facebook', KHOA); t.lay_so(); ra['so_fb'].append(xem()['so_fb']); ra['bo_tam'] = [db.execute("SELECT COUNT(*) FROM fb_qc_ngay WHERE nguon='pos'").fetchone()[0], xem()['tong']['chi']]
pc.Goi = lambda k: 1 / 0
print(json.dumps(ra, ensure_ascii=False), flush=True)
os._exit(0)
"""

with tempfile.TemporaryDirectory() as tam:
    r = chay_ma(os.path.join(tam, 'thu.db'), MA)
    if r.returncode or not r.stdout.strip():
        print(r.stderr[-3000:])
        ok('chạy được', False)
        sys.exit(1)
    d = json.loads(r.stdout.strip().splitlines()[-1])
ok('chưa có số thì báo chưa có dữ liệu', d['trong'] == {'co_du_lieu': False} and d['ng0'] == '', d['trong'])
ok('khóa sai dạng, chưa nối, phần lạ đều báo rõ', all(d['sai']) and len(set(d['sai'])) == 3, d['sai'])
ok('đổi khóa từ Trung tâm: thiếu tài khoản đang lấy số thì báo tên và không lưu, đủ thì lưu', 'TK cũ' in d['tt'][0] and 'TK cũ' in d['tt'][1] and 'tài khoản' in d['tt'][2] and d['tt'][3] == d['tt'][2] and 'EAA' in d['tt'][4] and d['tt'][5], d['tt'])
ok('khóa hết hạn thì không lưu, câu lỗi không lộ khóa', 'hết hạn' in d['het'] and 'xxx' not in d['het'] and d['het_luu'] == '', d['het'])
ok('gợi ý sẵn tài khoản Msmile tiền Việt', [(t['id'], t['chon']) for t in d['tk']] == [('111', True), ('222', True), ('333', False), ('444', False)], d['tk'])
ok('mở lại danh sách tài khoản sau khi đã có khóa', d['tk_get'] == [4, True], d['tk_get'])
ok('tài khoản đô la, tài khoản lạ thì không nhận', bool(d['usd']))
ok('lần đầu lấy 30 ngày, đủ trang', d['lay'] == '' and d['ch'] == ['fb', True, True, ''], (d['lay'], d['ch']))
ok('khóa nằm ở đầu thư, không nằm trên đường dẫn', d['dau_thu'])
ok('Facebook quá tải vì hỏi nặng: tự chia nhỏ rồi lấy đủ', d['nang'] == ['', True, []], d['nang'])
ok('Facebook sự cố: nêu đúng tài khoản, loại lỗi, số lượt hỏng, số cũ còn nguyên, không lộ khóa', 'TK3 Tường Vi' in d['su_co'][0] and d['su_co'][1:] == [[['TK3 Tường Vi Msmile', 'su_co', '2', 2]], True, True, True, False], d['su_co'])
ok('lỗi thoáng qua: hỏi lại riêng tài khoản đó là xong', d['thu_lai'] == ['', [], 4], d['thu_lai'])
ok('còn nhiều lượt: báo đúng phần trăm, chỉ hỏi một câu nhẹ trước khi lấy', d['han_on'] == ['on', 12, ['fb'], ['/me']], d['han_on'])
ok('sắp chạm giới hạn: vẫn lấy và nhắc đúng tài khoản', d['han_gan'] == [['fb'], 'gan', 82, ['TK3 MSmile']], d['han_gan'])
ok('một tài khoản bị giới hạn: nghỉ riêng tài khoản đó tới giờ Facebook hẹn, tài khoản khác vẫn lấy', d['han_mot'] == [['TK3 Tường Vi Msmile'], 'gioi_han', 'mot', ['TK3 Tường Vi Msmile'], True, False, True, ['fb']], d['han_mot'])
ok('bị giới hạn chung: báo ngay lúc bấm, không hỏi thêm', d['han_chan'] == [[], 'chan', '', ['/me'], 'chan'], d['han_chan'])
ok('hết giới hạn thì bấm là lấy được', d['han_het'] == [['fb'], 'gan'], d['han_het'])
ok('Facebook đã hẹn giờ: không hỏi gì cho tới giờ đó, tự lấy cũng chờ', d['han_hen'] == [[], True, 0, False], d['han_hen'])
x = d['tu_sua']; ok('Tự sửa lỗi: khóa hỏng, bị giới hạn thì báo chờ; đủ số thì xong; chưa lấy lại thì lấy ngay', len(x) == 6 and x[:2] == ['doi', 'doi'] and 'giới hạn' in x[2] and x[3:] == ['lay lai', 'xong', 'doi'], x)
ok('mức sử dụng viết lạ thì bỏ qua, không hỏng', all(v == [0, 0] for v in d['han_rac'].values()), d['han_rac'])
g = d['goc']
ok('chi phí, đơn, doanh thu từ ads', [g['tong'][k] for k in ('chi', 'don', 'dt', 'tin_nhan', 'don_fb', 'dt_fb', 'hien_thi')] == [550000, 5, 2650000, 17, 1, 900000, 3000], g['tong'])
ok('đơn hủy, hoàn, người mới để lại số không tính', g['don_tong'] == 7 and g['dt_tong'] == 2650000 + 300000 + 100000 + 80000, (g['don_tong'], g['dt_tong']))
ok('đơn không ID, đơn ID lạ, đơn đổi tách riêng', (g['khac'], g['sai_id'], g['doi'], g['camp_la']) == ({'don': 1, 'dt': 300000}, {'don': 1, 'dt': 100000}, 80000, 1), g)
ok('khách cũ đặt lại', g['khach_cu'] == 2, g['khach_cu'])
v = d['don']; cong = lambda l: (len([x for x in v if x['loai'] == l]), sum(x['doanh_thu'] for x in v if x['loai'] == l))  # noqa: E731
ok('danh sách đơn cộng lại khớp từng ô trên màn', sum(x['doanh_thu'] for x in v) == g['dt_tong'] and cong('ads') == (g['tong']['don'], g['tong']['dt']) and cong('khac') == (1, 300000) and cong('sai') == (1, 100000) and cong('doi') == (1, 80000), v)
ok('khách mua lại: đếm mỗi người một lần, tiền khớp', (g['nguoi_cu'], g['dt_cu']) == (len({x['sdt'] for x in v if x['cu']}), sum(x['doanh_thu'] for x in v if x['cu'])) == (1, 1200000), (g['nguoi_cu'], g['dt_cu']))
ok('danh sách đơn theo bộ lọc như cả màn', len(d['don_loc'][0]) == 5 and d['don_loc'][1] == ['ads'], d['don_loc'])
ok('không có quyền xem đơn cả đội thì không thấy tên, số khách', len(d['don_kin']['ds']) == len(v) and not d['don_kin']['ten_khach'] and not any(k in x for x in d['don_kin']['ds'] for k in ('ten', 'sdt', 'ma_don')) and 'Khách thử' == v[0]['ten'])
ok('camp có mã, Page, trạng thái; hai TK 3 không lẫn', sorted(map(tuple, g['ds']), key=str) == sorted([('1-MSmile-BD577-An-Mess-CBO-Page2', 'TK3 MSmile', 'BD577', 'Page 2', 250000, 3, 2000000, True), ('2-MSmile-BD522-An-Mess-ABO-Page3', 'TK3 Tường Vi Msmile', 'BD522', 'Page 3', 300000, 1, 400000, True),
    ('0-MSmile-BD398-An-Mess-CBO-Page2', 'TK3 MSmile', 'BD577', 'Page 2', 0, 1, 250000, None)], key=str), g['ds'])
ok('ngân sách CBO và ABO', (g['ngan_sach']['tong'], g['ngan_sach']['camp']) == (550000, 2), g['ngan_sach'])
ok('tên Page thật đoán từ đơn khớp', g['goi']['page'].get('Page 2') == 'Lụa Đẹp', g['goi'])
ok('nhóm, Page, bộ lọc', sorted(map(tuple, d['nhom'])) == [('nhom g0', 0, 1), ('nhom g1', 250000, 3), ('nhom g2', 300000, 1)] and d['loc'] == [4, 300000, 550000], (d['nhom'], d['page'], d['loc']))
ok('bấm vào trong: nhóm, quảng cáo cộng lại đúng bằng dòng chiến dịch, từng nhóm cũng khớp', len(d['trong_so']) == 3 and all(a == b == c and e for a, b, c, e in d['trong_so']), d['trong_so'])
ok('tài khoản, Page: chiến dịch bên trong cộng lại khớp', d['tk_so'] and d['page_so'])
ok('bảng quảng cáo có tên và số riêng', [x[0] for x in d['qc']][:3] == ['100000001', '100000002', '100000003'] and sum(x[2] for x in d['qc']) == 550000 and sum(x[3] for x in d['qc']) == 5, d['qc'])
ok('đường đi viết sai thì từ chối; báo cáo theo Sheet không có cấp quảng cáo', all(d['trong_sai']), d['trong_sai'])
ok('popup: đủ quảng cáo, mở lại không hỏi Facebook nữa', d['cay'][:2] == ['', ['88001']] and len(d['cay_qc']) == 3 and d['cay'][2] == d['cay'][3] > 0, d['cay'])
q = {x['id']: x for x in d['cay_qc']}
ok('popup: chữ, tiêu đề, nút, video, bài, bản xem trước', [q['100000001'][k] for k in ('chu', 'tieu_de', 'nut', 'video', 'bai', 'xem', 'bat')] == ['Chu that', 'Tieu de', 'MESSAGE_PAGE', '777777', '12_34', 'https://fb.me/abc', True], q['100000001'])
ok('popup: tên nhóm khớp với bảng số, không lấy tên vừa đổi ở Facebook', q['100000001']['nhom'] == 'nhom g1', q['100000001'])
ok('popup: quảng cáo nhiều bản chữ, link lạ bị bỏ', [q['100000077'][k] for k in ('chu', 'so_ban', 'nut', 'video', 'xem', 'bat')] == ['Ban 1', 2, 'SHOP_NOW', '888888', '', False], q['100000077'])
ok('popup: chạy từ bài có sẵn thì lấy chữ của bài', q['100000002']['chu'] == 'Chu cua bai', q['100000002'])
ok('popup: khóa thiếu quyền vẫn có phần cơ bản', d['cay_hep'] == ['', 3], d['cay_hep'])
ok('popup: Facebook báo lỗi thì nói rõ, không lộ khóa', d['cay_loi'][0] and d['cay_loi'][1:] == [[], False], d['cay_loi'])
ok('popup: chiến dịch lạ thì nói rõ', d['cay_la']['loi'] and not d['cay_la']['qc'])
ok('ảnh mẫu: chỉ quảng cáo của mình, ảnh có rồi thì không tải lại', d['mau'] == [['100000001', '100000002'], True, True], d['mau'])
ok('ảnh mẫu: Facebook giới hạn thì trả ảnh đang có', d['mau_loi'] == ['100000001'], d['mau_loi'])
ok('ảnh mẫu: danh sách sai thì từ chối', all(d['mau_sai']), d['mau_sai'])
ok('API trả đúng dạng', d['api']['co_du_lieu'] and d['api']['that'], d['api'])
ok('tình trạng nguồn, không lộ khóa', d['nguon'] == ['fb', 'xxxx', ['TK3 MSmile', 'TK3 Tường Vi Msmile'], 8, 6, 5] and d['giau'], d['nguon'])
ok('không đụng bảng của báo cáo theo Sheet', d['sheet'] == [0, 0, 0], d['sheet'])
ok('chuông: danh sách đừng tắt vội khớp phần cảnh báo của màn Ads', [list(i) for i in d['bao'][0]] == d['bao'][1], d['bao'])
ok('số tạm của POS không có đơn Facebook: không cảnh báo bừa, có số Facebook thì so lại', d['so_fb'] == [False, [], True], d['so_fb'])
ok('lấy lại không nhân đôi', d['lai'])
ok('Facebook sửa số thì theo số mới', sorted(map(tuple, d['sua'])) == [('100000001', 100000), ('100000001', 210000), ('100000003', 300000)], d['sua'])
ok('quá nhiều số thì tự chia nhỏ', d['chia'] == ['', 3], d['chia'])
ok('một tài khoản hỏng, tài khoản khác vẫn lấy', 'TK3 Tường Vi' in d['mot_hong'] and 'giới hạn' in d['mot_hong'], d['mot_hong'])
ok('khóa hỏng thì dừng chờ, giữ số cũ, không lưu khóa vào dữ liệu', 'hết hạn' in d['khoa_hong'] and d['dung'] == [True, False, False, 3], (d['khoa_hong'], d['dung']))
ok('10 tài khoản lấy cùng lúc tối đa 4, ghi lần lượt một luồng', d['song_song'] == ['', 4, True, 10, 1], d['song_song'])
ok('Facebook báo giới hạn thì thôi hỏi tiếp', 'giới hạn' in d['gioi_han'][0] and d['gioi_han'][1] <= 8, d['gioi_han'])
ok('lịch tự lấy', d['moc'] == [True, False, False], d['moc'])
ok('lấy khoảng cũ thì lấy liền, không hở ngày', d['lui'])
h_ = d['vong_hong']
ok('một tài khoản hỏng: 5 lượt thử lại, tài khoản tốt chỉ đọc 28 ngày một lần', [r.get('111') for r in h_].count(28) == 1 and sum('111' in r for r in h_) == 1, h_)
ok('tài khoản hỏng vẫn được thử lại mỗi lượt, giữ lời báo và số lần hỏng', all(r.get('222') == 28 for r in h_) and d['vong_loi'][0] and d['vong_loi'][1] == [['222', 6]] and d['vong_loi'][2], (h_, d['vong_loi']))
ok('tài khoản sống lại: bù 28 ngày riêng nó, hết báo lỗi, sau đó theo nhịp mỗi giờ 3 ngày', d['vong_lai'] == [{'222': 28}, '', [], {'111': 3, '222': 3}, {}], d['vong_lai'])
ok('sang ngày mới mọi tài khoản đọc lại 28 ngày đúng một lần', d['vong_mai'] == [{'111': 28, '222': 28}, {'111': 3, '222': 3}], d['vong_mai'])
ok('bỏ tài khoản thì bỏ số', d['bo_tk'] == [0, 0], d['bo_tk'])
ok('chưa có Facebook: tạm dùng tiền chi của POS Cake', d['pos'] == ['', 30, 1000, 5, 'pos'], d['pos'])
ok('có Facebook thì bỏ số tạm', d['bo_tam'] == [0, 210000], d['bo_tam'])
ok('mã chưa có ảnh thì lấy ảnh từ quảng cáo, không gửi khóa kèm, không sửa danh mục', d['anh'][0] == ['BD522', 'BD577'] and d['anh'][1] == 2 and not d['anh'][2] and d['anh'][3] == 0, d['anh'])
ok('có ảnh rồi thì không tải lại', d['anh_nho'] == 2, d['anh_nho'])
ok('ảnh ở máy chủ lạ thì không tải, ghi nhớ để mai thử lại', d['anh_la'] == [{}, 2, 2], d['anh_la'])
ok('không lấy được ảnh thì số vẫn đủ, không báo hỏng', d['anh_loi'] == ['', '', {}], d['anh_loi'])
print(f'Đúng {so[0]}, sai {so[1]}')
sys.exit(bool(so[1]))
