'use strict';
/* Khai thác khách: nên gọi ai hôm nay, hàng mới về nên báo ai, kéo khách mua lần 2. Chọn nhiều khách để lên việc gọi, chia theo ngày */
(() => {
  const THE = [['goi', 'Nên gọi hôm nay'], ['hang', 'Hàng mới về'], ['lan2', 'Kéo mua lần 2']];
  const LAY_TOI_DA = 1000, NGAY_TOI_DA = 60;
  const { vach, tienGon } = App.bieuDo;
  const tr = n => { n = n >= 1e6 && n < 1e9 ? Math.round(n / 1e5) * 1e5 : n || 0; return tienGon(n, n); };
  const pt = v => v == null ? '–' : fmt.so(Math.round(v * 10) / 10) + '%';
  const mang = v => [].concat(v || []);
  const thangChu = t => t.split('-').reverse().join('/');
  /* Khách đang chọn: id -> khách kèm thứ tự trong danh sách. Còn nguyên khi sang trang khác hoặc trang tự vẽ lại sau khi sửa hồ sơ */
  let giu = { khoa: '', chon: new Map(), trang: 1 };

  const cachDay = ngay => { const n = soNgay(ngay.slice(0, 10), homNay()); return n <= 0 ? 'hôm nay' : `${fmt.so(n)} ngày trước`; };
  const nhanMau = m => html`<span class="kt-mau" title="${m.ly_do || ''}">${anhSP(m.ma, 'be')}<span><b>${m.ma}</b> ${m.mau_sac}</span></span>`;

  /* ---- Bảng khách dùng chung cho cả ba thẻ ---- */
  const COT = {
    diem: ['Điểm', c => html`<td class="phai-chu so" data-nhan="Điểm"><b>${c.diem}</b></td>`, 'Từ 0 đến 100: đúng nhịp mua lại, hạng khách, tiền đã mua; trừ điểm khách hay hoàn', 'phai-chu'],
    ly_do: ['Vì sao nên gọi', c => html`<td class="kt-ly ca-dong" data-nhan="Vì sao nên gọi">${mang(c.ly_do).map(l => html`<span>${l}</span>`)}${mang(c.canh_bao).map(l => html`<span class="kt-canh">${icon('canh')}${l}</span>`)}</td>`],
    moi: ['Mẫu nên mời', c => html`<td class="kt-moi ca-dong" data-nhan="Mẫu nên mời">${c.mau_nen_moi?.length ? html`${c.mau_nen_moi.map(nhanMau)}<small>${[...new Set(c.mau_nen_moi.map(m => m.ly_do).filter(Boolean))].join('. ')}</small>` : html`<span class="mo">Chưa có mẫu phù hợp</span>`}</td>`],
    mua: ['Đã mua', c => html`<td class="kt-mua" data-nhan="Đã mua">${c.so_don_mua ? html`<span class="so">${fmt.so(c.so_don_mua)} đơn, ${tr(c.tien_mua)}</span>${c.hang ? html` <span class="tt ${c.hang === 'VIP' ? 'dang' : ''}">${c.hang}</span>` : ''}` : html`<span class="mo">Chưa mua</span>`}${c.mua_cuoi ? html`<small>${fmt.ngay(c.mua_cuoi)}, ${cachDay(c.mua_cuoi)}</small>` : ''}</td>`],
    mac: ['Size, màu', c => html`<td data-nhan="Size, màu">${c.size || '–'}<small>${c.mau_thich || ''}</small></td>`],
    nv: ['Phụ trách', c => html`<td class="kt-mua" data-nhan="Phụ trách">${c.owner_name ? MS.oNguoi(ddNV(c.owner_id), c.owner_name) : html`<span class="mo">Chưa giao</span>`}</td>`],
  };
  const bangKhach = (ds, chon, cot, pt1) => {
    cot = cot.filter(k => k !== 'nv' || App.co('xem_het')).map(k => COT[k]);
    const du = ds.length && ds.every(c => chon.has(c.id));
    return html`<div class="bang the kt-bang">${phanTrang(pt1)}<table><thead><tr><th class="kt-dinh"><label><input type="checkbox" data-het ${du ? 'checked' : ''} aria-label="Chọn mọi khách ở trang này"><span>Khách</span></label></th>${cot.map(([ten, , giai, lop]) => html`<th class="${lop || ''}" title="${giai || ''}">${ten}</th>`)}<th><span class="bc-an">Thao tác</span></th></tr></thead>
      <tbody>${ds.map(c => html`<tr data-id="${c.id}"><td class="kt-dinh dau-the"><div><label class="kt-cham"><input type="checkbox" data-chon="${c.id}" ${chon.has(c.id) ? 'checked' : ''} aria-label="Chọn ${c.name}"></label>${ddKhach(c)}<div>
          <button type="button" class="kt-ten" data-mo>${c.name}</button><small class="so">${fmt.sdt(c.phone)}</small>${c.next_due ? html`<small title="${c.next_title || ''}">Đã có việc ${fmt.ngayNgan(c.next_due)}</small>` : ''}${c.da_co ? html`<span class="tt">Đã có mẫu này</span>` : ''}</div></div></td>
        ${cot.map(x => x[1](c))}<td class="phai-chu goc-the"><button type="button" class="nut be" data-goi title="Gọi xong ghi lại kết quả" aria-label="Gọi và ghi kết quả cho ${c.name}">${icon('goi')}Gọi</button></td></tr>`)}</tbody></table></div>`;
  };

  /* ---- Lên việc hàng loạt ---- */
  function lenViec(khach, ten, xong) {
    const n = khach.length, coViec = khach.filter(c => c.next_due).length, chuaGiao = App.co('xem_het') ? khach.filter(c => !c.owner_id).length : 0;
    const goiY = Math.min(NGAY_TOI_DA, Math.max(1, Math.ceil(n / 30)));
    App.modal({
      tieuDe: `Lên việc gọi cho ${fmt.so(n)} khách`, nut: 'Lên việc',
      than: html`<div class="luoi">${o('Tên việc', html`<input name="title" maxlength="200" value="${ten}">`, { ca: true, bat: true })}
        ${o('Bắt đầu từ ngày', oNgay('due', homNay(), { min: homNay() }), { bat: true })}
        ${o('Chia đều trong mấy ngày', html`<input type="number" name="chia_ngay" inputmode="numeric" min="1" max="${NGAY_TOI_DA}" value="${goiY}">`, { bat: true })}
        <p class="nhac ca" data-tom aria-live="polite"></p>
        ${coViec ? html`<p class="nhac vang ca">${icon('canh')}<span>${fmt.so(coViec)} khách đã có sẵn việc hẹn, sẽ có thêm việc này nữa.</span></p>` : ''}
        ${chuaGiao ? html`<p class="nhac vang ca">${icon('canh')}<span>${fmt.so(chuaGiao)} khách chưa giao cho ai, việc của các khách đó sẽ về bạn.</span></p>` : ''}</div>`,
      mo: d => {
        const tom = () => {
          const f = App.form(d), so = +f.chia_ngay, p = $('[data-tom]', d);
          p.hidden = !(f.due && so >= 1 && so <= NGAY_TOI_DA);
          if (p.hidden) return;
          const ngay = Math.min(so, n), it = Math.floor(n / ngay), nhieu = Math.ceil(n / ngay);
          p.textContent = ngay === 1 ? `Cả ${fmt.so(n)} khách vào ${thuNgay(f.due)}` : `Khoảng ${it === nhieu ? it : `${it} đến ${nhieu}`} khách mỗi ngày, từ ${fmt.ngay(f.due)} đến ${fmt.ngay(congNgay(f.due, ngay - 1))}. Khách đứng trên trong danh sách được gọi trước.`;
        };
        d.addEventListener('input', tom); d.addEventListener('change', tom); tom();
      },
      luu: async f => {
        const chia = Number(f.chia_ngay);
        if (!f.title) throw new Error('Nhập tên việc');
        if (!f.due || f.due < homNay()) throw new Error('Chọn ngày từ hôm nay trở đi');
        if (!Number.isInteger(chia) || chia < 1 || chia > NGAY_TOI_DA) throw new Error(`Số ngày chia phải từ 1 đến ${NGAY_TOI_DA}`);
        const kq = await api.post('/api/khai_thac/len_viec', { ids: khach.map(c => c.id), title: f.title, due: f.due, chia_ngay: chia });
        const bo = kq.bo_qua ?? n - kq.so;
        App.toast(`Đã lên việc cho ${fmt.so(kq.so)} khách${bo > 0 ? `, bỏ qua ${fmt.so(bo)} khách đã có việc này hoặc không liên hệ được` : ''}`);
        xong();
      },
    });
  }

  /* Chép ra bảng dán được vào Sheet, Zalo. Bỏ ký tự làm vỡ cột hoặc bị hiểu thành công thức */
  const sach = s => String(s ?? '').replace(/[\t\r\n]+/g, ' ').replace(/^[\s=+\-@]+/, '');
  const chepKhach = ds => App.chep([['Tên khách', 'Số điện thoại', 'Size', 'Màu thích', 'Đã mua', 'Lần mua cuối'].join('\t'),
    ...ds.map(c => [c.name, fmt.sdt(c.phone), c.size, c.mau_thich, c.ma_hay_mua, fmt.ngay(c.mua_cuoi)].map(sach).join('\t'))].join('\n'));

  /* ---- Thống kê nhanh của đúng nhóm khách đang lọc. Bấm một dòng size, màu, mã để lọc luôn danh sách ---- */
  const HEX = { Xanh: '#2f7d5b', 'Xanh than': '#22375f', Đen: '#1d1d21', Đỏ: '#c0282d', Hồng: '#ec8fb0', Cam: '#e8792b', Nâu: '#7a4b2f', Ghi: '#9aa0a8', Tím: '#7b4fa3', Vàng: '#e9c03a', Cốm: '#b9cf6a', Trắng: '#ffffff', Be: '#e3d3b8' };
  const DO = [['bo', 'Số bộ'], ['khach', 'Khách'], ['tien', 'Doanh số']], KY_MON = [['30', 'Mua trong 30 ngày'], ['90', 'Mua trong 90 ngày'], ['365', 'Mua trong 1 năm']];
  const CHIEU = { size: ['da_size', 'Size'], mau_sac: ['da_mau', 'Màu'], ma: ['da_ma', 'Mã'] }, GON = 6;
  const viet = (k, n) => k === 'tien' ? tr(n) : fmt.so(n), ptCua = (a, b) => b ? pt(a / b * 100) : '–';
  const donVi = k => k === 'tien' ? '' : k === 'bo' ? ' bộ' : ' khách';
  const xem = { do: DO.some(x => x[0] === nho.lay('kt-do')) ? nho.lay('kt-do') : 'bo', mo: nho.lay('kt-tk') ? nho.lay('kt-tk') === '1' : innerWidth > 860, phai: 'thang', het: {} };

  const veSo = t => {
    const o1 = (ten, so, phu, giai = '') => html`<div title="${giai}"><dt>${ten}</dt><dd class="so">${so}</dd><small>${phu}</small></div>`;
    return html`<dl class="kt-so">${o1('Khách nên gọi', fmt.so(t.khach), !App.co('xem_het') ? 'Khách của bạn' : t.chua_giao ? `${fmt.so(t.chua_giao)} chưa giao ai` : 'Đã giao hết')}
      ${o1('Đã mua', tr(t.tien), t.da_mua ? `${tr(Math.round(t.tien / t.da_mua / 1000) * 1000)} mỗi khách` : 'Chưa mua', 'Tổng tiền các đơn đã giao của nhóm khách này')}
      ${o1('Mỗi đơn', t.moi_don == null ? '–' : tr(Math.round(t.moi_don / 1000) * 1000), t.bo_don == null ? 'Chưa có đơn' : `${fmt.so(t.bo_don)} bộ mỗi đơn`, 'Trung bình, không tính khách có số đơn cũ chưa chắc')}
      ${o1('Mua từ 2 lần', ptCua(t.mua_lai, t.da_mua), `${fmt.so(t.mua_lai)} khách`, 'Phần khách đã mua từ 2 đơn trở lên, trên số khách đã mua')}
      ${o1('Từng hoàn, đổi', ptCua(t.hoan_doi, t.da_mua), `${fmt.so(t.hoan_doi)} khách`, 'Phần khách từng hoàn hoặc đổi hàng, trên số khách đã mua')}</dl>`;
  };
  const theChieu = (t, st, k) => {
    const [kh, ten] = CHIEU[k], ds = t[k].filter(x => x.ten), chua = t[k].find(x => !x.ten), dang = st[kh], d = xem.do;
    const tong = d === 'khach' ? null : ds.reduce((a, x) => a + x[d], 0), max = Math.max(0, ...ds.map(x => x[d]));
    ds.sort((a, b) => k === 'size' ? MS.size.indexOf(a.ten) - MS.size.indexOf(b.ten) : b[d] - a[d]);
    const dai = k !== 'size' && ds.length > GON;
    let hien = dai && !xem.het[k] ? ds.slice(0, GON) : ds;
    if (dang && !hien.some(x => x.ten === dang)) { const x = ds.find(y => y.ten === dang); if (x) hien = [...hien.slice(0, -1), x]; }
    return html`<section class="kt-the"><h3>${ten}${chua?.bo > 0 ? html`<small>${fmt.so(chua.bo)} bộ chưa ghi ${ten.toLowerCase()}</small>` : ''}</h3>
      ${ds.length ? html`<div class="kt-ds ${xem.het[k] ? 'het' : ''} ${k}">${hien.map(x => html`<button type="button" data-mon="${kh}" data-gt="${x.ten}" aria-pressed="${String(x.ten === dang)}" title="${ten} ${x.ten}: ${fmt.so(x.khach)} khách, ${fmt.so(x.bo)} bộ, ${fmt.tien(x.tien)}">
        ${k === 'ma' ? MS.anh(x.ten) : k === 'mau_sac' ? html`<i class="kt-cham-mau" style="background:${HEX[x.ten] || '#ccc'}"></i>` : ''}<span class="ten">${x.ten}</span>${vach(x[d], max)}<b class="so">${viet(d, x[d])}</b>${tong == null ? '' : html`<small class="so">${ptCua(x[d], tong)}</small>`}</button>`)}</div>
        ${dai ? html`<button type="button" class="kt-them" data-het-the="${k}" aria-expanded="${String(!!xem.het[k])}">${xem.het[k] ? 'Thu gọn' : `Xem cả ${fmt.so(ds.length)} ${ten.toLowerCase()}`}</button>` : ''}` : html`<p class="mo">Chưa có món nào.</p>`}</section>`;
  };
  const thePhai = t => html`<section class="kt-the kt-phai"><h3><span class="tab" role="group" aria-label="Xem thêm">${[['thang', 'Theo tháng'], ['nhiet', 'Size và màu']].map(([k, ten]) => html`<button type="button" data-phai="${k}" aria-pressed="${String(xem.phai === k)}">${ten}</button>`)}</span></h3><div data-phai-than></div></section>`;
  const ganPhai = (host, t) => {
    const h = $('[data-phai-than]', host), d = xem.do, ten = DO.find(x => x[0] === d)[1];
    if (!h) return;
    if (xem.phai === 'thang') return BD.cot(h, { nhan: t.thang.map(x => x.thang.slice(5) + '/' + x.thang.slice(2, 4)), loat: [{ ten, so: t.thang.map(x => x[d]) }], dang: d === 'tien' ? 'tien' : 'so', cao: 196, moTa: ten + ' theo 12 tháng gần đây' });
    const mau = [...new Set(t.nhiet.map(x => x.mau_sac))].map(m => [m, t.nhiet.filter(x => x.mau_sac === m).reduce((a, x) => a + x[d], 0)]).sort((a, b) => b[1] - a[1]).slice(0, 6).map(x => x[0]);
    ve(h, mau.length ? BD.nhiet({ hang: mau, cot: MS.size, so: mau.map(m => MS.size.map(s => t.nhiet.find(x => x.mau_sac === m && x.size === s)?.[d] || 0)), dang: d === 'tien' ? 'tien' : 'so', ghi: (i, j, v) => viet(d, v) + donVi(d) }) : html`<p class="mo">Chưa có món nào.</p>`);
  };
  const veTK = (t, st) => html`<section class="khoi kt-tk"><div class="kt-tk-dau"><h2><button type="button" data-mo-tk aria-expanded="${String(xem.mo)}">${icon('xuong')}Nhóm khách này mua gì</button></h2>
      ${xem.mo ? html`<div class="kt-tk-nut"><div class="tab" role="group" aria-label="Đo bằng">${DO.map(([k, ten]) => html`<button type="button" data-do="${k}" aria-pressed="${String(xem.do === k)}">${ten}</button>`)}</div>${chon('ky_mon', KY_MON, st.ky_mon, { rong: 'Mọi thời gian', nhan: 'Món mua trong khoảng' })}</div>` : ''}</div>
      ${xem.mo ? html`<div class="kt-luoi">${['size', 'mau_sac', 'ma'].map(k => theChieu(t, st, k))}${thePhai(t)}</div>
        <p class="mo nho-chu">Số bộ là món khách đang giữ, đã trừ hàng trả và tính cả hàng đổi. Bấm vào một dòng để chỉ xem khách đó.${t.khong_mon ? ` ${fmt.so(t.khong_mon)} khách cũ không còn chi tiết món nên chỉ có trong tổng tiền.` : ''}</p>` : ''}</section>`;

  /* ---- Thẻ 1: Nên gọi hôm nay ---- */
  const veNhom = (d, st) => {
    const so = d.dem_nhom || {}, nhom = Object.entries(MS.nhom_mua), tatCa = Object.values(so).reduce((t, x) => t + x.so, 0), max = Math.max(1, ...nhom.map(([k]) => so[k]?.so || 0));
    const o1 = (k, ten, n, tien) => html`<button type="button" data-nhom="${k}" aria-pressed="${String(st.nhom_mua === k)}"><b>${ten} ${dem(n)}</b><span class="so">${tien ? `Đã mua ${tr(tien)}` : k ? 'Chưa có tiền mua' : 'Mọi nhóm'}</span>${k ? vach(n, max) : ''}</button>`;
    return html`<div class="kt-nhom" role="group" aria-label="Nhóm khách theo lần mua cuối">${o1('', 'Tất cả', tatCa)}${nhom.map(([k, ten]) => o1(k, ten, so[k]?.so || 0, so[k]?.tien))}</div>`;
  };
  const veGoi = (d, st, chon, trang) => {
    const chuaMua = d.dem_nhom?.['']?.so || 0;
    return html`${veTK(d.thong_ke, st)}
      ${chuaMua && !st.nhom_mua ? html`<p class="mo nho-chu kt-ghi">Tất cả có gồm ${fmt.so(chuaMua)} khách chưa mua lần nào.</p>` : ''}
      ${d.ds.length ? bangKhach(d.ds, chon, ['diem', 'ly_do', 'moi', 'mac', 'nv'], { ...trang, tong: d.tong })
      : html`<section class="khoi">${st.nhom_mua || st.hang || st.page || st.owner || st.da_size || st.da_mau || st.da_ma ? trong('Không có khách nào khớp', 'Bỏ bớt điều kiện lọc để thấy thêm khách.', html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>`)
        : trong('Hôm nay chưa có khách nên gọi', 'Khách vừa liên hệ trong 7 ngày hoặc đang có đơn chưa giao sẽ không hiện ở đây.')}</section>`}`;
  };

  /* ---- Thẻ 2: Hàng mới về ---- */
  const veHang = (d, st, chon, trang) => {
    if (!d) return html`<section class="khoi">${trong('Nhập hàng vừa về', 'Chọn mã, màu hoặc size ở trên để ra danh sách khách nên báo.')}</section>`;
    return html`${d.luu_y ? html`<p class="nhac vang kt-ghi">${icon('canh')}<span>${d.luu_y}</span></p>` : ''}${d.ds.length ? html`<div class="kt-dau"><p><b class="so">${fmt.so(d.tong)}</b> khách nên báo${d.da_co ? html`<span class="mo">, ${fmt.so(d.da_co)} khách đã có đúng mẫu xếp cuối</span>` : ''}</p>
        <button type="button" class="nut be" data-chep>${icon('chep')}Chép danh sách</button></div>${bangKhach(d.ds, chon, ['ly_do', 'mua', 'mac', 'nv'], { ...trang, tong: d.tong })}`
      : html`<section class="khoi">${trong('Chưa tìm thấy khách hợp với hàng này', 'Thử bỏ bớt size hoặc màu.')}</section>`}`;
  };

  /* ---- Thẻ 3: Kéo mua lần 2 ---- */
  const IT_MAU = 'Dưới 20 khách, tỷ lệ chưa đáng tin';
  const oTyLe = (x, max) => html`<td class="rong">${x.it_mau ? '' : vach(x.pt || 0, max)}</td><td class="phai-chu so ${x.it_mau ? 'mo' : ''}">${pt(x.pt)}${x.it_mau ? html`<small title="${IT_MAU}">Ít khách</small>` : ''}</td>`;
  const dinhPt = ds => Math.max(0, ...ds.filter(x => !x.it_mau).map(x => x.pt || 0));
  const dsTheo = (d, theo) => (theo === 'ma' ? d.theo_ma : d.theo_page) || [];
  const bangTheo = (d, theo) => html`<div class="bc-dau"><h2>Mẫu nào, Page nào kéo khách quay lại</h2><div class="tab" role="group" aria-label="Xem theo">${[['ma', 'Mã'], ['page', 'Page']].map(([k, t]) => html`<button type="button" data-theo="${k}" aria-pressed="${String(k === theo)}">${t}</button>`)}</div></div>
      ${dsTheo(d, theo).length ? html`<div data-theo-ds></div>` : html`<p class="mo">Chưa có khách nào đủ ngày theo dõi.</p>`}`;
  const dongTheo = (ds, theo, max) => html`<div class="bc-cuon"><table class="bc-bang"><thead><tr><th>${theo === 'ma' ? 'Mã mua lần đầu' : 'Page mua lần đầu'}</th><th class="phai-chu">Khách</th><th class="phai-chu">Mua lại</th><th class="rong"><span class="bc-an">Độ lớn</span></th><th class="phai-chu">Tỷ lệ</th></tr></thead>
        <tbody>${ds.map(x => html`<tr><td>${theo === 'ma' && x.ma ? MS.oMa(x.ma) : x[theo] || 'Chưa rõ'}</td><td class="phai-chu so">${fmt.so(x.khach)}</td><td class="phai-chu so">${fmt.so(x.mua_lai)}</td>${oTyLe(x, max)}</tr>`)}</tbody></table></div>`;
  const ganTheo = (host, d, theo) => { ve(host, bangTheo(d, theo)); const h = $('[data-theo-ds]', host), ds = dsTheo(d, theo), max = dinhPt(ds); if (h) App.chiaTrang(h, ds, x => dongTheo(x, theo, max)); };
  const veLan2 = (d, st, chon, trang) => {
    const t = d.ty_le, co = d.theo_thang.some(x => x.khach_moi), ds = d.can_keo, tong = d.tong_keo ?? ds.length;
    const thang = d.theo_thang.map(x => ({ ...x, it_mau: x.it_mau ?? x.khach_moi < 20 })), max = dinhPt(thang);
    return html`<section class="khoi kt-tl"><div><span>Tỷ lệ mua lần 2</span><b class="so">${pt(t.pt)}</b></div><p>${t.khach_1 ? html`<b class="so">${fmt.so(t.khach_2)}</b> trong <b class="so">${fmt.so(t.khach_1)}</b> khách đã mua thêm.` : 'Chưa đủ khách để tính.'}
        ${d.cua_so?.mo_ta ? html`<span class="mo">${d.cua_so.mo_ta}. Cần đủ ${d.cua_so.ngay} ngày theo dõi nên phần này tính theo tháng, không lọc theo ngày.</span>` : ''}${t.it_mau && t.khach_1 ? html`<span class="mo">${IT_MAU}.</span>` : ''}</p></section>
      <div class="kt-hai"><section class="khoi"><h2>Theo tháng mua lần đầu</h2>${co ? html`<div class="bc-cuon"><table class="bc-bang"><thead><tr><th>Tháng</th><th class="phai-chu">Khách mới</th><th class="phai-chu">Mua lại</th><th class="rong"><span class="bc-an">Độ lớn</span></th><th class="phai-chu">Tỷ lệ</th><th class="phai-chu" title="Trung bình số ngày từ lần mua đầu tới lần thứ hai">Sau mấy ngày</th></tr></thead>
          <tbody>${[...thang].reverse().map(x => html`<tr><td>${thangChu(x.thang)}${x.du_ngay === false ? html`<small>Còn đang tăng</small>` : ''}</td><td class="phai-chu so">${fmt.so(x.khach_moi)}</td><td class="phai-chu so">${fmt.so(x.mua_lai)}</td>${oTyLe(x, max)}<td class="phai-chu so">${x.ngay_tb == null ? '–' : fmt.so(Math.round(x.ngay_tb))}</td></tr>`)}</tbody></table></div>
          ${thang.some(x => x.du_ngay === false) ? html`<p class="mo nho-chu kt-chan">Tháng ghi "Còn đang tăng": khách mới mua chưa lâu, đừng so với tháng cũ.</p>` : ''}` : html`<p class="mo">Chưa có khách mua lần đầu trong khoảng này.</p>`}</section>
        <section class="khoi" data-khoi-theo></section></div>
      <div class="kt-dau"><h2>Khách cần kéo ${dem(tong)}</h2><p class="mo">Mới mua đúng 1 đơn, cách đây ${d.keo[0]} đến ${d.keo[1]} ngày</p></div>
      ${ds.length ? bangKhach(ds, chon, ['diem', 'ly_do', 'moi', 'mac', 'nv'], { ...trang, tong }) : html`<section class="khoi">${trong('Chưa có khách cần kéo', 'Khách vừa liên hệ trong 7 ngày sẽ không hiện ở đây.')}</section>`}`;
  };

  App.page('khai-thac', {
    thanhKhach: true, ten: 'Khai thác khách', icon: 'sao', nhom: 'Khách và đơn', quyen: ['ms_khai_thac'],
    async render(el, q) {
      const st = {
        the: THE.some(t => t[0] === q.the) ? q.the : 'goi', nhom_mua: q.nhom_mua in MS.nhom_mua ? q.nhom_mua : '', hang: MS.hang_khach.includes(q.hang) ? q.hang : '',
        page: q.page || '', owner: App.co('xem_het') ? q.owner || '' : '', ma: q.ma || '', mau_sac: q.mau_sac || '', size: q.size || '',
        da_ma: q.da_ma || '', da_mau: MS.mau_sac.includes(q.da_mau) ? q.da_mau : '', da_size: MS.size.includes(q.da_size) ? q.da_size : '', ky_mon: KY_MON.some(k => k[0] === q.ky_mon) ? q.ky_mon : '',
        thang: ['3', '6', '12'].includes(q.thang) ? q.thang : '6', theo: 'ma',
      };
      let luot = 0, d = null, sp = [], pages = st.page ? [st.page] : [];
      const DUONG = { goi: '/api/khai_thac/goi_hom_nay', hang: '/api/khai_thac/hang_moi', lan2: '/api/khai_thac/lan_2' };
      const tick = () => giu.chon, tongDs = () => (st.the === 'lan2' ? d?.tong_keo : d?.tong) || 0, ds = () => (st.the === 'lan2' ? d?.can_keo : d?.ds) || [];

      ve(el, html`<div class="dau"><h1>Khai thác khách</h1><div class="tab" role="group" aria-label="Danh sách">${THE.map(([k, t]) => html`<button type="button" data-the="${k}">${t}</button>`)}</div></div>
        <div class="kt-tren"><div><div class="kt-loc"></div><div data-nhom-khach></div></div><div data-so></div></div><div class="bc-than kt-than" data-than></div>
        <div class="kt-chon" hidden><b aria-live="polite"></b><span class="nhom-nut"><button type="button" class="nut phu" data-bo>Bỏ chọn</button><button type="button" class="nut phu" data-chon-het></button><button type="button" class="nut" data-chep-chon>${icon('chep')}Chép danh sách</button><button type="button" class="nut chinh" data-len>${icon('lich')}Lên việc gọi</button></span></div>`);
      const than = $('.kt-than', el), loc = $('.kt-loc', el), thanh = $('.kt-chon', el);

      const thamSo = () => st.the === 'goi' ? { owner: st.owner, nhom_mua: st.nhom_mua, hang: st.hang, page: st.page, size: st.da_size, mau_sac: st.da_mau, ma: st.da_ma, ky_mon: st.ky_mon }
        : st.the === 'hang' ? { ma: st.ma, mau_sac: st.mau_sac, size: st.size, owner: st.owner } : { thang: st.thang, owner: st.owner };
      const coGiaTri = x => Object.fromEntries(Object.entries(x).filter(([, v]) => v));
      const chonNV = () => App.co('xem_het') ? html`<select name="owner" aria-label="Người phụ trách"><option value="">Tất cả nhân viên</option><option value="0" ${st.owner === '0' ? 'selected' : ''}>Chưa giao</option>${App.meta.users.filter(u => u.active && u.sale).map(u => html`<option value="${u.id}" ${String(u.id) === st.owner ? 'selected' : ''}>${u.name}</option>`)}</select>` : '';

      const nhanCu = (ds, v) => v && !ds.includes(v) ? [v, ...ds] : ds;
      /* Mã có khai màu, size thì chỉ hiện màu, size của mã đó */
      const chonHang = (ten, v) => {
        const m = sp.find(s => s.ma === v.ma.toUpperCase());
        return chon(ten, nhanCu(m?.[ten]?.length ? m[ten] : MS[ten], v[ten]), v[ten], { rong: ten === 'size' ? 'Mọi size' : 'Mọi màu' });
      };
      const dsMa = () => sp.map(s => html`<option value="${s.ma}">${s.ten || ''}</option>`);
      const theoMa = () => { const v = App.form($('form', loc)); for (const ten of ['mau_sac', 'size']) { const t = document.createElement('div'); ve(t, chonHang(ten, v)); $(`[name=${ten}]`, loc).replaceWith(t.firstElementChild); } };
      const veLoc = () => {
        ve(loc, st.the === 'goi' ? html`<div class="loc">${chon('hang', MS.hang_khach, st.hang, { rong: 'Mọi hạng khách', nhan: 'Hạng khách' })}${pages.length ? chon('page', nhanCu(pages, st.page), st.page, { rong: 'Mọi Page', nhan: 'Page' }) : ''}${chonNV()}${Object.values(CHIEU).filter(([k]) => st[k]).map(([k, ten]) => html`<button type="button" class="kt-the-loc" data-bo-mon="${k}" title="Bỏ điều kiện này">${ten} <b>${st[k]}</b><span aria-hidden="true">×</span><span class="bc-an">Bỏ lọc</span></button>`)}</div>`
          : st.the === 'hang' ? html`<form class="loc kt-hang">${o('Mã', html`<input name="ma" list="kt-ds-ma" value="${st.ma}" placeholder="Ví dụ BD522" autocomplete="off" autocapitalize="characters" maxlength="20">`)}<datalist id="kt-ds-ma">${dsMa()}</datalist>
              ${o('Màu', chonHang('mau_sac', st))}${o('Size', chonHang('size', st))}
              ${App.co('xem_het') ? o('Người phụ trách', chonNV()) : ''}<button class="nut chinh">${icon('tim')}Tìm khách</button></form>`
          : html`<div class="loc">${chon('thang', [['3', '3 tháng gần đây'], ['6', '6 tháng gần đây'], ['12', '12 tháng gần đây']], st.thang, { nhan: 'Khoảng thời gian' })}${chonNV()}</div>`);
      };

      const veChon = () => {
        const n = tick().size, hien = ds().filter(c => tick().has(c.id)).length, het = $('[data-het]', than), tat = Math.min(LAY_TOI_DA, tongDs());
        thanh.hidden = !n; $('b', thanh).textContent = `Đã chọn ${fmt.so(n)} khách`;
        $('[data-chon-het]', thanh).hidden = n >= tat; $('[data-chon-het]', thanh).textContent = `Chọn cả ${fmt.so(tat)} khách`;
        if (het) { het.checked = hien > 0 && hien === ds().length; het.indeterminate = hien > 0 && hien < ds().length; }
      };
      const veThan = () => {
        const trang = { trang: giu.trang, moi: soDong() }, goi = st.the === 'goi';
        ve($('[data-nhom-khach]', el), goi ? veNhom(d, st) : ''); ve($('[data-so]', el), goi ? veSo(d.thong_ke) : '');
        ve(than, st.the === 'goi' ? veGoi(d, st, tick(), trang) : st.the === 'hang' ? veHang(d, st, tick(), trang) : veLan2(d, st, tick(), trang));
        if (st.the === 'lan2') ganTheo($('[data-khoi-theo]', than), d, st.theo);
        if (goi) ganPhai(than, d.thong_ke);
        veChon();
      };

      const tai = async () => {
        const l = ++luot, ts = thamSo(), khoa = st.the + JSON.stringify(ts), moi = soDong();
        $$('[data-the]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.the === st.the)));
        if (giu.khoa !== khoa) giu = { khoa, chon: new Map(), trang: 1 };
        if (st.the === 'hang' && !(st.ma || st.mau_sac || st.size)) { d = null; return veThan(); }
        try {
          const kq = await App.nap(than, () => api.get(DUONG[st.the], { ...ts, trang: giu.trang, moi }));
          if (l !== luot) return;
          d = kq; giu.trang = d.trang;
          ds().forEach((c, i) => { c.tt_ds = (d.trang - 1) * moi + i; if (tick().has(c.id)) tick().set(c.id, c); });
          veThan();
        } catch (e) {
          if (l !== luot) return;
          d = null; thanh.hidden = true;
          ve(than, html`<section class="khoi">${e.ma === 400 ? trong(e.message, 'Xem lại điều kiện ở trên rồi tìm lại.') : trong('Chưa tải được danh sách', e.message, html`<button type="button" class="nut" data-lai>Thử lại</button>`)}</section>`);
        }
      };
      /* Người dùng đổi điều kiện: ghi vào đường dẫn rồi tải lại tại chỗ, bảng cũ đứng yên tới khi có bảng mới */
      const doi = () => { const { size, mau_sac, ma, ...con } = thamSo(); MS.ghiQ('khai-thac', st.the === 'goi' ? { the: st.the, ...con, da_size: size, da_mau: mau_sac, da_ma: ma } : { the: st.the, ...thamSo() }); return tai(); };
      /* Cả danh sách theo đúng thứ tự đang xếp, để chọn hết hoặc chép hết */
      const layHet = async () => { const r = await api._layMoi(DUONG[st.the] + '?' + new URLSearchParams(MS.sach({ ...thamSo(), moi: LAY_TOI_DA }))); return (r.can_keo || r.ds).map((c, i) => ({ ...c, tt_ds: i })); };
      const lenLai = () => { giu.chon = new Map(); App.demViec(); tai(); };

      on(el, 'click', '[data-the]', b => { if (b.dataset.the === st.the) return; st.the = b.dataset.the; veLoc(); doi(); });
      on(loc, 'change', 'select', s => { if (st.the === 'hang') return; st[s.name] = s.value; doi(); });
      on(loc, 'change', '[name=ma]', theoMa);
      on(loc, 'submit', 'form', (f, e) => {
        e.preventDefault();
        const v = App.form(f);
        if (!v.ma && !v.mau_sac && !v.size) return App.toast('Chọn mã, màu hoặc size vừa về', 'loi');
        Object.assign(st, v, { ma: v.ma.toUpperCase() }); doi();
      });
      /* Vẽ lại riêng phần thống kê, bảng khách bên dưới đứng yên */
      const veLaiTK = giuNut => { const cu = $('.kt-tk', than), t = document.createElement('div'); ve(t, veTK(d.thong_ke, st)); cu.replaceWith(t.firstElementChild); ganPhai(than, d.thong_ke); $(giuNut, than)?.focus({ preventScroll: true }); };
      on(than, 'click', '[data-mo-tk]', () => { xem.mo = !xem.mo; nho.dat('kt-tk', xem.mo ? '1' : '0'); veLaiTK('[data-mo-tk]'); });
      on(than, 'click', '[data-do]', b => { xem.do = b.dataset.do; nho.dat('kt-do', xem.do); veLaiTK(`[data-do="${xem.do}"]`); });
      on(than, 'click', '[data-phai]', b => { xem.phai = b.dataset.phai; veLaiTK(`[data-phai="${xem.phai}"]`); });
      on(than, 'click', '[data-het-the]', b => { const k = b.dataset.hetThe; xem.het[k] = !xem.het[k]; veLaiTK(`[data-het-the="${k}"]`); });
      on(than, 'change', '[name=ky_mon]', s => { st.ky_mon = s.value; doi(); });
      on(than, 'click', '[data-mon]', async b => { const { mon, gt } = b.dataset; st[mon] = st[mon] === gt ? '' : gt; veLoc(); await doi(); $(`[data-mon="${mon}"][data-gt="${gt}"]`, than)?.focus({ preventScroll: true }); });
      on(loc, 'click', '[data-bo-mon]', b => { st[b.dataset.boMon] = ''; veLoc(); doi(); });
      on(el, 'click', '[data-nhom]', b => { st.nhom_mua = b.dataset.nhom; doi(); });
      on(than, 'click', '[data-bo-loc]', () => { st.nhom_mua = st.hang = st.page = st.owner = st.da_size = st.da_mau = st.da_ma = ''; veLoc(); doi(); });
      on(than, 'click', '[data-lai]', () => tai());
      on(than, 'click', '.kt-bang .phan-trang [data-trang]', b => { giu.trang = +b.dataset.trang; tai(); });
      on(than, 'change', '.kt-bang .phan-trang [name=moi]', () => { giu.trang = 1; tai(); });
      on(than, 'click', '[data-theo]', b => { st.theo = b.dataset.theo; ganTheo($('[data-khoi-theo]', than), d, st.theo); $(`[data-theo="${st.theo}"]`, than).focus(); });
      on(than, 'click', 'tr[data-id]', (t, e) => {
        const c = ds().find(x => x.id === +t.dataset.id);
        if (e.target.closest('[data-goi]')) return App.ghiNhan({ customer: c, xong: () => { giu.chon.delete(c.id); App.demViec(); tai(); } });
        if (e.target.closest('[data-chon]') || (e.target.closest('.kt-dinh') && !e.target.closest('[data-mo]'))) return;
        App.moKhach(c.id);
      });
      on(than, 'change', '[data-chon]', i => { const id = +i.dataset.chon; if (i.checked) tick().set(id, ds().find(c => c.id === id)); else tick().delete(id); veChon(); });
      on(than, 'change', '[data-het]', i => { for (const c of ds()) if (i.checked) tick().set(c.id, c); else tick().delete(c.id); $$('[data-chon]', than).forEach(x => { x.checked = i.checked; }); veChon(); });
      const daChon = () => [...tick().values()].sort((a, b) => a.tt_ds - b.tt_ds);
      on(than, 'click', '[data-chep]', b => App.lam(b, async () => chepKhach((await layHet()).filter(c => !c.da_co))));
      on(thanh, 'click', '[data-chep-chon]', () => chepKhach(daChon()));
      on(thanh, 'click', '[data-chon-het]', b => App.lam(b, async () => { giu.chon = new Map((await layHet()).map(c => [c.id, c])); $$('[data-chon]', than).forEach(x => { x.checked = true; }); veChon(); }));
      on(thanh, 'click', '[data-bo]', () => { giu.chon = new Map(); $$('[data-chon]', than).forEach(x => { x.checked = false; }); veChon(); });
      on(thanh, 'click', '[data-len]', () => lenViec(daChon(), st.the === 'goi' ? 'Gọi chăm khách cũ' : st.the === 'lan2' ? 'Mời mua lần 2'
        : 'Báo hàng mới ' + [st.ma, st.mau_sac && 'màu ' + st.mau_sac.toLowerCase(), st.size && 'size ' + st.size].filter(Boolean).join(', '), lenLai));

      sp = App.meta.san_pham;
      /* Danh sách Page chỉ để gợi ý khi chọn, thiếu thì vẫn dùng được */
      await Promise.all([tai(), api.get('/api/khai_thac/loc').then(x => { pages = x.page; }).catch(() => { })]);
      veLoc(); if (st.the === 'hang') theoMa();
    },
  });
})();
