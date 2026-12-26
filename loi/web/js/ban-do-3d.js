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
  const cao = (s, muc) => s.hoan >= 5 && s.giao + s.hoan >= IT && duoiTin(s.hoan, s.hoan + s.giao) > muc; // hoàn cao hơn hẳn, từ 5 đơn hoàn mới kết luận
  const CHUA = '<i class="bd-chua">chưa có</i>', IT = 30, IT_GIO = 20; // dưới chừng này đơn thì không so tỷ lệ, giờ giao giữa các tỉnh
  const LG = {
    tien: { ten: 'Tiền thu từ đơn đã giao', m: '#ffc861', v: s => s.tien, s: s => tr(s.tien), to: s => s.tien >= 1e9 ? `${vn(s.tien / 1e9, 2)}<i>tỷ đồng</i>` : `${vn(s.tien / 1e6, 1)}<i>triệu đồng</i>`, du: s => s.giao + s.hoan > 0 },
    hoan: { ten: 'Tỷ lệ hoàn', m: '#ff7560', dat: [.60, .20, .15], v: ty, s: s => pt(ty(s)), to: s => s.giao + s.hoan ? pt(ty(s)) : CHUA, du: s => s.giao + s.hoan >= IT },
    gio: { ten: 'Từ lúc gửi tới lúc giao', m: '#8db8ff', dat: [.22, .38, .70], v: s => s.h, s: s => Math.round(s.h) + ' giờ', to: s => s.h ? `${Math.round(s.h)}<i>giờ</i>` : CHUA, du: s => s.g.length >= IT_GIO },
  };

  LG.tien.ss = (s, t) => t.tien ? [(s.tien - t.tien) / t.tien, v => pt(Math.abs(v)), 1] : null; // [chênh, cách ghi, tăng là tốt hay xấu]
  LG.hoan.ss = (s, t) => t.giao + t.hoan >= IT && s.giao + s.hoan >= IT ? [ty(s) - ty(t), v => vn(Math.abs(v) * 100, 0, 1) + ' điểm', -1] : null;
  LG.gio.ss = (s, t) => s.g.length >= IT_GIO && t.g.length >= IT_GIO ? [s.h - t.h, v => Math.round(Math.abs(v)) + ' giờ', -1] : null;

  /* Mọi thứ đang xem. Số của kỳ và bộ lọc nằm ở đây, sân khấu 3D chỉ đọc */
  const S = { tab: 'ban-do', lang: 'tien', chon: -1, ld: -1, lk: '', lh: '', a: 0, b: 24, kim: 0, phat: false, toc: 1, xem: 't', TR: null, O: [], DS: [], ND: 1, HET: 24, DV: 1e6, K: null, cot: 3, xuoi: false };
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
  /* Xếp theo kênh hay hãng: bỏ qua đúng bộ lọc của chiều đang xếp, để vẫn thấy các lựa chọn còn lại */
  const CHIEU = { d: ['Dự án'], t: ['Tỉnh', 'p'], k: ['Kênh', 'k', 'lk'], h: ['Hãng', 'h', 'lh'] };
  function nhom(c) {
    const [, o1, l1] = CHIEU[c], M = new Map(), den = S.phat ? S.kim : S.b;
    for (let i = dauE(S.a), n = dauE(den); i < n; i++) { const o = S.XEP[i]; if ((S.ld >= 0 && o.da !== S.ld) || (S.chon >= 0 && o.p !== S.chon) || (l1 === 'lk' ? S.lh !== '' && o.h !== S.lh : S.lk !== '' && o.k !== S.lk)) continue; let s = M.get(o[o1]); if (!s) M.set(o[o1], s = moi()); them(s, o, true); }
    for (const s of M.values()) s.h = tv(s.g); return [...M].map(([ten, s]) => ({ ten, s }));
  }
  /* Kỳ trước cùng số ngày. Dự án nào đang có đơn mà kỳ trước chưa có số thì không so, tránh hiểu nhầm là tăng */
  const cungKy = () => !S.phat && S.a === 0 && S.b === S.HET;
  function soTruoc() {
    if (!S.TR || !cungKy()) return null; const s = moi(), co = S.DS.map(() => 0), nay = S.DS.map(() => 0);
    for (const o of S.TR) if (o.st < 2) { co[o.da]++; if (loc(o) && (S.chon < 0 || o.p === S.chon)) them(s, o, true); } for (const o of S.XEP) nay[o.da]++;
    if (S.DS.some((_, i) => (S.ld < 0 || S.ld === i) && nay[i] && co[i] < 20)) return null; s.h = tv(s.g); return s;
  }
  const ngay = d => { const x = congNgay(S.tu, d); return +x.slice(8) + '/' + +x.slice(5, 7); };
  const tamNgay = () => S.phat ? `${ngay(S.a / 24)} đến ${ngay(Math.min(S.ND - 1, Math.floor(S.kim / 24)))}` : S.a === 0 && S.b === S.HET ? ky.chu(S.tu, S.den) : S.b - S.a <= 24 ? 'ngày ' + ngay(S.a / 24) : `${ngay(S.a / 24)} đến ${ngay(S.b / 24 - 1)}`;
  const tenNoi = () => S.ld >= 0 ? S.DS[S.ld].ten : S.DS.length > 1 ? 'Mọi dự án' : S.DS[0]?.ten || '';

  function thanhDon(x, da, nhan) {
    const c = x.cot; for (let i = 0; i < c.e.length; i++) {
      const e = c.e[i], st = c.s[i], s = st === 2 ? e : e - c.d[i], k = x.kenh[c.k[i]];
      nhan({ da, p: c.t[i], st, s, e: st === 2 ? s + 60 : e, q: c.v[i] < 0 ? (s + e) / 2 : e - c.v[i], tien: c.tien[i], phi: c.phi[i], von: c.von ? c.von[i] : -1, g: c.g[i], k: S.DS.length > 1 ? k.replace(/ Ads$/, '') : k, h: x.hang[c.h[i]], r: rd(i, 1) });
    }
  }
  /* Dữ liệu từ máy chủ, dạng cột, thành từng đơn. Nhiều dự án thì kênh, hãng trùng tên gộp làm một */
  function doc(d) {
    S.tu = d.tu; S.den = d.den; S.ND = soNgay(d.tu, d.den) + 1; S.HET = S.ND * 24; S.DS = d.ds.filter(x => x.cot).slice(0, 8); S.hong = d.ds.filter(x => !x.cot);
    S.O = []; const kenh = new Map(), hang = new Map(), them = (m, t) => m.set(t, (m.get(t) || 0) + 1);
    S.DS.forEach((x, da) => thanhDon(x, da, o => { them(kenh, o.k); them(hang, o.h); S.O.push(o); }));
    S.XEP = S.O.filter(o => o.st < 2).sort((x, y) => x.e - y.e); S.DI = S.O.filter(o => o.st === 2);
    const ds = m => [...m].sort((x, y) => y[1] - x[1]).map(x => x[0]); S.kenh = ds(kenh); S.hang = ds(hang);
    if (!S.kenh.includes(S.lk)) S.lk = ''; if (!S.hang.includes(S.lh)) S.lh = ''; if (S.ld >= S.DS.length) S.ld = -1;
    if (S.DS.length < 2 && S.xem === 'd') S.xem = 't'; else if (S.DS.length > 1 && !S.daMo) S.xem = 'd'; S.daMo = true; S.TR = null; S.a = 0; S.b = S.HET; S.kim = Math.max(0, S.ND - 14) * 24 + 8; S.phat = false;
  }
  /* Phí, giá vốn thiếu quá một phần năm số đơn thì coi là chưa có, không trừ nửa vời */
  function xetDu() {
    let n = 0, p = 0, v = 0; for (const o of S.XEP) if (!o.st && loc(o)) { n++; p += o.phi < 0; v += o.von < 0; }
    S.coPhi = n > 0 && p / n <= .2; S.coVon = n > 0 && v / n <= .2;
    S.conTen = S.coPhi && S.coVon ? 'Còn lại trước quảng cáo' : S.coPhi ? 'Sau phí vận chuyển' : S.coVon ? 'Sau giá vốn' : 'Tiền đã thu';
  }

  // ---------- Hãng vận chuyển: màu và tên viết trên thùng xe ----------
  const HANG = [[/j\s*&\s*t/i, 'J&T', '#e60012', '#fff'], [/viettel|vtp/i, 'viettel post', '#fff', '#ee0033'], [/ghtk|tiết kiệm/i, 'GHTK', '#069255', '#fff'], [/ghn|giao hàng nhanh/i, 'GHN', '#f26522', '#fff'], [/spx|shopee/i, 'SPX', '#ee4d2d', '#fff'], [/vnpost|vietnam post|bưu điện|ems/i, 'VNPost', '#fcb71e', '#0b4a8f'], [/ninja/i, 'ninja van', '#c2002f', '#fff'], [/best/i, 'BEST', '#0a4da2', '#fff']];
  // Logo thật của hãng (ảnh người dùng gửi), nền trắng, tỷ lệ 719:278
  const LOGO = { 'viettel post': 'data:image/png;base64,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' }, logoXe = (h, x, y, w) => h && LOGO[h[1]] ? `<image class="c" href="${LOGO[h[1]]}" x="${x}" y="${y}" width="${w}" height="${(w * 278 / 719).toFixed(2)}"/>` : '';
  const hangCua = t => HANG.find(h => h[0].test(t)), chuaHang = t => !t || /^chưa/i.test(t);
  function xeTai(ten) {
    const h = hangCua(ten), chu = h ? h[1] : chuaHang(ten) ? '' : ten.slice(0, 9), nen = h ? h[2] : '#f4f1ea', mau = h ? h[3] : '#1b3a6b', d = chu.split(' '), co = d.length > 1 ? 8.6 : chu.length > 6 ? 7 : chu.length > 4 ? 9 : chu.length > 3 ? 11 : 14;
    return `<svg viewBox="0 0 58 32" aria-hidden="true"><ellipse cx="29" cy="30" rx="25" ry="2" fill="#04101a" opacity=".45"/><g class="x"><rect x="1" y="2" width="38" height="22" rx="3" fill="${nen}" stroke="#0b1c2b" stroke-width="1"/><path class="dau-xe" d="M40 8h8.500a3 3 0 0 1 2.600 1.500l4.300 6.500a4 4 0 0 1 .6 2.200V22a2 2 0 0 1-2 2H40z" stroke="#0b1c2b" stroke-width="1"/><path d="M43 11h5l3.600 5.500H43z" fill="#bfe9f7"/><rect x="54" y="18" width="2" height="3" rx="1" fill="#fff3b0"/><g fill="#0b1c2b"><circle cx="11" cy="25.500" r="5"/><circle cx="46" cy="25.500" r="5"/></g><g fill="#c9d5dd"><circle cx="11" cy="25.500" r="2"/><circle cx="46" cy="25.500" r="2"/></g></g><g class="c" fill="${mau}" font-weight="800" text-anchor="middle" font-size="${co}">${logoXe(h, 3.5, 6.6, 33) || (chu ? d.map((q, i) => `<text x="20" y="${d.length > 1 ? 11.500 + i * 8.500 : 13 + co * .36}">${esc(q)}</text>`).join('') : '<path d="M14 8.500l6-2.500 6 2.500v8l-6 2.500-6-2.500zM14 8.500l6 2.500 6-2.500M20 11v8" fill="none" stroke="#9a7431" stroke-width="1.500" stroke-linejoin="round"/>')}</g></svg>`;
  }
  function xeTren(ten) { // nhìn từ trên xuống, đầu xe quay sang phải
    const h = hangCua(ten), chu = h ? h[1].split(' ')[0] : chuaHang(ten) ? '' : ten.slice(0, 7);
    return `<svg viewBox="0 0 46 18" aria-hidden="true"><rect x="2" y="3" width="43" height="14" rx="4" fill="#04101a" opacity=".4"/><rect x="32" y="2.500" width="12" height="13" rx="3.500" class="dau-xe"/><path d="M38 4.200q3 .3 3 4.800t-3 4.800z" fill="#17324a"/><rect x="1" y="1.500" width="30.500" height="15" rx="2" fill="${h ? h[2] : '#f4f1ea'}"/><path d="M2.500 2.600h27.500" stroke="#fff" stroke-opacity=".45"/>${h && h[2] === '#fff' ? `<path d="M1.500 2.700h29.500M1.500 15.300h29.500" stroke="${h[3]}" stroke-width="1.500"/>` : ''}${logoXe(h, 2.7, 3.8, 27) || `<text class="c" x="16.200" y="${(9 + (chu.length > 5 ? 2.6 : 3.4)).toFixed(1)}" fill="${h ? h[3] : '#1b3a6b'}" font-weight="800" text-anchor="middle" font-size="${chu.length > 5 ? 8.6 : chu.length > 3 ? 8.8 : 10}"${chu.length > 5 ? ' textLength="26.500" lengthAdjust="spacingAndGlyphs"' : ''}>${esc(chu)}</text>`}</svg>`;
  }
  const HINH3 = { tien: '<circle cx="12" cy="12" r="9"/><path d="M14.500 7v8M11 9h5M14.500 12.500a2.500 2.500 0 1 0-5 0 2.500 2.500 0 0 0 5 0M9 17.500h6"/>', hoan: '<path d="M8 5L4 9l4 4M4 9h10a5 5 0 0 1 0 10H9"/>', gio: '<path d="M2 6h11v10H2zM13 10h4l4 3.500V16h-8z"/><circle cx="6.500" cy="17.500" r="1.800"/><circle cx="17" cy="17.500" r="1.800"/>' };

  // ---------- Khung màn ----------
  window.BanDo3D = (host, d, x) => {
    X = x; el = host; doc(d); xetDu();
    const luc = S.DS.map(y => y.luc).sort()[0];
    ve(el, html`<div class="dau"><h1>Bản đồ giao hàng</h1>${luc ? html`<span class="mo nho-chu">Số lúc ${fmt.gio(luc)}</span>` : ''}</div>
      <div class="bd-gon"><button type="button" data-mo aria-haspopup="dialog"><span data-gk></span></button>${S.DS.length > 1 ? html`<button type="button" class="r" data-mo aria-haspopup="dialog"><span data-gd></span></button>` : ''}<button type="button" class="v" data-mo aria-haspopup="dialog" data-gl></button><button type="button" class="v" data-doi></button></div>
      <dialog class="bd-tam" aria-label="Bộ lọc"><header><b>Bộ lọc</b><button type="button" class="bd-dong" data-xong aria-label="Đóng">×</button></header>
      <div class="loc bd-loc"><b class="bd-nh">Cách xem</b><div class="tab" role="group" aria-label="Cách xem">${[['ban-do', 'Bản đồ'], ['bang', 'Bảng số'], ['nguon', 'Nguồn số']].map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${String(k === S.tab)}">${t}</button>`)}</div>
        <b class="bd-nh">Khoảng ngày</b><div class="tab" role="group" aria-label="Khoảng ngày">${NHANH.map(([k, t]) => html`<button type="button" data-ky="${k}" aria-pressed="${String(k === x.k)}">${t}</button>`)}</div>
        ${chon('ky', x.DS.filter(([k]) => !NHANH.some(y => y[0] === k)).map(([k, t]) => [k, k === 'chon' && x.k === k ? ky.chu(x.tu, x.den) : t]), NHANH.some(y => y[0] === x.k) ? '' : x.k, { rong: 'Kỳ khác', nhan: 'Kỳ khác' })}
        ${S.DS.length > 1 ? html`<b class="bd-nh">Dự án</b><div class="tab bd-da" role="group" aria-label="Dự án">${[[-1, 'Mọi dự án'], ...S.DS.map((y, i) => [i, y.ten])].map(([i, t]) => html`<button type="button" data-ld="${i}">${i < 0 ? '' : html`<i class="bd-cham" style="background:${MAU[i]}"></i>`}${t}</button>`)}</div>` : ''}
        <b class="bd-nh">Kênh và hãng vận chuyển</b><span class="bd-ch">${chon('lk', S.kenh, S.lk, { rong: 'Mọi kênh', nhan: 'Kênh' })}${chon('lh', S.hang, S.lh, { rong: 'Mọi hãng', nhan: 'Hãng vận chuyển' })}</span><span data-dang></span></div><footer><button type="button" class="nut" data-xoa>Bỏ lọc</button><button type="button" class="nut chinh" data-xong>Xem kết quả</button></footer></dialog>
      ${S.hong.length ? html`<p class="nhac vang bd-nhac">${icon('canh')}<span>Chưa lấy được số của ${S.hong.map(y => y.ten).join(', ')}. Số dưới đây chưa gồm dự án này.</span></p>` : ''}
      <div data-noi></div>`);
    on(el, 'click', '[data-tab]', b => doiTab(b.dataset.tab));
    // Điện thoại: một hàng gọn, bấm vào thì chính khối bộ lọc của máy tính trượt lên từ dưới
    const tam = $('.bd-tam', el); on(el, 'click', '[data-mo]', () => tam.showModal()); on(el, 'click', '[data-xong]', () => tam.close()); tam.addEventListener('click', e => { if (e.target === tam) tam.close(); }); matchMedia('(max-width: 860px)').addEventListener('change', () => tam.close());
    on(el, 'click', '[data-doi]', () => doiTab(S.tab === 'ban-do' ? 'bang' : 'ban-do')); on(el, 'click', '[data-xoa]', () => { S.lk = S.lh = ''; S.ld = -1; doiLoc(); });
    on(el, 'change', '.bd-loc select', s => {
      if (s.name === 'ky') { const v = s.value; s.value = NHANH.some(y => y[0] === X.k) ? '' : X.k; return v && X.doiKy(v); }
      S[s.name] = s.value; doiLoc();
    });
    on(el, 'click', '[data-ky]', b => X.doiKy(b.dataset.ky)); on(el, 'click', '[data-ld]', b => { S.ld = +b.dataset.ld; doiLoc(); }); on(el, 'click', '[data-bl]', b => { S[b.dataset.bl] = ''; doiLoc(); });
    const luot = S.O; x.kyTruoc().then(t => { if (!t || S.O !== luot) return; const T = []; t.ds.forEach(y => { const i = S.DS.findIndex(z => z.ma === y.ma); if (i >= 0 && y.cot) thanhDon(y, i, o => T.push(o)); }); S.TR = T; if (SAN && el?.contains(SAN.goc)) SAN.hien(); });
    if (SAN) SAN.nap(); // đang có sân khấu thì chỉ đổi số
    noi();
  };
  function doiTab(k) { S.tab = k; $$('[data-tab]', el).forEach(y => y.setAttribute('aria-pressed', String(y.dataset.tab === k))); noi(); }
  const NHANH = [['7', '7 ngày'], ['thang', 'Tháng này'], ['90', '90 ngày']];
  /* Bộ lọc đang bật hiện thành thẻ có dấu nhân, bấm là bỏ */
  const HINH = { loc: 'M4 6h16M7 12h10M10 18h4', bang: 'M4 5h16v14H4zM4 10h16M10 10v9', ban: 'M9 4L3 6.500v13.500l6-2.500 6 2.500 6-2.500V4l-6 2.500zM9 4v13.500M15 6.500v13.500' }, hinhNut = (k, t) => `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${HINH[k]}"/></svg>${t || ''}`;
  function veGon() {
    const n = (S.lk !== '') + (S.lh !== ''), gd = $('[data-gd]', el), gl = $('[data-gl]', el), doi = $('[data-doi]', el); $('[data-gk]', el).textContent = (NHANH.find(y => y[0] === X.k) || [0, X.k === 'chon' ? ky.chu(X.tu, X.den) : X.DS.find(y => y[0] === X.k)[1]])[1];
    if (gd) gd.innerHTML = S.ld < 0 ? 'Mọi dự án' : `<i class="bd-cham" style="background:${MAU[S.ld]}"></i>${esc(S.DS[S.ld].ten)}`;
    gl.innerHTML = hinhNut('loc', n ? `<em>${n}</em>` : ''); gl.setAttribute('aria-label', n ? `Bộ lọc, đang bật ${n}` : 'Bộ lọc'); const b = S.tab === 'ban-do'; doi.innerHTML = hinhNut(b ? 'bang' : 'ban'); doi.setAttribute('aria-label', b ? 'Xem bảng số' : 'Xem bản đồ');
  }
  function veLoc() {
    veGon();
    $$('[data-ld]', el).forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.ld === S.ld))); $('.bd-ch', el).classList.toggle('hien', S.tab === 'bang'); for (const n of ['lk', 'lh']) $(`[name=${n}]`, el).value = S[n];
    ve($('[data-dang]', el), html`${['lk', 'lh'].filter(n => S[n] !== '').map(n => html`<button type="button" class="bd-the" data-bl="${n}" aria-label="Bỏ lọc ${S[n]}">${n === 'lk' ? 'Kênh' : 'Hãng'}: ${S[n]}<b aria-hidden="true">×</b></button>`)}`);
  }
  function doiLoc() { xetDu(); veLoc(); if (SAN && el.contains(SAN.goc)) SAN.doiLoc(); else noi(); }
  function noi() {
    if (S.DS.length) veLoc();
    const h = $('[data-noi]', el); if (!S.DS.length) return ve(h, html`<div class="khoi">${trong('Chưa có dự án nào để xem', 'Nhờ Chủ hệ thống cho bạn vào dự án.')}</div>`);
    if (S.tab === 'ban-do') { SAN ||= dungSan(); if (SAN) return h.replaceChildren(SAN.goc); ve(h, html`<p class="nhac vang bd-nhac">${icon('canh')}<span>Máy này chưa vẽ được bản đồ 3D, bảng dưới đây có đủ số.</span></p><div></div>`); return bang(h.lastElementChild); }
    SAN?.dung(); if (S.tab === 'bang') bang(h); else nguon(h);
  }

  // ---------- Bảng số ----------
  function bang(h) {
    const c0 = S.xem === 'd' ? 't' : S.xem, K = giua(tinhSo(S.a, S.b)), COT = [[c0 === 't' ? 'Tỉnh, thành' : c0 === 'k' ? 'Kênh bán' : 'Hãng vận chuyển', g => g.ten], ['Giao xong', (g, s) => s.giao, so], ['Hoàn', (g, s) => s.hoan, so], ['Tiền thu', (g, s) => s.tien, so], ['Tỷ lệ hoàn', (g, s) => ty(s), pt], ['Giờ giao', (g, s) => s.h, v => v ? so(v) : '–'],
      ...(S.coPhi ? [['Phí vận chuyển', (g, s) => s.phi, so]] : []), ...(S.coVon ? [['Giá vốn', (g, s) => s.von, so]] : []), ...(S.coPhi || S.coVon ? [[S.conTen, (g, s) => con(s), so]] : [])];
    if (S.cot >= COT.length) S.cot = 3;
    const dong = (g, s) => COT.map((c, i) => html`<td class="${i ? 'phai-chu so' : 'dau-the'}" data-nhan="${c[0]}">${c[2] ? c[2](c[1](g, s)) : c[1](g, s)}</td>`), dau = (t0, nut) => html`<thead><tr>${COT.map((c, i) => html`<th class="${i ? 'phai-chu' : ''}" ${nut && i === S.cot ? new An(`aria-sort="${S.xuoi ? 'ascending' : 'descending'}"`) : ''}>${nut ? html`<button type="button" class="bd-xep" data-xep="${i}">${c[0]}${i === S.cot ? (S.xuoi ? ' ↑' : ' ↓') : ''}</button>` : i ? c[0] : t0}</th>`)}</tr></thead>`;
    const NH = c0 === 't' ? [] : (() => { const g = S.chon; S.chon = -1; const x = nhom(c0).filter(y => c0 === 'k' ? S.lk === '' || y.ten === S.lk : S.lh === '' || y.ten === S.lh); S.chon = g; return x; })();
    const hang = () => { const f = COT[S.cot][1]; return (c0 === 't' ? [...G, { ten: 'Chưa rõ tỉnh', i: N }].map(g => ({ ten: g.ten, s: K.m[g.i] })) : NH).filter(g => g.s.giao + g.s.hoan).sort((p, q) => { const u = f(p, p.s), v = f(q, q.s); return (typeof u === 'string' ? v.localeCompare(u, 'vi') : v - u) * (S.xuoi ? -1 : 1); }); };
    ve(h, html`<div class="loc bd-loc"><div class="tab" role="group" aria-label="Xếp theo">${Object.entries(CHIEU).slice(1).map(([k, t]) => html`<button type="button" data-chieu="${k}" aria-pressed="${String(k === c0)}">Theo ${t[0].toLowerCase()}</button>`)}</div><span class="mo nho-chu">${tamNgay()}, ${tenNoi()}. Tính theo ngày đơn kết thúc.</span></div>
      ${S.DS.length > 1 && S.ld < 0 ? html`<div class="bang the bd-bang"><table>${dau('Dự án')}<tbody>${S.DS.map((x, i) => html`<tr>${dong(x, K.d[i])}</tr>`)}</tbody></table></div>` : ''}<div class="bang the bd-bang" data-bang></div>`);
    $$('[data-chieu]', h).forEach(n => n.onclick = () => { S.xem = n.dataset.chieu; bang(h); });
    const b = $('[data-bang]', h); if (!K.c.giao && !K.c.hoan) return ve(b, trong('Không có đơn nào kết thúc trong khoảng này', 'Chọn khoảng ngày dài hơn hoặc bỏ bớt bộ lọc.'));
    const doi = App.chiaTrang(b, hang(), ds => html`<table>${dau('', true)}<tbody><tr class="bd-tong">${dong({ ten: 'Tổng' }, K.c)}</tr>${ds.map(g => html`<tr>${dong(g, g.s)}</tr>`)}</tbody></table>`);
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
      <section class="khoi bd-nguon"><h2>Cách tính</h2><dl>${[['Tiền thu', 'Tổng tiền của đơn đã giao xong, sau giảm giá. Chưa phải tiền hãng đã chuyển về tài khoản.'], ['Tỷ lệ hoàn', 'Đơn hoàn chia cho đơn giao xong cộng đơn hoàn, theo ngày đơn kết thúc.'], ['Giờ giao', 'Từ lúc gửi hàng tới lúc giao xong, lấy mốc giữa: một nửa số đơn nhanh hơn, một nửa chậm hơn.'], ['Phí vận chuyển, giá vốn', 'Chỉ hiện khi ít nhất 80% đơn đã giao có số. Phí gồm cả đơn hoàn; giá vốn là giá nhập đang ghi trong CRM nhân số lượng.'], ['Còn lại', 'Tiền thu trừ giá vốn và phí vận chuyển. Chưa trừ quảng cáo, lương, kho.'], ['Tỉnh', '34 tỉnh, thành từ 1/7/2025. Địa chỉ kiểu cũ được gộp về tỉnh mới.'], ['Phần minh họa', 'Đường xe chạy, đồng tiền bay về chồng xu (chỉ vẽ một phần số đơn cho đỡ rối), vị trí thành phố trong tỉnh, chiều cao từng tòa nhà. Đơn hoàn không ghi giờ quay đầu thì cho quay ở giữa quãng.']].map(([a, b]) => html`<dt>${a}</dt><dd>${b}</dd>`)}</dl></section>`);
    on(h, 'click', '[data-kho]', b => X.khaiKho(S.DS[b.dataset.kho].kho));
  }

  // ---------- Sân khấu 3D ----------
  function dungSan() {
    const goc = document.createElement('div'); goc.className = 'bd-san';
    ve(goc, html`<canvas tabindex="0" role="img" aria-label="Bản đồ Việt Nam 3D, thành phố ở mỗi tỉnh lớn nhỏ theo tiền đã giao. Số đầy đủ ở mục Bảng số."></canvas><div data-i="xe" aria-hidden="true"></div><div data-i="nhan"></div>
      <section class="bd-trai" data-i="trai"><div class="bd-noi" data-i="noi"></div><div class="bd-so3" data-i="so3">${Object.entries(LG).map(([k, l]) => html`<button type="button" class="bd-so" data-l="${k}" style="--m:${l.m}"><span>${new An(`<svg class="bd-ic" viewBox="0 0 24 24" aria-hidden="true">${HINH3[k]}</svg>`)}${l.ten}</span><b></b><em></em></button>`)}</div><p class="bd-y" data-i="y" aria-live="polite"></p><div class="bd-canh" data-i="canh"></div><div class="bd-chieu" data-i="chieu" role="group" aria-label="Xếp hạng theo">${Object.entries(CHIEU).map(([k, t]) => html`<button type="button" data-x="${k}">${t[0]}</button>`)}</div><div class="bd-ds" data-i="ds"></div></section>
      <nav class="bd-phai" data-i="phai"><button type="button" class="bd-v" data-i="tin">Điểm tin</button><button type="button" class="bd-v bd-gif" data-i="gif" title="Tải màn đang xem thành ảnh động 4 giây"><span>Xuất </span>GIF</button><button type="button" class="bd-v" data-i="giua" hidden>Về toàn cảnh</button><button type="button" class="bd-v bd-to bd-pz" data-pz=".72" aria-label="Phóng to" title="Phóng to"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 3v10M3 8h10"/></svg></button><button type="button" class="bd-v bd-to bd-pz" data-pz="1.39" aria-label="Thu nhỏ" title="Thu nhỏ"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h10"/></svg></button>${goc.requestFullscreen ? html`<button type="button" class="bd-v bd-to" data-i="to" aria-label="Toàn màn hình" title="Toàn màn hình"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4"/></svg></button>` : ''}</nav><p class="bd-meo" aria-hidden="true">Kéo để di chuyển, lăn để phóng, giữ chuột phải kéo để xoay</p>
      <footer class="bd-duoi" data-i="duoi"><div class="bd-chu" data-i="chu"></div><button type="button" class="bd-chay" data-i="chay"></button><button type="button" class="bd-v bd-nhanh" data-i="nhanh" aria-label="Tốc độ phát">1x</button><div class="bd-truc" data-i="truc" role="slider" tabindex="0" aria-label="Khoảng ngày" aria-valuemin="0"><div data-i="cot"></div><div class="bd-kim" data-i="kim"><span></span></div><div class="bd-mach" data-i="mach"></div></div><button type="button" class="bd-v" data-i="ca">Cả kỳ</button></footer>`);
    const Q = {}; $$('[data-i]', goc).forEach(e => Q[e.dataset.i] = e); const E = $('canvas', goc);
    let CA; try { CA = BanDoCanh(E, G, DIA.topo, THUOC, kh, DIA.doi, BanDoAnh); } catch (x) { console.error(x); } if (!CA) return null;
    let W = 0, H = 0, L = { left: 0, top: 0 }; const doc = () => W <= 700; // mọi số đo theo khung chứa, không theo cửa sổ
    const mau = new Float32Array((N + 1) * 4), dich = new Float32Array((N + 1) * 4), tienV = new Float32Array(N + 1); tienV[N] = 1; // mau: màu phủ lên từng tỉnh và độ đậm
    const TC = [['Giá vốn hàng', '#80adff', s => S.coVon ? s.von : 0, 'Giá vốn'], ['Phí vận chuyển', '#ff9452', s => S.coPhi ? s.phi : 0, 'Phí ship'], ['', '#54dba0', con, '']].map(([ten, m, f, ngan]) => ({ ten, m, f, ngan, v: 0 }));
    let ban = true, re = -1, soXe = 0, theoNgay = [];

    // Nhãn trên bản đồ
    let nhan = []; const tao = (the, lop, p, uu, h) => { const e = document.createElement(the); e.className = lop; if (the === 'button') e.type = 'button'; Q.nhan.append(e); const n = { e, p, uu, dat(t) { if (t !== n.h) { e.innerHTML = n.h = t; n.W = 0; } } }; n.dat(h || ''); nhan.push(n); return n; }, V2 = (p, y) => [p[0], y, p[1]];
    TC.forEach(t => { t.n = tao('div', 'bd-doan', () => [CA.HX[0] + (doc() ? -1.3 : 1.15), t.y || 0, CA.HX[1]], 2e15); t.n.e.style.setProperty('--m', t.m); t.n.canh = 1; });
    CA.DAO.forEach(([t, p]) => tao('div', 'bd-dao', () => [p.reduce((s, q) => s + q[0], 0) / p.length, .2, Math.min(...p.map(q => q[1])) - .45], 1.8e15, t));
    G.forEach(g => { g.n = tao('button', 'bd-t', () => V2(g.w, CA.CAO + (g.y || 0) + (g.cao || 0) * (nv.cao || 1) + .08), 0); g.n.e.onclick = () => bam(g.i); });

    // Dòng thứ hai của nhãn: tỷ lệ hoàn, đang xem tỷ lệ hoàn thì là tiền thu. Chưa đủ đơn thì nói rõ chứ không đưa số dễ hiểu nhầm
    const phu = x => S.lang === 'hoan' ? `<small>Thu ${tr(x.tien)}</small>` : !(x.giao + x.hoan) ? '' : LG.hoan.du(x) ? `<small class="${cao(x, ty(S.K.c)) ? 'cao' : ''}">Hoàn ${pt(ty(x))}</small>` : '<small>Hoàn: ít đơn</small>';

    // Bảng trái
    const so3 = c => { for (const b of Q.so3.children) { const n = b.children[1], t = LG[b.dataset.l].to(c); if (n._h !== t) n.innerHTML = n._h = t; } };
    function so3Truoc(c) { const t = soTruoc(); for (const b of Q.so3.children) { const n = b.lastElementChild, r = t && LG[b.dataset.l].ss(c, t), chu = r && r[1](r[0]), dung = !r || /^0( |%|$)/.test(chu); n.className = dung ? '' : r[0] * r[2] > 0 ? 'tot' : 'xau'; n.innerHTML = !r ? '' : dung ? 'bằng kỳ trước' : `${r[0] > 0 ? '▲ tăng' : '▼ giảm'} ${chu}<i> so với kỳ trước</i>`; } }
    /* Chỗ cần chú ý: tỉnh, kênh, hãng hoàn cao hơn hẳn mức chung (đã trừ chênh lệch do ít đơn). Bấm là tới thẳng chỗ đó */
    function canhBao() {
      const c = S.K.c, muc = ty(c); if (S.phat || S.chon >= 0 || c.hoan < 5) return [];
      const xet = (ten, s, d) => cao(s, muc) ? [{ ten, s, d }] : [], x = [...G.flatMap(g => xet(g.ten, S.K.m[g.i], 't:' + g.i)), ...(S.lk === '' ? nhom('k').flatMap(y => xet('Kênh ' + y.ten, y.s, 'k:' + y.ten)) : []), ...(S.lh === '' ? nhom('h').flatMap(y => xet('Hãng ' + y.ten, y.s, 'h:' + y.ten)) : [])];
      return x.sort((p, q) => (q.s.hoan - (q.s.hoan + q.s.giao) * muc) - (p.s.hoan - (p.s.hoan + p.s.giao) * muc)).slice(0, H < 720 ? 1 : 2); // xếp theo số đơn hoàn dư ra
    }
    on(goc, 'click', '[data-cb]', b => { const [c, ...v] = b.dataset.cb.split(':'), g = v.join(':'); S.lang = 'hoan'; if (c === 't') return bam(+g); S[CHIEU[c][2]] = g; doiLoc(); });
    on(Q.chieu, 'click', '[data-x]', b => { S.xem = b.dataset.x; hien(); });
    on(Q.so3, 'click', '[data-l]', b => { S.lang = b.dataset.l; hien(); });
    function yKien(x) { // x: các tỉnh đủ đơn, xếp từ cao xuống
      const { m, c } = S.K; if (!c.giao && !c.hoan) return 'Không có đơn nào kết thúc trong khoảng này.';
      if (S.lang === 'tien') { if (!c.tien || !x.length) return 'Chưa có đơn giao xong trong khoảng này.'; let h = `${x[0].ten}${x[1] ? ` và ${x[1].ten}` : ''} góp ${pt((m[x[0].i].tien + (x[1] ? m[x[1].i].tien : 0)) / c.tien)} tiền thu.`; if (!S.phat && S.b - S.a >= 28 * 24) { const s = tinhSo(S.b - 336, S.b, false).c.tien, t = tinhSo(S.b - 672, S.b - 336, false).c.tien; h += `<small>14 ngày cuối thu ${tr(s)}, 14 ngày trước đó ${tr(t)}.</small>`; } return h; }
      if (S.lang === 'hoan') { const g = x.filter(q => cao(m[q.i], ty(c))); return (!x.length ? `Chưa tỉnh nào đủ ${IT} đơn để so.` : g.length ? `${g.map(q => q.ten).join(', ')} hoàn cao hơn hẳn mức chung.` : 'Chưa tỉnh nào hoàn cao hẳn so với mức chung, chênh lệch có thể do ít đơn.') + (c.phiHoan ? `<small>${so(c.hoan)} đơn hoàn làm mất ${tr(c.phiHoan)} phí vận chuyển.</small>` : ''); }
      if (!c.g.length) return 'Đơn của kỳ này không ghi giờ gửi hàng nên chưa tính được giờ giao.';
      const v = f => m.flatMap((s, i) => i < N && f(G[i].w[1]) ? s.g : []), b = v(z => z < -8), n = v(z => z > 6.4); // trên vĩ tuyến 20, dưới 12,8
      return (b.length >= IT_GIO && n.length >= IT_GIO ? `Phía Bắc nhận hàng sau khoảng ${Math.round(tv(b))} giờ, phía Nam sau ${Math.round(tv(n))} giờ.` : `Một nửa số đơn tới tay khách trong ${Math.round(c.h)} giờ.`) + `<small>${c.g.length < c.giao * .8 ? `Chỉ ${so(c.g.length)} trong ${so(c.giao)} đơn có ghi giờ gửi.` : 'Lấy mốc giữa: một nửa số đơn nhanh hơn, một nửa chậm hơn.'}</small>`;
    }
    const vach = (nhan1, gt, w, m, them) => `<button type="button" class="bd-h" ${them} style="--w:${w * 100}%;--m:${m}"><span>${nhan1}</span><span>${gt}</span></button>`;
    function hien() {
      S.K = giua(S.phat ? chay.s : tinhSo(S.a, S.b)); ban = true; const K = S.K, l = LG[S.lang], s = S.chon < 0 ? K.c : K.m[S.chon]; goc.classList.toggle('mot', S.chon >= 0); Q.trai.style.setProperty('--m', l.m);
      ve(Q.noi, S.chon < 0 ? html`<b>${tenNoi()}</b><span>${tamNgay()}${(S.ld >= 0 ? S.DS[S.ld] : S.DS.length === 1 && S.DS[0])?.dem?.mau ? ', có đơn mẫu' : ''}</span>` : html`<button type="button" class="bd-v" data-bo>Toàn quốc</button><b>${G[S.chon].ten}</b>`);
      for (const b of Q.so3.children) b.setAttribute('aria-pressed', String(b.dataset.l === S.lang)); so3(s); so3Truoc(s);
      const T = G.map(g => K.m[g.i]), mx = Math.max(...T.map(x => l.du(x) ? l.v(x) : 0), 1e-9), mn = S.lang === 'gio' ? Math.min(...T.map(x => l.du(x) ? l.v(x) : 1e9)) : 0;
      G.forEach(g => { const x = K.m[g.i], o = l.du(x), f = l.dat && o ? Math.max(0, (l.v(x) - mn) / (mx - mn || 1)) : 0; dich.set(l.dat ? [...l.dat.map(v => v * 1.5), .18 + .72 * f] : [1, .85, .6, 0], g.i * 4);
        g.n.uu = S.chon >= 0 ? (S.chon === g.i ? 1 : 0) : o ? l.v(x) * (S.lang === 'tien' ? 1 : 1e6) + x.tien / 1e6 + .001 : 0; g.n.dat(`${g.ten}<b>${l.s(x)}</b>${phu(x)}`); g.n.e.classList.toggle('c', S.chon === g.i); });
      Q.canh.innerHTML = canhBao().map(x => `<button type="button" class="bd-cb" data-cb="${esc(x.d)}"><i aria-hidden="true">!</i><span>${esc(x.ten)} hoàn ${pt(ty(x.s))}</span></button>`).join(''); const xem = S.xem === 'd' && S.ld >= 0 ? 't' : S.xem; for (const b of Q.chieu.children) { b.setAttribute('aria-pressed', String(b.dataset.x === xem)); b.hidden = b.dataset.x === 'd' && (S.DS.length < 2 || S.ld >= 0); }
      if (S.chon < 0) {
        const hang = G.filter(g => l.du(K.m[g.i])).sort((p, q) => l.v(K.m[q.i]) - l.v(K.m[p.i])); Q.y.innerHTML = yKien(hang); const nhieu = xem === 'd', cho = Math.max(xem === 'h' ? 3 : 2, Math.min(7, Math.floor((H - 122 - Q.trai.offsetTop - Q.ds.offsetTop) / 34))), khac = xem === 't' ? null : nhieu ? [] : nhom(xem).filter(y => l.du(y.s)).sort((p, q) => l.v(q.s) - l.v(p.s)), mk = khac && Math.max(...khac.map(y => l.v(y.s)), 1e-9), da = nhieu ? S.DS.map((x, i) => [x, K.d[i], i]) : [], md = Math.max(...da.map(x => l.v(x[1])), 1e-9);
        Q.ds.innerHTML = da.map(([x, y, i]) => vach(`<i class="bd-cham" style="background:${MAU[i]}"></i>${esc(x.ten)}${x.dem.mau ? ' <em>đơn mẫu</em>' : ''}`, y.giao + y.hoan && (S.lang !== 'gio' || y.h) ? l.s(y) : 'chưa có', l.v(y) / md, MAU[i], `data-da="${i}"`)).join('') +
          (khac && !nhieu ? khac.slice(0, cho).map(y => vach((xem === 'h' && hangCua(y.ten) ? `<span class="bd-xm">${xeTai(y.ten)}</span>` : '') + esc(y.ten), `${S.lang === 'hoan' ? `<em>${y.s.hoan}/${y.s.hoan + y.s.giao} đơn</em> ` : ''}${l.s(y.s)}`, l.v(y.s) / mk, l.m, `data-loc="${esc(y.ten)}" aria-pressed="${S[CHIEU[xem][2]] === y.ten}"`)).join('') || '<p class="bd-it">Chưa đủ đơn để so.</p>' : '') + (khac ? [] : hang).slice(0, cho).map(g => vach(g.ten, `${S.lang === 'hoan' ? `<em>${K.m[g.i].hoan}/${K.m[g.i].hoan + K.m[g.i].giao} đơn</em> ` : ''}${l.s(K.m[g.i])}`, l.v(K.m[g.i]) / mx, l.m, `data-t="${g.i}"`)).join('');
      } else {
        const g = G[S.chon], cu = g.cu.slice(1).map(k => DIA.tenCu[k]).filter(t => t !== 'Thừa Thiên Huế'); Q.y.textContent = cu.length ? `Gồm cả ${cu.join(', ')} cũ.` : '';
        ve(Q.ds, [['Đơn giao xong', so(s.giao)], ['Đơn hoàn', so(s.hoan)], ['Tiền thu mỗi đơn', s.giao ? so(s.tien / s.giao) + 'đ' : '–'], S.coPhi && ['Phí vận chuyển mỗi đơn', s.giao + s.hoan ? so(s.phi / (s.giao + s.hoan)) + 'đ' : '–'], S.coVon && ['Giá vốn hàng', tr(s.von)], (S.coPhi || S.coVon) && [S.conTen, tr(con(s))]].filter(Boolean).map(r => html`<div class="bd-h" style="--w:0%"><em>${r[0]}</em><span>${r[1]}</span></div>`));
      }
      const xe = S.DS.length > 1 ? S.DS.map((x, i) => S.ld < 0 || S.ld === i ? html`<p><i style="background:${MAU[i]}"></i>Xe ${x.ten}</p>` : '') : html`<p><i style="background:#fff"></i>Xe: một đơn thật</p>`;
      const chu = html`<p><i style="background:#ffc861"></i>Tòa nhà: ${donVi(S.DV)} đồng đã giao</p>${xe}<p><i style="background:#ff7560"></i>Đơn hoàn quay về kho</p><p><i class="tr" style="background:#5fe0a8"></i>Đồng xu: ${donVi(S.DV * 5)}</p>${S.lang === 'tien' ? '' : html`<p><i style="background:${l.m}"></i>Đất đậm: ${S.lang === 'hoan' ? 'hoàn nhiều' : 'giao lâu'}</p>`}`.s;
      if (Q.chu._h !== chu) Q.chu.innerHTML = Q.chu._h = chu;
      if (!S.phat) veCot();
    }
    on(goc, 'click', '[data-bo]', () => bam(-1)); on(Q.ds, 'click', '[data-t]', b => bam(+b.dataset.t)); on(Q.ds, 'click', '[data-da]', b => { S.ld = +b.dataset.da; doiLoc(); }); on(Q.ds, 'click', '[data-loc]', b => { const n = CHIEU[S.xem][2]; S[n] = S[n] === b.dataset.loc ? '' : b.dataset.loc; doiLoc(); });

    // Trục ngày
    const tuan = () => S.ND <= 31 ? 1 : 7;
    function veCot() {
      theoNgay = Array.from({ length: S.ND }, () => [0, 0, 0]); for (const o of S.XEP) if (loc(o) && (S.chon < 0 || o.p === S.chon)) { const d = theoNgay[Math.floor(o.e / 24)]; if (d) { d[o.st]++; if (!o.st) d[2] += o.tien; } }
      const m = Math.max(...theoNgay.map(d => d[2]), 1), r = Math.max(...theoNgay.map(d => d[1]), 6), b0 = [1, 2, 7, 14, 28, 61].find(b => S.ND / b <= (doc() ? 5 : W < 1000 ? 8 : 13)) || 92;
      const cong1 = (f, y0) => { const P = theoNgay.map((d, i) => [i + .5, f(d)]); return `M0 ${y0}L0 ${P[0][1]}L${P[0].join(' ')}` + P.slice(1).map((p, i) => `C${P[i][0] + .5} ${P[i][1]} ${p[0] - .5} ${p[1]} ${p.join(' ')}`).join('') + `L${S.ND} ${P[P.length - 1][1]}L${S.ND} ${y0}Z`; }, d1 = cong1(d => 43 - d[2] / m * 40, 43), d2 = cong1(d => 45 + d[1] / r * 7, 45); // đi qua đúng số từng ngày
      Q.cot.innerHTML = `<svg viewBox="0 0 ${S.ND} 52" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="bd-g1" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#ffd27a"/><stop offset="1" stop-color="#ffc861" stop-opacity=".28"/></linearGradient><clipPath id="bd-c1"><rect x="${S.a / 24}" y="-4" width="${(S.b - S.a) / 24}" height="62"/></clipPath></defs><path d="${d1}${d2}" fill="#ffffff1f"/><g clip-path="url(#bd-c1)"><path d="${d1}" fill="url(#bd-g1)"/><path d="${d2}" fill="#ff8a76"/></g></svg>` + Array.from({ length: Math.ceil(S.ND / b0) }, (_, i) => i * b0).map(i => `<span class="n" style="left:${(i + .5) / S.ND * 100}%">${ngay(i)}</span>`).join('');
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
    const XA = () => doc() ? 108 : 75, nv = { cao: 1, mo: 0, len: yen ? 1 : 0 }, mq = { x: 1.4, z: 1.5, y: 0, p: 0, d: 95 }, mg = { ...mq }, md = { ...mq }; let nhip = 3, F = 1, chat = 1, hoat = 0;
    const quay = (x, z, y, p, d) => { Object.assign(md, { x, z, y, p, d: d * F }); nhip = 4.2; hoat = performance.now(); if (yen) { Object.assign(mg, md); Object.assign(mq, md); } }, toan = () => { Q.giua.hidden = true; quay(doc() ? 2.9 : 1.4, doc() ? 1.2 : 1.5, 0, 0, XA()); }; Q.giua.onclick = () => S.chon >= 0 ? bam(-1) : toan();
    /* Điểm tin: tự bay qua vài chỗ đáng xem, mỗi chỗ 6 giây. Chạm vào bất cứ đâu là dừng */
    let tin = 0; const thoiTin = () => { if (!tin) return; clearTimeout(tin); tin = 0; Q.tin.textContent = 'Điểm tin'; };
    function diemTin() {
      dung(); if (S.chon >= 0) bam(-1); const K = S.K, top = (k, d) => G.filter(g => LG[k].du(K.m[g.i]) && LG[k].v(K.m[g.i]) > 0).sort((p, q) => LG[k].v(K.m[q.i]) - LG[k].v(K.m[p.i])).slice(0, d), cb = canhBao().find(x => x.d[0] === 't');
      const buoc = [['tien', -1], ...top('tien', 2).map(g => ['tien', g.i]), ['hoan', -1], ...(cb ? [['hoan', +cb.d.slice(2)]] : []), ['gio', -1], ...top('gio', 1).map(g => ['gio', g.i]), ['tien', -1]]; Q.tin.textContent = 'Dừng điểm tin';
      const di = i => { S.lang = buoc[i][0]; if (buoc[i][1] !== S.chon) bam(buoc[i][1] < 0 ? S.chon : buoc[i][1]); else hien(); tin = i + 1 < buoc.length && goc.isConnected ? setTimeout(di, 6000, i + 1) : (setTimeout(thoiTin, 0), 1); }; di(0);
    }
    goc.addEventListener('pointerdown', e => { if (!Q.tin.contains(e.target)) thoiTin(); }, true); Q.tin.onclick = () => tin ? thoiTin() : diemTin();
    function bam(i) { S.chon = S.chon === i ? -1 : i; hien(); S.chon >= 0 ? quay(G[S.chon].w[0], G[S.chon].w[1] + (doc() ? 1.2 : 0), .32, 1.02, doc() ? 21 : 15) : toan(); }
    const ngon = new Map(); let daXoay = false, da = 0, moc = null; const cg = () => { hoat = performance.now(); nhip = 24; Q.giua.hidden = false; }, keo = (x0, y0, x1, y1) => { const p = CA.cham(x0, y0), q = CA.cham(x1, y1); if (p && q) doi1(p[0] - q[0], p[1] - q[1]); }, doi1 = (x, z) => { const h = md.d * .4, g = v => Math.max(-h, Math.min(h, v)); md.x = Math.max(-14, Math.min(17, md.x + g(x))); md.z = Math.max(-18, Math.min(18, md.z + g(z))); }, zoom = (k, x, y) => { const d = Math.max(6, Math.min(110 * F, md.d * k)), n = d / md.d, p = x === undefined ? null : CA.cham(x, y); md.d = d; if (p) doi1((p[0] - md.x) * (1 - n), (p[1] - md.z) * (1 - n)); }, xoay = (dx, dy) => { md.y -= dx * .005; md.p = Math.max(0, Math.min(1.3, md.p - dy * .004)); }, XY = e => [e.clientX - L.left, e.clientY - L.top];
    E.onpointerdown = e => { L = E.getBoundingClientRect(); E.setPointerCapture(e.pointerId); ngon.set(e.pointerId, XY(e)); if (ngon.size === 1) da = 0; };
    E.onpointerup = E.onpointercancel = e => { const n = ngon.size; ngon.delete(e.pointerId); if (n === 1 && da < 6 && e.type === 'pointerup') { const i = CA.tinh(...XY(e)); if (i >= 0) bam(i); } };
    E.onpointermove = e => {
      const c = ngon.get(e.pointerId); if (!c) { L = E.getBoundingClientRect(); moc = XY(e); hoat = Math.max(hoat, performance.now() - 1500); return; }
      const [ex, ey] = XY(e), dx = ex - c[0], dy = ey - c[1]; da += Math.hypot(dx, dy); if (da < 6 && ngon.size === 1) return void ngon.set(e.pointerId, [ex, ey]); cg();
      if (ngon.size === 2) { const [u, v] = [...ngon.values()], t = () => [(u[0] + v[0]) / 2, (u[1] + v[1]) / 2, Math.hypot(u[0] - v[0], u[1] - v[1]), Math.atan2(v[1] - u[1], v[0] - u[0])], m = t(); c[0] = ex; c[1] = ey; const n = t(); keo(m[0], m[1], n[0], n[1]); zoom(m[2] / (n[2] || 1), n[0], n[1]); md.y += Math.atan2(Math.sin(n[3] - m[3]), Math.cos(n[3] - m[3])); }
      else { if (e.buttons & 6 || e.shiftKey || e.ctrlKey) { xoay(dx, dy); daXoay = true; } else keo(c[0], c[1], ex, ey); c[0] = ex; c[1] = ey; }
    };
    E.oncontextmenu = e => e.preventDefault(); E.addEventListener('wheel', e => { e.preventDefault(); L = E.getBoundingClientRect(); cg(); zoom(Math.exp(e.deltaY * .0011), ...XY(e)); }, { passive: false }); goc.querySelectorAll('[data-pz]').forEach(b => b.onclick = () => { cg(); nhip = 7; zoom(+b.dataset.pz); });
    E.onkeydown = e => { const k = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key], z = { '+': .8, '=': .8, '-': 1.25 }[e.key]; if (!k && !z) return; e.preventDefault(); cg(); nhip = 7; if (z) return zoom(z); const b = md.d * .06, c = Math.cos(md.y), n = Math.sin(md.y); doi1((k[0] * c + k[1] * n) * b, (k[1] * c - k[0] * n) * b); }; E.onpointerleave = () => { moc = null; re = -1; };
    goc.addEventListener('keydown', e => { if (e.key === 'Escape' && S.chon >= 0) { e.stopPropagation(); bam(-1); } });

    // Đơn đang chạy quanh kim giờ: chọn lại mỗi khi kim ra khỏi khoảng đã nạp, nên kỳ một năm vẫn nhẹ như kỳ một tháng
    let tu0 = 1, den0 = 0, mang = new Float32Array(7 * 512), dangChay = [];
    function napDon(ho) {
      const w = Math.max(12, ho * 1.5); tu0 = S.kim; den0 = S.kim + w; dangChay = []; const nhan1 = o => { if (o.p < N && loc(o)) dangChay.push(o); };
      for (let i = dauE(tu0 - ho - 1); i < S.XEP.length; i++) if (S.XEP[i].s <= den0) nhan1(S.XEP[i]); for (const o of S.DI) if (o.s <= den0 && o.e >= tu0) nhan1(o);
      if (mang.length < dangChay.length * 7) mang = new Float32Array(dangChay.length * 7 + 700); dangChay.forEach((o, i) => { mang.set([o.p, o.st, o.s, o.q, o.e, o.r, o.da], i * 7); }); CA.napDon(mang, dangChay.length);
    }

    // Xe tải có tên hãng: mỗi xe bám một đơn thật đang trên đường, đơn xong thì xe nhận đơn khác. Chia đều cho các hãng, ưu tiên đơn có ghi hãng
    const XT = [], choXe = o => { const v = CA.viTri(o, S.kim); return v && [v, CA.chieu(v.p)]; };
    function chonXe() {
      const T = S.kim, can = yen && S.phat ? 0 : S.chon >= 0 || doc() ? 4 : 7, hop1 = o => T >= o.s && T <= o.e && loc(o) && (S.chon < 0 || o.p === S.chon);
      while (XT.length < can) { const e = document.createElement('div'); e.className = 'bd-xt'; Q.xe.append(e); XT.push({ e, o: null, h: null }); }
      XT.forEach((x, i) => { if (x.o && (i >= can || !hop1(x.o) || !dangChay.includes(x.o))) { x.o = null; x.e.style.opacity = 0; } });
      const x = XT.find((y, i) => i < can && !y.o && !(y.nghi > dem)); if (!x) return; const M = new Map(), khac = XT.filter(y => y.o).map(y => choXe(y.o)).filter(Boolean); // mỗi lần thêm một xe, cho dòng xe giãn đều
      for (const o of dangChay) if (hop1(o) && (T - o.s) / (o.e - o.s) < (S.phat ? .35 : .6) && o.e - o.s > 8) { if (!M.has(o.h)) M.set(o.h, []); M.get(o.h).push(o); }
      const dem1 = h => XT.filter(y => y.o?.h === h).length + (chuaHang(h) ? 2.5 : 0);
      for (const h of [...M.keys()].sort((p, q) => dem1(p) - dem1(q))) { // ưu tiên tuyến dài, chỗ còn trống
        let hay = null, diem = -1; const ds = M.get(h); for (let k = 0; k < Math.min(ds.length, 8); k++) { const o = ds[Math.floor(rd(dem + k, 7) * ds.length)], c = choXe(o); if (!c || khac.some(q => Math.hypot(q[1][0] - c[1][0], q[1][1] - c[1][1]) < 64)) continue; const d = (G[o.p].dai || 1) * (.4 + rd(dem + k, 3)); if (d > diem) { diem = d; hay = o; } }
        if (hay) { x.o = hay; x.g = null; if (x.h !== h) { x.h = h; x.e.innerHTML = xeTren(h); } return; }
      }
    }
    function datXe() { // xe nằm đúng trên đường, đầu xe xoay dần theo khúc cua
      const da1 = [], co1 = (S.chon >= 0 ? 1.25 : doc() ? .8 : 1) * Math.max(1, Math.min(1.5, 60 / (mq.d / F)));
      for (const x of XT) {
        if (!x.o) continue; const c = choXe(x.o); if (!c) { x.o = null; x.nghi = dem + 20; x.e.style.opacity = 0; continue; } const [v, p] = c, q = CA.chieu(v.q), a = Math.atan2(q[1] - p[1], q[0] - p[0]);
        if (Math.hypot(q[0] - p[0], q[1] - p[1]) > .3) x.g = x.g === null ? a : x.g + Math.atan2(Math.sin(a - x.g), Math.cos(a - x.g)) * .1; const g = x.g || 0, k = Math.cos(g); if (Math.abs(k) > .12) x.nguoc = k < 0;
        const hien1 = p[2] > 1 && Math.min(v.u, 1 - v.u) > .05 && !da1.some(d => Math.hypot(d[0] - p[0], d[1] - p[1]) < 34); if (hien1) da1.push(p); x.e.style.opacity = hien1 ? 1 : 0;
        x.e.style.transform = `translate(${p[0].toFixed(2)}px,${p[1].toFixed(2)}px) translate(-50%,-50%) rotate(${g.toFixed(3)}rad) scale(${co1.toFixed(2)})`; const l = (x.nguoc ? ' nguoc' : '') + (v.ve < 0 ? ' ve' : ''); if (x.l !== l) { x.l = l; x.e.className = 'bd-xt' + l; }
      }
    }

    // Khung hình
    function co() { W = goc.clientWidth; H = goc.clientHeight; if (!W || !H) return; F = Math.max(1, (doc() ? .46 : 1.5) / (W / H)); nhan.forEach(n => n.W = 0); ban = true; CA.doc(doc()); CA.co(W, H, Math.min(devicePixelRatio, chat ? 1.5 : 1), W > 1100 ? .13 : doc() ? 0 : .12, doc() ? .07 : .075); }
    const CHO = [16, 34, 56, 82, 112, 146, 184].flatMap(d => [0, -1.2, 1.2, -2.4, 2.4, 3.8, 5.2].flatMap(k => [[d, k], [-d, k]])).sort((p, q) => Math.hypot(p[0], p[1] * 20) - Math.hypot(q[0], q[1] * 20)); let dangDi = false, ban2 = false;
    function datNhan() {
      const g = goc.getBoundingClientRect(), da1 = ['trai', 'phai', 'duoi'].concat(doc() ? ['y', 'ds'] : []).map(i => Q[i].getBoundingClientRect()).filter(r => r.width).map(r => [r.left - g.left, r.top - g.top + (r.top - g.top > H / 2 && r.width > W * .9 ? 22 : 0), r.right - g.left, r.bottom - g.top]);
      const xa = mq.d / F, nhieu = xa > 40 ? (doc() ? 4 : 5) : xa > 24 ? 8 : 18, noi1 = [mq.d, mq.x, mq.z, mq.y].map(v => Math.round(v * 2)).join(), tro = re >= 0 ? G[re].n : null;
      const kq = []; let dat1 = 0; for (const n of [...nhan].sort((p, q) => (q === tro) - (p === tro) || q.uu - p.uu)) { if (!n.W) { n.W = n.e.offsetWidth; n.H = n.e.offsetHeight; } const nut = n.e.tagName === 'BUTTON', v = CA.chieu(n.p()), ben = nut && xa > 40, x0 = v[0] - (n.canh ? (doc() ? n.W : 0) : ben ? -9 : n.W / 2), y0 = v[1] - (n.canh || ben ? n.H / 2 : n.H); // nhìn toàn quốc: nhãn nằm bên phải, phía biển, không che đất nước
        const vuong = (x, y) => x < 4 || x + n.W > W - 4 || y < 2 || da1.some(d => x < d[2] + 3 && x + n.W > d[0] - 3 && y < d[3] && y + n.H > d[1]);
      let x = x0, y = y0; if (ben) { // nhìn toàn quốc: tìm chỗ gần nhất ngoài đất liền, giữ chỗ cũ cho khỏi nhảy
          const o = c => [v[0] + (c[0] > 0 ? c[0] : c[0] - n.W), y0 + c[1] * Math.min(n.H, 21)], dat2 = c => { const [a, b] = o(c); for (let t = 0; t <= n.W; t += 12) if (CA.tinh(a + t, b + n.H * .25) >= 0 || CA.tinh(a + t, b + n.H * .8) >= 0) return true; return false; };
          if ((n === tro || (n.uu > 0 && dat1 < nhieu)) && (!n.cho || (vuong(...o(n.cho)) && !(n.hoan > dem)) || (n.noi !== noi1 && !dangDi))) { n.hoan = dem + 40; n.noi = noi1; const duoc = CHO.filter(c => !vuong(...o(c))); n.cho = duoc.find(c => !dat2(c)) || duoc[0] || CHO[0]; } if (n.cho) [x, y] = o(n.cho);
        }
      const an = (n.canh && (S.chon >= 0 || !S.K.c.giao || !n.h)) || (nut && n !== tro && (!(n.uu > 0) || dat1 >= nhieu)) || v[2] < 1 || vuong(x, y); if (!an) { da1.push([x, y, x + n.W, y + n.H]); dat1 += nut; } if (ben && !an) { const ax = v[0] - x, ay = v[1] - y, ex = Math.max(8, Math.min(n.W - 8, ax)), ey = ay < 0 ? 0 : ay > n.H ? n.H : n.H / 2, qx = ax < 0 ? 0 : ax > n.W ? n.W : ex; n.day = `--ax:${ax.toFixed(1)}px;--ay:${ay.toFixed(1)}px;--l:${Math.hypot(qx - ax, ey - ay).toFixed(1)}px;--g:${Math.atan2(ey - ay, qx - ax).toFixed(3)}rad`; } else if (!ben) n.day = ''; // chấm và đường dẫn về đúng tỉnh
      kq.push([n, an, x, y]); }
      for (const [n, an, x, y] of kq) { if (n.an !== an) { n.an = an; n.e.style.opacity = an ? 0 : 1; n.e.style.pointerEvents = an ? 'none' : ''; if (n.e.tagName === 'BUTTON') n.e.tabIndex = an ? -1 : 0; } n.e.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`; if (n.day !== n.dayCu) { if (!n.dayCu !== !n.day) { n.W = 0; ban2 = true; } n.dayCu = n.day; n.e.classList.toggle('day', !!n.day); (n.day || '').split(';').forEach(q => { const [k, g] = q.split(':'); if (k) n.e.style.setProperty(k, g); }); } }
    }
    let truoc = 0, cham = 0, veTre = 0, dem = 0, tVe = 0, tAnh = 0, dangVong = false, hen = 0, mat = 0, xuat = false;
    function vong(t) {
      if (xuat) { dangVong = false; return; }
      if (!goc.isConnected || !W) { dangVong = false; mat ||= setTimeout(boSan, 60000); return; }
      requestAnimationFrame(vong); const ranh = !S.phat && t - hoat > 2500; if (ranh && t - tVe < 30) return; ve1(t); // đứng yên thì 30 hình một giây là đủ mượt
    }
    function ve1(t) { // một khung hình
      tVe = t; const ranh = !S.phat && t - hoat > 2500;
      const thuc = (t - truoc) / 1000, d = Math.min(xuat ? .2 : .06, thuc), e = 1 - Math.exp(-d * 6); truoc = t; dem++; if (!yen) tAnh += d;
      if (!ranh && !xuat && dem > 60 && !document.hidden) { cham = cham * .97 + thuc * .03; if (cham > .034 && chat) { chat = 0; co(); } }
      const v = S.phat ? 16 * S.toc * Math.max(1, S.ND / 90) : yen ? 0 : 3, ho = Math.max(8, v * 1.7); S.kim += v * d;
      if (S.phat) { if (S.kim >= S.b) { S.kim = S.b; dung(); } else { chay.toi(S.kim); S.K = chay.s; if (t - veTre > 450) { veTre = t; hien(); } else so3(S.chon < 0 ? S.K.c : S.K.m[S.chon]); } } else if (S.kim > S.b || S.kim < S.a) S.kim = Math.max(S.a, S.b - 14 * 24); // lúc nghỉ thì chiếu lại hai tuần cuối, đúng cách giao hàng hiện nay
      if (S.kim < tu0 || S.kim > den0) napDon(ho);
      if (dem % 8 === 0) { soXe = 0; for (const o of dangChay) if (S.kim >= o.s && S.kim <= o.e && (S.chon < 0 || o.p === S.chon)) soXe++; const k = `${ngay(Math.min(S.ND - 1, Math.floor(S.kim / 24)))}, ${so(soXe)} đơn trên đường`, n = Q.kim.firstElementChild; if (n.textContent !== k) { n.textContent = k; Q.kim._n = 0; } }
      Q.kim._w ||= Q.truc.clientWidth; Q.kim._n ||= Q.kim.firstElementChild.offsetWidth; const kx = S.kim / S.HET * Q.kim._w, kn = Q.kim._n / 2; Q.kim.style.transform = `translateX(${kx}px)`; Q.kim.firstElementChild.style.marginLeft = Math.max(0, kn - kx - 50) - Math.max(0, kx + kn - Q.kim._w - 60) + 'px';
      const K = S.K, s = S.chon < 0 ? K.c : K.m[S.chon], em = yen ? 1 : e, ep = S.phat ? Math.min(1, e * 2.5) : em; nv.len = Math.min(1.2, nv.len + d * .6); nv.mo += ((S.chon >= 0 ? 1 : 0) - nv.mo) * em; nv.cao += ((S.lang === 'tien' || S.chon >= 0 ? 1 : .3) - nv.cao) * em;
      for (let i = 0; i < N; i++) { const x = K.m[i].tien / S.DV * Math.max(0, Math.min(1, (nv.len - Math.min(.75, (G[i].dai || 0) / 45)) * 3)); tienV[i] += (x - tienV[i]) * ep; } for (let i = 0; i < N * 4; i++) { const x = dich[i] + (re === (i >> 2) && S.chon !== re && i % 4 === 3 ? .16 : 0); mau[i] += (x - mau[i]) * em; }
      let dy = 0, yn = .35; for (const q of TC) { q.v += (Math.max(0, q.f(s)) / S.DV - q.v) * ep; if (q.n.h) { q.y = Math.max(.06 + (dy + q.v / 2) / 5 * CA.XU, yn); yn = q.y + (doc() ? 5.8 : 3.1); } dy += q.v; }
      if (dem % 6 === 0 || ban) TC.forEach((q, i) => { const x = q.f(s), ten = i === 2 ? S.conTen : doc() ? q.ngan : q.ten; q.n.dat(i < 2 && !x ? '' : `<b>${i === 2 ? '<svg class="bd-ic" viewBox="0 0 24 24" aria-hidden="true">' + HINH3.tien + '</svg>' : ''}${tr(x)}</b>${ten}${s.tien && !doc() && (S.coPhi || S.coVon) ? ', ' + Math.round(x / s.tien * 100) + '%' : ''}`); });
      const em2 = yen ? 1 : 1 - Math.exp(-d * nhip); let di = 0; for (const k in mq) { mg[k] += (md[k] - mg[k]) * em2; const x = (mg[k] - mq[k]) * em2; mq[k] += x; di += Math.abs(x); } if (moc && !ngon.size && dem % 3 === 0) { const r = CA.tinh(moc[0], moc[1]); if (r !== re) { re = r; ban = true; E.style.cursor = re >= 0 ? 'pointer' : 'grab'; } }
      CA.may(mq); if (dem % 8 === 0) { chonXe(); const g = S.chon >= 0 || md.d < XA() * F * .92; goc.classList.toggle('gan', g); goc.classList.toggle('meo', g && !daXoay); } if (di > 1e-4 || ban || dangDi || dem % (S.phat ? 3 : 15) === 0) { dangDi = di > .02; ban2 = false; datNhan(); ban = ban2; } datXe();
      CA.ve({ t: tAnh, T: S.kim, ch: S.chon, mo: nv.mo, tien: tienV, mau, cao: nv.cao, quang: Math.max(0, (nv.cao - .3) / .7) * (LG[S.lang].dat ? 0 : 1), so: dy / 5, ng: [TC[0].v, TC[0].v + TC[1].v], xd: Math.min(1, (doc() ? 5 : 8) / Math.max(1, S.XEP.length / Math.max(1, S.HET) * ho)), ph: Math.max(.42, Math.min(1.2, mq.d / F / 62)), ho, xa: mq.d * 1.05, dep: chat, gan: Math.max(0, Math.min(1, (mq.d / F - 22) / 26)), nd: S.DS.length > 1 ? 1 : 0 });
    }
    const batVong = () => { clearTimeout(mat); mat = 0; if (!dangVong && !xuat && goc.isConnected && W) { dangVong = true; truoc = performance.now(); requestAnimationFrame(vong); } };
    /* Xuất ảnh động: ngừng vòng vẽ, cho cảnh chạy từng bước đều nhau rồi ghép thành GIF, nên máy chậm ảnh vẫn mượt */
    Q.gif.onclick = async () => {
      if (xuat) return; thoiTin(); const chu1 = Q.gif.innerHTML; xuat = true; moc = null; re = -1; Q.gif.disabled = true; goc.style.pointerEvents = 'none'; let t = truoc = performance.now();
      try {
        await X.anhDong(); const ten = `ban-do-giao-hang-${S.tu}-${S.den}.gif`, b = await AnhDong({ goc, cv: E, ten, giay: 4, hinhGiay: doc() ? 10 : 12.5, rong: doc() ? undefined : Math.min(1280, W), bo: ['.bd-phai', '.bd-meo', '.bd-mach'], ve: ms => ve1(t += ms), tien: (i, n) => { Q.gif.textContent = `${doc() ? '' : 'Đang tạo '}${Math.round(i / n * 100)}%`; } });
        AnhDong.tai(b, ten); App.toast(`Đã tải ảnh động ${vn(b.size / 1048576, 1)} MB`);
      } catch (x) { console.error(x); App.toast(x.message || 'Chưa xuất được ảnh động', 'loi'); }
      finally { xuat = false; Q.gif.innerHTML = chu1; Q.gif.disabled = false; goc.style.pointerEvents = ''; hoat = performance.now(); ban = true; batVong(); }
    };
    const theo = new ResizeObserver(() => { const w0 = W; Q.kim._w = 0; co(); if (!W) return; batVong(); clearTimeout(hen); hen = setTimeout(() => { hien(); if (!w0) { Object.assign(mq, { d: XA() * 1.35 * F }); Object.assign(mg, mq); toan(); E.style.opacity = 1; } else if (S.chon < 0 && Math.abs(W - w0) > 60) toan(); }, w0 ? 150 : 0); }); theo.observe(goc);
    function boSan() { mat = 0; if (goc.isConnected || SAN?.goc !== goc) return; theo.disconnect(); CA.huy(); SAN = null; } // quá một phút không ai xem
    E.addEventListener('webglcontextlost', e => { e.preventDefault(); if (SAN?.goc !== goc) return; SAN = null; W = 0; theo.disconnect(); if (goc.isConnected) { doiTab('bang'); App.toast('Bản đồ 3D vừa bị máy tắt, đã chuyển sang Bảng số', 'loi'); } });

    let nhanKho = [];
    function nap() { // số mới: đổi cỡ tòa nhà cho vừa, đặt lại kho
      const T = tinhSo(0, S.HET, false); S.DV = tron(Math.max(T.c.tien, 1) / 200 < 1e5 ? 1e5 : T.c.tien / 200); G.forEach(g => g.nha = Math.ceil(T.m[g.i].tien / S.DV));
      CA.nap({ khos: S.DS.map(x => [x.kho.kd, x.kho.vd]), mau: S.DS.length > 1 ? S.DS.map((_, i) => rgb(MAU[i])) : [TRANG] });
      nhanKho.forEach(n => n.e.remove()); nhan = nhan.filter(n => !nhanKho.includes(n)); const da1 = new Map(); S.DS.forEach((x, i) => { if (x.kho.khai) { const k = x.kho.kd + ',' + x.kho.vd; da1.set(k, [i, [...(da1.get(k)?.[1] || []), x.kho.ten]]); } }); nhanKho = [...da1.values()].map(([i, t]) => tao('div', 'bd-kho', () => V2(CA.KHO[i], CA.CAO + .6), 1.9e15, esc([...new Set(t)].join(', '))));
      nutChay(S.phat); tu0 = 1; den0 = 0; ban = true; hien();
    }
    const san = { goc, nap, hien, dung() { thoiTin(); dung(); }, doiLoc() { if (S.phat) { chay.dat(); chay.toi(S.kim); } nap(); }, tt: () => ({ kim: S.kim, soXe, cham, chat, don: dangChay.length, mq }) };
    nap(); return san;
  }

  /* Cho bộ kiểm đối chiếu số trên màn với máy chủ */
  window.BanDo3D.kiem = () => { const K = giua(tinhSo(S.a, S.b)), q = c => [c.giao, c.hoan, c.tien, c.phi, c.von, Math.round(c.h)]; return { chung: q(K.c), duAn: K.d.map(q), chuaRo: q(K.m[N]), san: SAN?.tt() }; };
})();
