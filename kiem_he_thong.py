"""Mở cả hệ thống trên BẢN SAO dữ liệu rồi đối chiếu số trước và sau. Không đụng du-lieu/ thật, không in tên khách.
Chạy: python -X utf8 -B kiem_he_thong.py [thư mục tạm] [--giu]   (--giu: để máy chủ mở, ghi cookie vào <tạm>/cookie.txt)"""
import http.client, json, os, re, secrets, sqlite3, subprocess, sys, tempfile, time
H = os.path.dirname(os.path.abspath(__file__))
giu = '--giu' in sys.argv
o = [a for a in sys.argv[1:] if not a.startswith('--')]
T = o[0] if o else tempfile.mkdtemp(prefix='hp-he-')
PORT = 8706
kq = [0, 0]


def kt(ten, dung, them=''):
    kq[not dung] += 1
    print(('  đạt  ' if dung else '  HỎNG ') + ten, '' if dung else str(them)[:400])


def so(p, *cau):
    c = sqlite3.connect('file:' + p.replace('\\', '/') + '?mode=ro', uri=True)
    try: return [c.execute(q).fetchone()[0] for q in cau]
    finally: c.close()


CHUNG = ('SELECT COUNT(*) FROM customers', 'SELECT COUNT(*) FROM orders', 'SELECT COALESCE(SUM(total),0) FROM orders')
truoc = {}
for ma in ('an-cung', 'msmile'):
    d = os.path.join(T, ma); os.makedirs(d, exist_ok=True)
    a = sqlite3.connect('file:' + os.path.join(H, 'du-lieu', ma, 'crm.db').replace('\\', '/') + '?mode=ro', uri=True); b = sqlite3.connect(os.path.join(d, 'crm.db'))
    a.backup(b); a.close(); b.close(); truoc[ma] = so(os.path.join(d, 'crm.db'), *CHUNG)
bang_cu = so(os.path.join(T, 'msmile', 'crm.db'), "SELECT SUM(doanh_thu) FROM ds_dong WHERE ngay BETWEEN '2026-11-01' AND '2026-11-26' AND (chot=1 OR doi=1)")[0]

log = open(os.path.join(T, 'may.log'), 'w', encoding='utf-8')
p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(H, 'chay.py')], cwd=H, stdout=log, stderr=log, env={**os.environ, 'HP_PORT': str(PORT), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': T, 'HP_TB_NHIP': '2'})


class Nguoi:
    ck = ''

    def goi(self, m, d, b=None):
        c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=60)
        c.request(m, d, json.dumps(b) if b is not None else None, {'X-CRM': '1', 'Cookie': self.ck, 'Content-Type': 'application/json'})
        r = c.getresponse(); t = r.read(); x = r.headers.get_all('Set-Cookie')
        if x: self.ck = '; '.join(i.split(';')[0] for i in x)  # cookie phiên và cookie nhận ra máy
        try: return r.status, json.loads(t)
        except ValueError: return r.status, t.decode('utf-8', 'replace')


try:
    chu, la = Nguoi(), Nguoi()
    for _ in range(100):
        try: la.goi('GET', '/tt/api/toi'); break
        except OSError: time.sleep(.1)
    kt('Tạo Chủ hệ thống', chu.goi('POST', '/tt/api/cai', {'ten': 'Quản trị thử', 'ten_dang_nhap': 'quantri@thu.vn', 'mat_khau': secrets.token_urlsafe(16)})[0] == 200)
    t0 = time.time()
    while time.time() - t0 < 60:
        ds = {d['ma']: d for d in chu.goi('GET', '/tt/api/tong-quan')[1]['ds']}
        if len(ds) >= 3 and all(d['trang_thai'] == 'chay' for d in ds.values()): break
        time.sleep(.3)
    kt('Mọi dự án đều mở được', {'an-cung', 'msmile', 'thezela'} <= set(ds) and all(d['trang_thai'] == 'chay' for d in ds.values()), {k: d['trang_thai'] for k, d in ds.items()})
    print(f'  Mở và chuyển dữ liệu: {time.time() - t0:.1f} giây')
    for ma in truoc:
        kt(f'{ma}: khách, đơn, tổng tiền giữ nguyên {truoc[ma]}', so(os.path.join(T, ma, 'crm.db'), *CHUNG) == truoc[ma], so(os.path.join(T, ma, 'crm.db'), *CHUNG))
    toi = chu.goi('GET', '/tt/api/toi')[1]['user']['id']
    kt('Chưa được thêm thì không vào được', chu.goi('GET', '/msmile/api/me')[0] == 403)
    for ma in truoc: kt(f'Thêm tôi vào {ma}', (r := chu.goi('POST', '/tt/api/nhan-su/du-an', {'id': toi, 'ma': ma, 'vai_tro': 'quanly'}))[0] == 200, r)
    kt('Ô chuyển dự án có đủ hai dự án', sorted(d['ma'] for d in chu.goi('GET', '/tt/api/cua-toi')[1]['ds']) == ['an-cung', 'msmile'])
    k = 'tu=2026-12-01&den=2026-12-24'
    bc = chu.goi('GET', '/an-cung/api/bao_cao?' + k)[1]['tong']['doanh_thu']
    for _ in range(40):  # Trung tâm cộng dần ở nền: chờ tới khi đủ số, quá 10 giây vẫn lệch thì phép dưới báo hỏng
        tq = {d['ma']: d for d in chu.goi('GET', '/tt/api/tong-quan?' + k)[1]['ds']}
        if tq['an-cung']['ky']['doanh_so'] == bc and sum(tq['an-cung']['ngay'].get('doanh_so', [0])): break
        time.sleep(.25)
    kt(f'An Cung: Trung tâm khớp màn Báo cáo ({bc:,})', tq['an-cung']['ky']['doanh_so'] == bc, tq['an-cung']['ky'])
    for _ in range(40):  # từ 27/11 số lấy từ POS Cake (tinh_tu trong du_an.json), ngày trước đó vẫn là bảng Doanh số cũ
        ms = next(d for d in chu.goi('GET', '/tt/api/tong-quan?tu=2026-11-01&den=2026-11-26')[1]['ds'] if d['ma'] == 'msmile')['ky']
        if ms['doanh_so'] == bang_cu: break
        time.sleep(.25)
    kt(f'Msmile: Trung tâm khớp bảng Doanh số cũ trước ngày lấy số từ POS ({bang_cu:,})', ms['doanh_so'] == bang_cu, ms)
    for ma in truoc:
        h = chu.goi('GET', f'/{ma}/')[1]
        kt(f'{ma}: trang mở đúng dự án', f'data-goc="/{ma}"' in h and 'data-ten=' in h)
        cham = []
        for u in ('meta', 'khach', 'don', 'viec', 'viec/dem', 'nhan_vien', 'san_pham', 'dashboard?' + k, 'bao_cao?' + k):
            t = time.time(); m = chu.goi('GET', f'/{ma}/api/{u}')
            if m[0] != 200: kt(f'{ma} {u}', False, m)
            cham.append((round((time.time() - t) * 1000), u.split('?')[0]))
        print(f'  {ma}: chậm nhất', sorted(cham)[-3:], 'ms')
    tt_db = os.path.join(T, 'trung-tam', 'crm.db')
    for _ in range(100):
        if so(tt_db, "SELECT COUNT(*) FROM tb_du_an WHERE nhan<>'{}'")[0] >= 3: break
        time.sleep(.3)
    kt('Dự án nào cũng gửi được tin lên chuông', so(tt_db, "SELECT COUNT(*) FROM tb_du_an WHERE nhan<>'{}'")[0] >= 3)
    s = Nguoi(); mk = secrets.token_urlsafe(12)
    r = chu.goi('POST', '/tt/api/nhan-su/luu', {'ten': 'Sale thử', 'ten_dang_nhap': 'salethu@thu.vn', 'mat_khau': mk, 'vai_he_thong': 'thanh_vien'})
    i = r[1].get('id'); r2 = chu.goi('POST', '/tt/api/nhan-su/du-an', {'id': i, 'ma': 'msmile', 'vai_tro': 'sale'})
    kt('Thêm nhân viên chỉ vào Msmile', r[0] == r2[0] == 200, (r, r2))
    s.goi('POST', '/tt/api/vao', {'ten_dang_nhap': 'salethu@thu.vn', 'mat_khau': mk})
    kt('Nhân viên vào được Msmile, không vào được An Cung, không xem Tổng quan', [s.goi('GET', u)[0] for u in ('/msmile/api/me', '/an-cung/api/khach', '/tt/api/tong-quan')] == [200, 403, 403])
    kt('Nhân viên không xem được chi phí quảng cáo', s.goi('GET', '/msmile/api/ads/phan_tich')[0] == 403)
    kt('Khách kho không lộ cho nhân viên mới', s.goi('GET', '/msmile/api/khach')[1].get('tong') == 0, s.goi('GET', '/msmile/api/khach')[1].get('tong'))
    chu.goi('POST', '/tt/api/nhan-su/khoa', {'id': i})
    kt('Khóa người thì mất quyền ngay', s.goi('GET', '/msmile/api/me')[0] == 401)
    log.flush(); t = open(os.path.join(T, 'may.log'), encoding='utf-8').read()
    kt('Máy chủ không báo lỗi', 'Traceback' not in t, t[-600:])
    print(f'{kq[0]}/{sum(kq)} đạt. Thư mục: {T}')
    if giu:
        open(os.path.join(T, 'cookie.txt'), 'w').write(chu.ck); print('Đang giữ máy chủ', flush=True); p.wait()
finally:
    p.terminate()
    try: p.wait(10)
    except subprocess.TimeoutExpired: p.kill()
sys.exit(bool(kq[1]))
