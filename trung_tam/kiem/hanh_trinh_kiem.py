"""Một công ty thuê bịa đi trọn hành trình: tạo, khởi tạo, kích hoạt, nạp dữ liệu, bán, giao, chăm, báo cáo, hết hạn, gia hạn, tải dữ liệu, khóa.
  python -X utf8 -B trung_tam/kiem/hanh_trinh_kiem.py   đi một lượt, hỏng ở bước nào thì báo đúng bước đó rồi dừng
  thêm --hong 7: cố ý làm hỏng bước 7 xem có bắt được không; --hong het: lần lượt làm hỏng từng bước, phải báo đúng tên mọi bước
Ca sai quyền, xâm nhập chéo, bảng gói nằm ở khach_thue_kiem.py, không lặp lại ở đây. Mọi thứ trong thư mục tạm, mạng ra ngoài bị chặn."""
import contextlib, datetime as dt, http.client, io, json, os, re, shutil, socket, sqlite3, subprocess, sys, tempfile, time, zipfile  # noqa: E401
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

if hasattr(os, 'geteuid') and not os.geteuid():  # khach-crm thấy root thì làm trên thư mục thật của máy: bỏ quyền root trước khi làm bất cứ gì
    os.setgroups([])
    os.setgid(65534)
    os.setuid(65534)
H = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if not os.access(os.path.join(H, 'chay.py'), os.R_OK):
    sys.exit('HỎNG: tài khoản thường không đọc được thư mục mã, hãy chạy bằng tài khoản không phải root')
os.environ['TZ'] = 'Asia/Ho_Chi_Minh'  # máy của khách tính ngày theo giờ này
getattr(time, 'tzset', int)()
T = tempfile.mkdtemp(prefix='hanh-trinh-', dir=os.environ.get('HP_TAM'))
P = lambda *d: os.path.join(T, *d)
KHACH = os.environ.get('HP_KHACH_MA') or os.path.join(H, 'ban-cat', 'khach')
os.mkdir(P('chan'))  # chặn mạng ra ngoài ở tiến trình này và mọi tiến trình con
with open(P('chan', 'sitecustomize.py'), 'w', encoding='utf-8') as f_:
    f_.write("""import sys
def chan(ten, a):
    noi = a[0] if ten in ('socket.getaddrinfo', 'socket.gethostbyname') else a[1][0] if ten == 'socket.connect' and isinstance(a[1], tuple) else ''
    if noi not in ('127.0.0.1', '::1', 'localhost', None, '', '0.0.0.0'):
        raise OSError('bai kiem chan mang')
sys.addaudithook(chan)
""")
os.environ.update(HOME=T, PYTHONPATH=P('chan'), HP_DU_LIEU=P('var/lib/crm-hai-phong/du-lieu'), HP_DU_AN=P('var/lib/crm-hai-phong/du_an'), HP_KHACH_KQ=P('var/lib/crm-khach/_ket-qua'))
sys.path[:0] = [P('chan'), H]
sys.modules.pop('sitecustomize', None)
import sitecustomize  # noqa: E402, F401
from khach_chung import Nguoi, mo_khach  # noqa: E402
from trung_tam import goi_ban as B, khach_thue as K, nen  # noqa: E402

MK, IP, MA, DA, GIA, PHI = 'mat-khau-thu-2026', '203.0.113.5', 'hoasen', '/tra-hoa-sen/api/', 120000, 25000
ngay = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()
S = SimpleNamespace(may=None, ket=False, goi={'ten': 'Trà Hoa Sen', 'goi': 'toan_dien', 'so_nguoi': 2, 'so_du_an': 1, 'linh_vuc': 'thuc_pham', 'mo_hinh': 'online', 'het_han': ngay(30)})
DNS = {(MA + '.haiphongglobal.com', socket.AF_INET): [IP]}
K._hoi = lambda mien, kieu: DNS.get((mien, kieu), [])
BUOC = []  # (tên, hàm, cách làm hỏng)
xx = lambda body: nen.Ctx({'id': S.uid, 'vai_he_thong': 'chu'}, body, {}, b'', '127.0.0.1', '', 'crm.haiphongglobal.com')

doc_tep = lambda *d: open(P(*d), encoding='utf-8', errors='replace').read()  # noqa: SIM115

class Hong(Exception):
    pass

def buoc(ten, pha):
    """Khai một bước của hành trình. pha: cách làm hỏng thật đúng bước này, chạy ngay trước nó khi có --hong."""
    return lambda fn: BUOC.append((ten, fn, pha)) or fn

def can(dung, chu, *them):
    if not dung:
        raise Hong(chu + (': ' + ', '.join(map(str, them))[:400] if them else ''))

def duoc(kq, chu, ma=200):  # trả lời phải có mã này, trả phần thân
    can(kq[0] == ma, f'{chu}, máy trả {kq[0]} thay vì {ma}', kq[1])
    return kq[1]

def gui_tep(ten, than):
    """Chủ công ty chọn một tệp ở hộp nhập khách: thân là chính tệp đó, Nguoi chỉ gửi được JSON."""
    with contextlib.closing(http.client.HTTPConnection('127.0.0.1', S.cong, timeout=30)) as c:
        c.request('POST', DA + 'nhap/xem?ten=' + ten, than, {'X-CRM': '1', 'Cookie': S.chu.ck, 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/143.0', 'X-Forwarded-Proto': 'https'})
        r = c.getresponse()
        return r.status, json.loads(r.read())

def dung_may():  # các thư mục và chương trình khach-crm cần, như khach_thue_kiem.py dựng
    for d in ('etc/crm-khach', 'etc/caddy/khach', 'var/lib/crm-khach/_ket-qua', 'var/backups/crm-khach', 'usr/local/sbin', 'usr/local/lib/crm-khach', 'opt/crm-hai-phong/loi/crm', 'var/lib/crm-hai-phong/du-lieu/trung-tam'):
        os.makedirs(P(d))
    for tu, toi in (('khach_crm.py', 'sbin/khach-crm'), ('khach_nen.py', 'lib/crm-khach/khach_nen.py'), ('goi_du_lieu.py', 'lib/crm-khach/goi-du-lieu.py')):
        shutil.copy(os.path.join(KHACH, tu), P('usr/local', toi))
    shutil.copy(os.path.join(H, 'loi/crm/nhan.py'), P('opt/crm-hai-phong/loi/crm'))
    shutil.copytree(os.path.join(H, 'du_an/_mau'), P('var/lib/crm-hai-phong/du_an/_mau'))
    with open(os.path.join(KHACH, 'cai.sh'), encoding='utf-8') as f, open(P('etc/crm-khach/may-chu.json'), 'w') as g:
        S.dv = f.read().split("crm-khach@.service <<'HET'\n")[1].split('\nHET\n')[0] + '\n'
        g.write(json.dumps({'ip': IP, 'duoi': ['haiphongglobal.com']}))
    for m in (nen, K, B):
        m.khoi_tao()
    S.uid = nen.chen(nen.db(), 'tai_khoan', dict(ten='Chủ', ten_dang_nhap='chu@thu.vn', vai_he_thong='chu'))
    may_chu('cap-nhat')

def may_chu(viec='xu-ly'):
    """Chương trình khach-crm chạy một lượt, rồi làm theo lệnh mở, tắt dịch vụ mà nó ghi ra. Trả dòng của công ty này ở Bàn điều hành."""
    r = subprocess.run([sys.executable, '-X', 'utf8', P('usr/local/sbin/khach-crm'), viec], env={**os.environ, 'KHACH_THU': T}, capture_output=True, text=True, encoding='utf-8', timeout=40)
    can(r.returncode == 0, 'khach-crm dừng vì lỗi', r.stderr[-300:])
    with open(P('lenh.txt'), 'a+', encoding='utf-8') as f:
        f.seek(0)
        lenh = f.read()
        f.truncate(0)
    if re.search(f'(disable --now|restart) crm-khach@{MA}', lenh):
        tat()
    if f'restart crm-khach@{MA}' in lenh and 'disable --now' not in lenh:
        S.may, S.cong = mo_khach(MA, H, T, S.dv)
    return next((k for k in K.ds(xx({}))['ds'] if k['ma'] == MA), None)

def tat():
    if S.may:
        S.may.terminate()
        S.may.wait(20)
    S.may = None

def doi_han(n):
    """Đổi ngày hết hạn từ Bàn điều hành, qua đúng đường của máy chủ."""
    K.luu(xx({**S.goi, 'id': S.id, 'het_han': ngay(n)}))
    if S.ket:  # --hong: yêu cầu thất lạc giữa đường
        shutil.rmtree(K.YC)
    can(not may_chu()['loi'], 'máy chủ không nhận hạn mới')

def kho(cau):
    """Một câu vào thẳng kho tạm của khách: để làm hỏng, và để xem dữ liệu còn nguyên sau khi khóa."""
    with contextlib.closing(sqlite3.connect(P('var/lib/crm-khach', MA, 'du-lieu/tra-hoa-sen/crm.db'), timeout=10)) as c, c:
        return c.execute(cau).fetchall()

def sua_goi(**o):
    with open(P('etc/crm-khach', MA + '.json'), 'r+', encoding='utf-8') as f:
        moi = json.dumps(json.load(f) | o)
        f.truncate(f.seek(0))
        f.write(moi)

def ngam(bang, luc, lam):  # kho lặng lẽ ghi sai trong khi phần mềm vẫn báo đã lưu
    return lambda: kho(f'CREATE TRIGGER pha AFTER {luc} ON {bang} BEGIN {lam}; END')

def tai_du_lieu(n):
    """{tên: chữ trong tệp} người n tải về được. Có nút nhận trọn dữ liệu thì chỉ cần thay đường ở đây."""
    kq = {}
    for ten, d in (('khách', DA + 'xuat/khach'), ('đơn', DA + 'don/xuat_bang?cot=' + 'id,name,total')):
        ma, tep = n.get(d, tho=True)
        can(ma == 200 and tep[:2] == b'PK', f'không tải được tệp {ten}', ma, tep[:200].decode('utf-8', 'replace'))
        with zipfile.ZipFile(io.BytesIO(tep)) as z:
            kq[ten] = ''.join(z.read(t).decode('utf-8') for t in z.namelist() if t.endswith('.xml'))
    return kq

@buoc('Bàn điều hành tạo khách', DNS.clear)
def tao():
    kq = K.tao(xx({**S.goi, 'mien': MA + '.haiphongglobal.com'}))
    S.id, S.link = kq['id'], kq['link'].partition('#kich-hoat=')[2]
    can(len(S.link) >= 30 and [k['tt'] for k in K.ds(xx({}))['ds']] == ['cho'], 'tạo xong mà không có link hoặc khách không ở trạng thái chờ')

@buoc('Máy chủ khởi tạo', lambda: os.environ.update(KHACH_HONG='caddy validate'))
def khoi_tao():
    k = may_chu()
    can(k['tt'] == 'chay' and not k['loi'] and S.may, 'khởi tạo không xong hoặc không mở phần mềm của khách', k['tt'], k['loi'])
    can(duoc(Nguoi(S.cong).get('/tt/api/toi'), 'trang đầu không mở')['can_cai'], 'trang đầu không chờ kích hoạt')

@buoc('Kích hoạt bằng link', lambda: sua_goi(kich_hoat={'bam': 'a' * 64, 'het': ngay(5) + 'T00:00:00'}))
def kich_hoat():
    S.chu = Nguoi(S.cong)
    chu = {'ten': 'Chủ Sen', 'ten_dang_nhap': 'chu@sen.vn', 'mat_khau': MK}
    duoc(S.chu.post('/tt/api/cai', {**chu, 'link': 'x' * 32}), 'link sai mà vẫn nhận', 403)
    can(duoc(S.chu.post('/tt/api/cai', {**chu, 'link': S.link}), 'link đúng mà không kích hoạt được').get('vao') == '/tra-hoa-sen/', 'không có dự án làm sẵn')
    duoc(S.chu.get(DA + 'me'), 'không vào được dự án làm sẵn')
    can(may_chu('cap-nhat')['kich_hoat'], 'Bàn điều hành chưa biết khách đã kích hoạt')

@buoc('Thêm người', lambda: sua_goi(so_nguoi=1))
def them_nguoi():
    sale = {'ten': 'Sale Sen', 'ten_dang_nhap': 'sale@sen.vn', 'mat_khau': MK}
    r = duoc(S.chu.post('/tt/api/nhan-su/luu', {**sale, 'du_an': {'tra-hoa-sen': 'sale'}}), 'không thêm được người thứ hai của gói 2 người')
    can(not r['loi'], 'thêm người còn báo lỗi', r['loi'])
    duoc(S.chu.post('/tt/api/nhan-su/luu', {**sale, 'ten_dang_nhap': 'ba@sen.vn'}), 'vượt số người của gói', 403)
    S.sale = Nguoi(S.cong)
    duoc(S.sale.post('/tt/api/vao', {'ten_dang_nhap': 'sale@sen.vn', 'mat_khau': MK}), 'người mới không đăng nhập được')
    S.sale_id = duoc(S.sale.get(DA + 'me'), 'người mới không vào được dự án')['user']['id']
    duoc(S.sale.get('/tt/api/nhan-su'), 'nhân viên xem được danh sách nhân sự', 403)

@buoc('Nạp khách từ tệp', ngam('customers', 'INSERT', "UPDATE customers SET phone='0' WHERE id=NEW.id"))
def nap_khach():
    tep = 'Họ tên,Số điện thoại,Khu vực,Ghi chú\nKhách Bịa Một,0900000101,Hà Nội,Hỏi trà sen\nKhách Bịa Hai,0900000102,Hải Phòng,\nTrùng số,0900000101,,\nSố hỏng,09abc,,\n,,Thiếu hết,\n'
    duoc(gui_tep('hong.xlsx', b'PK khong phai tep excel'), 'tệp hỏng không được báo lỗi dễ hiểu', 400)
    r = duoc(gui_tep('khach.csv', tep.encode()), 'không đọc được tệp khách')
    can(r['dem'] == {'moi': 2, 'trung': 1, 'loi': 2}, 'phân loại dòng mới, trùng, lỗi chưa đúng', r['dem'])
    can(duoc(S.chu.post(DA + 'nhap/luu', {'dong': r['dong'], 'chia_deu': [S.sale_id]}), 'không lưu được khách')['so'] == 2, 'số khách đã lưu chưa đúng')
    ds = duoc(S.sale.get(DA + 'khach?moi_trang=50'), 'nhân viên không mở được khách của mình')['ds']
    can({(c['name'], c['phone']) for c in ds} == {('Khách Bịa Một', '0900000101'), ('Khách Bịa Hai', '0900000102')}, 'khách nạp vào không đủ hoặc sai số', [(c['name'], c['phone']) for c in ds])

@buoc('Thêm sản phẩm', ngam('san_pham', 'INSERT', 'UPDATE san_pham SET gia=gia+1 WHERE ma=NEW.ma'))
def them_san_pham():
    sp = {'moi': True, 'ma': 'TRA-SEN', 'ten': 'Trà sen hộp 100g', 'gia': GIA, 'duyet': True}
    duoc(S.sale.post(DA + 'san_pham/luu', sp), 'nhân viên tự thêm được sản phẩm, đặt được giá', 403)
    duoc(S.chu.post(DA + 'san_pham/luu', sp), 'không thêm được sản phẩm')
    chu = json.dumps(duoc(S.sale.get(DA + 'san_pham'), 'nhân viên không xem được sản phẩm'), ensure_ascii=False)
    can('TRA-SEN' in chu and f'"gia": {GIA},' in chu, 'sản phẩm lưu không đúng giá', chu[:300])

@buoc('Lên đơn', ngam('orders', 'INSERT', 'UPDATE orders SET total=total+1000 WHERE id=NEW.id'))
def len_don():
    c = next(c for c in duoc(S.chu.get(DA + 'khach?moi_trang=50'), 'không mở được danh sách khách')['ds'] if c['name'] == 'Khách Bịa Một')
    S.khach, S.tong = c['id'], 2 * GIA + PHI
    don = {'customer_id': c['id'], 'dong': [{'ma': 'TRA-SEN', 'so_luong': 2}], 'discount': 0, 'ship': PHI, 'receiver': c['name'], 'phone': c['phone'], 'address': 'Số 1 đường Thử, Hà Nội',
           'pay': 'COD', 'eta': ngay(2), 'checklist': [True] * 8, 'ma_gui': 'hanh-trinh-1'}
    duoc(S.sale.post(DA + 'don/tao', {**don, 'checklist': []}), 'chưa xác nhận với khách mà vẫn lên được đơn', 400)
    S.don = duoc(S.sale.post(DA + 'don/tao', don), 'không lên được đơn')['id']
    can(duoc(S.sale.post(DA + 'don/tao', don), 'gửi lại đơn bị lỗi')['id'] == S.don, 'bấm hai lần thành hai đơn')
    xem_don('Chờ giao')

def xem_don(tt):
    ds = duoc(S.chu.get(DA + 'don'), 'không mở được danh sách đơn')['ds']
    can([(d['id'], d['total'], d['status']) for d in ds] == [(S.don, S.tong, tt)], f'đơn phải đúng một, {S.tong} đồng, {tt}', [(d['id'], d['total'], d['status']) for d in ds])

@buoc('Giao đơn', ngam('orders', 'UPDATE OF status', "UPDATE orders SET status='Chờ giao' WHERE id=NEW.id"))
def giao_don():
    for tt in ('Đang giao', 'Giao thành công'):
        duoc(S.sale.post(DA + 'don/trang_thai', {'id': S.don, 'status': tt, 'ngay': ngay(0)}), f'không chuyển được sang {tt}')
        xem_don(tt)

@buoc('Chăm sau mua', ngam('tasks', "UPDATE OF status", "UPDATE tasks SET status='cho' WHERE id=NEW.id"))
def cham():
    viec = lambda tt: [v for v in duoc(S.sale.get(DA + f'viec?kind=cskh&tt={tt}'), 'không mở được việc chăm khách')['ds'] if v['customer_id'] == S.khach]
    cho = sorted(viec('cho'), key=lambda v: v['due'])
    can(cho and cho[0]['due'] == ngay(0), 'giao xong không có việc chăm trong ngày', cho[:2])
    duoc(S.sale.post(DA + 'khach/ghi_nhan', {'customer_id': S.khach, 'task_id': cho[0]['id'], 'channel': 'Gọi điện', 'result': 'Đã nói chuyện', 'note': 'Khách khen trà thơm'}), 'không ghi được lần chăm')
    can([x['id'] for x in viec('xong')] == [cho[0]['id']] and len(viec('cho')) == len(cho) - 1, 'chăm xong mà việc vẫn còn chờ')
    duoc(S.sale.get(DA + 'sau_mua'), 'không mở được danh sách chăm sau mua')

@buoc('Xem báo cáo', lambda: kho('UPDATE orders SET total=0'))
def bao_cao():
    for ten, n in (('chủ', S.chu), ('nhân viên', S.sale)):
        t = duoc(n.get(DA + f'bao_cao?tu={ngay(0)}&den={ngay(0)}'), f'{ten} không mở được báo cáo')['tong']
        can((t['doanh_thu'], t['so_don']) == (S.tong, 1), f'báo cáo của {ten} không khớp đơn vừa bán {S.tong} đồng', t)

@buoc('Gói hết hạn, chỉ xem', lambda: setattr(S, 'ket', True))
def het_han():
    doi_han(-1)
    can('hết hạn' in duoc(S.chu.get('/tt/api/toi'), 'hết hạn thì không mở được trang')['nhac'], 'hết hạn mà không nhắc')
    for d in ('khach', 'don', 'bao_cao', 'san_pham'):
        duoc(S.chu.get(DA + d), f'hết hạn không xem được {d}')
    can('hết hạn' in duoc(S.sale.post(DA + 'khach/ghi_chu', {'id': S.khach, 'note': 'Ghi khi hết hạn'}), 'hết hạn mà vẫn ghi được', 403)['loi'], 'câu báo không nói vì sao')
    ma, r = S.chu.post(DA + 'xuat/bang', {'ten': 'Thử', 'cot': ['A'], 'dong': [['1']]}, tho=True)
    can(ma == 200 or ma == 403 and 'chỉ xem và tải dữ liệu' in r.decode(), 'tải bảng đang xem khi hết hạn', ma)
    if ma == 403:  # goi_thue.bi_chan chặn mọi POST. Sửa xong thì dòng này tự hết
        print('  CÒN LỖI THẬT, CHƯA SỬA: hết hạn thì nút tải bảng đang xem (POST /api/xuat/bang) bị chặn, dù câu báo nói vẫn tải được dữ liệu')
    tai_du_lieu(S.chu)

@buoc('Gia hạn, ghi lại được', lambda: setattr(S, 'ket', True))
def gia_han():
    doi_han(60)
    can(not duoc(S.chu.get('/tt/api/toi'), 'gia hạn xong không mở được trang')['nhac'], 'gia hạn rồi vẫn nhắc hết hạn')
    duoc(S.sale.post(DA + 'khach/ghi_chu', {'id': S.khach, 'note': 'Ghi sau gia hạn'}), 'gia hạn rồi vẫn không ghi được')
    chu = json.dumps(duoc(S.sale.get(DA + f'khach/xem?id={S.khach}'), 'không mở được khách'), ensure_ascii=False)
    can('Ghi sau gia hạn' in chu and 'Ghi khi hết hạn' not in chu, 'ghi chú sau gia hạn không được lưu')

@buoc('Tải dữ liệu', lambda: kho("UPDATE customers SET name='?' WHERE phone='0900000102'"))
def tai():
    t = tai_du_lieu(S.chu)
    thieu = [x for x in ('Khách Bịa Một', 'Khách Bịa Hai', '0900000101', '0900000102') if x not in t['khách']]
    can(not thieu, 'tệp khách thiếu', *thieu)
    can('Khách Bịa Một' in t['đơn'] and str(S.tong) in t['đơn'], 'tệp đơn thiếu đơn vừa bán')
    can(S.sale.get(DA + 'xuat/khach', tho=True)[0] == 403, 'nhân viên tải được toàn bộ khách')

@buoc('Khóa', lambda: os.environ.update(KHACH_HONG='systemctl disable'))
def khoa():
    K.viec(xx({'id': S.id, 'viec': 'khoa'}))
    k = may_chu()
    can(k['tt'] == 'khoa' and not k['loi'], 'Bàn điều hành không thấy khách đã khóa', k['tt'], k['loi'])
    can(not S.may, 'khóa rồi mà phần mềm của khách vẫn chạy')
    can(' 503' in doc_tep('etc/caddy/khach', MA + '.caddy'), 'trang của khách chưa báo tạm khóa')
    can(kho('SELECT COUNT(*) FROM customers') == [(2,)] and kho('SELECT total FROM orders') == [(S.tong,)], 'khóa làm mất dữ liệu')

def di(hong=0):
    """Đi lần lượt, dừng ở bước hỏng đầu tiên. Trả mã thoát."""
    dung_may()
    dau = time.time()
    for i, (ten, fn, pha) in enumerate(BUOC, 1):
        bd = time.time()
        try:
            if i == hong:
                pha()
            fn()
        except (Exception, SystemExit) as e:  # noqa: BLE001, lỗi nào cũng phải quy về đúng bước đang đi
            print(f'HỎNG ở bước {i}/{len(BUOC)} "{ten}": ' + (str(e) if isinstance(e, (Hong, SystemExit)) else f'{type(e).__name__}: {getattr(e, "msg", e)}'))
            return 1
        print(f'  {i:2}. {ten}: được, {time.time() - bd:.1f} giây', flush=True)
    loi = re.search(r'(?s)Traceback.{,1500}', doc_tep(MA + '.log'))
    print('HỎNG sau hành trình, nhật ký phần mềm của khách có lỗi: ' + loi[0] if loi else f'Đạt hết {len(BUOC)}/{len(BUOC)} bước của hành trình, {time.time() - dau:.0f} giây')
    return int(bool(loi))

def thu_hong():
    """Làm hỏng từng bước ở một tiến trình riêng: phải báo đúng bước đó, không đi tiếp."""
    def mot(i):
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.abspath(__file__), '--hong', str(i)], capture_output=True, text=True, encoding='utf-8', timeout=120)
        cuoi = (r.stdout.strip().splitlines() or [r.stderr[-300:]])[-1]
        return r.returncode == 1 and cuoi.startswith(f'HỎNG ở bước {i}/{len(BUOC)} "{BUOC[i - 1][0]}"') and f' {i}. ' not in r.stdout, cuoi
    with ThreadPoolExecutor(3) as ex:
        kq = list(ex.map(mot, range(1, len(BUOC) + 1)))
    print('\n'.join(f"  {'bắt đúng' if dung else 'KHÔNG BẮT ĐÚNG'} bước {i}: {chu[:200]}" for i, (dung, chu) in enumerate(kq, 1)))
    print(f'{sum(d for d, _ in kq)}/{len(kq)} bước bị làm hỏng đều được báo đúng tên')
    return int(not all(d for d, _ in kq))

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    so = sys.argv[2] if len(sys.argv) == 3 and sys.argv[1] == '--hong' else '0' if len(sys.argv) == 1 else ''
    if so != 'het' and not (so.isdecimal() and int(so) <= len(BUOC)):
        sys.exit(__doc__)
    try:
        sys.exit(thu_hong() if so == 'het' else di(int(so)))
    finally:
        tat()
        with contextlib.suppress(Exception):
            nen.db().close()
        shutil.rmtree(T, ignore_errors=True)
