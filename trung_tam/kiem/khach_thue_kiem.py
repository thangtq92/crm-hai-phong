"""Kiểm khách thuê từ đầu tới cuối: Bàn điều hành gửi yêu cầu, chương trình máy chủ kiểm lại và khởi tạo, hai công ty chạy riêng, thử xâm nhập chéo.
Chạy: python -X utf8 -B trung_tam/kiem/khach_thue_kiem.py. Mọi thứ nằm trong thư mục tạm; lệnh hệ thống của khach-crm chỉ được ghi lại."""
import datetime as dt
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
from khach_chung import Nguoi, mo_khach  # noqa: E402
from trung_tam import api_du_an, goi_ban as B, khach_thue as K, linh_vuc, nen, tinh_nang as TN  # noqa: E402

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


def mo_lai_tar(*ma):
    """Chạy mo-lai theo đường của máy chủ thật, chỉ thay lệnh hệ thống: tar đọc khung mẫu trả lần lượt các mã trong ma. Trả (số khách hỏng, số lần đọc, các lệnh, chữ in ra)."""
    chu = f'''import contextlib, importlib.util, io, json, types
from importlib.machinery import SourceFileLoader as N
n = N('k', {P('usr/local/sbin/khach-crm')!r}); m = importlib.util.module_from_spec(importlib.util.spec_from_loader('k', n)); n.exec_module(m)
ma, doc, lenh = {list(ma)}, [], []
def run(l, **k):
    if '-cf' not in l: lenh.append('tar -xf'); return types.SimpleNamespace(returncode=0)
    doc.append(l); return types.SimpleNamespace(returncode=ma.pop(0), stdout=b'goi')
m.THU = ''; m.subprocess = types.SimpleNamespace(run=run, PIPE=-1, TimeoutExpired=TimeoutError); m.time = types.SimpleNamespace(sleep=lambda s: None)
m.chay = lambda *l, **k: lenh.append(' '.join(l)); m.song = lambda x: True; m.cap_nhat = lambda: None; ra = io.StringIO()
with contextlib.redirect_stdout(ra), contextlib.redirect_stderr(ra): h = m.mo_lai()
print(json.dumps([h, len(doc), lenh, ra.getvalue(), all('--exclude=__pycache__' in x for x in doc)]))'''
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', chu], env={**os.environ, 'KHACH_THU': T}, capture_output=True, text=True, encoding='utf-8')
    return json.loads(r.stdout) if r.returncode == 0 else [r.stderr, 0, [], '', False]


def lenh_moi():
    f = P('lenh.txt')
    s = open(f, encoding='utf-8').read() if os.path.exists(f) else ''
    open(f, 'w').close()
    return s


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
shutil.copy(os.path.join(KHACH, 'khach_nen.py'), P('usr/local/lib/crm-khach'))
shutil.copy(os.path.join(KHACH, 'goi_du_lieu.py'), P('usr/local/lib/crm-khach/goi-du-lieu.py'))
DV = open(os.path.join(KHACH, 'cai.sh'), encoding='utf-8').read().split("crm-khach@.service <<'HET'\n")[1].split('\nHET\n')[0] + '\n'
shutil.copy(os.path.join(H, 'loi/crm/nhan.py'), P('opt/crm-hai-phong/loi/crm'))
shutil.copytree(os.path.join(H, 'du_an', '_mau'), P('var/lib/crm-hai-phong/du_an/_mau'))
nen.khoi_tao()
K.khoi_tao()
B.khoi_tao()
uid = nen.chen(nen.db(), 'tai_khoan', dict(ten='Chủ', ten_dang_nhap='chu@thu.vn', vai_he_thong='chu'))
het = (dt.date.today() + dt.timedelta(days=30)).isoformat()
MOI = {'mien': 'hoasen.haiphongglobal.com', 'ten': 'Trà Hoa Sen', 'goi': 'toan_dien', 'so_nguoi': 2, 'so_du_an': 2, 'linh_vuc': 'thuc_pham', 'mo_hinh': 'online', 'het_han': het}
IP = '203.0.113.5'

# ---------- Màn: link mới phải hiện ra, vì chỉ có một lần và link cũ đã hết dùng ----------
MAN = r"""
const vm = require('vm'), [ma, core] = JSON.parse(require('fs').readFileSync(0, 'utf8')), goi = [], hop = [];
let man, menu; const S = { san_sang: true, may: {}, dem: {}, linh_vuc: [], mo_hinh: [], tong: 2, ds: [{ id: 1, tt: 'chay', ten: 'A', kich_hoat: false }, { id: 2, tt: 'hong', ten: 'B' }].map(k => ({ mien: 'a.b', het_han: '2027-01-01', con: 9, so_nguoi: 1, tinh_nang: [], ...k })), tinh_nang: [] };
const chu = (s, ...v) => String.raw({ raw: s }, ...v.map(x => Array.isArray(x) ? x.join('') : x)), w = { document: {}, html: chu, icon: () => '', ve() { }, on() { }, trong: () => '', phanTrang: () => '', o: () => '', fmt: { so: String }, Tam: { nhom: () => '' }, $: () => null, setTimeout() { }, clearTimeout() { }, window: {}, URLSearchParams, chon: () => '',
  api: { get: async () => S, post: async (d, b) => { goi.push([d.split('/').pop(), b.viec || '']); return { link: 'LINK-' + b.id }; } } };
w.App = vm.runInNewContext('({' + core.match(/async lam\(nut, fn, xong\) \{[\s\S]*?\n  \},/)[0] + '})', w);
Object.assign(w.App, { page: (i, x) => { man = x; }, menu: (b, ds) => { menu = ds; }, modal: x => { hop.push(x.than); return {}; }, toast() { }, lamMoi() { } });
vm.createContext(w); vm.runInContext(ma, w);
(async () => { const el = { querySelectorAll: () => [] }; await man.render(el, {});
  for (const [id, ten] of [[1, 'Cấp lại link kích hoạt'], [2, 'Khởi tạo lại']]) { const b = { dataset: {}, classList: { remove() { } }, matches: s => s === '[data-them]', closest: s => s === 'button' ? b : { dataset: { id } } }; await el.onclick({ target: b }); await menu.find(m => m && m.ten === ten).lam(); }
  console.log(JSON.stringify([goi, hop.map(x => (x.match(/LINK-\d/) || [''])[0])])); })();
"""
doc_js = lambda *d: open(os.path.join(H, *d), encoding='utf-8').read()  # noqa: E731
r = subprocess.run(['node', '-e', MAN], input=json.dumps([doc_js('trung_tam', 'web', 'js', 'khach-thue.js'), doc_js('loi', 'web', 'js', 'core.js')]), capture_output=True, text=True, encoding='utf-8', timeout=60)
kt('Cấp lại link, Khởi tạo lại: màn hiện link mới', r.returncode == 0 and json.loads(r.stdout) == [[['link', ''], ['viec', 'lam_lai']], ['LINK-1', 'LINK-2']], r.stdout + r.stderr[-300:])

# ---------- Bàn điều hành, tên miền ----------
kt('Mọi đường của Bàn điều hành chỉ mở cho Chủ hệ thống', all(r[1] == ('chu',) and not r[3] for (m, d), r in nen.ROUTES.items() if d.startswith('/tt/api/khach-thue')) and sum(d.startswith('/tt/api/khach-thue') for _, d in nen.ROUTES) == 13)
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
for o in ({'so_nguoi': 0}, {'so_nguoi': 501}, {'so_nguoi': True}, {'so_nguoi': '5'}, {'goi': 'x'}, {'goi': None}, {'so_du_an': 0}, {'so_du_an': '2'}, {'linh_vuc': 'la'}, {'linh_vuc': 5}, {'mo_hinh': 'la'}, {'mo_hinh': 5}, {'tinh_nang': 'chat'}, {'tinh_nang': ['la']}, {'tinh_nang': [1]}, {'het_han': 'mai'}, {'het_han': '2099-01-01'}):
    kt(f'Gói không nhận: {o}', bool(loi_cua(K._doc_goi, {**MOI, **o})))
kq = K.tao(xx(MOI))
LINK = kq['link'].partition('#kich-hoat=')[2]
yc = [os.path.join(K.YC, t) for t in os.listdir(K.YC)]
kt('Mô hình kinh doanh giữ ở Trung tâm, không gửi sang máy chủ', 'mo_hinh' not in open(yc[0], encoding='utf-8').read() and K.ds(xx({}))['ds'][0]['mo_hinh'] == 'online')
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
kt('Mỗi khách một tài khoản hệ thống, một dịch vụ', 'useradd --system --user-group --no-create-home' in l and 'nologin kh-hoasen' in l and 'systemctl enable crm-khach@hoasen' in l and 'install -d -m 700 -o kh-hoasen' in l and 'runuser -u kh-hoasen -- mkdir' in l and 'chown -R' not in l, l)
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
       {'viec': 'xoa'}, {'so_nguoi': 10**9}, {'goi': 1}, {'bam': 'x'}, {'tinh_nang': 'chat'}, {'tinh_nang': ['a;b']}, {'tinh_nang': ['chat'] * 41}, {'so_du_an': 0}, {'so_du_an': True}, {'ten_goi': '$(id)'}, {'linh_vuc': '../x'}, {'het_han': "2027-01-01'"}, {'yc': '../x'}, {'viec': 'sua'}, {'viec': 'khoa'})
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
duoc = {'luc', 'yc', 'trang_thai', 'loi', 'kich_hoat', 'sao_luc', 'nguoi', 'byte', 'ram', 'lan_dung', 'dung_7', 'ai'}
kt('Kết quả trả về chỉ có số đếm', all(set(json.load(open(os.path.join(K.KQ, t), encoding='utf-8'))) <= duoc for t in ('hoasen.json', 'senvang.json')))
dv = DV
kt('Dịch vụ khách: khóa quyền, không thấy kho công ty', all(x in dv for x in ('User=kh-%i', 'NoNewPrivileges=yes', 'ProtectSystem=strict', 'ReadWritePaths=/var/lib/crm-khach/%i\n', '-/var/lib/crm-hai-phong', '-/var/backups', 'MemoryMax=400M', 'CapabilityBoundingSet=\n')))

# ---------- Hai công ty chạy thật ----------
may = []
try:
    pa, ca = mo_khach('hoasen', H, T, DV)
    may.append(pa)
    pb, cb = mo_khach('senvang', H, T, DV)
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
    kt('Kích hoạt xong có sẵn dự án mang tên công ty, vào thẳng được', r[1].get('vao') == '/tra-hoa-sen/' and a.get('/tra-hoa-sen/api/me')[0] == 200 and a.get('/tra-hoa-sen/', tho=True)[0] == 200, r)
    mt = a.get('/tra-hoa-sen/api/meta')[1]
    kt('Dự án làm sẵn theo lĩnh vực đã chọn', 'Khẩu vị' in json.dumps(mt, ensure_ascii=False) and mt['du_an']['ten'] == 'Trà Hoa Sen', mt.get('du_an'))
    a.post('/tra-hoa-sen/api/mau/tao')
    sp_ = json.dumps(a.get('/tra-hoa-sen/api/san_pham')[1], ensure_ascii=False)
    kt('Dữ liệu mẫu của khách dùng hàng đúng ngành, ghi rõ là mẫu', 'Trà sen hộp 100g (mẫu)' in sp_ and 'Sản phẩm 1 (mẫu)' not in sp_ and a.get('/tra-hoa-sen/api/mau/co')[1]['co'], sp_)
    a.post('/tra-hoa-sen/api/mau/xoa')
    kt('Xóa dữ liệu mẫu bằng một nút là sạch cả hàng mẫu', '(mẫu)' not in json.dumps(a.get('/tra-hoa-sen/api/san_pham')[1], ensure_ascii=False) and not a.get('/tra-hoa-sen/api/mau/co')[1]['co'])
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
    kt('Khách không có màn nội bộ của đơn vị vận hành', not {'khach-thue', 'so-loi', 'suc-khoe', 'bo-nao'} & set(q) and 'du-an' in q, q)
    for d in ('/tt/api/khach-thue', '/tt/api/golive', '/tt/api/so-loi', '/tt/api/phong-lap-trinh', '/tt/api/phong-lap-trinh/dau-vao', '/tt/api/suc-khoe', '/tt/api/hieu-nang', '/tt/api/sao-luu', '/tt/api/bo-nao', '/tt/api/khach-thue/kiem', '/tt/api/khach-thue/goi', '/tt/api/landing', '/tt/landing/khach-nguoi.html'):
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
    r = a.post('/tt/api/du-an/nhanh', {'ten': 'Kênh ba', 'linh_vuc': 'khac'})
    kt('Gói 2 dự án: dự án thứ ba bị chặn, có chỉ cách làm', r[0] == 403 and 'nâng gói' in r[1]['loi'], r)
    g_ = a.get('/tt/api/du-an/ds')[1]['goi']
    kt('Màn Dự án báo đúng số đã dùng', (g_['du_an'], g_['so_du_an']) == (2, 2), g_)
    a.post('/tt/api/du-an/bat', {'ma': 'cua-hang', 'bat': False})
    r = a.post('/tt/api/du-an/nhanh', {'ten': 'Kênh ba', 'linh_vuc': 'may_tinh'})
    kt('Tắt một dự án thì tạo được dự án khác chỉ bằng tên và lĩnh vực', r[0] == 200 and r[1]['duong'] == '/kenh-ba/' and a.get('/kenh-ba/api/me')[0] == 200, r)
    kt('Bật lại dự án cũ khi đã đủ: bị chặn', a.post('/tt/api/du-an/bat', {'ma': 'cua-hang', 'bat': True})[0] == 403)
    a.post('/tt/api/du-an/bat', {'ma': 'kenh-ba', 'bat': False})
    r = a.post('/tt/api/du-an/bat', {'ma': 'cua-hang', 'bat': True})
    kt('Bật lại dự án cũ khi còn chỗ', r[0] == 200, r)
    kt('Loại Dịch vụ không có ở bản khách', a.get('/tt/api/du-an/khung?loai=dich_vu')[0] == 404 and a.post('/tt/api/du-an/tao', {'ma': 'dv', 'ten': 'Dịch vụ', 'loai': 'dich_vu', 'quan_ly': i_chu})[0] == 404)
    kt('Tạo nhanh: lĩnh vực lạ, tên trống bị từ chối', a.post('/tt/api/du-an/nhanh', {'ten': 'X y', 'linh_vuc': '../x'})[0] == 400 and a.post('/tt/api/du-an/nhanh', {'ten': '', 'linh_vuc': 'khac'})[0] == 400 and la.post('/tt/api/du-an/nhanh', {'ten': 'X y', 'linh_vuc': 'khac'})[0] == 401)

    # Tính năng theo gói
    MO = {'bao-cao': '/tra-hoa-sen/api/bao_cao', 'marketing': '/tra-hoa-sen/api/mkt/lich', 'kiem-so': '/tt/api/kiem-so', 'muc-tieu': '/tt/api/muc-tieu', 'van-phong': '/tt/api/van-phong', 'chat': '/tt/api/tc/phong', 'cham-cong': '/tt/api/ns/cong/nay', 'cham-diem': '/tra-hoa-sen/api/diem', 'ban-do': '/tt/api/ban-do'}
    kt('Gói đủ tính năng: không phần nào bị chặn', all(a.get(d)[0] != 403 for d in MO.values()), {k_: a.get(d)[0] for k_, d in MO.items()})
    k = next(x for x in K.ds(xx({}))['ds'] if x['ma'] == 'hoasen')
    SUA = {'id': k['id'], **{c: k[c] for c in ('ten', 'so_nguoi', 'het_han', 'linh_vuc')}, 'goi': 'co_ban'}
    K.luu(xx(SUA))
    lenh_moi()
    crm('xu-ly')
    kt('Đổi gói: máy chủ mở lại phần mềm của khách để đổi menu', 'restart crm-khach@hoasen' in lenh_moi())
    co = {'bao-cao', 'chat', 'cham-cong'}
    tra = {k_: a.get(d) for k_, d in MO.items()}
    kt('Gói Cơ bản: gọi thẳng tính năng không mua đều bị chặn, phần đã mua vẫn chạy', all((r_[0] == 403 and 'chưa có phần' in r_[1]['loi']) == (k_ not in co) for k_, r_ in tra.items()), {k_: r_[0] for k_, r_ in tra.items()})
    kt('Ghi vào tính năng không mua cũng bị chặn, cả đường dẫn viết khác', a.post('/tra-hoa-sen/api/mkt/bai/luu', {})[0] == 403 and a.post('/tt/api/viec/giao', {})[0] == 403 and all(a.get(d, tho=True)[0] in (302, 400, 403, 404) for d in ('/tra-hoa-sen/api/mkt%2Flich', '/tra-hoa-sen//api/mkt/lich', '/tra-hoa-sen/./api/mkt/lich', '/tt/api/%6duc-tieu', '/TT/api/muc-tieu')))
    q = set(a.get('/tt/api/toi')[1]['user']['quyen'])
    kt('Menu Trung tâm chỉ còn phần của gói', not q & {'muc-tieu', 'van-phong', 'kiem-so', 'ban-do', 'bang-luong'} and {'chat-nb', 'bang-cong', 'du-an', 'nhan-su'} <= q, q)
    kt('Phần luôn có vẫn chạy: khách, đơn, việc, tổng quan', all(a.get('/tra-hoa-sen/api/' + d)[0] == 200 for d in ('khach', 'don', 'viec', 'dashboard', 'san_pham', 'meta')), {d: a.get('/tra-hoa-sen/api/' + d)[0] for d in ('khach', 'don', 'viec', 'dashboard', 'san_pham')})
    K.luu(xx({**SUA, 'so_du_an': 4, 'tinh_nang': ['bao-cao', 'chat', 'cham-cong', 'marketing']}))
    crm('xu-ly')
    x1 = next(x for x in K.ds(xx({}))['ds'] if x['ma'] == 'hoasen')
    kt('Bật thêm riêng cho một khách: dùng được ngay, số dự án riêng', a.get(MO['marketing'])[0] != 403 and x1['co_rieng'] and x1['so_du_an'] == 4 and a.get('/tt/api/du-an/ds')[1]['goi']['so_du_an'] == 4, x1)
    g_ = B.ds(xx({}))['ds']
    cb_ = next(g for g in g_ if g['ma'] == 'co_ban')
    r = B.luu(xx({'ds': [{**cb_, 'tinh_nang': ['bao-cao', 'chat', 'kiem-so'], 'gia': '1 đồng'}]}))
    crm('xu-ly')
    kt('Sửa gói: khách của gói đổi theo, phần chỉnh riêng vẫn giữ', r['khach'] == 1 and a.get(MO['kiem-so'])[0] != 403 and a.get(MO['cham-cong'])[0] == 403 and a.get(MO['marketing'])[0] != 403, r)
    kt('Khách khác gói không bị đổi', b_.get('/tt/api/muc-tieu')[0] == 200)
    kt('Bảng lương cần Chấm công', TN.sach(['luong']) == [] and TN.sach(['luong', 'cham-cong']) == ['cham-cong', 'luong'])
    kt('Bảng gói từ chối dữ liệu lạ', all(loi_cua(B.luu, xx({'ds': [{**cb_, **o}]})) for o in ({'ten': '<b>'}, {'so_nguoi': 0}, {'so_du_an': 51}, {'tinh_nang': ['la']}, {'tinh_nang': None}, {'ma': 'khong_co'})) and loi_cua(B.luu, xx({'ds': []})) and loi_cua(B.luu, xx({'ds': [{**cb_, 'ma': ''}] * 9})))
    kt('Gói còn khách thì không xóa được, gói trống thì được', 'đang dùng' in loi_cua(B.xoa, xx({'ma': 'co_ban'})) and not loi_cua(B.xoa, xx({'ma': 'nang_cao'})))
    B.luu(xx({'ds': [{'ma': '', 'ten': 'Gói đặc biệt', 'gia': '', 'so_nguoi': 3, 'so_du_an': 1, 'tinh_nang': []}]}))
    kt('Thêm gói mới', any(g['ma'] == 'goi_dac_biet' for g in B.ds(xx({}))['ds']))
    s_ = json.load(open(P('etc/crm-khach/hoasen.json'), encoding='utf-8'))
    cu_ = {c: v for c, v in s_.items() if c not in ('tinh_nang', 'so_du_an', 'ten_goi', 'linh_vuc')}
    open(P('etc/crm-khach/hoasen.json'), 'w', encoding='utf-8').write(json.dumps(cu_))
    kt('Khách khởi tạo trước khi có bảng gói: giữ đủ tính năng, 2 dự án', all(a.get(d)[0] != 403 for d in MO.values()) and a.get('/tt/api/du-an/ds')[1]['goi']['so_du_an'] == 2)
    open(P('etc/crm-khach/hoasen.json'), 'w', encoding='utf-8').write(json.dumps(s_))
    khung = api_du_an._cho_man(api_du_an._khung('')[0])
    kt('Mọi lĩnh vực đều tạo được khung hợp lệ', all(api_du_an._dung_khai({**linh_vuc.ap(khung, l_), 'ten': 'Thử'}, 'thu') for l_ in linh_vuc.DS))
    dat_goi('hoasen', so_nguoi=3)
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
    r = K.luu(xx({'id': k['id'], **{c: x1[c] for c in ('ten', 'goi', 'linh_vuc', 'so_du_an')}, 'tinh_nang': next(x for x in K.ds(xx({}))['ds'] if x['ma'] == 'hoasen')['tinh_nang'], 'so_nguoi': 8, 'het_han': ngay(60)}))
    lenh_moi()
    ra = crm('xu-ly')
    kt('Gia hạn từ Bàn điều hành: dùng tiếp ngay, không mở lại', a.post('/tt/api/nhan-su/luu', {'ten': 'Ba', 'ten_dang_nhap': 'ba@sen.vn', 'mat_khau': MK})[0] == 200 and 'restart' not in lenh_moi(), ra)
    crm('cap-nhat')
    x1 = next(x for x in K.ds(xx({}))['ds'] if x['ma'] == 'hoasen')
    kt('Bàn điều hành đếm đúng số người, biết đã kích hoạt', x1['nguoi'] == 4 and x1['kich_hoat'], x1)
    nay_ = dt.date.today()
    c = sqlite3.connect(P('var/lib/crm-khach/hoasen/du-lieu/tra-hoa-sen/crm.db'), timeout=20)
    for n_, lan_, usd_ in ((nay_, 7, .42), (nay_.replace(day=1) - dt.timedelta(days=1), 50, 9)):
        c.execute('INSERT INTO chat_ai_ngay(ngay,lan,vao,ra,usd) VALUES(?,?,?,?,?)', (n_.isoformat(), lan_, 1500, 200, usd_))
    c.commit()
    c.close()
    ra = crm('cap-nhat')
    x1 = next(x for x in K.ds(xx({}))['ds'] if x['ma'] == 'hoasen')
    kt('Số AI của khách tới được Bàn điều hành, chỉ tính tháng này', {c_: (x1['ai'] or {}).get(c_) for c_ in ('lan', 'vao', 'ra', 'usd')} == {'lan': 7, 'vao': 1500, 'ra': 200, 'usd': .42}, (x1, ra))
    kt('Hai người đã vào trong 7 ngày, lần gần nhất là hôm nay', (x1['lan_dung'], x1['dung_7'], x1['hoi']) == (nay_.isoformat(), 2, False), x1)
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
    mot, hai, hu = mo_lai_tar(1, 0), mo_lai_tar(1, 1), mo_lai_tar(2)
    MO = 'systemctl restart crm-khach@senvang'
    kt('Khung mẫu đổi lúc đang chép (tar mã 1): làm lại một lần, được thì thôi', mot[:2] == [0, 2] and MO in mot[2] and 'CANH BAO' not in mot[3] and mot[4], mot)
    kt('Vẫn mã 1: chỉ cảnh báo, khách vẫn được mở lại', hai[:2] == [0, 2] and 'tar -xf' in hai[2] and MO in hai[2] and hai[3].startswith('CANH BAO: khách senvang'), hai)
    kt('tar mã 2: báo hỏng ngay, không xóa khung đang có của khách', hu[:2] == [1, 1] and not hu[2] and 'KHÔNG MỞ ĐƯỢC' in hu[3], hu)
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
