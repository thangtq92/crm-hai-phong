'use strict';
/* Màn Bản đồ giao hàng: bảng số bên trái, trục ngày, máy quay, Bảng số, Nguồn số. Phần vẽ ở ban-do-canh.js, số ở crm/ban_do.py.
   Sân khấu 3D (SAN) chỉ dựng một lần, đổi ngày hay mở lại màn thì gắn lại; rời màn thì ngừng vẽ, quá một phút thì trả lại bộ nhớ hình. */
(() => {
  const DIA = BAN_DO_DIA, N = DIA.tinh.length, G = DIA.tinh.map(([ten, ...cu], i) => ({ ten, cu, i })), THUOC = {}; G.forEach(g => g.cu.forEach(k => THUOC[k] = g.i));
  const kh = s => s.replace(/[ĐđÐ]/g, 'd').normalize('NFD').replace(/[^a-z0-9]/gi, '').toLowerCase();
  const yen = matchMedia('(prefers-reduced-motion: reduce)').matches, MAU = ['#ffd27a', '#8db8ff', '#7fe3b4', '#d9a6ff', '#ffffff', '#ffb38a', '#9fe4ee', '#c7d86a'], TRANG = [1, .98, .95];
  const rgb = m => [1, 3, 5].map(i => parseInt(m.slice(i, i + 2), 16) / 255), rd = (i, k) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };
  const vn = (v, a = 0, b = a) => v.toLocaleString('vi-VN', { minimumFractionDigits: a, maximumFractionDigits: b }), so = v => vn(Math.round(v)), pt = v => vn(v * 100, 0, 1) + '%';
  const tr = v => Math.abs(v) >= 1e9 ? vn(v / 1e9, 0, 2) + ' tỷ' : vn(v / 1e6, 0, Math.abs(v) < 1e8 ? 1 : 0) + ' tr';
  const tron = v => { const p = 10 ** Math.floor(Math.log10(Math.max(v, 1))), x = v / p; return (x <= 1 ? 1 : x <= 2 ? 2 : x <= 5 ? 5 : 10) * p; }, donVi = v => v >= 1e9 ? vn(v / 1e9) + ' tỷ' : v >= 1e6 ? vn(v / 1e6) + ' triệu' : vn(v / 1e3) + ' nghìn';
  const tv = v => { if (!v.length) return 0; const s = Float64Array.from(v).sort(), n = s.length >> 1; return s.length % 2 ? s[n] : (s[n - 1] + s[n]) / 2; }, ty = s => s.giao + s.hoan ? s.hoan / (s.giao + s.hoan) : 0, con = s => s.tien - (S.coPhi ? s.phi : 0) - (S.coVon ? s.von : 0);
  const duoiTin = (k, n) => { if (!n) return 0; const z = 1.96, p = k / n; return (p + z * z / 2 / n - z * Math.sqrt(p * (1 - p) / n + z * z / 4 / n / n)) / (1 + z * z / n); }; // cận dưới 95%: hoàn cao thật hay chỉ do ít đơn
  const CHUA = '<i class="bd-chua">chưa có</i>', IT = 30, IT_GIO = 20; // dưới chừng này đơn thì không so tỷ lệ, giờ giao giữa các tỉnh
  const LG = {
    tien: { ten: 'Tiền thu từ đơn đã giao', m: '#ffc861', v: s => s.tien, s: s => tr(s.tien), to: s => s.tien >= 1e9 ? `${vn(s.tien / 1e9, 2)}<i>tỷ đồng</i>` : `${vn(s.tien / 1e6, 1)}<i>triệu đồng</i>`, du: s => s.giao + s.hoan > 0 },
    hoan: { ten: 'Tỷ lệ hoàn', m: '#ff7560', dat: [.60, .20, .15], v: ty, s: s => pt(ty(s)), to: s => s.giao + s.hoan ? pt(ty(s)) : CHUA, du: s => s.giao + s.hoan >= IT },
    gio: { ten: 'Từ lúc gửi tới lúc giao', m: '#8db8ff', dat: [.22, .38, .70], v: s => s.h, s: s => Math.round(s.h) + ' giờ', to: s => s.h ? `${Math.round(s.h)}<i>giờ</i>` : CHUA, du: s => s.g.length >= IT_GIO },
  };

  /* Mọi thứ đang xem. Số của kỳ và bộ lọc nằm ở đây, sân khấu 3D chỉ đọc */
  const S = { tab: 'ban-do', lang: 'tien', chon: -1, ld: -1, lk: '', lh: '', a: 0, b: 24, kim: 0, phat: false, toc: 1, O: [], DS: [], ND: 1, HET: 24, DV: 1e6, K: null, cot: 3, xuoi: false };
  let X = null, SAN = null, el = null; // X: tham số của lần mở, el: màn đang gắn

  const moi = () => ({ giao: 0, hoan: 0, tien: 0, phi: 0, phiHoan: 0, von: 0, g: [], h: 0 }), khung = () => ({ m: Array.from({ length: N + 1 }, moi), c: moi(), d: S.DS.map(moi) });
  const loc1 = o => (S.lk === '' || o.k === S.lk) && (S.lh === '' || o.h === S.lh), loc = o => loc1(o) && (S.ld < 0 || o.da === S.ld);
  function them(s, o, gio) {
    if (o.phi > 0) { s.phi += o.phi; if (o.st) s.phiHoan += o.phi; }
    if (o.st) s.hoan++; else { s.giao++; s.tien += o.tien; if (o.von > 0) s.von += o.von; if (gio && o.g) s.g.push(o.e - o.s); }
  }
  function cong(K, o, gio = true) {
    if (!loc1(o)) return;
    them(K.d[o.da], o, gio); if (S.ld < 0 || o.da === S.ld) { them(K.m[o.p], o, gio); them(K.c, o, gio); }
  }
  const dauE = e => { let a = 0, b = S.XEP.length; while (a < b) { const m = a + b >> 1; if (S.XEP[m].e < e) a = m + 1; else b = m; } return a; };
  function tinhSo(tu, den, gio) { const K = khung(); for (let i = dauE(tu), n = dauE(den); i < n; i++) cong(K, S.XEP[i], gio); return K; }
  const giua = K => { for (const s of [...K.m, K.c, ...K.d]) s.h = tv(s.g); return K; };
  const ngay = d => { const x = congNgay(S.tu, d); return +x.slice(8) + '/' + +x.slice(5, 7); };
  const tamNgay = () => S.phat ? `${ngay(S.a / 24)} đến ${ngay(Math.min(S.ND - 1, Math.floor(S.kim / 24)))}` : S.a === 0 && S.b === S.HET ? ky.chu(S.tu, S.den) : S.b - S.a <= 24 ? 'ngày ' + ngay(S.a / 24) : `${ngay(S.a / 24)} đến ${ngay(S.b / 24 - 1)}`;
  const tenNoi = () => S.ld >= 0 ? S.DS[S.ld].ten : S.DS.length > 1 ? 'Mọi dự án' : S.DS[0]?.ten || '';

  /* Dữ liệu từ máy chủ, dạng cột, thành từng đơn. Nhiều dự án thì kênh, hãng trùng tên gộp làm một */
  function doc(d) {
    S.tu = d.tu; S.den = d.den; S.ND = soNgay(d.tu, d.den) + 1; S.HET = S.ND * 24; S.DS = d.ds.filter(x => x.cot).slice(0, 8); S.hong = d.ds.filter(x => !x.cot);
    S.O = []; const kenh = new Map(), hang = new Map(), them = (m, t) => m.set(t, (m.get(t) || 0) + 1);
    S.DS.forEach((x, da) => { const c = x.cot; for (let i = 0; i < c.e.length; i++) {
      const e = c.e[i], st = c.s[i], s = st === 2 ? e : e - c.d[i], k = S.DS.length > 1 ? x.kenh[c.k[i]].replace(/ Ads$/, '') : x.kenh[c.k[i]], h = x.hang[c.h[i]]; them(kenh, k); them(hang, h);
      S.O.push({ da, p: c.t[i], st, s, e: st === 2 ? s + 60 : e, q: c.v[i] < 0 ? (s + e) / 2 : e - c.v[i], tien: c.tien[i], phi: c.phi[i], von: c.von ? c.von[i] : -1, g: c.g[i], k, h, r: rd(i, 1) });
    } });
    S.XEP = S.O.filter(o => o.st < 2).sort((x, y) => x.e - y.e); S.DI = S.O.filter(o => o.st === 2);
    const ds = m => [...m].sort((x, y) => y[1] - x[1]).map(x => x[0]); S.kenh = ds(kenh); S.hang = ds(hang);
    if (!S.kenh.includes(S.lk)) S.lk = ''; if (!S.hang.includes(S.lh)) S.lh = ''; if (S.ld >= S.DS.length) S.ld = -1;
    S.a = 0; S.b = S.HET; S.kim = Math.floor(S.ND * .35) * 24 + 8; S.phat = false;
  }
  /* Phí, giá vốn thiếu quá một phần năm số đơn thì coi là chưa có, không trừ nửa vời */
  function xetDu() {
    let n = 0, p = 0, v = 0; for (const o of S.XEP) if (!o.st && loc(o)) { n++; p += o.phi < 0; v += o.von < 0; }
    S.coPhi = n > 0 && p / n <= .2; S.coVon = n > 0 && v / n <= .2;
    S.conTen = S.coPhi && S.coVon ? 'Còn lại trước quảng cáo' : S.coPhi ? 'Sau phí vận chuyển' : S.coVon ? 'Sau giá vốn' : 'Tiền đã thu';
  }

  // ---------- Khung màn ----------
  window.BanDo3D = (host, d, x) => {
    X = x; el = host; doc(d); xetDu();
    const luc = S.DS.map(y => y.luc).sort()[0];
    ve(el, html`<div class="dau"><h1>Bản đồ giao hàng</h1>${luc ? html`<span class="mo nho-chu">Số lúc ${fmt.gio(luc)}</span>` : ''}</div>
      <div class="loc bd-loc"><div class="tab" role="group" aria-label="Cách xem">${[['ban-do', 'Bản đồ'], ['bang', 'Bảng số'], ['nguon', 'Nguồn số']].map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${String(k === S.tab)}">${t}</button>`)}</div>
        ${chon('ky', x.DS.map(([k, t]) => [k, k === 'chon' && x.k === k ? ky.chu(x.tu, x.den) : t]), x.k, { nhan: 'Khoảng ngày' })}
        ${S.DS.length > 1 ? chon('ld', [[-1, 'Mọi dự án'], ...S.DS.map((y, i) => [i, y.ten])], S.ld, { nhan: 'Dự án' }) : ''}
        ${chon('lk', S.kenh, S.lk, { rong: 'Mọi kênh', nhan: 'Kênh' })}${chon('lh', S.hang, S.lh, { rong: 'Mọi hãng', nhan: 'Hãng vận chuyển' })}</div>
      ${S.hong.length ? html`<p class="nhac vang bd-nhac">${icon('canh')}<span>Chưa lấy được số của ${S.hong.map(y => y.ten).join(', ')}. Số dưới đây chưa gồm dự án này.</span></p>` : ''}
      <div data-noi></div>`);
    on(el, 'click', '[data-tab]', b => doiTab(b.dataset.tab));
    on(el, 'change', '.bd-loc select', s => {
      if (s.name === 'ky') { const v = s.value; if (v === 'chon') s.value = X.k; return X.doiKy(v); }
      S[s.name] = s.name === 'ld' ? +s.value : s.value; doiLoc();
    });
    if (SAN) SAN.nap(); // đang có sân khấu thì chỉ đổi số
    noi();
  };
  function doiTab(k) { S.tab = k; $$('[data-tab]', el).forEach(y => y.setAttribute('aria-pressed', String(y.dataset.tab === k))); noi(); }
  function doiLoc() { xetDu(); if (SAN && el.contains(SAN.goc)) SAN.doiLoc(); else noi(); }
  function noi() {
    const h = $('[data-noi]', el); if (!S.DS.length) return ve(h, html`<div class="khoi">${trong('Chưa có dự án nào để xem', 'Nhờ Chủ hệ thống cho bạn vào dự án.')}</div>`);
    if (S.tab === 'ban-do') { SAN ||= dungSan(); if (SAN) return h.replaceChildren(SAN.goc); ve(h, html`<p class="nhac vang bd-nhac">${icon('canh')}<span>Máy này chưa vẽ được bản đồ 3D, bảng dưới đây có đủ số.</span></p><div></div>`); return bang(h.lastElementChild); }
    SAN?.dung(); if (S.tab === 'bang') bang(h); else nguon(h);
  }

  // ---------- Bảng số ----------
  function bang(h) {
    const K = giua(tinhSo(S.a, S.b)), COT = [['Tỉnh, thành', g => g.ten], ['Giao xong', (g, s) => s.giao, so], ['Hoàn', (g, s) => s.hoan, so], ['Tiền thu', (g, s) => s.tien, so], ['Tỷ lệ hoàn', (g, s) => ty(s), pt], ['Giờ giao', (g, s) => s.h, v => v ? so(v) : '–'],
      ...(S.coPhi ? [['Phí vận chuyển', (g, s) => s.phi, so]] : []), ...(S.coVon ? [['Giá vốn', (g, s) => s.von, so]] : []), ...(S.coPhi || S.coVon ? [[S.conTen, (g, s) => con(s), so]] : [])];
    if (S.cot >= COT.length) S.cot = 3;
    const dong = (g, s) => COT.map((c, i) => html`<td class="${i ? 'phai-chu so' : 'dau-the'}" data-nhan="${c[0]}">${c[2] ? c[2](c[1](g, s)) : c[1](g, s)}</td>`), dau = (t0, nut) => html`<thead><tr>${COT.map((c, i) => html`<th class="${i ? 'phai-chu' : ''}" ${nut && i === S.cot ? new An(`aria-sort="${S.xuoi ? 'ascending' : 'descending'}"`) : ''}>${nut ? html`<button type="button" class="bd-xep" data-xep="${i}">${c[0]}${i === S.cot ? (S.xuoi ? ' ↑' : ' ↓') : ''}</button>` : i ? c[0] : t0}</th>`)}</tr></thead>`;
    const hang = () => { const f = COT[S.cot][1]; return [...G, { ten: 'Chưa rõ tỉnh', i: N }].filter(g => K.m[g.i].giao + K.m[g.i].hoan).sort((p, q) => { const u = f(p, K.m[p.i]), v = f(q, K.m[q.i]); return (typeof u === 'string' ? v.localeCompare(u, 'vi') : v - u) * (S.xuoi ? -1 : 1); }); };
    ve(h, html`<p class="mo nho-chu bd-nhac">${tamNgay()}, ${tenNoi()}. Tính theo ngày đơn kết thúc.</p>
      ${S.DS.length > 1 && S.ld < 0 ? html`<div class="bang the bd-bang"><table>${dau('Dự án')}<tbody>${S.DS.map((x, i) => html`<tr>${dong(x, K.d[i])}</tr>`)}</tbody></table></div>` : ''}<div class="bang the bd-bang" data-bang></div>`);
    const b = $('[data-bang]', h); if (!K.c.giao && !K.c.hoan) return ve(b, trong('Không có đơn nào kết thúc trong khoảng này', 'Chọn khoảng ngày dài hơn hoặc bỏ bớt bộ lọc.'));
    const doi = App.chiaTrang(b, hang(), ds => html`<table>${dau('', true)}<tbody><tr class="bd-tong">${dong({ ten: 'Tổng' }, K.c)}</tr>${ds.map(g => html`<tr>${dong(g, K.m[g.i])}</tr>`)}</tbody></table>`);
    on(b, 'click', '[data-xep]', n => { const i = +n.dataset.xep; S.xuoi = i === S.cot && !S.xuoi; S.cot = i; doi(hang()); $(`[data-xep="${i}"]`, b).focus(); });
  }

  // ---------- Nguồn số ----------
  function nguon(h) {
    const D = S.DS.map(moi); for (const o of S.XEP) them(D[o.da], o, false);
    const tien = v => so(v) + 'đ', dong = (a, b, c, d) => html`<tr class="${d || ''}"><td>${a}</td><td class="phai-chu so">${b == null ? '' : so(b)}</td><td class="phai-chu so">${c == null ? '' : tien(c)}</td></tr>`;
    ve(h, html`${S.DS.map((x, i) => { const c = D[i], m = x.dem, b = x.bc, t = m.tien_cu, lech = c.tien - t + b.tien_doi_bc - b.tien_giao; return html`<section class="khoi bd-nguon"><div class="khoi-dau"><h2>${S.DS.length > 1 ? x.ten : 'Số trên bản đồ lấy từ đâu'}</h2>${!X.tt && x.sua_kho ? html`<button type="button" class="nut be" data-kho="${i}">Vị trí kho</button>` : ''}</div>
      <p class="mo">Đọc từ dữ liệu đang chạy lúc ${fmt.gio(x.luc)}, ${ky.chu(S.tu, S.den)}, chưa áp bộ lọc kênh, hãng.</p>
      ${m.mau ? html`<p class="nhac vang">${icon('canh')}<span>${so(m.mau)} đơn là dữ liệu mẫu, không phải doanh thu thật.</span></p>` : ''}
      <div class="bang"><table><thead><tr><th></th><th class="phai-chu">Số đơn</th><th class="phai-chu">Tiền</th></tr></thead><tbody>
        ${dong('Đã giao xong, là số trên bản đồ', c.giao, c.tien, 'bd-tong')}${m.cu ? dong('Trong đó: đơn cũ nạp từ trước', m.cu, t) : ''}${dong('Đơn hoàn', c.hoan, null)}
        ${dong('Tiền đã giao trong màn Báo cáo, cùng khoảng ngày', null, b.tien_giao)}${dong('Doanh số trong màn Báo cáo, theo ngày lên đơn', null, b.doanh_so)}${b.doi ? dong('Đơn đổi đã giao, không tính vào bản đồ', b.doi, b.tien_doi) : ''}</tbody></table></div>
      <p>${Math.abs(lech) < 1 ? m.cu ? 'Bản đồ khớp màn Báo cáo sau khi tách phần đơn cũ nạp từ trước.' : 'Tiền đã giao trên bản đồ khớp màn Báo cáo.' : 'Bản đồ chỉ tính đơn loại Bán đã giao xong, theo ngày giao, nên có thể khác màn Báo cáo.'} Doanh số trong Báo cáo tính theo ngày lên đơn và gồm cả đơn chưa tới tay khách.${b.ghi_chu ? ' ' + b.ghi_chu : ''}</p>
      <ul class="bd-thieu">${[[m.khong_tinh, 'đơn chưa đọc được tỉnh từ địa chỉ: vẫn cộng vào tổng, không vẽ trên bản đồ'], [m.khong_gui, 'đơn không ghi giờ gửi: không tính vào giờ giao'], [m.ngay_khong, 'đơn chỉ ghi ngày giao, không ghi giờ: giờ xe chạy là minh họa'], [x.cot.von && m.thieu_von, 'đơn có món chưa ghi giá vốn trong CRM']].filter(y => y[0]).map(([n, t1]) => html`<li>${so(n)} ${t1}</li>`)}
        ${x.kho.khai ? html`<li>Xe xuất phát từ ${x.kho.ten}</li>` : html`<li>Chưa khai vị trí kho, tạm cho xe xuất phát từ Hà Nội</li>`}</ul></section>`; })}
      <section class="khoi bd-nguon"><h2>Cách tính</h2><dl>${[['Tiền thu', 'Tổng tiền của đơn đã giao xong, sau giảm giá. Chưa phải tiền hãng đã chuyển về tài khoản.'], ['Tỷ lệ hoàn', 'Đơn hoàn chia cho đơn giao xong cộng đơn hoàn, theo ngày đơn kết thúc.'], ['Giờ giao', 'Từ lúc gửi hàng tới lúc giao xong, lấy mốc giữa: một nửa số đơn nhanh hơn, một nửa chậm hơn.'], ['Phí vận chuyển, giá vốn', 'Chỉ hiện khi ít nhất 80% đơn đã giao có số. Phí gồm cả đơn hoàn; giá vốn là giá nhập đang ghi trong CRM nhân số lượng.'], ['Còn lại', 'Tiền thu trừ giá vốn và phí vận chuyển. Chưa trừ quảng cáo, lương, kho.'], ['Tỉnh', '34 tỉnh, thành từ 1/7/2025. Địa chỉ kiểu cũ được gộp về tỉnh mới.'], ['Phần minh họa', 'Đường xe chạy, vị trí thành phố trong tỉnh, chiều cao từng tòa nhà. Đơn hoàn không ghi giờ quay đầu thì cho quay ở giữa quãng.']].map(([a, b]) => html`<dt>${a}</dt><dd>${b}</dd>`)}</dl></section>`);
    on(h, 'click', '[data-kho]', b => X.khaiKho(S.DS[b.dataset.kho].kho));
  }

  // ---------- Sân khấu 3D ----------
  function dungSan() {
    const goc = document.createElement('div'); goc.className = 'bd-san';
    ve(goc, html`<canvas role="img" aria-label="Bản đồ Việt Nam 3D, thành phố ở mỗi tỉnh lớn nhỏ theo tiền đã giao. Số đầy đủ ở mục Bảng số."></canvas><div data-i="nhan"></div>
      <section class="bd-trai" data-i="trai"><div class="bd-noi" data-i="noi"></div><div class="bd-so3" data-i="so3">${Object.entries(LG).map(([k, l]) => html`<button type="button" class="bd-so" data-l="${k}" style="--m:${l.m}"><span>${l.ten}</span><b></b></button>`)}</div><p class="bd-y" data-i="y" aria-live="polite"></p><div class="bd-ds" data-i="ds"></div></section>
      <nav class="bd-phai" data-i="phai"><button type="button" class="bd-v" data-i="giua" hidden>Về toàn cảnh</button>${goc.requestFullscreen ? html`<button type="button" class="bd-v bd-to" data-i="to" aria-label="Toàn màn hình" title="Toàn màn hình"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4"/></svg></button>` : ''}</nav>
      <footer class="bd-duoi" data-i="duoi"><div class="bd-chu" data-i="chu"></div><button type="button" class="bd-chay" data-i="chay"></button><button type="button" class="bd-v bd-nhanh" data-i="nhanh" aria-label="Tốc độ phát">1x</button><div class="bd-truc" data-i="truc" role="slider" tabindex="0" aria-label="Khoảng ngày" aria-valuemin="0"><div data-i="cot"></div><div class="bd-kim" data-i="kim"><span></span></div><div class="bd-mach" data-i="mach"></div></div><button type="button" class="bd-v" data-i="ca">Cả kỳ</button></footer>`);
    const Q = {}; $$('[data-i]', goc).forEach(e => Q[e.dataset.i] = e); const E = $('canvas', goc);
    let CA; try { CA = BanDoCanh(E, G, DIA.topo, THUOC, kh, DIA.doi); } catch (x) { console.error(x); } if (!CA) return null;
    let W = 0, H = 0, L = { left: 0, top: 0 }; const doc = () => W <= 700; // mọi số đo theo khung chứa, không theo cửa sổ
    const DAT = [.072, .158, .196], mau = new Float32Array((N + 1) * 3), dich = new Float32Array((N + 1) * 3), tienV = new Float32Array(N + 1); tienV[N] = 1; for (let i = 0; i <= N; i++) { mau.set(DAT, i * 3); dich.set(DAT, i * 3); }
    const TC = [['Giá vốn hàng', '#80adff', s => S.coVon ? s.von : 0, 'Giá vốn'], ['Phí vận chuyển', '#ff9452', s => S.coPhi ? s.phi : 0, 'Phí ship'], ['', '#54dba0', con, '']].map(([ten, m, f, ngan]) => ({ ten, m, f, ngan, v: 0 }));
    let ban = true, re = -1, soXe = 0, theoNgay = [];

    // Nhãn trên bản đồ
    let nhan = []; const tao = (the, lop, p, uu, h) => { const e = document.createElement(the); e.className = lop; if (the === 'button') e.type = 'button'; Q.nhan.append(e); const n = { e, p, uu, dat(t) { if (t !== n.h) { e.innerHTML = n.h = t; n.W = 0; } } }; n.dat(h || ''); nhan.push(n); return n; }, V2 = (p, y) => [p[0], y, p[1]];
    TC.forEach(t => { t.n = tao('div', 'bd-doan', () => [CA.HX[0] + (doc() ? -1.3 : 1.15), t.y || 0, CA.HX[1]], 2e15); t.n.e.style.setProperty('--m', t.m); t.n.canh = 1; });
    CA.DAO.forEach(([t, p]) => tao('div', 'bd-dao', () => [p.reduce((s, q) => s + q[0], 0) / p.length, .7, p.reduce((s, q) => s + q[1], 0) / p.length], 1.8e15, t));
    G.forEach(g => { g.n = tao('button', 'bd-t', () => V2(g.w, CA.CAO + (g.cao || 0) * (nv.cao || 1) + .08), 0); g.n.e.onclick = () => bam(g.i); });

    // Bảng trái
    const so3 = c => { for (const b of Q.so3.children) { const n = b.lastElementChild, t = LG[b.dataset.l].to(c); if (n._h !== t) n.innerHTML = n._h = t; } };
    on(Q.so3, 'click', '[data-l]', b => { S.lang = b.dataset.l; hien(); });
    function yKien(x) { // x: các tỉnh đủ đơn, xếp từ cao xuống
      const { m, c } = S.K; if (!c.giao && !c.hoan) return 'Không có đơn nào kết thúc trong khoảng này.';
      if (S.lang === 'tien') { if (!c.tien || !x.length) return 'Chưa có đơn giao xong trong khoảng này.'; let h = `${x[0].ten}${x[1] ? ` và ${x[1].ten}` : ''} góp ${pt((m[x[0].i].tien + (x[1] ? m[x[1].i].tien : 0)) / c.tien)} tiền thu.`; if (!S.phat && S.b - S.a >= 28 * 24) { const s = tinhSo(S.b - 336, S.b, false).c.tien, t = tinhSo(S.b - 672, S.b - 336, false).c.tien; h += `<small>14 ngày cuối thu ${tr(s)}, 14 ngày trước đó ${tr(t)}.</small>`; } return h; }
      if (S.lang === 'hoan') { const g = x.filter(q => duoiTin(m[q.i].hoan, m[q.i].hoan + m[q.i].giao) > ty(c)); return (!x.length ? `Chưa tỉnh nào đủ ${IT} đơn để so.` : g.length ? `${g.map(q => q.ten).join(', ')} hoàn cao hơn hẳn mức chung.` : 'Chưa tỉnh nào hoàn cao hẳn so với mức chung, chênh lệch có thể do ít đơn.') + (c.phiHoan ? `<small>${so(c.hoan)} đơn hoàn làm mất ${tr(c.phiHoan)} phí vận chuyển.</small>` : ''); }
      if (!c.g.length) return 'Đơn của kỳ này không ghi giờ gửi hàng nên chưa tính được giờ giao.';
      const v = f => m.flatMap((s, i) => i < N && f(G[i].w[1]) ? s.g : []), b = v(z => z < -8), n = v(z => z > 6.4); // trên vĩ tuyến 20, dưới 12,8
      return (b.length >= IT_GIO && n.length >= IT_GIO ? `Phía Bắc nhận hàng sau khoảng ${Math.round(tv(b))} giờ, phía Nam sau ${Math.round(tv(n))} giờ.` : `Một nửa số đơn tới tay khách trong ${Math.round(c.h)} giờ.`) + `<small>${c.g.length < c.giao * .8 ? `Chỉ ${so(c.g.length)} trong ${so(c.giao)} đơn có ghi giờ gửi.` : 'Lấy mốc giữa: một nửa số đơn nhanh hơn, một nửa chậm hơn.'}</small>`;
    }
    const vach = (nhan1, gt, w, m, them) => `<button type="button" class="bd-h" ${them} style="--w:${w * 100}%;--m:${m}"><span>${nhan1}</span><span>${gt}</span></button>`;
    function hien() {
      S.K = giua(S.phat ? chay.s : tinhSo(S.a, S.b)); ban = true; const K = S.K, l = LG[S.lang], s = S.chon < 0 ? K.c : K.m[S.chon]; goc.classList.toggle('mot', S.chon >= 0); Q.trai.style.setProperty('--m', l.m);
      ve(Q.noi, S.chon < 0 ? html`<b>${tenNoi()}</b><span>${tamNgay()}${(S.ld >= 0 ? S.DS[S.ld] : S.DS.length === 1 && S.DS[0])?.dem?.mau ? ', có đơn mẫu' : ''}</span>` : html`<button type="button" class="bd-v" data-bo>Toàn quốc</button><b>${G[S.chon].ten}</b>`);
      for (const b of Q.so3.children) b.setAttribute('aria-pressed', String(b.dataset.l === S.lang)); so3(s);
      const T = G.map(g => K.m[g.i]), mx = Math.max(...T.map(x => l.du(x) ? l.v(x) : 0), 1e-9), mn = S.lang === 'gio' ? Math.min(...T.map(x => l.du(x) ? l.v(x) : 1e9)) : 0;
      G.forEach(g => { const x = K.m[g.i], o = l.du(x), f = l.dat && o ? Math.max(0, (l.v(x) - mn) / (mx - mn || 1)) : 0; for (let j = 0; j < 3; j++) { let v = DAT[j]; if (l.dat) v += (l.dat[j] - v) * f; if (S.chon === g.i) v += [.05, .09, .11][j]; dich[g.i * 3 + j] = v; }
        g.n.uu = S.chon >= 0 ? (S.chon === g.i ? 1 : 0) : o ? l.v(x) * (S.lang === 'tien' ? 1 : 1e6) + x.tien / 1e6 + .001 : 0; g.n.dat(`${g.ten}<b>${l.s(x)}</b>`); g.n.e.classList.toggle('c', S.chon === g.i); });
      if (S.chon < 0) {
        const hang = G.filter(g => l.du(K.m[g.i])).sort((p, q) => l.v(K.m[q.i]) - l.v(K.m[p.i])); Q.y.innerHTML = yKien(hang); const nhieu = S.DS.length > 1 && S.ld < 0, cho = Math.max(0, Math.min(6, Math.floor((H - 122 - Q.trai.offsetTop - Q.ds.offsetTop - (nhieu ? S.DS.length * 34 + 10 : 0)) / 34))), da = nhieu ? S.DS.map((x, i) => [x, K.d[i], i]) : [], md = Math.max(...da.map(x => l.v(x[1])), 1e-9);
        Q.ds.innerHTML = da.map(([x, y, i]) => vach(`<i class="bd-cham" style="background:${MAU[i]}"></i>${esc(x.ten)}${x.dem.mau ? ' <em>đơn mẫu</em>' : ''}`, y.giao + y.hoan && (S.lang !== 'gio' || y.h) ? l.s(y) : 'chưa có', l.v(y) / md, MAU[i], `data-da="${i}"`)).join('') + (nhieu && cho ? '<div class="bd-ngan"></div>' : '') +
          hang.slice(0, cho).map(g => vach(g.ten, `${S.lang === 'hoan' ? `<em>${K.m[g.i].hoan}/${K.m[g.i].hoan + K.m[g.i].giao} đơn</em> ` : ''}${l.s(K.m[g.i])}`, l.v(K.m[g.i]) / mx, l.m, `data-t="${g.i}"`)).join('');
      } else {
        const g = G[S.chon], cu = g.cu.slice(1).map(k => DIA.tenCu[k]).filter(t => t !== 'Thừa Thiên Huế'); Q.y.textContent = cu.length ? `Gồm cả ${cu.join(', ')} cũ.` : '';
        ve(Q.ds, [['Đơn giao xong', so(s.giao)], ['Đơn hoàn', so(s.hoan)], ['Tiền thu mỗi đơn', s.giao ? so(s.tien / s.giao) + 'đ' : '–'], S.coPhi && ['Phí vận chuyển mỗi đơn', s.giao + s.hoan ? so(s.phi / (s.giao + s.hoan)) + 'đ' : '–'], S.coVon && ['Giá vốn hàng', tr(s.von)], (S.coPhi || S.coVon) && [S.conTen, tr(con(s))]].filter(Boolean).map(r => html`<div class="bd-h" style="--w:0%"><em>${r[0]}</em><span>${r[1]}</span></div>`));
      }
      const xe = S.DS.length > 1 ? S.DS.map((x, i) => S.ld < 0 || S.ld === i ? html`<p><i style="background:${MAU[i]}"></i>Xe ${x.ten}</p>` : '') : html`<p><i style="background:#fff"></i>Xe: một đơn thật</p>`;
      const chu = html`<p><i style="background:#ffc861"></i>Tòa nhà: ${donVi(S.DV)} đồng đã giao</p>${xe}<p><i style="background:#ff7560"></i>Đơn hoàn quay về kho</p><p><i class="tr" style="background:#5fe0a8"></i>Đồng xu: ${donVi(S.DV * 10)}</p>${S.lang === 'tien' ? '' : html`<p><i style="background:${l.m}"></i>Đất đậm: ${S.lang === 'hoan' ? 'hoàn nhiều' : 'giao lâu'}</p>`}`.s;
      if (Q.chu._h !== chu) Q.chu.innerHTML = Q.chu._h = chu;
      if (!S.phat) veCot();
    }
    on(goc, 'click', '[data-bo]', () => bam(-1)); on(Q.ds, 'click', '[data-t]', b => bam(+b.dataset.t)); on(Q.ds, 'click', '[data-da]', b => { S.ld = +b.dataset.da; const s = $('[name=ld]', el); if (s) s.value = S.ld; doiLoc(); });

    // Trục ngày
    const tuan = () => S.ND <= 31 ? 1 : 7;
    function veCot() {
      theoNgay = Array.from({ length: S.ND }, () => [0, 0, 0]); for (const o of S.XEP) if (loc(o) && (S.chon < 0 || o.p === S.chon)) { const d = theoNgay[Math.floor(o.e / 24)]; if (d) { d[o.st]++; if (!o.st) d[2] += o.tien; } }
      const m = Math.max(...theoNgay.map(d => d[2]), 1), r = Math.max(...theoNgay.map(d => d[1]), 6), b0 = [1, 2, 7, 14, 28, 61].find(b => S.ND / b <= (doc() ? 5 : W < 1000 ? 8 : 13)) || 92;
      Q.cot.innerHTML = `<svg viewBox="0 0 ${S.ND} 52" preserveAspectRatio="none" aria-hidden="true">${theoNgay.map((d, i) => { const h = d[2] / m * 42, o = i * 24 >= S.a && i * 24 < S.b; return `<rect x="${i + .12}" y="${44 - h}" width=".76" height="${h}" fill="${o ? '#ffc861' : '#3a4b55'}"/>` + (d[1] ? `<rect x="${i + .12}" y="46" width=".76" height="${Math.max(1, d[1] / r * 6)}" fill="${o ? '#ff7560' : '#3a4b55'}"/>` : ''); }).join('')}</svg>` + Array.from({ length: Math.ceil(S.ND / b0) }, (_, i) => i * b0).map(i => `<span class="n" style="left:${(i + .5) / S.ND * 100}%">${ngay(i)}</span>`).join('');
      Q.ca.style.visibility = S.a === 0 && S.b === S.HET ? 'hidden' : ''; Q.truc.setAttribute('aria-valuemax', S.ND - 1); Q.truc.setAttribute('aria-valuenow', S.a / 24); Q.truc.setAttribute('aria-valuetext', tamNgay());
    }
    const nX = e => { const r = Q.truc.getBoundingClientRect(); return Math.max(0, Math.min(S.ND - 1, Math.floor((e.clientX - r.left) / r.width * S.ND))); }, kv = (x, y) => { S.a = x * 24; S.b = (y + 1) * 24; S.kim = S.a; hien(); }; let neo = -1, daKeo = false;
    Q.truc.onpointerdown = e => { dung(); neo = nX(e); daKeo = false; Q.truc.setPointerCapture(e.pointerId); };
    Q.truc.onpointermove = e => { const d = nX(e), t = theoNgay[d]; if (!t) return; if (neo >= 0 && d !== neo) { daKeo = true; kv(Math.min(neo, d), Math.max(neo, d)); } Q.mach.style.display = 'block'; Q.mach.style.left = Math.max(12, Math.min(88, (d + .5) / S.ND * 100)) + '%'; Q.mach.textContent = `${ngay(d)}: ${tr(t[2])}, giao ${so(t[0])}, hoàn ${so(t[1])}`; };
    Q.truc.onpointerup = () => { if (neo >= 0 && !daKeo) { const n = tuan(), w = Math.floor(neo / n) * n; kv(w, Math.min(S.ND - 1, w + n - 1)); } neo = -1; }; Q.truc.onpointerleave = Q.truc.onpointercancel = () => { neo = -1; Q.mach.style.display = 'none'; };
    Q.truc.onkeydown = e => { const n = tuan(), d = { ArrowRight: n, ArrowLeft: -n }[e.key]; if (!d) return; e.preventDefault(); dung(); const cuoi = Math.floor((S.ND - 1) / n) * n, x = S.b - S.a >= S.HET ? (d > 0 ? 0 : cuoi) : Math.max(0, Math.min(cuoi, Math.floor(S.a / 24 / n) * n + d)); kv(x, Math.min(S.ND - 1, x + n - 1)); };

    // Phát lại từng ngày: cộng dần, không tính lại từ đầu
    const chay = { i: 0, s: null, dat() { this.i = dauE(S.a); this.s = khung(); }, toi(den) { for (; this.i < S.XEP.length && S.XEP[this.i].e < den; this.i++) cong(this.s, S.XEP[this.i]); } };
    const nutChay = p => { Q.chay.innerHTML = p ? '<svg viewBox="0 0 16 16"><path d="M3 2h4v12H3zM9 2h4v12H9z"/></svg>' : '<svg viewBox="0 0 16 16"><path d="M4 1.5l10.500 6.500-10.500 6.500z"/></svg>'; Q.chay.setAttribute('aria-label', p ? 'Dừng' : 'Phát lại từng ngày'); }; nutChay(false);
    function dung() { if (!S.phat) return; S.phat = false; nutChay(false); hien(); }
    Q.chay.onclick = () => { if (S.phat) return dung(); S.phat = true; S.kim = S.a; chay.dat(); nutChay(true); hien(); }; Q.nhanh.onclick = () => { S.toc = S.toc === 1 ? 2 : S.toc === 2 ? 4 : 1; Q.nhanh.textContent = S.toc + 'x'; }; Q.ca.onclick = () => { dung(); S.a = 0; S.b = S.HET; hien(); };
    if (Q.to) { Q.to.onclick = () => document.fullscreenElement ? document.exitFullscreen() : goc.requestFullscreen(); goc.addEventListener('fullscreenchange', () => { Q.to.title = document.fullscreenElement ? 'Thu nhỏ' : 'Toàn màn hình'; Q.to.setAttribute('aria-label', Q.to.title); }); }

    // Máy quay
    const nv = { cao: 1, mo: 0, len: yen ? 1 : 0 }, mq = { x: 0, z: 0, y: -.5, p: .25, d: 95 }, md = { ...mq }; let nhip = 3, F = 1, chat = 1, hoat = 0;
    const quay = (x, z, y, p, d) => { Object.assign(md, { x, z, y, p, d: d * F }); nhip = 2.6; hoat = performance.now(); if (yen) Object.assign(mq, md); }, toan = () => { Q.giua.hidden = true; doc() ? quay(2.9, 1.6, 0, .42, 104) : quay(1.4, 1.5, -.16, .80, 59); }; Q.giua.onclick = () => S.chon >= 0 ? bam(-1) : toan();
    function bam(i) { S.chon = S.chon === i ? -1 : i; hien(); S.chon >= 0 ? quay(G[S.chon].w[0], G[S.chon].w[1] + (doc() ? 1.2 : 0), .32, 1.02, doc() ? 21 : 15) : toan(); }
    const ngon = new Map(); let da = 0, moc = null; const cg = () => { hoat = performance.now(); nhip = 14; Q.giua.hidden = false; }, keo = (x0, y0, x1, y1) => { const p = CA.cham(x0, y0), q = CA.cham(x1, y1); if (p && q) { md.x = Math.max(-14, Math.min(17, md.x + (p[0] - q[0]))); md.z = Math.max(-18, Math.min(18, md.z + (p[1] - q[1]))); } }, zoom = k => md.d = Math.max(6, Math.min(110 * F, md.d * k)), XY = e => [e.clientX - L.left, e.clientY - L.top];
    E.onpointerdown = e => { L = E.getBoundingClientRect(); E.setPointerCapture(e.pointerId); ngon.set(e.pointerId, XY(e)); if (ngon.size === 1) da = 0; };
    E.onpointerup = E.onpointercancel = e => { const n = ngon.size; ngon.delete(e.pointerId); if (n === 1 && da < 6 && e.type === 'pointerup') { const i = CA.tinh(...XY(e)); if (i >= 0) bam(i); } };
    E.onpointermove = e => {
      const c = ngon.get(e.pointerId); if (!c) { L = E.getBoundingClientRect(); moc = XY(e); hoat = Math.max(hoat, performance.now() - 1500); return; }
      const [ex, ey] = XY(e), dx = ex - c[0], dy = ey - c[1]; da += Math.hypot(dx, dy); if (da < 6 && ngon.size === 1) return void ngon.set(e.pointerId, [ex, ey]); cg();
      if (ngon.size === 2) { const [u, v] = [...ngon.values()], t = () => [(u[0] + v[0]) / 2, (u[1] + v[1]) / 2, Math.hypot(u[0] - v[0], u[1] - v[1])], m = t(); c[0] = ex; c[1] = ey; const n = t(); keo(m[0], m[1], n[0], n[1]); zoom(m[2] / (n[2] || 1)); }
      else { if (e.buttons === 2 || e.shiftKey) keo(c[0], c[1], ex, ey); else { md.y -= dx * .005; md.p = Math.max(.05, Math.min(1.3, md.p - dy * .004)); } c[0] = ex; c[1] = ey; }
    };
    E.oncontextmenu = e => e.preventDefault(); E.addEventListener('wheel', e => { e.preventDefault(); cg(); zoom(Math.exp(e.deltaY * .0011)); }, { passive: false }); E.onpointerleave = () => { moc = null; re = -1; };
    goc.addEventListener('keydown', e => { if (e.key === 'Escape' && S.chon >= 0) { e.stopPropagation(); bam(-1); } });

    // Đơn đang chạy quanh kim giờ: chọn lại mỗi khi kim ra khỏi khoảng đã nạp, nên kỳ một năm vẫn nhẹ như kỳ một tháng
    let tu0 = 1, den0 = 0, mang = new Float32Array(7 * 512), dangChay = [];
    function napDon(ho) {
      const w = Math.max(12, ho * 1.5); tu0 = S.kim; den0 = S.kim + w; dangChay = []; const nhan1 = o => { if (o.p < N && loc(o)) dangChay.push(o); };
      for (let i = dauE(tu0 - ho - 1); i < S.XEP.length; i++) if (S.XEP[i].s <= den0) nhan1(S.XEP[i]); for (const o of S.DI) if (o.s <= den0 && o.e >= tu0) nhan1(o);
      if (mang.length < dangChay.length * 7) mang = new Float32Array(dangChay.length * 7 + 700); dangChay.forEach((o, i) => { mang.set([o.p, o.st, o.s, o.q, o.e, o.r, o.da], i * 7); }); CA.napDon(mang, dangChay.length);
    }

    // Khung hình
    function co() { W = goc.clientWidth; H = goc.clientHeight; if (!W || !H) return; F = Math.max(1, (doc() ? .46 : 1.5) / (W / H)); nhan.forEach(n => n.W = 0); ban = true; CA.doc(doc()); CA.co(W, H, Math.min(devicePixelRatio, chat ? 1.5 : 1), W > 1100 ? .13 : doc() ? 0 : .12, doc() ? .07 : .075); }
    function datNhan() {
      const g = goc.getBoundingClientRect(), da1 = ['trai', 'phai', 'duoi'].concat(doc() ? ['y', 'ds'] : []).map(i => Q[i].getBoundingClientRect()).filter(r => r.width).map(r => [r.left - g.left, r.top - g.top + (r.top - g.top > H / 2 && r.width > W * .9 ? 22 : 0), r.right - g.left, r.bottom - g.top]);
      const xa = mq.d / F, nhieu = xa > 40 ? (doc() ? 6 : 9) : xa > 24 ? 16 : 34, thu = new Set(G.filter(t => t.n.uu > 0).sort((p, q) => q.n.uu - p.n.uu).slice(0, nhieu).map(t => t.n)), tro = re >= 0 ? G[re].n : null;
      const kq = []; for (const n of [...nhan].sort((p, q) => (q === tro) - (p === tro) || q.uu - p.uu)) { if (!n.W) { n.W = n.e.offsetWidth; n.H = n.e.offsetHeight; } const nut = n.e.tagName === 'BUTTON', v = CA.chieu(n.p()), x = v[0] - (n.canh ? (doc() ? n.W : 0) : n.W / 2), y = v[1] - (n.canh ? n.H / 2 : n.H);
        const an = (n.canh && (S.chon >= 0 || !S.K.c.giao || !n.h)) || (nut && n !== tro && !thu.has(n)) || v[2] < 1 || x < 4 || x + n.W > W - 4 || y < 2 || da1.some(d => x < d[2] + 3 && x + n.W > d[0] - 3 && y < d[3] && y + n.H > d[1]); if (!an) da1.push([x, y, x + n.W, y + n.H]); kq.push([n, an, x, y]); }
      for (const [n, an, x, y] of kq) { if (n.an !== an) { n.an = an; n.e.style.opacity = an ? 0 : 1; n.e.style.pointerEvents = an ? 'none' : ''; if (n.e.tagName === 'BUTTON') n.e.tabIndex = an ? -1 : 0; } n.e.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`; }
    }
    let truoc = 0, cham = 0, veTre = 0, dem = 0, tVe = 0, tAnh = 0, dangVong = false, hen = 0, mat = 0;
    function vong(t) {
      if (!goc.isConnected || !W) { dangVong = false; mat ||= setTimeout(boSan, 60000); return; }
      requestAnimationFrame(vong); const ranh = !S.phat && t - hoat > 2500; if (ranh && t - tVe < 30) return; tVe = t; // đứng yên thì 30 hình một giây là đủ mượt
      const thuc = (t - truoc) / 1000, d = Math.min(.06, thuc), e = 1 - Math.exp(-d * 6); truoc = t; dem++; if (!yen) tAnh += d;
      if (!ranh && dem > 60 && !document.hidden) { cham = cham * .97 + thuc * .03; if (cham > .034 && chat) { chat = 0; co(); } }
      const v = S.phat ? 16 * S.toc * Math.max(1, S.ND / 90) : yen ? 0 : 5, ho = Math.max(8, v * 1.7); S.kim += v * d;
      if (S.phat) { if (S.kim >= S.b) { S.kim = S.b; dung(); } else { chay.toi(S.kim); S.K = chay.s; if (t - veTre > 450) { veTre = t; hien(); } else so3(S.chon < 0 ? S.K.c : S.K.m[S.chon]); } } else if (S.kim > S.b || S.kim < S.a) S.kim = S.a;
      if (S.kim < tu0 || S.kim > den0) napDon(ho);
      if (dem % 8 === 0) { soXe = 0; for (const o of dangChay) if (S.kim >= o.s && S.kim <= o.e && (S.chon < 0 || o.p === S.chon)) soXe++; const k = `${ngay(Math.min(S.ND - 1, Math.floor(S.kim / 24)))}, ${so(soXe)} đơn trên đường`, n = Q.kim.firstElementChild; if (n.textContent !== k) { n.textContent = k; Q.kim._n = 0; } }
      Q.kim._w ||= Q.truc.clientWidth; Q.kim._n ||= Q.kim.firstElementChild.offsetWidth; const kx = S.kim / S.HET * Q.kim._w, kn = Q.kim._n / 2; Q.kim.style.transform = `translateX(${kx}px)`; Q.kim.firstElementChild.style.marginLeft = Math.max(0, kn - kx - 50) - Math.max(0, kx + kn - Q.kim._w - 60) + 'px';
      const K = S.K, s = S.chon < 0 ? K.c : K.m[S.chon], em = yen ? 1 : e, ep = S.phat ? Math.min(1, e * 2.5) : em; nv.len = Math.min(1.2, nv.len + d * .6); nv.mo += ((S.chon >= 0 ? 1 : 0) - nv.mo) * em; nv.cao += ((S.lang === 'tien' || S.chon >= 0 ? 1 : .3) - nv.cao) * em;
      for (let i = 0; i < N; i++) { const x = K.m[i].tien / S.DV * Math.max(0, Math.min(1, (nv.len - Math.min(.75, (G[i].dai || 0) / 45)) * 3)); tienV[i] += (x - tienV[i]) * ep; } for (let i = 0; i < N * 3; i++) { const x = dich[i] + (re === (i / 3 | 0) && S.chon !== re ? .06 : 0); mau[i] += (x - mau[i]) * em; }
      let dy = 0, yn = .35; for (const q of TC) { q.v += (Math.max(0, q.f(s)) / S.DV - q.v) * ep; if (q.n.h) { q.y = Math.max(.06 + (dy + q.v / 2) / 10 * CA.XU, yn); yn = q.y + (doc() ? 5.8 : 3.1); } dy += q.v; }
      if (dem % 6 === 0 || ban) TC.forEach((q, i) => { const x = q.f(s), ten = i === 2 ? S.conTen : doc() ? q.ngan : q.ten; q.n.dat(i < 2 && !x ? '' : `<b>${tr(x)}</b>${ten}${s.tien && !doc() && (S.coPhi || S.coVon) ? ', ' + Math.round(x / s.tien * 100) + '%' : ''}`); });
      const em2 = yen ? 1 : 1 - Math.exp(-d * nhip); let di = 0; for (const k in mq) { const x = (md[k] - mq[k]) * em2; mq[k] += x; di += Math.abs(x); } if (moc && !ngon.size && dem % 3 === 0) { const r = CA.tinh(moc[0], moc[1]); if (r !== re) { re = r; ban = true; E.style.cursor = re >= 0 ? 'pointer' : 'grab'; } }
      CA.may(mq); if (di > 1e-4 || ban || S.phat || dem % 15 === 0) { datNhan(); ban = false; }
      CA.ve({ t: tAnh, T: S.kim, ch: S.chon, mo: nv.mo, tien: tienV, mau, cao: nv.cao, quang: Math.max(0, (nv.cao - .3) / .7) * (LG[S.lang].dat ? 0 : 1), so: dy / 10, ng: [TC[0].v, TC[0].v + TC[1].v], ph: Math.max(.42, Math.min(1.2, mq.d / F / 62)), ho, xa: mq.d * 1.05, nd: S.DS.length > 1 ? 1 : 0 });
    }
    const batVong = () => { clearTimeout(mat); mat = 0; if (!dangVong && goc.isConnected && W) { dangVong = true; truoc = performance.now(); requestAnimationFrame(vong); } };
    const theo = new ResizeObserver(() => { const w0 = W; Q.kim._w = 0; co(); if (!W) return; batVong(); clearTimeout(hen); hen = setTimeout(() => { hien(); if (!w0) { Object.assign(mq, doc() ? { d: 130 * F, p: .1 } : { d: 100 * F }); toan(); E.style.opacity = 1; } else if (S.chon < 0 && Math.abs(W - w0) > 60) toan(); }, w0 ? 150 : 0); }); theo.observe(goc);
    function boSan() { mat = 0; if (goc.isConnected || SAN?.goc !== goc) return; theo.disconnect(); CA.huy(); SAN = null; } // quá một phút không ai xem
    E.addEventListener('webglcontextlost', e => { e.preventDefault(); if (SAN?.goc !== goc) return; SAN = null; W = 0; theo.disconnect(); if (goc.isConnected) { doiTab('bang'); App.toast('Bản đồ 3D vừa bị máy tắt, đã chuyển sang Bảng số', 'loi'); } });

    let nhanKho = [];
    function nap() { // số mới: đổi cỡ tòa nhà cho vừa, đặt lại kho
      const T = tinhSo(0, S.HET, false); S.DV = tron(Math.max(T.c.tien, 1) / 600 < 1e5 ? 1e5 : T.c.tien / 600); G.forEach(g => g.nha = Math.ceil(T.m[g.i].tien / S.DV));
      CA.nap({ khos: S.DS.map(x => [x.kho.kd, x.kho.vd]), mau: S.DS.length > 1 ? S.DS.map((_, i) => rgb(MAU[i])) : [TRANG] });
      nhanKho.forEach(n => n.e.remove()); nhan = nhan.filter(n => !nhanKho.includes(n)); const da1 = new Map(); S.DS.forEach((x, i) => { if (x.kho.khai) { const k = x.kho.kd + ',' + x.kho.vd; da1.set(k, [i, [...(da1.get(k)?.[1] || []), x.kho.ten]]); } }); nhanKho = [...da1.values()].map(([i, t]) => tao('div', 'bd-kho', () => V2(CA.KHO[i], .62), 1.9e15, esc([...new Set(t)].join(', '))));
      nutChay(S.phat); tu0 = 1; den0 = 0; ban = true; hien();
    }
    const san = { goc, nap, dung, doiLoc() { if (S.phat) { chay.dat(); chay.toi(S.kim); } nap(); }, tt: () => ({ kim: S.kim, soXe, cham, chat, don: dangChay.length, mq }) };
    nap(); return san;
  }

  /* Cho bộ kiểm đối chiếu số trên màn với máy chủ */
  window.BanDo3D.kiem = () => { const K = giua(tinhSo(S.a, S.b)), q = c => [c.giao, c.hoan, c.tien, c.phi, c.von, Math.round(c.h)]; return { chung: q(K.c), duAn: K.d.map(q), chuaRo: q(K.m[N]), san: SAN?.tt() }; };
})();
