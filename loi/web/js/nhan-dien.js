'use strict';
/* Cài đặt > Bộ nhận diện: chọn bộ có sẵn, bộ riêng, xem thử, dùng cho dự án. Tạo và sửa bộ riêng ở nhan-dien-tao.js. Màu do máy chủ tính (crm/nd_mau.py), ở đây chỉ mặc thử vào trang */
(() => {
  const goc = document.documentElement;
  const bienChu = b => Object.entries(b).map(([k, v]) => `${k}:${v}`).join(';');
  /* Hình nhỏ của một bộ. logo: địa chỉ ảnh */
  const hinh = (bien, { logo = '', chan = false } = {}) => html`<div class="bnd-hinh" style="${bienChu(bien)}${chan ? ';--tieu:Cambria,"Noto Serif",serif' : ''}" aria-hidden="true"><div>${logo ? html`<img src="${logo}" alt="">` : html`<u class="dau"></u>`}<u class="chon"></u><u></u><u></u><u></u></div>
    <div><div class="hang"><b>Tổng quan</b><span class="n">Thêm</span></div><div class="kh">${[['--m1', 88], ['--m2', 58], ['--m3', 74], ['--m1', 46], ['--m2', 92]].map(([m, c]) => html`<i style="height:${c}%;background:var(${m})"></i>`)}</div></div></div>`;
  const anhLogo = b => b.logo ? `${GOC}/api/anh?ma=${b.logo}` : '';

  /* ---------- Xem thử: chỉ thẻ này thấy, tải lại trang là hết ---------- */
  let dangThu = null;
  const doiLogo = src => { for (const i of $$('[data-bieu]')) { i.dataset.goc ??= i.getAttribute('src') + '|' + i.className; const [s, l] = i.dataset.goc.split('|'); i.className = src === null ? l : src ? 'logo-nd' : ''; i.src = src === null ? s : src || '/img/bieu-tuong-trang.png'; } };
  const thoi = () => { $('#bnd-thu-css')?.remove(); $('.bnd-thu')?.remove(); const l = $('#bnd-css'); if (l) l.disabled = false; doiLogo(null); dangThu = null; };
  /* b: {ten, css, ma?, logoSrc}; suaTiep: mở lại hộp tạo bộ với phần đang nhập dở */
  const thu = (b, suaTiep) => {
    thoi(); dangThu = b;
    const s = document.createElement('style'); s.id = 'bnd-thu-css'; s.textContent = b.css; document.head.append(s);
    const l = $('#bnd-css'); if (l) l.disabled = true;
    doiLogo(b.logoSrc || '');
    const t = document.createElement('div'); t.className = 'bnd-thu'; t.setAttribute('role', 'status');
    ve(t, html`<span>Đang xem thử <b>${b.ten}</b>, chỉ mình bạn thấy</span>${suaTiep ? html`<button type="button" class="nut chinh" data-tiep>Quay lại sửa</button>` : html`<button type="button" class="nut chinh" data-dung>Dùng cho dự án</button>`}<button type="button" class="nut" data-thoi>Thôi xem thử</button>`);
    document.body.append(t);
    on(t, 'click', '[data-thoi]', thoi); on(t, 'click', '[data-tiep]', () => { thoi(); suaTiep(); }); on(t, 'click', '[data-dung]', n => dung(n, b));
  };
  const dung = async (n, b) => {
    if (!await App.hoi(`Dùng ${b.ten} cho dự án?`, { nut: 'Dùng cho dự án', giaiThich: 'Mọi người trong dự án thấy màu mới sau khi tải lại trang. Đổi lại lúc nào cũng được.' })) return;
    if (await App.lam(n, () => api.post('/api/nhan_dien/dung', { ma: b.ma }))) NoiLai.taiTrang();
  };

  App.ND = { hinh, thu, anhLogo };
  App.veNhanDien = async (el, q, nut) => {
    const d = await api.get('/api/nhan_dien'), tim = ma => [...d.co_san, ...d.rieng].find(b => b.ma === ma), rieng = b => d.rieng.includes(b), full = d.rieng.length >= d.toi_da;
    const the = b => html`<article class="bnd-bo ${b.ma === d.dang ? 'dang' : ''}" data-ma="${b.ma}">${hinh(b.bien, { logo: anhLogo(b), chan: b.phong === 'co-chan' })}
      <div class="bnd-chu"><h3>${b.ten}${b.ma === d.dang ? html`<span class="tt tot">Đang dùng</span>` : ''}</h3><p>${b.mo_ta}</p></div>
      <div class="bnd-nut">${b.ma === d.dang ? html`<button type="button" class="nut" disabled>Đang dùng</button>` : html`<button type="button" class="nut" data-thu>Xem thử</button><button type="button" class="nut" data-dung>Dùng</button>`}
      <button type="button" class="nut-icon" data-them aria-haspopup="menu" aria-label="Thao tác khác với ${b.ten}">${icon('ba_cham')}</button></div></article>`;
    ve(nut, html`${d.dang !== 'mac-dinh' ? html`<button type="button" class="nut" data-ve>Quay về mặc định</button>` : ''}<button type="button" class="nut chinh" data-tao ${full ? html`disabled title="Đã đủ ${d.toi_da} bộ riêng, xóa bớt để tạo thêm"` : ''}>${icon('them')}Tạo bộ riêng</button>`);
    ve(el, html`<section class="khoi"><div class="khoi-dau"><h2>Bộ riêng của dự án</h2><small>${d.rieng.length}/${d.toi_da} bộ</small></div>
        ${d.rieng.length ? html`<div class="bnd-luoi">${d.rieng.map(the)}</div>` : trong('Chưa có bộ riêng', 'Tải logo và bảng màu của khách, CRM tự tính ra cả bộ màu.')}</section>
      <section class="khoi"><h2>Bộ có sẵn</h2><div class="bnd-luoi">${d.co_san.map(the)}</div></section>`);
    const cua = n => tim(n.closest('[data-ma]').dataset.ma);
    on(el, 'click', '[data-thu]', n => { const b = cua(n); thu({ ...b, logoSrc: anhLogo(b) }); });
    on(el, 'click', '[data-dung]', n => dung(n, cua(n)));
    on(el, 'click', '[data-them]', n => {
      const b = cua(n);
      App.menu(n, [rieng(b) && { ten: 'Sửa', icon: 'sua', lam: () => App.ND.tao(d, b) }, !full && { ten: 'Tạo bộ riêng từ bộ này', icon: 'them', lam: () => App.ND.tao(d, { ...b, ma: '', ten: '' }) },
        rieng(b) && b.ma !== d.dang && { ten: 'Xóa', icon: 'xoa', do: true, lam: async () => { if (await App.hoi(`Xóa bộ ${b.ten}?`, { nut: 'Xóa', nguy: true }) && await App.lam(n, () => api.post('/api/nhan_dien/xoa', { ma: b.ma }))) { App.toast('Đã xóa'); App.lamMoi(); } } }].filter(Boolean));
    });
    nut.onclick = e => { const n = e.target.closest('button'); if (n?.matches('[data-tao]')) App.ND.tao(d, null); if (n?.matches('[data-ve]')) dung(n, tim('mac-dinh')); };
  };
})();
