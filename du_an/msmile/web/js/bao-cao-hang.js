'use strict';
/* Bán theo mã, size, màu, Page, sale: tiền, tỷ lệ hoàn, khách quay lại. Gồm cả đơn cũ nên số lớn hơn màn Báo cáo */
(() => {
  const CHIEU = [['ma', 'Mã'], ['size', 'Size'], ['mau_sac', 'Màu'], ['page', 'Page'], ['sale', 'Sale']];
  const { vach, kyChu, tienGon } = App.bieuDo;
  const pt = v => v == null ? '–' : fmt.so(Math.round(v * 10) / 10) + '%';
  const khongDau = s => String(s || '').normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/gi, 'd').toLowerCase();
  const COT = [
    ['don', 'Đơn', 'Đơn có món này được đếm một lần ở mỗi dòng, không tính đơn đổi'], ['bo', 'Bộ', 'Số bộ đã bán'], ['tien', 'Tiền bán', 'Tiền chia theo từng món trong đơn'], null,
    ['pt_hoan', 'Tỷ lệ hoàn', 'Đơn hoàn chia cho đơn đã giao xong hoặc hoàn, chỉ tính đơn có ghi hoàn đủ. Dấu – là chưa đủ dữ liệu'], ['doi', 'Đổi', 'Số đơn đổi'],
    ['khach', 'Khách', 'Số khách đã mua'], ['pt_quay_lai', 'Khách quay lại', 'Khách mua trong khoảng này rồi sau đó có mua thêm đơn khác, mẫu nào cũng tính'],
  ];
  /* Mốc cảnh báo hoàn dùng chung cả phần mềm: 5% vàng, 10% đậm hơn, 15% đỏ. Ít mẫu thì không tô màu */
  const itHoan = x => x.it_mau || (x.don_tinh_hoan ?? 20) < 20;
  const mauHoan = x => itHoan(x) || !x.hoan || x.pt_hoan == null ? '' : x.pt_hoan >= 15 ? 'xau' : x.pt_hoan >= 10 ? 'cao' : x.pt_hoan >= 5 ? 'chu-y' : '';

  App.page('bao-cao-hang', {
    ten: 'Mã, size, màu', icon: 'ao', nhom: 'Số liệu', quyen: ['ms_bc_hang'],
    async render(el, q) {
      const st = { chieu: CHIEU.some(c => c[0] === q.chieu) ? q.chieu : 'ma', gom_cu: q.gom_cu === '0' ? 0 : 1, xep: 'tien', giam: true, tim: '', trang: 1 };
      [st.ky, st.tu, st.den] = ky.doc(q);
      let luot = 0, d = null;
      const tenChieu = () => CHIEU.find(c => c[0] === st.chieu)[1];

      ve(el, html`<div class="dau"><h1>Mã, size, màu</h1>
          <div class="tab" role="group" aria-label="Xem theo">${CHIEU.map(([k, t]) => html`<button type="button" data-chieu="${k}">${t}</button>`)}</div></div>
        ${thanhKy(st.ky, st.tu, st.den)}
        <div class="loc"><input type="search" name="tim" class="bch-tim" autocomplete="off"><label class="kiem"><input type="checkbox" name="gom_cu" ${st.gom_cu ? 'checked' : ''}>Gồm đơn cũ</label></div>
        <div class="bc-than" data-than></div>`);
      const than = $('.bc-than', el), oTim = $('[name=tim]', el);

      const dongBo = () => {
        datKy(el, st.ky, st.tu, st.den);
        $$('[data-chieu]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.chieu === st.chieu)));
        oTim.value = st.tim; oTim.placeholder = 'Tìm ' + tenChieu().toLowerCase(); oTim.setAttribute('aria-label', oTim.placeholder);
      };

      /* Mã kèm ảnh, sale kèm hình đại diện; các chiều khác chỉ có chữ */
      const ten1 = x => {
        const chu = html`<b>${x.khoa || 'Chưa rõ'}</b>${x.it_mau ? html`<small title="Ít số liệu, tỷ lệ hoàn và khách quay lại chưa đáng tin">Ít số liệu</small>` : ''}`, co = x.khoa && x.khoa !== 'Chưa rõ';
        return !co ? chu : st.chieu === 'ma' ? MS.oMa(x.khoa, chu) : st.chieu === 'sale' ? MS.oNguoi(chuDau(x.khoa, 'be', App.meta.users.find(u => u.name === x.khoa)), chu) : chu;
      };
      const bang = () => {
        const tim = khongDau(st.tim), max = Math.max(0, ...d.ds.map(x => x.tien)), ds = d.ds.filter(x => !tim || khongDau(x.khoa).includes(tim))
          .sort((a, b) => { const u = a[st.xep], v = b[st.xep]; return u === v ? b.tien - a.tien : u == null ? 1 : v == null ? -1 : st.giam ? v - u : u - v; });
        if (!ds.length) return html`<section class="khoi">${trong(`Không có ${tenChieu().toLowerCase()} nào khớp "${st.tim}"`)}</section>`;
        const moi = soDong(); st.trang = Math.min(st.trang, Math.ceil(ds.length / moi));
        return html`<div class="bang">${phanTrang({ tong: ds.length, trang: st.trang, moi })}<table class="bch-bang"><thead><tr><th class="bch-dinh">${tenChieu()}</th>${COT.map(c => c ? html`<th class="phai-chu" aria-sort="${st.xep === c[0] ? st.giam ? 'descending' : 'ascending' : 'none'}"><button type="button" data-xep="${c[0]}" title="${c[2]}. Bấm để xếp">${c[1]}<i aria-hidden="true">${st.xep === c[0] ? st.giam ? '▼' : '▲' : ''}</i></button></th>` : html`<th class="bch-vach"><span class="bc-an">Độ lớn tiền bán</span></th>`)}</tr></thead>
          <tbody>${ds.slice((st.trang - 1) * moi, st.trang * moi).map(x => { const m = mauHoan(x); return html`<tr><td class="bch-dinh">${ten1(x)}</td>
            <td class="phai-chu so">${fmt.so(x.don)}</td><td class="phai-chu so">${fmt.so(x.bo)}</td><td class="phai-chu so">${fmt.tien(x.tien)}</td><td class="bch-vach">${vach(x.tien, max)}</td>
            <td class="phai-chu so ${itHoan(x) ? 'mo' : ''}">${m ? html`<span class="tt bch-hoan ${m}">${pt(x.pt_hoan)}</span>` : pt(x.pt_hoan)}<small>${fmt.so(x.hoan)} đơn hoàn</small></td><td class="phai-chu so">${fmt.so(x.doi)}</td>
            <td class="phai-chu so">${fmt.so(x.khach)}</td><td class="phai-chu so ${x.it_mau ? 'mo' : ''}">${pt(x.pt_quay_lai)}<small>${fmt.so(x.khach_quay_lai)} khách</small></td></tr>`; })}</tbody></table></div>`;
      };
      const veBang = () => ve($('[data-bang]', than), bang());

      const veThan = () => {
        if (!d.ds.length) {
          const cuoi = d.co?.den && d.co.den <= homNay() ? d.co.den : '';
          return ve(than, html`<section class="khoi">${trong(st.ky === 'nay' ? 'Hôm nay chưa có đơn nào' : 'Khoảng này chưa có đơn nào', cuoi ? `Đơn gần nhất tạo ngày ${fmt.ngay(cuoi)}.` : st.gom_cu ? 'Chưa nạp đơn cũ và chưa có đơn mới.' : 'Đánh dấu "Gồm đơn cũ" hoặc chọn khoảng thời gian khác.', d.co?.den ? MS.nutXem(cuoi) : '')}</section>`);
        }
        const t = d.tong, c = d.co || {}, theoMon = ['ma', 'size', 'mau_sac'].includes(st.chieu);
        /* Máy chủ nói rõ số hoàn của khoảng này đủ hay thiếu; đủ thì không cần nhắc */
        const nhacHoan = ['du', 'chua_co'].includes(c.hoan) ? '' : c.ghi_chu || (st.gom_cu ? 'Đơn cũ chưa ghi đủ hàng hoàn, tỷ lệ hoàn có thể thấp hơn thực tế.' : '');
        ve(than, html`<dl class="bch-tong"><div><dt>Tiền bán</dt><dd class="so" title="${fmt.tien(t.tien)}">${tienGon(t.tien, t.tien)}</dd></div><div><dt>Số đơn</dt><dd class="so">${fmt.so(t.don)}</dd></div><div><dt>Số bộ</dt><dd class="so">${fmt.so(t.bo)}</dd></div><div><dt>Bộ mỗi đơn</dt><dd class="so">${t.don ? (t.bo / t.don).toLocaleString('vi-VN', { maximumFractionDigits: 1 }) : '–'}</dd></div></dl>
          ${c.co_mau ? html`<p class="nhac vang bch-ghi">${icon('canh')}<span>Đang lẫn dữ liệu mẫu nên chưa phải số thật.</span></p>` : ''}
          ${nhacHoan ? html`<p class="nhac vang bch-ghi">${icon('canh')}<span>${nhacHoan}${App.co('xem_het') && c.hoan !== 'chua_co' ? html` Tỷ lệ theo vận đơn xem ở <a href="#hoan-hang?the=ty-le">Hoàn hàng</a>.` : ''}</span></p>` : ''}
          ${theoMon && c.khong_dong ? html`<p class="mo nho-chu bch-ghi">${fmt.so(c.khong_dong)} đơn không rõ món, xếp vào dòng Chưa rõ.</p>` : ''}
          <div data-bang></div>`);
        veBang();
      };

      const tai = async () => {
        const l = ++luot;
        dongBo();
        try {
          const moi = await App.nap(than, () => api.get('/api/bao_cao_hang', { tu: st.tu, den: st.den, chieu: st.chieu, gom_cu: st.gom_cu }));
          if (l === luot) { d = moi; veThan(); }
        } catch (e) {
          if (l === luot) { d = null; ve(than, html`<section class="khoi">${trong('Chưa tải được số liệu', e.message, html`<button type="button" class="nut" data-lai>Thử lại</button>`)}</section>`); }
        }
      };
      const doi = () => { st.trang = 1; MS.ghiQ('bao-cao-hang', { chieu: st.chieu, ...ky.q(st.ky, st.tu, st.den), gom_cu: st.gom_cu ? '' : '0' }); return tai(); };
      const doiKhoang = r => { Object.assign(st, r); doi(); };

      on(el, 'click', '[data-chieu]', b => { if (b.dataset.chieu === st.chieu) return; st.chieu = b.dataset.chieu; st.tim = ''; doi(); });
      ganKy(el, doiKhoang); MS.ganXem(el, doiKhoang);
      on(el, 'change', '[name=gom_cu]', i => { st.gom_cu = i.checked ? 1 : 0; doi(); });
      oTim.addEventListener('input', tre(() => { st.tim = oTim.value.trim(); st.trang = 1; if (d?.ds.length) veBang(); }, 150));
      on(than, 'click', '[data-xep]', b => { const k = b.dataset.xep; if (st.xep === k) st.giam = !st.giam; else { st.xep = k; st.giam = true; } st.trang = 1; veBang(); $(`[data-xep="${k}"]`, than).focus(); });
      on(than, 'click', '[data-trang]', b => { st.trang = +b.dataset.trang; veBang(); });
      on(than, 'change', '[name=moi]', () => { st.trang = 1; veBang(); });
      on(than, 'click', '[data-lai]', () => tai());
      await tai();
    },
  });
})();
