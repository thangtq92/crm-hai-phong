"""Kiểm sao lưu lên Google Drive (Google giả ở máy này), nén, dọn, khóa mở và xóa dữ liệu mẫu. Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/sao_luu_kiem.py"""
import base64
import datetime as dt
import glob
import lzma
import hashlib
import http.server
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
KHO, HONG, DEM = {}, {'md5': 0, '500': 0, 'thu_quyen': 0, 'pham_vi': 0}, [0]


class Google(http.server.BaseHTTPRequestHandler):
    def tra(self, d, ma=200, **h):
        b = json.dumps(d).encode()
        self.send_response(ma)
        for k, v in h.items():
            self.send_header(k, v)
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def xu_ly(self):
        nd, u = self.rfile.read(int(self.headers.get('Content-Length') or 0)), urllib.parse.urlparse(self.path)
        if u.path == '/token':
            q = dict(urllib.parse.parse_qsl(nd.decode()))
            if HONG['thu_quyen'] or q['grant_type'] == 'authorization_code' and (q['code'] != 'ma-tot' or len(q['code_verifier']) < 43):
                return self.tra({'error': 'invalid_grant'}, 400)
            return self.tra({'access_token': 'x', 'refresh_token': 'giu-lau', 'scope': '' if HONG['pham_vi'] else 'https://www.googleapis.com/auth/drive.file'})
        if not u.path.startswith('/len/') and self.headers['Authorization'] != 'Bearer x':
            return self.tra({}, 401)
        if HONG['500']:
            HONG['500'] -= 1
            return self.tra({}, 503)
        if u.path == '/drive/v3/about':
            return self.tra({'user': {'emailAddress': 'giu-ban-sao@example.com'}})
        if u.path == '/upload/drive/v3/files':
            DEM[0] += 1
            KHO[f'f{DEM[0]}'] = dict(json.loads(nd), trashed=False)
            return self.tra({}, Location=f'http://127.0.0.1:{CONG}/len/f{DEM[0]}')
        if u.path.startswith('/len/'):
            KHO[u.path[5:]]['nd'] = nd
            return self.tra({'id': u.path[5:], 'size': str(len(nd)), 'md5Checksum': 'sai' if HONG['md5'] else hashlib.md5(nd).hexdigest()})
        i = u.path.rsplit('/', 1)[1]
        if self.command == 'POST':
            KHO['thumuc'] = dict(json.loads(nd), trashed=False)
            return self.tra({'id': 'thumuc'})
        if self.command == 'PATCH':
            KHO[i].update(json.loads(nd))
            return self.tra({})
        if i == 'files':
            return self.tra({'files': [{'id': k, 'name': v['name'], 'size': str(len(v['nd']))} for k, v in KHO.items() if 'nd' in v and not v['trashed']]})
        self.tra({'id': i, 'trashed': KHO[i]['trashed']} if i in KHO else {}, 200 if i in KHO else 404)

    do_GET = do_POST = do_PUT = do_PATCH = xu_ly

    def log_message(self, *a):
        pass


g = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Google)
CONG = g.server_port
threading.Thread(target=g.serve_forever, daemon=True).start()
os.environ |= {'HP_GOOGLE_API': f'http://127.0.0.1:{CONG}', 'HP_GOOGLE_TOKEN': f'http://127.0.0.1:{CONG}/token'}
SSL = shutil.which('openssl') or next(iter(glob.glob(r'C:\Program Files\Git\usr\bin\openssl.exe')), '')
os.environ['HP_OPENSSL'] = SSL
from ns_chung import GOC, May  # noqa: E402

GIAI_MA = os.environ.get('HP_GIAI_MA') or os.path.join(GOC, 'ban-cat', 'sao-luu', 'giai-ma.ps1')  # gói đưa lên không mang ban-cat, chot.py chỉ đường tới kho mã

T = '/tt/api/sao-luu'
MK = 'thu-khoa-' + os.urandom(6).hex()


def tep_db(f, dong=3000, cu=0):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    c = sqlite3.connect(f)
    c.execute('CREATE TABLE k(ten)')
    c.executemany('INSERT INTO k VALUES(?)', [(f'Khách bịa {i}',) for i in range(dong)])
    c.commit()
    c.close()
    os.utime(f, (time.time() - cu * 86400,) * 2)


def ten_tren_drive():
    return sorted(v['name'] for v in KHO.values() if 'nd' in v and not v['trashed'])


# Chạy mã thật của khoi-dong.js tới hết lượt mở trang, rồi mới tới sao-luu.js như trình duyệt làm
JS_VE = r"""
const fs = require('fs'), vm = require('vm'), [kd, sl] = process.argv.slice(2).map(t => fs.readFileSync(t, 'utf8'));
process.on('unhandledRejection', () => { });
const gui = [], location = { pathname: '/admin', search: '?state=tt-1&code=ma-tot', hash: '', replace() { } };
const App = { pages: {}, page(id, o) { App.pages[id] = o; }, duocVao: () => true, toast() { }, lam: async (_, f) => { await f(); return true; } };
const nen = { App, location, URLSearchParams, console, setTimeout, clearTimeout, Date, innerWidth: 1300, localStorage: { getItem: () => null }, sessionStorage: { getItem: () => null, setItem() { } }, addEventListener() { },
  history: { replaceState(_, __, u) { const [a, h] = u.split('#'), [p, q] = a.split('?'); location.pathname = p; location.search = q ? '?' + q : ''; location.hash = h ? '#' + h : ''; } },
  api: { get: async d => d === '/tt/api/toi' ? { user: { id: 1, vai: 'chu', ten: 'x', ns: {} } } : { ds: [] }, post: async (d, b) => { gui.push([d, b]); return {}; } },
  html: () => '', ve() { }, icon: () => '', on() { }, $: () => null, $$: () => [], fmt: {} };
vm.createContext(nen);
vm.runInContext(kd, nen);
setTimeout(async () => {
  vm.runInContext(sl, nen);
  const dia = location.pathname + location.search + location.hash;
  try { await App.saoLuu({}, { sao: {}, chon: {} }, {}); } catch { }
  const dung = dia === '/admin#cai-dat-ht?muc=sl' && JSON.stringify(gui) === '[["/tt/api/sao-luu/xong",{"code":"ma-tot","state":"tt-1"}]]';
  console.log(dung ? 'dat' : JSON.stringify([dia, gui])); process.exit(0);
}, 50);
"""
# Màn Cài đặt được vẽ xong rồi mới gắn vào trang: cuộn hàng mục trên điện thoại phải đợi lúc đã gắn
JS_CUON = r"""
const fs = require('fs'), vm = require('vm'); let man = null, gan = false;
const nav = { scrollLeft: 0 }, el = { get isConnected() { return gan; } }, dang = { get offsetLeft() { return gan ? 700 : 0; } };
const App = { tbPhan: {}, me: {}, page: (_, o) => { man = o; }, saoLuu: async () => { } };
vm.runInNewContext(fs.readFileSync(process.argv[2], 'utf8'), { App, setTimeout, encodeURIComponent, html: () => '', ve() { }, icon: () => '', on() { }, dienThoai: () => true, $$: () => [],
  api: { get: async () => ({ chon: {}, du_an: [], sao: { hong: [] } }) }, $: s => s === '.ch-khung nav' ? nav : s === '[aria-current]' ? dang : { addEventListener() { } } });
man.render(el, { muc: 'sl' }).then(() => { gan = true; setTimeout(() => console.log(nav.scrollLeft), 50); });
"""


with May(8730) as m:
    kt, chu = m.kt, m.nguoi('chu')
    sao = os.path.join(m.tam, 'mot', 'sao-luu')
    ngay = lambda n: (dt.date.today() - dt.timedelta(n)).isoformat()
    luc_tao = time.time()
    tep_db(os.path.join(m.tam, 'mot', 'crm.db'))
    for n in range(20):
        tep_db(os.path.join(sao, f'crm-{ngay(n)}.db'), cu=n or .01)  # bản vừa làm trong 10 phút thì chưa nén
    os.link(os.path.join(sao, f'crm-{ngay(0)}.db'), os.path.join(sao, 'tuan-2026-52.db'))
    tep_db(os.path.join(sao, 'truoc-nang-cap-2026-12-01-010101.db'), cu=26)
    os.makedirs(os.path.join(m.tam, 'mot', 'anh', 'ab'))
    with open(os.path.join(m.tam, 'mot', 'anh', 'ab', '1.jpg'), 'wb') as f:
        f.write(os.urandom(4000))

    def chay():
        ma, d = chu.post(T + '/ngay')
        assert ma == 200, d
        for _ in range(900):  # 3 phút: máy dồn nhiều bộ kiểm thì nén 20 tệp mất hơn một phút
            d = chu.get(T)[1]
            if not d['dang']:
                return d
            time.sleep(.2)
        raise RuntimeError(f'Sao lưu chạy quá lâu: {d}')

    def ds():
        return sorted(os.listdir(sao))

    # ---------- Quyền ----------
    kt('chỉ Chủ hệ thống', [m.nguoi(t).get(T)[0] for t in ('hr', 'gd', 'a')] == [403] * 3 and m.nguoi('hr').post(T + '/ngay')[0] == 403 and m.nguoi('gd').post('/tt/api/mau/xoa', {'ma': 'mot', 'go': 'XÓA'})[0] == 403)

    # ---------- Chưa nối Drive: nén, không mất bản nào ngoài luật cũ ----------
    d = chay()
    con = ds()
    kt('bản nào cũng nén, kể cả bản mới nhất', all(t.endswith('.db.xz') for t in con) and {f'crm-{ngay(0)}.db.xz', 'tuan-2026-52.db.xz', f'crm-{ngay(3)}.db.xz'} <= set(con), con)
    kt('bản tuần vẫn dùng chung một tệp với bản ngày sau khi nén', os.path.samefile(os.path.join(sao, 'tuan-2026-52.db.xz'), os.path.join(sao, f'crm-{ngay(0)}.db.xz')))
    kt('chưa nối thì giữ 14 bản ngày và mọi bản trước nâng cấp', sum(t.startswith('crm-') for t in con) == 14 and 'truoc-nang-cap-2026-12-01-010101.db.xz' in con, con)
    with lzma.open(os.path.join(sao, f'crm-{ngay(3)}.db.xz')) as f:
        dau = f.read(16)
    kt('bản nén mở ra đúng, giữ giờ cũ', dau.startswith(b'SQLite format 3') and abs(luc_tao - os.path.getmtime(os.path.join(sao, f'crm-{ngay(3)}.db.xz')) - 3 * 86400) < 300)  # so với lúc tạo: máy dồn thì bài này chạy lâu hơn 5 phút
    kt('chưa nối thì không gọi Google', not KHO and not d['loi'] and not d['luc'], d)

    # ---------- Khai ứng dụng, nối ----------
    V = {'mat_khau': m.mk}
    ve = f'http://127.0.0.1:{m.cong}/admin'
    ud = lambda **k: json.dumps({'web': {'client_id': 'thu.apps.googleusercontent.com', 'client_secret': 'gia', 'redirect_uris': [ve]} | k})
    kt('tệp sai bị từ chối', [chu.post(T + '/ung-dung', {'json': j})[0] for j in ('', '{}', '[]', '{"installed":{}}', ud(client_id='x'), ud(redirect_uris=['https://khac.vn/admin']), None, 5, ud(redirect_uris=None), ud(redirect_uris=5))] == [400] * 10)
    kt('khai ứng dụng mà không đúng mật khẩu của mình thì không lưu', [chu.post(T + '/ung-dung', {'json': ud()} | k)[0] == 200 for k in ({}, {'mat_khau': 'sai'})] == [False] * 2 and not chu.get(T)[1]['ung_dung'])
    kt('chưa khai thì chưa nối', chu.post(T + '/noi')[0] == 400)
    ma, d = chu.post(T + '/ung-dung', {'json': ud()} | V)
    kt('khai được, không trả khóa ra', ma == 200 and d['ung_dung'] and not d['email'] and 'gia' not in json.dumps(d).split('"'), d)
    u = urllib.parse.urlparse(chu.post(T + '/noi', V)[1]['url'])
    q = dict(urllib.parse.parse_qsl(u.query))
    kt('địa chỉ xin quyền: đúng Google, chỉ quyền tệp do CRM tạo, có PKCE', u.netloc == 'accounts.google.com' and q['scope'].endswith('/drive.file') and q['redirect_uri'] == ve and q['code_challenge_method'] == 'S256' and q['access_type'] == 'offline', q)
    kt('state sai bị từ chối và lượt đó bỏ', chu.post(T + '/xong', {'code': 'ma-tot', 'state': 'sai'})[0] == 400 and chu.post(T + '/xong', {'code': 'ma-tot', 'state': q['state']})[0] == 400)

    def noi(code='ma-tot'):
        s = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(chu.post(T + '/noi', V)[1]['url']).query))['state']
        return s, *chu.post(T + '/xong', {'code': code, 'state': s})
    kt('mã Google sai báo lỗi dễ hiểu', noi('ma-sai')[1] == 400)
    HONG['pham_vi'] = 1
    kt('thiếu quyền Drive thì không nhận', noi()[1] == 400 and not chu.get(T)[1]['email'])
    HONG['pham_vi'] = 0
    s, ma, d = noi()
    kt('nối được, hiện email', ma == 200 and d['email'] == 'giu-ban-sao@example.com', d)
    kt('state chỉ dùng một lần', chu.post(T + '/xong', {'code': 'ma-tot', 'state': s})[0] == 400)
    def giu(ten):
        with open(os.path.join(m.tam, 'trung-tam', ten), 'rb') as f:
            return f.read()
    truoc = giu('bi-mat-drive.json')
    r = [chu.post(T + d, b | k) for d, b in (('/noi', {}), ('/ngat', {}), ('/khoa', {'mk_tep': MK})) for k in ({}, {'mat_khau': 'sai'})]
    kt('có phiên của Chủ mà không có mật khẩu: không chuyển được Drive, không ngắt, không đổi khóa mở', all(a != 200 and 'url' not in b for a, b in r) and giu('bi-mat-drive.json') == truoc and not chu.get(T)[1]['khoa'], r)
    kt('đổi nơi giữ bản sao thì Chủ nhận được tin', any('Sao lưu vừa được đổi' in json.dumps(b, ensure_ascii=False) for b in [chu.get('/tt/api/tb')[1]]), chu.get('/tt/api/tb'))
    chay()
    kt('chưa có khóa mở thì không gửi', not KHO)

    # ---------- Khóa ----------
    kt('mật khẩu ngắn bị từ chối', [chu.post(T + '/khoa', {'mk_tep': v} | V)[0] for v in ('ngan', None, 'x' * 101, 'co\nxuong-dong-dai')] == [400] * 4)
    ma, d = chu.post(T + '/khoa', {'mk_tep': MK} | V)
    kt('tạo được khóa', ma == 200 and d['khoa'] and d['ten'].endswith('.pfx'), d)
    pfx = base64.b64decode(d['tep'])
    kt('không tạo đè khi chưa xác nhận', chu.post(T + '/khoa', {'mk_tep': MK} | V)[0] == 409)
    moi_tep = [os.path.join(a, t) for a, _, f in os.walk(m.tam) for t in f]
    kt('máy chủ không giữ khóa mở, mật khẩu', not [t for t in moi_tep if t.endswith('.pfx')] and not any(b'PRIVATE KEY' in x or MK.encode() in x for x in (open(t, 'rb').read() for t in moi_tep)))

    # ---------- Gửi ----------
    truoc = ds()
    HONG['md5'] = 1
    d = chay()
    kt('bản trên Drive không khớp: báo lỗi, không dọn gì', 'không khớp' in d['loi'] and ds() == truoc and not d['luc'], d)
    HONG['md5'] = 0
    HONG['500'] = 1
    KHO.clear()
    so = os.path.join(m.tam, 'trung-tam', 'kho-sao.json')
    os.remove(so)
    d = chay()
    ten = ten_tren_drive()
    kt('gửi đủ gói dữ liệu, bản cũ, ảnh; tự thử lại khi Google bận', not d['loi'] and d['luc'] and [t.split('-')[0] for t in ten] == ['anh', 'ban', 'crm'], (d, ten))
    con = ds()
    kt('gửi xong mới dọn, giữ 7 ngày', f'crm-{ngay(3)}.db.xz' in con and f'crm-{ngay(9)}.db.xz' not in con and f'crm-{ngay(0)}.db.xz' in con and not any(t.startswith('truoc-nang-cap') for t in con), con)
    goi = {v['name'].split('-')[0]: v['nd'] for v in KHO.values() if 'nd' in v and not v['trashed']}
    kt('nội dung đã khóa', all('Khách bịa'.encode() not in v and v[:2] != b'\x1f\x8b' for v in goi.values()))
    with tempfile.TemporaryDirectory() as t:
        for k, v in goi.items():
            with open(f'{t}/{k}.cms', 'wb') as f:
                f.write(v)
        with open(t + '/k.pfx', 'wb') as f:
            f.write(pfx)
        if os.name == 'nt':  # đúng cách người dùng sẽ mở: giai-ma.ps1, không cần cài gì
            for k in goi:
                r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', f"& '{GIAI_MA}' -Tep '{t}/{k}.cms' -Khoa '{t}/k.pfx' -MatKhau (ConvertTo-SecureString $env:MK_THU -AsPlainText -Force)"],
                                   env={**os.environ, 'MK_THU': MK}, capture_output=True, text=True, errors='replace')
                kt(f'mở được gói {k} bằng khóa đã tải', os.path.exists(f'{t}/{k}'), r.stderr[-600:])
        else:
            subprocess.run([SSL, 'pkcs12', '-in', t + '/k.pfx', '-out', t + '/k.pem', '-nodes', '-passin', 'pass:' + MK], check=True)
            for k in goi:
                subprocess.run([SSL, 'cms', '-decrypt', '-binary', '-inform', 'DER', '-in', f'{t}/{k}.cms', '-inkey', t + '/k.pem', '-out', f'{t}/{k}'], check=True)
        with tarfile.open(t + '/crm') as f:
            trong = f.getnames()
            f.extractall(t + '/mo', filter='data')
        c = sqlite3.connect(t + '/mo/mot.db')
        n = c.execute('SELECT COUNT(*) FROM k').fetchone()[0]
        c.close()
        kt('gói có đủ dữ liệu, không có khóa kết nối', n == 3000 and {'./mot.db', './trung-tam.db', './trung-tam.nhan-su.db'} <= set(trong) and not any('bi-mat' in i or i.endswith(('.pem', '.json')) for i in trong), trong)
        with tarfile.open(t + '/ban') as f:
            kt('bản cũ đã xóa ở máy chủ đều nằm trong gói bản cũ', {f'crm-{ngay(9)}.db.xz', 'truoc-nang-cap-2026-12-01-010101.db.xz'} <= set(f.getnames()), f.getnames())

    with open(os.path.join(m.tam, 'mot', 'anh', 'ab', '2.jpg'), 'wb') as f:
        f.write(os.urandom(3000))
    d = chay()
    ten = ten_tren_drive()
    kt('lần sau chỉ gửi ảnh mới, không gửi lại bản cũ, một ngày giữ một gói', not d['loi'] and [t.split('-')[0] for t in ten] == ['anh', 'anh', 'ban', 'crm'], ten)
    HONG['thu_quyen'] = 1
    truoc = ds()
    d = chay()
    kt('Google thu quyền: nói rõ phải làm gì', 'Kết nối lại' in d['loi'] and ds() == truoc, d)
    HONG['thu_quyen'] = 0
    KHO['thumuc']['trashed'] = True
    kt('thư mục trong thùng rác thì báo', 'thùng rác' in chay()['loi'])
    KHO.clear()
    d = chay()
    kt('thư mục bị xóa hẳn: lập lại, gửi lại cả ảnh', not d['loi'] and [t.split('-')[0] for t in ten_tren_drive()] in (['anh', 'crm'], ['anh', 'ban', 'crm']), (d, ten_tren_drive()))
    kt('không sót tệp tạm', not glob.glob(os.path.join(m.tam, 'trung-tam', 'tam-sao-*')) and not glob.glob(sao + '/*.tam'))
    ma, d = chu.post(T + '/ngat', V)
    kt('ngắt được', ma == 200 and not d['email'] and d['ung_dung'] and 'giu-lau' not in open(os.path.join(m.tam, 'trung-tam', 'bi-mat-drive.json'), encoding='utf-8').read())
    kt('cài đặt: mức hợp lệ mới nhận', chu.post('/tt/api/cai-dat-ht', {'khoa': 'sl_may', 'gia_tri': 14})[0] == 200 and chu.post('/tt/api/cai-dat-ht', {'khoa': 'sl_may', 'gia_tri': 0})[0] == 400)
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'))
    nk = ' '.join(str(r) for r in c.execute('SELECT viec,chi_tiet FROM nhat_ky'))
    c.close()
    kt('nhật ký ghi việc, không ghi mật khẩu', 'Nối Google Drive' in nk and 'Tạo khóa mở' in nk and MK not in nk)
    kt('không có dự án: danh sách mẫu trống, xóa bị từ chối', chu.get('/tt/api/mau')[1]['ds'] == [] and chu.post('/tt/api/mau/xoa', {'ma': 'mot', 'go': 'XÓA'})[0] == 400)

    # ---------- Luật dọn trên Drive ----------
    sys.path.insert(0, GOC)
    from trung_tam import kho_sao as K
    d0 = dt.date(2027, 1, 1)
    tep = [{'name': f'crm-{d0 + dt.timedelta(i)}_014500.tgz.cms', 'id': str(i)} for i in range(500)] + [{'name': 'anh-2027-01-01_014500.tar.cms', 'id': 'anh'}, {'name': 'ban-cu-mot-2027-01-01_014500.tar.cms', 'id': 'cu'}, {'name': 'viec-khac.txt', 'id': 'la'}]
    bo = set(K.can_bo(tep, 30))
    kt('Drive giữ 30 ngày và 12 tháng, không đụng ảnh, bản cũ, tệp lạ', len(tep) - len(bo) == 30 + 12 - 1 + 3 and not bo & {'anh', 'cu', 'la', '499'}, len(tep) - len(bo))

    # ---------- Từ Google quay về: mã phải tới được máy chủ dù sao-luu.js là tệp tải sau ----------
    node = shutil.which('node') or next((p for p in (r'C:\Program Files\nodejs\node.exe',) if os.path.isfile(p)), None)
    if not node:
        print('  Mã Google trả về: CHƯA thử, máy này không có Node')
    else:
        web = os.path.join(GOC, 'trung_tam', 'web', 'js')
        r = subprocess.run([node, '-', os.path.join(web, 'khoi-dong.js'), os.path.join(web, 'sao-luu.js')], input=JS_VE, capture_output=True, text=True, encoding='utf-8', timeout=60)
        kt('từ Google quay về: mở đúng mục Sao lưu, gửi mã đi, địa chỉ không còn mã', r.stdout.strip() == 'dat', r.stdout + r.stderr[-600:])
        r = subprocess.run([node, '-', os.path.join(web, 'cai-dat-ht.js')], input=JS_CUON, capture_output=True, text=True, encoding='utf-8', timeout=60)
        kt('điện thoại: hàng mục cài đặt cuộn tới mục đang mở', r.stdout.strip() == '640', r.stdout + r.stderr[-600:])
