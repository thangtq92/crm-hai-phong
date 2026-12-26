"""Kết nối Pancake, thử với một máy chủ Pancake giả trên máy này. Không bao giờ gọi Pancake thật."""
import copy
import datetime as dt
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KHOA = 'khoa-gia-de-kiem-thu-0123456789-WXYZ'
G = 'nguon/pancake'


def utc(phut=0, **k):
    """Giờ UTC không ghi múi giờ, như Pancake trả."""
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=phut, **k)).strftime('%Y-%m-%dT%H:%M:%S.%f')


class Gia:
    """Pancake giả: đơn để trong self.don, kịch bản lỗi trong self.hong (hàm nhận số trang, trả (mã, thân, tiêu đề) hoặc None)."""
    def __init__(self):
        self.don, self.goi, self.hong, self.tien_te = [], [], None, 'VND'
        gia = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                u = urlsplit(self.path)
                q = dict(parse_qsl(u.query))
                gia.goi.append((time.monotonic(), u.path, q))
                ma, d, dau = gia.tra(u.path, q)
                than = d if isinstance(d, bytes) else json.dumps(d).encode()
                self.send_response(ma)
                for k, v in {'Content-Length': str(len(than)), **dau}.items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(than[:10] if dau.get('X-Cat') else than)

            def do_POST(self):
                gia.goi.append((0, 'POST', {}))
                self.send_error(500)
        self.sv = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.sv.daemon_threads = True
        self.goc = f'http://127.0.0.1:{self.sv.server_port}'
        threading.Thread(target=self.sv.serve_forever, daemon=True).start()

    def tra(self, p, q):
        if q.get('api_key') != KHOA:
            return 403, {'success': False, 'error_code': 105, 'message': 'api_key ' + str(q.get('api_key'))}, {}
        if p == '/shops':
            return 200, {'success': True, 'shops': [{'id': 77, 'name': 'Shop Thử', 'currency': self.tien_te}, {'id': 78, 'name': 'Shop Đô', 'currency': 'USD'}]}, {}
        trang, moi = int(q['page_number']), min(int(q['page_size']), 30)  # máy chủ thật có thể tự giảm cỡ trang
        kq = self.hong and self.hong(trang)
        if kq:
            return kq
        tu = dt.datetime.fromtimestamp(int(q['startDateTime']), dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
        ds = sorted((o for o in self.don if o['updated_at'] >= tu), key=lambda o: o['inserted_at'], reverse=q['option_sort'].endswith('desc'))
        return 200, {'success': True, 'data': ds[(trang - 1) * moi:trang * moi], 'total_entries': len(ds), 'total_pages': -(-len(ds) // moi)}, {}


def mon(ma, sl=1, gia=100000, **k):
    return {'variation_id': 'v-' + ma, 'product_id': 'p-' + ma, 'quantity': sl, 'returned_count': 0, 'variation_info': {'name': 'Hàng ' + ma, 'display_id': ma, 'retail_price': gia, 'fields': None}, **k}


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    gia, dem = Gia(), [1000]

    def don(sdt, tt=0, dong=None, tao=0, **k):
        dem[0] += 1
        dong = dong or [mon('goi', 2)]
        tong = sum(i['quantity'] * i['variation_info']['retail_price'] for i in dong)
        o = {'id': dem[0], 'system_id': dem[0], 'status': tt, 'inserted_at': utc(tao), 'updated_at': utc(), 'bill_full_name': f'Khách thử {dem[0]}', 'bill_phone_number': sdt,
             'shipping_address': {'full_address': '1 Phố Mẫu', 'full_name': 'Người nhận', 'phone_number': sdt, 'province_name': 'Huế'}, 'items': dong, 'total_price': tong,
             'total_discount': 10000, 'shipping_fee': 30000, 'cod': tong + 20000, 'cash': 0, 'prepaid': 0, 'partner': None, 'assigning_seller': None, 'status_history': [], **k}
        gia.don.append(o)
        return o

    def doi(o, **k):
        o.update(k, updated_at=utc())

    def mo_lai(goc=gia.goc):
        t.sv.terminate()
        t.sv.wait()
        env = {**os.environ, 'CRM_DU_AN': os.environ['CRM_DU_AN'], 'CRM_DB': t.db_path, 'CRM_PORT': str(t.port), 'CRM_HOST': '127.0.0.1', 'PYTHONUTF8': '1', 'PANCAKE_GOC': goc}
        t.sv = subprocess.Popen([sys.executable, os.path.join(ROOT, 'server.py')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(150):
            try:
                return t.la.get('me')
            except OSError:
                time.sleep(.1)

    def cho(cu, giay=30):
        """Chờ một lượt mới hơn lượt cu chạy xong, trả lượt đó."""
        for _ in range(giay * 10):
            r = t.sql("SELECT id,xong,so_moi,so_sua,so_loi,loi FROM nguon_chay ORDER BY id DESC LIMIT 1")
            if r and r[0][0] > cu and r[0][1]:
                time.sleep(.05)
                return r[0]
            time.sleep(.1)
        return 0, '', 0, 0, 0, 'không chạy xong'

    def lan_cuoi():
        return t.sql('SELECT COALESCE(MAX(id),0) FROM nguon_chay')[0][0]

    def lay(**k):
        cu = lan_cuoi()
        st, d = ql.post(G + '/ngay')
        ok('bấm Lấy ngay', st == 200, d)
        return cho(cu, **k)

    def crm(o, cot='status'):
        r = t.sql(f'SELECT {cot} FROM orders WHERE nguon=? AND ma_ngoai=?', 'pancake', str(o['id']))
        return (r[0][0] if len(r[0]) == 1 else r[0]) if len(r) == 1 else r

    def khach(o):
        return crm(o, 'customer_id')

    mo_lai()
    # ---------- Quyền, khóa ----------
    ok('sale không vào được', s1.get(G)[0] == 403 and s1.post(G + '/khoa', khoa=KHOA)[0] == 403 and t.la.get(G)[0] == 401)
    ok('chưa có khóa', ql.post(G + '/kiem')[0] == 400 and ql.get(G)[1]['khoa'] == '')
    ok('khóa vô lý', ql.post(G + '/khoa', khoa='abc def')[0] == 400)
    ql.post(G + '/khoa', khoa='khoa-sai-hoan-toan-000')
    st, d = ql.post(G + '/kiem')
    ok('khóa sai: báo dễ hiểu, gọi đúng một lần, không lộ khóa', st == 400 and 'khóa' in d['loi'] and 'khoa-sai' not in json.dumps(d) and len(gia.goi) == 1, (d, len(gia.goi)))
    ok('lưu khóa, chỉ trả 4 ký tự cuối', ql.post(G + '/khoa', khoa=KHOA)[0] == 200 and ql.get(G)[1]['khoa'] == 'WXYZ')
    st, d = ql.post(G + '/kiem')
    ok('danh sách cửa hàng', st == 200 and [s['id'] for s in d['ds']] == ['77', '78'], d)

    # ---------- Dữ liệu trước khi bật ----------
    cu1 = don('0901000001', 3, tao=-60 * 24 * 5, status_history=[{'status': 3, 'updated_at': utc(-60 * 24 * 2)}])
    cu2 = don('0901000002', 2, tao=-60 * 24)
    for i in range(65):
        don(f'09020{i:05d}', 6, tao=-60 * 48 - i)
    st, d = ql.post(G + '/xem', shop='77', ngay=30)
    ok('xem trước: đủ đơn qua ba trang, có đối chiếu', st == 200 and d['tong'] == d['doc'] == 67 and dict(d['tt']) == {'Giao thành công': 1, 'Đang giao': 1, 'Hủy đơn': 65} and len(d['mau']) == 5, d)
    ok('xem trước không ghi gì', t.sql('SELECT (SELECT COUNT(*) FROM orders)+(SELECT COUNT(*) FROM customers)+(SELECT COUNT(*) FROM sp_ngoai)')[0][0] == 0)
    ok('cửa hàng lạ, tiền lạ, số ngày lạ', all(ql.post(G + '/' + p, **b)[0] == 400 for p in ('xem', 'bat') for b in (dict(shop='99', ngay=1), dict(shop='78', ngay=1), dict(shop='77', ngay=999))))
    ok('chưa bật thì không lấy', ql.post(G + '/ngay')[0] == 400)
    n = lan_cuoi()
    ok('bật', ql.post(G + '/bat', shop='77', ngay=30)[0] == 200)
    r = cho(n)
    ok('lần đầu: lấy trọn 67 đơn', r[2:] == (67, 0, 0, ''), r)
    ok('đơn trước lúc bật: chỉ là lịch sử, không sinh việc', t.sql('SELECT COUNT(*),SUM(cu) FROM orders')[0] == (67, 67) and t.sql('SELECT COUNT(*) FROM tasks')[0][0] == 0
       and t.tt(khach(cu1)) == 'Đang CSKH' and t.tt(khach(cu2)) == 'Đang giao hàng' and t.sql('SELECT MIN(trong_kho) FROM customers')[0][0] == 1)
    doi(cu2, status=3)
    ok('đơn cũ giao xong: đổi trạng thái, vẫn không sinh việc', lay()[2:4] == (0, 1) and crm(cu2) == 'Giao thành công' and t.tt(khach(cu2)) == 'Đang CSKH' and t.viec(khach(cu2)) == [])

    # ---------- Đơn mới đi trọn vòng ----------
    a = don('+84 903.000.001', 0, [mon('goi', 2), mon('xa', 1, 50000), mon('LA1', 3, 0, is_bonus_product=True)], assigning_seller={'id': 'u-1', 'name': 'Người bán A'})
    r = lay()
    ca = khach(a)
    ok('đơn mới vào', r[2] == 1 and crm(a, 'status,cu,subtotal,discount,ship,total,so_luong,pay') == ('Chờ giao', 0, 250000, 10000, 30000, 270000, 6, 'COD'), (r, crm(a, 'status,cu,total,so_luong')))
    ok('hàng chưa khớp vẫn có tên trên đơn', 'Hàng LA1 x3' in crm(a, 'hang') and t.sql('SELECT ma,so_luong,gia FROM don_dong WHERE order_id=? ORDER BY id', crm(a, 'id')) == [('goi', 2, 100000), ('xa', 1, 50000)], crm(a, 'hang'))
    ok('chỉ có việc theo dõi giao, khách chưa giao cho ai', [v['kind'] for v in t.viec(ca)] == ['giao'] and t.tt(ca) == 'Đã chốt đơn' and t.xem(ca)['khach']['owner_id'] is None)
    ok('đơn tự vào không bị đếm là cuộc gọi', t.sql("SELECT COUNT(*) FROM activities WHERE type='lien_he'")[0][0] == 0)
    ok('lấy lại không trùng', lay()[2:] == (0, 0, 0, '') and t.sql('SELECT COUNT(*) FROM orders WHERE ma_ngoai=?', str(a['id']))[0][0] == 1)
    d = ql.get(G)[1]
    ok('màn báo: chưa khớp, chưa nối', d['so_sp'] == 1 and [(v['ten'], v['uid']) for v in d['nv']] == [('Người bán A', None)], d)
    ok('nối nhân viên: giao khách, tính doanh số cho người đó', ql.post(G + '/nv', id='u-1', uid=t.id1)[1].get('so_don') == 1 and crm(a, 'user_id') == t.id1 and t.xem(ca)['khach']['owner_id'] == t.id1)
    x = ql.get(G + '/sp')[1]
    ok('bảng khớp sản phẩm, chưa khớp đứng đầu', x['tong'] == 3 and x['ds'][0]['ma'] == '' and x['ds'][0]['ten'] == 'Hàng LA1', x)
    ok('mã CRM không có thì chặn', ql.post(G + '/sp', ma_ngoai='v-LA1', ma='khong-co')[0] == 400)
    ok('khớp xong đơn đủ dòng', ql.post(G + '/sp', ma_ngoai='v-LA1', ma='xit')[1].get('so_don') == 1 and ('xit', 3) in t.sql('SELECT ma,so_luong FROM don_dong WHERE order_id=?', crm(a, 'id'))
       and crm(a, 'so_luong,total') == (6, 270000) and ql.get(G)[1]['so_sp'] == 0 and t.sql('SELECT COUNT(*) FROM nguon_cho')[0][0] == 0)
    st, d = s1.post('don/trang_thai', id=crm(a, 'id'), status='Đang giao')
    ok('không sửa đơn Pancake trong CRM', st == 400 and 'Pancake' in d['loi'], d)
    doi(a, status=2, partner={'extend_code': 'VD123'})
    lay()
    ok('đang giao, có mã vận đơn', crm(a, 'status,ma_vd') == ('Đang giao', 'VD123') and t.tt(ca) == 'Đang giao hàng')
    cu_hon = copy.deepcopy(a)
    cu_hon.update(status=0, updated_at=utc(-5))
    gia.don.append(cu_hon)
    lay()
    ok('bản cũ hơn bị bỏ', crm(a) == 'Đang giao')
    gia.don.remove(cu_hon)
    doi(a, status=3, status_history=[{'status': 2, 'updated_at': utc(-9)}, {'status': 3, 'updated_at': utc(-1)}])
    lay()
    ok('giao xong: vào lịch CSKH, đơn chưa thu tiền', crm(a, 'status,paid_at') == ('Giao thành công', '') and t.tt(ca) == 'Giao hàng thành công' and len(t.viec(ca, 'cskh')) == 6, t.viec(ca))
    doi(a, status=16, status_history=a['status_history'] + [{'status': 16, 'updated_at': utc()}])
    lay()
    ok('đã thu tiền: không lặp lịch', crm(a, 'paid_at') != '' and len(t.viec(ca, 'cskh')) == 6)
    a['items'][0]['returned_count'] = 1
    doi(a, status=15)
    lay()
    ok('hoàn một phần: vẫn là giao thành công, có số trả', crm(a) == 'Giao thành công' and t.sql("SELECT tra FROM don_dong WHERE order_id=? AND ma='goi'", crm(a, 'id'))[0][0] == 1)
    doi(a, status=5, returned_reason_name='Khách đổi ý')
    lay()
    ok('hoàn cả đơn: dừng lịch, có việc hỏi lý do', crm(a, 'status,reason,paid_at') == ('Hoàn hàng', 'Khách đổi ý', '') and t.tt(ca) == 'Hoàn hàng' and [v['kind'] for v in t.viec(ca)] == ['goi'], t.viec(ca))
    doi(a, status=2)
    lay()
    ok('đơn sống lại', crm(a, 'status,closed_at') == ('Đang giao', '') and t.tt(ca) == 'Đang giao hàng' and [v['kind'] for v in t.viec(ca)] == ['giao'])

    # ---------- Khách ----------
    k1, k2 = t.khach(phone='0904000001'), t.khach(phone='0904000002')
    t.ghi(k2, 'Từ chối liên hệ')
    k3 = t.khach(phone='0904000003')
    t.ghi(k3, 'Từ chối liên hệ')
    ql.post('khach/xoa', id=k3)
    b1, b2, b3 = (don(f'090400000{i}', 3) for i in (1, 2, 3))
    che, che2, huy = don('0904***004'), don('098****5678'), don('', 6)
    la, xoa = don('0904000009', 999), don('0904000010', 7)
    r = lay()
    ok('một lượt nhiều kiểu đơn', r[2:5] == (3, 0, 3) and not r[5], r)
    ok('khớp khách có sẵn theo số', khach(b1) == k1 and len(t.viec(k1, 'cskh')) == 6 and crm(b1, 'user_id') == t.id1)
    ok('khách từ chối: có đơn, không có lịch gọi', khach(b2) == k2 and t.viec(k2) == [] and t.tt(k2) == 'Từ chối liên hệ')
    ok('số từng từ chối rồi bị xóa: vẫn không gọi', t.viec(khach(b3)) == [] and t.xem(khach(b3))['khach']['dnc'] == 1)
    ok('số bị che, đơn lạ, đơn đã xóa: không tạo khách', all(crm(o) == [] for o in (che, che2, huy, la, xoa)))
    x = ql.get(G + '/can')[1]
    ok('danh sách cần xử lý', x['tong'] == 3 and {r['ma_ngoai'] for r in x['ds']} == {str(o['id']) for o in (che, che2, la)} and ql.get(G)[1]['so_can'] == 3, x)
    ok('nhập số thật: đơn vào', ql.post(G + '/xu_ly', shop='77', ma=str(che['id']), phone='12')[0] == 400 and ql.post(G + '/xu_ly', shop='77', ma=str(che['id']), phone='0904000004')[0] == 200 and crm(che) == 'Chờ giao')
    ok('bỏ qua đơn', ql.post(G + '/xu_ly', shop='77', ma=str(che2['id']), bo_qua=True)[0] == 200 and ql.post(G + '/xu_ly', shop='77', ma=str(che2['id']), bo_qua=True)[0] == 409)
    doi(che, status=1)
    doi(che2, status=1)
    doi(la, status=1)
    lay()
    ok('số vẫn che nhưng đơn đã vào thì cập nhật tiếp; đơn bỏ qua đứng yên; đơn lạ đọc được rồi thì vào', crm(che) == 'Chờ giao' and crm(che2) == [] and crm(la) == 'Chờ giao' and ql.get(G)[1]['so_can'] == 0)

    # ---------- Giờ, đơn vị tiền (kiểm thẳng hàm đổi) ----------
    from crm.nguon import pancake as pc
    o = {**don('0905000001'), 'inserted_at': '2026-03-31T17:30:00', 'updated_at': '2026-03-31T18:00:00Z'}
    gia.don.pop()
    n = pc.doc_don(o)
    ok('UTC qua nửa đêm sang đúng ngày Việt Nam', n['tao'] == '2026-04-01T00:30:00' and n['cap_nhat'].startswith('2026-03-31T18:00:00'), n['tao'])
    ok('VND100 nhân 100', pc.doc_don(o, 100)['tong'] == n['tong'] * 100 and pc.doc_don(o, 100)['dong'][0]['gia'] == 100 * n['dong'][0]['gia'])
    ok('trả trước đủ thì đã thu', pc.doc_don({**o, 'cod': 0, 'prepaid': 220000})['thu'] == n['tao'] and pc.doc_don({**o, 'cod': 0, 'prepaid': 220000})['pay'] == 'Chuyển khoản')
    ok('mọi trạng thái đều có chỗ', all(pc.doc_don({**o, 'status': s})['tt'] in ('Chờ giao', 'Đang giao', 'Giao thành công', 'Hủy đơn', 'Hoàn hàng') for s in (0, 17, 11, 12, 13, 20, 1, 8, 9, 2, 4, 3, 16, 5, 15, 6, 7)))
    luu = os.environ.pop('PANCAKE_GOC', None)
    for xau in ('http://10.0.0.5:1', 'https://127.0.0.1:1', 'http://127.0.0.1@la.vn', 'http://localhost:1', ''):
        os.environ['PANCAKE_GOC'] = xau
        ok('địa chỉ thử chỉ nhận chính máy này: ' + xau, pc.goc() == 'https://pos.pages.fm/api/v1')
    os.environ.pop('PANCAKE_GOC')
    if luu:
        os.environ['PANCAKE_GOC'] = luu

    # ---------- Mạng trục trặc ----------
    def moc():
        return json.loads(t.sql("SELECT value FROM settings WHERE key='nguon_pancake'")[0][0])

    for i in range(70):
        don(f'09060{i:05d}')
    truoc = moc()['moc']
    lan = {'n': 0}

    def ngat(trang):
        if trang == 4:
            lan['n'] += 1
            return 200, b'{"data": [' + b' ' * 500, {'X-Cat': '1'}
    gia.hong = ngat
    time.sleep(1.1)
    r = lay(giay=40)
    ok('đứt mạng ở trang 4: báo lỗi, thử lại vài lần, không dời mốc', 'Pancake' in r[5] and lan['n'] == 4 and moc()['moc'] == truoc and 0 < r[2] < 70, (r, lan, moc()['moc'] - truoc))
    gia.hong, da = None, r[2]
    r = lay()
    ok('lần sau lấy nốt, không trùng', r[2] + da == 70 and not r[5] and moc()['moc'] > truoc and t.sql("SELECT COUNT(*)-COUNT(DISTINCT ma_ngoai) FROM orders WHERE nguon='pancake'")[0][0] == 0, r)
    bao = {'n': 1}

    def nhanh(trang):
        if bao['n']:
            bao['n'] -= 1
            return 429, {'success': False, 'error_code': 106}, {'Retry-After': '2'}
    gia.hong, vt = nhanh, len(gia.goi)
    r = lay()
    ok('429: chờ đúng Retry-After rồi đi tiếp', not r[5] and gia.goi[vt + 1][0] - gia.goi[vt][0] >= 2, r)
    gia.hong, vt = (lambda trang: (302, b'', {'Location': gia.goc + '/an-trom'})), len(gia.goi)
    r = lay()
    ok('không đi theo chuyển hướng', r[5] and not any('an-trom' in g[1] for g in gia.goi[vt:]) and len(gia.goi) == vt + 1, r)
    gia.hong, vt = (lambda trang: (401, {'success': False, 'message': KHOA}, {})), len(gia.goi)
    r = lay()
    d = ql.get(G)[1]
    ok('401: dừng ngay, không thử lại', len(gia.goi) == vt + 1 and 'khóa' in r[5] and d['dung'] == r[5] and d['bat'], (r, len(gia.goi) - vt))
    gia.hong = None
    lay()
    ok('khóa dùng lại được thì hết báo lỗi', ql.get(G)[1]['dung'] == '')
    ok('gọi giãn cách, chỉ đọc', max(sum(a[0] <= b[0] < a[0] + 1 for b in gia.goi) for a in gia.goi) <= 11 and not any(g[1] == 'POST' for g in gia.goi))

    # ---------- Tắt, bật lại, khóa ----------
    ok('tắt thì sửa đơn được trong CRM', ql.post(G + '/tat')[0] == 200 and ql.post('don/trang_thai', id=crm(che, 'id'), status='Đang giao')[0] == 200 and ql.post(G + '/ngay')[0] == 400)
    trong_luc_tat, so = don('0907000001', 3), t.sql('SELECT COUNT(*) FROM orders')[0][0]
    n = lan_cuoi()
    time.sleep(1.1)
    ql.post(G + '/bat', shop='77', ngay=0)
    cho(n)
    ok('bật lại: lấy bù đơn lúc tắt, ghi là đơn cũ', crm(trong_luc_tat, 'cu') == 1 and t.sql('SELECT COUNT(*) FROM orders')[0][0] == so + 1)
    ok('tổng tiền các đơn khớp Pancake', t.sql("SELECT SUM(total) FROM orders WHERE nguon='pancake'")[0][0]
       == sum(o['total_price'] + 20000 for o in gia.don if o not in (che2, huy, xoa)))
    lo = [json.dumps(ql.get(p)[1], ensure_ascii=False) for p in (G, G + '/sp', G + '/can', 'nhat_ky', 'meta', 'cai_dat')]
    t.sql('PRAGMA wal_checkpoint(TRUNCATE)')
    thu_muc = os.path.dirname(t.db_path)
    tep = {f: open(os.path.join(thu_muc, f), 'rb').read() for f in os.listdir(thu_muc) if os.path.isfile(os.path.join(thu_muc, f))}
    ok('khóa chỉ nằm trong bi-mat.json', [f for f, d in tep.items() if KHOA.encode() in d] == ['bi-mat.json'] and not any(KHOA in s for s in lo), list(tep))
    log = tep.get('loi.log', b'').decode()
    ok('nhật ký lỗi không có số điện thoại, đường dẫn kèm khóa', '0904' not in log and 'api_key' not in log)
    ok('không tải được tệp khóa', all(ql.goi('GET', p)[0] == 404 for p in ('/bi-mat.json', '/du-lieu/bi-mat.json', '/..%2fbi-mat.json')))
    ok('xóa khóa: tắt luôn', ql.post(G + '/xoa_khoa')[0] == 200 and ql.get(G)[1]['khoa'] == '' and not ql.get(G)[1]['bat'] and KHOA not in open(os.path.join(thu_muc, 'bi-mat.json')).read())
    gia.sv.shutdown()
