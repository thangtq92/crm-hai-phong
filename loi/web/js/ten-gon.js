'use strict';
/* Tên gọn, số thứ tự Page, logo nguồn. Kiểu: css/ten-gon.css
   App.tenGon(tên)   "Đồ Lụa Mặc Nhà Cao Cấp - Tên Hiệu" thành "Đồ Lụa…"; tên ngắn thì giữ nguyên      App.tenGonDs([tên])   như trên cho cả danh sách, trả hàm tên => tên gọn, hai tên khác nhau không bao giờ ra cùng một chữ
   App.oTen(tên, gọn?)   html tên gọn: rê chuột, hoặc chạm trên điện thoại, thì hiện tên đầy đủ
   App.tenPage(tên, mã?, tên thật?), App.oPage(...)   "Page1 - Đồ Lụa". Số do máy chủ cấp (loi/crm/page_so.py), không theo thứ tự đang hiện nên lọc thế nào cũng không đổi
   App.logo(mã kênh hoặc tên nguồn)   html logo, '' khi không nhận ra      App.oNguon(tên, {ma, ds})   logo thay tên. Hai nguồn trong ds chung một logo, hay logo không phải của một nền tảng, thì kèm tên gọn */
(() => {
  const bo = t => String(t ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase().replace(/\s+/g, ' ').trim();
  const DAI = 12, SO_PAGE = /^page\s*0*(\d{1,4})(?!\d)\s*[-–—:|._(]*\s*/i;
  /* Phần chính của tên: bỏ "Page 3 -" ở đầu và tên thương hiệu của dự án */
  const chinh = ten => {
    const du = String(ten ?? '').replace(/\s+/g, ' ').trim(), hieu = bo(App.meta?.du_an?.ten), phan = du.replace(SO_PAGE, '').split(/\s+[-–—|·]\s+/).filter(Boolean);
    return phan.find(p => bo(p) !== hieu) || phan[0] || '';
  };
  const cat = (ten, n) => { const du = String(ten ?? '').trim(), c = chinh(du) || du, tu = c.split(' '); return du.length <= DAI ? du : tu.length > n && c.length > DAI ? tu.slice(0, n).join(' ') + '…' : c; };
  App.tenGon = ten => cat(ten, 2);
  App.tenGonDs = ds => {
    const du = [...new Set(ds.map(t => String(t ?? '')))], ra = new Map(du.map(t => [t, cat(t, 2)]));
    for (let n = 3; n < 13; n++) {
      const dem = new Map(); for (const g of ra.values()) dem.set(g, (dem.get(g) || 0) + 1);
      const trung = du.filter(t => dem.get(ra.get(t)) > 1); if (!trung.length) break;
      for (const t of trung) ra.set(t, n < 12 ? cat(t, n) : t); /* giống nhau tới cùng, chỉ khác phần đã bỏ: ghi đủ */
    }
    return t => ra.get(String(t ?? '')) ?? cat(t, 2);
  };
  const o = (gon, du) => gon === du ? html`<span class="ten-gon">${gon}</span>` : html`<span class="ten-gon" title="${du}" data-du>${gon}</span>`;
  App.oTen = (ten, gon = App.tenGon(ten)) => o(gon, String(ten ?? ''));

  /* ---------- Page ---------- */
  let nguon, tra;
  const bang = () => {
    const ds = App.meta?.page_so || []; if (nguon === ds) return tra;
    nguon = ds; tra = { ma: new Map(), ten: new Map(), so: new Map() };
    for (const [ma, ten, so] of ds) { if (ma) tra.ma.set(ma, so); if (!tra.ten.has(bo(ten))) tra.ten.set(bo(ten), so); if (!tra.so.has(so) && chinh(ten)) tra.so.set(so, ten); }
    return tra;
  };
  const soPage = (ten, ma) => { const b = bang(); return b.ma.get(String(ma ?? '')) ?? b.ten.get(bo(ten)) ?? (SO_PAGE.test(ten) ? +SO_PAGE.exec(ten)[1] : null); };
  /* Page chưa có số: màn có danh sách thì khai App.datPage([tên]) để rút gọn mà vẫn khác nhau; tên không có trong đó thì ghi đủ */
  let gonPage = new Map(); App.datPage = ds => { const g = App.tenGonDs(ds); gonPage = new Map(ds.map(t => [t, g(t)])); };
  const ghepPage = (ten, ma, that) => {
    ten = String(ten ?? ''); const so = soPage(ten, ma); if (so == null) { const t = that || ten; return [gonPage.get(t) ?? t, t]; }
    const du = that || (chinh(ten) ? ten : bang().so.get(so) || ''), c = chinh(du), tu = c.split(' ');
    return [c ? `Page${so} - ${c.length > DAI ? tu.slice(0, 2).join(' ') : c}` : `Page${so}`, du ? `Page${so} - ${du.replace(SO_PAGE, '')}` : `Page${so}`];
  };
  App.tenPage = (ten, ma = '', that = '') => ghepPage(ten, ma, that)[0];
  App.tenPageDu = (ten, ma = '', that = '') => ghepPage(ten, ma, that)[1];
  App.oPage = (ten, ma = '', that = '') => o(...ghepPage(ten, ma, that));

  /* ---------- Logo ---------- */
  const net = d => `<path d="${d}" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>`, nen = (mau, trong_) => `<rect width="24" height="24" rx="6" fill="${mau}"/>${trong_}`;
  const NOT = 'M13.2 5h2.300c.2 1.900 1.300 3 3 3.200v2.300c-1.100 0-2.100-.3-3-.9v4.600c0 3.900-4.100 5.700-6.800 3.800-2.900-2-2.300-6.700 1.500-7.500.4-.1.800-.1 1.200 0v2.500c-1.500-.4-2.700.6-2.600 1.900.2 2 4.400 2.200 4.400-1.200z';
  const LOGO = { /* mã: [tên đọc lên, hình, true = logo của một nền tảng, nhìn là biết] */
    facebook: ['Facebook', nen('#1877f2', '<path fill="#fff" d="M13.300 20v-7h2.400l.4-2.800h-2.800V8.500c0-.8.300-1.400 1.400-1.400H16V4.600c-.3 0-1-.1-1.900-.1-2 0-3.500 1.200-3.500 3.500v2.200H8.200V13h2.400v7z"/>'), true],
    zalo: ['Zalo', nen('#0068ff', '<text x="12" y="15.400" text-anchor="middle" font-family="Arial,sans-serif" font-size="9.400" font-weight="700" fill="#fff">Zalo</text>'), true],
    tiktok: ['TikTok', nen('#101014', `<path fill="#25f4ee" d="${NOT}" transform="translate(-.7 -.6)"/><path fill="#fe2c55" d="${NOT}" transform="translate(.7 .6)"/><path fill="#fff" d="${NOT}"/>`), true],
    tiktok_shop: ['TikTok Shop', nen('#101014', '<path fill="none" stroke="#25f4ee" stroke-width="1.700" d="M8.800 9V8a3.200 3.200 0 0 1 6.400 0v1"/><path fill="#fff" d="M5.500 9h13l-1 10.500h-11z"/><path fill="#fe2c55" d="M10.200 11.500l4.600 2.600-4.600 2.600z"/>'), true],
    shopee: ['Shopee', nen('#ee4d2d', '<path fill="none" stroke="#fff" stroke-width="1.600" d="M9 8.500C9 6 10.300 4.500 12 4.500S15 6 15 8.500"/><path fill="#fff" d="M5 8.500h14l-.9 11H5.900z"/><text x="12" y="17.700" text-anchor="middle" font-family="Arial,sans-serif" font-size="9" font-weight="700" fill="#ee4d2d">S</text>'), true],
    google: ['Google', '<rect x=".5" y=".5" width="23" height="23" rx="5.500" fill="#fff" stroke="#d5dce7"/><g fill="none" stroke-width="3"><path stroke="#ea4335" d="M16.700 7.800A6 6 0 0 0 6.800 9"/><path stroke="#fbbc05" d="M6.800 9a6 6 0 0 0 0 6"/><path stroke="#34a853" d="M6.800 15a6 6 0 0 0 9 1.700"/><path stroke="#4285f4" d="M15.800 16.700A6 6 0 0 0 18 12h-6"/></g>', true],
    youtube: ['YouTube', nen('#f00', '<path fill="#fff" d="M9.500 7.500v9l7.500-4.500z"/>'), true],
    instagram: ['Instagram', nen('#d62976', '<rect x="5.500" y="5.500" width="13" height="13" rx="4" fill="none" stroke="#fff" stroke-width="1.800"/><circle cx="12" cy="12" r="3" fill="none" stroke="#fff" stroke-width="1.800"/><circle cx="15.800" cy="8.200" r="1" fill="#fff"/>'), true],
    lazada: ['Lazada', nen('#0f146d', '<path fill="#f57224" d="M12 19.500L4.500 15V7.500L8 5.700l4 2.300 4-2.300 3.500 1.800V15z"/><path fill="#ff0090" d="M12 19.500V11l7.500-3.500V15z"/>'), true],
    web: ['Website', nen('#1f7a69', net('M12 19a7 7 0 1 0 0-14 7 7 0 0 0 0 14M5 12h14M12 5c2.500 2.500 2.500 11.500 0 14M12 5c-2.500 2.500-2.500 11.500 0 14'))],
    goi: ['Gọi điện', nen('#b06a12', net('M7 5.500h2.500l1.300 3.300-1.600 1.100a8 8 0 0 0 4.900 4.900l1.100-1.600 3.300 1.300V17a1.500 1.500 0 0 1-1.500 1.500A11.500 11.500 0 0 1 5.500 7 1.500 1.500 0 0 1 7 5.500'))],
    quang_cao: ['Quảng cáo khác', nen('#7d68c4', net('M5.500 10v4h2.500l6.500 3.500v-11L8 10zM17 9.500a3.500 3.500 0 0 1 0 5'))],
    tu_nhien: ['Tự nhiên', nen('#3c8a4e', net('M6 18c0-8 4-12 12.500-12C18.500 14 15 17.500 8 16.500M6 18.500c1.500-4 4-6.500 7.500-8'))],
    gioi_thieu: ['Giới thiệu', nen('#b0447c', net('M9 11.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5M4.800 18a4.300 4.300 0 0 1 8.400 0M16.500 8.500v5M14 11h5'))],
    cua_hang: ['Cửa hàng', nen('#44638f', net('M5.500 10.500V18.500h13v-8M4.500 10l1.500-4.500h12L19.500 10zM10 18.500v-4.500h4v4.500'))],
    khac: ['Khác', nen('#6d7a90', '<g fill="#fff"><circle cx="7" cy="12" r="1.700"/><circle cx="12" cy="12" r="1.700"/><circle cx="17" cy="12" r="1.700"/></g>')],
    chua_ro: ['Chưa rõ', nen('#97a3b6', net('M9.300 9.300a2.700 2.700 0 1 1 4.200 2.200c-1 .7-1.500 1.200-1.500 2.300M12 17v.1'))],
  };
  const MA = { ads_fb: 'facebook', ads_khac: 'quang_cao', goi_dien: 'goi' };
  const DOAN = [[/zalo/, 'zalo'], [/tik ?tok ?shop/, 'tiktok_shop'], [/tik ?tok/, 'tiktok'], [/shopee/, 'shopee'], [/lazada/, 'lazada'], [/youtube/, 'youtube'], [/instagram|\binsta\b|\big\b/, 'instagram'], [/google|\bgg\b/, 'google'], [/facebook|\bfb\b|fanpage|messenger|^page\b/, 'facebook'],
    [/website|\bweb\b|landing|webcake/, 'web'], [/hotline|dien thoai|goi dien|goi toi/, 'goi'], [/gioi thieu|nguoi quen|ban be/, 'gioi_thieu'], [/cua hang|truc tiep|tai quay|showroom/, 'cua_hang'], [/tu nhien|vang lai/, 'tu_nhien'], [/quang cao|\bads\b/, 'quang_cao'], [/chua (ro|co|ghi)|khong ro|^$/, 'chua_ro'], [/^khac$|nguon khac/, 'khac']];
  const nhan = v => { v = String(v ?? ''); const m = MA[v] || v; if (LOGO[m]) return m; const t = bo(v); return DOAN.find(([re]) => re.test(t))?.[1] || (bang().ten.has(t) ? 'facebook' : ''); };
  const ve1 = (m, ten) => new An(`<span class="logo-ng" role="img" aria-label="${esc(ten)}" title="${esc(ten)}" data-du><svg viewBox="0 0 24 24" aria-hidden="true">${LOGO[m][1]}</svg></span>`);
  App.logo = (v, ten = '') => { const m = nhan(v); return m ? ve1(m, ten || LOGO[m][0]) : ''; };
  /* Đứng cạnh logo Facebook thì "Facebook tự tìm" chỉ cần ghi "Tự tìm" */
  const boHieu = (gon, m) => { const h = LOGO[m][0]; if (!LOGO[m][2] || !bo(gon).startsWith(bo(h) + ' ')) return gon; const c = gon.trim().slice(h.length).trim(); return c.length > 1 ? c[0].toUpperCase() + c.slice(1) : gon; };
  App.oNguon = (ten, { ma = '', ds = [] } = {}) => {
    const m = ma && nhan(ma) || nhan(ten); if (!m) return App.oTen(ten);
    const trung = ds.filter(x => nhan(x) === m).length > 1, page = m === 'facebook' && soPage(ten, '') != null;
    return html`<span class="o-ng">${ve1(m, ten)}${page ? App.oPage(ten) : LOGO[m][2] && !trung ? '' : App.oTen(ten, App.tenGonDs((ds.length ? ds : [ten]).map(x => boHieu(x, m)))(boHieu(ten, m)))}</span>`;
  };

  /* ---------- Điện thoại: chạm vào tên để xem đủ. Tên nằm trong nút, đường dẫn, dòng bấm được thì giữ tay, để chạm vẫn mở như cũ ---------- */
  const TEN = '[data-du], .cat[title], .o-so[title]', BAM = 'a, button, label, summary, select, [data-id], [data-xem], [tabindex="0"]';
  let day, tat, hen, vuaGiu = false;
  const an = () => { clearTimeout(tat); if (day?.isConnected) day.remove(); };
  const hien = e => {
    const chu = e.title; if (!chu || e.matches('.cat:not([data-du])') && e.scrollWidth <= e.clientWidth && chu === e.textContent.trim()) return false;
    an(); day = document.createElement('div'); day.className = 'ten-day'; day.setAttribute('role', 'status'); day.textContent = chu;
    if (day.showPopover) day.popover = 'manual'; document.body.append(day); day.showPopover?.();
    const r = e.getBoundingClientRect(), h = day.offsetHeight, tren = r.top - h - 8;
    day.style.left = Math.max(8, Math.min(innerWidth - day.offsetWidth - 8, r.left)) + 'px'; day.style.top = (tren > 8 ? tren : r.bottom + 8) + 'px';
    tat = setTimeout(an, 5000); return true;
  };
  const cua = e => e.target.closest?.(TEN);
  let diem;
  document.addEventListener('pointerdown', e => {
    vuaGiu = false; an(); clearTimeout(hen); const t = e.pointerType !== 'mouse' && cua(e); if (!t) return;
    diem = [e.clientX, e.clientY]; hen = setTimeout(() => { vuaGiu = hien(t); }, 480);
  }, { passive: true });
  document.addEventListener('pointermove', e => { if (diem && Math.hypot(e.clientX - diem[0], e.clientY - diem[1]) > 10) clearTimeout(hen); }, { passive: true });
  for (const k of ['pointerup', 'pointercancel']) document.addEventListener(k, () => clearTimeout(hen), { passive: true });
  document.addEventListener('contextmenu', e => { if (vuaGiu) e.preventDefault(); });
  document.addEventListener('click', e => {
    if (vuaGiu) { vuaGiu = false; e.preventDefault(); e.stopPropagation(); return; } /* vừa giữ tay xem tên: không mở */
    const t = camUng() && cua(e); if (t && !e.target.closest(BAM)) hien(t);
  }, true);
  addEventListener('scroll', an, { capture: true, passive: true });
})();
