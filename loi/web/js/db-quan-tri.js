'use strict';
/* Phần Quản trị của Dashboard, chỉ cho người xem được cả đội ở dự án có bật (Luat.dashboard_quan_tri). Gói tải sau, kiểu ở css/db-quan-tri.css.
   App.quanTri(than, {tu, den, sp, o, k, soKy}): soKy = ky.so(mốc). than có hai chỗ trống [data-qt=tren] (dòng tỷ lệ hoàn đang dùng, mười ô số, nhận định) và [data-qt=duoi] (các báo cáo).
   sp: món bán ra trong kỳ [{ma, ten, so}]; o: các ô số gốc của Dashboard (dsChinh); k: tham số kỳ đã ghép sẵn */
App.quanTri = (() => {
  let luot = 0, nhoLai = null, mo = false;
  const TOI = 5, g = BD.tienThe, co = v => v != null, r1 = v => co(v) ? v.toLocaleString('vi-VN', { maximumFractionDigits: 1 }) : '–', pt = v => co(v) ? r1(v) + '%' : '–', mau = v => v < 0 ? 'qt-am' : '';
  const man = (id, q = '') => App.duocVao(id) ? `#${id}${q}` : '';
  const khoang = (tu, den) => `ky=chon&tu=${tu}&den=${den}`;
  const khoi = (ma, lop, ten, trong_, { href = '', toi = '', ghi = '', giai = '', icon: i, mau: m } = {}) => html`<section class="khoi ${lop}" data-qt-khoi="${ma}" tabindex="-1"><div class="khoi-dau">${BD.tieu(ten, { giai, icon: i, mau: m })}${ghi ? html`<small class="db-ghi">${ghi}</small>` : ''}${href ? html`<a class="nut-icon db-den" href="${href}" title="${toi}" aria-label="${toi}">${icon('phai')}</a>` : ''}</div>${trong_}</section>`;
  const chuaDu = d => d.ads && d.den > d.ads.du;
  const lay = (x, k) => x ? x[k] : null;

  /* ---------- Mười ô số theo thứ tự chủ dự án chọn, ô tỷ lệ hoàn ---------- */
  const THU_TU = ['doanh_so', 'chi', 'ty_le', 'hoa_hong', 'tin', 'chot', 'mua_lai', 'don_di', 'tien_di', 'no'];
  const tenSo = d => d.tu === d.den ? 'Doanh số ngày' : 'Doanh số kỳ';
  const day = v => Math.abs(v) < 1e9 ? fmt.tien(v) : g(v); /* từ một tỷ thì viết gọn cho vừa ô */
  const conLai = a => new Set(a.hoan_ky.map(k => k.hoan)).size > 1 ? '(100% − tỷ lệ hoàn của từng kỳ)' : `${fmtHoan(100 - a.hoan)}%`;
  /* Chỉ nói đang tính theo số nào. Sửa ở Cài đặt, ai có quyền mới thấy đường sang đó */
  const oHoan = a => html`<p class="mo qt-hoan">Tỷ lệ hoàn đang dùng: ${a.hoan_ky.slice(0, 4).map((k, i) => html`${i ? ', ' : ''}${k.ten} <b class="so">${fmtHoan(k.hoan)}%</b>${k.dien ? '' : ' (chưa điền, tạm dùng)'}`)}${a.hoan_ky.length > 4 ? '...' : ''}.${App.co('cd_hoan') ? html` <a href="#cai-dat?tab=ty-le-hoan">Sửa ở Cài đặt</a>` : ''}</p>`;
  const fmtHoan = v => v.toLocaleString('vi-VN', { maximumFractionDigits: 2, useGrouping: false });
  const muoiO = (d, o, k) => {
    const { ads: a, no, di } = d, n = a?.nay, c = chuaDu(d) || d.thieu ? null : a?.truoc, ch = n?.chung, cu = c?.chung, doDang = chuaDu(d) ? 'chưa đủ số' : '', trongO = { so: '–', phu: 'Kỳ này chưa có số' };
    const mot = d.tu === d.den, diCu = chu => d.thieu ? `Kỳ trước chỉ có số từ ${fmt.ngay(d.thieu)} nên chưa so` : `${mot ? 'Ngày' : 'Kỳ'} trước ${chu}`, doDi = d.tu === homNay() /* ngày chưa hết: chỉ ghi số hôm qua, không tính tăng giảm */, kDi = man('don', `?${k}&ngay_theo=di`), o1 = Object.fromEntries(o.map(x => [x.khoa, x])), p2 = v => v.toLocaleString('vi-VN', { maximumFractionDigits: 2 }) + '%';
    Object.assign(o1, o1.doanh_so && { doanh_so: { ...o1.doanh_so, ten: tenSo(d), ...chotSo(d, o1.doanh_so) } },
      a && { chi: { ten: 'Chi phí ads', icon: 'loa', mau: 'vang', href: man('phan-tich', `?${khoang(d.tu, d.den)}`), ...(n ? { so: day(n.chi), doi: c ? doiKy(n.chi, c.chi, { nguoc: true }) : '', phu: doDang, giai: `${fmt.tien(n.chi)} tiền quảng cáo tin nhắn, lấy từ trình quảng cáo Facebook` } : trongO) },
        ty_le: { ten: 'Tỷ lệ ads', icon: 'diem', mau: ch?.ty_le > a.muc ? 'do' : 'tim', ...(co(ch?.ty_le) ? { so: p2(ch.ty_le * 100), doi: co(cu?.ty_le) ? doiKy(ch.ty_le * 100, cu.ty_le * 100, { nguoc: true, diem: true }) : '', phu: doDang || `tối đa ${pt(a.muc * 100)}`, giai: `Chi phí ads ÷ (tổng doanh số ÷ 1,08 × ${conLai(a)})` } : trongO) },
        hoa_hong: { ten: 'Hoa hồng', icon: 'tien', mau: ch?.hoa_hong < 0 ? 'do' : 'la', ...(ch ? { so: day(ch.hoa_hong), doi: cu?.hoa_hong > 0 && ch.hoa_hong > 0 ? doiKy(ch.hoa_hong, cu.hoa_hong) : '', phu: doDang || (ch.hoa_hong < 0 ? 'đang âm' : 'ước tính'), giai: `${fmt.tien(ch.hoa_hong)}. Tổng doanh số ÷ 1,01 × ${conLai(a)} × (${pt(a.muc * 100)} − tỷ lệ ads)` } : trongO) },
        tin: { ten: 'Tổng số tin nhắn', icon: 'goi', mau: 'ngoc', ...(n ? { so: fmt.so(n.tin), doi: c ? doiKy(n.tin, c.tin) : '', phu: doDang || (n.tin ? `${g(n.chi / n.tin)} mỗi tin` : ''), giai: 'Số cuộc trò chuyện bắt đầu từ quảng cáo, theo trình quảng cáo Facebook' } : trongO) } },
      di && { don_di: { ten: 'Đơn đi hàng', icon: 'xe', mau: 'xanh', so: fmt.so(di.nay.don), doi: doDi || d.thieu ? '' : doiKy(di.nay.don, di.truoc.don), phu: doDi ? `Hôm qua ${fmt.so(di.truoc.don)}` : di.truoc.don ? '' : 'đã rời kho', href: kDi, giai: `Đơn hãng vận chuyển đã lấy trong ${mot ? 'ngày' : 'kỳ'}, kể cả đơn lên từ trước và đơn sau đó bị hoàn. ${diCu(fmt.so(di.truoc.don) + ' đơn')}` },
        tien_di: { ten: 'Doanh số hàng đi', icon: 'tien', mau: 'la', so: day(di.nay.tien), doi: doDi || d.thieu ? '' : doiKy(di.nay.tien, di.truoc.tien), phu: doDi ? `Hôm qua ${g(di.truoc.tien)}` : di.nay.don ? `${g(di.nay.tien / di.nay.don)} mỗi đơn` : '', href: kDi, giai: `${fmt.tien(di.nay.tien)}, tổng tiền của các đơn đã đi. ${diCu(fmt.tien(di.truoc.tien))}` } },
      no && { no: { ten: 'Đơn nợ chưa đi', icon: 'kho', mau: no.don ? 'do' : 'xam', so: fmt.so(no.don), phu: no.don ? g(no.doanh_so) : 'Không nợ đơn nào', href: man('don', '?no=1&ky=het'), giai: `Mọi đơn đang nợ tới lúc này, không theo kỳ. Doanh số ${fmt.tien(no.doanh_so)}` } });
    /* Tỷ lệ chốt của quảng cáo: đơn chốt qua ads ÷ tin nhắn mới từ ads, bằng cột Tỷ lệ chốt ở Phân tích Ads. Không thấy phần Ads thì giữ ô tính theo khách mới */
    const chot = x => x?.tin ? x.don / x.tin * 100 : null, cn = chot(n), cc = chot(c);
    if (a) o1.chot = { ten: 'Tỷ lệ chốt', icon: 'diem', mau: 'tim', href: man('phan-tich', `?${khoang(d.tu, d.den)}`), ...(co(cn) ? { so: p2(cn), doi: co(cc) ? doiKy(cn, cc, { diem: true }) : '', phu: `${fmt.so(n.don)}/${fmt.so(n.tin)}${doDang ? ', ' + doDang : ' tin'}`, giai: `${fmt.so(n.don)} đơn chốt qua ads ÷ ${fmt.so(n.tin)} tin nhắn mới từ ads` } : n ? { so: '–', phu: 'Chưa có tin nhắn từ ads' } : trongO) };
    return html`<div class="dai-so db-so qt-muoi">${THU_TU.map(x => o1[x]).filter(Boolean).map(({ tia, ...x }) => oSo({ ...x, so: x.du || x.so }))}</div>`;
  };
  /* Doanh số chốt: giữ đơn sau đó bị hoàn, bỏ đơn hủy, vì tỷ lệ hoàn đã trừ phần hoàn. Cùng số dùng để tính Tỷ lệ ads, Hoa hồng */
  const chotSo = (d, goc) => {
    if (!d.chot) return {};
    const { nay: n, truoc: c } = d.chot, mot = d.tu === d.den;
    return { so: day(n.tien), du: '', doi: d.thieu || mot && d.den === homNay() ? '' : doiKy(n.tien, c.tien), phu: n.hoan_don ? `gồm ${g(n.hoan_tien)} đã hoàn` : mot ? `${d.den === homNay() ? 'Hôm qua' : 'Ngày trước'} ${g(c.tien)}` : `${fmt.so(n.don)} đơn`,
      giai: `${fmt.tien(n.tien)}, ${fmt.so(n.don)} đơn đã chốt, kể cả ${fmt.so(n.hoan_don)} đơn sau đó bị hoàn (${fmt.tien(n.hoan_tien)}), bỏ đơn hủy, chưa cộng đơn chờ xác nhận. Màn Đơn hàng, Báo cáo và bảng từng sale trừ đơn hoàn nên thấp hơn` };
  };
  /* Các số còn lại của Dashboard, xếp nhỏ bên dưới */
  const oPhu = (d, o) => {
    const { thang: t, sale: s } = d, m = { thu: ['tien', 'la'], khach_moi: ['khach', 'xanh'], hoan: ['lui', 'cam'] };
    return Tam.nhom({ thuoc: 'data-qt-toi', nhan: 'Các số khác', ds: [
      { khoa: 'thang', ten: `Tháng ${+t.tu.slice(5, 7)}`, so: g(t.tien), phu: t.tron.truoc ? `${BD.tangGiam(t.tron.tien, t.tron.truoc)} so tháng trước` : `${fmt.so(t.don)} đơn`, icon: 'lich', mau: 'xanh', giai: `Doanh số từ đầu tháng ${fmt.tien(t.tien)}.${t.tron.ngay ? ` So sánh trên ${t.tron.ngay} ngày đã trọn: ${fmt.tien(t.tron.tien)}, tháng trước ${fmt.tien(t.tron.truoc)}` : ''}` },
      { khoa: 'sale', ten: 'Chốt của đội', so: pt(s.tong.ty_le), phu: `${fmt.so(s.tong.chot)}/${fmt.so(s.tong.nhan)} khách nhận`, icon: 'diem', mau: 'tim', giai: 'Khách nhận trong kỳ đã có đơn không hủy, không hoàn' },
      ...o.filter(x => m[x.khoa]).map(x => ({ xem: true, ten: x.ten, so: x.so, phu: x.phu, icon: m[x.khoa][0], mau: m[x.khoa][1], giai: x.giai, href: x.href })),
    ] });
  };
  const nhanDinh = d => {
    const { ads: a, no, sale: s } = d, t = a?.tuan, tt = t?.tong, lau = no?.cho.at(-1), tan = s.ds.slice().sort((x, y) => y.qua_han - x.qua_han)[0];
    const phi = t ? t.ma.filter(m => m.ten && m.chi >= a.nguong_chi && !m.don) : [];
    return BD.ket([
      tt?.chi && tt.roas < a.hoa_von && { muc: 'xau', chu: `Quảng cáo đang dưới hòa vốn, ROAS ${r1(tt.roas)}`, phu: `7 ngày đủ số gần nhất, cần từ ${r1(a.hoa_von)}. Hoa hồng trên tổng doanh số ${g(tt.chung.hoa_hong)}`, href: man('phan-tich', '?' + khoang(t.tu, t.den)) },
      lau?.don && { muc: 'xau', chu: `${fmt.so(lau.don)} đơn nợ đã chờ từ 7 ngày`, phu: `${g(lau.tien)} dễ bị khách hủy${no.qua_hen ? `. ${fmt.so(no.qua_hen)} đơn quá ngày hẹn có hàng` : ''}`, href: man('don', '?no=1&ky=het') },
      phi.length && { muc: 'y', chu: `Xem lại ${fmt.so(phi.length)} mã tốn ads chưa ra đơn`, phu: `${g(phi.reduce((x, m) => x + m.chi, 0))} trong 7 ngày: ${phi.slice(0, 3).map(m => m.ten).join(', ')}${phi.length > 3 ? '...' : ''}`, href: man('phan-tich', `?cap=ma&kq=phi&${khoang(t.tu, t.den)}`) },
      tan?.qua_han >= 5 && { muc: 'y', chu: `${tan.ten} còn ${fmt.so(tan.qua_han)} việc quá hạn`, phu: `Cả đội còn ${fmt.so(s.tong.qua_han)} việc`, href: man('viec', '?muc=qua_han') },
      tt?.chi && tt.roas >= a.hoa_von && { muc: 'tot', chu: `Quảng cáo trên hòa vốn, ROAS ${r1(tt.roas)}`, phu: `7 ngày đủ số gần nhất. Hoa hồng trên tổng doanh số ${g(tt.chung.hoa_hong)}`, href: man('phan-tich', '?' + khoang(t.tu, t.den)) },
    ]);
  };

  /* ---------- Hiệu quả sale ---------- */
  const sale = ({ sale: s, no, tu, thieu, chot }, ghi) => {
    const motNay = tu === homNay(); /* hôm nay còn đang bán: ghi số hôm qua, không tính tăng giảm */
    const max = Math.max(1, ...s.ds.map(x => x.doanh_thu)), tb = s.tong.ty_le;
    const dong = (x, ten, lop = '') => html`<tr class="${lop}"><th scope="row">${ten}</th><td>${BD.oVach(html`<b class="so" title="${fmt.tien(x.doanh_thu)}">${g(x.doanh_thu)}</b>`, x.doanh_thu, max)}</td><td>${motNay ? html`<span class="mo so" title="Trọn ngày hôm qua ${fmt.tien(x.truoc || 0)}">${g(x.truoc || 0)}</span>` : (!thieu && doiKy(x.doanh_thu, x.truoc)) || html`<span class="mo" title="${thieu ? `Kỳ trước chỉ có số từ ${fmt.ngay(thieu)} nên chưa so` : `Kỳ trước ${fmt.tien(x.truoc || 0)}`}">–</span>`}</td><td class="so">${fmt.so(x.so_don)}</td><td class="so">${co(x.tb_don) ? g(x.tb_don) : '–'}</td>
      <td class="so">${co(x.nhan) ? fmt.so(x.nhan) : '–'}</td><td class="so ${co(x.ty_le) && co(tb) && x.nhan >= 10 && x.ty_le < tb * .7 ? 'qt-am' : ''}">${pt(x.ty_le)}</td><td class="so">${co(x.lien_he) ? fmt.so(x.lien_he) : '–'}</td><td class="so">${pt(x.dung)}</td><td class="so ${x.qua_han ? 'qt-am' : ''}">${co(x.qua_han) ? fmt.so(x.qua_han) : '–'}</td>${no ? html`<td class="so">${fmt.so(x.no || 0)}</td>` : ''}</tr>`;
    const chua = s.chua_ro && { ...s.chua_ro, tb_don: s.chua_ro.so_don ? s.chua_ro.doanh_thu / s.chua_ro.so_don : null };
    return khoi('sale', 'qt-12', 'Hiệu quả sale', s.ds.length || s.quan_ly || chua ? html`<div class="qt-cuon" tabindex="0" role="region" aria-label="Bảng hiệu quả sale"><table class="qt-bang"><thead><tr><th>Nhân viên</th><th ${chot ? new An('title="Đã trừ đơn hoàn, nên thấp hơn ô Doanh số ở đầu màn"') : ''}>${chot ? 'Sau hoàn' : 'Doanh số'}</th><th>${motNay ? 'Hôm qua' : 'So kỳ trước'}</th><th>Đơn</th><th title="Doanh số chia số đơn">TB đơn</th><th title="Khách được giao, tạo trong kỳ">Khách nhận</th><th title="Khách nhận trong kỳ đã có đơn. Chữ đỏ: nhận từ 10 khách mà thấp hơn mức chung từ 30%">Chốt</th><th title="Lần gọi, nhắn trong kỳ">Liên hệ</th><th title="Việc tới hạn trong kỳ làm đúng ngày hẹn">Đúng hẹn</th><th title="Việc quá hạn lúc này">Quá hạn</th>${no ? html`<th title="Đơn nợ hàng lúc này">Đang nợ</th>` : ''}</tr></thead>
      <tbody>${s.ds.map(x => dong(x, html`<span class="co-dd">${ddNV(x.id)}<span class="cat">${x.ten}</span></span>`))}${s.quan_ly ? dong(s.quan_ly, 'Quản lý', 'mo') : ''}${chua ? dong(chua, 'Chưa rõ người bán', 'mo') : ''}</tbody><tfoot>${dong({ ...s.tong, truoc: [...s.ds, s.quan_ly, s.chua_ro].reduce((t, x) => t + (x?.truoc || 0), 0), no: no?.don }, 'Cả đội')}</tfoot></table></div>` : html`<p class="mo">Chưa có số liệu nhân viên</p>`, { ghi, icon: 'diem', mau: 'tim' });
  };

  /* ---------- Quảng cáo, hoa hồng ---------- */
  const ads = (d, ghi) => {
    const { nay: n } = d.ads, c = d.thieu ? null : d.ads.truoc, du = !chuaDu(d), so = (s, t, doi = '', giai = '') => html`<div title="${giai}"><dt>${t}</dt><dd class="so">${s} ${doi}</dd></div>`;
    return khoi('ads', 'qt-8', 'Chi phí ads', n || d.ads.ngay.some(x => x.chi || x.dt) ? html`${n ? html`<dl class="qt-dai">${so(g(n.chi), 'Chi phí', du && c ? doiKy(n.chi, c.chi, { nguoc: true }) : '', fmt.tien(n.chi))}${so(g(n.dt), 'Doanh thu từ ads', du && c ? doiKy(n.dt, c.dt) : '', fmt.tien(n.dt))}${so(html`<span class="${co(n.roas) && n.roas < d.ads.hoa_von && du ? 'qt-am' : ''}">${r1(n.roas)}</span>`, `ROAS, hòa vốn ${r1(d.ads.hoa_von)}`)}${so(fmt.so(n.don), 'Đơn từ ads', du && c ? doiKy(n.don, c.don) : '')}${so(n.don ? g(n.chi / n.don) : '–', 'Chi mỗi đơn')}</dl>` : html`<p class="mo">Kỳ đang xem chưa có số quảng cáo. Biểu đồ là 7 ngày gần nhất.</p>`}
      ${du ? '' : html`<p class="nhac vang">${icon('canh')}<span>Số quảng cáo mới đủ tới ${fmt.ngay(d.ads.du)}. Ngày sau đó còn đang chạy nên chưa so với kỳ trước.</span></p>`}<div class="qt-giai"></div><div class="qt-do"></div><div class="qt-so-ngay"></div>` : html`<p class="mo">Kỳ này chưa có số quảng cáo</p>`,
      { ghi, href: man('phan-tich', `?${khoang(d.tu, d.den)}`), toi: 'Mở Phân tích Ads', icon: 'loa', mau: 'vang' });
  };
  const veAds = (el, { ads: { ngay } }) => {
    const o = $('.qt-do', el); if (!o) return;
    const nhan = ngay.map(x => fmt.ngayNgan(x.ngay)), loat = [{ ten: 'Doanh thu từ ads', so: ngay.map(x => x.dt) }, { ten: 'Chi phí', so: ngay.map(x => x.chi), mau: '#e2852a' }];
    ve($('.qt-giai', el), BD.chuGiai(loat)); BD[ngay.length > 16 ? 'duong' : 'cot'](o, { nhan, loat, dang: 'tien', cao: 190, moTa: 'Doanh thu từ quảng cáo và chi phí từng ngày' });
    ve($('.qt-so-ngay', el), BD.bangSo({ nhan, loat: [...loat, { ten: 'Hoa hồng từ ads', so: ngay.map(x => x.hoa_hong) }], dang: 'tien', dau: 'Ngày' }));
  };
  const hoaHong = (d, ghi) => {
    const { nay, thang: th, nguoi, muc } = d.ads, n = lay(nay, 'chung'), t = lay(th, 'chung');
    return khoi('hoa_hong', 'qt-4', 'Hoa hồng', html`<p class="qt-lon so ${mau(lay(n, 'hoa_hong'))}" title="${n ? fmt.tien(n.hoa_hong || 0) : ''}">${n && co(n.hoa_hong) ? fmt.tien(n.hoa_hong) : '–'}</p>
      <div class="qt-muc" role="img" aria-label="Tỷ lệ ads ${n && co(n.ty_le) ? pt(n.ty_le * 100) : 'chưa có'}, mức tối đa ${pt(muc * 100)}"><i class="${n?.ty_le > muc ? 'vuot' : ''}" style="width:${Math.min(100, (n?.ty_le || 0) / muc * 100).toFixed(1)}%"></i></div>
      <p class="mo nho-chu">Tỷ lệ ads <b class="so">${n && co(n.ty_le) ? pt(n.ty_le * 100) : '–'}</b>, dưới ${pt(muc * 100)} là có hoa hồng${t && co(t.hoa_hong) ? html`. Từ đầu tháng <b class="so ${mau(t.hoa_hong)}">${g(t.hoa_hong)}</b>` : ''}</p>
      ${nguoi.length ? html`<table class="qt-gon"><thead><tr><th>Người chạy</th><th>Chi</th><th>ROAS</th><th title="Tính trên đơn từ ads của người đó">Hoa hồng</th></tr></thead><tbody>${nguoi.slice(0, 6).map(x => html`<tr><th scope="row"><span class="cat">${x.ten || 'Không ghi người'}</span></th><td class="so">${g(x.chi)}</td><td class="so">${r1(x.roas)}</td><td class="so ${mau(x.hoa_hong)}"><b>${g(x.hoa_hong)}</b></td></tr>`)}${nguoi.length > 6 ? html`<tr><th scope="row">${fmt.so(nguoi.length - 6)} người khác</th><td class="so">${g(nguoi.slice(6).reduce((t, x) => t + x.chi, 0))}</td><td>–</td><td class="so"><b>${g(nguoi.slice(6).reduce((t, x) => t + x.hoa_hong, 0))}</b></td></tr>` : ''}<tr><th scope="row">Đơn không từ ads</th><td>–</td><td>–</td><td class="so"><b>${g(n.ngoai.hoa_hong)}</b></td></tr></tbody></table>` : ''}
      <p class="mo nho-chu">Số lớn tính trên tổng doanh số, tỷ lệ hoàn ${d.ads.hoan_ky.map(k => `${k.ten} ${fmtHoan(k.hoan)}%`).join(', ')}, bằng Phân tích Ads, Đào ads, Lên camp. Các dòng cộng lại bằng số lớn. Chưa phải tiền trả cho từng sale: CRM chưa có mức hoa hồng của sale.</p>`, { ghi: ghi || (chuaDu(d) ? 'chưa đủ số' : ''), href: man('phan-tich', `?${khoang(d.tu, d.den)}`), toi: 'Mở Phân tích Ads', icon: 'tien', mau: 'la' });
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
      <dl class="qt-dai ba"><div><dt>Đơn</dt><dd class="so">${fmt.so(t.don)}</dd></div>${a?.thang ? html`<div><dt>Chi ads</dt><dd class="so">${g(a.thang.chi)}</dd></div><div><dt>Hoa hồng</dt><dd class="so ${mau(a.thang.chung.hoa_hong)}">${g(a.thang.chung.hoa_hong)}</dd></div>` : ''}</dl>
      <p class="mo nho-chu">${co(t.uoc) ? 'Ước tính: lấy trung bình các ngày đã trọn nhân số ngày của tháng.' : `Ngày ${t.ngay}/${t.so_ngay} của tháng. Đủ 5 ngày trọn mới ước cả tháng.`}</p>`, { icon: 'lich', mau: 'xanh' });
  };

  const veHet = (than, d, q) => {
    const { sp = [], o = [], k: thamSo = '' } = q;
    const tren = $('[data-qt=tren]', than), duoi = $('[data-qt=duoi]', than); if (!tren || !duoi) return;
    if (!d.co) { ve(tren, ''); ve(duoi, ''); return; }
    const ghi = ky.chu(d.tu, d.den);
    ve(tren, html`${d.ads ? oHoan(d.ads) : ''}${muoiO(d, o, thamSo)}${oPhu(d, o)}${nhanDinh(d)}`);
    ve(duoi, html`<h2 class="qt-ten">Báo cáo quản trị</h2><div class="qt-luoi">${sale(d, ghi)}${d.ads ? html`${ads(d, d.tu === d.den ? 'biểu đồ 7 ngày' : ghi)}${hoaHong(d, '')}` : ''}${d.no ? no(d) : ''}${ma(d, sp, ghi)}${thang(d)}</div>`);
    if (d.ads) veAds(duoi, d);
    than.onclick = e => {
      const b = e.target.closest('[data-qt-toi], [data-qt-mo]'); if (!b) return;
      if ('qtMo' in b.dataset) { mo = !mo; const o = $('[data-qt-khoi=no]', duoi); o.insertAdjacentHTML('afterend', String(no(d))); o.remove(); $('[data-qt-mo]', duoi)?.focus({ preventScroll: true }); return; }
      const k = $(`[data-qt-khoi="${b.dataset.qtToi}"]`, duoi); k?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' }); k?.focus({ preventScroll: true });
    };
  };
  /* moi: vừa lưu tỷ lệ hoàn, số đang nhớ đã cũ. Trả false khi không tải được */
  const ve10 = async (than, q) => {
    const { tu, den, soKy } = q, l = ++luot, khoa = `${tu}|${den}|${JSON.stringify(soKy)}`;
    if (nhoLai?.khoa === khoa) veHet(than, nhoLai.d, q);
    else ve($('[data-qt=tren]', than), html`<div class="dai-so db-so qt-muoi">${(q.o || []).filter(x => THU_TU.includes(x.khoa) && x.khoa !== 'chot').map(({ tia, ...x }) => oSo({ ...x, so: x.du || x.so, ten: x.khoa === 'doanh_so' ? tenSo(q) : x.ten }))}</div>`); /* tự lấy số mới mỗi 5 phút: giữ số cũ trên màn, không chớp */
    let d;
    try { d = await api.get('/api/dashboard/quan_tri', { tu, den, ...soKy }); } catch (e) {
      const o = $('[data-qt=duoi]', than); if (l === luot && o?.isConnected && nhoLai?.khoa !== khoa) { ve(o, html`<p class="nhac vang qt-loi">${icon('canh')}<span>Chưa tải được phần Quản trị. ${e.message}</span><button type="button" class="nut be">Tải lại</button></p>`); $('button', o).onclick = () => ve10(than, q); }
      return;
    }
    for (let i = 0; i < 60 && !than.isConnected; i++) await new Promise(r => setTimeout(r, 16)); /* câu trả lời có sẵn trong bộ nhớ thì về trước khi màn được gắn vào trang */
    if (l !== luot || !than.isConnected) return;
    nhoLai = { khoa, d }; veHet(than, d, q);
  };
  return ve10;
})();
