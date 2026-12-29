"""Màn Tin nhắn khách và Trợ lý cuộc gọi: chạy đúng tệp chat.js trong Node với trình duyệt giả tối thiểu, không gọi máy chủ.
Thử lúc mạng xấu: đổi khách khi tin cũ còn đang gửi, đang tải; gửi lại ảnh; ghi chú gõ dở."""
import json
import os
import re
import shutil
import subprocess

JS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')

MA = r"""
const fs = require('fs'), vm = require('vm'), nghi = async () => { for (let i = 0; i < 40; i++) await new Promise(r => setImmediate(r)); };
/* Phần tử giả: con tìm theo câu chọn được nhớ lại, thay innerHTML thì con cũ rời trang */
class O {
  constructor() { this.con = new Map(); this.nghe = []; this.dataset = {}; this.style = {}; this.value = ''; this.hidden = false; this.chu = ''; this.scrollHeight = this.scrollTop = this.clientHeight = 0; this.isConnected = true;
    this.classList = { add() { }, remove() { }, toggle() { } }; this.children = []; }
  get innerHTML() { return this.chu; }
  set innerHTML(v) { this.chu = v; this.con.clear(); }
  querySelector(s) { if (s === '[data-chu]') { const g = this.con.get('[data-goi-y]'); if (g?.dataset.chu) return g; s = 'textarea[data-chu]'; } /* như trang thật: khung gợi ý cũng mang data-chu và đứng trước ô nhập */
    if (s === '[data-ghi-chu]' && this.vung) return this.vung(); if (!this.con.has(s)) this.con.set(s, new O()); return this.con.get(s); }
  querySelectorAll() { return []; }
  addEventListener(k, f, o) { this.nghe.push([k, f, o?.signal]); }
  contains() { return true; } focus() { } blur() { } setAttribute() { } append() { } remove() { this.boDi?.(); }
  bam(kieu, sel, nut, them) { const e = { target: { closest: s => s === sel ? nut : null }, preventDefault() { }, ...them }; for (const [k, f, t] of [...this.nghe]) if (k === kieu && !t?.aborted) f(e); }
}
const doc = new O(), loi = [], goi = [], cho = {}, ten = { a: 'Khách An', b: 'Khách Bình' };
const hoi = id => ({ id, ten: ten[id], page: 'P', loai: 'INBOX', gui: true, co_ghi_chu: true, sdt: '', muc: '', dau: [], the: [], the_page: [], tin_mau: [], ghi_chu: [], don: [], khach: null, ai: null, mo: true, khach_luc: '2026-01-01T00:00:00', cho_tu: '', lien_ket: '',
  nhap: { sdt: '', tin_giao: '', mon: [] }, tin: [{ id: 't' + id, luc: '2026-01-01T08:00:00', ben: 'khach', ten: '', chu: 'Lời của ' + ten[id], dinh: [] }] });
const danhSach = () => ({ ban: '1', ds: ['a', 'b'].map(id => ({ id, ten: ten[id], the: [], cap_nhat: '', chua_doc: 0 })), tong: 2, trang: 1, dem: {}, page: [], the: [], tt: { loi: [] } });
/* cho[đường] = hàm trả lời hứa hẹn riêng cho lượt gọi đó */
const lam = async (d, than, md) => { goi.push([d, than]); return cho[d] ? cho[d](than) : md; };
const api = { get: (d, q) => d === '/api/chat/xem' ? lam('xem', q.id, hoi(q.id)) : lam(d, q, danhSach()), post: (d, b) => lam(d, b, { ok: true }), _goi: async d => /len_anh/.test(d) ? lam('len_anh', d, { ma: 'nd-' + goi.filter(g => g[0] === 'len_anh').length }) : {} };
const w = { console, setTimeout: f => setImmediate(f), clearTimeout() { }, setInterval() { }, clearInterval() { }, AbortSignal: { timeout: () => null }, AbortController, URL: { createObjectURL: () => 'blob:x', revokeObjectURL() { } }, URLSearchParams, Date, location: { hash: '#tin-nhan' }, history: { replaceState() { } },
  document: doc, addEventListener() { }, IntersectionObserver: class { observe() { } unobserve() { } }, matchMedia: () => ({ matches: false }), localStorage: { getItem: () => null, setItem() { } }, innerWidth: 1300, api, GOC: '' };
doc.documentElement = { dataset: {} }; doc.activeElement = new O(); w.window = w;
const core = fs.readFileSync(process.argv[2] + '/core.js', 'utf8');
vm.createContext(w);
/* Phần viết chữ lấy thật từ core.js (tới hết đoạn soNgay), phần vẽ biểu tượng và nối mạng thì giả */
vm.runInContext(core.slice(0, core.indexOf('/* "Quá hạn 3 ngày"')) + `
  const icon = () => '', chuDau = () => '', trong = (a, b) => a + ' ' + b, phanTrang = () => '', o = () => '', oNgay = () => '', dienThoai = () => false, soDong = () => 20, nhanTT = () => '', anhSP = () => '', kho = {}, nho = { lay: k => kho[k] ?? null, dat(k, v) { kho[k] = v; } };
  const App = { me: { id: 1 }, meta: { users: [], san_pham: [], du_an: { ket_noi: { chat: {} } } }, pages: {}, co: k => k === 'ghi', lenDon: () => false, duocVao: () => true, tenNV: () => 'sale', tachTin: () => ({}), oPage: () => '', tenPage: t => t, page(k, m) { App.pages[k] = m; },
    toast: (t, l) => { if (l === 'loi') loiMan(t); }, nap: (e, f) => f(), lam: async (b, f) => { try { await f(); } catch (e) { loiMan(e.message); } }, hoiChat() { } };
  var man = App.pages, _App = App;`, Object.assign(w, { loiMan: t => loi.push(t) }));
for (const t of ['chat-soan', 'chat']) vm.runInContext(fs.readFileSync(`${process.argv[2]}/${t}.js`, 'utf8'), w);

const dut = () => Object.assign(new Error('Mạng đứt'), { mang: 'mat' });
const moMan = async () => {
  const el = new O(); await w._App.pages['tin-nhan'].render(el, { id: 'a' }); await nghi();
  const mot = el.querySelector('[data-mot]'), ds = el.querySelector('[data-ds]');
  return { mot, sang: async id => { ds.bam('click', '[data-hoi]', { dataset: { hoi: id } }); await nghi(); }, tins: () => mot.querySelector('[data-p=tins]').innerHTML, viec: () => mot.querySelector('[data-p=viec]').innerHTML, o: () => mot.querySelector('textarea[data-chu]'), khay: () => mot.querySelector('[data-khay]') };
};
(async () => {
  const ra = {}; let m = await moMan(), tha;
  ra.mo = m.tins().includes('Lời của Khách An');
  ra.khongCat = !/data-chu[^>]*maxlength/.test(m.mot.querySelector('[data-soan]').innerHTML);
  /* Tin cho khách A đang gửi thì sang khách B, rồi tin của A hỏng */
  cho['/api/chat/gui'] = () => new Promise((_, hong) => { tha = () => hong(dut()); });
  m.o().value = 'Tin cho An'; m.mot.bam('click', '[data-gui]', {}); await nghi();
  await m.sang('b'); m.khay().hidden = false; m.khay().innerHTML = 'ảnh của B'; tha(); await nghi();
  ra.guiHong = { tins: m.tins(), khay: m.khay().innerHTML, bao: loi.length }; delete cho['/api/chat/gui'];
  /* Mở A chưa tải xong thì mở B, A báo lỗi sau cùng */
  loi.length = 0; await m.sang('b'); cho.xem = id => id === 'a' ? new Promise((_, hong) => { tha = () => hong(new Error('A hỏng')); }) : hoi(id);
  await m.sang('a'); await m.sang('b'); tha(); await nghi(); delete cho.xem;
  ra.taiHong = { tins: m.mot.innerHTML.includes('tnk-chat') && m.tins().includes('Lời của Khách Bình'), bao: loi.length };
  /* Ghi chú gõ dở rồi sang tab Tạo đơn, quay lại */
  m = await moMan(); let ve = '', gc = null;
  m.mot.vung = () => { const h = m.viec(); if (h !== ve) { ve = h; gc = /data-ghi-chu/.test(h) ? new O() : null; if (gc) gc.boDi = () => { gc = null; }; } return gc; };
  m.mot.vung().value = 'Ghi dở';
  m.mot.bam('click', '[data-tab]', { dataset: { tab: 'don' } }); ra.tabDon = m.viec().includes('Đơn nháp');
  m.mot.bam('click', '[data-tab]', { dataset: { tab: 'tt' } }); ra.ghiChu = [m.viec().includes('Ghi chú'), m.mot.vung()?.value];
  /* Đang lưu ghi chú thì đổi tab: lưu xong ô phải trống, không mời lưu lần hai */
  const luuGhi = async quaLai => {
    cho['/api/chat/ghi_chu'] = () => new Promise(x => { tha = () => x({ ok: true }); }); m.mot.vung().value = 'Ghi đang lưu'; m.mot.bam('keydown', '[data-ghi-chu]', m.mot.vung(), { key: 'Enter' }); await nghi();
    m.mot.bam('click', '[data-tab]', { dataset: { tab: 'don' } }); if (quaLai) m.mot.bam('click', '[data-tab]', { dataset: { tab: 'tt' } }); tha(); await nghi();
    if (!quaLai) m.mot.bam('click', '[data-tab]', { dataset: { tab: 'tt' } }); return m.mot.vung()?.value;
  };
  ra.luuGhi = [await luuGhi(true), await luuGhi(false)];
  /* Câu AI gợi ý đang hiện: gõ hay bấm gợi ý rồi gửi đều phải đi, bấm Gửi hai lần chỉ một tin, sang khách khác ngay vẫn đúng người */
  cho.xem = id => ({ ...hoi(id), cho_tu: '2026-01-01T08:00:00', ai: { cu: false, luc: '2026-01-01T08:00:00', kq: { goi_y: 'Câu gợi ý', muc: 'am', tom_tat: '', tin_chung: [], thieu: [] } } });
  const guiGoiY = async f => { m = await moMan(); goi.length = 0; f(); for (const _ of [1, 2]) { try { m.mot.bam('click', '[data-gui]', {}); } catch { /* bấm mà lỗi thì tin không đi, phép kiểm dưới báo */ } } await m.sang('b'); return goi.filter(g => g[0] === '/api/chat/gui').map(g => [g[1].id, g[1].chu]); };
  ra.goiY = [await guiGoiY(() => { m.o().value = 'Gõ tay'; }), await guiGoiY(() => { m.mot.bam('click', '[data-dung-goi-y]', {}); ra.oGoiY = m.o().value; }),await guiGoiY(() => m.mot.bam('keydown', '[data-chu]', m.mot.querySelector('[data-goi-y]'), { key: 'Enter' }))];
  delete cho.xem;
  /* Ảnh: đứt mạng lúc chờ trả lời thì bấm lại phải đúng lệnh cũ; Pancake từ chối thì đưa ảnh lên lại */
  const anh = async l => {
    m = await moMan(); goi.length = 0; let lan = 0; cho['/api/chat/gui'] = () => lan++ ? { ok: true } : Promise.reject(l);
    m.mot.bam('change', '[data-tep]', { files: [{ size: 10, type: 'image/png' }] }); await nghi();
    for (const _ of [1, 2]) { m.mot.bam('click', '[data-gui]', {}); await nghi(); }
    return goi.filter(g => g[0] === '/api/chat/gui').map(g => JSON.stringify(g[1]));
  };
  ra.anhDut = await anh(dut()); ra.anhTuChoi = await anh(Object.assign(new Error('Từ chối'), { ma: 400 }));
  /* YC-19: dải báo AI tự dừng */
  const dai = async tt => { cho['/api/chat'] = () => ({ ...danhSach(), tt: { loi: ['Page Một: mất nối'], ...tt } }); const el = new O(); await w._App.pages['tin-nhan'].render(el, {}); await nghi(); return [el, () => ['AI đọc tin đã dừng', 'Page Một: mất nối'].map(c => el.querySelector('[data-nhac]').innerHTML.includes(c))]; };
  const dung = l => ({ ai_dung: 'Khóa hỏng', ai_dung_luc: l }), [e1, d1] = await dai(dung('2026-01-01T08:00:00')); ra.dai = [d1()]; e1.bam('click', '[data-an-ai]', {}); ra.dai.push(d1());
  for (const x of [dung('2026-01-01T08:00:00'), dung('2026-01-02T08:00:00'), { ai_dung: '', ai_dung_luc: '' }]) ra.dai.push((await dai(x))[1]());
  console.log(JSON.stringify(ra)); process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
"""


def doc(ten):
    with open(os.path.join(JS, ten), encoding='utf-8') as f:
        return f.read()


def kiem(t):
    ok, tl = t.ok, doc('tro-ly.js')
    # core.js nghe một số nút ở cả trang: Trợ lý đặt trùng tên thì một cú bấm chạy hai việc, "Tải lại" từng mở lại cả trang và mất chữ đang giữ
    chung = set(re.findall(r"on\(document, 'click', '\[(data-[\w-]+)\]'", doc('core.js')))
    ok('Trợ lý không đặt tên nút trùng nút chung của trang', chung and not {n for n in chung if re.search(rf'[\s\[]{n}[\]\s>]', re.sub(r'//.*', '', tl))}, chung)
    o = tl.split('const oChu = ten =>', 1)[1].split('</label>', 1)[0]
    ok('ô ghi của Trợ lý chặn đúng độ dài máy chủ giữ được', o.count('maxlength=') == 2, o)
    node = shutil.which('node') or next((p for p in (r'C:\Program Files\nodejs\node.exe',) if os.path.isfile(p)), None)
    if not node:
        return
    r = subprocess.run([node, '-', JS], input=MA, capture_output=True, text=True, encoding='utf-8', timeout=60)
    ok('chạy được chat.js trong Node', r.returncode == 0 and r.stdout.strip(), r.stderr[-500:])
    if r.returncode or not r.stdout.strip():
        return
    k = json.loads(r.stdout)
    ok('mở màn thấy tin của khách đang chọn', k['mo'])
    ok('YC-19: dải AI tự dừng ẩn được, mở lại vẫn ẩn, lần dừng khác thì báo lại, tắt có chủ ý thì không báo; cảnh báo mất nối luôn còn', k['dai'] == [[True, True], [False, True], [False, True], [True, True], [False, True]], k['dai'])
    ok('dán tin quá dài không bị cắt lặng lẽ, để máy chủ báo', k['khongCat'])
    g = k['guiHong']
    ok('gửi hỏng sau khi đã sang khách khác: khung chat vẫn là của khách đang mở', 'Khách Bình' in g['tins'] and 'Khách An' not in g['tins'] and g['khay'] == 'ảnh của B', g)
    ok('gửi hỏng thì vẫn báo', g['bao'] == 1, g)
    ok('khách mở trước tải hỏng muộn: không xóa khung của khách đang xem', k['taiHong'] == {'tins': True, 'bao': 0}, k['taiHong'])
    ok('ghi chú gõ dở vẫn sang được tab Tạo đơn, quay lại còn chữ', k['tabDon'] and k['ghiChu'] == [True, 'Ghi dở'], (k['tabDon'], k['ghiChu']))
    ok('đổi tab lúc đang lưu ghi chú: lưu xong ô trống, không lưu hai lần', k['luuGhi'] == ['', ''], k['luuGhi'])
    ok('bấm câu gợi ý thì chữ vào ô trả lời để sửa', k['oGoiY'] == 'Câu gợi ý', k['oGoiY'])
    ok('câu gợi ý đang hiện: gõ rồi gửi, bấm gợi ý rồi gửi đều đi đúng một tin, đúng khách; phím Enter trên gợi ý không tự gửi', k['goiY'] == [[['a', 'Gõ tay']], [['a', 'Câu gợi ý']], []], k['goiY'])
    ok('gửi lại ảnh sau khi đứt mạng: đúng lệnh cũ, khách không nhận hai lần', len(k['anhDut']) == 2 and len(set(k['anhDut'])) == 1, k['anhDut'])
    ok('Pancake từ chối thì đưa ảnh lên lại', len(set(k['anhTuChoi'])) == 2, k['anhTuChoi'])
