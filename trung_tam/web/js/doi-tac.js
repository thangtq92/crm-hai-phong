'use strict';
/* Cổng đối tác, phần nền: gọi máy chủ, đăng nhập, nhận lời mời, khung trang. Các màn ở doi-tac-man.js.
   Địa chỉ nằm sau dấu #: #moi=<mã mời>, #m=<màn>&da=<dự án>, và &nhu=<mã người> khi người quản lý dự án xem như khách (chỉ đọc, dùng phiên nhân viên).
   #gt=1 là trang của đối tác giới thiệu, màn ở doi-tac-gt.js. */
class An { constructor(s) { this.s = s; } toString() { return this.s; } }
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const _v = v => v instanceof An ? v.s : Array.isArray(v) ? v.map(_v).join('') : (v === false || v == null) ? '' : esc(v);
const html = (s, ...v) => new An(s.reduce((a, x, i) => a + x + (i < v.length ? _v(v[i]) : ''), ''));
const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const ve = (el, t) => { el.innerHTML = _v(t); return el; };
const on = (el, ev, sel, fn) => el.addEventListener(ev, e => { const t = e.target.closest?.(sel); if (t && el.contains(t)) fn(t, e); });
const HINH = {
  duyet: '<path d="M5 12.5l4.5 4.5L19 7.5"/>', sua: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13 7l4 4"/>', viec: '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M8 3v4M16 3v4M8 12h8M8 16h5"/>', nha: '<path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/>',
  yc: '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/>', hd: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>', so: '<path d="M4 20V10M10 20V4M16 20v-7M21 20H3"/>', ho: '<path d="M4 6a2 2 0 012-2h4l2 3h6a2 2 0 012 2v9a2 2 0 01-2 2H6a2 2 0 01-2-2z"/>',
  link: '<path d="M10 14a4 4 0 006 0l3-3a4 4 0 00-6-6l-1 1M14 10a4 4 0 00-6 0l-3 3a4 4 0 006 6l1-1"/>', dong: '<path d="M6 6l12 12M18 6L6 18"/>', toi: '<path d="M9 5l7 7-7 7"/>', lui: '<path d="M15 5l-7 7 7 7"/>', nguoi: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-5 4-7 8-7s7 2 8 7"/>',
  gui: '<path d="M4 12l16-8-6 16-3-7z"/>', them: '<path d="M12 5v14M5 12h14"/>', mat: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>', tim: '<circle cx="11" cy="11" r="6"/><path d="M16 16l4 4"/>', tep: '<path d="M5 12h14"/>',
};
const icon = t => new An(`<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${HINH[t] || ''}</svg>`);
const ngay = s => s ? s.slice(0, 10).split('-').reverse().join('/') : '';
const ngayGon = s => s ? ngay(s).slice(0, 5) : '';
const luc = s => s ? `${s.slice(11, 16)} ${ngay(s)}` : '';
const so = n => Number(n || 0).toLocaleString('vi-VN');

const Cong = {
  q: () => new URLSearchParams(location.hash.slice(1)),
  /* Đổi màn: giữ dự án đang xem và chế độ xem như khách */
  dia(m, them = {}) { const q = new URLSearchParams({ m }); for (const k of ['da', 'nhu']) if (Cong.q().get(k)) q.set(k, Cong.q().get(k)); for (const [k, v] of Object.entries(them)) v ? q.set(k, v) : q.delete(k); return '#' + q; },
  nhu: () => Cong.q().get('nhu') || '',
  maMoi: () => Date.now().toString(36) + Math.random().toString(36).slice(2, 10),
  async hoi(duong, than) {
    let r, d;
    try { r = await fetch(duong, than ? { method: 'POST', headers: { 'X-CRM': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(than), signal: AbortSignal.timeout(25000) } : { signal: AbortSignal.timeout(25000) }); d = await r.json(); }
    catch { throw Object.assign(new Error(navigator.onLine === false ? 'Máy đang mất mạng. Có mạng lại thì thử tiếp' : 'Chưa kết nối được. Thử lại sau ít giây'), { ma: 0 }); }
    if (r.ok) return d;
    if (r.status === 401 && Cong.toi && !Cong.nhu()) { Cong.toi = null; Cong.dangNhap('Bạn đã được đăng xuất. Đăng nhập lại để tiếp tục'); }
    throw Object.assign(new Error(d.loi || 'Có lỗi, thử lại sau'), { ma: r.status });
  },
  xem(viec, b = {}) {
    const q = new URLSearchParams({ da: Cong.da, viec, b: JSON.stringify(b) });
    if (Cong.nhu()) { q.set('dt', Cong.nhu()); return Cong.hoi('/tt/api/doi-tac/xem?' + q); }
    return Cong.hoi('/dt/api/xem?' + q);
  },
  bam: (viec, b) => Cong.hoi('/dt/api/bam', { da: Cong.da, viec, b }),
  /* Lớp nổi riêng để không bị hộp đang mở che mất */
  bao(chu, loi) { const h = $('#bao'), tat = () => { h.className = ''; if (h.matches?.(':popover-open')) h.hidePopover(); }; clearTimeout(Cong._h); if (h.showPopover) { tat(); h.showPopover(); } h.textContent = chu; h.className = loi ? 'hien loi' : 'hien'; Cong._h = setTimeout(tat, loi ? 6000 : 3000); },
  /* Khóa nút khi đang gửi. Lỗi hiện ngay trong hộp nếu có chỗ [data-loi], không thì ở cuối màn hình. Trả true nếu xong */
  async lam(nut, viec) {
    if (nut.disabled) return false;
    const cho = nut.closest('form,dialog')?.querySelector('[data-loi]'); if (cho) cho.textContent = '';
    nut.disabled = true; nut.classList.add('dang');
    try { await viec(); return true; }
    catch (e) { if (cho?.isConnected) { cho.textContent = e.message; cho.scrollIntoView({ block: 'nearest' }); } else Cong.bao(e.message, true); return false; }
    finally { nut.disabled = false; nut.classList.remove('dang'); }
  },

  /* ---------- Ngoài cửa ---------- */
  cua(than) {
    for (const d of $$('dialog[open]')) d.close();
    document.body.className = 'ngoai';
    ve($('#app'), html`<main class="cua"><section class="cua-ten"><img src="${document.body.dataset.logo}" alt="Hải Phong Global" width="200" height="53"><h1>Cổng đối tác</h1><p>Nơi hai bên cùng theo dõi công việc: duyệt nội dung, gửi yêu cầu, xem tiến độ.</p></section><section class="cua-hop">${than}</section></main>`);
    return $('.cua-hop');
  },
  oMk: (ten, nhan, ac, goi = '') => html`<label class="o"><span>${nhan}</span><span class="o-mk"><input type="password" name="${ten}" autocomplete="${ac}" maxlength="200" required><button type="button" data-hien aria-label="Hiện mật khẩu">${icon('mat')}</button></span>${goi && html`<small>${goi}</small>`}</label>`,
  dangNhap(nhan = '') {
    const h = Cong.cua(html`<form novalidate><h2>Đăng nhập</h2>${nhan && html`<p class="nhan">${nhan}</p>`}<label class="o"><span>Email hoặc số điện thoại</span><input name="ten" autocomplete="username" autocapitalize="none" spellcheck="false" maxlength="100" required></label>
      ${Cong.oMk('mk', 'Mật khẩu', 'current-password')}<p class="loi" data-loi role="alert"></p><button class="nut chinh to">Đăng nhập</button><p class="mo">Quên mật khẩu, hoặc chưa có tài khoản: nhờ người phụ trách dự án phía Hải Phong gửi link cho bạn.</p></form>`);
    $('form', h).addEventListener('submit', e => { e.preventDefault(); const f = e.target; Cong.lam($('.chinh', f), async () => { await Cong.hoi('/dt/api/vao', { ten_dang_nhap: f.ten.value, mat_khau: f.mk.value }); await Cong.mo(); }); });
  },
  async nhanMoi(ma) {
    let m;
    try { m = await Cong.hoi('/dt/api/moi/xem', { ma }); }
    catch (e) {
      /* Cổng tắt thì mọi đường đều 404, kể cả /toi: lỗi không nằm ở link */
      const tat = e.ma === 404 && await Cong.hoi('/dt/api/toi').then(() => null, l => l.ma === 404 && l);
      if (tat) return Cong.hong(tat);
      return void Cong.cua(html`<div class="trong"><h2>${e.ma === 404 ? 'Link này không dùng được' : 'Chưa mở được lời mời'}</h2><p>${e.message}.</p><a class="nut" href="#" data-ve>${e.ma === 404 ? 'Tới trang đăng nhập' : 'Thử lại'}</a></div>`).addEventListener('click', x => { if (x.target.closest('[data-ve]') && e.ma !== 404) { x.preventDefault(); Cong.nhanMoi(ma); } });
    }
    const lai = m.dat_lai, h = Cong.cua(html`<form novalidate><h2>${lai ? 'Đặt lại mật khẩu' : `Chào ${m.ten}`}</h2><p>${lai ? html`Tài khoản <b>${lai}</b>` : m.gt ? 'Bạn được mời làm đối tác giới thiệu. Đặt tên đăng nhập và mật khẩu để xem doanh số, hoa hồng của mình.' : html`Bạn được mời vào dự án <b>${m.du_an}</b>. Đặt tên đăng nhập và mật khẩu để bắt đầu.`}</p>
      ${lai ? '' : html`<label class="o"><span>Email hoặc số điện thoại</span><input name="ten" autocomplete="username" autocapitalize="none" spellcheck="false" maxlength="100" required><small>Dùng để đăng nhập các lần sau.</small></label>`}
      ${Cong.oMk('mk', lai ? 'Mật khẩu mới' : 'Mật khẩu', 'new-password', `Ít nhất ${m.it} ký tự, đừng dùng lại mật khẩu ở nơi khác.`)}<p class="loi" data-loi role="alert"></p><button class="nut chinh to">${lai ? 'Lưu và vào cổng' : 'Vào cổng đối tác'}</button>
      ${lai ? '' : html`<p class="mo">${m.gt ? 'Đã có tài khoản ở cổng? Nhập đúng tên và mật khẩu đang dùng, phần giới thiệu sẽ được thêm vào.' : 'Đã có tài khoản ở cổng vì đang theo dự án khác? Nhập đúng tên và mật khẩu đang dùng, dự án này sẽ được thêm vào.'}</p>`}</form>`);
    $('form', h).addEventListener('submit', e => { e.preventDefault(); const f = e.target; Cong.lam($('.chinh', f), async () => {
      await Cong.hoi('/dt/api/moi/nhan', { ma, ten_dang_nhap: f.ten?.value, mat_khau: f.mk.value });
      history.replaceState(null, '', location.pathname); await Cong.mo(); }); });
  },

  /* ---------- Trong cổng ---------- */
  /* Mã của các màn chỉ tải sau khi đăng nhập: khách lấy bằng phiên của cổng, nhân viên xem như khách lấy bằng phiên nhân viên */
  napMan: () => Cong.chay ? null : Cong._nap ??= new Promise((ok, hong) => {
    const s = document.createElement('script'), T = document.body.dataset, nha = Cong.nhu() ? 'Nha' : ''; s.src = T[(Cong.gt ? 'gt' : 'man') + nha]; s.onload = ok;
    if (Cong.gt) document.head.append(Object.assign(document.createElement('link'), { rel: 'stylesheet', href: T['gtCss' + nha] }));
    s.onerror = () => { Cong._nap = null; s.remove(); hong(new Error('Chưa tải được trang. Kiểm tra mạng rồi thử lại')); }; document.head.append(s);
  }),
  hong: e => { Cong.cua(html`<div class="trong"><h2>${e.ma === 404 ? 'Cổng đối tác đang tắt' : 'Chưa mở được cổng'}</h2><p>${e.ma === 404 ? 'Nhờ người phụ trách phía Hải Phong mở cổng, rồi bấm Thử lại' : e.message}.</p><button class="nut" data-lai>Thử lại</button></div>`); },
  async mo() {
    const ma = Cong.q().get('moi');
    if (ma) return Cong.nhanMoi(ma);
    const gt = Cong.q().get('gt') === '1', truoc = Cong.gt;
    if (Cong.nhu()) { Cong.gt = gt; Cong.toi = { ten: '' }; Cong.duAn = [{ ma: Cong.q().get('da'), ten: '' }]; }
    else {
      let r; try { r = await Cong.hoi('/dt/api/toi'); } catch (e) { return Cong.hong(e); }
      if (!r.user) return Cong.dangNhap();
      Cong.gt = !!r.gt && (gt || !r.du_an.length); Cong.haiPhan = !!r.gt && r.du_an.length > 0;
      if (!r.du_an.length && !r.gt) { Cong.cua(html`<div class="trong"><h2>Chưa có dự án nào đang mở</h2><p>Quyền vào dự án của bạn đã đóng, hoặc dự án đang tạm tắt. Liên hệ người phụ trách phía Hải Phong.</p><button class="nut" data-ra>Đăng xuất</button></div>`); return; }
      Cong.toi = r.user; Cong.duAn = r.du_an;
    }
    if (Cong.chay && truoc !== Cong.gt) return location.reload(); /* mã của phần kia đang chạy, mở lại cho sạch */
    try { await Cong.napMan(); } catch (e) { return Cong.hong(e); }
    Cong.chay();
  },
  async ra() { try { await Cong.hoi('/dt/api/ra', {}); } catch { /* phiên đã hết thì cũng là đã ra */ } Cong.toi = null; history.replaceState(null, '', location.pathname); Cong.dangNhap(); },
  hop(tieu, than, chan = '') {
    const d = document.createElement('dialog');
    ve(d, html`<header><h2>${tieu}</h2><button type="button" class="nut-icon" data-dong aria-label="Đóng">${icon('dong')}</button></header><div class="than">${than}</div>${chan && html`<footer>${chan}</footer>`}`);
    document.body.append(d); d.addEventListener('close', () => d.remove());
    d.addEventListener('click', e => { if (e.target === d || e.target.closest('[data-dong]')) d.close(); });
    d.showModal(); return d;
  },
  doiMk() {
    const d = Cong.hop('Đổi mật khẩu', html`<form novalidate id="f-mk">${Cong.oMk('cu', 'Mật khẩu đang dùng', 'current-password')}${Cong.oMk('moi', 'Mật khẩu mới', 'new-password', 'Đổi xong thì các máy khác phải đăng nhập lại.')}<p class="loi" data-loi role="alert"></p></form>`, html`<button type="button" class="nut" data-dong>Để sau</button><button class="nut chinh" form="f-mk">Đổi mật khẩu</button>`);
    $('form', d).addEventListener('submit', e => { e.preventDefault(); const f = e.target; Cong.lam($('footer .chinh', d), async () => { await Cong.hoi('/dt/api/doi-mk', { cu: f.cu.value, moi: f.moi.value }); d.close(); Cong.bao('Đã đổi mật khẩu'); }); });
  },
};
on(document, 'click', '[data-hien]', b => { const i = b.previousElementSibling, h = i.type === 'password'; i.type = h ? 'text' : 'password'; b.setAttribute('aria-label', h ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'); b.classList.toggle('mo-mk', h); });
on(document, 'click', '[data-lai]', () => Cong.mo());
on(document, 'click', '[data-ra]', () => Cong.ra());
on(document, 'click', '[data-doi-mk]', () => Cong.doiMk());
on(document, 'click', '[data-phan]', b => { location.hash = b.dataset.phan; location.reload(); });
addEventListener('hashchange', () => { if (!Cong.chay) Cong.mo(); }); // mở link mời khác ngay ở trang đăng nhập
Cong.mo();
/* Safari trên iPhone bỏ qua user-scalable=no nên chặn thêm ở đây */
for (const k of ['gesturestart', 'gesturechange']) document.addEventListener(k, e => e.preventDefault(), { passive: false });
