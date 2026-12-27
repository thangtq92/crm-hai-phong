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

  /* ---- Bảng khách dùng chung cho cả ba thẻ ----
     Nhãn nhịp mua chỉ ghi số ngày, màu đã nói nhóm; câu đủ nằm ở title. chung = lý do mọi khách ở trang đều có, ghi một lần phía trên bảng */
  const conLy = (c, chung) => mang(c.ly_do).slice(c.nhom_mua ? 1 : 0).filter(l => !chung.includes(l));
  const khongLy = (c, chung) => !c.nhom_mua && !c.hang && !mang(c.canh_bao).length && !conLy(c, chung).length;
  const gonVi = l => l.replace(/^Khách (.)/, (_, k) => k.toUpperCase());
  const COT = {
    diem: ['Điểm', c => html`<td class="phai-chu so kt-o-diem ${c.diem ? '' : 'bo-dd'}" data-nhan="Điểm"><b class="kt-diem ${c.diem >= 80 ? 'cao' : c.diem >= 50 ? 'vua' : ''}">${c.diem}</b></td>`, 'Từ 0 đến 100: đúng nhịp mua lại, hạng khách, tiền đã mua; trừ điểm khách hay hoàn', 'phai-chu'],
    ly_do: ['Vì sao nên gọi', (c, chung) => html`<td class="kt-ly ca-dong ${khongLy(c, chung) ? 'bo-dd' : ''}" data-nhan="Vì sao nên gọi"><span class="kt-cac-nhan">${c.nhom_mua ? html`<span class="kt-nhan kt-n-${c.nhom_mua}" title="${mang(c.ly_do)[0]}">${icon(BIEU[c.nhom_mua])}${mang(c.ly_do)[0].split(', ')[0]}</span>` : ''}${MS.nhanHang(c.hang)}</span>${conLy(c, chung).map(l => html`<span>${l}</span>`)}${mang(c.canh_bao).map(l => html`<span class="kt-canh">${icon('canh')}${l}</span>`)}</td>`],
    moi: ['Mẫu nên mời', c => html`<td class="kt-moi ca-dong ${c.mau_nen_moi?.length ? '' : 'bo-dd'}" data-nhan="Mẫu nên mời">${c.mau_nen_moi?.length ? html`${c.mau_nen_moi.map(nhanMau)}<small>${[...new Set(c.mau_nen_moi.map(m => m.ly_do).filter(Boolean))].map(gonVi).join('. ')}</small>` : html`<span class="mo" title="Chưa có mẫu phù hợp">–</span>`}</td>`],
    mua: ['Đã mua', c => html`<td class="kt-mua ${c.so_don_mua ? '' : 'bo-dd'}" data-nhan="Đã mua">${c.so_don_mua ? html`<span class="so">${fmt.so(c.so_don_mua)} đơn, ${tr(c.tien_mua)}</span> ${MS.nhanHang(c.hang)}` : html`<span class="mo">Chưa mua</span>`}${c.mua_cuoi ? html`<small>${fmt.ngay(c.mua_cuoi)}, ${cachDay(c.mua_cuoi)}</small>` : ''}</td>`],
    mac: ['Size, màu', c => html`<td class="kt-mac ${c.size || c.mau_thich ? '' : 'bo-dd'}" data-nhan="Size, màu">${c.size || '–'}<small>${c.mau_thich || ''}</small></td>`],
    nv: ['Phụ trách', c => html`<td class="kt-mua kt-nv ${c.owner_name ? '' : 'bo-dd'}" data-nhan="Phụ trách">${c.owner_name ? MS.oNguoi(ddNV(c.owner_id), c.owner_name) : html`<span class="mo">Chưa giao</span>`}</td>`],
  };
  const bangKhach = (ds, chon, cot, pt1) => {
    const moi_ = f => ds.length > 1 && ds.every(f), chung = moi_(() => true) ? mang(ds[0].ly_do).slice(ds[0].nhom_mua ? 1 : 0).filter(l => ds.every(c => conLy(c, []).includes(l))) : [];
    const an = { ly_do: moi_(c => khongLy(c, chung)), moi: cot.includes('moi') && moi_(c => !c.mau_nen_moi?.length), mac: moi_(c => !c.size && !c.mau_thich) };
    const ghi = [...chung, an.moi && 'chưa có mẫu phù hợp để mời', an.mac && 'chưa rõ size, màu'].filter(Boolean).join(', ');
    cot = cot.filter(k => !an[k] && (k !== 'nv' || App.co('xem_het'))).map(k => COT[k]);
    const du = ds.length && ds.every(c => chon.has(c.id));
    return html`<div class="bang the kt-bang">${phanTrang(pt1)}${ghi ? html`<p class="kt-chung">Cả ${fmt.so(ds.length)} khách ở trang này: ${ghi[0].toLowerCase() + ghi.slice(1)}.</p>` : ''}<table><thead><tr><th class="kt-dinh"><label><input type="checkbox" data-het ${du ? 'checked' : ''} aria-label="Chọn mọi khách ở trang này"><span>Khách</span></label></th>${cot.map(([ten, , giai, lop]) => html`<th class="${lop || ''}" title="${giai || ''}">${ten}</th>`)}<th><span class="bc-an">Thao tác</span></th></tr></thead>
      <tbody>${ds.map(c => html`<tr data-id="${c.id}"><td class="kt-dinh dau-the"><div><label class="kt-cham"><input type="checkbox" data-chon="${c.id}" ${chon.has(c.id) ? 'checked' : ''} aria-label="Chọn ${c.name}"></label>${ddKhach(c)}<div>
          <button type="button" class="kt-ten" data-mo>${c.name}</button>${c.phone ? html`<a class="kt-sdt so" href="tel:${c.phone}">${fmt.sdt(c.phone)}</a>` : ''}${c.next_due ? html`<small title="${c.next_title || ''}">Đã có việc ${fmt.ngayNgan(c.next_due)}</small>` : ''}${c.da_co ? html`<span class="tt">Đã có mẫu này</span>` : ''}</div></div></td>
        ${cot.map(x => x[1](c, chung))}<td class="phai-chu goc-the"><button type="button" class="nut be" data-goi title="Gọi xong ghi lại kết quả" aria-label="Gọi và ghi kết quả cho ${c.name}">${icon('goi')}Gọi</button></td></tr>`)}</tbody></table></div>`;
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
  const CHIEU = { size: ['da_size', 'Size'], mau_sac: ['da_mau', 'Màu'], ma: ['da_ma', 'Mã'] };
  const viet = (k, n) => k === 'tien' ? tr(n) : fmt.so(n), ptCua = (a, b) => b ? pt(a / b * 100) : '–', nghin = n => tr(Math.round(n / 1000) * 1000);
  const DON_VI = { bo: 'bộ', khach: 'khách', tien: '' };
  /* Sale vào để gọi nên mặc định thu gọn, quản lý thì mở. Điện thoại luôn thu gọn lúc vào, để thấy khách trước */
  const xem = { do: DO.some(x => x[0] === nho.lay('kt-do')) ? nho.lay('kt-do') : 'bo', mo: null, het: false };
  const dangMo = () => xem.mo ??= !dienThoai() && (nho.lay('kt-tk') ? nho.lay('kt-tk') === '1' : App.co('xem_het'));
  const coTK = (t, st) => !!t && !!(st.ky_mon || t.tien || t.size.length || t.ma.length);

  /* Dữ liệu một chiều (size, màu, mã) theo cách đo đang chọn, kèm nút bấm để lọc */
  const chieu = (t, st, k) => {
    const [kh, ten] = CHIEU[k], d = xem.do, ds = t[k].filter(x => x.ten && x[d] > 0).sort((a, b) => b[d] - a[d]);
    const tong = ds.reduce((a, x) => a + x[d], 0), dang = st[kh];
    return { ds, dang, tong, max: ds[0]?.[d] || 0, chua: t[k].find(x => !x.ten)?.bo || 0,
      nut: (x, lop, trongNut, style = '') => html`<button type="button" class="${lop}" data-mon="${kh}" data-gt="${x.ten}" aria-pressed="${String(x.ten === dang)}" ${style ? html`style="${style}"` : ''} title="${ten} ${x.ten}: ${fmt.so(x.khach)} khách, ${fmt.so(x.bo)} bộ, ${fmt.tien(x.tien)}">${trongNut}</button>` };
  };
  const dauThe = (bieu, ten, phu = '') => html`<h3>${icon(bieu)}<span>${ten}</span>${phu ? html`<small>${phu}</small>` : ''}</h3>`;
  const trongThe = html`<p class="mo">Chưa có món nào.</p>`;

  const theTien = t => {
    const max = Math.max(1, ...t.thang.map(x => x.tien)), o1 = (so, ten, giai) => html`<div title="${giai}"><dd class="so">${so}</dd><dt>${ten}</dt></div>`;
    return html`<section class="kt-the kt-tien">${dauThe('tien', 'Đã mua')}<p class="kt-lon"><b class="so">${tr(t.tien)}</b><span>${t.da_mua ? `${nghin(t.tien / t.da_mua)} mỗi khách` : 'Chưa mua lần nào'}</span></p>
      <div class="kt-thang" role="img" aria-label="Doanh số 12 tháng gần đây">${t.thang.map(x => html`<i title="${thangChu(x.thang)}: ${fmt.tien(x.tien)}" style="--c:${(x.tien / max * 100).toFixed(1)}%"></i>`)}</div>
      <p class="kt-moc"><span>${thangChu(t.thang[0].thang)}</span><span>${thangChu(t.thang.at(-1).thang)}</span></p>
      <dl>${o1(t.moi_don == null ? '–' : nghin(t.moi_don), 'mỗi đơn', `Trung bình ${fmt.so(t.bo_don || 0)} bộ mỗi đơn. Không tính khách có số đơn cũ chưa chắc`)}
        ${o1(ptCua(t.mua_lai, t.da_mua), 'mua từ 2 lần', `${fmt.so(t.mua_lai)} trong ${fmt.so(t.da_mua)} khách đã mua`)}
        ${o1(ptCua(t.hoan_doi, t.da_mua), 'từng hoàn, đổi', `${fmt.so(t.hoan_doi)} trong ${fmt.so(t.da_mua)} khách đã mua`)}</dl></section>`;
  };
  const theSize = (t, st) => {
    const c = chieu(t, st, 'size'), d = xem.do, hien = MS.size.map(z => c.ds.find(x => x.ten === z)).filter(Boolean);
    return html`<section class="kt-the">${dauThe('nguoi', 'Size', c.ds[0] ? `Nhiều nhất: ${c.ds[0].ten}` : '')}${hien.length ? html`<div class="kt-cot">${hien.map(x => c.nut(x, x === c.ds[0] ? 'nhat' : '',
      html`<b class="so">${d === 'khach' ? fmt.so(x[d]) : x[d] / c.tong < .005 ? '<1%' : Math.round(x[d] / c.tong * 100) + '%'}</b><i style="height:calc((100% - 58px) * ${(x[d] / c.max).toFixed(3)})"></i><span>${x.ten}</span>`))}</div>` : trongThe}</section>`;
  };
  const theMau = (t, st) => {
    const c = chieu(t, st, 'mau_sac'), d = xem.do, NHIEU = 8, dau = c.ds.slice(0, NHIEU), dang = c.ds.find(x => x.ten === c.dang);
    const hien = !dang || dau.includes(dang) ? dau : [...dau.slice(0, -1), dang];
    return html`<section class="kt-the">${dauThe('hop', 'Màu', c.ds[0] ? `Nhiều nhất: ${c.ds[0].ten}` : '')}${c.ds.length ? html`<div class="kt-dai" aria-hidden="true">${c.ds.map(x => html`<i title="${x.ten}" style="flex:${x[d]};background:${HEX[x.ten] || '#ccc'}"></i>`)}</div>
      <div class="kt-mausac">${hien.map(x => c.nut(x, '', html`<i style="background:${HEX[x.ten] || '#ccc'}"></i><span>${x.ten}</span><b class="so">${d === 'khach' ? fmt.so(x[d]) : ptCua(x[d], c.tong)}</b>`))}</div>` : trongThe}</section>`;
  };
  const theMa = (t, st) => {
    const c = chieu(t, st, 'ma'), d = xem.do, it1 = 6, dang = c.ds.find(x => x.ten === c.dang), dau = c.ds.slice(0, xem.het ? 60 : it1);
    const hien = !dang || dau.includes(dang) ? dau : [dang, ...dau.slice(0, -1)];
    return html`<section class="kt-the kt-the-ma">${dauThe('sao', 'Mẫu mua nhiều', c.ds.length > it1 ? html`<button type="button" data-het-ma aria-expanded="${String(xem.het)}">${xem.het ? 'Thu gọn' : `Xem thêm`}</button>` : '')}${hien.length ? html`<div class="kt-ma ${xem.het ? 'het' : ''}">${hien.map(x => c.nut(x, '',
      html`${MS.anh(x.ten)}<span><b>${x.ten}</b><small class="so">${viet(d, x[d])} ${DON_VI[d]}</small></span><em class="so">${c.ds.indexOf(x) + 1}</em>`))}</div>` : trongThe}</section>`;
  };
  const veTK = (t, st) => {
    const ghi = `Số bộ là món khách đang giữ, đã trừ hàng trả và tính cả hàng đổi.${t.khong_mon ? ` ${fmt.so(t.khong_mon)} khách cũ không còn chi tiết món nên chỉ có trong tổng tiền.` : ''}`;
    return html`<section class="kt-tk ${dangMo() ? '' : 'dong'}"><div class="kt-tk-dau"><h2><button type="button" data-mo-tk aria-expanded="${String(dangMo())}">${icon('xuong')}Khách này mua gì</button></h2>
      ${dangMo() ? html`<p class="mo" title="${ghi}">Bấm vào size, màu, mẫu để lọc danh sách bên dưới</p><div class="tab" role="group" aria-label="Đo bằng">${DO.map(([k, ten]) => html`<button type="button" data-do="${k}" aria-pressed="${String(xem.do === k)}">${ten}</button>`)}</div>${chon('ky_mon', KY_MON, st.ky_mon, { rong: 'Mọi thời gian', nhan: 'Món mua trong khoảng' })}` : ''}</div>
      ${dangMo() ? html`<div class="kt-luoi">${theTien(t)}${theSize(t, st)}${theMau(t, st)}${theMa(t, st)}</div>` : ''}</section>`;
  };

  /* ---- Thẻ 1: Nên gọi hôm nay ---- */
  const BIEU = { '': 'khach', moi: 'xong', can_cham: 'goi', nguoi: 'dong_ho', ngu_dong: 'lui' }, KHI = { moi: 'trong 30 ngày', can_cham: '31 đến 90 ngày', nguoi: '91 đến 180 ngày', ngu_dong: 'trên 180 ngày' };
  const veNhom = (d, st) => {
    const so = d.dem_nhom || {}, nhom = Object.entries(MS.nhom_mua), tong = k => Object.values(so).reduce((t, x) => t + x[k], 0), chuaMua = so['']?.so || 0;
    const o1 = (k, ten, n, phu) => html`<button type="button" class="kt-n-${k || 'het'} ${k && !n ? 'rong' : ''}" data-nhom="${k}" aria-pressed="${String(st.nhom_mua === k)}"><i>${icon(BIEU[k])}</i><span><small>${ten}${k ? html`<span class="khi">, ${KHI[k]}</span>` : ''}</small><b class="so" data-chay="nhom-${k}">${fmt.so(n)}</b><small class="so">${phu}</small></span></button>`;
    return html`<div class="kt-nhom" role="group" aria-label="Nhóm khách theo lần mua cuối">${o1('', 'Tất cả nên gọi', tong('so'), chuaMua ? `${fmt.so(chuaMua)} chưa mua lần nào` : 'Mọi nhóm')}${nhom.map(([k, ten]) => o1(k, ten, so[k]?.so || 0, so[k]?.tien ? `Đã mua ${tr(so[k].tien)}` : 'Chưa có tiền mua'))}</div>`;
  };
  const veGoi = (d, st, chon, trang) => {
    return html`${coTK(d.thong_ke, st) ? veTK(d.thong_ke, st) : ''}
      ${d.ds.length ? bangKhach(d.ds, chon, ['diem', 'ly_do', 'moi', 'mac', 'nv'], { ...trang, tong: d.tong })
      : html`<section class="khoi">${st.nhom_mua || st.hang || st.page || st.owner || st.da_size || st.da_mau || st.da_ma ? trong('Không có khách nào khớp', 'Bỏ bớt điều kiện lọc để thấy thêm khách.', html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>`)
        : trong('Hôm nay chưa có khách nên gọi', 'Khách vừa liên hệ trong 7 ngày hoặc đang có đơn chưa giao sẽ không hiện ở đây.')}</section>`}`;
  };

  /* ---- Thẻ 2: Hàng mới về ---- */
  const tenHang = st => [st.ma, st.mau_sac && 'màu ' + st.mau_sac.toLowerCase(), st.size && 'size ' + st.size].filter(Boolean).join(', ');
  const veHang = (d, st, chon, trang) => {
    if (!d) return html`<section class="khoi">${trong('Nhập hàng vừa về', 'Chọn mã, màu hoặc size ở trên để ra danh sách khách nên báo.')}</section>`;
    return html`${d.luu_y ? html`<p class="nhac vang kt-ghi">${icon('canh')}<span>${d.luu_y}</span></p>` : ''}${d.ds.length ? html`<div class="kt-dau"><p><b class="so">${fmt.so(d.tong)}</b> khách nên báo ${tenHang(st)}${d.da_co ? html`<span class="mo">, ${fmt.so(d.da_co)} khách đã có đúng mẫu xếp cuối</span>` : ''}</p>
        <button type="button" class="nut be" data-chep>${icon('chep')}Chép<span class="kt-dai-chu"> danh sách</span></button></div>${bangKhach(d.ds, chon, ['ly_do', 'mua', 'mac', 'nv'], { ...trang, tong: d.tong })}`
      : html`<section class="khoi">${trong('Chưa tìm thấy khách hợp với hàng này', 'Thử bỏ bớt size hoặc màu.')}</section>`}`;
  };

  /* ---- Thẻ 3: Kéo mua lần 2 ---- */
  const IT_MAU = 'Dưới 20 khách, tỷ lệ chưa đáng tin';
  const oTyLe = (x, max) => html`<td class="rong">${x.it_mau ? '' : vach(x.pt || 0, max)}</td><td class="phai-chu so ${x.it_mau ? 'mo' : ''}">${pt(x.pt)}${x.it_mau ? html`<small title="${IT_MAU}">Ít khách</small>` : ''}</td>`;
  const dinhPt = ds => Math.max(0, ...ds.filter(x => !x.it_mau).map(x => x.pt || 0));
  const dsTheo = (d, theo) => (theo === 'ma' ? d.theo_ma : d.theo_page) || [];
  const bangTheo = (d, theo) => html`<div class="bc-dau"><h2>Mẫu nào, Page nào kéo khách quay lại</h2><div class="tab" role="group" aria-label="Xem theo">${[['ma', 'Mã'], ['page', 'Page']].map(([k, t]) => html`<button type="button" data-theo="${k}" aria-pressed="${String(k === theo)}">${t}</button>`)}</div></div>
      ${dsTheo(d, theo).length ? html`<div data-theo-ds></div>` : html`<p class="mo">Chưa có khách nào đủ ngày theo dõi.</p>`}`;
  const dongTheo = (ds, theo, max, ten = {}) => html`<div class="bc-cuon"><table class="bc-bang"><thead><tr><th>${theo === 'ma' ? 'Mã mua lần đầu' : 'Page mua lần đầu'}</th><th class="phai-chu">Khách</th><th class="phai-chu">Mua lại</th><th class="rong"><span class="bc-an">Độ lớn</span></th><th class="phai-chu">Tỷ lệ</th></tr></thead>
        <tbody>${ds.map(x => html`<tr><td>${theo === 'ma' && x.ma ? MS.oMa(x.ma) : html`${x[theo] || 'Chưa rõ'}${ten[x[theo]] ? html`<small>${ten[x[theo]]}</small>` : ''}`}</td><td class="phai-chu so">${fmt.so(x.khach)}</td><td class="phai-chu so">${fmt.so(x.mua_lai)}</td>${oTyLe(x, max)}</tr>`)}</tbody></table></div>`;
  const ganTheo = (host, d, theo, ten) => { ve(host, bangTheo(d, theo)); const h = $('[data-theo-ds]', host), ds = dsTheo(d, theo), max = dinhPt(ds); if (h) App.chiaTrang(h, ds, x => dongTheo(x, theo, max, ten)); };
  const veLan2 = (d, st, chon, trang) => {
    const t = d.ty_le, co = d.theo_thang.some(x => x.khach_moi), ds = d.can_keo, tong = d.tong_keo ?? ds.length;
    const giai = html`${d.cua_so?.mo_ta ? html`<span class="mo">${d.cua_so.mo_ta}. Cần đủ ${d.cua_so.ngay} ngày theo dõi nên phần này tính theo tháng, không lọc theo ngày.</span>` : ''}${t.it_mau && t.khach_1 ? html`<span class="mo">${IT_MAU}.</span>` : ''}`;
    const thang = d.theo_thang.map(x => ({ ...x, it_mau: x.it_mau ?? x.khach_moi < 20 })), max = dinhPt(thang);
    return html`<section class="khoi kt-tl"><div><span>Tỷ lệ mua lần 2</span><b class="so" data-chay="lan2">${pt(t.pt)}</b></div><p>${t.khach_1 ? html`<b class="so">${fmt.so(t.khach_2)}</b> trong <b class="so">${fmt.so(t.khach_1)}</b> khách đã mua thêm.` : 'Chưa đủ khách để tính.'}${giai}</p></section>
      <details class="kt-ct" ${dienThoai() ? '' : 'open'}><summary>Theo tháng, theo mẫu, theo Page</summary><p class="kt-giai">${giai}</p><div class="kt-hai"><section class="khoi"><h2>Theo tháng mua lần đầu</h2>${co ? html`<div class="bc-cuon"><table class="bc-bang"><thead><tr><th>Tháng</th><th class="phai-chu">Khách mới</th><th class="phai-chu">Mua lại</th><th class="rong"><span class="bc-an">Độ lớn</span></th><th class="phai-chu">Tỷ lệ</th><th class="phai-chu" title="Trung bình số ngày từ lần mua đầu tới lần thứ hai">Sau mấy ngày</th></tr></thead>
          <tbody>${[...thang].reverse().map(x => html`<tr><td>${thangChu(x.thang)}${x.du_ngay === false ? html`<small>Còn đang tăng</small>` : ''}</td><td class="phai-chu so">${fmt.so(x.khach_moi)}</td><td class="phai-chu so">${fmt.so(x.mua_lai)}</td>${oTyLe(x, max)}<td class="phai-chu so">${x.ngay_tb == null ? '–' : fmt.so(Math.round(x.ngay_tb))}</td></tr>`)}</tbody></table></div>
          ${thang.some(x => x.du_ngay === false) ? html`<p class="mo nho-chu kt-chan">Tháng ghi "Còn đang tăng": khách mới mua chưa lâu, đừng so với tháng cũ.</p>` : ''}` : html`<p class="mo">Chưa có khách mua lần đầu trong khoảng này.</p>`}</section>
        <section class="khoi" data-khoi-theo></section></div></details>
      <div class="kt-dau"><h2>Khách cần kéo ${dem(tong)}</h2><p class="mo">Mới mua đúng 1 đơn, cách đây ${d.keo[0]} đến ${d.keo[1]} ngày</p></div>
      ${ds.length ? bangKhach(ds, chon, ['diem', 'ly_do', 'moi', 'mac', 'nv'], { ...trang, tong }) : html`<section class="khoi">${trong('Chưa có khách cần kéo', 'Khách vừa liên hệ trong 7 ngày sẽ không hiện ở đây.')}</section>`}`;
  };

  App.page('khai-thac', {
    thanhKhach: true, ten: 'Khai thác khách', icon: 'dich', nhom: 'Chăm khách', quyen: ['ms_khai_thac'],
    async render(el, q) {
      const st = {
        the: THE.some(t => t[0] === q.the) ? q.the : 'goi', nhom_mua: q.nhom_mua in MS.nhom_mua ? q.nhom_mua : '', hang: MS.hang_khach.includes(q.hang) ? q.hang : '',
        page: q.page || '', owner: App.co('xem_het') ? q.owner || '' : '', ma: q.ma || '', mau_sac: q.mau_sac || '', size: q.size || '',
        da_ma: q.da_ma || '', da_mau: MS.mau_sac.includes(q.da_mau) ? q.da_mau : '', da_size: MS.size.includes(q.da_size) ? q.da_size : '', ky_mon: KY_MON.some(k => k[0] === q.ky_mon) ? q.ky_mon : '',
        thang: ['3', '6', '12'].includes(q.thang) ? q.thang : '6', theo: 'ma',
      };
      let luot = 0, d = null, sp = [], pages = st.page ? [st.page] : [], tenPage = {};
      const DUONG = { goi: '/api/khai_thac/goi_hom_nay', hang: '/api/khai_thac/hang_moi', lan2: '/api/khai_thac/lan_2' };
      const tick = () => giu.chon, tongDs = () => (st.the === 'lan2' ? d?.tong_keo : d?.tong) || 0, ds = () => (st.the === 'lan2' ? d?.can_keo : d?.ds) || [];

      ve(el, html`<div class="dau"><h1>Khai thác khách</h1><div class="tab" role="group" aria-label="Danh sách">${THE.map(([k, t]) => html`<button type="button" data-the="${k}">${t}</button>`)}</div>
          <span class="kt-nut"><button type="button" class="nut" data-mo-tk aria-label="Khách này mua gì" title="Khách này mua gì">${icon('bieudo')}</button><button type="button" class="nut loc-nut" data-mo-loc></button></span></div>
        <div class="kt-loc"></div><div data-nhom-khach></div><div class="bc-than kt-than" data-than></div>
        <div class="kt-chon" hidden><b aria-live="polite"></b><span class="nhom-nut"><button type="button" class="nut phu" data-bo>Bỏ chọn</button><button type="button" class="nut phu" data-chon-het></button><button type="button" class="nut" data-chep-chon>${icon('chep')}Chép danh sách</button><button type="button" class="nut chinh" data-len>${icon('lich')}Lên việc gọi</button></span></div>`);
      const than = $('.kt-than', el), loc = $('.kt-loc', el), thanh = $('.kt-chon', el);

      const thamSo = () => st.the === 'goi' ? { owner: st.owner, nhom_mua: st.nhom_mua, hang: st.hang, page: st.page, size: st.da_size, mau_sac: st.da_mau, ma: st.da_ma, ky_mon: st.ky_mon }
        : st.the === 'hang' ? { ma: st.ma, mau_sac: st.mau_sac, size: st.size, owner: st.owner } : { thang: st.thang, owner: st.owner };
      /* Ba ô lọc có hình: hạng khách, Page kèm tên thật, nhân viên kèm ảnh đại diện */
      const tron = (hinh, lop = '') => html`<i class="ms-tron ${lop}">${hinh}</i>`, KENH = { Zalo: 'chat', 'Gọi điện': 'goi', Google: 'qua_cau' };
      const muc = {
        hang: () => [{ v: '', hinh: tron(icon('loc')), ten: 'Mọi hạng khách' }, ...MS.hang_khach.map(h => ({ v: h, ten: h, nhan: MS.nhanHang(h) }))],
        page: () => [{ v: '', hinh: tron(icon('trang_page')), ten: 'Mọi Page' }, ...nhanCu(pages, st.page).map(p => { const so = /^Page (\d+)$/.exec(p)?.[1]; return { v: p, ten: p, phu: tenPage[p] || '', hinh: tron(so || icon(KENH[p] || 'trang_page'), so ? 'p' + (so - 1) % 6 : '') }; })],
        owner: () => [{ v: '', hinh: tron(icon('khach')), ten: 'Tất cả nhân viên' }, { v: '0', hinh: tron(icon('chua_giao')), ten: 'Chưa giao' }, ...App.meta.users.filter(u => (u.active && u.sale) || String(u.id) === st.owner).map(u => ({ v: String(u.id), ten: App.tenRo?.(u) ?? u.name, hinh: ddNV(u.id) }))],
      };
      const oHinh = (k, nhan) => MS.oChonHinh(k, nhan, muc[k](), st[k]), chonNV = () => App.co('xem_het') ? oHinh('owner', 'Người phụ trách') : '';

      const nhanCu = (ds, v) => v && !ds.includes(v) ? [v, ...ds] : ds;
      /* Mã có khai màu, size thì chỉ hiện màu, size của mã đó */
      const chonHang = (ten, v) => {
        const m = sp.find(s => s.ma === v.ma.toUpperCase());
        return chon(ten, nhanCu(m?.[ten]?.length ? m[ten] : MS[ten], v[ten]), v[ten], { rong: ten === 'size' ? 'Mọi size' : 'Mọi màu' });
      };
      const dsMa = () => sp.map(s => html`<option value="${s.ma}">${s.ten || ''}</option>`);
      const theoMa = () => { const v = App.form($('form', loc)); for (const ten of ['mau_sac', 'size']) { const t = document.createElement('div'); ve(t, chonHang(ten, v)); $(`[name=${ten}]`, loc).replaceWith(t.firstElementChild); } };
      /* Hai nút cạnh tên màn, chỉ có ở điện thoại: xem khách mua gì, mở bộ lọc */
      let moLoc = false;
      const veNut = () => {
        const n = (st.the === 'goi' ? [st.hang, st.page, st.owner, st.da_ma, st.da_mau, st.da_size] : st.the === 'hang' ? [st.ma, st.mau_sac, st.size, st.owner] : [st.owner]).filter(Boolean).length, nut = $('[data-mo-loc]', el), tk = $('.kt-nut [data-mo-tk]', el), mo = moLoc || (st.the === 'hang' && !d?.ds.length); /* chưa tìm được khách thì để sẵn ô nhập */
        ve(nut, html`${icon('loc')}Lọc${n ? html`<em>${n}</em>` : ''}`); nut.classList.toggle('dang-loc', n > 0); nut.setAttribute('aria-expanded', String(mo)); nut.hidden = st.the === 'hang' && !d?.ds.length; loc.classList.toggle('mo', mo);
        tk.hidden = st.the !== 'goi' || !coTK(d?.thong_ke, st); tk.setAttribute('aria-expanded', String(!!dangMo()));
      };
      const veLoc = () => {
        ve(loc, st.the === 'goi' ? html`<div class="loc">${oHinh('hang', 'Hạng khách')}${pages.length ? oHinh('page', 'Page') : ''}${chonNV()}${Object.values(CHIEU).filter(([k]) => st[k]).map(([k, ten]) => html`<button type="button" class="kt-the-loc" data-bo-mon="${k}" title="Bỏ điều kiện này">${ten} <b>${st[k]}</b><span aria-hidden="true">×</span><span class="bc-an">Bỏ lọc</span></button>`)}</div>`
          : st.the === 'hang' ? html`<form class="loc kt-hang">${o('Mã', html`<input name="ma" list="kt-ds-ma" value="${st.ma}" placeholder="Ví dụ BD522" autocomplete="off" autocapitalize="characters" maxlength="20">`)}<datalist id="kt-ds-ma">${dsMa()}</datalist>
              ${o('Màu', chonHang('mau_sac', st))}${o('Size', chonHang('size', st))}
              ${App.co('xem_het') ? o('Người phụ trách', chonNV()) : ''}<button class="nut chinh">${icon('tim')}Tìm khách</button></form>`
          : html`<div class="loc">${chon('thang', [['3', '3 tháng gần đây'], ['6', '6 tháng gần đây'], ['12', '12 tháng gần đây']], st.thang, { nhan: 'Khoảng thời gian' })}${chonNV()}</div>`);
        veNut();
      };

      const veChon = () => {
        const n = tick().size, hien = ds().filter(c => tick().has(c.id)).length, het = $('[data-het]', than), tat = Math.min(LAY_TOI_DA, tongDs());
        thanh.hidden = !n; $('b', thanh).textContent = `Đã chọn ${fmt.so(n)} khách`;
        $('[data-chon-het]', thanh).hidden = n >= tat; $('[data-chon-het]', thanh).textContent = `Chọn cả ${fmt.so(tat)} khách`;
        if (het) { het.checked = hien > 0 && hien === ds().length; het.indeterminate = hien > 0 && hien < ds().length; }
      };
      const veThan = () => {
        const trang = { trang: giu.trang, moi: soDong() }, goi = st.the === 'goi';
        ve($('[data-nhom-khach]', el), goi ? veNhom(d, st) : '');
        ve(than, st.the === 'goi' ? veGoi(d, st, tick(), trang) : st.the === 'hang' ? veHang(d, st, tick(), trang) : veLan2(d, st, tick(), trang));
        if (st.the === 'lan2') ganTheo($('[data-khoi-theo]', than), d, st.theo, tenPage);
        veChon(); veNut();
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
          d = null; thanh.hidden = true; veNut();
          ve(than, html`<section class="khoi">${e.ma === 400 ? trong(e.message, 'Xem lại điều kiện ở trên rồi tìm lại.') : trong('Chưa tải được danh sách', e.message, html`<button type="button" class="nut" data-lai>Thử lại</button>`)}</section>`);
        }
      };
      /* Người dùng đổi điều kiện: ghi vào đường dẫn rồi tải lại tại chỗ, bảng cũ đứng yên tới khi có bảng mới */
      const doi = () => { const { size, mau_sac, ma, ...con } = thamSo(); MS.ghiQ('khai-thac', st.the === 'goi' ? { the: st.the, ...con, da_size: size, da_mau: mau_sac, da_ma: ma } : { the: st.the, ...thamSo() }); return tai(); };
      /* Cả danh sách theo đúng thứ tự đang xếp, để chọn hết hoặc chép hết */
      const layHet = async () => { const r = await api._layMoi(DUONG[st.the] + '?' + new URLSearchParams(MS.sach({ ...thamSo(), moi: LAY_TOI_DA }))); return (r.can_keo || r.ds).map((c, i) => ({ ...c, tt_ds: i })); };
      const lenLai = () => { giu.chon = new Map(); App.demViec(); tai(); };

      on(el, 'click', '[data-the]', b => { if (b.dataset.the === st.the) return; st.the = b.dataset.the; d = null; moLoc = false; veLoc(); doi(); });
      on(loc, 'change', 'select', s => { if (st.the === 'hang') return; st[s.name] = s.value; doi(); });
      MS.ganChonHinh(loc, k => muc[k](), (k, v) => { if (st.the === 'hang') return; st[k] = v; veNut(); doi(); });
      on(loc, 'change', '[name=ma]', theoMa);
      on(loc, 'submit', 'form', (f, e) => {
        e.preventDefault();
        const v = App.form(f);
        if (!v.ma && !v.mau_sac && !v.size) return App.toast('Chọn mã, màu hoặc size vừa về', 'loi');
        Object.assign(st, v, { ma: v.ma.toUpperCase() }); moLoc = false; doi();
      });
      /* Vẽ lại riêng phần thống kê, bảng khách bên dưới đứng yên */
      const veLaiTK = giuNut => { const cu = $('.kt-tk', than), t = document.createElement('div'); ve(t, veTK(d.thong_ke, st)); cu.replaceWith(t.firstElementChild); veNut(); $(giuNut, than)?.focus({ preventScroll: true }); };
      on(el, 'click', '[data-mo-tk]', () => { xem.mo = !dangMo(); if (!dienThoai()) nho.dat('kt-tk', xem.mo ? '1' : '0'); veLaiTK('[data-mo-tk]'); });
      on(el, 'click', '[data-mo-loc]', () => { moLoc = !moLoc; veNut(); });
      on(than, 'click', '[data-do]', b => { xem.do = b.dataset.do; nho.dat('kt-do', xem.do); veLaiTK(`[data-do="${xem.do}"]`); });
      on(than, 'click', '[data-het-ma]', () => { xem.het = !xem.het; veLaiTK('[data-het-ma]'); });
      on(than, 'change', '[name=ky_mon]', s => { st.ky_mon = s.value; doi(); });
      on(than, 'click', '[data-mon]', async b => { const { mon, gt } = b.dataset; st[mon] = st[mon] === gt ? '' : gt; veLoc(); await doi(); $(`[data-mon="${mon}"][data-gt="${gt}"]`, than)?.focus({ preventScroll: true }); });
      on(loc, 'click', '[data-bo-mon]', b => { st[b.dataset.boMon] = ''; veLoc(); doi(); });
      on(el, 'click', '[data-nhom]', b => { st.nhom_mua = b.dataset.nhom; doi(); });
      on(than, 'click', '[data-bo-loc]', () => { st.nhom_mua = st.hang = st.page = st.owner = st.da_size = st.da_mau = st.da_ma = ''; veLoc(); doi(); });
      on(than, 'click', '[data-lai]', () => tai());
      on(than, 'click', '.kt-bang .phan-trang [data-trang]', b => { giu.trang = +b.dataset.trang; tai(); });
      on(than, 'change', '.kt-bang .phan-trang [name=moi]', () => { giu.trang = 1; tai(); });
      on(than, 'click', '[data-theo]', b => { st.theo = b.dataset.theo; ganTheo($('[data-khoi-theo]', than), d, st.theo, tenPage); $(`[data-theo="${st.theo}"]`, than).focus(); });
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
        : 'Báo hàng mới ' + tenHang(st), lenLai));

      sp = App.meta.san_pham;
      /* Danh sách Page chỉ để gợi ý khi chọn, thiếu thì vẫn dùng được */
      await Promise.all([tai(), api.get('/api/khai_thac/loc').then(x => { pages = x.page; tenPage = x.ten_page; }).catch(() => { })]);
      veLoc(); if (st.the === 'hang') theoMa();
    },
  });
})();
