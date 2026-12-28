"""Kiểm phần tự nối lại lúc máy chủ lên bản mới (loi/web/js/noi-lai.js), chạy đúng tệp thật trong node với đồng hồ giả.
Chạy: python -X utf8 -B trung_tam/kiem/noi_lai_kiem.py"""
import json
import os
import re
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
so, sai = 0, []


def kt(ten, dung, ct=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  HỎNG ', ten, str(ct)[:900])


def doc(*p):
    with open(os.path.join(GOC, *p), encoding='utf-8-sig') as f:
        return f.read()


GIA = r"""
const fs = require('fs'), vm = require('vm'), ma = fs.readFileSync(0, 'utf8');
/* Mỗi tình huống một trang mới, đồng hồ giả: kich(url, o, lan) quyết định máy chủ trả gì */
const trang = async (kich, viec, ma_ = 'tt', goc = '') => {
  let gio = 0, hen = [], id = 0; const goi = [], dai = [], toast = [], su = []; let mo = 0, tai = 0;
  const con = [], phan = () => ({ dataset: {}, setAttribute() { }, set textContent(v) { this._t = v; dai.push([gio, v]); }, get textContent() { return this._t; }, togglePopover() { }, remove() { con.splice(con.indexOf(this), 1); dai.push([gio, null]); } });
  const w = { console, Promise, Set, Map, JSON, Math, Object, String, RegExp, Error, GOC: goc, navigator: { onLine: true }, AbortSignal: { timeout: () => 0 }, Event: class { constructor(t) { this.type = t; } }, dispatchEvent: e => su.push(e.type),
    Date: { now: () => 1e12 + gio }, setTimeout: (f, ms) => { hen.push([gio + ms, ++id, f]); return id; }, location: { reload: () => { tai++; } },
    document: { documentElement: { dataset: { ma: ma_ } }, createElement: phan, body: { append: e => con.push(e) } }, $: () => null, $$: () => [], App: { toast: c => toast.push(c), lamMoi() { mo++; } },
    fetch: async (url, o = {}) => { goi.push([gio, url, o.method || 'GET']); const r = kich(url, o, goi.filter(g => g[1] === url).length, gio); if (r === 'dut') throw Object.assign(new TypeError('Failed to fetch')); if (r === 'cham') throw Object.assign(new Error('x'), { name: 'TimeoutError' });
      const [st, chu] = r, tl = { status: st, ok: st < 400, text: async () => chu || '', clone: () => tl }; return tl; } };
  vm.createContext(w); vm.runInContext(ma + ';globalThis.N = NoiLai', w);
  let xong = false, kq; viec(w.N, w).then(x => { kq = x; xong = true; }, e => { kq = 'LỖI ' + (e.name + ' ' + e.message); xong = true; });
  const nghi = () => new Promise(x => setImmediate(x));
  for (let i = 0; i < 4000 && gio < 400000; i++) { for (let k = 0; k < 4; k++) await nghi(); if (xong && !hen.some(h => h[0] - gio < 20000)) break; hen.sort((a, b) => a[0] - b[0] || a[1] - b[1]); const h = hen.shift(); if (!h) break; gio = Math.max(gio, h[0]); h[2](); }
  for (let k = 0; k < 4; k++) await nghi();
  return { kq, goi, dai, toast, su, tai, con: con.length, gio };
};
const NHIP = u => u.endsWith('/nhip'), lui = n => (u, o, lan, gio) => gio < n ? [502] : [200, 'ok'], G = () => ({}), P = () => ({ method: 'POST' }), st = r => r.status;
(async () => {
  const r = {};
  r.doc = await trang(lui(9000), N => N.tai('/tt/api/a', G).then(st));
  r.nhanh = await trang(lui(500), N => N.tai('/tt/api/a', G).then(st));
  r.ghi = await trang(lui(9000), N => N.tai('/tt/api/luu', P).then(st));
  r.dut = await trang((u, o, l, gio) => gio < 5000 ? 'dut' : [200], N => N.tai('/tt/api/a', G).then(st));
  r.ghi_dut = await trang((u, o, l, gio) => gio < 5000 ? 'dut' : [200], N => N.tai('/tt/api/luu', P).then(st));
  r.cham = await trang(() => 'cham', N => N.tai('/tt/api/a', G).then(st));
  r.tat = await trang(u => [503, '{"loi":"Dự án đang tắt"}'], N => N.tai('/x/api/a', G).then(st), 'x', '/x');
  r.mo_lai = await trang((u, o, l, gio) => gio < 5000 ? [503, '{"loi":"Dự án đang mở lại, thử lại sau ít giây"}'] : [200], N => N.tai('/x/api/a', G).then(st), 'x', '/x');
  r.pos = await trang(u => [502, '{"loi":"POS Cake đang bận"}'], N => N.tai('/x/api/a', G).then(st), 'x', '/x');
  r.dong = await trang(lui(20000), N => Promise.all(Array.from({ length: 12 }, (_, i) => N.tai('/tt/api/a' + i, G).then(st))));
  r.lau = await trang(lui(150000), N => N.tai('/tt/api/a', G).then(st));
  r.trang = await trang(lui(9000), N => N.taiTrang());
  console.log(JSON.stringify(r));
})();
"""
r = subprocess.run(['node', '-e', GIA], input=doc('loi', 'web', 'js', 'noi-lai.js'), capture_output=True, text=True, encoding='utf-8', timeout=120)
if r.returncode:
    sys.exit('Không chạy được node: ' + r.stderr[-1500:])
d = json.loads(r.stdout)
goi = lambda k, duoi: [g for g in d[k]['goi'] if g[1].endswith(duoi)]
chu = lambda k: [x[1] for x in d[k]['dai'] if x[1]]
CAU = 'CRM đang lên bản mới, tự nối lại sau vài giây'
kt('lệnh đọc gặp 502: chờ sống lại, tự gọi lại, trả đúng số', d['doc']['kq'] == 200 and len(goi('doc', '/a')) == 2, d['doc'])
kt('hiện đúng một dải, đúng câu, sống lại thì tắt', chu('doc') == [CAU] and d['doc']['con'] == 0, d['doc']['dai'])
kt('nối lại được trong nháy mắt thì không hiện dải', d['nhanh']['kq'] == 200 and not chu('nhanh'), d['nhanh'])
kt('sống lại thì báo cho chat, chuông nối lại ngay', d['doc']['su'] == ['noi-lai'])
kt('lệnh ghi gặp 502: gọi đúng một lần, trả lỗi ngay, không tự gửi lại', d['ghi']['kq'] == 502 and len(goi('ghi', '/luu')) == 1 and goi('ghi', '/luu')[0][0] == 0, d['ghi'])
kt('lệnh ghi: có dải, nối lại xong thì nhắc xem đã lưu chưa, không hứa bấm lại không bị trùng', chu('ghi') == [CAU] and len(d['ghi']['toast']) == 1 and 'chưa chắc đã lưu' in d['ghi']['toast'][0], d['ghi'])
kt('đứt nối: câu khác, lệnh đọc vẫn tự gọi lại', d['dut']['kq'] == 200 and chu('dut') == ['Chưa nối được với CRM, tự nối lại sau vài giây'], d['dut'])
kt('đứt nối lúc ghi: báo lỗi, gọi đúng một lần', d['ghi_dut']['kq'].startswith('LỖI TypeError') and len(goi('ghi_dut', '/luu')) == 1, d['ghi_dut'])
kt('mạng chậm quá giờ thì không phải chuyện này: báo như cũ', d['cham']['kq'].startswith('LỖI TimeoutError') and not chu('cham'), d['cham'])
kt('dự án bị tắt hẳn: không nói là đang lên bản mới', d['tat']['kq'] == 503 and not chu('tat') and len(d['tat']['goi']) == 1, d['tat'])
kt('dự án đang mở lại: chờ rồi tự gọi lại, hỏi thăm đúng dự án đó', d['mo_lai']['kq'] == 200 and all(g[1] == '/x/api/nhip' for g in d['mo_lai']['goi'][1:-1]), d['mo_lai'])
kt('POS, Facebook bận cũng trả 502 nhưng có lời: đưa thẳng lời đó', d['pos']['kq'] == 502 and not chu('pos') and len(d['pos']['goi']) == 1, d['pos'])
kt('mười hai lệnh cùng chờ: chung một vòng hỏi thăm', d['dong']['kq'] == [200] * 12 and len(goi('dong', '/nhip')) < 12, len(goi('dong', '/nhip')))
kt('quá một phút: đổi câu, quá 90 giây thì trả lỗi cho màn, vẫn hỏi tiếp tới khi sống lại', any('chưa trở lại' in x for x in chu('lau')) and d['lau']['kq'] == 502 and d['lau']['su'] == ['noi-lai'] and d['lau']['con'] == 0, d['lau']['dai'])
kt('hỏi thăm giãn dần, không dồn máy chủ', len(goi('lau', '/nhip')) < 32, len(goi('lau', '/nhip')))
kt('mở lại trang: chờ máy chủ sống rồi mới mở', d['trang']['tai'] == 1 and d['trang']['gio'] >= 9000, d['trang'])

# Hai câu của máy chủ mà noi-lai.js nhận ra phải còn đúng chữ
mau = re.compile(re.search(r'/(\^Dự án [^/]+)/', doc('loi', 'web', 'js', 'noi-lai.js'))[1])
cau = re.findall(r"'(Dự án [^']+)'", doc('trung_tam', 'may_chu.py').split('def dang_tat')[1].split('\nclass ')[0])
kt('câu của máy chủ lúc dự án mở lại khớp với phần nhận ra ở trình duyệt', [bool(mau.search(c)) for c in cau] == ['đang tắt' not in c for c in cau] and len(cau) == 3, cau)

# Nơi gọi máy chủ phải đi qua NoiLai, và tệp phải nằm ở gói đầu của cả hai
from trung_tam import tep  # noqa: E402
kt('Trung tâm: nạp ngay sau core.js, ở gói đầu', tep.JS.index('noi-lai.js') == tep.JS.index('core.js') + 1 and not any('noi-lai' in v for v in tep.SAU.values()))
chi_muc = doc('loi', 'web', 'index.html')
kt('dự án: nạp ngay sau core.js, dự án Dịch vụ cũng có', '<script src="/js/core.js"></script>\n<script src="/js/noi-lai.js"></script>' in chi_muc and "'noi-lai'" in doc('loi', 'crm', 'giao_dien.py').split('CHUNG = ')[1].split('}')[0])
core = doc('loi', 'web', 'js', 'core.js')
kt('lệnh đọc, ghi của mọi màn, chat và phần gọi Trung tâm đều qua đây', 'r = await NoiLai.tai(' in core and 'NoiLai.tai(' in doc('loi', 'web', 'js', 'trao-doi.js') and 'NoiLai.tai(' in doc('loi', 'web', 'js', 'khoi-dong.js'))
kt('không chỗ nào tự mở lại trang mà chưa hỏi máy chủ', not re.search(r'location\.reload\(\)', core))

# Trang mở từ trước lúc lên bản mới: lỗi do nửa cũ gặp nửa mới không ghi Sổ lỗi, phần Chat bản mới không nạp vào trang cũ
CU = r"""
const fs = require('fs'), vm = require('vm'), [bao, chat] = JSON.parse(fs.readFileSync(0, 'utf8'));
const nghi = async () => { for (let i = 0; i < 20; i++) await new Promise(x => setImmediate(x)); };
const nen = (lech, them) => { const gui = [], w = { console: { error() { }, log() { } }, JSON, Date, navigator: { userAgent: 'Chrome/1', onLine: true }, location: { hash: '#chat-nb?p=5' }, addEventListener: (t, f) => { (w._n[t] ||= []).push(f); }, _n: {}, fetch: async (u, o) => { gui.push(JSON.parse(o.body)); return {}; }, ...them }; w.window = w; vm.createContext(w);
  if (lech !== null) vm.runInContext('const App = {}', w), w._l = lech, vm.runInContext('App.lechBan = async () => { if (_l === "hong") throw new Error("x"); return _l; }', w); return [w, gui]; };
const loi = async (lech, e) => { const [w, gui] = nen(lech, { document: { documentElement: { dataset: { ma: 'x', goc: '/x' } }, querySelector: () => null, scripts: [] } }); vm.runInContext(bao, w); for (const f of w._n.error) f(vm.runInContext(e, w)); await nghi(); return gui.map(g => [g.loai, g.man]); };
const TE = '({ error: new TypeError("Cannot read x") })', TEP = '({ target: { tagName: "SCRIPT", src: "/x/goi/0123456789abcdef.js" } })';
const re = c => `({ error: new ReferenceError(${JSON.stringify(c)}) })`, ZL = re('zaloJSV2 is not defined'), ZI = re("Can't find variable: zaloJSV2"), RE = re('hamCuaCRM is not defined');
const mo = async (lech, tuoi) => {
  const the = [], el = () => ({ append: e => { the.push(e.src || e.href); setImmediate(() => { if (e.src) w.App.NB.man = async () => 'da ve'; e.onload(); }); } });
  const [w] = nen(null, { performance: { now: () => tuoi }, GOC: '/x', $: () => null, $$: () => [], NoiLai: { tai: async () => ({ ok: true, json: async () => ({}) }) }, AbortSignal: { timeout: () => 0 }, AbortController, setTimeout: () => 0, clearTimeout() { }, mangYeu: () => true, Blob, localStorage: {}, document: { documentElement: { dataset: { ma: 'x' } }, title: '', addEventListener() { }, createElement: () => ({ remove() { } }), head: el() } });
  w.App = { veMan() { }, page: (id, d) => { w._p = d; }, lechBan: async () => { w._hoi = 1; return lech; }, duocVao: () => true }; vm.runInContext(chat, w);
  let kq; try { kq = await w._p.render({}, {}); } catch (e) { kq = 'LỖI ' + e.message; } return [kq, the.length, !!w._hoi]; };
(async () => { console.log(JSON.stringify({ te: await loi(false, TE), te_cu: await loi(true, TE), tep: await loi(false, TEP), tep_cu: await loi(true, TEP), hong: await loi('hong', TE), som: await loi(null, TEP), zalo: await loi(false, ZL), ios: await loi(false, ZI), khac: await loi(false, RE), moi: await mo(false, 5000), lau: await mo(false, 9e5), cu: await mo(true, 9e5) })); })();
"""
r = subprocess.run(['node', '-e', CU], input=json.dumps([doc('loi', 'web', 'js', 'bao-loi.js'), doc('loi', 'web', 'js', 'trao-doi.js')]), capture_output=True, text=True, encoding='utf-8', timeout=60)
if r.returncode:
    sys.exit('Không chạy được node: ' + r.stderr[-1500:])
d = json.loads(r.stdout)
kt('trang đúng bản: lỗi mã và tệp không tải được vẫn ghi sổ, đúng tên màn', d['te'] == [['TypeError', 'chat-nb']] and d['tep'] == [['Không tải được tệp', 'chat-nb']], d)
kt('trang của bản trước: không ghi sổ', d['te_cu'] == d['tep_cu'] == [], d)
kt('không hỏi được bản, hoặc phần mềm chưa nạp xong: vẫn ghi sổ, không nuốt lỗi', len(d['hong']) == len(d['som']) == 1, d)
kt('lỗi của mã do trình duyệt trong Zalo chèn vào: không ghi sổ, tên khác thì vẫn ghi', d['zalo'] == d['ios'] == [] and d['khac'] == [['ReferenceError', 'chat-nb']], d)
kt('Chat trên trang vừa mở: nạp ngay, không hỏi thêm', d['moi'] == ['da ve', 2, False], d['moi'])
kt('Chat trên trang mở lâu mà vẫn đúng bản: hỏi một câu rồi nạp', d['lau'] == ['da ve', 2, True], d['lau'])
kt('Chat trên trang bản cũ: không nạp phần mới vào, báo để trang tự mở lại', d['cu'][0].startswith('LỖI Phần mềm vừa có bản mới') and d['cu'][1] == 0, d['cu'])
kt('màn hỏng vì trang cũ thì trang tự mở lại', 'await App.lechBan()' in core and 'if (tuTaiLai()) return' in core)

# Hết phiên lúc đang sang màn khác: đăng nhập lại xong thì màn báo lỗi phải tự tải, màn đang nhập dở thì để yên
HET = r"""
const vm = require('vm'), ma = require('fs').readFileSync(0, 'utf8').match(/App\.hetPhien = \(\) => \{[\s\S]*?\n\};/)[0];
const thu = async (hong, id) => {
  let hop, tai = 0, mo = 0; const w = { html: () => '', o: () => '', location: { reload: () => { mo++; } }, $: s => /data-thu-lai/.test(s) && hong ? {} : null, api: { post: async () => ({}), get: async () => ({ user: { id } }) },
    App: { me: { id: 1 }, modal: x => { hop = x; return { addEventListener() { } }; }, lamMoi() { tai++; }, dangNhap() { } } };
  vm.createContext(w); vm.runInContext(ma, w); w.App.hetPhien(); await hop.luu({}); return [tai, mo, w.App.choDangNhap]; };
(async () => console.log(JSON.stringify([await thu(true, 1), await thu(false, 1), await thu(true, 2)])))();
"""
r = subprocess.run(['node', '-e', HET], input=doc('trung_tam', 'web', 'js', 'khoi-dong.js'), capture_output=True, text=True, encoding='utf-8', timeout=60)
if r.returncode:
    sys.exit('Không chạy được node: ' + r.stderr[-1500:])
d = json.loads(r.stdout)
kt('hết phiên, đăng nhập lại: màn đang báo lỗi tự tải lại', d[0] == [1, 0, False], d)
kt('hết phiên, đăng nhập lại: màn đang nhập dở để yên, người khác vào thì mở lại trang', d[1] == [0, 0, False] and d[2] == [0, 1, False], d)

print(f'noi_lai_kiem.py: {so - len(sai)}/{so} đạt')
sys.exit(1 if sai else 0)
