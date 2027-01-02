'use strict';
/* Phần Quản trị của Dashboard, chỉ cho người xem được cả đội ở dự án có bật (Luat.dashboard_quan_tri). Gói tải sau, kiểu ở css/db-quan-tri.css.
   App.quanTri(than, {tu, den, sp}): than có hai chỗ trống [data-qt=tren] (hàng ô số, nhận định) và [data-qt=duoi] (các báo cáo); sp: món bán ra trong kỳ [{ma, ten, so}] */
App.quanTri = (() => {
  let luot = 0, nhoLai = null, mo = false;
  const TOI = 5, g = BD.tienThe, co = v => v != null, r1 = v => co(v) ? v.toLocaleString('vi-VN', { maximumFractionDigits: 1 }) : '–', pt = v => co(v) ? r1(v) + '%' : '–', mau = v => v < 0 ? 'qt-am' : '';
  const man = (id, q = '') => App.duocVao(id) ? `#${id}${q}` : '';
  const khoang = (tu, den) => `ky=chon&tu=${tu}&den=${den}`;
  const khoi = (ma, lop, ten, trong_, { href = '', toi = '', ghi = '', giai = '', icon: i, mau: m } = {}) => html`<section class="khoi ${lop}" data-qt-khoi="${ma}" tabindex="-1"><div class="khoi-dau">${BD.tieu(ten, { giai, icon: i, mau: m })}${ghi ? html`<small class="db-ghi">${ghi}</small>` : ''}${href ? html`<a class="nut-icon db-den" href="${href}" title="${toi}" aria-label="${toi}">${icon('phai')}</a>` : ''}</div>${trong_}</section>`;
  const chuaDu = d => d.ads && d.den > d.ads.du;
  const lay = (x, k) => x ? x[k] : null;

  /* ---------- Hàng ô số và nhận định ---------- */
  const oSoTren = d => {
    const { ads: a, no, thang: t, sale: s } = d, n = a?.nay, doDang = chuaDu(d) ? 'chưa đủ số' : '';
    return Tam.nhom({ thuoc: 'data-qt-toi', nhan: 'Số quản trị, bấm để xuống báo cáo', ds: [
      { khoa: 'thang', ten: `Tháng ${+t.tu.slice(5, 7)}`, so: g(t.tien), phu: t.tron.truoc ? `${BD.tangGiam(t.tron.tien, t.tron.truoc)} so tháng trước` : `${fmt.so(t.don)} đơn`, icon: 'lich', mau: 'xanh', giai: `Doanh số từ đầu tháng ${fmt.tien(t.tien)}.${t.tron.ngay ? ` So sánh trên ${t.tron.ngay} ngày đã trọn: ${fmt.tien(t.tron.tien)}, tháng trước ${fmt.tien(t.tron.truoc)}` : ''}` },
      { khoa: 'sale', ten: 'Chốt của đội', so: pt(s.tong.ty_le), phu: `${fmt.so(s.tong.chot)}/${fmt.so(s.tong.nhan)} khách nhận`, icon: 'diem', mau: 'tim', giai: 'Khách nhận trong kỳ đã có đơn không hủy, không hoàn' },
      a && { khoa: 'ads', ten: 'Chi phí ads', so: n ? g(n.chi) : '–', phu: n ? doDang || `ROAS ${r1(n.roas)}, hòa vốn ${r1(a.hoa_von)}` : 'Kỳ này chưa có số', icon: 'loa', mau: 'cam', giai: n ? `Chi ${fmt.tien(n.chi)}, doanh thu từ quảng cáo ${fmt.tien(n.dt)}` : '' },
      a && { khoa: 'hoa_hong', ten: 'Hoa hồng ads', so: co(lay(n, 'hoa_hong')) ? g(n.hoa_hong) : '–', phu: n ? doDang || 'ước tính' : 'Kỳ này chưa có số', icon: 'tien', mau: lay(n, 'hoa_hong') < 0 ? 'do' : 'la', giai: 'Công thức của công ty ở màn Phân tích Ads, tính trên doanh thu từ quảng cáo' },
      no && { khoa: 'no', ten: 'Đơn nợ hàng', so: fmt.so(no.don), phu: no.don ? g(no.doanh_so) : 'Không nợ đơn nào', icon: 'kho', mau: no.don ? 'do' : 'xam', giai: `Mọi đơn đang nợ tới lúc này, không theo kỳ. Doanh số ${fmt.tien(no.doanh_so)}` },
    ].filter(Boolean) });
  };
  const nhanDinh = d => {
    const { ads: a, no, sale: s } = d, t = a?.tuan, tt = t?.tong, lau = no?.cho.at(-1), tan = s.ds.slice().sort((x, y) => y.qua_han - x.qua_han)[0];
    const phi = t ? t.ma.filter(m => m.ten && m.chi >= a.nguong_chi && !m.don) : [];
    return BD.ket([
      tt?.chi && tt.hoa_hong < 0 && { muc: 'xau', chu: `Quảng cáo đang dưới hòa vốn, ROAS ${r1(tt.roas)}`, phu: `7 ngày đủ số gần nhất, cần từ ${r1(a.hoa_von)}. Hoa hồng ước tính ${g(tt.hoa_hong)}`, href: man('phan-tich', '?' + khoang(t.tu, t.den)) },
      lau?.don && { muc: 'xau', chu: `${fmt.so(lau.don)} đơn nợ đã chờ từ 7 ngày`, phu: `${g(lau.tien)} dễ bị khách hủy${no.qua_hen ? `. ${fmt.so(no.qua_hen)} đơn quá ngày hẹn có hàng` : ''}`, href: man('don', '?no=1&ky=het') },
      phi.length && { muc: 'y', chu: `Xem lại ${fmt.so(phi.length)} mã tốn ads chưa ra đơn`, phu: `${g(phi.reduce((x, m) => x + m.chi, 0))} trong 7 ngày: ${phi.slice(0, 3).map(m => m.ten).join(', ')}${phi.length > 3 ? '...' : ''}`, href: man('phan-tich', `?cap=ma&kq=phi&${khoang(t.tu, t.den)}`) },
      tan?.qua_han >= 5 && { muc: 'y', chu: `${tan.ten} còn ${fmt.so(tan.qua_han)} việc quá hạn`, phu: `Cả đội còn ${fmt.so(s.tong.qua_han)} việc`, href: man('viec', '?muc=qua_han') },
      tt?.chi && tt.hoa_hong >= 0 && { muc: 'tot', chu: `Quảng cáo trên hòa vốn, ROAS ${r1(tt.roas)}`, phu: `7 ngày đủ số gần nhất. Hoa hồng ước tính ${g(tt.hoa_hong)}`, href: man('phan-tich', '?' + khoang(t.tu, t.den)) },
    ]);
  };

  /* ---------- Hiệu quả sale ---------- */
  const sale = ({ sale: s, no, tu, thieu }, ghi) => {
    const motNay = tu === homNay(); /* hôm nay còn đang bán: ghi số hôm qua, không tính tăng giảm */
    const max = Math.max(1, ...s.ds.map(x => x.doanh_thu)), tb = s.tong.ty_le;
    const dong = (x, ten, lop = '') => html`<tr class="${lop}"><th scope="row">${ten}</th><td>${BD.oVach(html`<b class="so" title="${fmt.tien(x.doanh_thu)}">${g(x.doanh_thu)}</b>`, x.doanh_thu, max)}</td><td>${motNay ? html`<span class="mo so" title="Trọn ngày hôm qua ${fmt.tien(x.truoc || 0)}">${g(x.truoc || 0)}</span>` : (!thieu && doiKy(x.doanh_thu, x.truoc)) || html`<span class="mo" title="${thieu ? `Kỳ trước chỉ có số từ ${fmt.ngay(thieu)} nên chưa so` : `Kỳ trước ${fmt.tien(x.truoc || 0)}`}">–</span>`}</td><td class="so">${fmt.so(x.so_don)}</td><td class="so">${co(x.tb_don) ? g(x.tb_don) : '–'}</td>
      <td class="so">${co(x.nhan) ? fmt.so(x.nhan) : '–'}</td><td class="so ${co(x.ty_le) && co(tb) && x.nhan >= 10 && x.ty_le < tb * .7 ? 'qt-am' : ''}">${pt(x.ty_le)}</td><td class="so">${co(x.lien_he) ? fmt.so(x.lien_he) : '–'}</td><td class="so">${pt(x.dung)}</td><td class="so ${x.qua_han ? 'qt-am' : ''}">${co(x.qua_han) ? fmt.so(x.qua_han) : '–'}</td>${no ? html`<td class="so">${fmt.so(x.no || 0)}</td>` : ''}</tr>`;
    const chua = s.chua_ro && { ...s.chua_ro, tb_don: s.chua_ro.so_don ? s.chua_ro.doanh_thu / s.chua_ro.so_don : null };
    return khoi('sale', 'qt-12', 'Hiệu quả sale', s.ds.length || s.quan_ly || chua ? html`<div class="qt-cuon" tabindex="0" role="region" aria-label="Bảng hiệu quả sale"><table class="qt-bang"><thead><tr><th>Nhân viên</th><th>Doanh số</th><th>${motNay ? 'Hôm qua' : 'So kỳ trước'}</th><th>Đơn</th><th title="Doanh số chia số đơn">TB đơn</th><th title="Khách được giao, tạo trong kỳ">Khách nhận</th><th title="Khách nhận trong kỳ đã có đơn. Chữ đỏ: nhận từ 10 khách mà thấp hơn mức chung từ 30%">Chốt</th><th title="Lần gọi, nhắn trong kỳ">Liên hệ</th><th title="Việc tới hạn trong kỳ làm đúng ngày hẹn">Đúng hẹn</th><th title="Việc quá hạn lúc này">Quá hạn</th>${no ? html`<th title="Đơn nợ hàng lúc này">Đang nợ</th>` : ''}</tr></thead>
      <tbody>${s.ds.map(x => dong(x, html`<span class="co-dd">${ddNV(x.id)}<span class="cat">${x.ten}</span></span>`))}${s.quan_ly ? dong(s.quan_ly, 'Quản lý', 'mo') : ''}${chua ? dong(chua, 'Chưa rõ người bán', 'mo') : ''}</tbody><tfoot>${dong({ ...s.tong, truoc: [...s.ds, s.quan_ly, s.chua_ro].reduce((t, x) => t + (x?.truoc || 0), 0), no: no?.don }, 'Cả đội')}</tfoot></table></div>` : html`<p class="mo">Chưa có số liệu nhân viên</p>`, { ghi, icon: 'diem', mau: 'tim' });
  };

  /* ---------- Quảng cáo, hoa hồng ---------- */
  const ads = (d, ghi) => {
    const { nay: n, truoc: c } = d.ads, du = !chuaDu(d), so = (s, t, doi = '', giai = '') => html`<div title="${giai}"><dt>${t}</dt><dd class="so">${s} ${doi}</dd></div>`;
    return khoi('ads', 'qt-8', 'Chi phí ads', n || d.ads.ngay.some(x => x.chi || x.dt) ? html`${n ? html`<dl class="qt-dai">${so(g(n.chi), 'Chi phí', du && c ? doiKy(n.chi, c.chi, { nguoc: true }) : '', fmt.tien(n.chi))}${so(g(n.dt), 'Doanh thu từ ads', du && c ? doiKy(n.dt, c.dt) : '', fmt.tien(n.dt))}${so(html`<span class="${co(n.roas) && n.roas < d.ads.hoa_von && du ? 'qt-am' : ''}">${r1(n.roas)}</span>`, `ROAS, hòa vốn ${r1(d.ads.hoa_von)}`)}${so(fmt.so(n.don), 'Đơn từ ads', du && c ? doiKy(n.don, c.don) : '')}${so(n.don ? g(n.chi / n.don) : '–', 'Chi mỗi đơn')}</dl>` : html`<p class="mo">Kỳ đang xem chưa có số quảng cáo. Biểu đồ là 7 ngày gần nhất.</p>`}
      ${du ? '' : html`<p class="nhac vang">${icon('canh')}<span>Số quảng cáo mới đủ tới ${fmt.ngay(d.ads.du)}. Ngày sau đó còn đang chạy nên chưa so với kỳ trước.</span></p>`}<div class="qt-giai"></div><div class="qt-do"></div><div class="qt-so-ngay"></div>` : html`<p class="mo">Kỳ này chưa có số quảng cáo</p>`,
      { ghi, href: man('phan-tich', `?${khoang(d.tu, d.den)}`), toi: 'Mở Phân tích Ads', icon: 'loa', mau: 'vang' });
  };
  const veAds = (el, { ads: { ngay } }) => {
    const o = $('.qt-do', el); if (!o) return;
    const nhan = ngay.map(x => fmt.ngayNgan(x.ngay)), loat = [{ ten: 'Doanh thu từ ads', so: ngay.map(x => x.dt) }, { ten: 'Chi phí', so: ngay.map(x => x.chi), mau: '#e2852a' }];
    ve($('.qt-giai', el), BD.chuGiai(loat)); BD[ngay.length > 16 ? 'duong' : 'cot'](o, { nhan, loat, dang: 'tien', cao: 190, moTa: 'Doanh thu từ quảng cáo và chi phí từng ngày' });
    ve($('.qt-so-ngay', el), BD.bangSo({ nhan, loat: [...loat, { ten: 'Hoa hồng ước tính', so: ngay.map(x => x.hoa_hong) }], dang: 'tien', dau: 'Ngày' }));
  };
  const hoaHong = (d, ghi) => {
    const { nay: n, thang: t, nguoi, muc } = d.ads;
    return khoi('hoa_hong', 'qt-4', 'Hoa hồng ước tính', html`<p class="qt-lon so ${mau(lay(n, 'hoa_hong'))}" title="${n ? fmt.tien(n.hoa_hong || 0) : ''}">${n && co(n.hoa_hong) ? fmt.tien(n.hoa_hong) : '–'}</p>
      <div class="qt-muc" role="img" aria-label="Tỷ lệ ads ${n && co(n.ty_le) ? pt(n.ty_le * 100) : 'chưa có'}, mức tối đa ${pt(muc * 100)}"><i class="${n?.ty_le > muc ? 'vuot' : ''}" style="width:${Math.min(100, (n?.ty_le || 0) / muc * 100).toFixed(1)}%"></i></div>
      <p class="mo nho-chu">Tỷ lệ ads <b class="so">${n && co(n.ty_le) ? pt(n.ty_le * 100) : '–'}</b>, dưới ${pt(muc * 100)} là có hoa hồng${t && co(t.hoa_hong) ? html`. Từ đầu tháng <b class="so ${mau(t.hoa_hong)}">${g(t.hoa_hong)}</b>` : ''}</p>
      ${nguoi.length ? html`<table class="qt-gon"><thead><tr><th>Người chạy</th><th>Chi</th><th>ROAS</th><th>Hoa hồng</th></tr></thead><tbody>${nguoi.slice(0, 6).map(x => html`<tr><th scope="row"><span class="cat">${x.ten || 'Không ghi người'}</span></th><td class="so">${g(x.chi)}</td><td class="so">${r1(x.roas)}</td><td class="so ${mau(x.hoa_hong)}"><b>${g(x.hoa_hong)}</b></td></tr>`)}</tbody></table>` : ''}
      <p class="mo nho-chu">Công thức của công ty trên doanh thu từ ads. Chưa phải tiền trả cho từng sale: CRM chưa có mức hoa hồng của sale.</p>`, { ghi: ghi || (chuaDu(d) ? 'chưa đủ số' : ''), href: man('phan-tich', `?${khoang(d.tu, d.den)}`), toi: 'Mở Phân tích Ads', icon: 'tien', mau: 'la' });
  };

  /* ---------- Đơn nợ, mã bán, tháng ---------- */
  const no = ({ no: n }) => khoi('no', 'qt-5', 'Đơn nợ chưa đi hàng', n.don ? html`<dl class="qt-dai ba"><div><dt>Doanh số nợ</dt><dd class="so" title="${fmt.tien(n.doanh_so)}">${g(n.doanh_so)}</dd></div><div><dt>Đơn nợ</dt><dd class="so">${fmt.so(n.don)}</dd></div><div><dt>Món, ${fmt.so(n.so_ma)} mã</dt><dd class="so">${fmt.so(n.mon)}</dd></div></dl>
      <div class="qt-cho">${n.cho.map((x, i) => html`<div class="c${i} ${x.don ? '' : 'khong'}"><b class="so">${fmt.so(x.don)}</b><small>${x.ten}</small><small class="so">${x.don ? g(x.tien) : ''}</small></div>`)}</div>
      <table class="qt-gon"><thead><tr><th>Mã nợ nhiều</th><th>Món</th><th>Đơn</th><th title="Chưa trừ giảm giá, chưa gồm phí giao">Tiền</th></tr></thead><tbody>${(mo ? n.ds : n.ds.slice(0, TOI)).map(r => html`<tr><th scope="row"><a class="cat" href="${man('don', `?no=1&ky=het&ma_sp=${encodeURIComponent(r.ma)}`)}" title="${r.ten}">${r.gon}</a></th><td class="so"><b>${fmt.so(r.mon)}</b></td><td class="so">${fmt.so(r.don)}</td><td class="so">${g(r.tien)}</td></tr>`)}</tbody></table>
      ${n.ds.length > TOI ? html`<button type="button" class="nut be phu" data-qt-mo aria-expanded="${String(mo)}">${mo ? 'Thu gọn' : `Xem đủ ${fmt.so(n.ds.length)} mã`}</button>` : ''}` : html`<p class="db-on"><i class="o-icon la">${icon('xong')}</i>Không có đơn nào đang nợ hàng</p>`, { ghi: 'mọi ngày', href: man('don', '?no=1&ky=het'), toi: 'Mở các đơn nợ hàng', giai: 'Mọi đơn đang đánh dấu nợ hàng. Đếm mọi món trong đơn vì CRM không biết món nào thiếu', icon: 'kho', mau: 'do' });
  const ma = (d, sp, ghi) => {
    const qc = Object.fromEntries((d.ads?.ma || []).map(m => [m.ten.toUpperCase(), m])), nn = Object.fromEntries((d.no?.ds || []).map(r => [r.ma, r.mon])), ds = sp.filter(x => x.ma && x.so > 0);
    return khoi('ma', 'qt-4', 'Mã bán chạy', ds.length ? html`<table class="qt-gon co-anh"><thead><tr><th>Mã</th><th>Bán</th>${d.ads ? html`<th>Chi ads</th><th title="ROAS của quảng cáo gắn mã này">ROAS</th>` : ''}${d.no ? html`<th title="Số món trong các đơn nợ hàng lúc này">Nợ</th>` : ''}</tr></thead><tbody>${ds.slice(0, 8).map(x => { const m = qc[x.ma.toUpperCase()]; return html`<tr><th scope="row"><span class="co-dd">${anhSP(x.ma)}<span class="cat" title="${x.ten}">${x.ma}</span></span></th><td class="so"><b>${fmt.so(x.so)}</b></td>${d.ads ? html`<td class="so">${m?.chi ? g(m.chi) : '–'}</td><td class="so ${m?.chi && m.roas < d.ads.hoa_von && !chuaDu(d) ? 'qt-am' : ''}">${m?.chi ? r1(m.roas) : '–'}</td>` : ''}${d.no ? html`<td class="so ${nn[x.ma] ? 'qt-am' : ''}">${fmt.so(nn[x.ma] || 0)}</td>` : ''}</tr>`; })}</tbody></table>` : html`<p class="mo">Kỳ này chưa bán món nào</p>`, { ghi, icon: 'hop', mau: 'vang', giai: 'Món bán ra trong kỳ, đã trừ món khách trả' });
  };
  const thang = ({ thang: t, ads: a }) => {
    const max = Math.max(1, t.tron.tien, t.tron.truoc, t.uoc || 0), thanh = (ten, v, lop) => html`<li><span>${ten}</span><b class="so" title="${fmt.tien(v)}">${g(v)}</b><i class="${lop}" style="--r:${Math.max(0, v / max * 100).toFixed(1)}%"></i></li>`;
    return khoi('thang', 'qt-3', `Tiến độ tháng ${+t.tu.slice(5, 7)}`, html`<p class="qt-lon so" title="Từ đầu tháng">${fmt.tien(t.tien)}</p><ul class="qt-thang">${t.tron.ngay ? html`${thanh(`${t.tron.ngay} ngày trọn tháng này`, t.tron.tien, 'nay')}${thanh(`${t.tron.ngay} ngày đầu tháng trước`, t.tron.truoc, '')}` : ''}${co(t.uoc) ? thanh('Ước cả tháng theo nhịp này', t.uoc, 'uoc') : ''}</ul>
      <dl class="qt-dai ba"><div><dt>Đơn</dt><dd class="so">${fmt.so(t.don)}</dd></div>${a?.thang ? html`<div><dt>Chi ads</dt><dd class="so">${g(a.thang.chi)}</dd></div><div><dt>Hoa hồng</dt><dd class="so ${mau(a.thang.hoa_hong)}">${co(a.thang.hoa_hong) ? g(a.thang.hoa_hong) : '–'}</dd></div>` : ''}</dl>
      <p class="mo nho-chu">${co(t.uoc) ? 'Ước tính: lấy trung bình các ngày đã trọn nhân số ngày của tháng.' : `Ngày ${t.ngay}/${t.so_ngay} của tháng. Đủ 5 ngày trọn mới ước cả tháng.`}</p>`, { icon: 'lich', mau: 'xanh' });
  };

  const veHet = (than, d, sp) => {
    const tren = $('[data-qt=tren]', than), duoi = $('[data-qt=duoi]', than); if (!tren || !duoi) return;
    if (!d.co) { ve(tren, ''); ve(duoi, ''); return; }
    const ghi = ky.chu(d.tu, d.den);
    ve(tren, html`${oSoTren(d)}${nhanDinh(d)}`);
    ve(duoi, html`<h2 class="qt-ten">Báo cáo quản trị</h2><div class="qt-luoi">${sale(d, ghi)}${d.ads ? html`${ads(d, d.tu === d.den ? 'biểu đồ 7 ngày' : ghi)}${hoaHong(d, '')}` : ''}${d.no ? no(d) : ''}${ma(d, sp, ghi)}${thang(d)}</div>`);
    if (d.ads) veAds(duoi, d);
    than.onclick = e => {
      const b = e.target.closest('[data-qt-toi], [data-qt-mo]'); if (!b) return;
      if ('qtMo' in b.dataset) { mo = !mo; const o = $('[data-qt-khoi=no]', duoi); o.insertAdjacentHTML('afterend', String(no(d))); o.remove(); $('[data-qt-mo]', duoi)?.focus({ preventScroll: true }); return; }
      const k = $(`[data-qt-khoi="${b.dataset.qtToi}"]`, duoi); k?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' }); k?.focus({ preventScroll: true });
    };
  };
  return async (than, { tu, den, sp = [] }) => {
    const l = ++luot, khoa = `${tu}|${den}`;
    if (nhoLai?.khoa === khoa) veHet(than, nhoLai.d, sp); /* tự lấy số mới mỗi 5 phút: giữ số cũ trên màn, không chớp */
    let d;
    try { d = await api.get('/api/dashboard/quan_tri', { tu, den }); } catch (e) {
      const o = $('[data-qt=duoi]', than); if (l === luot && o?.isConnected && nhoLai?.khoa !== khoa) { ve($('[data-qt=tren]', than), ''); ve(o, html`<p class="nhac vang qt-loi">${icon('canh')}<span>Chưa tải được phần Quản trị. ${e.message}</span><button type="button" class="nut be">Tải lại</button></p>`); $('button', o).onclick = () => App.quanTri(than, { tu, den, sp }); }
      return;
    }
    if (l !== luot || !than.isConnected) return;
    nhoLai = { khoa, d }; veHet(than, d, sp);
  };
})();
