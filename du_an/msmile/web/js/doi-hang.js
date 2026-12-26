'use strict';
/* Msmile: hộp đổi hàng, mở từ menu của đơn đã giao. Chọn món khách trả, món mới, tiền thu thêm và phí giao */
(() => {
  const tenMon = d => [d.ma, d.mau_sac, d.size].filter(Boolean).join(' '), con = d => d.so_luong - d.tra;
  const soTien = i => Number(i.value.replace(/\D/g, '') || 0);

  App.viecDon = (d, xong) => d.status === 'Giao thành công' && App.lenDon() ? [{ ten: 'Đổi hàng', icon: 'lap', lam: () => App.doiHang(d, xong) }] : [];

  App.doiHang = async (don, xong) => {
    let x;
    try { [x] = await Promise.all([api.get('/api/don/doi', { goc_id: don.id }), App.taiMeta()]); } catch (e) { return App.toast(e.message, 'loi'); }
    if (x.goc.status !== 'Giao thành công' || !x.dong.length) {
      return App.modal({ tieuDe: `Chưa đổi được đơn #${don.id}`, rong: 'nho', than: html`<p>${x.goc.status !== 'Giao thành công' ? 'Chỉ đổi được đơn khách đã nhận hàng.'
        : don.hang ? 'Khách đã đổi hết món của đơn này, hoặc đơn cũ không ghi rõ từng món. Nếu đã đổi thì mở đơn đổi gần nhất.' : 'Đơn này không ghi rõ từng món nên chưa đổi được.'}</p>` });
    }
    const suaGia = App.co('cd_gia'), sp = App.meta.san_pham.filter(s => suaGia || s.gia_duyet), kho = new Map(sp.map(s => [s.ma, s]));
    const tra = new Map(x.dong.length === 1 && con(x.dong[0]) === 1 ? [[x.dong[0].id, 1]] : []);
    const moi = [], maGui = [...crypto.getRandomValues(new Uint8Array(16))].map(b => b.toString(16).padStart(2, '0')).join('');
    App.modal({
      tieuDe: `Đổi hàng: đơn #${don.id} của ${x.khach.name}`, rong: 'rong', nut: 'Tạo đơn đổi',
      than: html`<div class="dh"><div>
          <p class="dh-khach">${MS.oNguoi(ddKhach(x.khach), html`<b>${x.khach.name}</b> <span class="mo so">${fmt.sdt(x.khach.phone)}</span>`)}</p>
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
          <p data-chenh role="status"></p>
          ${o('Thu thêm', html`<input class="o-tien so" name="thu_them" inputmode="numeric" placeholder="0" autocomplete="off">`)}
          ${o('Phí giao', html`<input class="o-tien so" name="ship" inputmode="numeric" placeholder="Nhập số, miễn phí thì ghi 0" autocomplete="off">`, { bat: true })}
          <div class="dh-tong"><span>Khách trả</span><b class="so" data-tong></b></div>
          <p class="mo" data-thieu role="status"></p><p class="nhac do" data-loi hidden></p></aside></div>`,
      mo: dlg => {
        const f = n => $(`[name=${n}]`, dlg), nut = $('footer .chinh', dlg), oMa = $('[data-ma]', dlg);
        const veTra = () => ve($('[data-tra-ds]', dlg), x.dong.map(d => html`<div class="dh-dong" data-id="${d.id}"><label class="kiem"><input type="checkbox" data-chon ${tra.has(d.id) ? 'checked' : ''}>${MS.oMa(d.ma, html`<b>${tenMon(d)}</b>`)}</label>
          <label class="dh-sl"><input type="number" data-so min="1" max="${con(d)}" value="${tra.get(d.id) || con(d)}" ${tra.has(d.id) && con(d) > 1 ? '' : 'disabled'} aria-label="Số bộ trả ${tenMon(d)}"><span class="mo">/ ${con(d)} bộ</span></label>
          <button type="button" class="nut be phu" data-cung>Đổi màu, size</button></div>`));
        const oChon = (m, k, ten) => { const ds = kho.get(m.ma)?.[k] || []; return ds.length ? chon(k, ds, m[k], { rong: `Chọn ${ten}`, nhan: `${ten} của ${m.ma}` }) : ''; };
        const veMoi = () => ve($('[data-moi-ds]', dlg), moi.length ? moi.map((m, i) => html`<div class="dh-dong" data-i="${i}">${MS.oMa(m.ma, html`<b>${m.ma}</b>`)}${oChon(m, 'mau_sac', 'màu')}${oChon(m, 'size', 'size')}
          <label class="dh-sl"><input type="number" data-so min="1" max="50" value="${m.so_luong}" aria-label="Số bộ ${m.ma}"><span class="mo">bộ</span></label><button type="button" class="nut-icon" data-bo aria-label="Bỏ ${m.ma}">${icon('dong')}</button></div>`) : html`<p class="mo">Chưa chọn món nào.</p>`);
        const capNhat = () => {
          const soTra = [...tra.values()].reduce((a, n) => a + n, 0), tienTra = x.dong.reduce((a, d) => a + (tra.get(d.id) || 0) * d.gia, 0);
          const tienMoi = moi.reduce((a, m) => a + (kho.get(m.ma)?.gia || 0) * m.so_luong, 0), chenh = tienMoi - tienTra, thu = soTien(f('thu_them'));
          $('[data-tong]', dlg).textContent = fmt.tien(thu + soTien(f('ship')));
          /* Giá dòng của đơn đổi chỉ là phần thu thêm nên không so được */
          const soDuoc = x.goc.loai !== 'Đổi' && soTra && moi.length && x.dong.every(d => !tra.get(d.id) || d.gia) && moi.every(m => kho.get(m.ma)?.gia);
          ve($('[data-chenh]', dlg), html`Trả ${soTra} bộ, lấy ${moi.reduce((a, m) => a + m.so_luong, 0)} bộ. ${!soDuoc ? '' : chenh > 0 ? html`Món mới đắt hơn ${fmt.tien(chenh)}. ${thu === chenh ? '' : html`<button type="button" class="nut be" data-lay="${chenh}">Thu thêm ${fmt.tien(chenh)}</button>`}` : chenh < 0 ? `Món mới rẻ hơn ${fmt.tien(-chenh)}.` : 'Giá bằng nhau.'}`);
          const thieu = [!tra.size && 'món khách trả', x.dong.some(d => tra.has(d.id) && !(tra.get(d.id) >= 1 && tra.get(d.id) <= con(d))) && 'số bộ trả cho đúng', !moi.length && 'món mới',
            ...moi.flatMap(m => [['mau_sac', 'màu'], ['size', 'size']].map(([k, t]) => (kho.get(m.ma)?.[k] || []).length && !m[k] && `${t} của ${m.ma}`)), moi.some(m => !(m.so_luong >= 1 && m.so_luong <= 50)) && 'số bộ mới cho đúng',
            !f('ly_do').value.trim() && 'lý do đổi', !f('receiver').value.trim() && 'người nhận', !f('phone').value.trim() && 'số điện thoại', !f('address').value.trim() && 'địa chỉ', !f('eta').value && 'ngày giao', !f('ship').value && 'phí giao'].filter(Boolean);
          $('[data-thieu]', dlg).textContent = thieu.length ? 'Còn thiếu: ' + thieu.join(', ') : 'Đủ thông tin, có thể tạo đơn đổi';
          $('[data-loi]', dlg).hidden = true;
          nut.disabled = thieu.length > 0;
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
        on(dlg, 'click', '[data-lay]', b => { f('thu_them').value = fmt.so(b.dataset.lay); capNhat(); });
        $('form', dlg).addEventListener('input', capNhat);
        veTra(); veMoi(); capNhat();
      },
      luu: async (d, dlg) => {
        try {
          const r = await api.post('/api/don/doi', { ...Object.fromEntries(['ly_do', 'receiver', 'phone', 'address', 'eta', 'pay', 'note', 'thu_them', 'ship'].map(k => [k, d[k]])),
            goc_id: don.id, tra: [...tra].map(([dong_id, so_luong]) => ({ dong_id, so_luong })), dong: moi, ma_gui: maGui });
          App.toast(`Đã tạo đơn đổi #${r.id}`); (xong || App.lamMoi)();
        } catch (e) { const l = $('[data-loi]', dlg); l.textContent = e.message; l.hidden = false; throw e; }
      },
    });
  };
})();
