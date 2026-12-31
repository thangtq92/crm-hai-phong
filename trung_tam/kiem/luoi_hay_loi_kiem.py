"""Lưới giữ các lỗi đã từng sửa ở những tệp hay hỏng mà chưa có phép kiểm. Dữ liệu bịa, không gọi mạng ra ngoài.
may_chu.py: câu báo 500 không lộ chi tiết, việc làm sau khi trả lời hỏng thì người gọi không biết, nửa ký tự lẻ, dấu nội dung 304, đầu gói lạ. tai_khoan.py: mật khẩu dễ đoán ở mọi lối đặt.
thong_bao.py: tin lỗi phần mềm mỗi ngày một lần, vòng chuông không chết vì một việc hỏng. tep.py: khai gói tải sau. core.js, bao-loi.js: chạy mã thật trong Node.
Chạy: python -X utf8 -B trung_tam/kiem/luoi_hay_loi_kiem.py. Không có Node thì nói rõ là chưa thử phần trình duyệt."""
import glob
import http.client
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
JS_LOI = os.path.join(GOC, 'loi', 'web', 'js')
NODE = shutil.which('node') or next((p for p in (r'C:\Program Files\nodejs\node.exe',) if os.path.isfile(p)), None)

# Tiến trình riêng: cố ý làm hỏng nên không dùng máy chủ của May (May tự báo sai khi nhật ký có vết lỗi)
HONG = r"""
import http.client, json, logging, os, sqlite3, sys, threading
sys.path.insert(0, sys.argv[1])
from trung_tam import may_chu as mc, nen, so_loi, thong_bao as tb
nk = []
class Ghi(logging.Handler):
    def emit(self, r): nk.append(r.getMessage())
logging.basicConfig(handlers=[Ghi()], force=True)
nen.khoi_tao()
for m in mc.THEM:
    if hasattr(m, 'khoi_tao'): m.khoi_tao()
def nem(e): raise e
da = []
for cach in ('GET', 'POST'):
    nen.route(cach, '/tt/api/thu/hong', mo=True)(lambda x: nem(RuntimeError('BIMAT /opt/kho.db')))
    nen.route(cach, '/tt/api/thu/kho', mo=True)(lambda x: nem(sqlite3.OperationalError('BIMAT disk full')))
@nen.route('POST', '/tt/api/thu/sau', mo=True)
def sau(x):
    x.sau += [lambda: da.append(1), lambda: nem(RuntimeError('BIMAT sau')), lambda: da.append(2)]
    return {'xong': 1}
sv = mc.S(('127.0.0.1', 0), mc.H)
threading.Thread(target=sv.serve_forever, daemon=True).start()
def goi(cach, duoi):
    h = http.client.HTTPConnection('127.0.0.1', sv.server_address[1], timeout=20)
    h.request(cach, '/tt/api/thu/' + duoi, b'{}' if cach == 'POST' else None, {'X-CRM': '1'})
    r = h.getresponse(); chu = r.read().decode()
    # Gọi tiếp trên cùng đường nối: chỉ trả lời được khi việc làm sau của lượt trước đã xong
    h.request('GET', '/healthz'); song = h.getresponse(); song.read(); h.close()
    return [r.status, chu, song.status]
kq = {f'{c} {d}': goi(c, d) for c, d in (('GET', 'hong'), ('POST', 'hong'), ('GET', 'kho'), ('POST', 'kho'), ('POST', 'sau'))}
kq['da'], kq['nk'] = da, nk[:]
for i, vai in ((1, 'chu'), (2, 'thanh_vien'), (3, 'nhan_su')):
    nen.chen(nen.db(), 'tai_khoan', {'id': i, 'ten': f'Người {i}', 'ten_dang_nhap': f'nguoi{i}', 'mk': 'x', 'vai_he_thong': vai, 'tao': 'x'})
tin = lambda: [list(r) for r in nen.db().execute("SELECT tai_khoan_id,tieu FROM tb_tin WHERE loai='he_thong' ORDER BY id")]
def loi(van, ngay, tt='moi', muc='loi', cuoi=''):
    c = so_loi.mo()
    c.execute("INSERT INTO su_co(van,ma,nguon,muc,loai,noi,loi,dau,dau_tien,cuoi,tt) VALUES(?,'mau','may_chu',?,'KeyError','x','x','[]',?,?,?)", (van, muc, ngay, cuoi or ngay, tt)); c.commit(); c.close()
nay = nen.hom_nay()
loi('cu', '2020-01-01T08:00:00'); loi('sua', nay + 'T08:00:00', 'da_sua'); loi('nhe', nay + 'T08:00:00', muc='canh_bao')
tb._soi_he_thong(); kq['yen'] = tin()
loi('moi', nay + 'T08:00:00'); loi('lai', '2020-01-01T08:00:00', 'tai_phat', cuoi=nay + 'T09:00:00')
tb._soi_he_thong(); loi('moi2', nay + 'T10:00:00'); tb._soi_he_thong(); kq['co'] = tin()
kq['thu'] = [tb._thu(lambda e=e: nem(e)) for e in (nen.Loi('x'), sqlite3.OperationalError('x'), OSError('x'), ValueError('x'), KeyError('x'), TypeError('x'))] + [tb._thu(lambda: 7)]
kq['trang'] = [tb.trang(q) for q in ({}, {'moi': '50', 'trang': '3'}, {'moi': '7', 'trang': '0'}, {'moi': 'x', 'trang': '-1'}, {'trang': '٣'}, {'trang': '9' * 30})]
kq['loai'] = [k for k, v in tb.LOAI.items() if len(v) != 8 or v[5] not in ('gap', 'lam', 'biet') or not all(v[:2] + v[3:5])]
print('@@' + json.dumps(kq)); sys.stdout.flush(); os._exit(0)
"""

# Trình duyệt giả tối thiểu, chạy core.js, noi-lai.js thật. kich: việc máy chủ làm ở từng lượt gọi
CORE = r"""
const vm = require('vm'), fs = require('fs');
const gia = () => new Proxy(function () { }, { get: (t, k) => k in t && k !== 'name' && k !== 'length' ? t[k] : k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? function* () { } : k === 'length' ? 0 : k === 'then' ? undefined : (t[k] = gia()), set: (t, k, v) => { t[k] = v; return true; }, apply: () => gia(), construct: () => gia(), has: () => true });
const thu = async (kich, viec) => {
  const goi = [], bao = [], lop = class { observe() { } }, kho = { getItem: () => null, setItem() { }, removeItem() { } }, d = gia();
  d.documentElement = gia(); d.documentElement.dataset = { goc: '/x' }; d.hidden = false; d.querySelector = () => null; d.querySelectorAll = () => []; d.activeElement = null; d.addEventListener = () => { };
  const w = { document: d, console, URLSearchParams, structuredClone, Map, Set, Date, AbortSignal, Event, setTimeout: f => setTimeout(f, 0), clearTimeout, setInterval: () => 0, requestAnimationFrame: () => 0, matchMedia: () => ({ matches: false, addEventListener() { } }), navigator: { onLine: true }, performance,
    location: { hash: '#don', pathname: '/x/', search: '', href: '' }, history: { replaceState(s) { this.state = s; }, pushState(s) { this.state = s; }, state: null }, localStorage: kho, sessionStorage: kho, innerWidth: 1200, innerHeight: 800, scrollY: 0, scrollTo() { }, MutationObserver: lop, ResizeObserver: lop, IntersectionObserver: lop, HTMLElement: lop, Element: lop, HTMLDialogElement: lop,
    CSS: { supports: () => true, escape: s => s }, getComputedStyle: () => gia(), addEventListener() { }, dispatchEvent() { }, baoLoi: e => bao.push(e.mang || e.ma || e.name),
    fetch: async (u, o = {}) => { goi.push([o.method || 'GET', o.headers || {}]); const [ma, chu, dau] = kich[Math.min(goi.length, kich.length) - 1]; if (ma === 'cham') throw Object.assign(new Error('x'), { name: 'TimeoutError' });
      const r = { ok: ma < 300, status: ma, headers: { get: k => k === 'ETag' ? dau || null : null }, clone: () => r, text: async () => { if (chu === null) throw new TypeError('đứt'); return chu; } }; return r; } };
  w.window = w.self = w.globalThis = w; vm.createContext(w); vm.runInContext(process.argv.slice(2).map(f => fs.readFileSync(f, 'utf8')).join('\n') + '\n;globalThis.__ = { api };', w);
  const kq = []; for (const f of viec) try { kq.push([200, '', await f(w.__.api)]); } catch (e) { kq.push([e.ma || e.mang || e.name, e.message]); }
  return { kq, goi, bao };
};
const doc = a => a.get('/api/a'), ghi = a => a.post('/api/luu', { n: 1 }), ghi2 = a => a.post('/api/luu', { n: 2 });
(async () => { console.log(JSON.stringify({
  dut: await thu([[200, null], [200, '{"n":5}']], [doc]), dut_mai: await thu([[200, null]], [doc]), rac: await thu([[200, '{"n":']], [doc]), rac_ghi: await thu([[200, '<html>']], [ghi]),
  ghi_dut: await thu([[200, null], [200, '{"n":1}'], [200, '{}']], [ghi, ghi, ghi2]), ghi_cham: await thu([['cham']], [ghi]), doc_cham: await thu([['cham']], [doc]),
  y_cu: await thu([[200, '{"n":7}', '"d1"'], [304, ''], [200, '{"n":8}', '"d2"'], [304, '']], [doc, doc, doc, doc]) })); process.exit(0); })();
"""
BAO = r"""
const vm = require('vm'), ma = require('fs').readFileSync(0, 'utf8');
const thu = async (e, mang = true) => { const gui = [], w = { console: { error() { } }, JSON, Date, navigator: { userAgent: 'Chrome/1', onLine: mang }, location: { hash: '#don?q=1' }, addEventListener() { }, document: { documentElement: { dataset: { ma: 'x', goc: '/x' } }, querySelector: () => null, scripts: [] }, fetch: async (u, o) => { gui.push(JSON.parse(o.body)); return {}; } };
  w.window = w; vm.createContext(w); vm.runInContext(ma, w); w.baoLoi(vm.runInContext(e, w), true); for (let i = 0; i < 20; i++) await new Promise(x => setImmediate(x)); return gui.map(g => [g.loai, g.loi, g.duong, g.man]); };
const ten = (n, c = 'x') => `Object.assign(new Error(${JSON.stringify(c)}), { name: '${n}' })`, m = o => `Object.assign(new Error('x'), ${JSON.stringify(o)})`;
(async () => console.log(JSON.stringify({ qua_gio: await thu(ten('TimeoutError')), qua_gio_mat_mang: await thu(ten('TimeoutError'), false), bo: [await thu(ten('AbortError')), await thu(ten('InvalidStateError', 'Transition was aborted because of invalid state')), await thu(ten('InvalidStateError', 'Transition was skipped'))],
  khac: await thu(ten('InvalidStateError', 'Khác hẳn')), nhac: [await thu(m({ ma: 400 })), await thu(m({ ma: 403 })), await thu(m({ ma: 500 }))], noi: await thu(m({ ma: 502, duong: '/api/don' })), cham: await thu(m({ mang: 'cham', duong: '/api/don' })), mat: await thu(m({ mang: 'mat' })) })))();
"""


def con(lenh, vao=None, **mt):
    r = subprocess.run(lenh, input=vao, capture_output=True, text=True, encoding='utf-8', timeout=60, env={**os.environ, **mt})
    return r.stdout, r.stderr[-900:]


with May(0) as m:
    kt = m.kt
    chu, hr, a = (m.nguoi(t) for t in ('chu', 'hr', 'a'))
    T = '/tt/api/'

    # ---------- may_chu.py, thong_bao.py: cố ý làm hỏng, ở tiến trình riêng ----------
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
        os.makedirs(os.path.join(tam, 'du_an'))
        ra, vet = con([sys.executable, '-X', 'utf8', '-B', '-c', HONG, GOC], HP_DU_LIEU=tam, HP_DU_AN=os.path.join(tam, 'du_an'))
    d = json.loads(ra.split('@@')[1]) if '@@' in ra else {}
    kt('phần cố ý làm hỏng chạy được', bool(d), vet)
    if d:
        cau = {k: json.loads(v[1]).get('loi', '') for k, v in d.items() if ' ' in k}
        kt('hỏng bất ngờ: mã 500, đường nối vẫn dùng tiếp được', all(d[k][::2] == [500, 200] for k in cau if k != 'POST sau'), d)
        kt('hỏng bất ngờ: không lộ chi tiết máy chủ ra ngoài, nhật ký có ghi đường gọi', 'BIMAT' not in json.dumps([v for k, v in d.items() if ' ' in k]) and {'GET /tt/api/thu/hong', 'POST /tt/api/thu/hong', 'POST /tt/api/thu/kho'} <= set(d['nk']), d)
        kt('đọc hỏng thì nói dữ liệu không sao, ghi hỏng thì nói chưa lưu', 'Dữ liệu không bị ảnh hưởng' in cau['GET hong'] and 'chưa được lưu' in cau['POST hong'] and 'chưa được lưu' in cau['POST kho'], cau)
        kt('việc làm sau khi trả lời bị hỏng: người gọi vẫn nhận đúng, việc sau đó vẫn chạy, có ghi nhật ký', d['POST sau'] == [200, '{"xong":1}', 200] and d['da'] == [1, 2] and 'Việc làm sau khi trả lời bị lỗi' in d['nk'], d)
        kt('lỗi cũ, đã sửa, chỉ là cảnh báo thì không báo chuông', d['yen'] == [], d['yen'])
        kt('lỗi mới và lỗi tái phát: một tin một ngày, chỉ Chủ hệ thống nhận', d['co'] == [[1, 'Hôm nay có 2 lỗi phần mềm mới']], d['co'])
        kt('một việc của vòng chuông hỏng thì vòng vẫn đi tiếp', d['thu'] == [None] * 6 + [7], d['thu'])
        kt('chuông: số trang, số dòng lạ về mặc định', d['trang'] == [[10, 1], [50, 3], [10, 1], [10, 1], [10, 1], [10, 1]], d['trang'])
        kt('loại chuông nào cũng khai đủ tám ô, mức đúng', d['loai'] == [], d['loai'])

    # ---------- may_chu.py: gói gửi lên và dấu nội dung ----------
    s, r = a.post(T + 'tc/nhom', {'ten': 'Nhóm \ud83d thử', 'nguoi': [m.nguoi('b').get(T + 'toi')[1]['user']['id']]})
    kt('người đã đăng nhập gửi nửa ký tự lẻ: bỏ nửa đó rồi lưu, không báo lỗi', s == 200 and r['phong']['ten'].split() == ['Nhóm', 'thử'], r)
    kt('biểu tượng đủ hai nửa thì giữ nguyên', a.post(T + 'tc/nhom/sua', {'id': r['phong']['id'], 'ten': 'Nhóm \U0001f600'})[1]['phong']['ten'] == 'Nhóm \U0001f600')

    def goi(cach, duong, than=None, **dau):
        h = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=20)
        h.request(cach, duong, than, {'Cookie': a.ck, 'X-CRM': '1', **{k.replace('_', '-'): v for k, v in dau.items()}})
        r = h.getresponse()
        r = r.status, r.read(), r.getheader('ETag'), r.getheader('Allow')
        h.close()
        return r

    L = T + 'tc/nhom/sua'
    s, than, dau, _ = goi('GET', T + 'viec/ngay')
    kt('đọc số có dấu nội dung; y như cũ thì 304, không gửi lại chữ', s == 200 and dau and goi('GET', T + 'viec/ngay', If_None_Match=dau)[:2] == (304, b''), dau)
    a.post(T + 'viec/ngay/ra', {})
    s, moi, dau2, _ = goi('GET', T + 'viec/ngay', If_None_Match=dau)
    kt('số đổi rồi thì dấu cũ không còn đúng, nhận số mới', s == 200 and dau2 != dau and json.loads(moi)['ra'] and not json.loads(than)['ra'])
    kt('lời từ chối, lệnh ghi không mang dấu nội dung', goi('GET', T + 'nhan-su')[0::2] == (403, None) and goi('POST', T + 'viec/ngay/ra', b'{}')[0::2] == (200, None))
    kt('HEAD vào đường khác: 405, không thân', goi('HEAD', T + 'toi') == (405, b'', None, 'GET, POST'))

    def tho(dau, than=b''):
        with socket.create_connection(('127.0.0.1', m.cong), timeout=20) as k:
            k.sendall((dau + f'\r\nHost: x\r\nX-CRM: 1\r\nCookie: {a.ck}\r\nConnection: close\r\n\r\n').encode() + than)
            b = b''
            while x := k.recv(65536):
                b += x
        return b.count(b'HTTP/1.1 '), int(b.split()[1]), b.partition(b'\r\n\r\n')[2]

    nhom_cu = r['phong']['id']
    sua = json.dumps({'id': nhom_cu, 'ten': 'Lọt qua'}).encode()
    P = f'POST {L} HTTP/1.1\r\n'
    kq = [tho(P + f'Transfer-Encoding: chunked\r\nContent-Length: {len(sua)}', sua), tho(P + f'Content-Length: {len(sua)}\r\nContent-Length: {len(sua)}', sua), tho(P + 'Content-Length: -5', sua), tho(P + 'Content-Length: +5', sua),
          tho(P + 'Content-Length: ' + '9' * 13, sua), tho(f'GET {T}toi HTTP/1.1\r\nContent-Length: {len(sua)}', sua)]
    kt('đầu gói lạ, hai độ dài, đọc số mà kèm thân: 400 đúng một câu trả lời', all(i[:2] == (1, 400) and 'loi' in json.loads(i[2]) for i in kq), kq)
    kt('gói lạ không ghi được gì', next(p['ten'] for p in a.get(T + 'tc/phong')[1]['phong'] if p['id'] == nhom_cu) == 'Nhóm \U0001f600')

    # ---------- tai_khoan.py: mật khẩu dễ đoán ở từng lối đặt ----------
    S, TOT = T + 'nhan-su/', 'thuyen-xanh-qua-song'
    YEU = ('a' * 14, '12345678901234', 'abcabcabcabcabc', '98765432109876', 'Mat-Khau@2026!', 'NhanVien@123456', 'mau.thu.hai', 'Mẫu Thử Hai 2026')
    moi = {'ten': 'Mẫu Thử Hai', 'ten_dang_nhap': 'mau.thu.hai@vi-du.vn'}
    de = lambda kq: all(s == 400 and ('dễ đoán' in r['loi'] or 'khi dò' in r['loi']) for s, r in kq)  # noqa: E731 - không phải bị chê ngắn
    dem = lambda: len(chu.get(S[:-1])[1]['ds'])  # noqa: E731
    n = dem()
    kq = [hr.post(S + 'luu', moi | {'mat_khau': y}) for y in YEU]
    kt('thêm người: mật khẩu dễ đoán bị từ chối, không tạo tài khoản', de(kq) and dem() == n, kq)
    s, r = hr.post(S + 'luu', moi | {'mat_khau': TOT})
    kt('thêm người: mật khẩu tốt thì được', s == 200 and dem() == n + 1, r)
    t = type(a)(m.cong)
    vao = lambda mk: type(a)(m.cong).post(T + 'vao', {'ten_dang_nhap': moi['ten_dang_nhap'], 'mat_khau': mk})[0]  # noqa: E731
    kt('vào được bằng mật khẩu đó', t.post(T + 'vao', {'ten_dang_nhap': moi['ten_dang_nhap'], 'mat_khau': TOT})[0] == 200)
    kq = [(u.post(d_, o | {k: y})) for y in YEU for u, d_, o, k in ((t, T + 'doi-mk', {'cu': TOT}, 'moi'), (hr, S + 'mk', {'id': r['id']}, 'mat_khau'))]
    kt('tự đổi, quản trị đặt hộ: mật khẩu dễ đoán đều bị từ chối', de(kq), kq)
    kt('bị từ chối thì mật khẩu cũ còn dùng, không ai bị đăng xuất', t.get(T + 'toi')[1]['user']['id'] == r['id'] and vao(TOT) == 200)
    kt('đặt hộ mật khẩu tốt: phiên cũ mất, mật khẩu cũ hết dùng', hr.post(S + 'mk', {'id': r['id'], 'mat_khau': TOT + '-moi'})[0] == 200 and t.get(T + 'nhip')[0] in (401, 404) and (vao(TOT), vao(TOT + '-moi')) == (401, 200))

    # ---------- tep.py: khai gói tải sau ----------
    from trung_tam import tep  # noqa: E402

    def doc(d_):
        with open(tep._duong(d_), encoding='utf-8') as f:
            return f.read()

    thieu = [f'/tt/{t_[-3:].strip(".")}/{t_}' for t_ in tep.JS + tep.CSS if not os.path.isfile(tep._duong(f'/tt/{t_.rpartition(".")[2]}/{t_}') or '')]
    kt('tệp nào khai trong gói cũng có thật, không khai trùng', not thieu and len(set(tep.JS)) == len(tep.JS) and len(set(tep.CSS)) == len(tep.CSS), thieu)
    sau = [t_ for v in tep.SAU.values() for t_ in v]
    kt('gói tải sau: mỗi tệp ở đúng một gói, tên nào cũng có trong danh sách của trang', len(set(sau)) == len(sau) and not [t_ for t_ in sau if t_ + '.js' not in tep.JS and t_ + '.css' not in tep.CSS], [t_ for t_ in sau if t_ + '.js' not in tep.JS])
    kt('hàm khai cho màn khác gọi thì tệp đó có đặt hàm, và tệp nằm ở gói tải sau', not [(t_, h) for t_, ds in tep.HAM_SAU.items() for h in ds if t_ not in sau or not re.search(rf'App\.{h} = |App, \{{[^}}]*\b{h}\b|\b{h}\s*[:(]', doc(f'/tt/js/{t_}.js'))])
    kt('hình trong bộ lọc: nạp sau core.js và được gọi ngay khi trang mở', tep.JS.index('loc-hinh.js') > tep.JS.index('core.js') and 'bietNguoi' in tep.HAM_SAU.get('loc-hinh', ()) and 'App.bietNguoi(' in tep._TAI_NGAM)

    # ---------- core.js, bao-loi.js ----------
    if not NODE:
        print('core.js, bao-loi.js: CHƯA thử, máy này không có Node')
    else:
        with tempfile.TemporaryDirectory() as tam:
            with open(os.path.join(tam, 'thu.cjs'), 'w', encoding='utf-8') as f:
                f.write(CORE)
            ra, vet = con([NODE, f.name, os.path.join(JS_LOI, 'core.js'), os.path.join(JS_LOI, 'noi-lai.js')])
        d = json.loads(ra) if ra.strip() else {}
        kt('chạy được core.js', bool(d), vet)
        if d:
            kt('đọc số bị đứt giữa chừng: tự gọi lại một lần, không coi là rỗng', d['dut']['kq'] == [[200, '', {'n': 5}]] and len(d['dut']['goi']) == 2 and d['dut_mai']['kq'][0][0] == 'mat' and len(d['dut_mai']['goi']) == 2, d['dut_mai'])
            kt('máy chủ trả 200 mà chữ cụt hay không phải số liệu: báo lỗi, không coi là rỗng', [d[k]['kq'][0][0] for k in ('rac', 'rac_ghi')] == [502, 502] and len(d['rac_ghi']['goi']) == 1, d['rac'])
            g, lan = d['ghi_dut'], [i[1].get('X-Lan') for i in d['ghi_dut']['goi']]
            kt('lưu mà đứt lúc chờ trả lời: không tự gửi lại, nói có thể đã lưu', 'có thể đã lưu rồi' in g['kq'][0][1] and 'có thể đã lưu rồi' in d['ghi_cham']['kq'][0][1] and len(d['ghi_cham']['goi']) == 1 and len(g['goi']) == 3, g)
            kt('bấm lại đúng lệnh đó thì cùng mã lượt, lệnh khác thì mã khác', lan[0] and lan[0] == lan[1] != lan[2], lan)
            kt('đọc quá giờ: báo mạng chậm, không gọi thêm', d['doc_cham']['kq'][0][0] == 'cham' and len(d['doc_cham']['goi']) == 1 and 'có thể đã lưu' not in d['doc_cham']['kq'][0][1], d['doc_cham'])
            kt('304 thì dùng lại số đang giữ, luôn gửi dấu mới nhất', d['y_cu']['kq'] == [[200, '', {'n': i}] for i in (7, 7, 8, 8)] and [i[1].get('If-None-Match') for i in d['y_cu']['goi']] == [None, '"d1"', '"d1"', '"d2"'], d['y_cu'])
        with open(os.path.join(JS_LOI, 'bao-loi.js'), encoding='utf-8') as f:
            ma = f.read()
        ra, vet = con([NODE, '-e', BAO], ma)
        d = json.loads(ra) if ra.strip() else {}
        kt('chạy được bao-loi.js', bool(d), vet)
        if d:
            kt('quá giờ: ghi là Chậm, đang mất mạng thì không ghi', [i[0] for i in d['qua_gio']] == ['Chậm'] and d['qua_gio_mat_mang'] == [] and d['cham'] == [['Chậm', 'Quá thời gian chờ', '/api/don', 'don']] and d['mat'] == [], d)
            kt('trình duyệt bỏ hiệu ứng chuyển trang, lượt gọi bị hủy: không ghi sổ; lỗi khác cùng loại vẫn ghi', d['bo'] == [[]] * 3 and [i[:2] for i in d['khac']] == [['InvalidStateError', 'Khác hẳn']], d)
            kt('lời nhắc dưới 500 và 500 không ghi, trên 500 là mất nối dự án', d['nhac'] == [[]] * 3 and d['noi'] == [['Mất nối dự án', 'Mã 502', '/api/don', 'don']], d)
        kt('bao-loi.js nằm đầu gói nên phải mở bằng use strict', tep.JS[0] == 'bao-loi.js' and ma.lstrip('\ufeff').startswith("'use strict';"))

    # YC-124, YC-125: khung trang nghe bấm ở mọi thẻ có tên này, màn nào dùng trùng thì bấm vào là bật nhầm menu của khung
    doc = {t: open(t, encoding='utf-8').read() for g in ('loi', 'trung_tam') for t in glob.glob(os.path.join(GOC, g, 'web', 'js', '*.js'))}
    doc.update({t: open(t, encoding='utf-8').read() for t in glob.glob(os.path.join(GOC, 'du_an', '*', 'web', 'js', '*.js'))})
    khung = [t for t in doc if os.path.basename(t) == 'khoi-dong.js']
    ten = {n for t in khung for n in re.findall(r"on\(goc, 'click', '\[(data-[a-z-]+)\]'", doc[t])} | {'data-tai-lai'}
    # được dùng lại có chủ ý: core.js là nút Tải lại, nút Ghim menu của khung, don.js nằm trong hộp thoại ngoài khung, cham-nhanh.js chỉ tìm chỗ chèn nút
    duoc = {('core.js', 'data-tai-lai'), ('core.js', 'data-mo-ghim'), ('don.js', 'data-them-khach'), ('cham-nhanh.js', 'data-mo-tim'), ('cham-nhanh.js', 'data-them-khach')}
    trung = sorted({(os.path.basename(t), n) for t, m in doc.items() if t not in khung for n in ten if re.search(n + r'(?![a-z-])', re.sub(r'(?m)//.*$', '', m))} - duoc)
    kt('tên nút của khung trang không bị màn nào dùng trùng', len(khung) == 2 and len(ten) >= 6 and not trung, trung)
