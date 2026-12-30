'use strict';
/* Tiện ích chung. Mọi trang dùng html`` để tự chống chèn mã. */
class An { constructor(s) { this.s = s; } toString() { return this.s; } }
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const _v = v => v instanceof An ? v.s : Array.isArray(v) ? v.map(_v).join('') : (v === false || v == null) ? '' : esc(v);
const html = (s, ...v) => new An(s.reduce((a, x, i) => a + x + (i < v.length ? _v(v[i]) : ''), ''));
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const ve = (el, t) => { tieuDiem.nho(el); el.innerHTML = _v(t); tieuDiem.tra(); return el; };
/* Người dùng bàn phím, trình đọc màn hình: vẽ lại một khối thì nút, ô chọn đang đứng bị thay bằng cái mới và mất chỗ, phải Tab lại từ đầu trang.
   Nhớ nút đó rồi đứng lại đúng nút ở bản mới. Bấm bằng chuột, chạm và ô gõ chữ thì không đụng tới. Có nhiều nút giống nhau mà số lượng đã đổi thì bỏ, không đoán */
const tieuDiem = {
  cho: null,
  khoa(e, gon) { const d = { ...e.dataset }, ten = Object.keys(d), h = e.parentElement?.closest('[data-id],[data-viec]'); return [e.tagName, e.id, e.name, e.type, /^(radio|checkbox)$/.test(e.type) ? e.value : '', gon ? ten : JSON.stringify(d), gon || !(e.id || e.name || ten.length) ? e.getAttribute('aria-label') || e.textContent.trim() : '', h ? h.dataset.id || h.dataset.viec : ''].join('|'); },
  vet(e) {
    if (!e?.matches?.(':focus-visible') || e.matches('body,dialog,textarea,[contenteditable],input:not([type=checkbox],[type=radio])')) return null;
    return { the: e.tagName, trang: !!e.closest('.phan-trang'), tim: [false, true].map(gon => { const k = tieuDiem.khoa(e, gon), ds = $$(e.tagName).filter(x => tieuDiem.khoa(x, gon) === k); return { gon, k, n: ds.length, i: ds.indexOf(e) }; }) };
  },
  nho(el) { const a = document.activeElement; if (a && a !== el && a !== document.body && el.contains(a)) tieuDiem.cho = tieuDiem.vet(a) || tieuDiem.cho; },
  tra() {
    const c = tieuDiem.cho; if (!c || (document.activeElement && document.activeElement !== document.body)) return;
    for (const t of c.tim) { const ds = $$(c.the).filter(x => tieuDiem.khoa(x, t.gon) === t.k); if (ds.length === t.n && ds[t.i] && !ds[t.i].disabled) { ds[t.i].focus({ preventScroll: true }); if (document.activeElement === ds[t.i]) { tieuDiem.cho = null; return; } } }
    const t = c.trang && $$('.phan-trang [aria-current=page]'); if (t?.length === 1) { t[0].focus({ preventScroll: true }); tieuDiem.cho = null; } /* sang trang khác thì các số trang đổi hết: đứng ở trang đang xem */
  },
};
for (const ev of ['focusin', 'pointerdown']) addEventListener(ev, () => { tieuDiem.cho = null; }, true);
/* Gắn một lần cho cả vùng: on(el,'click','[data-x]',(nut,e)=>...) */
const on = (el, ev, sel, fn) => el.addEventListener(ev, e => { const t = e.target.closest?.(sel); if (t && el.contains(t)) fn(t, e); });
const tre = (fn, ms = 250) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

const fmt = {
  tien: n => Math.round(Number(n || 0)).toLocaleString('vi-VN') + 'đ',
  so: n => Number(n || 0).toLocaleString('vi-VN'),
  ngay: s => s ? s.slice(0, 10).split('-').reverse().join('/') : '',
  ngayNgan: s => s ? s.slice(5, 10).split('-').reverse().join('/') : '',
  gio: s => s ? s.slice(11, 16) + ' ' + fmt.ngay(s) : '',
  sdt: s => String(s || '').replace(/^(\d{4})(\d{3})(\d+)$/, '$1 $2 $3'),
  pt: (a, b) => b ? Math.round(a / b * 100) + '%' : '–',
};
/* Mọi chỗ hiện số điện thoại để gọi đều viết bằng soMang: số kèm nhãn nhà mạng, để chọn đúng sim nội mạng. Chỗ không hiện số thì dùng nhanMang. Đầu số phải khớp _DAU_MANG ở don_xl.py (có phép kiểm) */
const MANG = [['viettel', 'Viettel', /^0(3[2-9]|86|9[678])/], ['vina', 'Vina', /^0(8[1-58]|9[14])/], ['mobi', 'Mobi', /^0(7[06-9]|89|9[03])/], ['khac', 'Mạng khác', /./]];
const nhanMang = s => { const so = String(s || '').replace(/\D/g, '').replace(/^84(?=\d{9}$)/, '0'), m = so.length > 8 && MANG.find(x => x[2].test(so)); return m ? html`<em class="mang m-${m[0]}" title="Theo đầu số. Khách chuyển mạng giữ số thì có thể khác">${m[1]}</em>` : ''; };
/* Gọi khách: biểu tượng sau tên (tenGoi) và số (soMang có k) cùng mở một bảng chọn, máy tính và điện thoại như nhau. k = { ten, id: mã khách, viec: mã việc, dnc: khách không liên hệ, tab: -1 }.
   Khách không liên hệ, số bị che: chỉ hiện chữ. nutBamGoi: thuộc tính để biến một nút có sẵn thành nút gọi */
const soGon = s => String(s || '').replace(/[^\d+]/g, '').replace(/^\+?84(?=\d{9}$)/, '0');
const goiDuoc = (s, k) => !!k && !k.dnc && !/[*x•]/i.test(s) && /^\+?\d{8,15}$/.test(soGon(s)); /* dài hơn là ô ghi hai số */
const nutBamGoi = (s, k) => html`type="button" data-goi-so="${soGon(s)}" ${k.id ? html`data-goi-k="${k.id}"` : ''} ${k.viec ? html`data-goi-v="${k.viec}"` : ''} ${k.tab ? html`tabindex="${k.tab}"` : ''} aria-haspopup="menu" aria-label="Gọi ${k.ten || 'khách'}, số ${fmt.sdt(s)}"`;
const soMang = (s, k) => { if (!s) return ''; const so = html`<strong class="so-dt">${fmt.sdt(s)}</strong>${nhanMang(s)}`; return goiDuoc(s, k) ? html`<button class="so-mang so-goi" ${nutBamGoi(s, k)}>${so}</button>` : html`<span class="so-mang">${so}</span>`; };
const tenGoi = (ten, s, k) => goiDuoc(s, k) ? html`<span class="ten-goi">${ten}<button class="nut-goi" title="Gọi" ${nutBamGoi(s, k)}>${icon('goi')}</button></span>` : ten;
/* Bắt trước dòng, thẻ bên ngoài: bấm gọi thì không mở luôn hồ sơ */
document.addEventListener('click', e => { const n = e.target.closest?.('[data-goi-so]'); if (!n) return; e.preventDefault(); e.stopPropagation(); App.bangGoi(n); }, true);
const _iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const homNay = () => _iso(new Date());
const congNgay = (s, n) => { const [y, m, d] = s.split('-').map(Number); return _iso(new Date(y, m - 1, d + n)); };
const soNgay = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5);
/* "Quá hạn 3 ngày" / "Hôm nay" / "Ngày mai" / "Còn 5 ngày" */
const hanChu = due => { const n = soNgay(homNay(), due); return n < 0 ? `Quá hạn ${-n} ngày` : n === 0 ? 'Hôm nay' : n === 1 ? 'Ngày mai' : `Còn ${n} ngày`; };

/* Kỳ xem dùng chung cho Dashboard, Báo cáo, Chăm lại: ky.khoang('thang') -> [từ, đến] */
const ky = {
  MD: 'nay', // mặc định ở mọi màn
  DS: [['nay', 'Hôm nay'], ['qua', 'Hôm qua'], ['3', '3 ngày'], ['5', '5 ngày'], ['7', '7 ngày'], ['14', '14 ngày'], ['30', '30 ngày'], ['90', '90 ngày'], ['tuan', 'Tuần này'], ['tuan_truoc', 'Tuần trước'], ['thang', 'Tháng này'], ['truoc', 'Tháng trước'], ['quy', 'Quý này'], ['quy_truoc', 'Quý trước'], ['nam', 'Năm nay'], ['chon', 'Chọn ngày']],
  /* Đọc kỳ từ tham số đường dẫn: [mã kỳ, từ, đến]. Sai hoặc thiếu thì về mặc định */
  doc(q, md = ky.MD) { let k = ky.DS.some(x => x[0] === q.ky) ? q.ky : md; if (k === 'chon' && !ky.hopLe(q.tu, q.den)) k = md; return k === 'chon' ? [k, q.tu, q.den] : [k, ...ky.khoang(k)]; },
  /* Tham số để ghi lại vào đường dẫn */
  q: (k, tu, den) => k === 'chon' ? { ky: k, tu, den } : { ky: k, tu: '', den: '' },
  khoang(k) {
    const nay = homNay(), dau = s => s.slice(0, 8) + '01';
    if (k === 'nay') return [nay, nay];
    if (k === 'qua') return [congNgay(nay, -1), congNgay(nay, -1)];
    if (k === 'nam') return [nay.slice(0, 5) + '01-01', nay];
    if (+k) return [congNgay(nay, 1 - k), nay];
    if (k === 'het') return ['', ''];
    if (k === 'tuan' || k === 'tuan_truoc') { const hai = congNgay(nay, -((new Date(nay + 'T00:00').getDay() + 6) % 7)); return k === 'tuan' ? [hai, nay] : [congNgay(hai, -7), congNgay(hai, -1)]; }
    if (k === 'quy_truoc') { const cuoi = congNgay(ky.khoang('quy')[0], -1); return [`${cuoi.slice(0, 5)}${String(+cuoi.slice(5, 7) - 2).padStart(2, '0')}-01`, cuoi]; }
    if (k === 'truoc') { const cuoi = congNgay(dau(nay), -1); return [dau(cuoi), cuoi]; }
    if (k === 'quy') { const th = Math.floor((+nay.slice(5, 7) - 1) / 3) * 3 + 1; return [`${nay.slice(0, 5)}${String(th).padStart(2, '0')}-01`, nay]; }
    return [dau(nay), nay];
  },
  chu: (tu, den) => tu === den ? fmt.ngay(tu) : `${fmt.ngay(tu)} – ${fmt.ngay(den)}`,
  hopLe: (tu, den) => [tu, den].every(s => /^\d{4}-\d{2}-\d{2}$/.test(s || '') && s >= '2020-01-01' && s <= homNay()) && tu <= den && soNgay(tu, den) < 366,
};

/* Tiền tố đường dẫn khi chạy sau Trung tâm ('/an-cung'), và kho nhớ riêng từng dự án trên cùng một trình duyệt */
const GOC = document.documentElement.dataset.goc || '';
/* Thẻ này đang xem dữ liệu mẫu (dv-mau.js): chỗ nhớ và kênh chung giữa các thẻ phải tách khỏi dữ liệu thật */
const dangMau = (() => { try { return sessionStorage.getItem('mau:' + document.documentElement.dataset.ma) === '1'; } catch { return false; } })();
const _maNho = () => document.documentElement.dataset.ma + (dangMau ? '~mau:' : ':');
const nho = {
  lay: k => { try { return localStorage.getItem(_maNho() + k); } catch { return null; } },
  dat: (k, v) => { try { localStorage.setItem(_maNho() + k, v); } catch { /* trình duyệt chặn lưu */ } },
};

/* Số liệu lần xem trước, để mở lại màn là hiện ngay rồi mới hỏi máy chủ (xem App.veMan) */
const _kho = new Map(); let _dungKho = null;

/* Tệp mã tải thêm, mỗi tệp một lần */
const _goiSau = new Set(), _daTai = new Map();
const taiJs = url => { if (!_daTai.has(url)) _daTai.set(url, new Promise((xong, hong) => { const s = document.createElement('script'); s.src = url; s.onload = xong; s.onerror = () => { _daTai.delete(url); s.remove(); hong(new Error(loiMang())); }; document.head.append(s); })); return _daTai.get(url); };
/* Mạng yếu hoặc đang bật tiết kiệm dữ liệu: hỏi thưa hơn, không tải trước */
const mangYeu = () => { const c = navigator.connection; return !!c && (c.saveData || /2g|3g/.test(c.effectiveType || '')); };
/* Nút, mục menu Tải lại bản mới nhất */
const nutTaiLai = () => html`<button type="button" class="nut nut-tai-lai" data-tai-lai title="Tải lại bản mới nhất" aria-label="Tải lại bản mới nhất">${icon('lap')}<span>Tải lại bản mới nhất</span></button>`;
const MUC_TAI_LAI = { ten: 'Tải lại bản mới nhất', icon: 'lap', lam: () => App.taiLai() };

/* Tấm "Thêm" trên điện thoại, dùng chung cho mọi dự án và Trung tâm. Hàng trên là màn người này hay mở mà thanh dưới chưa có, dưới là từng nhóm, mở một nhóm thì nhóm kia gập lại.
   nhom = [[tên nhóm, [{ ten, icon, duong, roi }]]], roi: sang khu khác. duoi = các màn đã có ở thanh dưới */
const tamMan = ({ logo, ten, nhom, duoi, cuoi = '' }) => {
  const dem = demMan(), het = nhom.flatMap(n => n[1]), o_ = location.hash.split('?')[0] || '#' + App.hien, dang = m => m.duong === o_, o = m => html`<a href="${m.duong}" ${m.roi ? html`data-roi` : ''} ${dang(m) ? html`aria-current="page"` : ''}><i>${icon(m.icon)}</i><span>${m.ten}</span></a>`;
  const hay = het.filter(m => dem[m.duong] > 1 && !duoi.includes(m.duong.slice(1))).sort((a, b) => dem[b.duong] - dem[a.duong]).slice(0, 4), mo = Math.max(0, nhom.findIndex(n => n[1].some(dang)));
  const d = App.modal({ tieuDe: 'Tất cả màn hình', than: html`<div class="tam-hieu"><img src="${logo}" alt="Hải Phong Global"><b>${ten}</b></div>
    ${hay.length ? html`<h3 class="tam-ten">Hay dùng</h3><div class="tam-man">${hay.map(o)}</div>` : ''}
    <div class="tam-nhom">${nhom.map(([t, ds], i) => ds.length === 1 && ds[0].roi ? html`<a class="tam-dong" href="${ds[0].duong}" data-roi><b>${ds[0].ten}</b>${icon('phai')}</a>` : html`<details name="tam-nhom" ${i === mo ? html`open` : ''}><summary><b>${t}</b><small>${ds.map(m => m.ten).join(' · ')}</small>${icon('xuong')}</summary><div class="tam-man">${ds.map(o)}</div></details>`)}</div>${cuoi}` });
  on(d, 'click', '[data-roi]', (a, e) => { e.preventDefault(); App.roi(a.getAttribute('href')); }); on(d, 'click', 'a:not([data-roi])', () => d.dong());
  $$('details', d).forEach(x => x.addEventListener('toggle', () => { if (x.open) $$('details[open]', d).forEach(y => { if (y !== x) y.open = false; }); })); /* máy cũ chưa hiểu details cùng tên */
  return d;
};
/* Nhóm trên menu bên trái gập lại được, máy nhớ lựa chọn. Dùng chung cho mọi dự án và Trung tâm. san: các nhóm gập sẵn khi người đó chưa chọn gì.
   Nhóm đang gập vẫn hiện màn đang mở, và có chấm đỏ khi bên trong có việc chờ */
const MenuGap = {
  dong: new Set(),
  doc(san = []) { const v = nho.lay('nhom-dong'); this.dong = new Set(v == null ? san : v.split('|').filter(Boolean)); },
  dau(ma, ten, so, gap) { return html`<h3><button type="button" data-nhom="${ma}" aria-expanded="${String(!this.dong.has(ma))}" title="Gập hoặc mở nhóm này"><span>${ten}</span><small>${so}</small>${icon('xuong')}</button>${gap ? this.nut() : ''}</h3>`; },
  nut: () => html`<button type="button" class="ben-gap" data-gap-het title="Gập hết hoặc mở hết các nhóm" aria-label="Gập hết hoặc mở hết các nhóm">${icon('gap')}</button>`,
  gan(goc) {
    const nhan = b => b.setAttribute('aria-expanded', String(!this.dong.has(b.dataset.nhom))), luu = () => nho.dat('nhom-dong', [...this.dong].join('|')), cac = () => $$('.ben [data-nhom]', goc);
    on(goc, 'click', '.ben [data-nhom]', b => { const n = b.dataset.nhom; if (!this.dong.delete(n)) this.dong.add(n); nhan(b); luu(); });
    on(goc, 'click', '[data-gap-het]', () => { const ds = cac(), het = ds.every(b => this.dong.has(b.dataset.nhom)); this.dong = new Set(het ? [] : ds.map(b => b.dataset.nhom)); ds.forEach(nhan); luu(); });
  },
};
const demMan = () => { try { return JSON.parse(nho.lay('hay-mo')) || {}; } catch { return {}; } };
/* Mỗi lần mở một màn. Lâu dần giảm nửa để màn mới hay dùng còn lên được */
const ghiMan = k => { const d = demMan(); d['#' + k] = (d['#' + k] || 0) + 1; if (d['#' + k] > 60) for (const i in d) d[i] = Math.floor(d[i] / 2); nho.dat('hay-mo', JSON.stringify(d)); };

const loiMang = () => navigator.onLine === false ? 'Mất mạng. Kiểm tra wifi hoặc 4G rồi thử lại' : 'Chưa kết nối được. Kiểm tra wifi hoặc 4G rồi thử lại';
/* Đường đọc số mà máy chủ đã từ chối: các vòng tự hỏi lại dừng luôn, không gọi mãi. Từ chối vì vai trò thì đổi tham số cũng vậy nên nhớ cả đường;
   từ chối vì đúng khách, đơn đó không phải của mình thì chỉ nhớ đúng địa chỉ đã gọi. Đổi màn, bấm Thử lại hay vừa lưu gì đó thì quên hết và được hỏi lại */
const camLai = { url: new Map(), quen() { camLai.url.clear(); }, VAI: /chưa được (?:mở chức năng|cấp vào dự án)/,
  xem(u) { const e = camLai.url.get(u) || camLai.url.get(u.split('?')[0] + '?*'); if (e) throw Object.assign(new Error(e.message), { ma: 403, duong: e.duong, da_hoi: true }); },
  ghi(u, e) { if (camLai.url.size > 200) camLai.quen(); camLai.url.set(camLai.VAI.test(e.message) ? u.split('?')[0] + '?*' : u, e); } };
addEventListener('hashchange', camLai.quen); document.addEventListener('click', e => { if (e.target.closest?.('[data-thu-lai]')) camLai.quen(); }, true);
/* _dau: lượt đọc số nào cũng có dấu nội dung kèm theo. Lần sau gửi dấu lên, máy chủ thấy y như cũ thì chỉ báo 304 và trang dùng lại chữ đang giữ. Chỉ nằm trong bộ nhớ của trang, không ghi ra ổ máy khách */
const _lan = new Map(), _dau = new Map();
const api = {
  async _goi(path, opt) {
    if (!opt) camLai.xem(path);
    let r, chu;
    const cu = opt ? null : _dau.get(path);
    const goi = async () => { chu = null; r = await NoiLai.tai((path.startsWith('/tt/') ? '' : GOC) + path, () => ({ signal: AbortSignal.timeout(/^\/api\/(nhap|nap_|fb\/(nhan_nhieu|kho_cay|anh_mau))/.test(path) ? 90000 : 15000), ...(cu ? { headers: { 'If-None-Match': cu.the } } : {}), ...opt })); chu = r.status === 304 && cu ? cu.chu : await r.text(); };
    /* Sóng chập chờn: lượt đọc số rớt giữa đường thì tự gọi lại một lần. Lượt lưu thì không, để khỏi lưu hai lần */
    try { await goi().catch(async e => { if (opt || !r || e.name === 'TimeoutError' || navigator.onLine === false) throw e; await new Promise(x => setTimeout(x, 700)); return goi(); }); }
    catch (e) { const cham = e.name === 'TimeoutError', l = Object.assign(new Error(opt?.method === 'POST' && (r || cham) ? 'Mạng đứt lúc chờ trả lời, có thể đã lưu rồi. Bấm lại nút vừa bấm, CRM tự kiểm để không ghi hai lần' : cham ? 'Mạng đang chậm, chưa gửi được. Kiểm tra wifi hoặc 4G rồi thử lại' : loiMang()), { mang: cham ? 'cham' : 'mat', duong: path.split('?')[0] }); window.baoLoi?.(l); throw l; }
    /* Chữ trả về phải đọc trọn: đứt giữa chừng thì báo ở trên, không bao giờ coi là dữ liệu rỗng */
    const tot = r.ok || r.status === 304, the = !opt && r.ok && r.headers.get('ETag');
    if (the) { _dau.delete(path); if (chu.length < 3e5) _dau.set(path, { the, chu }); if (_dau.size > 40) _dau.delete(_dau.keys().next().value); }
    let d = {}; try { if (chu) d = JSON.parse(chu); } catch { if (tot) throw Object.assign(new Error('Máy chủ trả lời chưa đúng. Bấm Thử lại'), { ma: 502, duong: path.split('?')[0] }); }
    if (r.status === 401 && App.me && path !== '/api/login') { App.hetPhien(); throw Object.assign(new Error('Phiên làm việc đã hết. Đăng nhập lại rồi bấm lưu lần nữa'), { ma: 401 }); }
    if (!tot) { const l = Object.assign(new Error(d.loi || (NoiLai.ngat(r.status, chu) ? NoiLai.CAU(!!opt) : 'Có lỗi, thao tác chưa được lưu')), { ma: r.status, duong: path.split('?')[0] }); if (!opt && l.ma === 403) camLai.ghi(path, l); window.baoLoi?.(l); throw l; }
    return d;
  },
  get(path, q = {}) {
    const p = new URLSearchParams(Object.entries(q).filter(([, v]) => v !== '' && v != null)), url = path + (p.size ? '?' + p : '');
    if (_dungKho && _kho.has(url)) { _dungKho.add(url); return Promise.resolve(structuredClone(_kho.get(url))); }
    return api._layMoi(url);
  },
  async _layMoi(url) { const d = await api._goi(url); if (url !== '/api/me' && url !== '/api/meta') { _kho.delete(url); _kho.set(url, structuredClone(d)); if (_kho.size > 40) _kho.delete(_kho.keys().next().value); } return d; },
  /* Ghi xong là bỏ hết số liệu đã nhớ, màn sau luôn lấy mới */
  post(path, body = {}, them) {
    /* Mã lượt: chưa rõ lượt trước đã lưu chưa mà bấm lại đúng lệnh đó thì gửi cùng mã, máy chủ (loi/crm/mot_lan.py) trả kết quả cũ thay vì ghi thêm */
    const chu = JSON.stringify(body), o = path + chu, cu = _lan.get(o), lan = cu && Date.now() - cu.luc < 5e5 ? cu : { ma: Date.now().toString(36) + Math.random().toString(36).slice(2, 12), luc: Date.now() };
    return api._goi(path, { ...them, method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1', 'X-Lan': lan.ma }, body: chu })
      .then(d => { _lan.delete(o); return d; }, e => { if (e.mang || e.ma >= 502) { _lan.set(o, lan); if (_lan.size > 20) _lan.delete(_lan.keys().next().value); } else _lan.delete(o); throw e; }).finally(() => { _kho.clear(); camLai.quen(); });
  },
  tep: (path, blob) => api._goi(path, { method: 'POST', headers: { 'Content-Type': 'application/octet-stream', 'X-CRM': '1' }, body: blob }),
  upload: (path, file, q = '', cho = 0) => api._goi(path + '?' + (q ? q + '&' : '') + 'ten=' + encodeURIComponent(file.name), { method: 'POST', headers: { 'Content-Type': 'application/octet-stream', 'X-CRM': '1' }, body: file, ...(cho ? { signal: AbortSignal.timeout(cho) } : {}) }).finally(() => _kho.clear()),
};

const dienThoai = () => matchMedia('(max-width: 860px)').matches, camUng = () => matchMedia('(pointer: coarse)').matches;
/* Vuốt xuống thì đóng, ở mọi hộp, ngăn kéo và menu. Kéo từ tiêu đề thì được ngay; kéo từ thân thì chỗ đó phải đang cuộn ở trên cùng,
   và phải kéo xa hơn để đọc hồ sơ không bị đóng nhầm. Bàn phím đang mở thì kéo thân chỉ cất bàn phím */
const keoDong = d => {
  let c = null;
  d.addEventListener('touchstart', e => { const t = e.touches[0]; c = dienThoai() && e.touches.length === 1 && e.target.type !== 'range' ? { x: t.clientX, y: t.clientY, dau: e.target === d || !!e.target.closest('header'), t: e.target, dy: 0 } : null; }, { passive: true });
  d.addEventListener('touchmove', e => {
    if (!c) return;
    const dx = e.touches[0].clientX - c.x, dy = e.touches[0].clientY - c.y;
    if (!c.keo) {
      if (e.touches.length > 1 || dy <= 0 || Math.abs(dx) >= dy) { if (e.touches.length > 1 || Math.hypot(dx, dy) > 6) c = null; return; }
      if (!c.dau) for (let n = c.t; n && n !== d.parentElement; n = n.parentElement) if (n.scrollTop > 0) { c = null; return; }
      c.keo = true;
    }
    if (e.cancelable) e.preventDefault();
    c.dy = Math.max(0, dy); c.phim = !c.dau && document.documentElement.classList.contains('co-phim');
    if (!c.phim) { d.style.transition = 'none'; d.style.transform = `translateY(${c.dy}px)`; }
  }, { passive: false });
  for (const ev of ['touchend', 'touchcancel']) d.addEventListener(ev, () => {
    const k = c; c = null; if (!k?.keo) return;
    d.style.transition = ''; requestAnimationFrame(() => { d.style.transform = ''; }); /* đóng thì trượt tiếp từ chỗ đang kéo, không đóng thì về chỗ cũ */
    if (ev === 'touchcancel') return;
    if (k.phim) { if (k.dy > 30) document.activeElement?.blur(); return; }
    if (k.dy > (k.dau ? 90 : Math.min(140, d.offsetHeight * .4))) d.thuDong ? d.thuDong() : d.close();
  });
};
/* Bấm đúp: cú chạm thứ hai rơi vào thứ vừa hiện ra, hoặc thứ nằm dưới hộp vừa đóng. Chỉ bỏ qua khi nó rơi đúng chỗ cú chạm trước,
   để người bấm nhanh sang nút khác không bị hụt */
let _vuaDong = -1e9, _noiDong = null, _ngon = null;
addEventListener('pointerdown', e => { _ngon = [e.clientX, e.clientY]; }, true);
const trungCho = (e, p) => !p || Math.hypot(e.clientX - p[0], e.clientY - p[1]) < 30;
const _ghiDong = () => { _vuaDong = performance.now(); _noiDong = _ngon; };
/* Sự kiện close tới trễ hơn lúc đóng thật, cú chạm có thể lọt vào giữa, nên ghi giờ ngay trong close() */
const _dongGoc = HTMLDialogElement.prototype.close;
HTMLDialogElement.prototype.close = function (...a) { if (this.open) { _ghiDong(); setTimeout(lopHop, 30); } return _dongGoc.apply(this, a); };
addEventListener('close', e => { if (e.target.tagName !== 'DIALOG') return; setTimeout(lopHop, 30); if (e.target._tu) { tieuDiem.cho ||= e.target._tu; tieuDiem.tra(); } }, true);
addEventListener('click', e => { if (e.isTrusted && camUng() && performance.now() - _vuaDong < 400 && trungCho(e, _noiDong)) { e.preventDefault(); e.stopImmediatePropagation(); } }, true);
/* Hộp đang mở: vuốt vào chỗ không cuộn được thì trang phía sau đứng yên */
const chanCuon = d => d.addEventListener('touchmove', e => {
  if (e.touches.length > 1 || !dienThoai()) return;
  for (let n = e.target; n && n !== d.parentElement; n = n.parentElement) { if (n.type === 'range') return; const s = getComputedStyle(n); if ((n.scrollHeight > n.clientHeight + 1 && /auto|scroll/.test(s.overflowY)) || (n.scrollWidth > n.clientWidth + 1 && /auto|scroll/.test(s.overflowX))) return; }
  if (e.cancelable) e.preventDefault();
}, { passive: false });
/* App.menu trên điện thoại là hộp thoại thật: chạm ra ngoài chỉ đóng menu, không bấm trúng thứ phía sau; chạy cả trên iPhone cũ */
const boSau = d => d.addEventListener('close', () => { if (document.documentElement.classList.contains('nhe')) return d.remove(); d.inert = true; setTimeout(() => d.remove(), 320); }); /* để kịp trượt đi rồi mới gỡ */
const menuDt = (nut, ds) => {
  const m = document.createElement('dialog'); m.className = 'menu'; m.setAttribute('aria-label', 'Chọn thao tác'); m._hash = location.hash;
  ve(m, ds.map((x, i) => html`<button type="button" data-i="${i}" class="${x.do ? 'do' : ''}" ${x.dang ? html`aria-current="true"` : ''}>${x.anh ? html`<img class="logo-da" src="${x.anh}" alt="">` : x.icon ? icon(x.icon) : ''}${x.ten}</button>`));
  document.body.append(m); keoDong(m); chanCuon(m);
  const luc = performance.now(), noi = _ngon;
  boSau(m);
  m.addEventListener('click', e => { if (e.isTrusted && performance.now() - luc < 400 && trungCho(e, noi)) return; const b = e.target.closest('[data-i]'), r = m.getBoundingClientRect(); if (b) { m.close(); ds[b.dataset.i].lam(nut); } else if (e.clientY < r.top || e.clientY > r.bottom || e.clientX < r.left || e.clientX > r.right) m.close(); });
  m.showModal();
};
/* Bàn phím điện thoại che phần dưới trang mà không báo cho CSS: đo rồi nhấc hộp thoại lên trên bàn phím */
if (window.visualViewport) {
  const vv = visualViewport, goc = document.documentElement.style;
  const do_ = () => {
    const phim = Math.round(innerHeight - vv.height), mo = phim > 80 && vv.scale < 1.05 && !!document.activeElement?.matches('input:not([type=checkbox],[type=radio],[type=file],[type=button]),textarea,[contenteditable]'); // không có ô chữ đang nhập thì đó là thanh địa chỉ, không phải bàn phím
    goc.setProperty('--phim', mo ? Math.max(0, Math.round(phim - vv.offsetTop)) + 'px' : '0px');
    document.documentElement.classList.toggle('co-phim', mo);
    if (mo) { goc.setProperty('--nhin', Math.round(vv.height) + 'px'); goc.setProperty('--nhin-tren', Math.round(vv.offsetTop) + 'px'); } else { goc.removeProperty('--nhin'); goc.removeProperty('--nhin-tren'); }
    const o = document.activeElement; if (mo && o?.closest('dialog .than')) requestAnimationFrame(() => o.scrollIntoView({ block: 'nearest' }));
  };
  vv.addEventListener('resize', do_); vv.addEventListener('scroll', do_);
}
/* ---------- Nút Lùi ----------
   Mở hộp trên điện thoại thì đặt thêm một "lớp hộp" vào lịch sử của trình duyệt; mở thêm hộp vẫn chỉ một lớp. Nhờ vậy Lùi (vuốt mép, phím
   Android) đóng hộp trên cùng chứ không rời màn; đang nhập dở thì hỏi trước. Hộp đóng hết bằng cách khác thì tự gỡ lớp đó.
   Sang màn khác khi lớp còn đó thì thay vào chỗ của nó, nên không bao giờ phải lùi thừa.
   Mỗi chỗ trong lịch sử có số riêng (state.i) để Lùi về đúng chỗ đang cuộn. Chuyển màn bằng App.diToi, rời trang bằng App.roi */
const _suaLS = history.replaceState.bind(history), _dayLS = history.pushState.bind(history), _cuon = new Map();
let _soMuc = Date.now(), _muc = 0, _lop = false, _urlLop = '', _tuLui = null, _nuotHash = false, _roi = false;
const danhMuc = () => { if (history.state?.i == null) _suaLS({ ...history.state, i: ++_soMuc }, ''); _muc = history.state.i; };
const lopHop = () => {
  if (_roi || _tuLui) return;
  const mo = !!$('dialog[open]') || !!App.dangLon?.();
  if (mo && !history.state?.hop && (dienThoai() || camUng())) { _dayLS({ i: _muc, hop: 1 }, ''); _lop = true; _urlLop = location.href; }
  else if (!mo && history.state?.hop) {
    const t = _tuLui = {}; history.back();
    setTimeout(() => { if (_tuLui === t) { _tuLui = null; if (t.sau) diHash(t.sau); } }, 800);
  }
};
const diHash = h => {
  if (_tuLui) { _tuLui.sau = h; return; }
  if (location.hash === h) App.lamMoi();
  else if (history.state?.hop) { _lop = false; location.replace(h); } else location.hash = h;
};
history.scrollRestoration = 'manual';
history.replaceState = (s, t, u) => { _suaLS(s ?? history.state, t, u); if (_lop) _urlLop = location.href; };
history.pushState = (s, t, u) => { (history.state?.hop ? _suaLS : _dayLS)(s, t, u); _lop = false; danhMuc(); };
const _moGoc = HTMLDialogElement.prototype.showModal;
HTMLDialogElement.prototype.showModal = function () { this._tu = tieuDiem.vet(document.activeElement) || tieuDiem.cho; _moGoc.call(this); lopHop(); };
addEventListener('scroll', () => _cuon.set(_muc, scrollY), { passive: true });
/* Đang cuộn menu bên trái thì tạm tắt vệt sáng theo con trỏ, dừng cuộn mới sáng lại; nếu không, cả menu nhấp nháy */
let _henBen; addEventListener('scroll', ({ target: b }) => { if (!b.matches?.('.ben')) return; b.classList.add('dang-cuon'); clearTimeout(_henBen); _henBen = setTimeout(() => b.classList.remove('dang-cuon'), 160); }, { capture: true, passive: true });
addEventListener('popstate', () => {
  const tuLop = _lop, t = _tuLui; _tuLui = null; _lop = false;
  if (history.state?.hop) { _lop = true; _urlLop = location.href; return lopHop(); } /* lớp cũ không còn hộp nào: lùi tiếp luôn */
  if (!tuLop || history.state?.i == null) return;
  /* Hộp có đổi đường dẫn lúc đang mở thì chỗ vừa về lấy đường dẫn mới, không vẽ lại màn */
  if (location.href !== _urlLop) { _nuotHash = location.hash !== new URL(_urlLop).hash; _suaLS(history.state, '', _urlLop); }
  if (!t) { const d = $$('dialog[open]').at(-1); if (d && !d.contains($('.dang-phong'))) d.thuDong ? d.thuDong() : d.close(); else App.thuNho?.(); }
  lopHop();
  if (t?.sau) diHash(t.sau);
});
/* Bấm đường dẫn trong hộp: màn mới thế chỗ lớp hộp */
addEventListener('click', e => {
  const a = e.target.closest?.('a[href^="#"]');
  if (a && !e.defaultPrevented && !e.ctrlKey && !e.metaKey && !e.shiftKey && (history.state?.hop || _tuLui)) { e.preventDefault(); diHash(a.getAttribute('href')); }
});
addEventListener('pageshow', () => { _roi = false; });
addEventListener('hashchange', e => {
  if (_nuotHash) { _nuotHash = false; return e.stopImmediatePropagation(); }
  const daCo = history.state?.i != null; danhMuc();
  App.cuonVe = daCo ? _cuon.get(_muc) || 0 : 0;
});
if (/^#hoi-quy\b/.test(location.hash)) history.replaceState(history.state, '', location.hash.replace('hoi-quy', 'cham-lai-khach-hang'));  // dấu trang lưu từ trước khi đổi tên
danhMuc(); if (history.state.hop) { _lop = true; _urlLop = location.href; setTimeout(lopHop); }
/* Có mạng lại thì tự tải màn đang báo lỗi */
addEventListener('online', () => { if ($('#trang [data-thu-lai]') && !$('dialog[open]')) App.lamMoi(); });
/* Sang màn khác thì popup của màn cũ đóng theo; đang nhập dở thì giữ lại */
addEventListener('hashchange', () => { if (!App.choDangNhap) for (const d of $$('dialog[open]').reverse()) if (d._hash !== undefined && d._hash !== location.hash && !d.dangBan?.()) d.close(); });

/* Trang đang mở là bản cũ: tự mở lại, mỗi phút một lần, không động vào lúc đang mở hộp */
const tuTaiLai = () => {
  if (navigator.onLine === false || Date.now() - (+sessionStorage.getItem('goi-hong') || 0) < 60000 || $('dialog[open]')) return false;
  sessionStorage.setItem('goi-hong', Date.now()); NoiLai.taiTrang(); return true;
};

let _soHop = 0;
const App = {
  me: null, meta: null, pages: {}, hien: null,
  /* Có ít nhất một trong các quyền (danh sách ở crm/quyen.py). Chỉ để ẩn hiện; máy chủ vẫn tự kiểm. */
  co: (...k) => k.some(x => App.me?.quyen.includes(x)),
  /* Dự án lên đơn ở nơi khác (vd POS Cake) thì CRM không lên đơn, và đơn lấy từ đó về chỉ xem.
     Bật chiều đẩy (dayBat) thì lên đơn ở CRM, đơn tự sang nơi đó; donPos = đơn đi hai chiều: CRM sửa, đi đơn, hủy; nơi đó quyết các bước giao */
  dv: () => App.meta?.du_an.loai === 'dich_vu', /* dự án Dịch vụ: không có khách, đơn, sản phẩm */
  dayBat: () => !!App.meta?.don_ngoai?.day,
  lenDon: () => App.co('don_tao') && (!App.meta?.don_ngoai || App.dayBat()),
  donKhoa: d => !!d.nguon && d.nguon === App.meta?.don_ngoai?.ma && !App.dayBat(),
  donPos: d => App.dayBat() && (d.nguon === App.meta.don_ngoai.ma || !!d.day),
  /* Trang tự hiện khi có quyền trùng id; trang nhiều quyền thì khai quyen:[...]. chung: true = ai vào dự án cũng có. Dự án tắt màn nào (tat_man trong du_an.json) thì không ai vào màn đó */
  duocVao: id => !!App.pages[id] && !App.meta?.du_an?.tat_man?.includes(id) && (!!App.pages[id].chung || App.co(...(App.pages[id].quyen || [id]))),
  /* App.page('viec', { ten:'Việc hôm nay', icon:'viec', quyen:['a','b'] (bỏ trống = quyền trùng id), async render(el, q){} }) */
  page(id, def) { const cu = App.pages[id]; if (cu?._sau) def.ten = cu.ten; App.pages[id] = def; },
  /* Màn nằm ở gói tải sau (giao_dien.py): menu có đủ tên, quyền; bấm vào mới tải phần vẽ rồi vẽ như thường */
  manSau(id, khai, url) {
    _goiSau.add(url);
    Object.defineProperty(khai, '_sau', { value: url });
    khai.render = async (el, q) => {
      try { await taiJs(url).catch(async e => { if (await NoiLai.con() || !await NoiLai.doi(GOC)) throw e; return taiJs(url); }); } catch (e) { /* máy chủ vừa lên bản mới, gói cũ không còn: mở lại trang là có, mỗi phút thử một lần */
        if (tuTaiLai()) return new Promise(() => { });
        throw e;
      }
      const p = App.pages[id]; if (p === khai) throw new Error('Màn này tải chưa đủ. Bấm Tải lại bản mới nhất'); return p.render(el, q);
    };
    App.pages[id] = khai;
  },
  diToi(id, q = {}) {
    const p = new URLSearchParams(q).toString(), h = '#' + id + (p ? '?' + p : '');
    diHash(h);
  },
  /* Rời hẳn trang (sang dự án khác, về Trung tâm) */
  roi(url) { _roi = true; if (history.state?.hop) location.replace(url); else location.assign(url); },
  async lamMoi() { await App._ve(true); App.demViec(); },
  /* Vẽ một màn, không nháy: màn cũ đứng yên tới khi màn mới sẵn sàng rồi mới thay một lần. Đã xem rồi thì hiện ngay số lần trước,
     hỏi lại máy chủ ngầm, có khác mới vẽ lại và chỉ khi người dùng chưa động vào màn. */
  async veMan(k, q, { conDung, giuCuon = false }) {
    if (k !== App.hien) ghiMan(k);
    const el = $('#trang'), y = scrollY, cuonVe = App.cuonVe || 0, dung = giuCuon ? null : new Set(), ht = document.documentElement;
    App.cuonVe = 0;
    const lam = async () => {
      const moi = document.createElement('div'); moi.className = 'trang trang-' + k;
      try { await App.pages[k].render(moi, { ...q }); }
      catch (e) {
        /* Màn hỏng vì phần mềm vừa lên bản mới, trang này còn giữ phần cũ: mở lại là hết, không phải lỗi mã */
        const lech = !e.ma && !e.mang && await App.lechBan();
        if (lech) { if (tuTaiLai()) return new Promise(() => { }); e = new Error('Phần mềm vừa có bản mới. Bấm Tải lại bản mới nhất'); } else console.error(e);
        ve(moi, trong('Chưa tải được màn hình này', e.message, html`<button type="button" class="nut" data-thu-lai>Thử lại</button>`)); on(moi, 'click', '[data-thu-lai]', () => lech ? App.taiLai() : App.lamMoi()); moi._loi = true;
      }
      return moi;
    };
    const thay = (moi, cuon, hieu, ngam = false) => {
      if (hieu) moi.classList.add('vao');
      Dong.chup(el.firstElementChild); tieuDiem.nho(el); el.replaceChildren(moi); App.hien = k; if (hieu) tieuDiem.cho = null; else tieuDiem.tra(); scrollTo(0, cuon); Dong.vao(moi, { doiMan: hieu, ngam });
      /* Hàng tab vuốt ngang trên điện thoại: đưa tab đang chọn vào tầm nhìn */
      $$('.tab > [aria-pressed=true]', moi).forEach(b => { const t = b.parentElement; if (t.scrollWidth > t.clientWidth) t.scrollLeft = b.offsetLeft - t.offsetLeft - (t.clientWidth - b.offsetWidth) / 2; });
    };
    const trongMan = !el.firstElementChild, hen = setTimeout(() => { if (!conDung()) return; ht.classList.add('dang-tai'); if (trongMan) ve(el, App.xuong()); }, 120);
    _dungKho = dung;
    let moi; try { moi = await lam(); } finally { if (_dungKho === dung) _dungKho = null; clearTimeout(hen); }
    if (!conDung()) return;
    ht.classList.remove('dang-tai');
    thay(moi, giuCuon ? y : cuonVe, App.hien !== k);
    if (!dung?.size || moi._loi) return;
    let dong = false; for (const ev of ['pointerdown', 'keydown', 'input']) moi.addEventListener(ev, () => { dong = true; }, { once: true, capture: true });
    const cu = [...dung].map(u => JSON.stringify(_kho.get(u)));
    const nay = await Promise.all([...dung].map(u => api._layMoi(u).then(JSON.stringify, () => null)));
    const con = () => conDung() && !dong && !$('dialog[open]') && el.firstElementChild === moi;
    if (!con() || nay.every((t, i) => t === null || t === cu[i])) return;
    _dungKho = new Set(); let m2; try { m2 = await lam(); } finally { _dungKho = null; }
    if (con() && !m2._loi) thay(m2, scrollY, false, true);
  },
  xuong: () => html`<div class="trang xuong-cho" role="status" aria-label="Đang tải"><i></i><i></i><i></i></div>`,
  /* Tải lại một khối ngay trong màn: khối cũ giữ nguyên, quá 0,22 giây mới mờ nhẹ. await App.nap(khoi, () => api.get(...)) */
  async nap(khoi, fn) {
    const h = setTimeout(() => khoi.classList.add('dang-nap'), 220);
    try { return await fn(); } finally { clearTimeout(h); khoi.classList.remove('dang-nap', 'cho-doi'); } /* cho-doi: màn vừa đổi cách xem, nội dung cũ còn hiện nhưng chưa cho bấm (chung.css) */
  },
  /* Gửi ảnh: thu nhỏ ngay trên máy rồi mới gửi (bản lớn và bản nhỏ vuông). Trả giá trị để lưu vào cột anh. tt: gửi vào kho của Trung tâm */
  async taiAnh(file, { lon = 1280, nho: n = 200, tt = !App.meta } = {}) {
    const noi = tt ? '/tt/api/anh' : '/api/anh', to = await thuNho(file, lon), be = await thuNho(file, n, true);
    const { ma } = await api.tep(noi, to); await api.tep(noi + '?nho=' + ma, be);
    return (tt ? 'tt:' : '') + ma;
  },
  tenNV: id => id === 'ql' ? 'Quản lý' : App.meta.users.find(u => u.id === id)?.name || 'Chưa giao',
  /* nut = [[tên, việc]]: nút bấm ngay trên thông báo; lau = số mili giây hiện */
  toast(msg, loai = 'ok', { nut = [], lau = 0 } = {}) {
    const t = document.createElement('div');
    t.className = 'toast ' + loai; t.textContent = msg; if (loai === 'loi') t.setAttribute('role', 'alert'); /* khung ẩn rồi mới hiện nên role=status của khung không chắc được đọc */
    /* Mỗi lúc một thông báo, báo lỗi thì ở lại cho kịp đọc. Chạm vào báo lỗi để tắt */
    const h = $('#toast'), tat = () => { t.remove(); if (!h.children.length && h.matches(':popover-open')) h.hidePopover(); };
    for (const x of [...h.children]) if (loai === 'loi' || !x.classList.contains('loi') || x.textContent === msg) x.remove();
    for (const [ten, lam] of nut) { const b = document.createElement('button'); b.type = 'button'; b.textContent = ten; b.addEventListener('click', () => { tat(); lam(); }); t.append(b); }
    h.append(t); t.addEventListener('click', tat);
    /* popover để nổi trên cả hộp thoại đang mở */
    if (h.showPopover) { if (h.matches(':popover-open')) h.hidePopover(); h.showPopover(); }
    setTimeout(tat, lau || (loai === 'loi' ? 6000 : 2800));
    return tat;
  },
  /* Bọc thao tác bấm: khóa nút khi đang gửi, báo lỗi. Trả true nếu xong. */
  async lam(nut, fn, xong) {
    if (nut?.disabled) return false;
    const dung = nut && nut === document.activeElement && tieuDiem.vet(nut); if (dung) tieuDiem.cho = dung; /* khóa nút thì trình duyệt bỏ tiêu điểm khỏi nút */
    if (nut) nut.disabled = true;
    /* Mạng chậm: nút chính nói rõ là đang gửi */
    const cham = setTimeout(() => { if (nut?.matches('.nut.chinh')) nut.classList.add('dang-gui'); }, 400);
    try { await fn(); if (xong) App.toast(xong); return true; }
    /* Hộp đã hiện lỗi ngay bên trong thì không báo thêm ở cuối màn hình */
    catch (e) { window.baoLoi?.(e); if (!nut?.closest('dialog')?.querySelector('[data-loi]:not([hidden])')) App.toast(e.message, 'loi'); return false; }
    finally { clearTimeout(cham); if (nut) { nut.disabled = false; nut.classList.remove('dang-gui'); } if (dung && tieuDiem.cho === dung) tieuDiem.tra(); }
  },
  /* App.modal({tieuDe, than:html``, rong:'', nut:'Lưu', luu:async(dl,dlg)=>{}, mo:(dlg)=>{}, keo:false})
     keo:true = ngăn kéo bên phải. huongDan:'don.len' = có nút Hướng dẫn mở bài đó. huy = chữ trên nút bên trái. luu nhận dữ liệu form; không ném lỗi thì tự đóng.
     Đang nhập dở mà bấm Esc, X, Hủy hay vùng tối thì hỏi lại. d.dong() đóng luôn không hỏi. */
  modal({ tieuDe, than, rong = '', nut = 'Lưu', huy = 'Hủy', luu, mo, keo = false, huongDan = '' }) {
    const d = document.createElement('dialog');
    d.className = (keo ? 'keo ' : 'hop ') + rong;
    const maTen = 'hop-' + ++_soHop; d.setAttribute('aria-labelledby', maTen);
    ve(d, html`<form method="dialog" novalidate><header><h2 id="${maTen}">${tieuDe}</h2>${huongDan && (App.trungTam || document.documentElement.dataset.ma === 'tt') ? new An(nutHuongDan(huongDan).outerHTML) : ''}<button type="button" class="nut-icon" data-dong aria-label="Đóng">${icon('dong')}</button></header>
      <div class="than">${than}</div>${luu ? html`<footer><button type="button" class="nut" data-dong>${huy}</button><button type="submit" class="nut chinh">${nut}</button></footer>` : ''}</form>`);
    document.body.append(d);
    const dong = () => { d.close(); };
    let ban = false, dangHoi = false;
    if (luu) for (const ev of ['input', 'change']) d.addEventListener(ev, e => { if ((e.isTrusted || e.nguoiChon) && e.target.matches('.than [name]')) ban = true; });
    if (luu) d.addEventListener('doi-anh', () => { ban = true; });
    d.thuDong = async () => {
      if (dangHoi) return;
      if (ban) { dangHoi = true; const bo = await App.hoi('Bỏ nội dung đang nhập?', { nut: 'Bỏ, không lưu', huy: 'Nhập tiếp', nguy: true, giaiThich: 'Nội dung vừa nhập chưa được lưu.' }); dangHoi = false; if (!bo) return; }
      dong();
    };
    boSau(d);
    const luc = performance.now(), noi = _ngon; d.addEventListener('click', e => { if (e.isTrusted && performance.now() - luc < 450 && trungCho(e, noi)) { e.preventDefault(); e.stopPropagation(); } }, true);
    d._hash = location.hash; d.dangBan = () => ban;
    /* Điện thoại: chạm vùng tối hoặc kéo thanh tiêu đề xuống thì đóng */
    d.addEventListener('click', e => { if (e.target === d && dienThoai()) d.thuDong(); });
    keoDong(d);
    chanCuon(d);
    /* Chrome chỉ cho chặn đóng một lần mỗi lượt bấm chuột, nên tự bắt phím Esc để bấm nhiều lần vẫn hỏi */
    d.addEventListener('keydown', e => { if (e.key === 'Escape' && !e.defaultPrevented && !e.isComposing) { e.preventDefault(); d.thuDong(); } });
    d.addEventListener('cancel', e => { if (e.target === d) { e.preventDefault(); d.thuDong(); } });
    on(d, 'click', '[data-dong]', () => d.thuDong());
    d.dong = dong;
    $('form', d).addEventListener('submit', async e => {
      e.preventDefault();
      if (luu && await App.lam($('footer .chinh', d), () => luu(App.form($('form', d)), d))) dong();
    });
    d.showModal(); if (camUng() && document.activeElement?.matches('.nut-hd')) document.activeElement.blur(); mo?.(d);
    /* Máy cảm ứng không tự nhảy vào ô chữ: bàn phím bật lên sẽ che nửa hộp */
    if (!camUng() && document.activeElement?.matches('dialog, [data-dong], .nut-hd')) $('.than :is(input,select,textarea):not([type=hidden],[type=date],:disabled)', d)?.focus({ preventScroll: true });
    return d;
  },
  hoi(cau, { nut = 'Đồng ý', huy = 'Quay lại', nguy = false, giaiThich = '' } = {}) {
    return new Promise(res => {
      let kq = false;
      const d = App.modal({ tieuDe: cau, than: html`<p class="mo">${giaiThich}</p>`, rong: 'nho', nut, huy, luu: async () => { kq = true; } });
      if (nguy) $('footer .chinh', d).classList.add('nguy');
      d.addEventListener('close', () => res(kq));
    });
  },
  /* Đọc form theo name. Nhiều ô kiểm cùng tên có data-ds -> mảng; một ô kiểm -> true/false; .tien -> số */
  form(f) {
    const o = {};
    for (const i of $$('[name]', f)) {
      if (i.disabled) continue;
      if (i.type === 'checkbox') { if ('ds' in i.dataset) { o[i.name] ||= []; if (i.checked) o[i.name].push(i.value); } else o[i.name] = i.checked; }
      else if (i.type === 'radio') { o[i.name] ??= ''; if (i.checked) o[i.name] = i.value; }
      else if (i.classList.contains('o-tien')) o[i.name] = Number(i.value.replace(/\D/g, '') || 0);
      else o[i.name] = i.value.trim();
    }
    return o;
  },
  /* Giá đã duyệt của một mã hoặc một combo (du_an.combo); null khi còn mã chưa duyệt giá hoặc đã ngừng bán */
  giaSP(ma) { const s = App.meta.san_pham.find(x => x.ma === ma); return s?.gia_duyet ? s.gia : null; },
  giaCombo(b) { return Object.entries(b.dong).reduce((t, [ma, n]) => { const g = App.giaSP(ma); return t == null || g == null ? null : t + g * n; }, 0); },
  /* Điền tên khách, tên sale, giá, ô hồ sơ... vào lời thoại. Thẻ: [Tên KH] [Tên Sale] [Dự án] [giá <tên ngắn sản phẩm>] [giá combo <tên>]
     [<tên ô hồ sơ>], và thẻ riêng khai ở du_an.json mục "the". Thẻ chưa có dữ liệu thì giữ nguyên để sale tự điền */
  dienLoi(s, c = {}) {
    const da = App.meta.du_an, thuong = v => /^\p{Lu}\p{Ll}/u.test(v || '') ? v[0].toLowerCase() + v.slice(1) : v, gon = v => String(v).trim().toLowerCase();
    const oChu = t => t && thuong(hoSo.nhan(t, hoSo.gt(c, t.khoa)).map((x, i) => i ? thuong(x) : x).join(', '));
    const nhom = oChu(hoSo.oNhom()), gia = n => n == null ? '[giá chờ duyệt]' : fmt.tien(n);
    const thay = { 'Tên KH': c.name, 'Tên': c.name, 'Tên Sale': App.me.name, 'Dự án': da.ten, 'Tên thương hiệu': da.ten, 'nhu cầu': thuong(c.wish) || nhom, 'mong muốn': thuong(c.wish),
      'sản phẩm': c.current_product, 'tên bộ': c.solution, 'bộ phù hợp': c.solution, 'Tên bộ sản phẩm': c.solution };
    const tim = k => {
      if (thay[k]) return thay[k];
      const m = gon(k), rieng = da.the?.[k];
      if (rieng) return hoSo.o(rieng) ? oChu(hoSo.o(rieng)) : thuong(c[rieng]);
      if (m.startsWith('giá combo ')) { const b = da.combo.find(x => gon(x.ten) === m.slice(10).trim()); return b && gia(App.giaCombo(b)); }
      if (m.startsWith('giá ')) { const p = App.meta.san_pham.find(x => [x.ngan, x.ten, x.ma].some(t => t && gon(t) === m.slice(4).trim())); return p && gia(App.giaSP(p.ma)); }
      return oChu(da.truong.find(t => gon(t.ten) === m || t.nhan && gon(t.nhan) === m));
    };
    let t = String(s || '').replace(/\[([^\]]+)\]/g, (m, k) => tim(k) || m).replace(/(?<!\p{L})([Bb])ộ bộ(?!\p{L})/giu, '$1ộ');
    /* "chị em" chỉ phụ nữ nói chung thì giữ; "chị" gọi khách thì đổi theo xưng hô trong hồ sơ */
    const xh = c.xung_ho;
    if (xh && xh !== 'Chị') t = t.replace(/(?<!\p{L})([Cc])hị(?! em (?:mình|phụ nữ|hay|nghĩ|có)(?!\p{L}))(?!\p{L})/gu, (m, a) => a === 'C' ? xh : xh.toLowerCase());
    return t;
  },
  /* Số trên thanh bên; cũng là nhịp kiểm tra cài đặt vừa đổi và đã sang ngày mới. App.dem giữ kết quả gần nhất. */
  async demViec() {
    if (App.choDangNhap) return;
    let d;
    try { d = await api.get('/api/viec/dem'); } catch { return; }
    return App.nhanDem(d);
  },
  async nhanDem(d) {
    const cu = App.dem || {}, dat = (id, n, title, do_) => { for (const b of $$(`[data-dem="${id}"]`)) { b.textContent = n || ''; b.title = n ? title : ''; b.classList.toggle('do', !!do_); } };
    App.dem = d;
    dat('cho-duyet', d.cho_duyet, `${d.cho_duyet} hạng mục chờ bạn duyệt`); dat('ke-hoach', d.ke_hoach, d.ke_hoach_tre ? `${d.ke_hoach_tre} việc của bạn trễ hạn` : 'việc của bạn đang làm', d.ke_hoach_tre);
    dat('lich-noi-dung', d.bai_cho, `${d.bai_cho} bài chờ bạn duyệt`);
    dat('viec', d.can_lam, d.qua_han ? `${d.qua_han} việc quá hạn` : 'việc cần làm', d.qua_han);
    dat('cham-diem', d.diem_moi, `${d.diem_moi} phiếu chấm mới`);
    if (App.cdV !== d.cd_v) await App.taiMeta(true).catch(() => { });
    if (cu.hom_nay && cu.hom_nay !== d.hom_nay && !$('dialog[open]')) App._ve(true);
  },
  /* Bảng chọn nhỏ cạnh nút (điện thoại: tấm dưới màn hình). App.menu(nut, [{ten, icon, lam, do:true}]) */
  menu(nut, ds) {
    if (dienThoai()) return menuDt(nut, ds.filter(Boolean));
    const m = document.createElement('div'); m.className = 'menu'; m.popover = 'auto'; m.setAttribute('role', 'menu');
    ve(m, ds.filter(Boolean).map((x, i) => html`<button type="button" role="menuitem" data-i="${i}" class="${x.do ? 'do' : ''}" ${x.dang ? html`aria-current="true"` : ''}>${x.anh ? html`<img class="logo-da" src="${x.anh}" alt="">` : x.icon ? icon(x.icon) : ''}${x.ten}</button>`));
    (nut.closest('dialog') || document.body).append(m); m.showPopover();
    const r = nut.getBoundingClientRect(), tren = r.bottom + m.offsetHeight + 8 > innerHeight && r.top > m.offsetHeight;
    m.style.left = Math.max(8, Math.min(innerWidth - m.offsetWidth - 8, r.right - m.offsetWidth)) + 'px'; m.style.top = (tren ? r.top - m.offsetHeight - 6 : r.bottom + 6) + 'px';
    m.addEventListener('toggle', e => { if (e.newState === 'closed') m.remove(); });
    m.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); m.hidePopover(); nut.focus(); } if (e.key === 'Tab') { m.hidePopover(); nut.focus(); } }); /* Esc: không đóng lây hộp thoại bên dưới. Tab: đóng rồi đi tiếp từ nút đã bấm */
    on(m, 'click', '[data-i]', b => { m.hidePopover(); ds.filter(Boolean)[b.dataset.i].lam(nut); });
    on(m, 'keydown', 'button', (b, e) => { const k = { ArrowDown: b.nextElementSibling, ArrowUp: b.previousElementSibling }[e.key]; if (k) { e.preventDefault(); k.focus(); } });
    $('button', m).focus({ preventScroll: true });
  },
  /* Bảng chọn cách gọi. Chọn gọi thì phát 'goi-khach' để chỗ ghi kết quả (viec.js, ho-so.js) biết. Số chỉ ra ngoài qua đúng đường dẫn người dùng bấm */
  bangGoi(nut, { goiSo: so, goiK: id, goiV: viec } = nut.dataset) {
    const bao = () => { if (id) (nut.isConnected ? nut : document.body).dispatchEvent(new CustomEvent('goi-khach', { bubbles: true, detail: { id: +id, viec: +viec || 0 } })); };
    App.menu(nut, [{ ten: `Gọi ${fmt.sdt(so)}`, icon: 'goi', lam: () => { bao(); location.href = 'tel:' + so; } },
      { ten: 'Mở Zalo để gọi', icon: 'chat', lam: () => { bao(); open('https://zalo.me/' + so.replace('+', ''), '_blank', 'noopener,noreferrer'); } },
      { ten: 'Chép số', icon: 'chep', lam: () => App.chep(so, 'Đã chép số') }]);
  },
  /* Bảng đã có đủ dữ liệu trong máy: tự chia trang. ve1(ds của trang) trả html (thường là <table>). Trả hàm doi(dsMoi) */
  chiaTrang(host, ds, ve1, moi = soDong()) {
    let trang = 1;
    const lai = () => { trang = Math.max(1, Math.min(trang, Math.ceil(ds.length / moi))); ve(host, html`${phanTrang({ tong: ds.length, trang, moi })}${ve1(ds.slice((trang - 1) * moi, trang * moi))}`); };
    on(host, 'click', '.phan-trang [data-trang]', b => { trang = +b.dataset.trang; lai(); });
    on(host, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; trang = 1; lai(); });
    lai();
    return m => { ds = m; trang = 1; lai(); };
  },
  async chep(s, bao = 'Đã chép lời thoại') {
    try { await navigator.clipboard.writeText(s); }
    catch { const t = document.createElement('textarea'); t.value = s; const cu = document.activeElement; ($$('dialog[open]').pop() || document.body).append(t); t.select(); document.execCommand('copy'); t.remove(); cu?.focus({ preventScroll: true }); }
    App.toast(bao);
  },
};

/* Khối dựng sẵn */
const _i = {
  tim_yeu: 'M12 20s-7-4.6-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.4-7 10-7 10z', hai_chieu: 'M8 20V5M4 9l4-4 4 4M16 4v15M12 15l4 4 4-4', hai_ben: 'M4 5h6v14H4zM14 5h6v14h-6zM6 9h2M16 9h2M6 13h2M16 13h2', viec: 'M9 6h11M9 12h11M9 18h11M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2', khach: 'M16 20v-1a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v1M9.5 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7M21 20v-1a4 4 0 0 0-3-3.8M16 4.2a3.5 3.5 0 0 1 0 6.6',
  cot: 'M4 4h4v16H4zM10 4h4v10h-4zM16 4h4v13h-4z', goi: 'M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a1 1 0 0 1-1 1A15 15 0 0 1 4 5a1 1 0 0 1 1-1', don: 'M6 7h12l1 13H5zM9 7a3 3 0 0 1 6 0',
  lich: 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4', diem: 'M12 4l2.4 5 5.6.7-4.1 3.8 1.1 5.5-5-2.8L7 19l1.1-5.5L4 9.7 9.6 9z', dong_ho: 'M4 18a9 9 0 1 1 16 0zM12 16l4-5', lap: 'M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4', bieudo: 'M4 20h16M7 16v-5M12 16V6M17 16v-8',
  caidat: 'M4 7h10M18 7h2M4 17h2M10 17h10M16 5v4M8 15v4', them: 'M12 5v14M5 12h14', tim: 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14M20 20l-4-4', dong: 'M6 6l12 12M18 6L6 18',
  menu: 'M4 7h16M4 12h16M4 17h16', gap: 'M4 12h16M8 4l4 4 4-4M8 20l4-4 4 4', ban_do: 'M9 4L3 6.500v13.500l6-2.500 6 2.500 6-2.500V4l-6 2.500zM9 4v13.500M15 6.500v13.500', xuong: 'M6 9l6 6 6-6', ba_cham: 'M12 6v.1M12 12v.1M12 18v.1', loc: 'M4 6h16M7 12h10M10 18h4', nguoi: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8M4 21a8 8 0 0 1 16 0', khoa: 'M6 11h12v9H6zM9 11V8a3 3 0 0 1 6 0v3', tien: 'M3 7h18v10H3zM12 14.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5M6.5 12v.1M17.5 12v.1', hop: 'M4 8l8-4 8 4v8l-8 4-8-4zM4 8l8 4 8-4M12 12v8', kho: 'M3 20V9l9-5 9 5v11M7 20v-8h10v8M7 16h10', chat: 'M4 5h16v11H9l-5 4z', dich: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8', xe: 'M3 6h11v10H3zM14 10h4l3 3v3h-7M7 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4M17 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4', xoa: 'M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13', gon: 'M4 5h16v14H4zM9 5v14', lui: 'M9 14L4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3', chuong: 'M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4',
  loa: 'M4 10v4h4l7 4V6L8 10zM18.500 9a4 4 0 0 1 0 6', may: 'M4 4h16v6H4zM4 14h16v6H4zM8 7v.1M8 17v.1', nao: 'M12 5.500a3 3 0 0 0-5.500-1.200A3.200 3.200 0 0 0 4 9a3.500 3.500 0 0 0 .5 6.500A3.300 3.300 0 0 0 12 18zM12 5.500a3 3 0 0 1 5.500-1.200A3.200 3.200 0 0 1 20 9a3.500 3.500 0 0 1-.5 6.500A3.300 3.300 0 0 1 12 18zM8 10h1.500M14.500 13H16', van_phong: 'M4 21V5l8-2v18M12 8l8 2v11M2 21h20M7 8h2M7 12h2M7 16h2M15 13h2M15 17h2',
  bang_mau: 'M12 3a9 9 0 100 18c1.500 0 2-1 1.500-2.200-.7-1.600.3-2.800 2-2.800H18a3 3 0 003-3.200C20.700 7 17 3 12 3zM7.500 12v.1M9.500 7.800v.1M14.500 7.800v.1', chep: 'M9 9h11v11H9zM5 15H4V4h11v1', canh: 'M12 4l9 16H3zM12 10v4M12 17v.1', xong: 'M5 12l5 5 9-10', phai: 'M9 6l6 6-6 6', trai: 'M15 6l-6 6 6 6', sua: 'M4 20h4L19 9l-4-4L4 16z', tai: 'M12 4v11M8 11l4 4 4-4M5 20h14', len: 'M12 16V5M8 9l4-4 4 4M5 20h14', ra: 'M10 4H5v16h5M15 8l4 4-4 4M19 12H9',
};
const icon = t => new An(`<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${_i[t] || ''}"/></svg>`);
/* nhóm màu trạng thái: moi / dang / tot / chu-y / dung */
const mauTT = s => s === 'Data mới' ? 'moi' : ['Từ chối liên hệ', 'Sai số', 'Không nhu cầu'].includes(s) ? 'dung' : ['Khiếu nại', 'Hủy đơn', 'Hoàn hàng'].includes(s) ? 'xau'
  : ['Không nghe máy', 'Đến kỳ Resale', 'Chờ giao'].includes(s) ? 'chu-y' : ['Giao hàng thành công', 'Giao thành công', 'Đang CSKH', 'Khách mua lại', 'Khách trung thành'].includes(s) ? 'tot' : 'dang';
const nhanTT = s => html`<span class="tt ${mauTT(s)}">${s === 'Giao thành công' ? 'Đã giao' : s}</span>`;
const chon = (name, ds, gt = '', { rong, nhan, lop } = {}) => html`<select name="${name}" ${lop ? html`class="${lop}"` : ''} ${nhan ? html`aria-label="${nhan}"` : ''}>${rong != null ? html`<option value="">${rong}</option>` : ''}${ds.map(x => { const [v, t] = Array.isArray(x) ? x : [x, x]; return html`<option value="${v}" ${String(v) === String(gt) ? 'selected' : ''}>${t}</option>`; })}</select>`;
const o = (nhan, inner, { goi = '', ca = false, bat = false } = {}) => html`<label class="o ${ca ? 'ca' : ''}"><span>${nhan}${bat ? html`<b class="bat"> *</b>` : ''}</span>${inner}${goi ? html`<small>${goi}</small>` : ''}</label>`;
const trong = (tieu, mo = '', nut = '') => html`<div class="trong"><i class="trong-hinh" aria-hidden="true">${icon(loaiSo(tieu)[0])}</i><strong>${tieu}</strong>${mo ? html`<p>${mo}</p>` : ''}${nut}</div>`;
/* Ô ngày kèm chữ "Thứ Ba, 29/12/2026" để khỏi nhầm ngày với tháng khi trình duyệt hiện kiểu Mỹ */
const thuNgay = s => /^\d{4}-\d\d-\d\d$/.test(s || '') ? ['Chủ nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'][new Date(s + 'T00:00').getDay()] + ', ' + fmt.ngay(s) : '';
/* Ô hồ sơ riêng của dự án, khai ở du_an.json mục "truong" (xem crm/ho_so.py). Giá trị nằm ở c[khoa] (hồ sơ đầy đủ) hoặc c.o[khoa] (danh sách, việc) */
const hoSo = {
  o: k => App.meta.du_an.truong.find(t => t.khoa === k),
  hien: () => App.meta.du_an.truong.filter(t => !t.an),
  kem: k => App.meta.du_an.truong.filter(t => t.cung === k), // ô vẽ ngay dưới ô k
  oNhom: () => hoSo.o(App.meta.du_an.nhom_khach?.khoa),
  gt: (c, k) => c.o && k in c.o ? c.o[k] : c[k],
  luaChon: t => Array.isArray(t.lua_chon) ? t.lua_chon.map(x => [x, x]) : Object.entries(t.lua_chon || {}),
  /* Các mã đang chọn của ô chon hoặc nhieu */
  chon: (c, t) => { const v = t && hoSo.gt(c, t.khoa); return Array.isArray(v) ? v : v ? [v] : []; },
  /* Danh sách chữ để hiện; rỗng = chưa có */
  nhan: (t, v) => t.kieu === 'nhieu' ? (v || []).map(k => t.lua_chon[k] || k) : t.kieu === 'co' ? (v ? ['Có'] : []) : t.kieu === 'ngay' ? (v ? [fmt.ngay(v)] : []) : v ? [String(v)] : [],
  chu: (t, v) => hoSo.nhan(t, v).join(', '),
  /* {khóa ô: [giá trị]}: có ô nào đang mang một trong các giá trị đó không */
  hop: (dk, c) => Object.entries(dk || {}).some(([k, ds]) => { const v = hoSo.gt(c, k); return Array.isArray(v) ? v.some(x => ds.includes(x)) : ds.includes(v); }),
  /* Luật tạm dừng bán của dự án (du_an.json mục "tam_dung"), tính tại chỗ để vừa đánh dấu là lời chào bán ẩn ngay. Máy chủ vẫn là nơi chặn */
  tamDung: c => { const l = App.meta.du_an.tam_dung; return !!l && hoSo.hop(l.khi, c) && !(l.tru && hoSo.gt(c, l.tru)); },
  /* Các phần hồ sơ riêng: gom theo "nhom", hoặc một phần chung khi dự án đặt "phan_rieng". [{khoa, ten, ngan, ds}] */
  phan: () => {
    const g = App.meta.du_an.phan_rieng, ds = hoSo.hien(), kq = [];
    if (g) return ds.length ? [{ khoa: 'rieng0', ten: g.ten, ngan: g.ngan || g.ten, ds }] : [];
    for (const t of ds) {
      const ten = t.nhom || 'Thông tin thêm', p = kq.find(x => x.ten === ten);
      if (p) p.ds.push(t); else kq.push({ khoa: 'rieng' + kq.length, ten, ngan: ten, ds: [t] });
    }
    return kq;
  },
};
const oNgay = (name, gt = '', { min, max, nhan } = {}) => html`<span class="o-ngay"><input type="date" name="${name}" value="${gt || ''}" ${min ? html`min="${min}"` : ''} ${max ? html`max="${max}"` : ''} ${nhan ? html`aria-label="${nhan}"` : ''}><i>${thuNgay(gt)}</i></span>`;
const nvChon = (name, gt, opt) => chon(name, App.meta.users.filter(u => u.active || u.id === gt).map(u => [u.id, App.tenRo?.(u) ?? u.name]), gt, opt); // trùng tên thì kèm vai trò
/* Danh sách sale để lọc: không có tên cấp quản lý (trừ người đang chọn sẵn), họ gom vào mục 'ql' đứng cuối. het: kèm tài khoản đã khóa; gom = false: màn chưa lọc được theo nhóm */
const laQL = id => id === 'ql' || !!App.meta.users.find(u => u.id === id)?.ql;
const dsSale = (gt = '', { het = false, gom = true } = {}) => [...App.meta.users.filter(u => String(u.id) === String(gt) || !u.ql && (het || u.active)).map(u => [u.id, (App.tenRo?.(u) ?? u.name) + (het && !u.active ? ' (đã khóa)' : '')]), ...(gom && App.meta.users.some(u => u.ql) ? [['ql', 'Quản lý']] : [])];
const maSale = v => v === 'ql' ? v : Number(v) || '';
/* Tách cấp quản lý khỏi bảng xếp hạng: [các dòng sale, một dòng cộng của quản lý hoặc null] */
const tachQL = (ds, cot) => { const ql = ds.filter(x => laQL(x.id)); return [ds.filter(x => !laQL(x.id)), ql.length ? { id: 'ql', name: 'Quản lý', ...Object.fromEntries(cot.map(c => [c, ql.reduce((t, x) => t + (x[c] || 0), 0)])) } : null]; };
/* Dòng ghi chú dưới bảng xếp hạng, để các dòng cộng lại vẫn khớp tổng */
const ghiQL = ql => ql?.doanh_thu ? html`<p class="mo nho-chu ghi-ql">Quản lý: ${fmt.tien(ql.doanh_thu)}, ${fmt.so(ql.so_don)} đơn. Có trong tổng, không xếp hạng.</p>` : '';
/* Số lượng đi kèm chữ luôn để trong ngoặc: Gọi điện (49) */
const dem = n => html`<span class="dem so">(${fmt.so(n)})</span>`;
/* Dòng bảng bấm vào là mở, trong dòng không có nút nào làm việc đó: thêm tabindex="0" data-enter vào <tr> để Tab tới được, Enter thì như bấm chuột */
document.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.defaultPrevented && e.target.matches?.('tr[data-enter]')) { e.preventDefault(); e.target.click(); } });
/* Đường dẫn ảnh. nho = bản nhỏ cho danh sách */
const anhUrl = (a, nho = true) => a.startsWith('tt:') ? `/tt/anh?ma=${a.slice(3)}${nho ? '&nho=1' : ''}` : `${GOC}/api/anh?ma=${a}${nho ? '&nho=1' : ''}`;
/* 'nam' / 'nu' / '' theo cách xưng hô */
const gioiTheo = xh => ['Chị', 'Cô', 'Bà', 'Dì'].includes(xh) ? 'nu' : ['Anh', 'Chú', 'Ông', 'Cậu'].includes(xh) ? 'nam' : '';
const _hinhGioi = { // vai, tóc đậm; mặt nhạt
  nam: '<path d="M6 40c0-9 6-13 14-13s14 4 14 13z"/><circle class="mat" cx="20" cy="17" r="8"/><path d="M11.500 16c-1-8 3-11 8.500-11s9.500 3 8.500 11c-1-3-2-4.500-3.500-5-3 1-7 1-10 0-1.500.5-2.500 2-3.500 5z"/>',
  nu: '<path d="M9.500 30C7 12 11 4.500 20 4.500S33 12 30.500 30z"/><path d="M6 40c0-8 6-11 14-11s14 3 14 11z"/><circle class="mat" cx="20" cy="18" r="7.500"/><path d="M12 17c0-7 3-9 8-9s8 2 8 9c-3-1-5-2.500-6-4.500-2 2.500-6 4-10 4.500z"/>',
};
/* Avatar tròn: ảnh thật, không có thì hình nam nữ mặc định, không rõ giới thì chữ cái đầu, màu theo tên. co = 'be' | 'lon' | '' */
const chuDau = (ten, co = '', { anh = '', gioi = '', xung_ho = '' } = {}) => {
  const t = String(ten || '?').replace(/\(.*?\)/g, '').trim().split(/\s+/), k = [...t.join('')].reduce((a, c) => a + c.codePointAt(0), 0) % 5, g = gioi || gioiTheo(xung_ho);
  if (anh) return html`<img class="dd ${co}" src="${anhUrl(anh)}" alt="" loading="lazy" decoding="async">`;
  if (g) return html`<span class="dd k${k} hinh ${co}" aria-hidden="true">${new An(`<svg viewBox="0 0 40 40">${_hinhGioi[g]}</svg>`)}</span>`;
  return html`<span class="dd k${k} ${co}" aria-hidden="true">${(t.at(-1)?.[0] || '?').toUpperCase()}</span>`;
};
/* Avatar của một nhân viên theo mã (lấy từ App.meta.users) hoặc của một khách {name, anh, xung_ho} */
const ddNV = (id, co = 'be') => { const u = App.meta.users.find(x => x.id === id); return u ? chuDau(u.name, co, u) : ''; };
const ddKhach = (c, co = '') => chuDau(c.name, co, c);
/* Ảnh đại diện sản phẩm: ảnh đầu tiên, chưa có thì hình hộp. sp = {anh:[mã ảnh]} hoặc mã sản phẩm */
const anhSP = (sp, co = '') => { const p = typeof sp === 'string' ? App.meta.san_pham.find(x => x.ma === sp) : sp, a = p?.anh?.[0]; return a ? html`<img class="anh-sp ${co}" data-ten="${p.ma || ''}" src="${anhUrl(a, co !== 'lon')}" alt="" loading="lazy" decoding="async">` : html`<span class="anh-sp trong-anh ${co}" aria-hidden="true">${icon('hop')}</span>`; };
/* Rê chuột vào ảnh sản phẩm nhỏ thì hiện ảnh lớn kèm mã. Nằm trên cả hộp thoại (popover), chỉ có ở máy dùng chuột */
(() => {
  let hop = null, cho = 0;
  const dong = () => { clearTimeout(cho); if (hop?.matches(':popover-open')) hop.hidePopover(); };
  document.addEventListener('mouseover', e => {
    const i = e.target.closest?.('img.anh-sp:not(.lon)'); if (!i || i.width > 120 || !matchMedia('(hover: hover)').matches) return;
    clearTimeout(cho); cho = setTimeout(() => {
      if (!i.isConnected) return;
      if (!hop) { hop = document.createElement('div'); hop.className = 'xem-anh'; hop.popover = 'manual'; document.body.append(hop); }
      ve(hop, html`<img src="${i.src}" alt="">${i.dataset.ten ? html`<b>${i.dataset.ten}</b>` : ''}`);
      const lon = new Image(); lon.onload = () => { const h = $('img', hop); if (h && h.src === i.src) h.src = lon.src; }; if (/&nho=1$/.test(i.src)) lon.src = i.src.replace(/&nho=1$/, '');
      if (!hop.matches(':popover-open')) hop.showPopover();
      const o = i.getBoundingClientRect(), w = hop.offsetWidth, c = hop.offsetHeight;
      hop.style.left = (o.right + 10 + w > innerWidth - 8 ? Math.max(8, o.left - w - 10) : o.right + 10) + 'px'; hop.style.top = Math.min(Math.max(8, o.top + o.height / 2 - c / 2), Math.max(8, innerHeight - c - 8)) + 'px';
    }, 120);
  });
  document.addEventListener('mouseout', e => { if (e.target.closest?.('img.anh-sp')) dong(); });
  for (const k of ['scroll', 'pointerdown', 'hashchange']) addEventListener(k, dong, true);
})();
/* Ô chọn avatar trong biểu mẫu, không bắt buộc. Giá trị nằm ở ô ẩn [name=ten]. Ảnh gửi lên ngay khi chọn. mac = thứ hiện khi chưa có ảnh */
const oAnh = (name, gt = '', mac = '') => html`<div class="o-anh" data-o-anh><span data-xem>${gt ? html`<img class="dd lon" src="${anhUrl(gt)}" alt="">` : mac || chuDau('?', 'lon')}</span><template>${mac || chuDau('?', 'lon')}</template><input type="hidden" name="${name}" value="${gt}">
  <label class="nut be">${icon('len')}<span>Chọn ảnh</span><input type="file" accept="image/jpeg,image/png,image/webp" hidden></label><button type="button" class="nut be" data-bo-anh ${gt ? '' : 'hidden'}>Bỏ ảnh</button></div>`;
document.addEventListener('change', async e => {
  const f = e.target.closest?.('[data-o-anh] input[type=file]'); if (!f?.files[0]) return;
  const h = f.closest('[data-o-anh]'), tep = f.files[0]; f.value = ''; h.classList.add('dang-nap');
  try { const a = await App.taiAnh(tep, { lon: 512, tt: !App.meta || 'tt' in h.dataset }); $('input[type=hidden]', h).value = a; ve($('[data-xem]', h), html`<img class="dd lon" src="${anhUrl(a)}" alt="">`); $('[data-bo-anh]', h).hidden = false; h.dispatchEvent(new Event('doi-anh', { bubbles: true })); }
  catch (err) { App.toast(err.message, 'loi'); } finally { h.classList.remove('dang-nap'); }
});
document.addEventListener('click', e => { const b = e.target.closest?.('[data-bo-anh]'); if (!b) return; const h = b.closest('[data-o-anh]'); $('input[type=hidden]', h).value = ''; $('[data-xem]', h).innerHTML = $('template', h).innerHTML; b.hidden = true; h.dispatchEvent(new Event('doi-anh', { bubbles: true })); });
/* Danh sách tệp Word, Excel, PDF của một bản ghi, dùng ở hồ sơ nhân viên, hợp đồng, hồ sơ dự án.
   duong: đường API nhận tệp; q: phần nói rõ gắn vào đâu; tệp tải về ở duong + '/tai', bỏ ở duong + '/bo'. Xong mỗi lượt phát sự kiện doi-tep để màn tải lại.
   Tệp quá TEP_TOI_DA thì cảnh báo rõ tên, dung lượng và không gửi đi; máy chủ (loi/crm/kho_tep.py) kiểm lại */
const TEP_MB = 1048576, TEP_TOI_DA = 10 * TEP_MB, TEP_DUOI = { pdf: 'PDF', doc: 'Word', docx: 'Word', xls: 'Excel', xlsx: 'Excel' };
const nangTep = n => n >= TEP_MB ? `${(n / TEP_MB).toFixed(1).replace('.', ',')} MB` : `${Math.max(1, Math.round(n / 1024))} KB`;
const oTep = ({ ds, sua, duong, q = {}, rong = 'Chưa có tệp nào.', goi = '' }) => html`<div class="kho-tep" data-kho-tep="${duong}" data-q="${new URLSearchParams(q)}">
  ${ds.length ? html`<ul>${ds.map(t => html`<li><i class="${TEP_DUOI[t.duoi]}" aria-hidden="true">${TEP_DUOI[t.duoi]}</i><div><a href="${duong.startsWith('/tt/') ? '' : GOC}${duong}/tai?id=${t.id}" download="${t.ten}">${t.ten}</a><small>${nangTep(t.nang)}, ${fmt.ngay(t.luc.slice(0, 10))}</small></div>${sua ? html`<button type="button" class="nut-icon" data-bo-tep="${t.id}" data-ten="${t.ten}" aria-label="Bỏ tệp ${t.ten}" title="Bỏ tệp">${icon('xoa')}</button>` : ''}</li>`)}</ul>` : rong ? html`<p class="mo">${rong}</p>` : ''}
  ${sua ? html`<div class="kho-tep-them"><button type="button" class="nut be" data-chon-tep>${icon('len')}<span>Tải tệp lên</span></button><small class="mo">Word, Excel, PDF, tối đa ${TEP_TOI_DA / TEP_MB} MB mỗi tệp${goi ? '. ' + goi : ''}</small></div>` : ''}</div>`;
const baoTep = (tieuDe, ds, chu) => App.modal({ tieuDe, rong: 'nho', than: html`<div class="kho-tep-bao"><ul>${ds.map(([t, v]) => html`<li><b>${t}</b><span>${v}</span></li>`)}</ul><p class="mo">${chu}</p><button type="button" class="nut chinh" data-dong>Đã hiểu</button></div>` });
async function guiTep(khung, nut, cac) {
  const nang = cac.filter(f => f.size > TEP_TOI_DA), gui = cac.filter(f => f.size <= TEP_TOI_DA), hong = []; let xong = 0, trung = 0;
  if (nang.length) baoTep(`Cảnh báo: ${nang.length > 1 ? `${nang.length} tệp` : 'tệp'} nặng quá ${TEP_TOI_DA / TEP_MB} MB`, nang.map(f => [f.name, nangTep(f.size)]), `Tệp này chưa được tải lên. Nén lại, giảm chất lượng bản quét hoặc tách thành nhiều tệp nhỏ rồi tải lại.${gui.length ? ' Các tệp còn lại vẫn đang được tải lên.' : ''}`);
  if (!gui.length) return;
  const chu = $('span', nut), cu = chu.textContent; nut.disabled = true;
  for (const [i, f] of gui.entries()) {
    chu.textContent = gui.length > 1 ? `Đang tải ${i + 1}/${gui.length}` : 'Đang tải lên';
    try { const r = await api.upload(khung.dataset.khoTep, f, khung.dataset.q, 180000); if (r.da_co) trung++; else xong++; } catch (e) { hong.push([f.name, e.message]); if (e.ma === 401) break; }
  }
  nut.disabled = false; chu.textContent = cu;
  if (xong || trung) App.toast([xong && `Đã tải lên ${xong} tệp`, trung && `${trung} tệp đã có sẵn, không thêm lại`].filter(Boolean).join('. '));
  if (hong.length) baoTep('Có tệp chưa tải lên được', hong, 'Sửa theo lời báo ở từng tệp rồi tải lại.');
  if (xong || trung) khung.dispatchEvent(new Event('doi-tep', { bubbles: true }));
}
document.addEventListener('click', async e => {
  const nut = e.target.closest?.('[data-chon-tep], [data-bo-tep]'), khung = nut?.closest('[data-kho-tep]'); if (!khung) return;
  e.preventDefault();
  if ('chonTep' in nut.dataset) { const i = document.createElement('input'); i.type = 'file'; i.multiple = true; i.accept = Object.keys(TEP_DUOI).map(d => '.' + d).join(); i.onchange = () => { if (i.files.length) guiTep(khung, nut, [...i.files]); }; return i.click(); }
  if (await App.hoi('Bỏ tệp này?', { nut: 'Bỏ tệp', nguy: true, giaiThich: `${nut.dataset.ten} không còn hiện ở đây nữa.` })) await App.lam(nut, async () => { await api.post(khung.dataset.khoTep + '/bo', { id: +nut.dataset.boTep }); App.toast('Đã bỏ tệp'); khung.dispatchEvent(new Event('doi-tep', { bubbles: true })); });
});
/* Ảnh lấy từ nơi bán khác chưa có bản nhỏ: máy nào hiện ảnh lần đầu thì làm luôn bản nhỏ gửi lên, lần sau mọi máy tải nhẹ. Làm lần lượt từng ảnh */
const _daNho = new Set(); let _dangNho = Promise.resolve();
document.addEventListener('load', e => {
  const m = e.target.tagName === 'IMG' && e.target.naturalWidth > 480 && e.target.src.match(/\/api\/anh\?ma=([0-9a-f]{24})&nho=1$/);
  if (!m || !App.me || _daNho.has(m[1])) return;
  _daNho.add(m[1]);
  _dangNho = _dangNho.then(async () => { try { await api.tep('/api/anh?nho=' + m[1], await thuNho(await (await fetch(e.target.src)).blob(), 400, true)); } catch { /* không sao, vẫn hiện ảnh lớn */ } });
}, true);
/* Mọi ảnh tải lên đi qua đây: cạnh dài tối đa 1920 (đủ xem HD), nhắm dưới 400 KB. Ảnh vốn đã nhẹ thì giữ nguyên */
async function nenAnh(f) {
  const web = /(jpeg|png|webp)$/.test(f.type); if (web && f.size < 3e5) return f;
  let n; for (const canh of [1920, 1600, 1280]) if ((n = await thuNho(f, canh)).size < 4e5) break;
  return web && f.size < n.size ? f : n;
}
/* Thu ảnh trong trình duyệt. vuong = cắt vuông giữa ảnh */
async function thuNho(file, canh, vuong = false) {
  let a; try { a = await createImageBitmap(file); } catch { throw new Error('Không mở được ảnh này. Dùng ảnh JPG, PNG hoặc WebP'); }
  const s = Math.min(a.width, a.height), tl = Math.min(1, canh / (vuong ? s : Math.max(a.width, a.height))), c = document.createElement('canvas');
  c.width = Math.max(1, Math.round((vuong ? s : a.width) * tl)); c.height = Math.max(1, Math.round((vuong ? s : a.height) * tl));
  const v = c.getContext('2d'); v.fillStyle = '#fff'; v.fillRect(0, 0, c.width, c.height);
  vuong ? v.drawImage(a, (a.width - s) / 2, (a.height - s) / 2, s, s, 0, 0, c.width, c.height) : v.drawImage(a, 0, 0, c.width, c.height);
  const ra = t => new Promise(r => c.toBlob(r, t, .82)), w = await ra('image/webp');
  return w?.type === 'image/webp' ? w : ra('image/jpeg'); // iPhone cũ không xuất được WebP
}

/* Số dòng mỗi trang: mặc định 10, nhớ theo tài khoản. Mọi bảng lấy moi = soDong() */
const CO_DONG = [10, 20, 50, 100];
const soDong = () => [App.me?.tuy_chon?.dong, +nho.lay('dong')].find(n => CO_DONG.includes(n)) || 10;
document.addEventListener('change', e => {
  if (!e.target.matches?.('.phan-trang [name=moi]')) return;
  const n = +e.target.value; if (!CO_DONG.includes(n)) return;
  nho.dat('dong', n); if (App.me) (App.me.tuy_chon ||= {}).dong = n;
  if (App.meta) api._goi('/api/tuy_chon', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify({ dong: n }) }).catch(() => { });
}, true);

/* Chọn ngày, một kiểu ở mọi màn, luôn nằm ngay dưới tiêu đề: một nút "Hôm nay 26/12", bấm mở lịch có sẵn các mốc hay dùng.
   Vẽ: ${thanhKy(k, tu, den, { them: html`ô lọc khác` })}. Gắn một lần: ganKy(el, ({ ky, tu, den }) => ...).
   het = có thêm mốc Mọi ngày (ky 'het', tu và den rỗng). ds = chỉ các mốc này. toiDa = số ngày dài nhất được chọn */
const tenKy = k => k === 'het' ? 'Mọi ngày' : ky.DS.find(x => x[0] === k)?.[1] || '';
const kyGon = (k, tu, den) => { const n = s => s.slice(0, 4) === homNay().slice(0, 4) ? fmt.ngayNgan(s) : fmt.ngay(s); return html`${icon('lich')}${k === 'chon' ? '' : html`<b>${tenKy(k) || 'Chọn ngày'}</b>`}${tu ? html`<span class="so">${tu === den ? n(tu) : `${n(tu)} – ${n(den)}`}</span>` : ''}${icon('xuong')}`; };
const thanhKy = (k, tu, den, { them = '', het = false, ds, toiDa = 366 } = {}) => html`<div class="thanh-ky" data-k="${k}" data-tu="${tu}" data-den="${den}" data-ds="${(ds || [...(het ? ['het'] : []), ...ky.DS.map(x => x[0]).filter(x => x !== 'chon' && x !== '5')]).join()}" data-toi-da="${toiDa}"><button type="button" class="nut ky-gon" data-ky-gon aria-haspopup="dialog" aria-label="Khoảng ngày">${kyGon(k, tu, den)}</button>${them}</div>`;
const moLich = (nut, doi) => {
  if (Date.now() - (nut._lich || 0) < 250) return; /* bấm lại đúng nút đang mở thì chỉ đóng */
  const h = nut.closest('.thanh-ky').dataset, nay = homNay(), dt = dienThoai(), TU = '2020-01-01', S = { k: h.k, tu: h.tu, den: h.den, cho: false, thang: (h.den || nay).slice(0, 7) };
  const congThang = (m, n) => _iso(new Date(+m.slice(0, 4), +m.slice(5) - 1 + n, 1)).slice(0, 7), chuan = () => S.tu <= S.den ? [S.tu, S.den] : [S.den, S.tu];
  const than = html`<div class="lk"><div class="lk-nhanh" role="group" aria-label="Mốc có sẵn">${h.ds.split(',').map(k => html`<button type="button" data-lk="${k}" aria-pressed="${String(k === h.k)}">${tenKy(k)}</button>`)}</div>
    <div class="lk-than"><div class="lk-lich"></div><div class="lk-o"><label>Từ ngày<input type="date" data-lk-o="tu" min="${TU}" max="${nay}"></label><label>Đến ngày<input type="date" data-lk-o="den" min="${TU}" max="${nay}"></label></div><p class="lk-ghi" role="status"></p>
    ${dt ? '' : html`<div class="lk-nut"><button type="button" class="nut" data-lk-huy>Hủy</button><button type="button" class="nut chinh" data-lk-xong>Cập nhật</button></div>`}</div></div>`;
  let d, dong;
  const loi = () => { const [a, b] = chuan(); return !a || !b ? 'Bấm một ngày, hoặc ngày đầu rồi ngày cuối' : soNgay(a, b) >= +h.toiDa ? `Màn này xem tối đa ${h.toiDa} ngày một lần` : ''; };
  const xong = () => { const l = loi(); if (l) throw new Error(l); const [tu, den] = chuan(); doi(S.k === 'chon' ? { ky: 'chon', tu, den } : { ky: S.k, tu, den }); };
  const thang = (m, i, n) => {
    const dau = m + '-01', so = +congNgay(congThang(m, 1) + '-01', -1).slice(8), le = (new Date(dau + 'T00:00').getDay() + 6) % 7, [a, b] = chuan();
    return html`<section><header>${i ? '' : html`<button type="button" class="nut-icon" data-lk-di="-1" aria-label="Tháng trước" ${m <= TU.slice(0, 7) ? 'disabled' : ''}>${icon('trai')}</button>`}<b>Tháng ${+m.slice(5)}, ${m.slice(0, 4)}</b>${i === n - 1 ? html`<button type="button" class="nut-icon" data-lk-di="1" aria-label="Tháng sau" ${m >= nay.slice(0, 7) ? 'disabled' : ''}>${icon('phai')}</button>` : ''}</header>
      <div class="lk-ngay">${['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'].map(t => html`<i>${t}</i>`)}${Array.from({ length: so }, (_, j) => { const x = `${m}-${String(j + 1).padStart(2, '0')}`; return html`<button type="button" class="${x === nay ? 'lk-nay' : ''} ${a && x > a && x < b ? 'lk-giua' : ''} ${a && a !== b && x === a ? 'lk-dau' : ''} ${a && a !== b && x === b ? 'lk-cuoi' : ''}" ${j ? '' : html`style="grid-column:${le + 1}"`} data-lk-ngay="${x}" aria-label="${thuNgay(x)}" aria-pressed="${String(!!a && (x === a || x === b))}" ${x > nay ? 'disabled' : ''}>${j + 1}</button>`; })}</div></section>`;
  };
  const ve1 = nho => {
    const ds = dt ? [S.thang] : [congThang(S.thang, -1), S.thang], [a, b] = chuan(), l = loi();
    ve($('.lk-lich', d), ds.map((m, i) => thang(m, i, ds.length)));
    for (const [x, v] of [['tu', a], ['den', b]]) { const o = $(`[data-lk-o=${x}]`, d); if (o !== document.activeElement) o.value = v || ''; }
    $$('[data-lk]', d).forEach(x => x.setAttribute('aria-pressed', String(x.dataset.lk === S.k)));
    const g = $('.lk-ghi', d); g.textContent = l || (S.cho ? 'Bấm thêm ngày cuối, hoặc Cập nhật để xem một ngày' : a === b ? thuNgay(a) : `${fmt.ngay(a)} – ${fmt.ngay(b)}, ${fmt.so(soNgay(a, b) + 1)} ngày`); g.classList.toggle('sai', !!l && !!a);
    if (nho) $(`[data-lk-ngay="${nho}"]`, d)?.focus({ preventScroll: true });
  };
  const gan = () => {
    /* Bấm mốc có sẵn là xem luôn, khỏi thêm một lần bấm */
    on(d, 'click', '[data-lk]', b => { const k = b.dataset.lk, [tu, den] = ky.khoang(k); dong(); doi({ ky: k, tu, den }); });
    on(d, 'click', '[data-lk-ngay]', b => { const x = b.dataset.lkNgay; if (S.cho) { S.den = x; S.cho = false; } else { S.tu = S.den = x; S.cho = true; } S.k = 'chon'; ve1(x); });
    on(d, 'click', '[data-lk-di]', b => { S.thang = congThang(S.thang, +b.dataset.lkDi); ve1(); });
    on(d, 'change', '[data-lk-o]', i => { if (!i.value || i.value > nay || i.value < TU) return; S[i.dataset.lkO] = i.value; if (!S.tu || !S.den) S.tu = S.den = i.value; S.k = 'chon'; S.cho = false; S.thang = i.value.slice(0, 7); ve1(); });
    d.addEventListener('keydown', e => { const x = e.target.dataset?.lkNgay, n = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[e.key]; if (!x || !n) return; e.preventDefault(); const t = congNgay(x, n); if (t > nay || t < TU) return; if (!$(`[data-lk-ngay="${t}"]`, d)) S.thang = n > 0 ? congThang(S.thang, 1) : dt ? t.slice(0, 7) : congThang(S.thang, -1); ve1(t); });
    ve1();
  };
  if (dt) { d = App.modal({ tieuDe: 'Chọn ngày xem', rong: 'nho lk-hop', nut: 'Cập nhật', than, luu: async () => xong() }); dong = d.dong; gan(); $('[data-lk][aria-pressed=true]', d)?.scrollIntoView({ inline: 'center', block: 'nearest' }); return; }
  d = document.createElement('div'); d.className = 'menu lk-noi'; d.popover = 'auto'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-label', 'Chọn ngày xem'); ve(d, than); (nut.closest('dialog[open]') || document.body).append(d);
  dong = () => d.hidePopover(); gan(); d.showPopover(); nut.setAttribute('aria-expanded', 'true');
  const r = nut.getBoundingClientRect(); d.style.left = Math.max(8, Math.min(innerWidth - d.offsetWidth - 8, r.left)) + 'px'; d.style.top = Math.max(8, Math.min(innerHeight - d.offsetHeight - 8, r.bottom + 6)) + 'px';
  on(d, 'click', '[data-lk-huy]', () => dong()); on(d, 'click', '[data-lk-xong]', () => { const l = loi(); if (l) return ve1(); dong(); xong(); });
  ($('[data-lk][aria-pressed=true]', d) || $('[data-lk]', d))?.focus({ preventScroll: true }); /* bảng nằm cuối trang: không đưa tiêu điểm vào thì bàn phím không tới được */
  d.addEventListener('toggle', e => { if (e.newState === 'closed') { nut._lich = Date.now(); nut.removeAttribute('aria-expanded'); d.remove(); } });
  d.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); dong(); nut.focus(); } });
};
const ganKy = (el, doi) => on(el, 'click', '.thanh-ky [data-ky-gon]', b => moLich(b, doi));
/* Màn tự cập nhật tại chỗ (không vẽ lại cả thanh): đánh dấu kỳ đang chọn, giữ nguyên các ô lọc kèm */
const datKy = (el, k, tu, den) => { const h = $('.thanh-ky', el); if (!h) return; Object.assign(h.dataset, { k, tu, den }); ve($('[data-ky-gon]', h), kyGon(k, tu, den)); };
/* Phân trang: đặt đầu .bang, hoặc trong thanh công cụ ở ô [data-cho-pt]. Tự gắn sự kiện: on(el,'click','[data-trang]',...) và on(el,'change','[name=moi]',...). Một trang và ít dòng thì chỉ hiện số dòng */
const phanTrang = ({ tong, trang, moi, coTrang = CO_DONG }) => {
  const n = Math.max(1, Math.ceil(tong / moi)), so = [...new Set([1, trang - 1, trang, trang + 1, n])].filter(i => i >= 1 && i <= n);
  if (tong <= Math.min(...coTrang) && n === 1) return '';
  return html`<div class="phan-trang"><span class="so">${fmt.so(tong ? (trang - 1) * moi + 1 : 0)}–${fmt.so(Math.min(trang * moi, tong))} trong ${fmt.so(tong)}</span>
    ${chon('moi', [...new Set([...coTrang, moi])].sort((a, b) => a - b).map(i => [i, i + ' dòng']), moi, { nhan: 'Số dòng mỗi trang' })}
    ${n > 1 ? html`<nav aria-label="Phân trang"><button type="button" data-trang="${trang - 1}" aria-label="Trang trước" ${trang <= 1 ? 'disabled' : ''}>${icon('trai')}</button>
      ${so.map((i, k) => html`${k && i - so[k - 1] > 1 ? html`<span class="so-trang">…</span>` : ''}<button type="button" class="so ${i === trang ? '' : 'so-trang'}" data-trang="${i}" ${i === trang ? html`aria-current="page"` : ''}>${i}${i === trang ? html`<i class="tren-tong">/${n}</i>` : ''}</button>`)}
      <button type="button" data-trang="${trang + 1}" aria-label="Trang sau" ${trang >= n ? 'disabled' : ''}>${icon('phai')}</button></nav>` : ''}</div>`;
};
/* So với kỳ trước: ▲ 12%. nguoc = tăng là xấu (hoàn hủy, quá hạn). diem = so tỷ lệ, ra điểm % */
const doiKy = (nay, truoc, { nguoc = false, diem = false } = {}) => {
  if (truoc == null || (!diem && (!truoc || !nay))) return ''; /* kỳ này chưa có số thì số 0 đã đủ nói, không tô đỏ 100% */
  const d = diem ? Math.round(nay - truoc) : Math.round((nay - truoc) / truoc * 100);
  if (!d) return html`<span class="doi">Không đổi</span>`;
  return html`<span class="doi ${(d > 0) !== nguoc ? 'tang' : 'giam'}" title="So với kỳ trước">${d > 0 ? '▲' : '▼'} ${fmt.so(Math.abs(d))}${diem ? ' điểm' : '%'}</span>`;
};
/* Ô số chính, đặt trong <div class="dai-so">. phu = chữ nhỏ ngắn; doi = doiKy(...); tia = BD.tia([...]); href = bấm vào đi đâu; giai = giải thích khi rê chuột */
/* Mỗi loại số một icon, một màu nền, giống nhau ở mọi màn: nhìn màu là biết đang đọc tiền, đơn, khách hay chỗ phải xử lý. Xét từ trên xuống */
const LOAI_SO = [[/quá hạn|cần cứu|sự cố|chưa khớp|chưa ai|trống lịch|cần xử lý|lãng phí|vắng/, 'canh', 'do'], [/hoàn|hủy|từ chối/, 'lui', 'do'], [/quảng cáo|roas|tiền chi|chi phí mỗi|tin nhắn/, 'loa', 'tim'], [/tỷ lệ|đúng hẹn|điểm/, 'diem', 'tim'],
  [/mua lại|chăm lại|khách cũ|quay lại|vòng đời|đúng kỳ/, 'hai_chieu', 'ngoc'], [/doanh|tiền|thu nhập|lương|hoa hồng|lĩnh|chi phí|trung bình mỗi/, 'tien', 'la'], [/đơn|chốt|giao/, 'xe', 'xanh'], [/liên hệ|gọi|phản hồi/, 'goi', 'ngoc'],
  [/nhập|bán ra|bán được|kho|tồn|cuối kỳ|đầu kỳ|món|sản phẩm/, 'hop', 'vang'], [/khách|người|nhân viên|data/, 'khach', 'xanh'], [/ngày|giờ|phép|lễ|lần lấy|chờ/, 'lich', 'vang']];
const loaiSo = ten => (LOAI_SO.find(([re]) => re.test(String(ten).toLowerCase())) || [0, 'bieudo', 'xanh']).slice(1);
const oSo = ({ ten, so, phu = '', doi = '', tia = '', icon: i, mau, href, chinh = false, giai = '' }) => {
  const [i0, m0] = loaiSo(ten); if ((mau ||= m0) === 'do' && /^0(đ| \p{L}+)?$/u.test(String(so))) mau = 'xam'; /* không có gì xấu thì không đỏ */
  const trong_ = html`<i class="o-icon ${mau}">${icon(i || i0)}</i><span class="ten">${ten}</span><b class="so">${so}</b>${doi || phu ? html`<span class="phu">${doi} ${phu}</span>` : ''}${tia}`;
  return href ? html`<a class="o-so ${chinh ? 'chinh' : ''}" href="${href}" title="${giai}">${trong_}</a>` : html`<div class="o-so ${chinh ? 'chinh' : ''}" title="${giai}">${trong_}</div>`;
};

/* ---------- Bản mới và số mới ----------
   Cứ 20 giây (mạng yếu: 60 giây) hỏi đúng một câu cho cả trang: dữ liệu có đổi không, bản mới, số trên thanh bên, khách cần làm (loi/crm/nhip_chung.py).
   Không đổi thì máy chủ chỉ trả 304. Mở nhiều thẻ thì một thẻ hỏi, các thẻ kia nghe chung. Thẻ bị ẩn thì thôi hỏi, trừ khi người dùng bật báo khách ra máy (60 giây một lần).
   Có số mới: phát sự kiện 'so-moi', màn nào đang mở tự lấy phần của mình. */
App.taiLai = async () => {
  if ($$('dialog[open]').some(d => d.dangBan?.()) && !await App.hoi('Tải lại trang?', { nut: 'Tải lại', huy: 'Ở lại', nguy: true, giaiThich: 'Nội dung đang nhập chưa được lưu.' })) return;
  for (const b of $$('[data-tai-lai]')) b.classList.add('dang-quay');
  NoiLai.taiTrang();
};
on(document, 'click', '[data-tai-lai]', () => App.taiLai());
{
  let luc = Date.now(), ban = '', v = '', dang = false, dangTuoi = false, the = '', giu = null, het = false; /* het: máy chủ nói tài khoản không còn vào được nơi này, thôi hỏi */
  const kenh = window.BroadcastChannel ? new BroadcastChannel('crm-nhip-' + document.documentElement.dataset.ma + (dangMau ? '~mau' : '')) : null;
  const ranh = () => App.me && !document.hidden && !App.choDangNhap && !$('dialog[open],.menu') && !document.activeElement?.matches('input,select,textarea') && !$('#trang .bang input:checked');
  const coBan = () => {
    document.documentElement.classList.add('co-ban-moi');
    if ($('.bao-ban')) return;
    const e = document.createElement('div'); e.className = 'bao-ban'; e.setAttribute('role', 'status');
    ve(e, html`<span>Phần mềm có bản mới</span><button type="button" class="nut chinh" data-tai-lai>${icon('lap')}Tải lại</button>`); document.body.append(e);
  };
  /* Trang đang mở mà bị rút khỏi dự án: nói một lần rồi im, trước đây cứ 20 giây lại hỏi một lần cả buổi */
  const hetQuyen = () => {
    het = true; $('.bao-ban')?.remove(); const e = document.createElement('div'); e.className = 'bao-ban'; e.setAttribute('role', 'status');
    ve(e, html`<span>Tài khoản của bạn không còn vào được phần này</span><a class="nut chinh" href="/">Về trang chính</a>`); document.body.append(e);
  };
  /* Danh sách đang mở: hỏi lại đúng câu vừa hỏi, có khác mới vẽ lại và giữ chỗ đang cuộn */
  const DS = { don: '/api/don', khach: '/api/khach', 'ke-hoach': '/api/dv/hm', 'cho-duyet': '/api/dv/hm', 'lich-noi-dung': '/api/dv/bai', 'chien-dich': '/api/dv/cd', 'rui-ro': '/api/dv/rr' };
  const tuoi = async () => {
    const p = DS[App.hien]; if (!p || dangTuoi || !ranh()) return;
    const u = [..._kho.keys()].filter(k => (k === p || k.startsWith(p + '?')) && !k.endsWith('moi_trang=8')).at(-1), h = location.hash; if (!u) return;
    dangTuoi = true;
    try { const cu = JSON.stringify(_kho.get(u)), moi = JSON.stringify(await api._layMoi(u)); if (moi !== cu && location.hash === h && ranh()) await App._ve(true); } catch { /* lượt sau hỏi lại */ } finally { dangTuoi = false; }
  };
  /* Máy chủ đã sang bản khác với trang đang mở. Chưa biết chắc thì coi là không */
  App.lechBan = async () => {
    if (!ban || het) return false;
    try { const r = await fetch(GOC + (App.meta ? '/api/nhip' : '/tt/api/nhip'), { signal: AbortSignal.timeout(5000) }), d = r.ok ? await r.json() : {}; return !!d.ban && d.ban !== ban; } catch { return false; }
  };
  const nhan = d => {
    if (d.chat) App.nhanChat?.(d.chat);
    if (document.hidden) return; /* chưa ghi dấu số mới: hiện lại thẻ thì màn mới tự lấy */
    const doi = v && d.v !== v;
    if (ban && d.ban !== ban) coBan(); else ban = d.ban;
    if (d.viec) App.nhanDem(d.viec);
    v = d.v || ''; if (doi) { dispatchEvent(new Event('so-moi')); tuoi(); }
  };
  /* ngay: 'dau' = vừa vào phần mềm, hỏi luôn; true = vừa quay lại thẻ */
  App.nhip = async ngay => {
    const an = document.hidden, cach = ngay === 'dau' ? 0 : an ? 60000 : ngay ? 3000 : mangYeu() ? 60000 : 20000;
    if (!App.me || het || dang || an && !App.baoRaMay?.() || App.choDangNhap || navigator.onLine === false || Date.now() - luc < cach) return;
    dang = true; luc = Date.now();
    try {
      const r = await fetch(GOC + (App.meta ? '/api/nhip' : '/tt/api/nhip'), { signal: AbortSignal.timeout(10000), headers: the ? { 'If-None-Match': the } : {} });
      if (r.status === 403) return hetQuyen();
      if (r.ok) { giu = await r.json(); the = r.headers.get('ETag') || ''; } else if (r.status !== 304) { if (NoiLai.ngat(r.status, await r.text())) NoiLai.bao(GOC); return; }
      kenh?.postMessage({ ai: App.me.id, an, d: giu }); nhan(giu);
    } catch { /* mất mạng: lượt sau hỏi lại */ } finally { dang = false; }
  };
  /* Thẻ khác vừa hỏi xong: dùng luôn câu trả lời đó. Thẻ đang xem không trông vào thẻ ẩn vì thẻ ẩn hỏi thưa */
  if (kenh) kenh.onmessage = ({ data: m }) => { if (!App.me || m.ai !== App.me.id || !m.d || m.an && !document.hidden) return; luc = Date.now(); nhan(m.d); };
  /* Dòng nguồn số, xem nguon_so.py */
  App.nguonSo = async (sau, tu, den) => {
    if (!sau || App.koNguon) return;
    const k = sau.dataset.nguon = tu + '|' + den, n = await api.get('/api/nguon_so', tu && den ? { tu, den } : {}).catch(() => 0);
    if (sau.dataset.nguon !== k) return;
    sau.parentNode?.querySelector('.nguon-so')?.remove();
    if (n.dong) sau.insertAdjacentHTML('afterend', html`<p class="nguon-so">${n.dong.map(t => html`<span>${t}</span>`)}</p>`); else App.koNguon = !!n;
  };
  setInterval(() => App.nhip(), 5000);
  document.addEventListener('visibilitychange', () => App.nhip(true)); addEventListener('online', () => App.nhip(true)); addEventListener('noi-lai', () => { luc = 0; App.nhip(true); });
  /* Máy rảnh, mạng tốt: tải sẵn các gói màn còn lại để bấm là mở ngay */
  App.taiTruoc = () => { if (mangYeu()) return; const ds = [..._goiSau].filter(u => !_daTai.has(u)); (window.requestIdleCallback || setTimeout)(() => { for (const u of ds) { const l = document.createElement('link'); l.rel = 'prefetch'; l.as = 'script'; l.href = u; document.head.append(l); } }, { timeout: 8000 }); };
}
/* Bấm lần hai vào ô đang chọn thì bỏ chọn. Chỉ ở nhóm được để trống: khung có data-bo-chon */
document.addEventListener('click', e => {
  const i = e.target; if (i.type !== 'radio' || !i.closest('[data-bo-chon]')) return;
  const cu = i._da; for (const r of i.closest('[data-bo-chon]').querySelectorAll('[type=radio]')) if (r.name === i.name) r._da = r === i && !cu;
  if (cu) { i.checked = false; i.dispatchEvent(new Event('change', { bubbles: true })); }
});
