'use strict';
/* Kinh doanh: doanh số, chi quảng cáo, ROAS so với hòa vốn, hoàn, lãng phí. Số lấy từ /api/ads/tong_quan.
   App.ads: hàm nhỏ dùng chung với màn Mã win */
(() => {
  const { truc, tienGon, vach } = App.bieuDo;
  const co = n => n != null && n !== '' && isFinite(n);
  const roas = n => co(n) ? Number(n).toLocaleString('vi-VN', { maximumFractionDigits: 2 }) : '–';
  const pt = n => co(n) ? Number(n).toLocaleString('vi-VN', { maximumFractionDigits: 1 }) + '%' : '–';
  /* "20,8 tr" */
  const tien = n => {
    n = Number(n || 0); const a = Math.abs(n);
    const [chia, dv] = a >= 1e9 ? [1e9, ' tỷ'] : a >= 1e6 ? [1e6, ' tr'] : a >= 1e4 ? [1e3, 'k'] : [1, 'đ'];
    return n ? (n / chia).toLocaleString('vi-VN', { maximumFractionDigits: a >= 1e9 ? 2 : 1 }) + dv : '0';
  };
  /* Mức hoàn: từ 5% vàng, 10% cam đậm, 15% đỏ */
  const mucHoan = n => !co(n) ? '' : n >= 15 ? 'ads-h15' : n >= 10 ? 'ads-h10' : n >= 5 ? 'ads-h5' : '';
  const nhoMau = 'Dưới 5 đơn, chưa đủ để kết luận';
  const hoanO = (n, { mau, theoMa } = {}) => html`<span class="${mucHoan(n)}">${pt(n)}</span>${mau ? html`<small title="${nhoMau}">Mẫu nhỏ</small>` : theoMa ? html`<small title="Chưa có số hoàn riêng, lấy theo mã chi nhiều nhất">Theo mã</small>` : ''}`;
  const MAU_HANG = { A: 'tot', B: 'moi', C: '', D: 'chu-y', E: 'xau' };
  const hang = h => h ? html`<span class="tt ${MAU_HANG[h] ?? ''}">${h}</span>` : html`<span class="mo">–</span>`;
  /* Biên = ROAS chưa trừ hoàn ÷ hòa vốn. Hòa vốn đã tính hoàn, máy chủ trả sẵn ở `bien` */
  const mucBien = b => !co(b) ? null : b >= 1.2 ? ['tot', '▲ Lãi chắc'] : b >= 1 ? ['vang', '▲ Trên hòa vốn, còn mỏng'] : ['xau', '▼ Dưới hòa vốn'];
  const nutNap = MS.muon(() => MS.nutNap());
  const chuaCo = MS.muon(() => html`<section class="khoi">${trong('Chưa có số quảng cáo', 'Tải Google Sheet về thành Excel rồi nạp vào, màn này sẽ tự có số.', nutNap)}</section>`);

  /* Theo ngày: trên là tiền (cột doanh số, đường chi ads, cùng một trục), dưới là ROAS với vạch hòa vốn.
     ds:[{ngay,chi,dt_qc,dt_khac,roas}]; ngày sau ngayDu là ngày chưa đủ số nên vẽ nhạt */
  function bieuDoNgay(host, ds, { hoaVon, ngayDu = '', khac = true } = {}) {
    const so = new Map(ds.map(x => [x.ngay, x])), ngay = ds.map(x => x.ngay).sort(), ct = [];
    for (let d = ngay[0]; d <= ngay.at(-1); d = congNgay(d, 1)) {
      const x = so.get(d) || {}, chi = x.chi || 0, qc = x.dt_qc || 0;
      ct.push({ ngay: d, chi, qc, khac: (x.dt_khac || 0) + (x.dt_doi || 0), roas: chi > 0 ? (co(x.roas) ? x.roas : qc / chi) : null, du: !ngayDu || d <= ngayDu });
    }
    const n = ct.length, trai = 54, phai = 12, t1 = 14, d1 = 194, t2 = 240, d2 = 326, cao = 350;
    const vs = truc(Math.max(1, ...ct.map(c => Math.max(c.qc + c.khac, c.chi)))), dinh = vs.at(-1);
    const rs = truc(Math.max(1, hoaVon || 0, ...ct.map(c => c.roas || 0))), rDinh = rs.at(-1);
    const y = v => d1 - v / dinh * (d1 - t1), yr = v => d2 - v / rDinh * (d2 - t2);
    let rongCu = 0, dang = Math.max(0, ct.findLastIndex(c => c.du)), bang = 1;
    const x = i => trai + bang * (i + .5);

    ve(host, html`<div class="bc-svg" tabindex="0" role="group" aria-label="Doanh số, chi ads và ROAS từng ngày. Dùng phím mũi tên trái, phải để xem từng ngày"></div><div class="bc-tip" role="status" hidden></div>`);
    const khung = $('.bc-svg', host), tip = $('.bc-tip', host);
    const cotTien = (l, w, tu, den, tron) => {
      const day = y(tu), h = day - y(den); if (h <= 0) return '';
      const r = tron ? Math.min(4, w / 2, h) : 0;
      return `M${l} ${day}V${day - h + r}q0 ${-r} ${r} ${-r}H${l + w - r}q${r} 0 ${r} ${r}V${day}z`;
    };
    const net = (lay, ty) => { let noi = false; return ct.map((c, i) => { const v = lay(c); if (v == null || !c.du) { noi = false; return ''; } const s = `${noi ? 'L' : 'M'}${x(i).toFixed(1)} ${ty(v).toFixed(1)}`; noi = true; return s; }).join(''); };
    const dung = rong => {
      bang = (rong - trai - phai) / n;
      const w = Math.max(2, Math.min(24, bang * .66)), cach = Math.max(1, Math.ceil(46 / bang));
      const luoi = (ds2, ty, chu) => ds2.map(v => html`<line class="luoi-ngang" x1="${trai}" x2="${rong - phai}" y1="${ty(v)}" y2="${ty(v)}"/><text class="nhan phai" x="${trai - 8}" y="${ty(v) + 4}">${chu(v)}</text>`);
      const dChi = net(c => c.chi, y);
      ve(khung, html`<svg width="${rong}" height="${cao}" aria-hidden="true"><rect class="ads-dang" y="${t1 - 6}" width="${bang}" height="${d2 - t1 + 6}" hidden/>
        ${luoi(vs, y, v => tienGon(v, dinh))}
        ${ct.map((c, i) => { const l = x(i) - w / 2, k = c.khac > 0, h = y(c.qc) - y(c.qc + c.khac); return html`<g class="${c.du ? '' : 'ads-chua'}"><path class="ads-qc" d="${cotTien(l, w, 0, c.qc, !k)}"/>${k ? html`<path class="ads-khac" d="${cotTien(l, w, c.qc + (c.qc && h > 3 ? 2 / (d1 - t1) * dinh : 0), c.qc + c.khac, true)}"/>` : ''}</g>`; })}
        <path class="ads-vien" d="${dChi}"/><path class="ads-chi" d="${dChi}"/>${ct.map((c, i) => c.du && (n === 1 || !ct[i - 1]?.du && !ct[i + 1]?.du) || !c.du && c.chi ? html`<circle class="ads-cham chi ${c.du ? '' : 'rong'}" cx="${x(i)}" cy="${y(c.chi)}" r="4"/>` : '')}
        <text class="nhan dam" x="${trai}" y="${t2 - 14}">ROAS từ quảng cáo</text>${luoi(rs.filter((_, i) => i % 2 === 0 || rs.length < 4), yr, v => roas(v))}
        ${hoaVon ? html`<line class="ads-hoa-von" x1="${trai}" x2="${rong - phai}" y1="${yr(hoaVon)}" y2="${yr(hoaVon)}"/>` : ''}
        <path class="ads-roas" d="${net(c => c.roas, yr)}"/>${ct.map((c, i) => c.roas == null ? '' : html`<circle class="ads-cham ${c.du ? '' : 'rong'}" cx="${x(i)}" cy="${yr(c.roas)}" r="4"/>`)}
        ${hoaVon ? html`<text class="nhan phai dam" x="${rong - phai}" y="${t2 - 14}">- - - Hòa vốn ${roas(hoaVon)}</text>` : ''}
        ${ct.map((c, i) => i % cach === 0 ? html`<text class="nhan giua" x="${x(i)}" y="${cao - 6}">${fmt.ngayNgan(c.ngay)}</text>` : '')}</svg>`);
    };
    const hien = i => {
      dang = Math.max(0, Math.min(n - 1, i));
      const c = ct[dang], o = $('.ads-dang', khung); if (!o) return;
      o.removeAttribute('hidden'); o.setAttribute('x', trai + bang * dang);
      ve(tip, html`<b>${fmt.ngay(c.ngay)}${c.du ? '' : ', chưa đủ ngày'}</b>
        <span>Từ quảng cáo <strong>${fmt.tien(c.qc)}</strong></span>${khac ? html`<span>Khách cũ, tự nhiên <strong>${fmt.tien(c.khac)}</strong></span>` : ''}
        <span>Chi ads <strong>${fmt.tien(c.chi)}</strong></span><span>ROAS <strong>${roas(c.roas)}</strong>${hoaVon ? `, hòa vốn ${roas(hoaVon)}` : ''}</span>`);
      tip.hidden = false;
      const w = tip.offsetWidth, m = bang / 2 + 8, l = x(dang); tip.style.left = Math.max(0, l + m + w <= host.clientWidth ? l + m : l - m - w) + 'px';
    };
    const an = () => { tip.hidden = true; $('.ads-dang', khung)?.setAttribute('hidden', ''); };
    khung.addEventListener('pointermove', e => hien(Math.floor((e.clientX - khung.getBoundingClientRect().left - trai) / bang)));
    khung.addEventListener('pointerleave', an); khung.addEventListener('blur', an);
    khung.addEventListener('focus', () => { if (khung.matches(':focus-visible')) hien(dang); });
    khung.addEventListener('keydown', e => {
      const i = { ArrowLeft: dang - 1, ArrowRight: dang + 1, Home: 0, End: n - 1 }[e.key];
      if (i != null) { e.preventDefault(); hien(i); } else if (e.key === 'Escape' && !tip.hidden) { e.preventDefault(); an(); }
    });
    const theo = new ResizeObserver(() => { const r = Math.floor(host.clientWidth); if (r > 120 && r !== rongCu) { rongCu = r; an(); dung(r); } });
    theo.observe(host);
    return () => theo.disconnect();
  }
  /* Chú thích và bảng số đi kèm biểu đồ */
  const chuThich = (khac = true) => html`<p class="ads-chu-thich"><span><i class="qc"></i>${khac ? 'Doanh số từ quảng cáo' : 'Doanh số'}</span>${khac ? html`<span><i class="khac"></i>Khách cũ, tự nhiên</span>` : ''}<span><i class="chi"></i>Chi ads</span></p>`;
  const bangNgay = (ds, ngayDu = '', khac = true) => html`<details class="bc-so"><summary>Xem bảng số</summary><div class="bc-cuon"><table class="bc-bang"><thead><tr><th>Ngày</th><th class="phai-chu">Từ quảng cáo</th>${khac ? html`<th class="phai-chu">Khách cũ, tự nhiên</th>` : ''}<th class="phai-chu">Chi ads</th><th class="phai-chu">ROAS</th></tr></thead>
    <tbody>${[...ds].sort((a, b) => a.ngay < b.ngay ? 1 : -1).map(x => html`<tr><td class="so">${fmt.ngay(x.ngay)}${ngayDu && x.ngay > ngayDu ? html`<small>Chưa đủ ngày</small>` : ''}</td><td class="phai-chu so">${fmt.tien(x.dt_qc)}</td>${khac ? html`<td class="phai-chu so">${fmt.tien((x.dt_khac || 0) + (x.dt_doi || 0))}</td>` : ''}<td class="phai-chu so">${fmt.tien(x.chi)}</td><td class="phai-chu so">${roas(x.chi > 0 ? x.roas ?? x.dt_qc / x.chi : null)}</td></tr>`)}</tbody></table></div></details>`;

  App.ads = { co, roas, pt, tien, mucHoan, hoanO, hang, mucBien, nutNap, chuaCo, bieuDoNgay, chuThich, bangNgay };

  /* Mũi tên + chữ. kieu: 'tot' tăng là tốt, 'xau' tăng là xấu, '' chỉ báo tăng giảm */
  const so = (nay, truoc, kieu = 'tot', diem = false) => {
    if (!co(nay) || !co(truoc) || !diem && !truoc) return '';
    const l = diem ? Math.round((nay - truoc) * 10) / 10 : Math.round((nay - truoc) / truoc * 100);
    if (!l) return html`<span class="mo">Bằng giai đoạn trước</span>`;
    return html`<span class="${kieu ? 'kd-' + ((l > 0) === (kieu === 'tot') ? 'tot' : 'xau') : 'mo'}">${l > 0 ? '▲ Tăng' : '▼ Giảm'} ${fmt.so(Math.abs(l))}${diem ? ' điểm %' : '%'}</span>`;
  };

  /* t: số của khoảng đang chọn. s, b: cùng khoảng nhưng chỉ tới ngày đủ số, và khoảng liền trước, dùng để so sánh.
     ROAS và lãng phí tính trên s: ngày chưa đủ số có tiền chi mà đơn chưa về, tính vào sẽ ra lỗ oan */
  const theSo = (t, s, b) => {
    const chua = !s, bien = mucBien(s?.bien); s ||= {}; b ||= {};
    const muc = [
      ['Doanh số', tien(t.dt), so(s.dt, b.dt), `${fmt.so((t.don_qc || 0) + (t.don_khac || 0) + (t.don_shopee || 0))} đơn chốt`, 'Đơn đã chốt và tiền thu thêm của đơn đổi trong Data Doanh số: ' + fmt.tien(t.dt)],
      ['Chi ads', tien(t.chi), so(s.chi, b.chi, ''), t.chi_shopee ? `Chưa gồm Shopee ${tien(t.chi_shopee)}` : 'Quảng cáo tin nhắn', 'Tiền chạy quảng cáo tin nhắn: ' + fmt.tien(t.chi)],
      ['ROAS', roas(s.roas), chua ? html`<span class="mo">Chưa đủ số để kết luận</span>` : bien ? html`<span class="kd-${bien[0]}">${bien[1]}</span>` : s.thieu_id || b.thieu_id ? '' : so(s.roas, b.roas), `Hòa vốn ${roas(t.hoa_von)}.${chua ? '' : ` Tính mọi đơn: ${roas(s.roas_chung)}`}`, 'Doanh số từ quảng cáo chia cho chi ads, chưa trừ hoàn. Mức hòa vốn đã tính phần hàng hoàn, ROAS từ mức đó trở lên là có lãi'],
      ['ROAS sau hoàn', roas(s.roas_sau_hoan), '', 'Đã trừ phần hàng hoàn', 'Doanh số từ quảng cáo trừ phần hàng hoàn, chia cho chi ads'],
      ['Tỷ lệ hoàn', html`<span class="${mucHoan(t.hoan_pt)}">${pt(t.hoan_pt)}</span>`, '', co(t.hoan_pt) ? 'Cả kỳ. ' + (t.hoan_pt >= 15 ? 'Quá cao, từ 15%' : t.hoan_pt >= 10 ? 'Cao, từ 10%' : t.hoan_pt >= 5 ? 'Cần để ý, từ 5%' : 'Đang ổn, dưới 5%') : 'Chưa có số vận đơn', 'Phần tiền thu hộ không thu được, tính trên các đơn vận chuyển đã xong của cả kỳ'],
      ['Lãng phí', chua ? '–' : tien(s.lang_phi), so(s.lang_phi, b.lang_phi, 'xau'), chua ? 'Chưa đủ số' : `${pt(s.pt_lang_phi)} chi ads`, 'Tiền chi trong giai đoạn cho camp từ đầu kỳ chưa ra đơn nào: ' + fmt.tien(s.lang_phi)],
    ];
    return html`<dl class="kd-so">${muc.map(([ten, n, lech, nho, giai]) => html`<div class="khoi" title="${giai}"><dt>${ten}</dt><dd><b>${n}</b>${lech}<small>${nho}</small></dd></div>`)}</dl>`;
  };

  const tach = t => {
    const tong = (t.dt_qc || 0) + (t.dt_khac || 0) + (t.dt_shopee || 0) + (t.dt_doi || 0);
    const ds = [['Từ quảng cáo', t.don_qc, t.dt_qc, 'qc'], ['Khách cũ, tự nhiên', t.don_khac, t.dt_khac, 'khac']];
    if (t.dt_shopee || t.don_shopee) ds.push(['Shopee', t.don_shopee, t.dt_shopee, 'sp']);
    if (t.dt_doi) ds.push(['Thu thêm khi đổi hàng', null, t.dt_doi, 'sp']);
    return html`<section class="khoi"><h2>Đơn đến từ đâu</h2>${tong || ds.some(x => x[1]) ? html`<div class="kd-tach" aria-hidden="true">${ds.map(([, , d, k]) => d > 0 ? html`<i class="${k}" style="flex-grow:${d}"></i>` : '')}</div>
      <table class="bc-bang"><thead><tr><th>Nguồn</th><th class="phai-chu">Đơn</th><th class="phai-chu">Doanh số</th><th class="phai-chu">Phần</th></tr></thead><tbody>${ds.map(([ten, n, d, k]) => html`<tr><td><i class="kd-o ${k}"></i>${ten}</td><td class="phai-chu so">${fmt.so(n)}</td><td class="phai-chu so"><b>${tien(d)}</b></td><td class="phai-chu so">${fmt.pt(d || 0, tong)}</td></tr>`)}</tbody></table>
      <p class="mo nho-chu kd-ghi">Đơn không gắn camp nào được tính là khách cũ, tự nhiên. Đơn quên gắn camp cũng nằm ở đây.</p>` : html`<p class="mo">Khoảng này chưa có đơn.</p>`}</section>`;
  };

  /* di_toi: 'ma-win?ma=BD1' hoặc '#ma-win?ma=BD1'. Trang người này không được xem thì chỉ hiện chữ */
  const canhBao = (ds, ngayDu) => {
    const xep = [...(ds || [])].sort((a, b) => (b.muc === 'do') - (a.muc === 'do'));
    const dong = c => { const den = String(c.di_toi || '').replace(/^#/, ''), noi = html`<b class="tt ${c.muc === 'do' ? 'xau' : 'chu-y'}">${c.muc === 'do' ? 'Gấp' : 'Để ý'}</b><span>${c.chu}</span>`; return App.duocVao(den.split('?')[0]) ? html`<a href="#${den}">${noi}${icon('phai')}</a>` : html`<div>${noi}</div>`; };
    return html`<section class="khoi"><h2>Cần xử lý ${xep.length ? dem(xep.length) : ''}</h2><p class="mo nho-chu kd-luat">Theo 3 ngày đủ số và cả kỳ tới ${fmt.ngay(ngayDu)}, không đổi theo khoảng ngày ở trên.</p>${xep.length ? html`<ul class="kd-can">${xep.map(c => html`<li>${dong(c)}</li>`)}</ul>` : html`<p class="kd-on">${icon('xong')}Không có cảnh báo nào.</p>`}</section>`;
  };

  /* Bảng Page, tài khoản: số cả kỳ, hạng lấy từ màn Mã win */
  const bangDonVi = (ten, ds, chieu) => html`<section class="khoi"><div class="bc-dau"><h2>${ten}</h2><a href="#ma-win?chieu=${chieu}">Xem xếp hạng</a></div>${ds?.length ? html`<div data-ds="${chieu}"></div>` : html`<p class="mo">Khoảng này chưa có số.</p>`}</section>`;
  const dongDonVi = (cot, ds, chieu) => html`<div class="bc-cuon"><table class="bc-bang kd-ghim"><thead><tr><th>${cot}</th><th>Hạng</th><th class="phai-chu">Chi ads</th><th class="phai-chu" title="Đơn gắn quảng cáo">Doanh số</th>${chieu === 'page' ? html`<th class="phai-chu" title="Đơn không gắn camp: khách cũ, tự nhiên">Khách cũ</th>` : ''}<th class="phai-chu">ROAS</th><th class="phai-chu" title="Tính theo 3 ngày đủ số gần nhất">ROAS 3 ngày</th><th class="phai-chu">Hoàn</th></tr></thead>
    <tbody>${ds.map(x => html`<tr><td title="${x.ten}">${x.ten}</td><td>${hang(x.hang)}</td><td class="phai-chu so">${tien(x.chi)}</td><td class="phai-chu so">${tien(x.dt)}<small>${fmt.so(x.don)} đơn</small></td>${chieu === 'page' ? html`<td class="phai-chu so">${tien(x.dt_khac)}<small>${fmt.so(x.don_khac)} đơn</small></td>` : ''}<td class="phai-chu so"><b>${roas(x.roas)}</b></td><td class="phai-chu so">${roas(x.roas3)}</td><td class="phai-chu so">${hoanO(x.hoan, { mau: x.mau_nho && co(x.hoan) })}</td></tr>`)}</tbody></table></div>`;

  const bangSale = ds => html`<section class="khoi"><h2>Sale</h2>${ds?.length ? html`<div data-ds="sale"></div>` : html`<p class="mo">Khoảng này chưa có đơn.</p>`}</section>`;
  const dongSale = (ds, max) => html`<div class="bc-cuon"><table class="bc-bang"><thead><tr><th>Sale</th><th class="rong"><span class="bc-an">Độ lớn</span></th><th class="phai-chu">Đơn</th><th class="phai-chu">Doanh số</th></tr></thead><tbody>${ds.map(x => html`<tr><td>${x.ten === 'Chưa rõ' ? x.ten : MS.oNguoi(chuDau(x.ten, 'be', App.meta.users.find(u => u.name === x.ten)), x.ten)}</td><td>${vach(x.dt, max)}</td><td class="phai-chu so">${fmt.so(x.don)}</td><td class="phai-chu so"><b>${tien(x.dt)}</b></td></tr>`)}</tbody></table></div>`;

  const langPhi = ds => html`<section class="khoi"><div class="bc-dau"><h2>Camp chi mà không ra đơn ${ds?.length ? dem(ds.length) : ''}</h2><a href="#camp-chay">Xem camp đang chạy</a></div>${ds?.length ? html`<div data-ds="phi"></div>` : html`<p class="kd-on">${icon('xong')}Không có camp nào chi mà không ra đơn.</p>`}</section>`;
  const dongPhi = ds => html`<div class="bc-cuon"><table class="bc-bang kd-ghim"><thead><tr><th>Camp</th><th>Mã</th><th>Page</th><th>Tài khoản</th><th class="phai-chu" title="Số ngày có chi tiền">Ngày chạy</th><th class="phai-chu">Đã chi</th></tr></thead>
    <tbody>${ds.map(x => html`<tr><td class="kd-camp" title="${x.camp}">${x.camp}</td><td>${x.ma ? html`<a href="#ma-win?ma=${encodeURIComponent(x.ma)}">${MS.oMa(x.ma)}</a>` : '–'}</td><td>${x.page || '–'}</td><td>${x.tk || '–'}</td><td class="phai-chu so">${/^\d{4}-/.test(x.ngay) ? fmt.ngayNgan(x.ngay) : co(x.ngay) ? fmt.so(x.ngay) : '–'}</td><td class="phai-chu so"><b>${tien(x.chi)}</b></td></tr>`)}</tbody></table></div>`;

  App.page('kinh-doanh', {
    ten: 'Kinh doanh', icon: 'bieudo', nhom: 'Quảng cáo', quyen: ['ms_ads'],
    async render(el, q) {
      const [k, tu, den] = ky.doc(q), d = await api.get('/api/ads/tong_quan', { tu, den });
      const di = r => App.diToi('kinh-doanh', MS.sach(ky.q(r.ky, r.tu, r.den)));
      ganKy(el, di); MS.ganXem(el, di);
      const dau = html`<div class="dau"><h1>Kinh doanh</h1></div>${thanhKy(k, tu, den)}`;
      if (!d.co_du_lieu) return ve(el, html`${dau}${chuaCo}`);
      const nay = homNay(), cu = soNgay(d.ngay_du, nay), t = d.tong, coSo = t.chi || t.dt, coNgay = d.theo_ngay.some(x => x.chi || x.dt_qc || x.dt_khac);
      const nhac = [den > d.ngay_du && `Số quảng cáo đủ tới ${fmt.ngay(d.ngay_du)}${coSo && d.so ? `, ROAS và lãng phí tính tới ngày này` : ''}`, d.truoc?.dt && `So với ${fmt.so(soNgay(d.so.tu, d.so.den) + 1)} ngày liền trước${den > d.ngay_du ? `, tính tới ${fmt.ngay(d.so.den)}` : ''}`,
        (t.thieu_id || d.truoc?.thieu_id) && 'Trước 09/12/2026 đơn chưa ghi đủ mã quảng cáo nên ROAS những ngày đó thấp hơn thật', d.nap_luc && `Nạp lúc ${fmt.gio(d.nap_luc)}`].filter(Boolean).join('. ');
      ve(el, html`${dau}
        ${cu > 1 ? html`<div class="nhac vang kd-nhac">${icon('canh')}<span>Số đang cũ ${fmt.so(cu - 1)} ngày so với hôm qua. ${MS.nutNap('Nạp số mới', '')}</span></div>` : ''}
        ${coSo && !d.so ? html`<div class="nhac vang kd-nhac">${icon('canh')}<div>${k === 'nay' ? 'Hôm nay' : 'Khoảng này'} mới có tiền chi hoặc vài đơn, số còn đổ về.${MS.nutXem(d.ngay_du)}</div></div>` : ''}
        ${nhac ? html`<p class="mo kd-ky">${nhac}.</p>` : ''}
        ${coSo ? theSo(t, d.so, d.truoc) : html`<section class="khoi kd-trong">${trong(k === 'nay' ? 'Hôm nay chưa có số' : 'Khoảng này chưa có số', `Số quảng cáo đổ về trễ, hiện có đủ tới ngày ${fmt.ngay(d.ngay_du)}.`, html`${MS.nutXem(d.ngay_du)}`)}</section>`}
        <div class="kd-hai"><section class="khoi"><div class="bc-dau"><h2>Theo ngày <small class="mo">${ky.chu(d.theo_ngay[0].ngay, den)}</small></h2>${coNgay ? chuThich() : ''}</div>${coNgay ? html`<div class="bc-do ads-do"></div>${bangNgay(d.theo_ngay, d.ngay_du)}` : html`<p class="mo">Khoảng này chưa có số.</p>`}</section>
          <div>${canhBao(d.canh_bao, d.ngay_du)}<div data-tach>${coSo ? tach(t) : ''}</div></div></div>
        ${coSo ? html`<div class="kd-doi">${bangDonVi('Page', d.theo_page, 'page')}${bangDonVi('Tài khoản quảng cáo', d.theo_tk, 'tk')}</div>
        <div class="kd-doi">${d.so ? langPhi(d.lang_phi) : ''}${bangSale(d.theo_sale)}</div>` : ''}`);
      const max = Math.max(1, ...d.theo_sale.map(x => x.dt));
      for (const [ten, ds, ve1] of [['page', d.theo_page, x => dongDonVi('Page', x, 'page')], ['tk', d.theo_tk, x => dongDonVi('Tài khoản', x, 'tk')], ['phi', d.so ? d.lang_phi : [], dongPhi], ['sale', d.theo_sale, x => dongSale(x, max)]]) {
        const h = $(`[data-ds="${ten}"]`, el); if (h) App.chiaTrang(h, ds, ve1);
      }
      const host = $('.ads-do', el);
      if (host) bieuDoNgay(host, d.theo_ngay, { hoaVon: t.hoa_von, ngayDu: d.ngay_du });
    },
  });
})();
