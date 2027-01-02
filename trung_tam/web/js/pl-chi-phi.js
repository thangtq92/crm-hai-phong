'use strict';
/* Chi phí AI và GitHub theo tháng (chi_phi.py): nhập số hóa đơn, CRM chia cho số việc đã xong và số lượt kiểm. Thiếu số nào thì ghi Chưa có số, không ước. Chỉ người giao việc thấy */
const CPH = '/tt/api/phong-lap-trinh/chi-phi', CPH_TRONG = 'Chưa có số';
const veChiPhi = async (el, q) => {
  const d = await api.get(CPH, { trang: q.trang || 1, moi: q.moi || 12 }), ten = t => `${+t.slice(5)}/${t.slice(0, 4)}`, tien = v => v == null ? html`<span class="mo">${CPH_TRONG}</span>` : fmt.tien(v), so = v => v == null ? html`<span class="mo">${CPH_TRONG}</span>` : fmt.so(v), ng = d.nguon;
  const gan = d.ds.find(r => r.tong != null) || d.ds.find(r => r.ai != null || r.github != null) || d.ds[0], di = o => App.diToi('phong-lap-trinh', Object.fromEntries(Object.entries({ the: 'chi-phi', trang: q.trang, moi: q.moi, ...o }).filter(([, v]) => v)));
  /* Vì sao một ô chưa có số, để biết phải làm gì */
  const vi = (r, k) => k === 'viec' ? r.tong == null ? [r.ai == null && 'tiền AI', r.github == null && 'tiền GitHub'].filter(Boolean).join(', ').replace(/^/, 'Chưa nhập ') : r.viec == null ? 'Chưa đọc được Sổ yêu cầu' : !r.viec ? 'Tháng này chưa có việc nào xong' : ''
    : r.github == null ? 'Chưa nhập tiền GitHub' : r.luot == null ? ng.kiem_co ? `Mới đếm được lượt kiểm từ ${fmt.gio(ng.kiem_tu)}` : 'Chưa đọc được lượt kiểm từ GitHub' : !r.luot ? 'Tháng này không có lượt kiểm nào' : '';
  const the = (t, v, phu) => html`<section class="khoi cph-the"><h2>${t}</h2><p class="so ${v == null ? 'mo' : ''}">${v == null ? CPH_TRONG : fmt.tien(v)}</p><small class="mo">${phu}</small></section>`;
  ve(el, html`${plThe('phong-lap-trinh', 'chi-phi')}<div class="dau"><div><h1>Chi phí AI và GitHub</h1><p>Tháng ${ten(gan.thang)}${gan.dang ? ', chưa hết tháng' : ''}</p></div><button type="button" class="nut chinh" data-cph-nhap="">${icon('them')}<span>Nhập hóa đơn</span></button></div>
    <div class="cph-tren">${the('Tổng chi phí', gan.tong, gan.tong == null ? vi(gan, 'viec') : html`AI ${fmt.tien(gan.ai)}, GitHub ${fmt.tien(gan.github)}`)}${the('Mỗi việc đã xong', gan.moi_viec, vi(gan, 'viec') || `${fmt.so(gan.viec)} việc đã xong`)}${the('Mỗi lượt kiểm', gan.moi_luot, vi(gan, 'luot') || `Tiền GitHub chia ${fmt.so(gan.luot)} lượt`)}</div>
    <section class="khoi"><div class="khoi-dau"><h2>Từng tháng</h2></div><div class="bang the cph-bang"><table><thead><tr><th>Tháng</th><th class="so">Tiền AI</th><th class="so">Tiền GitHub</th><th class="so">Việc đã xong</th><th class="so">Mỗi việc</th><th class="so">Lượt kiểm</th><th class="so">Mỗi lượt kiểm</th><th></th></tr></thead>
      <tbody>${d.ds.map(r => html`<tr><td data-nhan="Tháng"><b>${ten(r.thang)}</b>${r.dang ? html` <small class="mo">chưa hết</small>` : ''}${r.ghi_chu ? html`<small class="mo cph-ghi">${r.ghi_chu}</small>` : ''}</td><td class="so" data-nhan="Tiền AI">${tien(r.ai)}</td><td class="so" data-nhan="Tiền GitHub">${tien(r.github)}</td><td class="so" data-nhan="Việc đã xong">${so(r.viec)}</td>
        <td class="so" data-nhan="Mỗi việc" title="${vi(r, 'viec')}">${tien(r.moi_viec)}${r.moi_viec == null ? '' : html`<small class="mo">AI ${fmt.tien(r.ai_viec)}, GitHub ${fmt.tien(r.gh_viec)}</small>`}</td><td class="so" data-nhan="Lượt kiểm">${so(r.luot)}${r.luot ? html`<small class="mo">${fmt.so(r.kiem.dat)} đạt, ${fmt.so(r.kiem.hong)} hỏng</small>` : ''}</td><td class="so" data-nhan="Mỗi lượt kiểm" title="${vi(r, 'luot')}">${tien(r.moi_luot)}</td>
        <td><button type="button" class="nut nho" data-cph-nhap="${r.thang}">${r.phien ? 'Sửa' : 'Nhập'}</button></td></tr>`)}</tbody></table></div>${phanTrang(d)}</section>
    <section class="khoi cph-nguon"><div class="khoi-dau"><h2>Số lấy từ đâu</h2></div><ul>
      <li><b>Tiền</b>: số hóa đơn bạn nhập. CRM không tự lấy, không ước.</li>
      <li><b>Việc đã xong</b>: yêu cầu đã xong trong <a href="#so-yeu-cau">Sổ yêu cầu</a>, tính theo ngày xong, không đếm câu hỏi và điều tự học. ${ng.viec_tu ? `Sổ bắt đầu ghi từ ${fmt.ngay(ng.viec_tu)}.` : 'Chưa đọc được Sổ.'}</li>
      <li><b>Lượt kiểm</b>: lượt GitHub kiểm một nhánh việc và ra kết quả đạt hoặc hỏng. Không đếm lượt bị hủy, lượt ban đêm và lượt ở bản chính. ${!ng.kiem_co ? 'CRM chưa đọc được lần nào.' : ng.kiem_het ? 'Đã đếm từ lượt đầu tiên.' : `Đã đếm liền mạch từ ${fmt.gio(ng.kiem_tu)}, đang lấy tiếp phần cũ hơn. Tháng chưa đếm đủ thì chưa chia.`}</li></ul></section>`);
  const nhap = th => {
    const cac = d.ds.map(r => r.thang), r0 = d.ds.find(r => r.thang === th), v = x => x == null ? '' : fmt.so(x), dau = r0 || d.ds.find(r => !r.phien) || d.ds[0];
    App.modal({ tieuDe: r0 ? `Hóa đơn tháng ${ten(th)}` : 'Nhập hóa đơn', rong: 'nho', than: html`<div class="cph-o">${r0 ? '' : html`${o('Tháng', html`<input type="month" name="thang" required min="${d.som}" max="${d.nay}" value="${dau.thang}">`)}`}
      ${o('Tiền AI, đồng', html`<input class="o-tien" name="ai" inputmode="numeric" autocomplete="off" value="${v(dau.ai)}" placeholder="Để trống nếu chưa có hóa đơn">`)}${o('Tiền GitHub, đồng', html`<input class="o-tien" name="github" inputmode="numeric" autocomplete="off" value="${v(dau.github)}" placeholder="Để trống nếu chưa có hóa đơn">`)}
      ${o('Ghi chú', html`<input name="ghi_chu" maxlength="300" autocomplete="off" value="${dau.ghi_chu}" placeholder="Ví dụ: số hóa đơn, tỷ giá đã dùng">`)}<p class="mo">Hóa đơn bằng đô la thì nhập số tiền Việt thật đã trừ.</p></div>`,
      mo: f => $('[name=thang]', f)?.addEventListener('change', e => { const r = d.ds.find(x => x.thang === e.target.value); for (const k of ['ai', 'github']) $(`[name=${k}]`, f).value = v(r?.[k]); $('[name=ghi_chu]', f).value = r?.ghi_chu || ''; }),
      luu: async (b, f) => { /* ô trống là chưa có hóa đơn, khác với 0 đồng */
        const t = r0 ? th : b.thang, lay = k => { const s = $(`[name=${k}]`, f).value.replace(/\D/g, ''); return s ? Number(s) : null; }; let p = d.ds.find(r => r.thang === t)?.phien;
        if (p == null) p = cac.includes(t) ? 0 : ((await api.get(CPH, { moi: 60 })).ds.find(r => r.thang === t)?.phien ?? 0);
        await api.post(CPH, { thang: t, ai: lay('ai'), github: lay('github'), ghi_chu: b.ghi_chu, phien: p }); App.toast(`Đã lưu tháng ${ten(t)}`); await App.lamMoi(); } });
  };
  on(el, 'click', '[data-cph-nhap]', b => nhap(b.dataset.cphNhap)); on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '[name=moi]', s => di({ moi: s.value, trang: '' }));
};
