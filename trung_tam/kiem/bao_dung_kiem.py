"""Kiểm ba chỗ từng báo sai, chạy đúng tệp thật trong node với trang giả:
- loi/web/js/viec.js: kết quả gọi chưa lưu được (409) thì không mở lên đơn, đóng hộp chỉ tải lại màn.
- trung_tam/web/js/doi-tac.js: cổng đang tắt thì nói cổng tắt, không đổ lỗi cho link mời.
- loi/web/js/bao-may.js, chuong.js, trung_tam/web/js/thong-bao.js: danh sách thông báo khớp số trên chuông, mở từ thông báo màn hình thì tin thành đã đọc.
- trung_tam/web/js/ns-don-tu.js: mở đơn từ ngày đã quá hạn gửi thì giữ đúng ngày đó, ca liền không cho chọn buổi.
- trung_tam/web/js/ns-cham-cong.js: qua nửa đêm đã kết thúc ca hôm qua thì không còn báo chưa kết thúc.
Chạy: python -X utf8 -B trung_tam/kiem/bao_dung_kiem.py"""
import json
import os
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
so, sai = 0, []


def kt(ten, dung, ct=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  HỎNG ', ten, str(ct)[:900])


GIA = r"""
const fs = require('fs'), vm = require('vm');
const loi = (ma, chu) => Object.assign(new Error(chu), { ma }), nghi = () => new Promise(r => setImmediate(r));
/* Thứ gì không cần cho bài kiểm thì là vật rỗng: gọi, đọc, gán đều được */
const rong = () => new Proxy(function () { }, { get: (o, k) => k === Symbol.toPrimitive ? () => '' : k === 'then' ? undefined : k === Symbol.iterator ? function* () { } : k in o && k !== 'name' && k !== 'length' ? o[k] : (o[k] = rong()), apply: () => rong(), set: (o, k, v) => (o[k] = v, true) });

/* ---------- Hộp ghi kết quả gọi ---------- */
const ghi = async (traLoi, { chot = false, ngay = false } = {}) => {
  const kq = { taoDon: 0, taiLai: 0, moHop: 0, toast: [], loi: '' }, bam = {}, dong = [], hen = [];
  let hop, moDau = true, lan = 0;
  const post = async () => { const r = traLoi[lan++]; if (r) throw loi(...r); return { ok: true }; };
  const App = new Proxy({ meta: { ket_qua: [], ngoai_le: [], pipeline: [], tu_dong: [], kenh: [], ly_do: [], settings: {} }, lenDon: () => true, dienLoi: () => '', chuSuCo: () => ({ nut: '' }),
    modal: o => { kq.moHop++; hop = o; return d; }, taoDon: async () => { kq.taoDon++; }, lamMoi: () => { kq.taiLai++; }, toast: c => { kq.toast.push(c); return () => { }; } }, { get: (o, k) => k in o ? o[k] : rong(), set: (o, k, v) => (o[k] = v, true) });
  const nut = rong(), form = { requestSubmit() { } };
  const d = { addEventListener: (e, f) => { if (e === 'close') dong.push(f); }, dong: () => { dangMo = false; dong.forEach(f => f()); } };
  let dangMo = true;
  const w = { console, App, api: { get: async () => ({ khach: { id: 1, name: 'Khách', phone: '', consent: '', status: '' }, su_co: [], don: [], viec: [] }), post },
    $: s => s === 'dialog[open]' ? null : s === 'form' ? form : s.startsWith('[name=note]') ? { value: '' } : s.startsWith('[name=next_due]') ? Object.assign(rong(), { value: '' }) : s.startsWith('#trang') ? null : s === 'footer .chinh' ? nut : rong(), $$: () => [],
    on: (el, ev, s, f) => { bam[ev + s] = f; }, html: () => '', icon: () => '', o: () => '', chon: () => '', oNgay: () => '', goiY: () => '', soMang: () => '', ve() { }, homNay: () => '2026-12-28', congNgay: () => '', gioNay: () => '10:00', camUng: () => true,
    document: { addEventListener() { }, hidden: false }, addEventListener() { }, matchMedia: () => ({ matches: false, addEventListener() { } }), location: { hash: '#viec' }, setTimeout: f => { hen.push(f); return hen.length; }, clearTimeout() { }, setInterval() { }, Event: class { }, Date, Object, JSON, Promise, Error, String, Math };
  const ctx = vm.createContext(w); for (const k of ['DUNG', 'SAU_MUA', 'HEN']) w[k] = [];
  for (const k of ['hoSo', 'fmt', 'nvChon', 'phanTrang', 'trong', 'Tam', 'ky', 'Cho', 'TIN']) w[k] ??= rong();
  vm.runInContext(fs.readFileSync(process.argv[2], 'utf8'), ctx);
  await App.ghiNhan({ customer: { id: 1 } });
  if (ngay) { bam['change[name=result]']({ checked: true, value: 'Không nghe máy' }); await hen.at(-1)(); await nghi(); return kq; }
  if (chot) bam['click[data-chot]']();
  for (let i = 0; i < traLoi.length; i++) try { await hop.luu({ result: 'Đã nói chuyện', channel: 'Gọi điện', note: 'ghi chú' }); } catch (e) { kq.loi = e.message; }
  d.dong(); for (let i = 0; i < 5; i++) await nghi();
  return kq;
};

/* ---------- Trang cổng đối tác ---------- */
const cong = async (hash, may) => {
  let chu = ''; const goi = [];
  const el = () => ({ addEventListener() { }, querySelector: () => el(), querySelectorAll: () => [], set innerHTML(v) { chu = v; }, dataset: {}, className: '' });
  const w = { console, URLSearchParams, Promise, Object, Error, JSON, Date, Math, Number, String, Array, clearTimeout, setTimeout, AbortSignal: { timeout: () => 0 }, navigator: { onLine: true }, location: { hash, pathname: '/doi-tac' }, history: { replaceState() { } }, addEventListener() { },
    document: { querySelector: () => el(), querySelectorAll: () => [], addEventListener() { }, body: { dataset: {}, append() { } }, head: { append() { } }, createElement: el },
    fetch: async url => { goi.push(url); const [st, d] = may(url); return { ok: st < 400, status: st, json: async () => d }; } };
  vm.runInContext(fs.readFileSync(process.argv[3], 'utf8'), vm.createContext(w));
  for (let i = 0; i < 12; i++) await nghi();
  return { tieu: (chu.match(/<h2>(.*?)<\/h2>/) || [])[1], chu: chu.replace(/<[^>]+>/g, ' '), goi };
};

/* ---------- Thông báo của tôi ---------- */
const chuong = async () => {
  const hoi = [], gui = [], hen = [], kq = { ve: 0 }, el = Object.assign(rong(), { isConnected: true });
  const loc = { href: 'http://may/?o=1&tb=5#thong-bao', pathname: '/', search: '?o=1&tb=5', hash: '#thong-bao' };
  const tra = { ds: [], tong: 12, chua: 12, gap: 0, lam: 12, moi: null };
  const goi = async (d, o) => { hoi.push([d, o]); return { ...tra, ds: o?.trang === 2 ? [{ id: 1, luc: '2026-12-28T08:00:00', doc: '', muc: 'lam', tieu: 'Tin', duong: '' }] : [] }; };
  let khai; const App = Object.assign(rong(), { me: { id: 5 }, page: (id, p) => { khai = p; }, lamMoi: () => { kq.ve++; } });
  const doc = Object.assign(rong(), { hidden: false, title: '', documentElement: { dataset: { ma: 'tt' } } });
  const w = { console, App, api: { get: goi, _goi: goi, post: async (d, o) => { gui.push([d, o]); return tra; } }, document: doc, location: loc, history: { replaceState(a, b, u) { loc.href = 'http://may' + u; } }, navigator: { userAgent: '' }, localStorage: { getItem: () => null, setItem() { } },
    $: s => s === 'dialog[open],.menu' ? null : s === '[data-than]' ? el : rong(), $$: () => [], on() { }, ve() { }, html: () => '', icon: () => '', An: class { }, soDong: () => 10, phanTrang: () => '', trong: () => '', homNay: () => '2026-12-28', dienThoai: () => false, mangYeu: () => false, MutationObserver: class { observe() { } },
    addEventListener() { }, matchMedia: () => ({ matches: false, addEventListener() { } }), setTimeout: f => { hen.push(f); }, setInterval() { }, clearTimeout() { }, URL, URLSearchParams, Date, Object, JSON, Promise, Error, String, Math, Set };
  w.window = w; const ctx = vm.createContext(w), nap = i => vm.runInContext(fs.readFileSync(process.argv[i], 'utf8'), ctx);
  nap(4); nap(5);
  loc.href = 'http://may/?o=1#thong-bao'; /* Trung tâm dọn địa chỉ trước khi gọi chuông */
  App.BM.vao(); await nghi(); kq.doc = gui.filter(g => g[0].endsWith('tb/doc')).map(g => g[1]);
  App.BM.vao(); await nghi(); kq.docLai = gui.filter(g => g[0].endsWith('tb/doc')).length;
  /* Thẻ báo nổi: tin thường có Đã đọc, tin cần xác nhận thì không; bấm tiêu đề mở nội dung */
  const the = async t => { let n; App.BM.the = i => { n = i; }; tra.moi = { id: 9, luc: new Date().toISOString(), doc: '', muc: 'lam', tieu: 'Tin', nd: '', noi: 'Nhân sự', duong: '/du-an/#don', nut: 'Duyệt đơn', ...t }; w.localStorage.getItem = () => '0'; await App.TB.tai(); w.localStorage.getItem = () => null; tra.moi = null; return n; };
  const toi = [], lamGoc = App.lam; App.roi = d => { toi.push(d); }; App.choDangNhap = false; App.lam = async (b, f) => f(); const dem = () => gui.filter(g => g[0].endsWith('tb/doc') && g[1].id === 9).length;
  const t1 = await the({}), t2 = await the({ xac_nhan: 1 }), t3 = await the({ muc: 'biet' }), d0 = dem();
  await t1.nut[1][1](); const d1 = dem(); await t1.mo(); await nghi(); const d2 = dem(); await t2.mo().catch(() => { });
  kq.the = { nut: [t1, t2, t3].map(t => t.nut.map(i => i[0])), doc: [d1 - d0, d2 - d1, dem() - d2], toi }; App.lam = lamGoc;
  nap(6); await khai.render(rong(), { loc: 'chua', trang: '3' }); kq.trang = hoi.filter(h => h[1]?.trang).map(h => h[1].trang);
  const bao = (chua, an = false) => { hen.length = 0; kq.ve = 0; doc.hidden = an; App.TB.dat({ ...tra, chua }); hen.forEach(f => f()); return kq.ve; };
  kq.bot = bao(11); kq.bang = bao(12); kq.an = bao(11, true); el.isConnected = false; kq.roi = bao(11);
  return kq;
};

/* ---------- Đơn từ, Chấm công: trang giả chỉ nhớ chữ đã vẽ ---------- */
const trangNS = (tep, traLoi, them) => {
  const o = {}, chu = v => v instanceof Array ? v.map(chu).join('') : v == null || v === false || typeof v === 'function' ? '' : String(v), hen = [];
  const lay = s => o[s] ??= Object.assign(rong(), { innerHTML: '', hidden: false });
  const w = { console, Date, Object, Array, JSON, String, Number, Math, Promise, Set, Map, RegExp, QT: false, on() { }, icon: () => '', tre: f => f, $$: () => [], setInterval() { }, setTimeout: f => hen.push(f), history: { replaceState() { } }, location: { hash: '#don-tu?tao=phep', host: 'x' },
    document: { addEventListener() { }, hidden: false }, html: (s, ...v) => s.reduce((a, x, i) => a + x + (i < v.length ? chu(v[i]) : ''), ''), ve: (el, t) => { el.innerHTML = chu(t); return el; }, thuNgay: i => i, _iso: d => d.toISOString().slice(0, 10), congNgay: (i, n) => new Date(Date.parse(i) + n * 864e5).toISOString().slice(0, 10),
    o: (t, v) => chu(v), oNgay: (ten, gt) => `<${ten}=${gt}>`, api: { get: async d => traLoi(d) }, $: s => { const m = s.match(/^\[name=(tu|den)\]$/); return m ? { value: (lay('[data-o]').innerHTML.match(new RegExp(`<${m[1]}=(.*?)>`)) || [])[1] } : lay(s); } };
  for (const k of ['fmt', 'phanTrang', 'trong', 'Tam', 'chon', 'dem', 'soDong', 'oSo', 'nho']) w[k] = rong();
  let man; w.NS = Object.assign(rong(), { DON: { phep: 'Nghỉ phép năm' }, BUOI: { '': 'Cả ngày', sang: 'Buổi sáng', chieu: 'Buổi chiều' } });
  w.App = Object.assign(rong(), { me: { ns: { nv_id: 1 } }, laQT: () => false, la: () => false, diDong: false, page: (ma, m) => { man = m; }, modal: () => Object.assign(rong(), { _chon: false }), form: () => ({ loai: 'phep', buoi: '' }) });
  vm.runInContext(fs.readFileSync(tep, 'utf8'), vm.createContext(w));
  return { o, lay, hen, mo: q => man.render(rong(), q) };
};
const don = async (ngay, lich) => {
  const t = trangNS(process.argv[7], d => d.endsWith('chuan-bi') ? { nay: '2026-12-22', ngay_ke: '2026-12-23', le: [], phep: {}, lui: { '': '2026-12-15', sua_cong: '2026-11-07' }, ca: { lich: Object.fromEntries([1, 2, 3, 4, 5, 6].map(i => [i, lich])) } } : d.endsWith('/dem') ? { don: 0 } : Object.assign(rong(), { ds: [] }));
  await t.mo({ tab: 'toi', tao: 'phep', ngay }); for (const f of t.hen) f(); for (let i = 0; i < 9; i++) await nghi();
  return { tu: (t.lay('[data-o]').innerHTML.match(/<tu=(.*?)>/) || [])[1], anBuoi: t.lay('[data-buoi]').hidden };
};
const quaDem = async ra => {
  const t = trangNS(process.argv[8], d => d.endsWith('/nay') ? { gio: '2026-12-23T00:40:00', hom_nay: '2026-12-23', ngay: '2026-12-22', vao: '2026-12-22T08:30:00', ra, co_ho_so: true, ca: { ten: 'Ca', vao: '08:30', ra: '17:30' }, kq: { tt: 'du', muon: 0 }, don_cho: [], can_bo_sung: [], so_can: 0 } : { ngay: {}, don: [], tong: {}, chuan: 26, hom_nay: '2026-12-23' });
  await t.mo({ thang: '2026-12' }); return t.lay('[data-than]').innerHTML.match(/(Ca hôm qua chưa kết thúc|Đã kết thúc[^<]*)/g);
};

(async () => {
  const CU = [409, 'Việc này đã được xử lý hoặc đã hủy'], CHAY = [409, 'Lượt lưu trước vẫn đang chạy'], HONG = [500, 'Phần mềm gặp lỗi'];
  const TAT = () => [404, { loi: 'Cổng đối tác chưa mở' }], mo = kq => u => u.endsWith('/toi') ? [200, { user: null, du_an: [] }] : kq;
  const ra = {
    luu: await ghi([null]), chot: await ghi([null], { chot: true }), chotCu: await ghi([CU], { chot: true }), chotChay: await ghi([CHAY], { chot: true }), chotLai: await ghi([CHAY, null], { chot: true }), cu: await ghi([CU]), hong: await ghi([HONG]),
    ngay: await ghi([null], { ngay: true }), ngayCu: await ghi([CU], { ngay: true }), ngayHong: await ghi([HONG], { ngay: true }),
    tatMoi: await cong('#moi=abc', TAT), tat: await cong('', TAT), linkHong: await cong('#moi=abc', mo([404, { loi: 'Link đã hết hạn' }])), loiMay: await cong('#moi=abc', mo([500, { loi: 'Máy bận' }])), vao: await cong('', mo([200, {}])), chuong: await chuong(),
    donCu: await don('2026-11-12', { vao: '08:30', ra: '17:30', nghi_tu: '12:00' }), donGan: await don('2026-12-18', { vao: '08:30', ra: '17:30', nghi_tu: '12:00' }), donBay: await don('abc', { vao: '08:30', ra: '17:30', nghi_tu: '12:00' }), caLien: await don('2026-12-24', { vao: '08:00', ra: '16:00' }),
    demXong: await quaDem('2026-12-23T00:40:00'), demChua: await quaDem(''),
  };
  console.log(JSON.stringify(ra));
})().catch(e => { console.error(e); process.exit(1); });
"""
TEP = ('loi/web/js/viec.js', 'trung_tam/web/js/doi-tac.js', 'loi/web/js/bao-may.js', 'loi/web/js/chuong.js', 'trung_tam/web/js/thong-bao.js',
       'trung_tam/web/js/ns-don-tu.js', 'trung_tam/web/js/ns-cham-cong.js')
r = subprocess.run(['node', '-', *(os.path.join(GOC, *t.split('/')) for t in TEP)], input=GIA, capture_output=True, text=True, encoding='utf-8', timeout=60)
kt('chạy được các tệp trong node', r.returncode == 0 and r.stdout.strip(), r.stderr)
if not sai:
    k = json.loads(r.stdout)
    kt('lưu được thì tải lại màn, không mở lên đơn', (k['luu']['taoDon'], k['luu']['taiLai']) == (0, 1), k['luu'])
    kt('Lưu rồi lên đơn: lưu được thì mở lên đơn', k['chot']['taoDon'] == 1, k['chot'])
    for ma, ten in (('chotCu', 'việc đã có người xử lý'), ('chotChay', 'lượt trước còn đang chạy')):
        kt(f'Lưu rồi lên đơn mà {ten}: không mở lên đơn, chỉ tải lại màn', (k[ma]['taoDon'], k[ma]['taiLai']) == (0, 1) and k[ma]['loi'], k[ma])
    kt('lưu lại lần hai được thì vẫn mở lên đơn', k['chotLai']['taoDon'] == 1, k['chotLai'])
    kt('việc đã có người xử lý: đóng hộp thì tải lại màn', k['cu']['taiLai'] == 1, k['cu'])
    kt('lỗi khác: không tải lại màn', (k['hong']['taiLai'], k['hong']['taoDon']) == (0, 0), k['hong'])
    kt('Không nghe máy lưu được: tải lại màn', k['ngay']['taiLai'] == 1 and k['ngay']['moHop'] == 1, k['ngay'])
    kt('Không nghe máy mà việc đã xử lý: tải lại màn, không mở lại hộp của việc cũ', (k['ngayCu']['taiLai'], k['ngayCu']['moHop']) == (1, 1), k['ngayCu'])
    kt('Không nghe máy gặp lỗi khác: mở lại hộp để ghi lại', k['ngayHong']['moHop'] == 2, k['ngayHong'])
    kt('cổng tắt, mở bằng link mời: nói cổng tắt, không nói link hỏng', k['tatMoi']['tieu'] == 'Cổng đối tác đang tắt' and 'Thử lại' in k['tatMoi']['chu'], k['tatMoi'])
    kt('cổng tắt, mở trang thường: nói cổng tắt', k['tat']['tieu'] == 'Cổng đối tác đang tắt', k['tat'])
    kt('cổng mở mà link hết hạn: nói link không dùng được', k['linkHong']['tieu'] == 'Link này không dùng được' and 'Link đã hết hạn' in k['linkHong']['chu'], k['linkHong'])
    kt('máy chủ lỗi: không nói link hỏng hay cổng tắt', k['loiMay']['tieu'] == 'Chưa mở được lời mời', k['loiMay'])
    kt('cổng mở: hiện đăng nhập', k['vao']['tieu'] == 'Đăng nhập', k['vao'])
    c = k['chuong']
    kt('mở từ thông báo màn hình: tin thành đã đọc dù địa chỉ đã bị dọn, chỉ một lần', c['doc'] == [{'id': 5}] and c['docLai'] == 1, c)
    kt('thẻ báo nổi: tin thường có Đã đọc, tin cần xác nhận không có', c['the']['nut'] == [['Duyệt đơn', 'Đã đọc', 'Để sau'], ['Đọc tin', 'Để sau'], ['Duyệt đơn', 'Đã đọc']], c['the'])
    kt('thẻ báo nổi: bấm Đã đọc hoặc bấm tiêu đề thì tin thành đã đọc, tin cần xác nhận thì chưa', c['the']['doc'] == [1, 1, 0], c['the'])
    kt('thẻ báo nổi: chỉ bấm tiêu đề mới mở nội dung liên quan', c['the']['toi'] == ['/du-an/#don'], c['the'])
    kt('trang không còn tin mà bộ lọc còn tin: lùi về trang cuối, không báo đã đọc hết', c['trang'] == [3, 2], c)
    kt('tin đã đọc ở nơi khác: danh sách vẽ lại một lần cho khớp chuông', c['bot'] == 1, c)
    kt('số không giảm, thẻ đang ẩn, đã sang màn khác: không vẽ lại', (c['bang'], c['an'], c['roi']) == (0, 0, 0), c)
    kt('xin nghỉ cho ngày đã quá hạn gửi: đơn giữ đúng ngày đã bấm', k['donCu'].get('tu') == '2026-11-12', k['donCu'])
    kt('xin nghỉ cho ngày còn hạn: giữ ngày, ca có nghỉ trưa vẫn chọn được buổi', k['donGan'] == {'tu': '2026-12-18', 'anBuoi': False}, k['donGan'])
    kt('ngày bậy trên đường dẫn: về ngày mặc định', k['donBay'].get('tu') == '2026-12-23', k['donBay'])
    kt('ca liền: không cho chọn buổi', k['caLien'] == {'tu': '2026-12-24', 'anBuoi': True}, k['caLien'])
    kt('qua nửa đêm, đã kết thúc ca hôm qua: báo đã kết thúc', k['demXong'] == ['Đã kết thúc ca hôm qua'], k['demXong'])
    kt('qua nửa đêm, chưa kết thúc: vẫn báo chưa kết thúc', k['demChua'] == ['Ca hôm qua chưa kết thúc'], k['demChua'])
print(f'bao_dung_kiem.py: {so - len(sai)}/{so} đạt')
sys.exit(bool(sai))
