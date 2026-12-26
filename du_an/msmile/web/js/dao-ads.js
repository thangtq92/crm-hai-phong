'use strict';
/* Bản đồ chiến dịch: mỗi camp là một hòn đảo, mặt nước là ROAS hòa vốn. Số ở api_dao_ads.py, công thức và mức đánh giá giống màn Phân tích Ads.
   Phần WebGL (dao-ads-canh.js) và khung dùng chung (ban-do.css) chỉ tải khi mở màn. Sân khấu (SAN) dựng một lần, đổi ngày hay mở lại màn thì gắn lại. */
(() => {
  _i.dao_ads ??= 'M3 17c1.500 0 1.500 1 3 1s1.500-1 3-1 1.500 1 3 1 1.500-1 3-1 1.500 1 3 1 1.500-1 3-1M5 14l5-8 3.500 5 2-2.500L19 14';
  const DS = [['', '7 ngày gần nhất'], ['30', '30 ngày'], ['thang', 'Tháng này'], ['truoc', 'Tháng trước'], ['chon', 'Chọn ngày…']], NHANH = ['', '30', 'thang'], TOI_DA = 200;
  const GOM = [['ma', 'Mã hàng'], ['page', 'Page'], ['tk', 'Tài khoản']], NHIEU = 40, CAO = .5, TRAN = 4.6; // CAO: một đơn vị ROAS cao bằng nửa đơn vị trong cảnh
  const VIEC = { tang: ['Nên tăng', '#ffc861', 'Có thể tăng ngân sách'], giam: ['Giảm, tắt', '#ff8a76', 'Xem lại, giảm hoặc tắt'], phi: ['Chưa ra đơn', '#ffab5e', 'Đã chi mà chưa ra đơn nào'] };
  const vn = (v, a = 0, b = a) => v.toLocaleString('vi-VN', { minimumFractionDigits: a, maximumFractionDigits: b }), so = v => vn(Math.round(v)), rs = v => v == null ? '–' : vn(v, 0, v < 10 ? 2 : 1);
  const tr = v => { const a = Math.abs(v); return a >= 1e9 ? vn(v / 1e9, 0, 2) + ' tỷ' : a >= 1e6 ? vn(v / 1e6, 0, a < 1e8 ? 1 : 0) + ' tr' : a >= 1e3 ? so(v / 1e3) + ' k' : so(v) + 'đ'; };
  const hoaHong = o => o.chi || o.dt ? Math.round((o.dt * .82 * .42 - o.chi * 1.08) / 1.01) : 0, roas = o => o.chi ? o.dt / o.chi : null; // cùng công thức với api_phan_tich.py
  const yen = matchMedia('(prefers-reduced-motion: reduce)').matches, S = { tab: 'dao', gom: nho.lay('dao-gom') || 'ma', viec: 'tang', chon: -1, cot: 2, xuoi: false };
  if (!GOM.some(g => g[0] === S.gom)) S.gom = 'ma';
  let san = null, SAN = null, el = null, X = null;

  const the = (t, them) => new Promise((ok, hong) => { const e = Object.assign(document.createElement(t), them); e.onload = ok; e.onerror = () => { e.remove(); hong(new Error('Chưa tải được bản đồ. Kiểm tra mạng rồi thử lại')); }; document.head.append(e); });
  const tai = () => san ||= Promise.all([[...document.styleSheets].some(s => s.href?.includes('/css/ban-do.css')) || the('link', { rel: 'stylesheet', href: GOC + '/css/ban-do.css' }), window.DaoCanh || the('script', { src: GOC + '/da/js/dao-ads-canh.js' })]).catch(e => { san = null; throw e; });

  // ---------- Số ----------
  function doc(d) {
    S.d = d; S.ND = d.ngay.length; S.n = S.kim = S.ND; S.phat = false; S.chon = -1;
    S.C = d.camp.map((c, i) => { const o = { ...c, i, luy: {} }; for (const k of ['chi', 'dt', 'don']) { const a = o.luy[k] = [0]; c[k].forEach((v, j) => a.push(a[j] + v)); } return o; });
    S.thay = [...S.C].sort((a, b) => b.luy.chi[S.ND] - a.luy.chi[S.ND]).filter(c => c.luy.chi[S.ND] > 0).slice(0, NHIEU); S.an = S.C.filter(c => !S.thay.includes(c));
  }
  const soCua = (c, n = S.n) => ({ chi: c.luy.chi[n], dt: c.luy.dt[n], don: c.luy.don[n] }), cong = (ds, n = S.n) => ds.reduce((t, c) => { t.chi += c.luy.chi[n]; t.dt += c.luy.dt[n]; t.don += c.luy.don[n]; return t; }, { chi: 0, dt: 0, don: 0 });
  /* it: chi còn ít, chưa kết luận. phi: có chi mà chưa ra đơn. lo: dưới hòa vốn. yeu, dat, tot: theo ngưỡng chung của đội */
  const muc = o => { const g = S.d.nguong, r = roas(o); return !o.chi ? '' : o.chi < g.chi ? 'it' : !o.don ? 'phi' : r >= g.tot ? 'tot' : r >= g.toi_thieu ? 'dat' : 'yeu'; };
  const viecCua = o => ({ tot: 'tang', yeu: 'giam', phi: 'phi' })[muc(o)] || '', dsViec = k => S.C.filter(c => c.bat && viecCua(soCua(c)) === k).sort((a, b) => k === 'tang' ? hoaHong(soCua(b)) - hoaHong(soCua(a)) : b.luy.chi[S.n] - a.luy.chi[S.n]);
  const NHAN = { it: ['Chi còn ít', ''], phi: ['Chưa ra đơn', 'xau'], yeu: ['Yếu', 'xau'], dat: ['Đạt', 'dang'], tot: ['Tốt', 'tot'], '': ['Chưa chi', ''] };
  const ngay = i => fmt.ngayNgan(S.d.ngay[Math.max(0, Math.min(S.ND - 1, i))]), khoang = () => S.n === S.ND ? ky.chu(S.d.tu, S.d.den) : `${ngay(0)} – ${ngay(S.n - 1)}`;
  const sangPt = c => App.diToi('phan-tich', { ky: 'chon', tu: S.d.tu, den: S.d.den < homNay() ? S.d.den : homNay(), tim: c.ten.replace(/,/g, ' '), tk: c.tk });

  // ---------- Khung màn ----------
  App.page('dao-ads', {
    ten: 'Bản đồ chiến dịch', icon: 'dao_ads', nhom: 'Quảng cáo', quyen: ['ms_ads'],
    async render(host, q) {
      let k = DS.some(x => x[0] === q.ky) ? q.ky : ''; if (k === 'chon' && !ky.hopLe(q.tu, q.den)) k = '';
      const [tu, den] = k === 'chon' ? [q.tu, q.den] : k === 'truoc' ? ky.khoang(k) : ['', ''];
      const [d] = await Promise.all([api.get('/api/ads/dao', tu ? { tu, den } : k ? { ky: k } : {}), tai()]);
      el = host; const di = (k1, a, b) => App.diToi('dao-ads', k1 === 'chon' ? { ky: k1, tu: a, den: b } : k1 ? { ky: k1 } : {});
      const chonNgay = () => hopKy(d.tu || homNay(), d.den || homNay(), (a, b) => { if (soNgay(a, b) >= TOI_DA) throw new Error(`Chọn tối đa ${TOI_DA} ngày để xem lại từng ngày`); di('chon', a, b); });
      X = { k, doiKy: k1 => k1 === 'chon' ? chonNgay() : di(k1) };
      if (!d.co_du_lieu) return ve(el, html`<div class="dau"><h1>Bản đồ chiến dịch</h1></div>${App.ads.chuaCo}`);
      doc(d); const chuKy = k === 'chon' ? ky.chu(d.tu, d.den) : DS.find(x => x[0] === k)[1];
      ve(el, html`<div class="dau"><h1>Bản đồ chiến dịch</h1><span class="mo nho-chu">Số đủ tới ${fmt.ngay(d.ngay_du)}${d.nap_luc ? `, nạp lúc ${fmt.gio(d.nap_luc)}` : ''}</span></div>
        <div class="bd-gon"><button type="button" data-mo aria-haspopup="dialog"><span>${chuKy}</span></button><button type="button" class="r" data-mo aria-haspopup="dialog"><span data-gg></span></button><button type="button" class="v" data-doi></button></div>
        <dialog class="bd-tam" aria-label="Bộ lọc"><header><b>Bộ lọc</b><button type="button" class="bd-dong" data-xong aria-label="Đóng">×</button></header>
        <div class="loc bd-loc"><b class="bd-nh">Cách xem</b><div class="tab" role="group" aria-label="Cách xem">${[['dao', 'Bản đồ'], ['bang', 'Bảng số'], ['nguon', 'Nguồn số']].map(([i, t]) => html`<button type="button" data-tab="${i}" aria-pressed="${String(i === S.tab)}">${t}</button>`)}</div>
          <b class="bd-nh">Khoảng ngày</b><div class="tab" role="group" aria-label="Khoảng ngày">${DS.filter(x => NHANH.includes(x[0])).map(([i, t]) => html`<button type="button" data-ky="${i}" aria-pressed="${String(i === k)}">${t}</button>`)}</div>
          ${chon('ky', DS.filter(x => !NHANH.includes(x[0])).map(([i, t]) => [i, i === 'chon' && k === i ? chuKy : t]), NHANH.includes(k) ? '' : k, { rong: 'Kỳ khác', nhan: 'Kỳ khác' })}
          <b class="bd-nh">Gom đảo theo</b><div class="tab" role="group" aria-label="Gom đảo theo">${GOM.map(([i, t]) => html`<button type="button" data-gom="${i}">${t}</button>`)}</div></div><footer><button type="button" class="nut chinh" data-xong>Xem kết quả</button></footer></dialog>
        ${d.thieu_id ? html`<p class="nhac vang bd-nhac">${icon('canh')}<span>Trước 09/12/2026 nhiều đơn chưa ghi ID quảng cáo, nên camp chạy những ngày đó trông xấu hơn thật.</span></p>` : ''}
        <div data-noi></div>`);
      const tam = $('.bd-tam', el); on(el, 'click', '[data-mo]', () => tam.showModal()); on(el, 'click', '[data-xong]', () => tam.close()); tam.addEventListener('click', e => { if (e.target === tam) tam.close(); }); matchMedia('(max-width: 860px)').addEventListener('change', () => tam.close());
      on(el, 'click', '[data-tab]', b => doiTab(b.dataset.tab)); on(el, 'click', '[data-doi]', () => doiTab(S.tab === 'dao' ? 'bang' : 'dao')); on(el, 'click', '.bd-loc [data-ky]', b => X.doiKy(b.dataset.ky));
      on(el, 'change', '.bd-loc select', s => { const v = s.value; s.value = NHANH.includes(k) ? '' : k; if (v) X.doiKy(v); });
      on(el, 'click', '[data-gom]', b => { S.gom = b.dataset.gom; S.chon = -1; nho.dat('dao-gom', S.gom); veLoc(); if (S.tab === 'dao') SAN?.xep(); }); on(el, 'click', '[data-pt]', b => sangPt(S.C[b.dataset.pt]));
      if (SAN) SAN.nap(); noi();
    },
  });
  const HINH = { bang: 'M4 5h16v14H4zM4 10h16M10 10v9', dao: _i.dao_ads };
  function veLoc() {
    $$('[data-tab]', el).forEach(y => y.setAttribute('aria-pressed', String(y.dataset.tab === S.tab))); $$('[data-gom]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.gom === S.gom))); $('[data-gg]', el).textContent = 'Theo ' + GOM.find(g => g[0] === S.gom)[1].toLowerCase().replace('page', 'Page');
    const b = $('[data-doi]', el), t = S.tab === 'dao' ? 'bang' : 'dao'; b.innerHTML = `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${HINH[t]}"/></svg>`; b.setAttribute('aria-label', t === 'bang' ? 'Xem bảng số' : 'Xem bản đồ');
  }
  function doiTab(k) { S.tab = k; noi(); }
  function noi() {
    veLoc(); const h = $('[data-noi]', el);
    if (S.tab === 'dao' && !S.thay.length) { SAN?.dung(); return ve(h, html`<div class="khoi">${trong('Khoảng này chưa có tiền quảng cáo', 'Chọn khoảng ngày khác hoặc nạp thêm số.')}</div>`); }
    if (S.tab === 'dao') { SAN ||= dungSan(); if (SAN) return h.replaceChildren(SAN.goc); ve(h, html`<p class="nhac vang bd-nhac">${icon('canh')}<span>Máy này chưa vẽ được bản đồ 3D, bảng dưới đây có đủ số.</span></p><div></div>`); return bang(h.lastElementChild); }
    SAN?.dung(); S.tab === 'bang' ? bang(h) : nguon(h);
  }

  // ---------- Bảng số ----------
  function bang(h) {
    const n = S.ND, COT = [['Chiến dịch', c => c.ten], ['Đánh giá', c => ['', 'it', 'phi', 'yeu', 'dat', 'tot'].indexOf(muc(soCua(c, n))), c => { const m = NHAN[muc(soCua(c, n))]; return html`<span class="tt ${m[1]}">${m[0]}</span>`; }], ['Tiền chi', c => c.luy.chi[n], c => so(c.luy.chi[n])], ['Doanh thu', c => c.luy.dt[n], c => so(c.luy.dt[n])], ['Đơn', c => c.luy.don[n], c => so(c.luy.don[n])],
      ['ROAS', c => roas(soCua(c, n)) ?? -1, c => rs(roas(soCua(c, n)))], ['Hoa hồng ước tính', c => hoaHong(soCua(c, n)), c => html`<span class="${hoaHong(soCua(c, n)) < 0 ? 'kd-xau' : 'kd-tot'}">${so(hoaHong(soCua(c, n)))}</span>`], ['Số ngày chạy', c => c.tuoi || 0, c => c.tuoi ? so(c.tuoi) : '–']];
    const xep = () => { const f = COT[S.cot][1]; return [...S.C].sort((p, q) => { const u = f(p), v = f(q); return (typeof u === 'string' ? v.localeCompare(u, 'vi') : v - u) * (S.xuoi ? -1 : 1); }); }, T = cong(S.C, n);
    ve(h, html`<p class="mo nho-chu">${ky.chu(S.d.tu, S.d.den)}, đủ ${so(S.C.length)} chiến dịch. Chỉ tính đơn đã chốt có gắn camp.</p><div class="bang the bd-bang" data-bang></div>`); const b = $('[data-bang]', h);
    if (!S.C.length) return ve(b, trong('Chưa có chiến dịch nào trong khoảng này', 'Chọn khoảng ngày khác.'));
    const doi = App.chiaTrang(b, xep(), ds => html`<table><thead><tr>${COT.map((c, i) => html`<th class="${i > 1 ? 'phai-chu' : ''}" ${i === S.cot ? new An(`aria-sort="${S.xuoi ? 'ascending' : 'descending'}"`) : ''}><button type="button" class="bd-xep" data-xep="${i}">${c[0]}${i === S.cot ? (S.xuoi ? ' ↑' : ' ↓') : ''}</button></th>`)}</tr></thead><tbody>
      <tr class="bd-tong"><td class="dau-the">Tổng</td><td></td><td class="phai-chu so" data-nhan="Tiền chi">${so(T.chi)}</td><td class="phai-chu so" data-nhan="Doanh thu">${so(T.dt)}</td><td class="phai-chu so" data-nhan="Đơn">${so(T.don)}</td><td class="phai-chu so" data-nhan="ROAS">${rs(roas(T))}</td><td class="phai-chu so" data-nhan="Hoa hồng ước tính">${so(hoaHong(T))}</td><td></td></tr>
      ${ds.map(c => html`<tr><td class="dau-the da-ten"><button type="button" data-pt="${c.i}" title="Xem trong Phân tích Ads">${c.ten}</button><small>${[c.tk, c.ma, c.page, c.bat ? 'đang bật' : 'đã tắt'].filter(Boolean).join(', ')}</small></td>${COT.slice(1).map((o, i) => html`<td class="${i ? 'phai-chu so' : ''}" data-nhan="${o[0]}">${o[2](c)}</td>`)}</tr>`)}</tbody></table>`);
    on(b, 'click', '[data-xep]', e => { const i = +e.dataset.xep; S.xuoi = i === S.cot && !S.xuoi; S.cot = i; doi(xep()); $(`[data-xep="${i}"]`, b).focus(); });
  }

  // ---------- Nguồn số ----------
  function nguon(h) {
    const d = S.d, T = cong(S.C, S.ND), g = d.nguong, dong = (a, b, c, k) => html`<tr class="${k || ''}"><td>${a}</td><td class="phai-chu so">${b == null ? '' : so(b)}</td><td class="phai-chu so">${c == null ? '' : fmt.tien(c)}</td></tr>`, khop = T.chi === d.tong.chi && T.dt === d.tong.dt && T.don === d.tong.don;
    ve(h, html`<section class="khoi bd-nguon"><div class="khoi-dau"><h2>Số trên bản đồ lấy từ đâu</h2></div><p class="mo">${ky.chu(d.tu, d.den)}, chỉ quảng cáo tin nhắn.</p>
      <div class="bang"><table><thead><tr><th></th><th class="phai-chu">Số đơn</th><th class="phai-chu">Tiền</th></tr></thead><tbody>${dong('Tiền chi quảng cáo', null, d.tong.chi)}${dong('Doanh thu gắn camp, là số trên bản đồ', d.tong.don, d.tong.dt, 'bd-tong')}${S.an.length ? html`${dong(`Trong đó ${so(S.thay.length)} camp vẽ thành đảo`, cong(S.thay, S.ND).don, cong(S.thay, S.ND).dt)}${dong(`Trong đó ${so(S.an.length)} camp nhỏ không vẽ`, cong(S.an, S.ND).don, cong(S.an, S.ND).dt)}` : ''}${d.khac ? dong('Đơn không gắn camp nào, không tính', d.khac.don, d.khac.dt) : ''}${d.sai_id ? dong('Đơn có ID nhưng không tìm ra camp, không tính', d.sai_id.don, d.sai_id.dt) : ''}</tbody></table></div>
      <p>${khop ? 'Cộng từng đảo và phần không vẽ lại đúng bằng tổng của màn Phân tích Ads.' : 'Cộng từng camp đang lệch với tổng của màn Phân tích Ads, hãy báo người phụ trách phần mềm.'}</p></section>
      <section class="khoi bd-nguon"><h2>Cách tính</h2><dl>${[['ROAS', 'Doanh thu đơn đã chốt có gắn camp, chia cho tiền chi của camp đó, cộng dồn từ đầu khoảng tới ngày đang xem.'],
        ['Mặt nước', `ROAS hòa vốn ${rs(d.hoa_von)}: mức mà hoa hồng ước tính vừa bằng 0. Bằng 1,08 chia cho (82% × 42%). Đảo nổi là có lãi, đảo chìm là đang lỗ. Riêng khoảng có ngày trước 09/12/2026 thì đảo chìm chưa chắc lỗ, vì nhiều đơn khi đó chưa ghi ID quảng cáo.`], ['Hoa hồng ước tính', '(Doanh thu × 82% × 42% − tiền chi × 1,08) chia 1,01, đúng công thức của Phân tích Ads. Chưa trừ đơn hoàn thật.'],
        ['Độ cao đảo', `Theo ROAS. ROAS từ ${rs(Math.round((TRAN - .3) / CAO + d.hoa_von))} trở lên vẽ cao bằng nhau. Camp sát mức hòa vốn được vẽ nhích hẳn lên hoặc xuống mặt nước cho dễ phân biệt. Số ghi trên đảo luôn là số thật.`], ['Độ rộng đảo', `Diện tích theo tiền chi. Camp chi rất ít được vẽ to hơn tỷ lệ để còn nhìn thấy. Chỉ vẽ ${NHIEU} camp chi nhiều nhất, camp còn lại nằm ở Bảng số.`],
        ['Nên tăng', `Camp đang bật, ROAS từ ${rs(g.tot)}.`], ['Giảm, tắt', `Camp đang bật, có đơn nhưng ROAS dưới ${rs(g.toi_thieu)}. Mức này cao hơn hòa vốn nên có đảo nổi mà vẫn bị nhắc.`], ['Chưa ra đơn', 'Camp đang bật, đã chi mà chưa có đơn chốt nào gắn camp.'], ['Chi còn ít', `Chi dưới ${fmt.tien(g.chi)}: vẽ mờ, chưa kết luận.`],
        ['Đơn thiếu ID', 'Trước 09/12/2026 đơn chưa ghi đủ ID quảng cáo nên ROAS những ngày đó thấp hơn thật.'], ['Phần minh họa', 'Vị trí đảo, hình núi, sóng nước và đồng tiền bay lên chỉ để dễ nhìn, không phải số liệu.']].map(([a, b]) => html`<dt>${a}</dt><dd>${b}</dd>`)}</dl><p class="mo">Màn này chỉ gợi ý. Bật, tắt, đổi ngân sách vẫn do người phụ trách làm.</p></section>`);
  }

  // ---------- Sân khấu 3D ----------
  function dungSan() {
    const goc = document.createElement('div'); goc.className = 'bd-san da-san'; const nut = (d, t, k) => html`<button type="button" class="bd-v bd-to ${k === 'to' ? '' : 'bd-pz'}" ${k === 'to' ? new An('data-i="to"') : new An(`data-pz="${k}"`)} aria-label="${t}" title="${t}"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="${d}"/></svg></button>`;
    ve(goc, html`<canvas tabindex="0" role="img" aria-label="Mỗi chiến dịch là một hòn đảo: nổi trên mặt nước là có lãi, chìm là lỗ. Số đầy đủ ở mục Bảng số."></canvas><div data-i="nhan"></div>
      <section class="bd-trai" data-i="trai"><div class="bd-noi" data-i="noi"></div><div class="da-chinh" data-i="chinh"></div><div class="da-ba" data-i="ba"></div><p class="bd-y" data-i="y" aria-live="polite"></p><div class="bd-chieu da-viec" data-i="viec" role="group" aria-label="Việc nên làm">${Object.entries(VIEC).map(([k, v]) => html`<button type="button" data-v="${k}" style="--m:${v[1]}">${v[0]}<b></b></button>`)}</div><div class="bd-ds" data-i="ds"></div></section>
      <nav class="bd-phai" data-i="phai"><button type="button" class="bd-v" data-i="giua" hidden>Về toàn cảnh</button><button type="button" class="bd-v bd-gif" data-i="xuat" title="Tải màn đang xem thành ảnh động 4 giây"><span>Xuất </span>GIF</button>${nut('M8 3v10M3 8h10', 'Phóng to', '.72')}${nut('M3 8h10', 'Thu nhỏ', '1.39')}${goc.requestFullscreen ? nut('M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4', 'Toàn màn hình', 'to') : ''}</nav><p class="bd-meo" aria-hidden="true">Kéo để di chuyển, lăn để phóng, giữ chuột phải kéo để xoay</p>
      <footer class="bd-duoi" data-i="duoi"><div class="bd-chu" data-i="chu"></div><button type="button" class="bd-chay" data-i="chay"></button><div class="bd-truc" data-i="truc" role="slider" tabindex="0" aria-label="Xem tới ngày" aria-valuemin="1"><div data-i="cot"></div><div class="bd-kim" data-i="kim"><span></span></div><div class="bd-mach" data-i="mach"></div></div></footer>`);
    const Q = {}; $$('[data-i]', goc).forEach(e => Q[e.dataset.i] = e); const E = $('canvas', goc); let CA; try { CA = DaoCanh(E); } catch (x) { console.error(x); } if (!CA) return null;
    let W = 0, H = 0, L = { left: 0, top: 0 }, F1 = 60, DAO = [], VUNG = [], re = -1, ban = true, chat = 1; const hep = () => W <= 700, rd = (i, k) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };

    // Xếp đảo: đảo lớn ở giữa quần đảo, quần đảo lớn ở giữa biển. Vị trí tính theo cả khoảng nên phát lại không bị nhảy chỗ
    const goi = (ds, ho, bx) => { const da = []; for (const o of ds) { let x = 0, z = 0; for (let t = 0; t < 40000; t++) { const a = t * 2.39996, r = .16 * Math.sqrt(t); x = Math.cos(a) * r * bx; z = Math.sin(a) * r / bx; if (!da.some(d => Math.hypot(d.x - x, d.z - z) < d.r + o.r + ho)) break; } Object.assign(o, { x, z }); da.push(o); } return ds; };
    function xep() {
      const lon = Math.max(...S.thay.map(c => c.luy.chi[S.ND]), 1), N1 = new Map(); S.thay.forEach(c => { const k = c[S.gom] || 'Chưa rõ'; if (!N1.has(k)) N1.set(k, []); N1.get(k).push({ c, r: Math.max(.5, 2.3 * Math.sqrt(c.luy.chi[S.ND] / lon)) }); });
      const nh = [...N1].map(([ten, ds]) => { goi(ds, .22, 1.15); const xs = ds.flatMap(d => [d.x - d.r, d.x + d.r]), zs = ds.flatMap(d => [d.z - d.r, d.z + d.r]), cx = (Math.min(...xs) + Math.max(...xs)) / 2, cz = (Math.min(...zs) + Math.max(...zs)) / 2; ds.forEach(d => { d.x -= cx; d.z -= cz; }); return { ten, ds, r: Math.max(...ds.map(d => Math.hypot(d.x, d.z) + d.r)), chi: ds.reduce((t, d) => t + d.c.luy.chi[S.ND], 0) }; }).sort((a, b) => b.r - a.r);
      goi(nh, .95, 1.3); const cu = new Map(DAO.map(d => [d.c, d]));
      VUNG = nh.map(v => ({ x: v.x, z: v.z, r: v.r * 1.55 + .5, ten: v.ten, ds: v.ds.map(d => d.c), day: Math.max(...v.ds.map(d => d.z + d.r)) })); DAO = nh.flatMap(v => v.ds.map(d => { const o = cu.get(d.c); return { c: d.c, x: v.x + d.x, z: v.z + d.z, R: d.r, r: o ? o.r : 0, cao: o ? o.cao : -1.5, muc: o ? o.muc : 0, mo: o ? o.mo : 1, sang: 0, hat: rd(d.c.i + 1, 5) }; }));
      nhanMoi(); ban = true; toan(true); hien();
    }
    const dich = d => { const o = soCua(d.c), r = roas(o), m = muc(o), hv = S.d.hoa_von; return { r: d.R * Math.sqrt(o.chi / Math.max(1, d.c.luy.chi[S.ND])), cao: r == null ? -1.1 : r < hv ? Math.max(-1.1, -.24 - (hv - r) * .28) : Math.min(TRAN, .30 + (r - hv) * CAO), muc: r == null || r < hv ? 0 : r < S.d.nguong.toi_thieu ? 1 : r < S.d.nguong.tot ? 2 : 3, mo: m === 'it' ? 1 : 0, sang: S.chon === d.c.i ? 1 : 0 }; };

    // Nhãn: tên quần đảo, ROAS trên đỉnh đảo, thẻ khi trỏ hoặc chọn
    let nhan = []; const taoN = (lop, uu, p, lam) => { const e = document.createElement(lam ? 'button' : 'div'); e.className = lop; if (lam) { e.type = 'button'; e.onclick = lam; } Q.nhan.append(e); const n = { e, uu, p, dat(t) { if (t !== n.h) { e.innerHTML = n.h = t; n.W = 0; ban = true; } } }; nhan.push(n); return n; };
    function nhanMoi() { nhan.forEach(n => n.e.remove()); nhan = []; const chung = VUNG.length > 1 || S.gom !== 'ma'; VUNG.forEach((v, i) => { v.n = chung ? taoN('da-vung', 1e6 - i, () => [v.x, 0, v.day + .12]) : null; if (v.n) v.n.duoi = 1; }); DAO.forEach(d => { d.n = taoN('bd-t da-t', 1e3 + d.R, () => [d.x, Math.max(0, d.cao) + .12, d.z], () => bam(d.c.i)); d.n.d = d; }); }
    function veNhan() {
      VUNG.forEach(v => { if (!v.n) return; const o = cong(v.ds); v.n.dat(`${esc(v.ten)}<b>${o.chi ? 'ROAS ' + rs(roas(o)) : ''}</b>`); v.n.an1 = !o.chi; });
      DAO.forEach(d => { const o = soCua(d.c), m = muc(o), ro = d.c.i === S.chon || d.c.i === re; d.n.e.classList.toggle('c', ro); d.n.e.dataset.m = m === 'it' ? 'it' : roas(o) < S.d.hoa_von ? 'lo' : m; d.n.ro = ro; d.n.dat(ro ? `<span>${esc(d.c.ten)}</span><b>${o.don ? 'ROAS ' + rs(roas(o)) : 'chưa ra đơn'}</b><em>chi ${tr(o.chi)}${m === 'it' ? ', còn ít' : ''}</em>` : m === 'it' ? 'chi còn ít' : m === 'phi' ? '0 đơn' : rs(roas(o))); d.n.an1 = !o.chi; });
    }
    const khuat = d => { const q = CA.chieu([d.x, Math.max(0, d.cao), d.z]); return tim(q[0], q[1] + 1, true) !== d.c.i; }; // đảo khác che mất đỉnh thì giấu số, khỏi đọc nhầm
    function datNhan() {
      const g = goc.getBoundingClientRect(), da1 = ['trai', 'phai', 'duoi', 'chu'].map(i => Q[i]).concat(hep() ? [Q.y, Q.viec, Q.ds] : []).map(e => e.getBoundingClientRect()).filter(r => r.width && r.height).map(r => [r.left - g.left, r.top - g.top + (r.width > W * .9 && r.top - g.top > H / 2 ? 24 : 0), r.right - g.left, r.bottom - g.top]);
      for (const n of [...nhan].sort((a, b) => (b.ro ? 1 : 0) - (a.ro ? 1 : 0) || b.uu - a.uu)) {
        if (!n.W) { n.W = n.e.offsetWidth; n.H = n.e.offsetHeight; } const v = CA.chieu(n.p()), px = n.d ? n.d.r * F1 / v[2] : 99; let x = v[0] - n.W / 2, y = n.duoi ? v[1] : v[1] - n.H; if (n.ro) { x = Math.max(6, Math.min(W - n.W - 6, x)); y -= 4; }
        const an = n.an1 || v[2] < 1 || (n.duoi && [.08, .5, .92].some(k => tim(x + n.W * k, y + n.H / 2, true) >= 0)) || (n.d && !n.ro && (px < (hep() ? 13 : 19) || (n.d.mo > .5 && px < 40) || khuat(n.d))) || (!n.ro && (x < 4 || x + n.W > W - 4)) || y < 2 || y > H - 40 || da1.some(d => x < d[2] + 2 && x + n.W > d[0] - 2 && y < d[3] && y + n.H > d[1]); if (!an) da1.push([x, y, x + n.W, y + n.H]);
        if (n.an !== an) { n.an = an; n.e.style.opacity = an ? 0 : 1; if (n.d) n.e.tabIndex = an ? -1 : 0; } n.x = x; n.y = y; n.e.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;
      }
    }

    // Khối bên trái: mọi con số cùng một mốc S.n
    function hien() {
      const T = cong(S.C), c = S.C[S.chon], o = c ? soCua(c) : T, hh = hoaHong(o), m = muc(o); goc.classList.toggle('mot', !!c); const thieu = S.d.thieu_id && hh < 0; goc.classList.toggle('lo', hh < 0 && !thieu); goc.classList.toggle('thieu', thieu); // đơn cũ thiếu ID thì âm chưa chắc là lỗ
      ve(Q.noi, c ? html`<b class="da-camp" title="${c.ten}">${c.ten}</b><button type="button" class="bd-v" data-bo>Bỏ chọn</button>` : html`<b>Mọi chiến dịch</b><span>${khoang()}</span>`);
      ve(Q.chinh, html`<span>${o.chi || o.dt ? thieu ? 'Chưa đủ ID đơn, chưa kết luận lỗ' : hh < 0 ? 'Đang lỗ, hoa hồng ước tính' : 'Đang lãi, hoa hồng ước tính' : 'Chưa có số'}</span><b>${tr(hh)}</b>`);
      ve(Q.ba, [['Tiền chi', tr(o.chi)], ['Doanh thu gắn camp', tr(o.dt)], ['ROAS', rs(roas(o))]].map(([a, b]) => html`<div><span>${a}</span><b>${b}</b></div>`));
      const co1 = S.C.filter(x => x.luy.chi[S.n] > 0), xet = co1.filter(x => soCua(x).chi >= S.d.nguong.chi), lai = xet.filter(x => roas(soCua(x)) >= S.d.hoa_von).length, an = cong(S.an), bat1 = S.C.filter(x => x.bat), loBat = xet.filter(x => x.bat && roas(soCua(x)) < S.d.hoa_von).length;
      ve(Q.y, c ? '' : html`${so(lai)} camp nổi là lãi, ${so(xet.length - lai)} camp chìm ${S.d.thieu_id ? 'dưới hòa vốn' : 'là lỗ'}.<small>${bat1.length ? `Đang bật ${so(bat1.length)} camp, ${loBat ? `${so(loBat)} camp dưới hòa vốn` : 'không camp nào đủ chi mà lỗ'}. ` : 'Không camp nào đang bật. '}${co1.length > xet.length ? `Thêm ${so(co1.length - xet.length)} camp chi dưới ${tr(S.d.nguong.chi)}, chưa kết luận. ` : ''}${an.chi && !hep() ? `Chỉ vẽ ${NHIEU} camp chi nhiều nhất.` : ''}</small>`);
      const V = Object.fromEntries(Object.keys(VIEC).map(k => [k, dsViec(k)])); $$('[data-v]', Q.viec).forEach(b => { b.setAttribute('aria-pressed', String(b.dataset.v === S.viec)); b.lastElementChild.textContent = so(V[b.dataset.v].length); });
      if (c) ve(Q.ds, html`<p class="da-tt"><span class="${NHAN[m][1]}">${NHAN[m][0]}</span>${c.bat ? { tang: VIEC.tang[2], giam: VIEC.giam[2], phi: VIEC.phi[2] }[viecCua(o)] || (m === 'dat' ? 'Giữ nguyên' : 'Chưa đủ chi để kết luận') : 'Camp đã tắt'}</p>${[['Đơn chốt', so(o.don)], ['Chi mỗi đơn', o.don ? fmt.tien(Math.round(o.chi / o.don)) : '–'], ['ROAS cần để hòa vốn', rs(S.d.hoa_von)], ['Tiền chi', fmt.tien(o.chi), 1], ['Doanh thu', fmt.tien(o.dt), 1], c.ngan_sach && ['Ngân sách mỗi ngày', fmt.tien(c.ngan_sach)], ['Đã chạy', c.tuoi ? `${so(c.tuoi)} ngày` : '–', 1], ['Mã, Page', [c.ma, c.page].filter(Boolean).join(', '), 1], ['Tài khoản', c.tk, 1]].filter(Boolean).map(r => html`<div class="bd-h ${r[2] ? 'da-phu' : ''}"><em>${r[0]}</em><span>${r[1]}</span></div>`)}<button type="button" class="bd-v da-mo" data-pt="${c.i}">Mở trong Phân tích Ads</button>`);
      else { const ds = V[S.viec], cho = Math.max(2, Math.min(7, Math.floor((H - 172 - Q.trai.offsetTop - Q.ds.offsetTop) / 32))), mx = Math.max(...ds.map(x => S.viec === 'tang' ? Math.abs(hoaHong(soCua(x))) : soCua(x).chi), 1);
        ve(Q.ds, ds.length ? html`${ds.slice(0, cho).map(x => { const y = soCua(x), v = S.viec === 'tang' ? hoaHong(y) : y.chi; return html`<button type="button" class="bd-h" data-c="${x.i}" title="${x.ten}" style="--w:${(Math.abs(v) / mx * 100).toFixed(1)}%;--m:${VIEC[S.viec][1]}"><i>${x.ten}</i><span>${S.viec === 'phi' ? 'chi ' + tr(y.chi) : 'ROAS ' + rs(roas(y))}</span></button>`; })}${ds.length > cho ? html`<p class="bd-it">Còn ${so(ds.length - cho)} camp, xem ở Bảng số.</p>` : ''}` : html`<p class="bd-it">Không có camp đang bật nào thuộc nhóm này.</p>`); }
      veNhan(); if (!S.phat) veCot(); ban = true;
    }
    on(goc, 'click', '[data-bo]', () => bam(-1)); on(Q.ds, 'click', '[data-c]', b => bam(+b.dataset.c));
    // Máy tính: bấm để xem danh sách. Điện thoại không đủ chỗ cho danh sách nên mỗi lần bấm bay tới camp kế tiếp của nhóm
    on(Q.viec, 'click', '[data-v]', b => { S.viec = b.dataset.v; if (!hep()) return hien(); const ds = dsViec(S.viec); if (!ds.length) return hien(), App.toast('Không có camp đang bật nào thuộc nhóm này'); bam(ds[(ds.findIndex(c => c.i === S.chon) + 1) % ds.length].i, true); });

    // Trục ngày: cột chi và doanh thu từng ngày, cùng một thang tiền
    function veCot() {
      const T = S.d.ngay.map((_, i) => [S.C.reduce((t, c) => t + c.chi[i], 0), S.C.reduce((t, c) => t + c.dt[i], 0), S.C.reduce((t, c) => t + c.don[i], 0)]), m = Math.max(...T.map(t => Math.max(t[0], t[1])), 1), b0 = [1, 2, 7, 14, 28].find(b => S.ND / b <= (hep() ? 5 : 12)) || 56, cot = (k, x, w, f) => T.map((t, i) => `<rect x="${i + x}" y="${50 - t[k] / m * 48}" width="${w}" height="${t[k] / m * 48}" fill="${f}" opacity="${i < S.n ? 1 : .28}"/>`).join('');
      S.T = T; Q.cot.innerHTML = `<svg viewBox="0 0 ${S.ND} 52" preserveAspectRatio="none" aria-hidden="true">${cot(1, .16, .68, '#5fc9a4')}${cot(0, .30, .40, '#ffc861')}</svg>` + Array.from({ length: Math.ceil(S.ND / b0) }, (_, i) => i * b0).map(i => `<span class="n" style="left:${(i + .5) / S.ND * 100}%">${ngay(i)}</span>`).join('');
      Q.truc.setAttribute('aria-valuemax', S.ND); Q.truc.setAttribute('aria-valuenow', S.n); Q.truc.setAttribute('aria-valuetext', `Cộng dồn tới ${ngay(S.n - 1)}`);
    }
    const nX = e => { const r = Q.truc.getBoundingClientRect(); return Math.max(0, Math.min(S.ND - 1, Math.floor((e.clientX - r.left) / r.width * S.ND))); }, toi1 = n => { S.kim = n; if (n !== S.n) { S.n = n; hien(); } }; let keoT = false;
    Q.truc.onpointerdown = e => { dung(); keoT = true; Q.truc.setPointerCapture(e.pointerId); toi1(nX(e) + 1); }; Q.truc.onpointerup = () => { keoT = false; }; Q.truc.onpointerleave = Q.truc.onpointercancel = () => { keoT = false; Q.mach.style.display = 'none'; };
    Q.truc.onpointermove = e => { const i = nX(e), t = S.T?.[i]; if (!t) return; if (keoT) toi1(i + 1); Q.mach.style.display = 'block'; Q.mach.style.left = Math.max(14, Math.min(84, (i + .5) / S.ND * 100)) + '%'; Q.mach.textContent = `Riêng ${ngay(i)}: chi ${tr(t[0])}, doanh thu ${tr(t[1])}, ${so(t[2])} đơn`; };
    Q.truc.onkeydown = e => { const d = { ArrowRight: 1, ArrowLeft: -1, Home: -999, End: 999 }[e.key]; if (!d) return; e.preventDefault(); dung(); toi1(Math.max(1, Math.min(S.ND, S.n + d))); };
    const nutChay = p => { Q.chay.innerHTML = p ? '<svg viewBox="0 0 16 16"><path d="M3 2h4v12H3zM9 2h4v12H9z"/></svg>' : '<svg viewBox="0 0 16 16"><path d="M4 1.5l10.500 6.500-10.500 6.500z"/></svg>'; Q.chay.setAttribute('aria-label', p ? 'Dừng' : 'Phát lại từng ngày'); };
    function dung() { if (!S.phat) return; S.phat = false; S.kim = S.n; nutChay(false); veCot(); } const phat = () => { S.phat = true; S.kim = S.n >= S.ND ? .01 : S.n; S.n = Math.max(1, Math.ceil(S.kim)); nutChay(true); veCot(); hien(); }; Q.chay.onclick = () => S.phat ? dung() : phat();
    if (Q.to) { Q.to.onclick = () => document.fullscreenElement ? document.exitFullscreen() : goc.requestFullscreen(); goc.addEventListener('fullscreenchange', () => { Q.to.title = document.fullscreenElement ? 'Thu nhỏ' : 'Toàn màn hình'; Q.to.setAttribute('aria-label', Q.to.title); }); }

    // Máy quay
    const mq = { x: 0, z: 0, y: 0, p: .70, d: 60 }, mg = { ...mq }, md = { ...mq }; let nhip = 3, hoat = 0, D0 = 60;
    const chep = () => { Object.assign(mg, md); Object.assign(mq, md); };
    /* Tìm chỗ đứng gần nhất mà cả biển đảo nằm gọn trong phần trống của khung, không bị khối số che */
    function toan(ngayLap) {
      if (!W || !DAO.length) return; Q.giua.hidden = true; const g = goc.getBoundingClientRect(), t = Q.trai.getBoundingClientRect(), tr0 = hep() ? 12 : t.right - g.left + 58, ph = W - (hep() ? 12 : 26), tren = hep() ? 176 : 66, day = H - (hep() ? 226 : 144), c = { x: 0, z: 0, y: 0, p: hep() ? .62 : .70, d: 60 };
      const khung = () => { CA.may(c); let a = 1e9, b = -1e9, e = 1e9, f = -1e9; for (const d of DAO) for (const [i, j, y] of [[-1, 0, 0], [1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, Math.max(0, dich(d).cao) + .5]]) { const q = CA.chieu([d.x + i * d.R, y, d.z + j * d.R]); a = Math.min(a, q[0]); b = Math.max(b, q[0]); e = Math.min(e, q[1]); f = Math.max(f, q[1]); } return [a, b, e, f]; };
      for (let i = 0; i < 14; i++) { const [a, b, e, f] = khung(), u = CA.cham((a + b) / 2, (e + f) / 2), v = CA.cham((tr0 + ph) / 2, (tren + day) / 2); if (u && v) { c.x += u[0] - v[0]; c.z += u[1] - v[1]; } c.d = Math.max(12, Math.min(150, c.d * (.35 + .65 * Math.max((b - a) / (ph - tr0), (f - e) / (day - tren))))); }
      D0 = c.d; Object.assign(md, c); nhip = 3.4; hoat = performance.now(); if (yen || ngayLap === 'ngay') chep(); CA.may(mq);
    }
    Q.giua.onclick = () => { S.chon >= 0 ? bam(-1) : toan(); };
    function bam(i, giu) {
      S.chon = S.chon === i && !giu ? -1 : i; hien(); const d = DAO.find(x => x.c.i === S.chon); if (S.chon < 0) return toan(); Q.giua.hidden = false; if (!d) return;
      const c = { x: d.x, z: d.z, y: md.y, p: .92, d: Math.max(13, Math.min(D0, 13 + d.R * 5 + Math.max(0, dich(d).cao - 1.6) * (hep() ? 7 : 4))) }; CA.may(c); const u = CA.cham(hep() ? W / 2 : (W + 330) / 2, H * .50); if (u) { c.x += d.x - u[0]; c.z += d.z - u[1]; } CA.may(mq); Object.assign(md, c); nhip = 3.4; hoat = performance.now(); if (yen) chep();
    }
    const ngon = new Map(); let da = 0, daXoay = false, moc = null; const XY = e => [e.clientX - L.left, e.clientY - L.top], cg = () => { hoat = performance.now(); nhip = 24; Q.giua.hidden = false; }, gh = v => Math.max(-34, Math.min(34, v)), doi1 = (x, z) => { const h = md.d * .4, g = v => Math.max(-h, Math.min(h, v)); md.x = gh(md.x + g(x)); md.z = gh(md.z + g(z)); };
    const keo = (a, b, c, d) => { const p = CA.cham(a, b), q = CA.cham(c, d); if (p && q) doi1(p[0] - q[0], p[1] - q[1]); }, zoom = (k, x, y) => { const d = Math.max(9, Math.min(D0 * 1.5, md.d * k)), n = d / md.d, p = x === undefined ? null : CA.cham(x, y); md.d = d; if (p) doi1((p[0] - md.x) * (1 - n), (p[1] - md.z) * (1 - n)); };
    /* Đảo dưới con trỏ: dò tia nhìn từ đỉnh xuống mép nước, đảo gần mắt nhất thắng */
    const tim = (px, py, dat) => { const nb = !dat && nhan.find(n => n.d && !n.an && n.x <= px && px <= n.x + n.W && n.y <= py && py <= n.y + n.H); if (nb) return nb.d.c.i; let kq = -1, gan = -1e9; for (const d of DAO) { if (d.r < .1) continue; for (let i = 0; i <= 5; i++) { const k = i / 5, y = Math.max(0, d.cao) * k, q = CA.cham(px, py, y); if (q && Math.hypot(q[0] - d.x, q[1] - d.z) < d.r * (.95 - .78 * k)) { const g = d.x * Math.sin(mq.y) + d.z * Math.cos(mq.y); if (g > gan) { gan = g; kq = d.c.i; } break; } } } return kq; };
    E.onpointerdown = e => { L = E.getBoundingClientRect(); E.setPointerCapture(e.pointerId); ngon.set(e.pointerId, XY(e)); if (ngon.size === 1) da = 0; }; E.onpointerup = E.onpointercancel = e => { const n = ngon.size; ngon.delete(e.pointerId); if (n === 1 && da < 6 && e.type === 'pointerup') { const i = tim(...XY(e)); if (i >= 0) bam(i); } };
    E.onpointermove = e => {
      const c = ngon.get(e.pointerId); if (!c) { L = E.getBoundingClientRect(); moc = e.pointerType === 'touch' ? null : XY(e); hoat = Math.max(hoat, performance.now() - 1500); return; } const [ex, ey] = XY(e), dx = ex - c[0], dy = ey - c[1]; da += Math.hypot(dx, dy); if (da < 6 && ngon.size === 1) return void ngon.set(e.pointerId, [ex, ey]); cg();
      if (ngon.size === 2) { const [u, v] = [...ngon.values()], t = () => [(u[0] + v[0]) / 2, (u[1] + v[1]) / 2, Math.hypot(u[0] - v[0], u[1] - v[1]), Math.atan2(v[1] - u[1], v[0] - u[0])], m = t(); c[0] = ex; c[1] = ey; const n = t(); keo(m[0], m[1], n[0], n[1]); zoom(m[2] / (n[2] || 1), n[0], n[1]); md.y += Math.atan2(Math.sin(n[3] - m[3]), Math.cos(n[3] - m[3])); }
      else { if (e.buttons & 6 || e.shiftKey || e.ctrlKey) { md.y -= dx * .005; md.p = Math.max(.12, Math.min(1.08, md.p - dy * .004)); daXoay = true; } else keo(c[0], c[1], ex, ey); c[0] = ex; c[1] = ey; }
    };
    E.oncontextmenu = e => e.preventDefault(); E.onpointerleave = () => { moc = null; }; E.addEventListener('wheel', e => { e.preventDefault(); L = E.getBoundingClientRect(); cg(); zoom(Math.exp(e.deltaY * .0011), ...XY(e)); }, { passive: false }); $$('[data-pz]', goc).forEach(b => b.onclick = () => { cg(); nhip = 7; zoom(+b.dataset.pz); });
    E.onkeydown = e => { const k = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key], z = { '+': .8, '=': .8, '-': 1.25 }[e.key]; if (!k && !z) return; e.preventDefault(); cg(); nhip = 7; if (z) return zoom(z); const b = md.d * .06, c = Math.cos(md.y), n = Math.sin(md.y); doi1((k[0] * c + k[1] * n) * b, (k[1] * c - k[0] * n) * b); };
    goc.addEventListener('keydown', e => { if (e.key === 'Escape' && S.chon >= 0) { e.stopPropagation(); bam(-1); } });

    // Khung hình
    let truoc = 0, dem = 0, tVe = 0, tAnh = 0, cham = 0, dangVong = false, xuat = false, hen = 0, mat = 0, hatS = 0, XU = [];
    function co() { W = goc.clientWidth; H = goc.clientHeight; if (!W || !H) return; F1 = H / 2 / Math.tan(Math.PI / 12); nhan.forEach(n => n.W = 0); ban = true; CA.co(W, H, Math.min(devicePixelRatio, chat ? 1.5 : 1), 0, 0); }
    function khung(d) { // tiến d giây rồi vẽ đúng một khung
      dem++; if (!yen) tAnh += d; const em = yen ? 1 : 1 - Math.exp(-d * 5);
      if (S.phat) { S.kim = Math.min(S.ND, S.kim + d * Math.max(.75, S.ND / 14)); const n = Math.max(1, Math.ceil(S.kim)); if (n !== S.n) { S.n = n; hien(); veCot(); } if (S.kim >= S.ND) dung(); }
      let doi = 0; for (const o of DAO) { const t = dich(o); for (const k of ['r', 'cao', 'muc', 'mo', 'sang']) { const x = (t[k] - o[k]) * em; o[k] += x; doi += Math.abs(x); } }
      const e2 = yen ? 1 : 1 - Math.exp(-d * nhip); for (const k in mq) { mg[k] += (md[k] - mg[k]) * e2; const x = (mg[k] - mq[k]) * e2; mq[k] += x; doi += Math.abs(x) * 4; } CA.may(mq);
      if (dem % 3 === 0 && !ngon.size) { const r = moc && !xuat ? tim(moc[0], moc[1]) : -1; if (r !== re) { re = r; E.style.cursor = re >= 0 ? 'pointer' : 'grab'; veNhan(); } }
      if (ban || doi > .002) { ban = false; datNhan(); }
      if (!yen) { hatS += d * (S.phat ? 9 : 2.2); while (hatS > 1) { hatS--; const n = S.phat ? S.n - 1 : -1, w = DAO.map(o => n < 0 ? o.c.luy.don[S.n] : o.c.don[n]), t = w.reduce((a, b) => a + b, 0); if (!t || XU.length > 26) continue; let x = Math.random() * t, i = 0; while ((x -= w[i]) > 0) i++; XU.push({ o: DAO[i], s: 0, a: Math.random() * 6.28, k: .5 + Math.random() }); } XU = XU.filter(x => (x.s += d / 2.6) < 1); }
      CA.ve({ t: tAnh, xa: mq.d, chon: S.chon >= 0, dao: DAO, vung: VUNG, xu: XU.map(x => { const r = x.o.r * .22 * (1 + x.s); return [x.o.x + Math.cos(x.a + x.s) * r, Math.max(0, x.o.cao) + .15 + x.s * 1.7, x.o.z + Math.sin(x.a + x.s) * r, Math.min(1, x.s * 6, (1 - x.s) * 2.5) * .9 * (S.chon >= 0 && x.o.c.i !== S.chon ? .3 : 1), (x.s * x.k * 2) % 1]; }) });
      const w = Q.kim._w ||= Q.truc.clientWidth, kx = Math.min(1, S.kim / S.ND) * w, sp = Q.kim.firstElementChild, k = `Tới ${ngay(S.n - 1)}, cộng dồn ${so(S.n)} ngày`; if (sp.textContent !== k) { sp.textContent = k; Q.kim._n = sp.offsetWidth / 2; } Q.kim.style.transform = `translateX(${kx.toFixed(1)}px)`; sp.style.marginLeft = Math.max(0, Q.kim._n - kx - 50) - Math.max(0, kx + Q.kim._n - w - (hep() ? 6 : 20)) + 'px';
      if (dem % 8 === 0) { const g = S.chon >= 0 || md.d < D0 * .94; goc.classList.toggle('gan', g); goc.classList.toggle('meo', g && !daXoay); }
    }
    function vong(t) {
      if (!goc.isConnected || !W) { dangVong = false; mat ||= setTimeout(boSan, 60000); return; } requestAnimationFrame(vong); if (xuat) { truoc = t; return; }
      if (!S.phat && t - hoat > 2500 && t - tVe < 30) return; tVe = t; const thuc = (t - truoc) / 1000; truoc = t; if ((S.phat || t - hoat < 2500) && dem > 60 && !document.hidden) { cham = cham * .97 + thuc * .03; if (cham > .034 && chat) { chat = 0; co(); } } khung(Math.min(.06, thuc)); // đứng yên thì 30 hình một giây là đủ mượt
    }
    const batVong = () => { clearTimeout(mat); mat = 0; if (!dangVong && goc.isConnected && W) { dangVong = true; truoc = performance.now(); requestAnimationFrame(vong); } };
    const theo = new ResizeObserver(() => { const w0 = W, h0 = hep(); Q.kim._w = 0; co(); if (!W) return; batVong(); clearTimeout(hen); hen = setTimeout(() => { if (!w0 || hep() !== h0) xep(); else { hien(); if (S.chon < 0) toan(); } if (!w0) { toan('ngay'); mq.d = mg.d = D0 * 1.3; E.style.opacity = 1; } }, w0 ? 150 : 0); }); theo.observe(goc);
    function boSan() { mat = 0; if (goc.isConnected || SAN?.goc !== goc) return; theo.disconnect(); CA.huy(); SAN = null; } // quá một phút không ai xem
    E.addEventListener('webglcontextlost', e => { e.preventDefault(); if (SAN?.goc !== goc) return; SAN = null; W = 0; theo.disconnect(); if (goc.isConnected) { doiTab('bang'); App.toast('Bản đồ 3D vừa bị máy tắt, đã chuyển sang Bảng số', 'loi'); } });

    // Xuất ảnh động: ngừng vòng vẽ, bộ xuất tự gọi từng khung
    const veMot = ms => khung(ms / 1000);
    Q.xuat.onclick = async () => {
      if (xuat) return; const chu = Q.xuat.innerHTML; Q.xuat.disabled = true; Q.xuat.textContent = '0%';
      try { if (!window.AnhDong) await the('script', { src: GOC + '/js/anh-dong.js' }); xuat = true; const ten = `ban-do-chien-dich-${S.d.tu}-${S.d.den}.gif`, kq = await AnhDong({ goc, cv: E, ve: veMot, ten, giay: 4, hinhGiay: 10, bo: ['.bd-phai', '.bd-meo', '.bd-mach'], tien: (i, n) => { Q.xuat.textContent = `${hep() ? '' : 'Đang tạo '}${Math.round(i / n * 100)}%`; } }); AnhDong.tai(kq, ten); App.toast(`Đã tải ảnh động ${vn(kq.size / 1048576, 1)} MB`); }
      catch (e) { App.toast(e.message || 'Chưa xuất được ảnh động', 'loi'); } finally { xuat = false; ban = true; Q.xuat.disabled = false; Q.xuat.innerHTML = chu; }
    };

    ve(Q.chu, html`${[['#3f9a62', 'Đảo nổi: đang lãi'], ['#ffc861', 'Đỉnh vàng: ROAS tốt'], ['#e2685a', 'Đảo chìm: dưới hòa vốn']].map(([m, t]) => html`<p><i style="background:${m}"></i>${t}</p>`)}<p data-hv></p><p><i style="background:#ffc861"></i><i style="background:#5fc9a4;margin-left:-3px"></i>Cột: chi, doanh thu mỗi ngày</p>`);
    function nap() { $('[data-hv]', Q.chu).innerHTML = `<i style="background:#2f7f98"></i>Mặt nước: hòa vốn, ROAS ${rs(S.d.hoa_von)}`; XU = []; re = -1; nutChay(false); if (W) xep(); }
    const sanK = { goc, nap, xep: () => xep(), dung, veMot, tt: () => ({ de: DAO.reduce((n, a, i) => n + DAO.slice(i + 1).filter(b => Math.hypot(a.x - b.x, a.z - b.z) < a.R + b.R).length, 0), cham, chat, dao: DAO.length, n: S.n, mq: { ...mq } }) }; nap(); return sanK;
  }

  /* Cho bộ kiểm đối chiếu số trên màn với máy chủ */
  App.daoAds = { kiem: () => { const T = cong(S.C); return { n: S.n, ...T, roas: roas(T), hoa_hong: hoaHong(T), viec: Object.fromEntries(Object.keys(VIEC).map(k => [k, dsViec(k).length])), san: SAN?.tt() }; }, san: () => SAN };
})();
