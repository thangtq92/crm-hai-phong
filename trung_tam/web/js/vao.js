'use strict';
/* Phần nền của trang đăng nhập. Người chưa đăng nhập chỉ nhận đúng tệp này, dang-nhap.js và cảnh nền: mã của các màn làm việc không gửi ra ngoài.
   Tên hàm giống core.js, làm đúng phần cổng cần. Đăng nhập xong thì mở lại trang, máy chủ gửi khung đủ các màn */
class An { constructor(s) { this.s = s; } toString() { return this.s; } }
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const _v = v => v instanceof An ? v.s : Array.isArray(v) ? v.map(_v).join('') : (v === false || v == null) ? '' : esc(v);
const html = (s, ...v) => new An(s.reduce((a, x, i) => a + x + (i < v.length ? _v(v[i]) : ''), ''));
const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const ve = (el, t) => { el.innerHTML = _v(t); return el; };
const homNay = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
const thuNgay = s => `${['Chủ nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'][new Date(s + 'T00:00').getDay()]}, ${s.split('-').reverse().join('/')}`;
const _hinh = {
  loa: 'M4 10v4h4l7 4V6L8 10zM18.500 9a4 4 0 0 1 0 6', chat: 'M4 5h16v11H9l-5 4z', don: 'M6 7h12l1 13H5zM9 7a3 3 0 0 1 6 0', xe: 'M3 6h11v10H3zM14 10h4l3 3v3h-7M7 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4M17 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4',
  lap: 'M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4', lich: 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4', canh: 'M12 4l9 16H3zM12 10v4M12 17v.1',
};
const icon = t => new An(`<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${_hinh[t] || ''}"/></svg>`);
const loiMang = () => (navigator.onLine === false ? 'Mất mạng' : 'Chưa kết nối được') + '. Kiểm tra wifi hoặc 4G rồi thử lại';
const _daTai = new Map();
const taiJs = url => { if (!_daTai.has(url)) _daTai.set(url, new Promise((xong, hong) => { const s = document.createElement('script'); s.src = url; s.onload = xong; s.onerror = () => { _daTai.delete(url); s.remove(); hong(new Error(loiMang())); }; document.head.append(s); })); return _daTai.get(url); };
const api = {
  async _goi(duong, opt) {
    let r, d = {};
    try { r = await fetch(duong, { signal: AbortSignal.timeout(15000), ...opt }); const chu = await r.text(); try { d = JSON.parse(chu); } catch { if (r.ok) throw new Error(); } }
    catch (e) { throw new Error(e.name === 'TimeoutError' ? 'Mạng đang chậm, chưa gửi được. Kiểm tra wifi hoặc 4G rồi thử lại' : loiMang()); }
    if (!r.ok) throw Object.assign(new Error(d.loi || 'Chưa đăng nhập được. Thử lại sau ít phút'), { ma: r.status });
    return d;
  },
  get: duong => api._goi(duong),
  post: (duong, than = {}, them) => api._goi(duong, { ...them, method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify(than) }),
};
/* Link gửi cho nhau: /<dự án>/<màn>, /admin/<màn>, /toi/<màn>. Máy chủ trả tên và ảnh của màn cho Zalo, Facebook (man_hinh.py); đăng nhập xong thì vào màn thật */
const QT = location.pathname === '/admin', LINK_MAN = location.pathname.match(/^\/([a-z][a-z0-9-]{1,30})\/([a-z][a-z0-9-]{1,30})$/);
let CTY = 'Hải Phong';
const App = {
  form: f => Object.fromEntries($$('[name]', f).map(i => [i.name, i.value.trim()])),
  toast(chu) { const h = $('#toast'), t = document.createElement('div'); t.className = 'toast loi'; t.textContent = chu; h.replaceChildren(t); if (h.showPopover && !h.matches(':popover-open')) h.showPopover(); setTimeout(() => t.remove(), 6000); },
  /* Đã có phiên: mở lại đúng trang này. Link của một màn thì tới thẳng màn. vao=1 để địa chỉ khác đi, trình duyệt mới chịu hỏi lại máy chủ;
     bấm link từ Zalo tới thì lượt đầu trình duyệt không gửi phiên, lượt này mới gửi */
  vuaVao: () => Date.now() - parseInt(new URLSearchParams(location.search).get('vao') || 0, 36) < 8000, /* vừa mở lại mà vẫn về đây: dừng, đừng mở lại mãi */
  vao() {
    if (LINK_MAN) { const [, khu, man] = LINK_MAN; return location.replace(({ admin: '/admin#', toi: '/?o=1#' }[khu] || `/${khu}/#`) + man + location.search); }
    const q = new URLSearchParams(location.search); q.set('vao', Date.now().toString(36));
    location.replace(location.pathname + '?' + q + location.hash);
  },
};
addEventListener('pageshow', e => { if (e.persisted) location.reload(); });
/* Safari trên iPhone bỏ qua user-scalable=no nên chặn thêm ở đây */
for (const k of ['gesturestart', 'gesturechange']) document.addEventListener(k, e => e.preventDefault(), { passive: false });
