'use strict';
/* Chi phí AI và GitHub theo tháng (chi_phi.py): nhập số hóa đơn, CRM chia cho số việc đã xong và số lượt kiểm. Thiếu số nào thì ghi Chưa có số, không ước. Chỉ người giao việc thấy */
const CPH = '/tt/api/phong-lap-trinh/chi-phi', CPH_TRONG = 'Chưa có số';
/* Đọc ô tiền: chỉ nhận số đồng nguyên, có hoặc không có dấu chấm ngăn nghìn. Gõ khác thì báo, không đoán. Ô trống là chưa có hóa đơn, khác với 0 đồng */
const cphTien = (chu, ten) => {
  const s = chu.trim(); if (!s) return null;
  if (!/^(\d{1,11}|\d{1,3}(\.\d{3})+)$/.test(s)) throw new Error(`${ten} chưa đúng. Nhập số đồng nguyên, ví dụ 5000000 hoặc 5.000.000`);
  return Number(s.replaceAll('.', ''));
};
/* Lúc hộp vừa mở, các ô còn khóa nên trình duyệt để con trỏ ở nút Đóng. Nạp xong thì đưa vào ô Tiền AI; người dùng đang đứng ở ô khác thì để yên, máy cảm ứng thì không bật bàn phím */
const cphVaoO = o => { if (!camUng() && (!document.activeElement || document.activeElement.matches('body, dialog, [data-dong], .nut-hd'))) o.focus({ preventScroll: true }); };
const veChiPhi = async (el, q) => {
  const d = await api.get(CPH, { trang: q.trang || 1, moi: q.moi || 12 }), ten = t => `${+t.slice(5)}/${t.slice(0, 4)}`, tien = v => v == null ? html`<span class="mo">${CPH_TRONG}</span>` : fmt.tien(v), so = v => v == null ? html`<span class="mo">${CPH_TRONG}</span>` : fmt.so(v), ng = d.nguon;
  const gan = d.dau, di = o => App.diToi('phong-lap-trinh', Object.fromEntries(Object.entries({ the: 'chi-phi', trang: q.trang, moi: q.moi, ...o }).filter(([, v]) => v)));
  const vi = t => html`<small class="mo cph-vi">${t}</small>`, the = (t, v, phu) => html`<section class="khoi cph-the"><h2>${t}</h2><p class="so ${v == null ? 'mo' : ''}">${v == null ? CPH_TRONG : fmt.tien(v)}</p><small class="mo">${phu}</small></section>`;
  ve(el, html`${plThe('phong-lap-trinh', 'chi-phi')}<div class="dau"><div><h1>Chi phí AI và GitHub</h1><p>Tháng ${ten(gan.thang)}${gan.dang ? ', chưa hết tháng' : ''}</p></div><button type="button" class="nut chinh" data-cph-nhap="">${icon('them')}<span>Nhập hóa đơn</span></button></div>
    <div class="cph-tren">${the('Tổng chi phí', gan.tong, gan.tong == null ? `Chưa nhập ${[gan.ai == null && 'tiền AI', gan.github == null && 'tiền GitHub'].filter(Boolean).join(' và ')}` : html`AI ${fmt.tien(gan.ai)}, GitHub ${fmt.tien(gan.github)}`)}${the('Mỗi việc đã xong', gan.moi_viec, gan.vi_viec || `${fmt.so(gan.viec)} việc đã xong`)}${the('Mỗi lượt kiểm', gan.moi_luot, gan.vi_luot || `Tiền GitHub chia ${fmt.so(gan.luot)} lượt`)}</div>
    <section class="khoi"><div class="khoi-dau"><h2>Từng tháng</h2></div><div class="bang the cph-bang"><table><thead><tr><th>Tháng</th><th class="so">Tiền AI</th><th class="so">Tiền GitHub</th><th class="so">Việc đã xong</th><th class="so">Mỗi việc</th><th class="so">Lượt kiểm</th><th class="so">Mỗi lượt kiểm</th><th></th></tr></thead>
      <tbody>${d.ds.map(r => html`<tr><td data-nhan="Tháng"><b>${ten(r.thang)}</b>${r.dang ? html` <small class="mo">chưa hết</small>` : ''}${r.ghi_chu ? html`<small class="mo cph-ghi">${r.ghi_chu}</small>` : ''}</td><td class="so" data-nhan="Tiền AI">${tien(r.ai)}</td><td class="so" data-nhan="Tiền GitHub">${tien(r.github)}</td><td class="so" data-nhan="Việc đã xong">${so(r.viec)}${r.viec_tu ? html`<small class="mo">đếm từ ${fmt.ngay(r.viec_tu)}</small>` : ''}</td>
        <td class="so" data-nhan="Mỗi việc">${tien(r.moi_viec)}${r.moi_viec == null ? vi(r.vi_viec) : html`<small class="mo">AI ${fmt.tien(r.ai_viec)}, GitHub ${fmt.tien(r.gh_viec)}</small>`}</td><td class="so" data-nhan="Lượt kiểm">${so(r.luot)}${r.luot ? html`<small class="mo">${fmt.so(r.kiem.dat)} đạt, ${fmt.so(r.kiem.hong)} hỏng${r.luot_toi ? `, tới ${fmt.gio(r.luot_toi)}` : ''}</small>` : ''}</td><td class="so" data-nhan="Mỗi lượt kiểm">${tien(r.moi_luot)}${r.moi_luot == null ? vi(r.vi_luot) : ''}</td>
        <td><button type="button" class="nut nho" data-cph-nhap="${r.thang}">${r.phien ? 'Sửa' : 'Nhập'}</button></td></tr>`)}</tbody></table></div>${phanTrang(d)}</section>
    <section class="khoi cph-nguon"><div class="khoi-dau"><h2>Số lấy từ đâu</h2></div><ul>
      <li><b>Tiền</b>: số hóa đơn bạn nhập. CRM không tự lấy, không ước.</li>
      <li><b>Việc đã xong</b>: yêu cầu đã xong trong <a href="#so-yeu-cau">Sổ yêu cầu</a>, tính theo ngày xong, không đếm câu hỏi và điều tự học. ${ng.viec_tu ? `Sổ bắt đầu ghi từ ${fmt.ngay(ng.viec_tu)}, tháng chưa có Sổ trọn vẹn thì không chia.` : 'Chưa đọc được Sổ.'}</li>
      <li><b>Lượt kiểm</b>: lượt GitHub kiểm một nhánh việc và ra kết quả đạt hoặc hỏng. Không đếm lượt bị hủy, lượt ban đêm và lượt ở bản chính. ${!ng.kiem_co ? 'CRM chưa đọc được lần nào.' : ng.kiem_het ? 'Đã đếm từ lượt đầu tiên.' : `Đã đếm liền mạch từ ${fmt.gio(ng.kiem_tu)}, đang lấy tiếp phần cũ hơn.`} Tháng chưa đếm đủ từ đầu tới cuối thì chưa chia.</li></ul></section>`);
  const nhap = th => {
    /* dang: số đang lưu của tháng ở ô, nạp từ máy chủ. Chưa nạp xong hoặc nạp hỏng thì null và không cho lưu, để không đè mất số cũ */
    let dang = null, luot = 0;
    const tienO = k => html`<input class="so" name="${k}" inputmode="numeric" autocomplete="off" disabled placeholder="Để trống nếu chưa có hóa đơn">`;
    const nap = async f => {
      const n = ++luot, t = th || $('[name=thang]', f).value, cac = ['ai', 'github', 'ghi_chu'].map(k => $(`[name=${k}]`, f)), bao = $('[data-cph-nap]', f); dang = null; for (const i of cac) { i.disabled = true; i.value = ''; } bao.textContent = t ? 'Đang nạp số đang có...' : 'Chọn tháng trước';
      if (!t) return;
      try { const r = (await api.get(CPH, { thang: t })).thang; if (n !== luot) return; cac[0].value = r.ai == null ? '' : fmt.so(r.ai); cac[1].value = r.github == null ? '' : fmt.so(r.github); cac[2].value = r.ghi_chu; for (const i of cac) i.disabled = false; dang = r; bao.textContent = r.phien ? 'Tháng này đã có số, bạn đang sửa số cũ.' : 'Tháng này chưa nhập.'; cphVaoO(cac[0]); }
      catch (e) { if (n === luot) bao.textContent = `Chưa nạp được số đang có: ${e.message}`; }
    };
    App.modal({ tieuDe: th ? `Hóa đơn tháng ${ten(th)}` : 'Nhập hóa đơn', rong: 'nho', than: html`<div class="cph-o">${th ? '' : o('Tháng', html`<input type="month" name="thang" required min="${d.som}" max="${d.nay}" value="${(d.ds.find(r => !r.phien) || d.ds[0]).thang}">`)}
      <p class="mo" data-cph-nap aria-live="polite"></p>${o('Tiền AI, đồng', tienO('ai'))}${o('Tiền GitHub, đồng', tienO('github'))}${o('Ghi chú', html`<input name="ghi_chu" maxlength="300" autocomplete="off" disabled placeholder="Ví dụ: số hóa đơn, tỷ giá đã dùng">`)}<p class="mo">Hóa đơn bằng đô la thì nhập số tiền Việt thật đã trừ.</p></div>`,
      mo: f => { nap(f); $('[name=thang]', f)?.addEventListener('change', () => nap(f)); },
      luu: async (_b, f) => {
        if (!dang) throw new Error('Chưa nạp được số đang có của tháng này nên chưa lưu. Chọn lại tháng rồi thử lại');
        const b = { thang: dang.thang, ai: cphTien($('[name=ai]', f).value, 'Tiền AI'), github: cphTien($('[name=github]', f).value, 'Tiền GitHub'), ghi_chu: $('[name=ghi_chu]', f).value.trim(), phien: dang.phien };
        await api.post(CPH, b); App.toast(`Đã lưu tháng ${ten(b.thang)}`); await App.lamMoi(); } });
  };
  on(el, 'click', '[data-cph-nhap]', b => nhap(b.dataset.cphNhap)); on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '[name=moi]', s => di({ moi: s.value, trang: '' }));
};
