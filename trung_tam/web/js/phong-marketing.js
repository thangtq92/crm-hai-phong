'use strict';
/* Phòng Marketing, Phòng Media, Phòng Quảng cáo (phong_marketing.py): Toàn cảnh có hình luồng việc, mỗi bước một màn riêng (pmk-buoc.js, pmk-canh.js). Việc thật nằm ở dự án Dịch vụ, màn này chỉ đếm và chỉ đường.
   Số nào chưa hỏi được thì ghi Chưa có, không thay bằng 0 */
(() => {
  const DOI = { mkt: ['Phòng Marketing', 'Từ chiến lược tới bán hàng', 'phong-marketing', ['chien-dich', 'Mở chiến dịch']], media: ['Phòng Media', 'Ảnh, video, xây kênh, video quảng cáo', 'phong-media', ['phong-media', 'Mở bảng làm video']], qc: ['Phòng Quảng cáo', 'Chọn hàng, lên camp, trực số, tính lãi thật', 'phong-quang-cao'] }, MUC = { do: 'do', vang: 'vang' };
  const tt = v => !v.nay ? 'chua' : v.nay.dang ? 'dang' : v.nay.hong ? 'loi' : v.nay.cho ? 'cho' : '';
  const noi = (v, d) => { const n = v.nay; return !d.co_so ? 'Chưa có số' : !n ? 'Chưa nạp vào dự án' : !n.bat ? 'Đang tắt' : n.dang ? `Đang làm ${fmt.so(n.dang)} việc` : n.cho ? `${fmt.so(n.cho)} việc chờ duyệt` : n.hong ? `${fmt.so(n.hong)} lượt bị dừng` : n.dat7 ? `Tuần này xong ${fmt.so(n.dat7)} việc` : n.cuoi ? `Lần gần nhất ${fmt.gio(n.cuoi)}` : 'Sẵn sàng, chưa có việc'; };
  const mat = v => html`<img class="pmk-mat" src="/tt/img/dt-${v.ma}.svg" alt="" width="72" height="72" loading="lazy">`;
  /* Bốn thợ làm ra ấn phẩm nhận đơn ở thẻ Ấn phẩm ngay tại phòng, vai khác nhận ở Trợ lý chuyên môn của dự án */
  const giao = (d, v) => v.ma.startsWith('media-lam-') ? pmkDuong(d.doi, { da: d.chon.join(), the: 'an-pham', dat: v.ma.slice(10).replace('-', '_') }) + '&xuong={ma}' : `/{ma}/#tro-ly-cm?skill=${v.ma}`;
  let nay_ = null; /* số mới nhất, để bảng chọn dự án biết tên và logo */
  on(document, 'click', '[data-pmk-den]', b => App.menu(b, b.dataset.pmkO.split(',').map(m => nay_?.du_an.find(x => x.ma === m)).filter(Boolean).map(x => ({ ten: x.ten, anh: x.logo, icon: 'hop', lam: () => { b.closest('dialog')?.close(); pmkMo(b.dataset.pmkDen.replace('{ma}', x.ma)); } }))));
  const hoSo = (d, v) => App.modal({ tieuDe: `${v.nguoi}, ${v.ten}`, huongDan: 'phong-marketing', than: html`<div class="pmk-hs">${mat(v)}<div><b>${v.viec}.</b><p class="mo">${noi(v, d)}</p></div></div>
    <dl class="pmk-dl"><div><dt>Chất lượng</dt><dd>${d.co_so ? v.chat.chu : 'Chưa có số'}</dd></div><div><dt>Nhận</dt><dd>${v.nhan}</dd></div><div><dt>Trả</dt><dd>${v.tra}</dd></div><div><dt>Không làm</dt><dd>${v.khong}</dd></div>
    ${v.buoc.length ? html`<div><dt>Bước</dt><dd>${v.buoc.map(n => d.buoc[n - 1].ten).join(', ')}</dd></div>` : ''}</dl>
    ${d.da && d.co_so ? html`<p class="pmk-nut">${pmkDen(v.nay ? v.o : d.dv, v.nay ? giao(d, v) : '/{ma}/#tro-ly-cm?tab=kho', html`${icon(v.nay ? 'them' : 'dich')}<span>${v.nay ? 'Giao việc' : 'Nạp đội vào dự án'}</span>`, 'nut chinh')}</p>` : ''}` });
  const nghen = ds => html`<ul class="pmk-nghen">${ds.map(n => html`<li><a href="${n.dich}" class="${MUC[n.muc] || ''}"><b>${n.chu}</b><span>${n.cach}</span></a></li>`)}</ul>`;
  const khach = d => html`<section class="khoi"><div class="khoi-dau"><h2>Khách để lại tin, ${d.khach.ngay} ngày</h2><a href="#khach-web">Mở danh sách</a></div><dl class="pmk-so">${[['Mới', 'moi'], ['Đã liên hệ', 'goi'], ['Hẹn trao đổi', 'hen'], ['Đã chốt', 'chot']].map(([t, k]) => html`<div><dt>${t}</dt><dd class="so">${fmt.so(d.khach.tt[k])}</dd></div>`)}</dl></section>`;
  const nganh = d => html`<section class="khoi"><div class="khoi-dau"><h2>Bán CRM theo ngành</h2><small class="mo">${d.khach.ngay} ngày qua</small></div><div class="bang the"><table><thead><tr><th>Ngành</th><th>Khách để lại tin</th><th>Đã chốt</th><th>Mã gắn vào link</th></tr></thead><tbody>${[...d.nganh].sort((a, b) => b.khach - a.khach).map(n => html`<tr>
    <td class="dau-the"><b>${n.ten}</b><small class="mo">${n.vi_du}</small></td><td data-nhan="Khách để lại tin" class="so">${fmt.so(n.khach)}</td><td data-nhan="Đã chốt" class="so">${fmt.so(n.chot)}</td><td data-nhan="Mã gắn vào link"><button type="button" class="nut pmk-ma" data-chep="utm_campaign=nganh-${n.k}">${icon('chep')}<span>nganh-${n.k}</span></button></td></tr>`)}</tbody></table></div>
    <p class="mo">Bấm mã để chép, dán vào cuối link landing khi đăng bài hay chạy quảng cáo. Khách vào từ link đó sẽ được đếm đúng ngành.</p></section>`;
  /* Màn Xưởng ấn phẩm của dự án, mở ngay tại phòng: cùng mã với dự án (loi/web/js/dv-an-pham*.js), dữ liệu và quyền vẫn do dự án đó giữ, không gộp dữ liệu hai dự án */
  const xuong = async (el, noi, d, q, them) => {
    ve(noi, html`<p class="mo">Đang mở Xưởng ấn phẩm</p>`);
    try {
      for (const t of ['dich-vu', 'dv-marketing', 'dv-tro-ly-cm', 'dv-an-pham']) { const css = `/tt/css/${t}.css`; if (!$(`link[href="${css}"]`)) await new Promise((ok, hong) => document.head.append(Object.assign(document.createElement('link'), { rel: 'stylesheet', href: css, onload: ok, onerror: hong }))); }
      for (const t of ['dv-em', 'dv-mkt-chung', 'dv-tc-chung', 'dv-tc-chu', 'dv-tc-gui', 'dv-an-pham', 'dv-an-pham-dat', 'dv-an-pham-mot']) await taiJs(`/tt/js/${t}.js`);
      if (!noi.isConnected) return;
      const o1 = document.createElement('div'); ve(noi, ''); noi.append(o1); await Ap.man(o1, q, `/${d.da.ma}`, { nut: $('[data-pmk-dat]', el), them });
    } catch (e) { ve(noi, html`<p class="nhac vang">${icon('canh')}<span>${e.ma === 403 ? 'Bạn chưa có quyền mở Ấn phẩm của dự án này.' : `Chưa mở được Xưởng ấn phẩm. ${e.message || 'Tải lại trang rồi thử lại.'}`}</span></p>`); }
  };
  /* Thẻ Ấn phẩm chỉ xem một dự án một lúc, nên đây là chỗ chọn dự án duy nhất của thẻ */
  const chonXuong = (d, loc, dv = d.du_an.filter(x => x.loai === 'dich_vu')) => dv.length < 2 ? html`<b>${d.da.ten}</b>` : html`<nav class="pmk-o" aria-label="Chọn dự án">${dv.map(x => html`<a class="nut" href="${pmkDuong(d.doi, { da: loc, the: 'an-pham', xuong: x.ma })}" ${x.ma === d.da.ma ? html`aria-current="page"` : ''}>${LocDa.logo(x)}<span>${x.ten}</span></a>`)}</nav>`;
  const NHIP = 45000; /* mili giây hỏi lại số một lần; ẩn thẻ trình duyệt thì ngừng */
  const veDoi = async (doi, el, q) => {
    const hoi = () => ({ doi, da: xem }), oVai = d => v => html`<li><button type="button" class="${d.co_so ? tt(v) : ''}" data-pmk-vai="${v.ma}">${mat(v)}<b>${v.nguoi}</b><small>${v.ngan}</small><span>${noi(v, d)}</span></button></li>`;
    const anPham = pmkNoi(doi, q).the === 'an-pham'; let xem = q.da;
    let d = await api.get('/tt/api/phong-marketing', hoi()), S = null;
    q.da = xem = d.chon.join(); /* phòng này không có dự án đang lọc thì link đi tiếp cũng bỏ lọc */
    if (anPham) { /* dự án đang mở ở xuong, để riêng với bộ lọc da: rời thẻ này thì phòng vẫn lọc như trước. Số ở hàng bước theo dự án đang mở */
      const ma = d.du_an.some(x => x.loai === 'dich_vu' && x.ma === q.xuong) ? q.xuong : d.da?.ma;
      if (ma && (d.dv.length > 1 || ma !== d.da?.ma)) { xem = ma; d = await api.get('/tt/api/phong-marketing', hoi()); }
    }
    nay_ = d; let cu = ''; const nay = pmkNoi(doi, q), b = d.buoc[nay.n - 1], viec = !b && d.da && DOI[doi][3], toanCanh = !b && !nay.the;
    const doiAgent = () => html`<section class="khoi"><div class="khoi-dau"><h2>Đội ${fmt.so(d.vai.length)} agent</h2><small class="mo">Bấm vào một agent để xem việc và giao việc</small></div>${[{ so: 0, ten: 'Leader' }, ...d.buoc].map(x => { const ds = d.vai.filter(v => (v.buoc[0] || 0) === x.so); return ds.length ? html`<h3 class="pmk-nhom">${x.so ? `Bước ${x.so}. ` : ''}${x.ten}</h3><ul class="pmk-doi">${ds.map(oVai(d))}</ul>` : ''; })}</section>`;
    const tom = () => { const dem = pmkDem(d, d.vai), cho = d.cong.reduce((a, c) => c.cho == null ? a : (a || 0) + c.cho, null); return pmkTom([['Việc đội đang làm', dem('dang')], ['Bài của agent chờ duyệt', dem('cho')], ['Đang chờ ở hai cổng', cho], ['Bị dừng, 7 ngày', dem('hong'), '', true], ['Đã xong, 7 ngày', dem('dat7')]]); };
    const toan = () => html`<section class="khoi"><div class="khoi-dau"><h2>Việc cần làm trước</h2></div>${d.nghen.length ? nghen(d.nghen) : html`<p class="mo">${d.co_so ? 'Không có chỗ nào đang kẹt.' : 'Chưa có số của dự án nên chưa biết.'}</p>`}</section>`;
    const than = () => anPham ? '' : nay.the === 'doi' ? doiAgent() : nay.the === 'khach' ? khach(d) : nay.the === 'nganh' ? nganh(d) : nay.the === 'du-an' ? pqcDuAn(d) : nay.the === 'luat' ? pqcLuat(d) : b ? pmkBuoc(doi, d, nay.n, { the: oVai(d), nghen, da: q.da, giao: v => giao(d, v) }) : toan();
    const thieu = () => html`${d.thieu === d.vai.length ? `Đội chưa được nạp vào ${d.dv.length > 1 ? 'dự án nào' : 'dự án này'}.` : `Còn thiếu ${fmt.so(d.thieu)} vai.`} ${pmkDen(d.dv, '/{ma}/#tro-ly-cm?tab=kho', anPham ? 'Nhập gói' : 'Vào Kho bối cảnh, bấm Nhập gói', 'pmk-noi')}`;
    const bao = () => !d.da && d.chon.length ? html`<p class="nhac">${icon('canh')}<span>Đang xem dự án bán hàng. Việc của đội agent nằm ở dự án dịch vụ, chọn thêm ở ô lọc để thấy.</span></p>` : !d.da ? html`<p class="nhac vang">${icon('canh')}<span>Chưa có dự án Dịch vụ nào để đội làm việc. <a href="#du-an">Mở màn Dự án để tạo</a></span></p>` : !d.co_so ? html`<p class="nhac vang">${icon('canh')}<span>Chưa lấy được số của dự án: ${d.loi}</span></p>` : d.loi ? html`<p class="nhac vang">${icon('canh')}<span>Số dưới đây chưa gồm ${d.loi}</span></p>` : d.thieu && !(anPham && d.da) ? html`<p class="nhac vang">${icon('canh')}<span>${thieu()}</span></p>` : '';
    const phong = html`<nav class="tab pmk-phong" aria-label="Các phòng cùng làm">${Object.entries(DOI).map(([k, [t]]) => html`<a href="${pmkDuong(k, { da: q.da })}" ${k === doi ? html`aria-current="page"` : ''}>${t.replace('Phòng ', '')}</a>`)}</nav>`;
    ve(el, html`<div data-pmk-nav></div><div class="dau"><div><h1>${b ? `Bước ${b.so}. ${b.ten}` : DOI[doi][0]}</h1><p>${b ? DOI[doi][0] : DOI[doi][1]}. <span data-pmk-luc></span></p></div>${phong}</div>
      <div class="pmk-chon">${anPham && d.da ? chonXuong(d, q.da) : b && d.du_an.length < 2 ? '' : d.du_an.length > 1 ? LocDa.nut(d.du_an, d.chon) : d.da ? html`<b>${d.da.ten}</b>` : ''}${viec ? pmkDen(d.dv, `/{ma}/#${viec[0]}`, html`${icon('dich')}<span>${viec[1]}</span>`) : ''}${viec && !anPham ? html`<a class="nut" href="${pmkDuong(doi, { da: q.da, the: 'an-pham' })}">${icon('bang_mau')}<span>Đặt ấn phẩm</span></a>` : ''}${d.da && !b && !anPham ? pmkDen(d.dv, '/{ma}/#tro-ly-cm', html`${icon('them')}<span>Giao việc cho đội</span>`, 'nut chinh') : ''}${anPham ? html`<span data-pmk-dat></span>` : ''}</div>
      <div data-pmk-bao></div>${toanCanh ? html`<div data-pmk-tom></div><div data-pmk-hinh></div>` : ''}<div data-pmk-than></div>`);
    const veSo = () => { $('[data-pmk-luc]', el).textContent = `Số lúc ${fmt.gio(d.luc)}`; const s = JSON.stringify({ ...d, luc: 0 }); if (s === cu) return; cu = s; ve($('[data-pmk-nav]', el), pmkNav(doi, d, nay, q.da)); ve($('[data-pmk-bao]', el), bao()); if (toanCanh) ve($('[data-pmk-tom]', el), tom()); if (!anPham) ve($('[data-pmk-than]', el), than()); S?.dung(); };
    const mo = ma => hoSo(d, d.vai.find(v => v.ma === ma)); veSo(); if (anPham && d.da) xuong(el, $('[data-pmk-than]', el), d, q, d.co_so && !d.loi && d.thieu ? thieu() : '');
    LocDa.gan(el, d.du_an, d.chon, ma => App.diToi(DOI[doi][2], { ...(ma.length ? { da: ma.join() } : {}), ...(nay.n ? { buoc: nay.n } : {}), ...(nay.the ? { the: nay.the } : {}) }));
    on(el, 'click', '[data-pmk-vai]', o => mo(o.dataset.pmkVai));
    on(el, 'click', '[data-chep]', o => App.lam(o, async () => { await navigator.clipboard.writeText(o.dataset.chep); App.toast('Đã chép'); }));
    const hinh = $('[data-pmk-hinh]', el); if (hinh) setTimeout(() => pmkLuong(hinh, doi, () => d, { mo, da: q.da }).then(s => { S = s; }));
    const lai = async () => { if (!el.isConnected) return; if (!document.hidden) try { d = nay_ = await api._goi('/tt/api/phong-marketing?' + new URLSearchParams(Object.entries(hoi()).filter(([, v]) => v))); if (el.isConnected) veSo(); } catch (e) { if (e.ma === 401 || e.ma === 403) return; } setTimeout(lai, NHIP); };
    setTimeout(lai, NHIP);
  };
  App.page('phong-marketing', { ten: 'Phòng Marketing', icon: 'loa', async render(el, q) { if (q.the === 'media') return location.replace('#phong-media' + (q.da ? `?da=${encodeURIComponent(q.da)}` : '')); return veDoi('mkt', el, q); } });
  App.page('phong-media', { ten: 'Phòng Media', icon: 'hop', async render(el, q) { return veDoi('media', el, q); } });
  App.page('phong-quang-cao', { ten: 'Phòng Quảng cáo', icon: 'bieudo', async render(el, q) { return veDoi('qc', el, q); } });
})();
