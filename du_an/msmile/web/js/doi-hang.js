'use strict';
/* Msmile: hộp đổi hàng, mở từ đơn đã giao. Đơn một món thì chỉ còn chọn size mới; tiền chênh, phí giao tự điền, sửa được.
   Dự án nối POS Cake mà chưa bật đẩy đơn đổi thì hộp này chỉ tính tiền và chép nội dung, không tạo đơn. */
(() => {
  const tenMon = d => [d.ma, d.mau_sac, d.size].filter(Boolean).join(' '), con = d => d.so_luong - d.tra;
  const soTien = i => Number(i.value.replace(/\D/g, '') || 0);

  App.viecDon = (d, xong) => d.status === 'Giao thành công' && App.co('don_tao') ? [{ ten: 'Đổi size, đổi hàng', gon: 'Đổi hàng', icon: 'lap', chan: true, lam: () => App.doiHang(d, xong) }] : [];

  /* Ô Chênh lệch giảm giá ở màn Đơn hàng: sale bán thấp hơn giá quy định bao nhiêu phần trăm doanh số. Theo đúng bộ lọc đang xem, tự lấy số sau danh sách.
     Mỗi lần mở màn giữ số riêng theo hàng ô (cho), để câu trả lời chậm của lần mở trước không đè lên.
     so: {khoa: bộ lọc, d: kết quả, null khi lỗi, undefined khi đang tính}; đổi bộ lọc thì hiện dấu chờ, không để số của bộ lọc cũ */
  const nhoO = new WeakMap();
  const pt = n => `${n.toLocaleString('vi-VN')}%`;
  const chuMuc = d => d.muc.map(([tu, giam], i) => { const den = d.muc[i + 1]?.[0] - 1; return [!den ? `Từ ${tu} bộ` : den > tu ? `${tu} đến ${den} bộ` : `${tu} bộ`, giam]; });
  const oChenh = (so = {}) => { // đừng đặt tên o: che mất ô nhập chung, hộp đổi hàng không mở được
    const d = so.d, co = d && d.tl != null, giai = so.d === undefined ? 'Đang tính' : !d ? 'Chưa tải được, bấm để thử lại' : !co ? 'Chưa có đơn nào đủ dữ liệu để so'
      : `${d.canh ? 'Cảnh báo: đã' : 'Chưa'} tới mức ${d.canh_bao}%. Giảm quá quy định ${fmt.tien(d.tien)} trên doanh số ${fmt.tien(d.doanh_so)}. Bấm để xem cách tính`;
    return html`<button type="button" class="o-chenh tm-${co && d.canh ? 'do canh' : 'la'} ${co ? '' : 'khong'}" data-chenh title="${giai}"><i>${icon(co && d.canh ? 'canh' : 'tien')}</i><b class="so">${co ? pt(d.tl) : so.d === undefined ? '…' : '–'}</b><span>Chênh lệch giảm giá</span><em style="--c:${co ? Math.min(100, d.tl / d.toi_da * 100).toFixed(1) : 0}%"></em></button>`;
  };
  /* Một phần số: của khoảng ngày đang xem, hoặc cộng dồn từ đầu kỳ */
  const phanChenh = (d, trong_) => html`${d.tl == null ? html`<p>Chưa có đơn nào đủ dữ liệu để so trong ${trong_}.</p>` : html`<p class="chenh-so ${d.canh ? 'do' : ''}"><b>${pt(d.tl)}</b> ${d.tl >= d.toi_da ? 'Đã vượt mức cho phép' : d.canh ? `Đã tới mức cảnh báo ${d.canh_bao}%` : `Dưới mức cảnh báo ${d.canh_bao}%`}, mức cho phép là dưới ${d.toi_da}%</p>`}
      <dl><dt>Tiền giảm quá quy định</dt><dd>${fmt.tien(d.tien)}</dd><dt>Doanh số chốt</dt><dd>${fmt.tien(d.doanh_so)}</dd><dt>Đơn giảm quá quy định</dt><dd>${fmt.so(d.don)} trên ${fmt.so(d.xet)} đơn đã so</dd>
        ${d.thap ? html`<dt>Đơn ghi giá món thấp hơn danh mục</dt><dd>${fmt.so(d.thap)}</dd>` : ''}${d.chua_ro ? html`<dt>Đơn chưa so được</dt><dd>${fmt.so(d.chua_ro)}</dd>` : ''}${d.khong_bo ? html`<dt>Đơn không có bộ nào</dt><dd>${fmt.so(d.khong_bo)}</dd>` : ''}</dl>`;
  const xemChenh = d => App.modal({
    tieuDe: 'Chênh lệch giảm giá', rong: 'nho', than: html`<div class="chenh-hop">
      <h3>Đang xem</h3>${phanChenh(d, 'bộ lọc đang xem')}
      ${d.luy_ke ? html`<section class="chenh-ky" data-luy-ke><h3>Lũy kế ${d.luy_ke.ten}</h3><p class="mo">Từ ${fmt.ngay(d.luy_ke.tu)} tới ${fmt.ngay(d.luy_ke.den)}. Kỳ hết ngày ${fmt.ngay(d.luy_ke.het)}</p>${phanChenh(d.luy_ke, 'kỳ này')}</section>` : ''}
      <h3>Quy định giảm giá</h3><dl>${chuMuc(d).map(([ten, giam]) => html`<dt>${ten}</dt><dd>${giam}%</dd>`)}</dl>
      <p class="mo">${App.co('xem_het') ? '' : 'Tính trên đơn của khách bạn đang phụ trách, kể cả đơn người khác bán, nên có thể khác ô Doanh thu bạn bán. '}Tính theo bộ lọc đang xem, không theo ô trạng thái đang bấm. Lũy kế giữ các bộ lọc khác, chỉ đổi khoảng ngày. Giá gốc là giá cao hơn giữa giá trong đơn và giá ở Sản phẩm. Chỉ đếm mã BD là bộ, không đếm quà tặng. Đơn hủy, đơn hoàn và đơn đổi hàng không so.${d.chua_ro || d.luy_ke?.chua_ro ? ' Đơn chưa so được là đơn thiếu tiền hàng hoặc còn món chưa khớp mã. Các đơn này có trong doanh số mà chưa có tiền chênh, nên tỷ lệ thật có thể cao hơn.' : ''}</p></div>`,
  });
  App.oDon = {
    ve: cho => oChenh(nhoO.get(cho)),
    tai: async (cho, q) => {
      const { status: _, trang: _t, ...loc } = q, khoa = JSON.stringify(loc), hien = () => { const b = $('[data-chenh]', cho), dung = b && b === document.activeElement; if (b) b.outerHTML = String(oChenh(nhoO.get(cho))); if (dung) $('[data-chenh]', cho).focus({ preventScroll: true }); };
      if (!nhoO.has(cho)) on(cho, 'click', '[data-chenh]', () => { const s = nhoO.get(cho); if (s.d) xemChenh(s.d); else if (s.d === null) App.oDon.tai(cho, s.q); });
      const cu = nhoO.get(cho), so = { khoa, q, d: cu?.khoa === khoa && cu.d ? cu.d : undefined };
      nhoO.set(cho, so); hien();
      let d = null; try { d = await api.get('/api/don/chenh_giam', loc); } catch { /* ô hiện dấu gạch, bấm để thử lại */ }
      if (nhoO.get(cho) !== so) return;
      so.d = d; hien();
    },
  };

  App.doiHang = async (don, xong) => {
    let x, len;
    try { [x, len] = await Promise.all([api.get('/api/don/doi', { goc_id: don.id }), api.get('/api/don/len', { chay: 1 }), App.taiMeta()]); } catch (e) { return App.toast(e.message, 'loi'); }
    if (x.goc.status !== 'Giao thành công' || !x.dong.length) {
      return App.modal({ tieuDe: `Chưa đổi được đơn #${don.id}`, rong: 'nho', than: html`<p>${x.goc.status !== 'Giao thành công' ? 'Chỉ đổi được đơn khách đã nhận hàng.'
        : don.hang ? 'Khách đã đổi hết món của đơn này, hoặc đơn cũ không ghi rõ từng món. Nếu đã đổi thì mở đơn đổi gần nhất.' : 'Đơn này không ghi rõ từng món nên chưa đổi được.'}</p>` });
    }
    const suaGia = App.co('cd_gia'), sp = App.meta.san_pham.filter(s => suaGia || s.gia_duyet), kho = new Map(sp.map(s => [s.ma, s]));
    const tra = new Map(x.dong.length === 1 && con(x.dong[0]) === 1 ? [[x.dong[0].id, 1]] : []);
    const noiDung = d => [`Đổi hàng cho đơn ${don.ma_ngoai || '#' + don.id}`, `Khách trả: ${x.dong.filter(m => tra.get(m.id)).map(m => `${tenMon(m)} x${tra.get(m.id)}`).join(', ')}`, `Gửi khách: ${moi.map(m => `${tenMon(m)} x${m.so_luong}`).join(', ')}`,
      `Người nhận: ${d.receiver}, ${d.phone}`, `Địa chỉ: ${d.address}`, `Thu thêm ${fmt.tien(d.thu_them)}, phí giao ${fmt.tien(d.ship)}, khách trả bằng ${d.pay}`, `Lý do: ${d.ly_do}`, d.ly_do_thu && `Thu thiếu vì: ${d.ly_do_thu}`, d.note && `Ghi chú: ${d.note}`].filter(Boolean).join('\n');
    const moi = [], maGui = [...crypto.getRandomValues(new Uint8Array(16))].map(b => b.toString(16).padStart(2, '0')).join('');
    /* Phí giao: theo bảng phí của hãng hay dùng, giống lúc lên đơn. Chưa khai bảng phí thì để người bán nhập */
    const hang = (len.hang || []).find(h => h.id === len.mac_hang), goi = hang?.goi[0], ton = new Map();
    App.modal({
      tieuDe: `Đổi hàng: đơn #${don.id} của ${x.khach.name}`, rong: 'rong', nut: x.chan ? 'Chép nội dung đơn đổi' : 'Tạo đơn đổi',
      than: html`<div class="dh"><div>
          <p class="dh-khach">${MS.oNguoi(ddKhach(x.khach), html`<b>${x.khach.name}</b> <span class="mo so">${soMang(x.khach.phone)}</span>`)}</p>
          <section><h3>Món khách trả</h3><div data-tra-ds></div></section>
          <section><h3>Món mới gửi khách</h3><div data-moi-ds></div>
            <div class="dh-them"><input data-ma list="dh-ma" placeholder="Gõ mã hàng, ví dụ ${sp[0]?.ma || 'BD522'}" aria-label="Mã hàng mới" autocomplete="off"><button type="button" class="nut" data-them-mon>${icon('them')}Thêm món</button></div>
            <datalist id="dh-ma">${sp.map(s => html`<option value="${s.ma}">${fmt.tien(s.gia)}</option>`)}</datalist></section>
          <section class="luoi">
            ${o('Lý do đổi', html`<input name="ly_do" maxlength="500" autocomplete="off">`, { bat: true, ca: true })}
            <div class="nhom-nut ca">${MS.ly_do_doi.map(l => html`<button type="button" class="nut be" data-ly-do>${l}</button>`)}</div>
            ${o('Người nhận', html`<input name="receiver" value="${x.goc.receiver || x.khach.name}" maxlength="100" autocomplete="off">`, { bat: true })}
            ${o('Số điện thoại', html`<input name="phone" value="${x.goc.phone || x.khach.phone}" inputmode="tel" maxlength="20" autocomplete="off">`, { bat: true })}
            ${o('Địa chỉ giao', html`<input name="address" value="${x.goc.address === '(đơn cũ)' ? x.khach.dia_chi : x.goc.address || x.khach.dia_chi}" maxlength="400" autocomplete="off">`, { bat: true, ca: true, goi: 'Hỏi lại khách trước khi gửi' })}
            ${o('Dự kiến giao', oNgay('eta', congNgay(homNay(), 3), { min: homNay(), max: congNgay(homNay(), 60) }), { bat: true })}
            ${o('Khách trả bằng', chon('pay', ['COD', 'Chuyển khoản'], 'COD'))}
            ${o('Ghi chú giao hàng', html`<input name="note" maxlength="500" autocomplete="off">`, { ca: true })}</section></div>
        <aside class="dh-tinh">
          ${x.chan ? html`<p class="nhac vang" data-chan>${icon('canh')}<span>Đơn đổi vẫn lên ở POS Cake. Tính tiền ở đây rồi chép nội dung, dán vào ghi chú của đơn mới ở POS Cake.</span></p>` : ''}
          <p data-chenh role="status"></p>
          ${o('Thu thêm', html`<input class="o-tien so" name="thu_them" inputmode="numeric" placeholder="0" autocomplete="off">`, { goi: x.goc.discount ? `Đơn cũ có giảm giá ${fmt.tien(x.goc.discount)}, chưa tính vào tiền chênh` : '' })}
          <div data-o-thieu hidden>${o('Lý do thu thiếu', html`<input name="ly_do_thu" maxlength="300" autocomplete="off">`, { bat: true, goi: x.chan ? 'Chép kèm vào nội dung đơn đổi' : App.co('don_giam') ? 'Ghi vào nhật ký cùng tên bạn' : 'Đơn sẽ đứng ở Chờ giao tới khi người có quyền giảm giá duyệt' })}</div>
          ${o('Phí giao', html`<input class="o-tien so" name="ship" inputmode="numeric" placeholder="Nhập số, miễn phí thì ghi 0" autocomplete="off">`, { bat: true, goi: goi ? `Theo bảng phí ${hang.ten}, ${goi.ten}` : '' })}
          <div class="dh-tong"><span>Khách trả</span><b class="so" data-tong></b></div>
          <p class="mo" data-thieu role="status"></p><p class="nhac do" data-loi hidden></p></aside></div>`,
      mo: dlg => {
        let thuTay = false, phiTay = false;
        const f = n => $(`[name=${n}]`, dlg), nut = $('footer .chinh', dlg), oMa = $('[data-ma]', dlg);
        const veTra = () => ve($('[data-tra-ds]', dlg), x.dong.map(d => html`<div class="dh-dong" data-id="${d.id}"><label class="kiem"><input type="checkbox" data-chon ${tra.has(d.id) ? 'checked' : ''}>${MS.oMa(d.ma, html`<b>${tenMon(d)}</b>`)}</label>
          <label class="dh-sl"><input type="number" data-so min="1" max="${con(d)}" value="${tra.get(d.id) || con(d)}" ${tra.has(d.id) && con(d) > 1 ? '' : 'disabled'} aria-label="Số bộ trả ${tenMon(d)}"><span class="mo">/ ${con(d)} bộ</span></label>
          <button type="button" class="nut be phu" data-cung>Đổi màu, size</button></div>`));
        const oChon = (m, k, ten) => { const ds = kho.get(m.ma)?.[k] || []; return ds.length ? chon(k, ds, m[k], { rong: `Chọn ${ten}`, nhan: `${ten} của ${m.ma}` }) : ''; };
        const veMoi = () => ve($('[data-moi-ds]', dlg), moi.length ? moi.map((m, i) => html`<div class="dh-dong" data-i="${i}">${MS.oMa(m.ma, html`<b>${m.ma}</b>`)}${oChon(m, 'mau_sac', 'màu')}${oChon(m, 'size', 'size')}
          <small class="dh-ton" data-ton-moi="${i}" hidden></small><button type="button" class="nut be" data-ghi-cho="${i}" hidden>Ghi khách chờ</button>
          <label class="dh-sl"><input type="number" data-so min="1" max="50" value="${m.so_luong}" aria-label="Số bộ ${m.ma}"><span class="mo">bộ</span></label><button type="button" class="nut-icon" data-bo aria-label="Bỏ ${m.ma}">${icon('dong')}</button></div>`) : html`<p class="mo">Chưa chọn món nào.</p>`);
        /* Tồn của món mới, chỉ để liệu lời với khách. Dự án không nối POS Cake, không xem được thì thôi */
        const veTon = () => moi.forEach((m, i) => {
          const e = $(`[data-ton-moi="${i}"]`, dlg), nutCho = $(`[data-ghi-cho="${i}"]`, dlg); if (!e || !App.meta.don_ngoai) return;
          if (!ton.has(m.ma)) { ton.set(m.ma, null); api.get('/api/pos/kho/ton', { ma: m.ma }).then(r => { ton.set(m.ma, r); if (dlg.open) veTon(); }).catch(() => { }); }
          const r = ton.get(m.ma), du = ['mau_sac', 'size'].every(k => m[k] || !(kho.get(m.ma)?.[k] || []).length), b = du && r?.co ? r.o.filter(v => v.ban != null && v.mau === m.mau_sac && v.size === m.size) : [], con1 = b.reduce((a, v) => a + v.ban, 0);
          e.hidden = !b.length; nutCho.hidden = !b.length || con1 >= m.so_luong || !App.choHang;
          e.classList.toggle('het', con1 < m.so_luong); e.textContent = con1 > 0 ? `Còn ${fmt.so(con1)}` : 'Hết hàng';
        });
        /* Đổi màu, size cùng mã thì giữ giá đã mua nên không chênh; khác mã thì so giá đang bán với giá đã mua */
        const tinhChenh = () => {
          const giu = {}; let chenh = 0, ro = true;
          for (const d of x.dong) { const n = tra.get(d.id) || 0; if (n) { (giu[d.ma] ||= []).push([d.gia, n]); chenh -= d.gia * n; } }
          for (const m of moi) {
            let con1 = m.so_luong;
            for (const g of giu[m.ma] || []) { const n = Math.min(con1, g[1]); chenh += g[0] * n; con1 -= n; g[1] -= n; }
            if (con1) { const gia = kho.get(m.ma)?.gia || 0; chenh += gia * con1; if (!gia) ro = false; }
          }
          const con_ = Object.values(giu).flat().filter(g => g[1]);
          /* Giá dòng của đơn đổi chỉ là phần thu thêm nên không so được, trừ khi đổi cùng mã */
          if (con_.some(g => !g[0]) || x.goc.loai === 'Đổi' && (con_.length || chenh)) ro = false;
          return ro ? chenh : null;
        };
        const capNhat = () => {
          const soTra = [...tra.values()].reduce((a, n) => a + n, 0);
          const chenh = soTra && moi.length ? tinhChenh() : null, soDuoc = chenh != null;
          if (!thuTay) f('thu_them').value = chenh > 0 ? fmt.so(chenh) : '';
          const thu = soTien(f('thu_them')), thuThieu = soDuoc && chenh > thu;
          $('[data-o-thieu]', dlg).hidden = !thuThieu; f('ly_do_thu').disabled = !thuThieu;
          if (!phiTay && goi) f('ship').value = fmt.so(goi.mien_tu && thu >= goi.mien_tu ? 0 : goi.phi);
          $('[data-tong]', dlg).textContent = fmt.tien(thu + soTien(f('ship')));
          ve($('[data-chenh]', dlg), html`Trả ${soTra} bộ, lấy ${moi.reduce((a, m) => a + m.so_luong, 0)} bộ. ${!soDuoc ? soTra && moi.length ? 'Chưa so được giá, hỏi lại rồi nhập tiền thu thêm.' : '' : chenh > 0 ? html`Món mới đắt hơn ${fmt.tien(chenh)}. ${thu === chenh ? '' : html`<button type="button" class="nut be" data-lay="${chenh}">Thu thêm ${fmt.tien(chenh)}</button>`}` : chenh < 0 ? `Món mới rẻ hơn ${fmt.tien(-chenh)}, không thu thêm.` : 'Không chênh tiền hàng.'}`);
          const thieu = [!tra.size && 'món khách trả', x.dong.some(d => tra.has(d.id) && !(tra.get(d.id) >= 1 && tra.get(d.id) <= con(d))) && 'số bộ trả cho đúng', !moi.length && 'món mới',
            ...moi.flatMap(m => [['mau_sac', 'màu'], ['size', 'size']].map(([k, t]) => (kho.get(m.ma)?.[k] || []).length && !m[k] && `${t} của ${m.ma}`)), moi.some(m => !(m.so_luong >= 1 && m.so_luong <= 50)) && 'số bộ mới cho đúng',
            !f('ly_do').value.trim() && 'lý do đổi', thuThieu && !f('ly_do_thu').value.trim() && 'lý do thu thiếu', !f('receiver').value.trim() && 'người nhận', !f('phone').value.trim() && 'số điện thoại', !f('address').value.trim() && 'địa chỉ', !f('eta').value && 'ngày giao', !f('ship').value && 'phí giao'].filter(Boolean);
          $('[data-thieu]', dlg).textContent = thieu.length ? 'Còn thiếu: ' + thieu.join(', ') : x.chan ? 'Đủ thông tin, có thể chép' : thuThieu && !App.co('don_giam') ? 'Đủ thông tin. Tạo xong đơn sẽ chờ duyệt tiền thu thiếu' : 'Đủ thông tin, có thể tạo đơn đổi';
          $('[data-loi]', dlg).hidden = true;
          nut.disabled = thieu.length > 0; veTon();
        };
        const them = m => { moi.push({ mau_sac: '', size: '', so_luong: 1, ...m }); veMoi(); capNhat(); };
        const themMa = () => {
          const ma = oMa.value.trim().toUpperCase(), s = kho.get(ma) || kho.get('BD' + ma);
          if (!s) return App.toast(ma ? `Mã ${ma} chưa có, đã ngừng bán hoặc chưa duyệt giá` : 'Gõ mã hàng trước', 'loi');
          oMa.value = ''; them({ ma: s.ma });
        };
        on(dlg, 'click', '[data-them-mon]', themMa);
        oMa.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); themMa(); } });
        const dongTra = n => x.dong.find(d => d.id === +n.closest('[data-id]').dataset.id);
        on(dlg, 'change', '[data-chon]', i => { const d = dongTra(i); if (i.checked) tra.set(d.id, con(d)); else tra.delete(d.id); veTra(); capNhat(); });
        on(dlg, 'input', '[data-so]', i => { const n = /^\d+$/.test(i.value) ? +i.value : 0, dm = i.closest('[data-i]'); if (dm) moi[dm.dataset.i].so_luong = n; else tra.set(dongTra(i).id, n); capNhat(); });
        on(dlg, 'change', '[data-i] select', s => { moi[s.closest('[data-i]').dataset.i][s.name] = s.value; capNhat(); });
        on(dlg, 'click', '[data-bo]', b => { moi.splice(b.closest('[data-i]').dataset.i, 1); veMoi(); capNhat(); });
        on(dlg, 'click', '[data-cung]', b => {
          const d = dongTra(b);
          if (!kho.has(d.ma)) return App.toast(`Mã ${d.ma} đã ngừng bán hoặc chưa duyệt giá`, 'loi');
          if (!tra.has(d.id)) tra.set(d.id, con(d));
          veTra(); them({ ma: d.ma, mau_sac: (kho.get(d.ma).mau_sac || []).includes(d.mau_sac) ? d.mau_sac : '', so_luong: tra.get(d.id) || 1 });
        });
        on(dlg, 'click', '[data-ly-do]', b => { f('ly_do').value = b.textContent; capNhat(); });
        on(dlg, 'click', '[data-lay]', () => { thuTay = false; capNhat(); });
        on(dlg, 'click', '[data-ghi-cho]', b => { const m = moi[+b.dataset.ghiCho]; App.choHang(x.khach, { ma: m.ma, mau_sac: m.mau_sac, size: m.size, so_luong: m.so_luong }, () => { }); });
        f('thu_them').addEventListener('input', () => { thuTay = true; }); f('ship').addEventListener('input', () => { phiTay = true; });
        $('form', dlg).addEventListener('input', capNhat);
        veTra(); veMoi(); capNhat();
        /* Đơn một món: mở sẵn đúng mã, đúng màu, người bán chỉ còn chọn size */
        if (tra.size) { const d = x.dong[0]; if (kho.has(d.ma)) $(`[data-id="${d.id}"] [data-cung]`, dlg).click(); }
      },
      luu: async (d, dlg) => {
        try {
          if (x.chan) return void await App.chep(noiDung(d), 'Đã chép nội dung đơn đổi');
          const r = await api.post('/api/don/doi', { ...Object.fromEntries(['ly_do', 'receiver', 'phone', 'address', 'eta', 'pay', 'note', 'thu_them', 'ly_do_thu', 'ship'].map(k => [k, d[k]])),
            goc_id: don.id, tra: [...tra].map(([dong_id, so_luong]) => ({ dong_id, so_luong })), dong: moi, ma_gui: maGui });
          App.toast(r.cho_duyet ? `Đã tạo đơn đổi #${r.id}, chờ duyệt tiền thu thiếu` : `Đã tạo đơn đổi #${r.id}`); (xong || App.lamMoi)();
        } catch (e) { const l = $('[data-loi]', dlg); l.textContent = e.message; l.hidden = false; throw e; }
      },
    });
  };
})();
