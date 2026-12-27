"""Kiểm khách thuê từ đầu tới cuối: Bàn điều hành gửi yêu cầu, chương trình máy chủ kiểm lại và khởi tạo, hai công ty chạy riêng, thử xâm nhập chéo.
Chạy: python -X utf8 -B trung_tam/kiem/khach_thue_kiem.py. Mọi thứ nằm trong thư mục tạm; lệnh hệ thống của khach-crm chỉ được ghi lại."""
import datetime as dt
import http.client
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time

H = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = tempfile.mkdtemp(prefix='khach-', dir=os.environ.get('HP_TAM'))
P = lambda *d: os.path.join(T, *d)
KHACH = os.environ.get('HP_KHACH_MA') or os.path.join(H, 'ban-cat', 'khach')
os.environ.update(HP_DU_LIEU=P('var/lib/crm-hai-phong/du-lieu'), HP_DU_AN=P('var/lib/crm-hai-phong/du_an'), HP_KHACH_KQ=P('var/lib/crm-khach/_ket-qua'))
sys.path.insert(0, H)
from trung_tam import khach_thue as K, nen  # noqa: E402

hong, so, MK = 0, 0, 'mat-khau-thu-2026'  # chỉ dùng trong thư mục tạm


def kt(ten, dung, them=''):
    global hong, so
    so += 1
    hong += not dung
    if not dung:
        print('  HỎNG ', ten, str(them)[:400])


def loi_cua(fn, *a):
    try:
        fn(*a)
        return ''
    except nen.Loi as e:
        return e.msg


def crm(*lenh, **mt):
    r = subprocess.run([sys.executable, '-X', 'utf8', P('usr/local/sbin/khach-crm'), *lenh], env={**os.environ, 'KHACH_THU': T, **mt}, capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


def lenh_moi():
    f = P('lenh.txt')
    s = open(f, encoding='utf-8').read() if os.path.exists(f) else ''
    open(f, 'w').close()
    return s


class Nguoi:
    def __init__(self, cong):
        self.cong, self.ck = cong, ''

    def goi(self, m, d, b=None, tho=False, **h):
        c = http.client.HTTPConnection('127.0.0.1', self.cong, timeout=60)
        c.request(m, d, json.dumps(b or {}) if m == 'POST' else None, {'X-CRM': '1', 'Cookie': self.ck, 'X-Forwarded-For': '203.0.113.9', 'X-Forwarded-Proto': 'https', **h})
        r = c.getresponse()
        chu = r.read()
        for v in r.headers.get_all('Set-Cookie') or []:
            if re.match(r'hp\d*=', v):
                self.ck = v.split(';')[0]
        self.mime = r.headers.get('Content-Type') or ''
        c.close()
        return (r.status, chu) if tho else (r.status, json.loads(chu))

    get = lambda s, d, **k: s.goi('GET', d, **k)
    post = lambda s, d, b=None, **k: s.goi('POST', d, b, **k)


def mo_khach(ma):
    """Chạy đúng như crm-khach@.service: biến môi trường lấy từ tệp dịch vụ và tệp khach-crm vừa ghi."""
    mt = {k: v for k, v in os.environ.items() if not k.startswith(('HP_', 'CRM_'))}
    dv = DV.replace('%i', ma)
    for dong in re.findall(r'(?m)^Environment=(.*)$', dv):
        mt |= {k: (T + v if v.startswith('/') else v) for k, v in (x.split('=', 1) for x in dong.split())}
    with socket.socket() as s:  # cổng 88xx trên máy phát triển có thể đang bận
        s.bind(('127.0.0.1', 0))
        cong = s.getsockname()[1]
    mt['HP_PORT'] = str(cong)
    if os.name == 'nt':
        del mt['TZ']  # Windows đọc tên múi giờ này thành UTC
    f = open(P(ma + '.log'), 'wb')
    p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(H, 'chay.py')], cwd=H, env=mt, stdout=f, stderr=f)
    n = Nguoi(cong)
    for _ in range(200):
        try:
            if n.get('/healthz')[1].get('khach') == ma:
                return p, cong
        except (OSError, http.client.HTTPException, ValueError):
            pass
        time.sleep(.1)
    raise SystemExit(f'Khách {ma} không mở được: ' + open(P(ma + '.log'), encoding='utf-8', errors='replace').read()[-1500:])


def dat_goi(ma, **o):
    f = P('etc/crm-khach', ma + '.json')
    g = json.load(open(f, encoding='utf-8')) | o
    open(f + '.m', 'w', encoding='utf-8').write(json.dumps(g))
    os.replace(f + '.m', f)
    return g


def xx(body, **q):
    x = nen.Ctx({'id': uid, 'vai_he_thong': 'chu'}, body, q, b'', '127.0.0.1', '', 'crm.haiphongglobal.com')
    return x


for d in ('etc/crm-khach', 'etc/caddy/khach', 'var/lib/crm-khach/_ket-qua', 'var/backups/crm-khach', 'usr/local/sbin', 'usr/local/lib/crm-khach', 'opt/crm-hai-phong/loi/crm', 'var/lib/crm-hai-phong/du-lieu/trung-tam'):
    os.makedirs(P(d))
shutil.copy(os.path.join(KHACH, 'khach_crm.py'), P('usr/local/sbin/khach-crm'))
shutil.copy(os.path.join(KHACH, 'goi_du_lieu.py'), P('usr/local/lib/crm-khach/goi-du-lieu.py'))
DV = open(os.path.join(KHACH, 'cai.sh'), encoding='utf-8').read().split("crm-khach@.service <<'HET'\n")[1].split('\nHET\n')[0] + '\n'
shutil.copy(os.path.join(H, 'loi/crm/nhan.py'), P('opt/crm-hai-phong/loi/crm'))
shutil.copytree(os.path.join(H, 'du_an', '_mau'), P('var/lib/crm-hai-phong/du_an/_mau'))
nen.khoi_tao()
K.khoi_tao()
uid = nen.chen(nen.db(), 'tai_khoan', dict(ten='Chủ', ten_dang_nhap='chu@thu.vn', vai_he_thong='chu'))
het = (dt.date.today() + dt.timedelta(days=30)).isoformat()
MOI = {'mien': 'hoasen.haiphongglobal.com', 'ten': 'Trà Hoa Sen', 'goi': 'thang', 'so_nguoi': 2, 'het_han': het}
IP = '203.0.113.5'

# ---------- Bàn điều hành, tên miền ----------
kt('Mọi đường của Bàn điều hành chỉ mở cho Chủ hệ thống', all(r[1] == ('chu',) and not r[3] for (m, d), r in nen.ROUTES.items() if d.startswith('/tt/api/khach-thue')) and sum(d.startswith('/tt/api/khach-thue') for _, d in nen.ROUTES) == 6)
kt('Chưa cài trên máy chủ thì không khởi tạo được', 'chưa cài' in loi_cua(K.tao, xx(MOI)) and not K.ds(xx({}))['san_sang'])
open(P('etc/crm-khach/may-chu.json'), 'w').write(json.dumps({'ip': IP, 'duoi': ['haiphongglobal.com']}))
kt('Ghi tình trạng máy chủ', crm('cap-nhat')[0] == 0 and K.ds(xx({}))['san_sang'], crm('cap-nhat'))
DNS = {}
K._hoi = lambda mien, kieu: DNS.get((mien, kieu), [])
b = K.kiem_mien(xx({}), MOI['mien'])
kt('Chưa có bản ghi: báo rõ cần trỏ về đâu', b[0]['dat'] and b[1]['dat'] is False and IP in b[1]['chu'] and b[2]['dat'] is None, b)
DNS[MOI['mien'], socket.AF_INET] = ['198.51.100.7']
kt('Trỏ sai máy: không cho khởi tạo', '198.51.100.7' in loi_cua(K.tao, xx(MOI)))
DNS[MOI['mien'], socket.AF_INET] = [IP, '198.51.100.7']
kt('Còn bản ghi cũ: không cho khởi tạo', '198.51.100.7' in loi_cua(K.tao, xx(MOI)))
DNS[MOI['mien'], socket.AF_INET], DNS[MOI['mien'], socket.AF_INET6] = [IP], ['2001:db8::1']
kt('Còn bản ghi IPv6 cũ: không cho khởi tạo', '2001:db8::1' in loi_cua(K.tao, xx(MOI)))
DNS.clear()
for m in ('hoasen', 'senvang'):
    DNS[f'{m}.haiphongglobal.com', socket.AF_INET] = [IP]
for m in ('crm.haiphongglobal.com', 'www.haiphongglobal.com', 'haiphongglobal.com', 'a.b.haiphongglobal.com', 'x.evil.com', 'hoasen.haiphongglobal.com.evil.com', '../a.haiphongglobal.com', 'Hoa Sen.haiphongglobal.com', '-a.haiphongglobal.com', 'a--b.haiphongglobal.com', '1a.haiphongglobal.com', '', None):
    kt(f'Tên miền không nhận: {m}', bool(loi_cua(K.tach_mien, m)))
for t in ("A'B", 'A"B', 'A`B', 'A\\B', '<b>AB', '${x}', 'A{B}', 'A\nB', 'A/B', ' ', 'A', 'A' * 41):
    kt(f'Tên công ty không nhận: {t[:12]!r}', bool(loi_cua(K._doc_goi, {**MOI, 'ten': t})) or K._doc_goi({**MOI, 'ten': t})['ten'] == 'A' * 40)
for o in ({'so_nguoi': 0}, {'so_nguoi': 501}, {'so_nguoi': True}, {'so_nguoi': '5'}, {'goi': 'x'}, {'het_han': 'mai'}, {'het_han': '2099-01-01'}):
    kt(f'Gói không nhận: {o}', bool(loi_cua(K._doc_goi, {**MOI, **o})))
kq = K.tao(xx(MOI))
LINK = kq['link'].partition('#kich-hoat=')[2]
yc = [os.path.join(K.YC, t) for t in os.listdir(K.YC)]
kt('Yêu cầu không chứa link thật', len(yc) == 1 and LINK not in open(yc[0], encoding='utf-8').read() and len(LINK) >= 30)
kt('Link không nằm trong dữ liệu và nhật ký', not any(LINK in ''.join(map(str, r)) for t in ('khach_thue', 'nhat_ky') for r in nen.db().execute(f'SELECT * FROM {t}')))
kt('Trùng tên miền thì báo', 'đã có khách' in loi_cua(K.tao, xx(MOI)))
kt('Đang chờ thì không nhận việc khác', 'chờ xong' in loi_cua(K.viec, xx({'id': kq['id'], 'viec': 'khoa'})) and K.ds(xx({}))['ds'][0]['tt'] == 'cho')

# ---------- Chương trình máy chủ ----------
lenh_moi()
r = crm('xu-ly', KHACH_HONG='caddy validate')
k = K.ds(xx({}))['ds'][0]
kt('Hỏng giữa chừng: báo rõ, dừng dịch vụ, bỏ khai báo web', k['tt'] == 'hong' and k['loi'] and not os.listdir(P('etc/caddy/khach')) and 'disable --now crm-khach@hoasen' in lenh_moi(), (r, k))
kq = K.viec(xx({'id': k['id'], 'viec': 'lam_lai'}))
LINK = kq['link'].partition('#kich-hoat=')[2]
r = crm('xu-ly')
k, l = K.ds(xx({}))['ds'][0], lenh_moi()
kt('Khởi tạo lại được', k['tt'] == 'chay' and not k['cho'] and not k['loi'], (r, k))
kt('Mỗi khách một tài khoản hệ thống, một dịch vụ', 'useradd --system --user-group --no-create-home' in l and 'nologin kh-hoasen' in l and 'systemctl enable crm-khach@hoasen' in l and 'chown -R kh-hoasen:kh-hoasen' in l, l)
kt('Khai báo web được thử trước khi nạp', l.index('caddy validate') < l.index('reload caddy-crm'))
web = open(P('etc/caddy/khach/hoasen.caddy'), encoding='utf-8').read()
kt('Khai báo web đúng tên miền, đúng cổng', web.startswith('hoasen.haiphongglobal.com {') and 'reverse_proxy 127.0.0.1:8801' in web and web.count('{') == web.count('}'), web)
kt('Có bản sao lưu ngay khi khởi tạo', len(os.listdir(P('var/backups/crm-khach/hoasen'))) == 1 and k['sao_luc'])
k2 = K.tao(xx({**MOI, 'mien': 'senvang.haiphongglobal.com', 'ten': 'Sen Vàng', 'so_nguoi': 5}))
LINK2 = k2['link'].partition('#kich-hoat=')[2]
r = crm('xu-ly')
kt('Khách thứ hai dùng cổng khác', '8802' in open(P('etc/crm-khach/senvang.env')).read(), r)


def gui(*ds):
    """Đặt các yêu cầu giả như thể CRM đã bị chiếm, chạy một lần. Trả (chữ in ra, tệp còn sót)."""
    for i, o in enumerate(ds):
        yc = f'20260101000000-{i:08x}'
        y = {'yc': yc, 'viec': 'tao', 'ma': f'xau{i}', 'ten': 'Xấu', 'mien': f'xau{i}.haiphongglobal.com', 'goi': 'thang', 'so_nguoi': 3, 'het_han': het, 'bam': 'a' * 64, 'bam_het': het + 'T00:00:00', **o}
        open(os.path.join(K.YC, yc + '.json'), 'w', encoding='utf-8').write(json.dumps(y))
    return crm('xu-ly')[1], os.listdir(K.YC)


GIA = ({'ma': '../../etc'}, {'ma': 'a;reboot'}, {'ma': 'root'}, {'ma': 'crm'}, {'ma': ['x']}, {'ten': 'x}\nabc.com {'}, {'ten': '$(id)'}, {'mien': 'xau.evil.com'}, {'mien': 'xau8.haiphongglobal.com {'}, {'mien': 'hoasen.haiphongglobal.com'},
       {'viec': 'xoa'}, {'so_nguoi': 10**9}, {'goi': 1}, {'bam': 'x'}, {'het_han': "2027-01-01'"}, {'yc': '../x'}, {'viec': 'sua'}, {'viec': 'khoa'})
ra, con = gui(*GIA)
kt(f'Máy chủ từ chối cả {len(GIA)} yêu cầu giả', ' xong' not in ra and not con and sorted(os.listdir(P('etc/crm-khach'))) == ['hoasen.env', 'hoasen.json', 'may-chu.json', 'senvang.env', 'senvang.json']
   and len(os.listdir(P('etc/caddy/khach'))) == 2 and len(ra.strip().splitlines()) == len(GIA), ra)
lenh_moi()
ra, _ = gui({'ma': 'hoasen', 'ten': 'Cướp', 'mien': 'hoasen.haiphongglobal.com'})
kt('Không ghi đè được khách đã có bằng lệnh khởi tạo', 'đã khởi tạo' in ra and json.load(open(P('etc/crm-khach/hoasen.json'), encoding='utf-8'))['ten'] == 'Trà Hoa Sen' and 'disable' not in lenh_moi(), ra)
open(os.path.join(K.YC, '20260101000000-0123abcd.json'), 'w').write('{' * 9000)
kt('Tệp yêu cầu quá lớn, hỏng: bỏ qua, không kẹt', crm('xu-ly')[0] == 0 and not os.listdir(K.YC))
os.environ['KHACH_RAM'] = '120'
ra, _ = gui({})
del os.environ['KHACH_RAM']
kt('Máy chủ thiếu bộ nhớ thì không nhận thêm khách', 'bộ nhớ' in ra and not os.path.exists(P('etc/crm-khach/xau0.json')), ra)
kt('Yêu cầu thất lạc: chờ 5 phút rồi cho gửi lại', 'chờ xong' in loi_cua(K.viec, xx({'id': k['id'], 'viec': 'sao'})))
nen.db().execute("UPDATE khach_thue SET yc_luc='2026-01-01 00:00:00'")
duoc = {'luc', 'yc', 'trang_thai', 'loi', 'kich_hoat', 'sao_luc', 'nguoi', 'byte', 'ram'}
kt('Kết quả trả về chỉ có số đếm', all(set(json.load(open(os.path.join(K.KQ, t), encoding='utf-8'))) <= duoc for t in ('hoasen.json', 'senvang.json')))
dv = DV
kt('Dịch vụ khách: khóa quyền, không thấy kho công ty', all(x in dv for x in ('User=kh-%i', 'NoNewPrivileges=yes', 'ProtectSystem=strict', 'ReadWritePaths=/var/lib/crm-khach/%i\n', '-/var/lib/crm-hai-phong', '-/var/backups', 'MemoryMax=400M', 'CapabilityBoundingSet=\n')))

# ---------- Hai công ty chạy thật ----------
may = []
try:
    pa, ca = mo_khach('hoasen')
    may.append(pa)
    pb, cb = mo_khach('senvang')
    may.append(pb)
    a, b_, la = Nguoi(ca), Nguoi(cb), Nguoi(ca)
    t = la.get('/tt/api/toi')[1]
    kt('Trang đầu của khách: mang tên khách, chờ kích hoạt', t['cong_ty'] == 'Trà Hoa Sen' and t['khach'] and t['can_cai'], t)
    chu = {'ten': 'Chủ Sen', 'ten_dang_nhap': 'chu@sen.vn', 'mat_khau': MK}
    kt('Không có link thì không tạo được Chủ', la.post('/tt/api/cai', chu)[0] == 403 and la.post('/tt/api/cai', chu, Host='localhost')[0] == 403)
    kt('Link sai, link của công ty khác: từ chối', all(la.post('/tt/api/cai', {**chu, 'link': x})[0] == 403 for x in ('a' * 32, LINK2, '', None, 5, ['x'], json.load(open(P('etc/crm-khach/hoasen.json'), encoding='utf-8'))['kich_hoat']['bam'])))
    giu = dat_goi('hoasen')['kich_hoat']
    dat_goi('hoasen', kich_hoat={**giu, 'het': '2020-01-01T00:00:00'})
    kt('Link quá hạn: từ chối', la.post('/tt/api/cai', {**chu, 'link': LINK})[0] == 403)
    dat_goi('hoasen', kich_hoat=giu)
    r = a.post('/tt/api/cai', {**chu, 'link': LINK})
    kt('Đúng link: chủ công ty tự tạo tài khoản', r[0] == 200 and a.get('/tt/api/toi')[1]['user']['vai'] == 'chu', r)
    kt('Link chỉ dùng một lần', la.post('/tt/api/cai', {**chu, 'ten_dang_nhap': 'khac@sen.vn', 'link': LINK})[0] == 403)
    b_.post('/tt/api/cai', {**chu, 'ten_dang_nhap': 'chu@vang.vn', 'link': LINK2})
    kt('Công ty thứ hai kích hoạt được', b_.get('/tt/api/toi')[1]['user'] is not None)

    # Xâm nhập chéo
    cheo = Nguoi(cb)
    cheo.ck = a.ck.replace(f'hp{ca}=', f'hp{cb}=')
    kt('Cookie công ty A không vào được công ty B', cheo.get('/tt/api/cua-toi')[0] == 401)
    kt('Tài khoản công ty A không đăng nhập được B', Nguoi(cb).post('/tt/api/vao', {'ten_dang_nhap': 'chu@sen.vn', 'mat_khau': MK})[0] != 200)
    kt('Danh sách người của B không có người của A', [n['ten_dang_nhap'] for n in b_.get('/tt/api/nhan-su')[1]['tk']] == ['chu@vang.vn'] if 'tk' in b_.get('/tt/api/nhan-su')[1] else 'chu@sen.vn' not in json.dumps(b_.get('/tt/api/nhan-su')[1]))
    q = a.get('/tt/api/toi')[1]['user']['quyen']
    kt('Khách không có màn nội bộ của đơn vị vận hành', not {'khach-thue', 'so-loi', 'suc-khoe'} & set(q) and 'du-an' in q, q)
    for d in ('/tt/api/khach-thue', '/tt/api/golive', '/tt/api/so-loi', '/tt/api/suc-khoe', '/tt/api/hieu-nang', '/tt/api/sao-luu', '/tt/api/khach-thue/kiem'):
        kt(f'Khách gọi thẳng {d}: không có', a.get(d)[0] == 404)
    kt('Khách gửi lệnh khởi tạo: không có', a.post('/tt/api/khach-thue/tao', MOI)[0] == 404 and a.post('/tt/api/khach-thue/viec', {'id': 1, 'viec': 'khoa'})[0] == 404)

    # Thương hiệu
    trang = a.get('/', tho=True)[1].decode()
    goi_ = [d for d in re.findall(r'(?:src|href)="(/tt/[^"]+)"', trang)]
    noi = {'/': trang} | {d: a.get(d, tho=True)[1].decode('utf-8', 'ignore') for d in goi_ if '.png' not in d}
    noi |= {d: a.get(d, tho=True)[1].decode() for d in set(re.findall(r'/tt/goi/[\w.-]+\.(?:js|css)', ''.join(noi.values())))}
    lo = [(d, re.findall(r'.{30}Hải Phong.{20}', x)[:2]) for d, x in noi.items() if 'Hải Phong' in x]
    kt(f'{len(noi)} tệp giao diện không còn tên đơn vị vận hành', not lo and len(noi) > 6, lo)
    kt('Tên khách có ở tiêu đề', '<title>CRM Trà Hoa Sen' in trang)
    lg = a.get('/tt/img/logo-trang.png', tho=True)
    kt('Logo vẽ theo tên khách', a.mime == 'image/svg+xml' and 'Trà Hoa Sen' in lg[1].decode())
    kt('Bản chính giữ nguyên tên, logo', K.tep.nhan.doi('Hải Phong Global') == 'Hải Phong Global' and K.tep.nhan.anh('logo.png') is None)

    # Số người theo gói
    n1 = a.post('/tt/api/nhan-su/luu', {'ten': 'Một', 'ten_dang_nhap': 'mot@sen.vn', 'mat_khau': MK})
    n2 = a.post('/tt/api/nhan-su/luu', {'ten': 'Hai', 'ten_dang_nhap': 'hai@sen.vn', 'mat_khau': MK})
    kt('Gói 2 người: thêm được một, người thứ ba bị chặn', n1[0] == 200 and n2[0] == 403 and 'đã đủ' in n2[1]['loi'], (n1, n2))
    a.post('/tt/api/nhan-su/khoa', {'id': n1[1]['id']})
    n2 = a.post('/tt/api/nhan-su/luu', {'ten': 'Hai', 'ten_dang_nhap': 'hai@sen.vn', 'mat_khau': MK})
    kt('Khóa một người thì thêm được người khác, mở lại người cũ bị chặn', n2[0] == 200 and a.post('/tt/api/nhan-su/mo', {'id': n1[1]['id']})[0] == 403, n2)
    dat_goi('hoasen', so_nguoi=3)
    kt('Nâng gói có hiệu lực ngay', a.post('/tt/api/nhan-su/mo', {'id': n1[1]['id']})[0] == 200)

    # Dự án của khách
    i_chu = a.get('/tt/api/toi')[1]['user']['id']
    r = a.post('/tt/api/du-an/tao', {'ma': 'cua-hang', 'ten': 'Cửa hàng Sen', 'quan_ly': i_chu, 'don_vi': 'hộp', 'san_pham': [], 'combo': [], 'truong': [], 'moc_follow': [{'n': 1, 'ten': 'Gọi lại'}], 'moc_cskh': [{'n': 3, 'ten': 'Hỏi thăm'}], 'nguon': ['Facebook'], 'ly_do': ['Giá cao']})
    kt('Khách tự tạo dự án bán lẻ', r[0] == 200, r)
    da = a.get('/cua-hang/', tho=True)
    kt('Trang dự án mang tên khách', da[0] == 200 and 'Hải Phong' not in da[1].decode() and a.get('/cua-hang/api/me')[0] == 200, da[0])
    kt('Người ngoài, công ty khác không vào được dự án', la.get('/cua-hang/api/me')[0] == 401 and b_.get('/cua-hang/api/me')[0] in (403, 404))

    # Hết hạn
    ngay = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()
    dat_goi('hoasen', het_han=ngay(3))
    nv = Nguoi(ca)
    nv.post('/tt/api/vao', {'ten_dang_nhap': 'hai@sen.vn', 'mat_khau': MK})
    kt('Còn 3 ngày: nhắc chủ, không nhắc nhân viên', 'còn 3 ngày' in a.get('/tt/api/toi')[1]['nhac'] and not nv.get('/tt/api/toi')[1]['nhac'], a.get('/tt/api/toi')[1]['nhac'])
    dat_goi('hoasen', het_han=ngay(0))
    kt('Ngày cuối vẫn dùng bình thường', a.post('/tt/api/nhan-su/luu', {'id': n2[1]['id'], 'ten': 'Hai B', 'ten_dang_nhap': 'hai@sen.vn'})[0] == 200)
    dat_goi('hoasen', het_han=ngay(-1))
    kt('Quá hạn: xem được, không ghi được, cả trong dự án', a.get('/tt/api/nhan-su')[0] == 200 and a.get('/cua-hang/api/me')[0] == 200 and a.post('/tt/api/nhan-su/luu', {'ten': 'Ba', 'ten_dang_nhap': 'ba@sen.vn', 'mat_khau': MK})[0] == 403
       and a.post('/cua-hang/api/khach', {'name': 'x'})[0] == 403 and 'hết hạn' in nv.get('/tt/api/toi')[1]['nhac'])
    kt('Quá hạn vẫn đăng nhập được', Nguoi(ca).post('/tt/api/vao', {'ten_dang_nhap': 'chu@sen.vn', 'mat_khau': MK})[0] == 200)
    kt('Công ty kia không bị ảnh hưởng', b_.post('/tt/api/nhan-su/luu', {'ten': 'Bê', 'ten_dang_nhap': 'be@vang.vn', 'mat_khau': MK})[0] == 200)
    open(P('etc/crm-khach/hoasen.json'), 'a').write('hỏng')
    kt('Tệp gói hỏng: chỉ xem, không mở toang', a.post('/tt/api/nhan-su/luu', {'ten': 'Ba', 'ten_dang_nhap': 'ba@sen.vn', 'mat_khau': MK})[0] == 403 and a.get('/tt/api/toi')[0] == 200)
    s = open(P('etc/crm-khach/hoasen.json'), encoding='utf-8', errors='ignore').read().rpartition('}')[0] + '}'
    open(P('etc/crm-khach/hoasen.json'), 'w', encoding='utf-8').write(s)

    # Gia hạn từ Bàn điều hành, sao lưu lúc đang chạy
    r = K.luu(xx({'id': k['id'], **{c: MOI[c] for c in ('ten', 'goi')}, 'so_nguoi': 8, 'het_han': ngay(60)}))
    lenh_moi()
    ra = crm('xu-ly')
    kt('Gia hạn từ Bàn điều hành: dùng tiếp ngay, không mở lại', a.post('/tt/api/nhan-su/luu', {'ten': 'Ba', 'ten_dang_nhap': 'ba@sen.vn', 'mat_khau': MK})[0] == 200 and 'restart' not in lenh_moi(), ra)
    crm('cap-nhat')
    x1 = next(x for x in K.ds(xx({}))['ds'] if x['ma'] == 'hoasen')
    kt('Bàn điều hành đếm đúng số người, biết đã kích hoạt', x1['nguoi'] == 4 and x1['kich_hoat'], x1)
    kt('Đã kích hoạt thì không cấp lại link', 'đã kích hoạt' in loi_cua(K.link_moi, xx({'id': k['id']})))
    K.viec(xx({'id': k['id'], 'viec': 'sao'}))
    ra = crm('xu-ly')
    g = P('var/backups/crm-khach/hoasen', os.listdir(P('var/backups/crm-khach/hoasen'))[0])
    with tarfile.open(g) as tg:
        ten = tg.getnames()
        tg.extractall(P('tra'), filter='data')
    c = sqlite3.connect(P('tra/du-lieu/trung-tam/crm.db'))
    kt('Bản sao lưu đủ và mở lại được', c.execute('SELECT COUNT(*) FROM tai_khoan').fetchone()[0] == 4 and 'du-lieu/cua-hang/crm.db' in ten and 'du_an/cua-hang/du_an.json' in ten and ten[-1] == 'KIEM.json' and not any(t.endswith(('-wal', '-shm', '.log')) for t in ten), (ra, ten[:9]))
    c.close()
    kt('Bản sao của A không lẫn dữ liệu của B', 'vang.vn'.encode() not in open(P('tra/du-lieu/trung-tam/crm.db'), 'rb').read())

    # Khóa, mở, lên bản mới
    K.viec(xx({'id': k['id'], 'viec': 'khoa'}))
    lenh_moi()
    crm('xu-ly')
    l = lenh_moi()
    kt('Khóa: dừng dịch vụ, trang báo tạm khóa', 'disable --now crm-khach@hoasen' in l and ' 503' in open(P('etc/caddy/khach/hoasen.caddy'), encoding='utf-8').read() and 'reverse_proxy' in open(P('etc/caddy/khach/senvang.caddy'), encoding='utf-8').read(), l)
    ra = crm('mo-lai')
    l = lenh_moi()
    kt('Lên bản mới: mở lại khách đang chạy, bỏ qua khách đang khóa', ra[0] == 0 and 'restart crm-khach@senvang' in l and 'crm-khach@hoasen' not in l.replace('show -P MemoryCurrent crm-khach@hoasen', ''), (ra, l))
    K.viec(xx({'id': k['id'], 'viec': 'mo'}))
    crm('xu-ly')
    kt('Mở lại được', 'reverse_proxy' in open(P('etc/caddy/khach/hoasen.caddy'), encoding='utf-8').read() and K.ds(xx({}))['ds'][0]['tt'] == 'chay')
    kt('Nhật ký có đủ việc đã làm', {'Khởi tạo khách thuê', 'Khóa khách thuê', 'Mở lại khách thuê', 'Sửa khách thuê', 'Sao lưu khách thuê'} <= {r[0] for r in nen.db().execute('SELECT viec FROM nhat_ky')})
    vet = [f for f in ('hoasen.log', 'senvang.log') if 'Traceback' in open(P(f), encoding='utf-8', errors='replace').read()]
    kt('Không có lỗi trong nhật ký chạy', not vet, open(P(vet[0]), encoding='utf-8', errors='replace').read()[-900:] if vet else '')
finally:
    for p in may:
        p.terminate()
    for p in may:
        p.wait(20)
    nen.db().close()
    time.sleep(.5)
    shutil.rmtree(T, ignore_errors=True)
print(f'{so - hong}/{so} đạt' if hong else f'Đạt hết {so} phép kiểm khách thuê')
raise SystemExit(bool(hong))
