"""Kết nối Pancake, thử với một máy chủ Pancake giả trên máy này. Không bao giờ gọi Pancake thật."""
import copy
import datetime as dt
import json
import os
import shutil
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
        self.them = {}  # đuôi đường dẫn -> danh sách dòng, hoặc hàm(q) trả nguyên thân: cho các phần kho, hoàn, nguồn bán
        self.tra_hang, self.bien_the, self.nguoi = [], [], []  # phiếu trả hàng, danh mục sản phẩm, nhân viên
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
            return 200, {'success': True, 'shops': [{'id': 77, 'name': 'Shop Thử', 'currency': self.tien_te, 'pages': [{'id': 'p1', 'name': 'Page Một'}, {'id': 'p2', 'name': 'Page Hai'}]}, {'id': 78, 'name': 'Shop Đô', 'currency': 'USD'}]}, {}
        if p.endswith('/users'):
            return 200, {'success': True, 'data': self.nguoi}, {}
        nua = next((v for duoi, v in self.them.items() if p.endswith(duoi)), None)
        if callable(nua):
            return 200, nua(q), {}
        if nua is None and not p.endswith(('/orders', '/products/variations', '/orders_returned')):
            return 404, {'success': False}, {}
        trang, moi = int(q.get('page_number') or q.get('page') or 1), min(int(q.get('page_size') or 30), 30)  # máy chủ thật có thể tự giảm cỡ trang
        for duoi, ds in (('/products/variations', self.bien_the), ('/orders_returned', self.tra_hang), *self.them.items()):
            if p.endswith(duoi):
                return 200, {'success': True, 'data': ds[(trang - 1) * moi:trang * moi], 'total_pages': -(-len(ds) // moi)}, {}
        kq = self.hong and self.hong(trang)
        if kq:
            return kq
        tu = dt.datetime.fromtimestamp(int(q['startDateTime']), dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
        ds = sorted((o for o in self.don if o['updated_at'] >= tu and (o['status'] != 7 or q.get('include_removed'))), key=lambda o: o['inserted_at'], reverse=q['option_sort'].endswith('desc'))
        return 200, {'success': True, 'data': ds[(trang - 1) * moi:trang * moi], 'total_entries': len(ds), 'total_pages': -(-len(ds) // moi)}, {}


def mon(ma, sl=1, gia=100000, **k):
    return {'variation_id': 'v-' + ma, 'product_id': 'p-' + ma, 'quantity': sl, 'returned_count': 0, 'variation_info': {'name': 'Hàng ' + ma, 'display_id': ma, 'retail_price': gia, 'fields': None}, **k}


def du_an_thu(t):
    """Bản chép dự án đang kiểm, thêm khai báo kết nối và màu, size."""
    goc = os.environ['CRM_DU_AN']
    moi = os.path.join(t.tmp.name, 'du_an', t.kb['ma'])
    shutil.copytree(goc, moi, ignore=shutil.ignore_patterns('__pycache__', 'lich-su', 'hinh', '*.db'))
    with open(os.path.join(moi, 'du_an.json'), 'w', encoding='utf-8') as f:
        json.dump({**t.kb, 'bien_the': ['mau_sac', 'size'], 'ket_noi': {'pancake': {'shop': '77'}}}, f)
    return moi


def mo_may(t, goc, thu_da):
    """Mở lại máy chủ CRM của bài kiểm bằng dự án có kết nối, trỏ tới POS Cake giả."""
    t.sv.terminate()
    t.sv.wait()
    env = {**os.environ, 'CRM_DU_AN': thu_da, 'CRM_DB': t.db_path, 'CRM_PORT': str(t.port), 'CRM_HOST': '127.0.0.1', 'PYTHONUTF8': '1', 'PANCAKE_GOC': goc}
    t.sv = subprocess.Popen([sys.executable, os.path.join(ROOT, 'server.py')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(150):
        try:
            return t.la.get('me')
        except OSError:
            time.sleep(.1)


def cho_luot(t, cu, giay=30):
    """Chờ một lượt mới hơn lượt cu chạy xong, trả (id, xong, mới, sửa, lỗi, lời lỗi)."""
    for _ in range(giay * 10):
        r = t.sql('SELECT id,xong,so_moi,so_sua,so_loi,loi FROM nguon_chay ORDER BY id DESC LIMIT 1')
        if r and r[0][0] > cu and r[0][1]:
            time.sleep(.05)
            return r[0]
        time.sleep(.1)
    return 0, '', 0, 0, 0, 'không chạy xong'


def don_gia(gia, sdt, tt=0, dong=None, tao=0, **k):
    """Thêm một đơn POS Cake giả. tao: phút so với bây giờ. Sửa đơn: o.update(..., updated_at=utc())."""
    so = 1001 + len(gia.don)
    dong = dong or [mon('goi', 2)]
    tong = sum(i['quantity'] * i['variation_info']['retail_price'] for i in dong)
    o = {'id': so, 'system_id': 500000 + so, 'status': tt, 'inserted_at': utc(tao), 'updated_at': utc(), 'bill_full_name': f'Khách thử {so}', 'bill_phone_number': sdt,
         'shipping_address': {'full_address': '1 Phố Mẫu', 'full_name': 'Người nhận', 'phone_number': sdt, 'province_name': 'Huế'}, 'items': dong, 'total_price': tong,
         'total_discount': 10000, 'shipping_fee': 30000, 'cod': tong + 20000, 'cash': 0, 'prepaid': 0, 'partner': None, 'assigning_seller': None, 'status_history': [], **k}
    gia.don.append(o)
    return o


def noi(t, gia, ngay=30):
    """Dùng cho các bài kho, hoàn, nguồn bán: mở máy, lưu khóa, bật, chờ lượt đầu. Trả lay(quet=False) để lấy thêm một lượt."""
    mo_may(t, gia.goc, du_an_thu(t))
    t.ql.post(G + '/khoa', khoa=KHOA)
    cu = lambda: t.sql('SELECT COALESCE(MAX(id),0) FROM nguon_chay')[0][0]
    n = cu()
    t.ok('bật kết nối', t.ql.post(G + '/bat', shop='77', ngay=ngay)[0] == 200)
    r = cho_luot(t, n)
    t.ok('lượt đầu xong', r[5] == '', r)

    def lay(quet=False):
        n = cu()
        t.ql.post(G + '/ngay', doi_chieu=quet)
        return cho_luot(t, n)
    return lay


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    if not t.kb.get('ket_noi'):
        ok('dự án không khai kết nối thì không có đường API, không có màn', ql.get(G)[0] == 404 and 'don_ngoai' not in ql.get('meta')[1] and not ql.co_man('ket-noi'))
    thu_da = du_an_thu(t)
    so_moc = len(ql.get('meta')[1]['moc_cskh'])  # mỗi dự án một bộ mốc chăm
    gia, dem = Gia(), [1000]

    def don(sdt, tt=0, dong=None, tao=0, **k):
        dem[0] += 1
        dong = dong or [mon('goi', 2)]
        tong = sum(i['quantity'] * i['variation_info']['retail_price'] for i in dong)
        o = {'id': dem[0], 'system_id': 500000 + dem[0], '_tong': tong + 20000, 'status': tt, 'inserted_at': utc(tao), 'updated_at': utc(), 'bill_full_name': f'Khách thử {dem[0]}', 'bill_phone_number': sdt,
             'shipping_address': {'full_address': '1 Phố Mẫu', 'full_name': 'Người nhận', 'phone_number': sdt, 'province_name': 'Huế'}, 'items': dong, 'total_price': tong,
             'total_discount': 10000, 'shipping_fee': 30000, 'cod': tong + 20000, 'cash': 0, 'prepaid': 0, 'partner': None, 'assigning_seller': None, 'status_history': [], **k}
        gia.don.append(o)
        return o

    def doi(o, **k):
        o.update(k, updated_at=utc())

    def mo_lai(goc=gia.goc):
        t.sv.terminate()
        t.sv.wait()
        env = {**os.environ, 'CRM_DU_AN': thu_da, 'CRM_DB': t.db_path, 'CRM_PORT': str(t.port), 'CRM_HOST': '127.0.0.1', 'PYTHONUTF8': '1', 'PANCAKE_GOC': goc}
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

    def lay(doi_chieu=False, **k):
        cu = lan_cuoi()
        st, d = ql.post(G + '/ngay', doi_chieu=doi_chieu)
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
    k0 = t.khach(phone='0901000077')
    st, d = t.don(k0, xa=0, xit=0, dong=[dict(ma='goi', so_luong=1, **t.bt)] if getattr(t, 'bt', None) else [dict(ma='goi', so_luong=1)])
    ok('đơn nhập tay từ trước', st == 200, d)
    tay, tong_tay = t.sql('SELECT id,total FROM orders')[0]
    trung = don('0901000077', 0, [mon('goi', 1, tong_tay - 20000)], tao=-60 * 30)
    cu1 = don('0901000001', 3, tao=-60 * 24 * 5, status_history=[{'status': 3, 'updated_at': utc(-60 * 24 * 2)}])
    cu2 = don('0901000002', 2, tao=-60 * 24)
    for i in range(65):
        don(f'09020{i:05d}', 6, tao=-60 * 48 - i)
    st, d = ql.post(G + '/xem', shop='77', ngay=30)
    ok('xem trước: đủ đơn qua ba trang, có đối chiếu', st == 200 and d['tong'] == d['doc'] == 68 and d['lech'] == 0 and dict(d['tt']) == {'Chờ giao': 1, 'Giao thành công': 1, 'Đang giao': 1, 'Hủy đơn': 65} and len(d['mau']) == 5, d)
    ok('xem trước không ghi gì', t.sql('SELECT (SELECT COUNT(*) FROM orders)+(SELECT COUNT(*) FROM customers)+(SELECT COUNT(*) FROM sp_ngoai)')[0][0] == 2)
    ok('cửa hàng lạ, tiền lạ, số ngày lạ', all(ql.post(G + '/' + p, **b)[0] == 400 for p in ('xem', 'bat') for b in (dict(shop='99', ngay=1), dict(shop='78', ngay=1), dict(shop='77', ngay=999))))
    ok('chưa bật thì không lấy', ql.post(G + '/ngay')[0] == 400)
    n = lan_cuoi()
    ok('bật', ql.post(G + '/bat', shop='77', ngay=30)[0] == 200)
    r = cho(n)
    ok('lần đầu: lấy trọn 68 đơn', r[2:] == (68, 0, 0, ''), r)
    ok('đơn nhập tay từ trước: gắn vào, không thành hai đơn', crm(trung, 'id') == tay and t.sql('SELECT COUNT(*) FROM orders WHERE customer_id=?', k0)[0][0] == 1, crm(trung, 'id'))
    st, d = t.don(k0, m=ql)
    ok('đang nối thì không lên đơn trong CRM', st == 400 and 'POS Cake' in d['loi'] and ql.get('meta')[1]['don_ngoai'] == {'ma': 'pancake', 'ten': 'POS Cake'}, d)
    ok('đơn trước lúc bật: chỉ là lịch sử, không sinh việc', t.sql('SELECT COUNT(*),SUM(cu) FROM orders WHERE id<>?', tay)[0] == (67, 67) and t.sql('SELECT COUNT(*) FROM tasks WHERE customer_id<>?', k0)[0][0] == 0
       and t.tt(khach(cu1)) == 'Đang CSKH' and t.tt(khach(cu2)) == 'Đang giao hàng' and t.sql('SELECT MIN(trong_kho) FROM customers WHERE id<>?', k0)[0][0] == 1)
    doi(cu2, status=3)
    ok('đơn cũ giao xong: đổi trạng thái, vẫn không sinh việc', lay()[2:4] == (0, 1) and crm(cu2) == 'Giao thành công' and t.tt(khach(cu2)) == 'Đang CSKH' and t.viec(khach(cu2)) == [])

    # ---------- Đơn mới đi trọn vòng ----------
    a = don('+84 903.000.001', 0, [mon('goi', 2), mon('xa', 1, 50000), mon('LA1', 3, 0, is_bonus_product=True)], assigning_seller={'id': 'u-1', 'name': 'Người bán A'})
    r = lay()
    ca = khach(a)
    ok('đơn mới vào', r[2] == 1 and crm(a, 'status,cu,subtotal,discount,ship,total,so_luong,pay') == ('Chờ giao', 0, 250000, 10000, 30000, 270000, 6, 'COD'), (r, crm(a, 'status,cu,total,so_luong')))
    ok('hàng chưa khớp vẫn có tên trên đơn', 'Hàng LA1 x3' in crm(a, 'hang') and t.sql('SELECT ma,so_luong,gia FROM don_dong WHERE order_id=? ORDER BY id', crm(a, 'id')) == [('goi', 2, 100000), ('xa', 1, 50000)], crm(a, 'hang'))
    ok('chỉ có việc theo dõi giao, khách chưa giao cho ai', [v['kind'] for v in t.viec(ca)] == ['giao'] and t.tt(ca) == 'Đã chốt đơn' and t.xem(ca)['khach']['owner_id'] is None)
    ok('đơn tự vào không bị đếm là cuộc gọi', t.sql("SELECT COUNT(*) FROM activities WHERE type='lien_he' AND customer_id=?", ca)[0][0] == 0)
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
    ok('không sửa đơn Pancake trong CRM', st == 400 and 'POS Cake' in d['loi'], d)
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
    ok('giao xong: vào lịch CSKH, đơn chưa thu tiền', crm(a, 'status,paid_at') == ('Giao thành công', '') and t.tt(ca) == 'Giao hàng thành công' and len(t.viec(ca, 'cskh')) == so_moc, t.viec(ca))
    doi(a, status=16, status_history=a['status_history'] + [{'status': 16, 'updated_at': utc()}])
    lay()
    ok('đã thu tiền: không lặp lịch', crm(a, 'paid_at') != '' and len(t.viec(ca, 'cskh')) == so_moc)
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
    t.ghi(k2, 'Từ chối liên hệ', lost_reason='Khác')
    k3 = t.khach(phone='0904000003')
    t.ghi(k3, 'Từ chối liên hệ', lost_reason='Khác')
    ql.post('khach/xoa', id=k3)
    b1, b2, b3 = (don(f'090400000{i}', 3) for i in (1, 2, 3))
    che, che2, huy = don('0904***004'), don('098****5678'), don('', 6)
    la, xoa = don('0904000009', 999), don('0904000010', 7)
    r = lay()
    ok('một lượt nhiều kiểu đơn', r[2:5] == (3, 0, 3) and not r[5], r)
    ok('khớp khách có sẵn theo số', khach(b1) == k1 and len(t.viec(k1, 'cskh')) == so_moc and crm(b1, 'user_id') == t.id1)
    ok('khách từ chối: có đơn, không có lịch gọi', khach(b2) == k2 and t.viec(k2) == [] and t.tt(k2) == 'Từ chối liên hệ')
    ok('số từng từ chối rồi bị xóa: vẫn không gọi', t.viec(khach(b3)) == [] and t.xem(khach(b3))['khach']['dnc'] == 1)
    ok('số bị che, đơn lạ, đơn đã xóa: không tạo khách', all(crm(o) == [] for o in (che, che2, huy, la, xoa)))
    x = ql.get(G + '/can')[1]
    ok('danh sách cần xử lý', x['tong'] == 3 and {r['so'] for r in x['ds']} == {str(o['id']) for o in (che, che2, la)} and ql.get(G)[1]['so_can'] == 3, x)
    ok('nhập số thật: đơn vào', ql.post(G + '/xu_ly', shop='77', ma=str(che['system_id']), phone='12')[0] == 400 and ql.post(G + '/xu_ly', shop='77', ma=str(che['system_id']), phone='0904000004')[0] == 200 and crm(che) == 'Chờ giao')
    ok('bỏ qua đơn', ql.post(G + '/xu_ly', shop='77', ma=str(che2['system_id']), bo_qua=True)[0] == 200 and ql.post(G + '/xu_ly', shop='77', ma=str(che2['system_id']), bo_qua=True)[0] == 409)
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
    ok('VND100 nhân 100', pc.doc_don(o, 'VND100')['tong'] == n['tong'] * 100 and pc.doc_don(o, 'VND100')['dong'][0]['gia'] == 100 * n['dong'][0]['gia'])
    ok('trả trước đủ thì đã thu', pc.doc_don({**o, 'cod': 0, 'prepaid': 220000})['thu'] == n['tao'] and pc.doc_don({**o, 'cod': 0, 'prepaid': 220000})['pay'] == 'Chuyển khoản')
    ok('mọi trạng thái đều có chỗ', all(pc.doc_don({**o, 'status': s})['tt'] in ('Chờ giao', 'Đang giao', 'Giao thành công', 'Hủy đơn', 'Hoàn hàng') for s in (0, 17, 11, 12, 13, 20, 1, 8, 9, 2, 4, 3, 16, 5, 15, 6, 7)))
    luu = os.environ.pop('PANCAKE_GOC', None)
    for xau in ('http://10.0.0.5:1', 'https://127.0.0.1:1', 'http://127.0.0.1@la.vn', 'http://localhost:1', ''):
        os.environ['PANCAKE_GOC'] = xau
        ok('địa chỉ thử chỉ nhận chính máy này: ' + xau, pc.goc() == 'https://pos.pages.fm/api/v1')
    os.environ.pop('PANCAKE_GOC')
    if luu:
        os.environ['PANCAKE_GOC'] = luu

    # ---------- Tiền: mọi cách trả ----------
    def tien(**k):
        return pc.doc_don({**o, 'total_price': 200000, 'total_discount': 10000, 'shipping_fee': 30000, 'cod': 0, 'prepaid': 0, **k})
    n = tien(surcharge=15000, cod=235000)
    ok('phụ thu cộng vào tổng', (n['ship'], n['tong'], n['lech']) == (45000, 235000, False), n)
    n = tien(cod=230000)
    ok('giá đã trừ giảm: nhận ra, tổng không trừ hai lần', (n['tien_hang'], n['giam'], n['tong'], n['lech']) == (210000, 10000, 230000, False), n)
    n = tien(prepaid=220000, charged_by_vnpay=220000)
    ok('VNPay không tính hai lần', n['thu'] and n['tong'] == 220000 and not n['lech'] and n['pay'] == 'Chuyển khoản', n)
    n = tien(charged_by_qrpay=220000)
    ok('QR nằm ngoài tiền trả trước vẫn tính là đã trả', n['thu'] and not n['lech'], n)
    n = tien(prepaid=220000, charged_by_qrpay=220000)
    ok('QR nằm trong tiền trả trước không tính hai lần', n['thu'] and not n['lech'], n)
    n = tien(prepaid=100000, cod=120000)
    ok('trả trước một phần: chưa coi là đã thu', not n['thu'] and n['pay'] == 'COD' and not n['lech'], n)
    ok('tiền không khớp thì báo', tien(cod=999000)['lech'])
    ok('miễn phí giao', tien(is_free_shipping=True, cod=190000)['tong'] == 190000)

    # ---------- Các lỗi đã soát ----------
    la_tien = don('0908000001', order_currency='USD')
    p1 = don('0908000002', 2, [mon('goi'), mon('xa', 1, 0, is_bonus_product=True)], page_id='p1', partner={'extend_code': 'VD9', 'partner_name': 'GHTK', 'first_undeliverable_at': utc(), 'count_of_delivery': 2})
    p2 = don('0908000003', 4, page_id='p2')
    goc = don('0908000004', 3)
    gia.bien_the = [{'id': f'v-ao-{i}', 'product_id': 'p-ao', 'retail_price': 250000, 'fields': [{'name': 'Màu', 'value': m}, {'name': 'Size', 'value': s}], 'product': {'name': 'Áo thử', 'display_id': 'AO1'}}
                    for i, (m, s) in enumerate((('đỏ đô', 'xl'), ('Đỏ  Đô', 'M'), ('xanh', 'm')))]
    gia.nguoi = [{'user': {'id': 'u-2', 'name': 'sale2'}}]
    ao = don('0908000005', 0, [mon('ao', 2, 250000)], assigning_seller={'id': 'u-2', 'name': 'sale2'})
    ao['items'][0].update(variation_id='v-ao-1', product_id='p-ao')
    ao['items'][0]['variation_info'].update(name='Áo thử', display_id='AO1-M', fields=[{'name': 'Màu', 'value': 'ĐỎ ĐÔ'}, {'name': 'Size', 'value': 'm'}])
    r = lay(doi_chieu=True)
    ok('lượt đối chiếu chạy xong', r[2] == 4 and r[4] == 1 and not r[5], r)
    x = ql.get(G + '/can')[1]
    ok('đơn tính bằng tiền lạ: không vào, nói rõ', crm(la_tien) == [] and [(e['so'], 'USD' in e['loi']) for e in x['ds']] == [(str(la_tien['id']), True)], x)
    ok('quà tặng, đơn vị vận chuyển, giao hụt', t.sql('SELECT ma,tang FROM don_dong WHERE order_id=? ORDER BY id', crm(p1, 'id')) == [('goi', 0), ('xa', 1)]
       and crm(p1, 'status,van_chuyen,ma_vd,reason') == ('Đang giao', 'GHTK', 'VD9', 'Giao chưa được, đã thử 2 lần'), crm(p1, 'status,van_chuyen,ma_vd,reason'))
    ok('đang hoàn về vẫn là đang giao, có ghi chú', crm(p2, 'status,reason') == ('Đang giao', 'Đang hoàn về'), crm(p2, 'status,reason'))
    ok('tách cửa hàng theo Page, lọc được', (crm(p1, 'cua_hang'), crm(p2, 'cua_hang')) == ('Page Một', 'Page Hai') and ql.get('don', cua_hang='Page Hai')[1]['tong'] == 1 and ql.get('meta')[1]['cua_hang'] == ['Page Hai', 'Page Một'])
    ok('tìm đơn bằng mã POS Cake, mã vận đơn', all([e['id'] for e in ql.get('don', q=q)[1]['ds']] == [crm(p1, 'id')] for q in (str(p1['id']), 'VD9')))
    sp = t.sql("SELECT ten,gia,mau_sac,size FROM san_pham WHERE ma='AO1'")
    ok('sản phẩm tự vào danh mục, màu và size gộp cách viết', sp and sp[0][:2] == ('Áo thử', 250000) and json.loads(sp[0][2]) == ['Đỏ đô', 'Xanh'] and json.loads(sp[0][3]) == ['XL', 'M'], sp)
    ok('dòng hàng đúng mã, màu, size', t.sql('SELECT ma,mau_sac,size,so_luong,gia FROM don_dong WHERE order_id=?', crm(ao, 'id')) == [('AO1', 'Đỏ đô', 'M', 2, 250000)], t.sql('SELECT ma,mau_sac,size,so_luong,gia FROM don_dong WHERE order_id=?', crm(ao, 'id')))
    ok('nhân viên trùng tên tự nối', crm(ao, 'user_id') == t.id2)

    def ngay_lech():
        return [e for e in ql.get(G)[1]['doi']['ds'] if (e['so_pos'], e['tien_pos']) != (e['so_crm'], e['tien_crm'])]
    ds = ql.get(G)[1]['doi']['ds']
    ok('đối chiếu 7 ngày: khớp cả số đơn và tiền', len(ds) == 7 and sum(e['so_pos'] for e in ds) == 3 and ngay_lech() == [], ds)
    t.sql('UPDATE orders SET total=total+5000 WHERE id=?', crm(cu2, 'id'))
    lay(doi_chieu=True)
    ok('lệch tiền thì hiện đúng một ngày', len(ngay_lech()) == 1 and ngay_lech()[0]['tien_crm'] - ngay_lech()[0]['tien_pos'] == 5000, ngay_lech())
    t.sql('UPDATE orders SET total=total-5000 WHERE id=?', crm(cu2, 'id'))
    doi_h = don('0908000004', 0)
    gia.tra_hang = [{'id': 1, 'order': {'id': doi_h['id'], 'system_id': doi_h['system_id']}, 'order_to_returned': {'id': goc['id'], 'system_id': goc['system_id']}}]
    muon = don('0908000005', 0)
    lay()
    ok('đơn đổi: gắn đơn gốc, không tính lần mua', crm(doi_h, 'loai,goc_id') == ('Đổi', crm(goc, 'id')), crm(doi_h, 'loai,goc_id'))
    gia.tra_hang.append({'id': 2, 'order': {'system_id': muon['system_id']}, 'order_to_returned': {'system_id': ao['system_id']}})
    lay()
    ok('phiếu đổi tới sau đơn vẫn sửa lại được', crm(muon, 'loai,goc_id') == ('Đổi', crm(ao, 'id')), crm(muon, 'loai,goc_id'))
    so_don, ma_cu = t.sql('SELECT COUNT(*) FROM orders')[0][0], crm(p1, 'id')
    doi(p1, id=99001)
    lay()
    ok('đổi mã đơn ở POS Cake: vẫn là một đơn', crm(p1, 'id') == ma_cu and t.sql('SELECT COUNT(*) FROM orders')[0][0] == so_don)
    doi(p2, status=7)
    lay()
    ok('đơn bị xóa ở POS Cake: lượt mỗi phút hủy theo ngay, ghi rõ vì sao', crm(p2, 'status,reason') == ('Hủy đơn', 'Đã xóa ở POS Cake'), crm(p2, 'status,reason'))
    doi(p2, status=2)
    lay()
    ok('khôi phục đơn ở POS Cake: đơn sống lại', crm(p2, 'status,closed_at') == ('Đang giao', ''), crm(p2, 'status,closed_at'))
    doi(p2, status=7)
    lay(doi_chieu=True)
    ok('đơn bị xóa: lượt đêm cũng hủy', crm(p2) == 'Hủy đơn')
    ok('bỏ qua đơn tiền lạ', ql.post(G + '/xu_ly', shop='77', ma=str(la_tien['system_id']), bo_qua=True)[0] == 200)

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
    ok('đứt mạng ở trang 4: báo lỗi, thử lại vài lần, không dời mốc', 'POS Cake' in r[5] and lan['n'] == 4 and moc()['moc'] == truoc and 0 < r[2] < 70, (r, lan, moc()['moc'] - truoc))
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
       == sum(o['_tong'] for o in gia.don if o not in (che2, huy, xoa, la_tien)), 'tổng tiền lệch')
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
