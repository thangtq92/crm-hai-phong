'use strict';
/* Điểm và thứ hạng, thẻ Cách chấm: trọng số, mức xếp loại, thang bậc, ai thấy bảng chung, ai không chấm. Một bản nháp cho cả ba thẻ con, bấm Lưu một lần */
DG.veCai = async el => {
  const R = await api.get(DG.API + '/cai-dat'); let C = structuredClone(R.cai), muc = 'ts', goc = JSON.stringify(C);
  const tong = () => Object.values(C.ts).reduce((a, b) => a + b, 0) + C.them.reduce((a, t) => a + t.ts, 0);
  const so = (khoa, v, min, max, nhan) => html`<input type="number" inputmode="numeric" class="dg-so" data-k="${khoa}" min="${min}" max="${max}" step="1" value="${v}" aria-label="${nhan}">`;
  const vach = () => { const ds = [...R.tc.map(t => [t.ten, C.ts[t.ma]]), ...C.them.map(t => [t.ten || 'Mới', t.ts])].filter(x => x[1] > 0), t = tong();
    return html`<div class="dg-vach" aria-hidden="true">${ds.map(([ten, n], i) => html`<i class="m${i % 6}" style="flex:${n}" title="${ten}: ${n}%">${n >= 8 ? n : ''}</i>`)}</div><p class="${t === 100 ? 'mo' : 'dg-sai'} nho-chu">Tổng <b class="so">${t}</b>/100${t === 100 ? '' : t < 100 ? `, còn thiếu ${100 - t}` : `, thừa ${t - 100}`}</p>`; };
  const THE = {
    ts: () => html`<div data-vach>${vach()}</div><ul class="dg-cds">${R.tc.map(t => html`<li><i class="dg-i">${icon(t.icon)}</i><div><b>${t.ten}</b><small class="mo">${t.mo_ta}</small>${t.ma in C.moc ? html`<label class="dg-moc">${t.ma === 'phan_mem' ? 'Mốc số màn' : 'Mốc đủ 100 điểm mỗi tháng'} ${so(`moc.${t.ma}`, C.moc[t.ma], 1, 500, `Mốc ${t.ten}`)}</label>` : ''}</div><label class="dg-ts">${so(`ts.${t.ma}`, C.ts[t.ma], 0, 100, `Trọng số ${t.ten}`)}%</label></li>`)}
      ${C.them.map((t, i) => html`<li><i class="dg-i">${icon('diem')}</i><div><input data-k="them.${i}.ten" maxlength="60" value="${t.ten}" placeholder="Tên tiêu chí" aria-label="Tên tiêu chí"><input data-k="them.${i}.mo_ta" maxlength="300" value="${t.mo_ta}" placeholder="Chấm theo điều gì" aria-label="Cách chấm"><button type="button" class="nut be" data-bo="${i}">Bỏ tiêu chí</button></div><label class="dg-ts">${so(`them.${i}.ts`, t.ts, 0, 100, 'Trọng số')}%</label></li>`)}</ul>
      ${C.them.length < R.them_toi_da ? html`<button type="button" class="nut" data-them>${icon('them')}Thêm tiêu chí quản lý tự chấm</button>` : ''}<p class="mo nho-chu tt-tren">Đặt 0 để tắt một tiêu chí. Tháng đã chốt không đổi theo.</p>`,
    bac: () => html`<h3>Xếp loại theo điểm tháng</h3><div class="dg-muc">${C.muc.map((v, i) => html`<label><span>${R.xep_loai[i]} từ</span>${so(`muc.${i}`, v, 1, 100, R.xep_loai[i])}</label>`)}<span class="mo">Dưới nữa là ${R.xep_loai[4]}</span></div>
      <h3>Thang bậc</h3><ul class="dg-cds">${C.bac.map((b, i) => html`<li>${DG.huy(i + 1, b.ten)}<div><input data-k="bac.${i}.ten" maxlength="40" value="${b.ten}" aria-label="Tên bậc ${i + 1}"><input data-k="bac.${i}.mo_ta" maxlength="200" value="${b.mo_ta}" aria-label="Mô tả bậc ${i + 1}"></div>${i ? html`<div class="dg-dk"><label>Từ ${so(`bac.${i}.diem`, b.diem, 1, 100, 'Điểm')} điểm</label><label>giữ ${so(`bac.${i}.thang`, b.thang, 1, 24, 'Số tháng')} tháng</label></div>` : html`<span class="mo">Khởi đầu</span>`}</li>`)}</ul>`,
    ai: () => html`<h3>Mọi người thấy gì ở Bảng xếp hạng</h3><div class="dg-chon" role="radiogroup">${[['dau', 'Ba người đầu', 'Người khác chỉ thấy hạng của mình'], ['het', 'Cả bảng', 'Tên, hạng, điểm tổng của mọi người'], ['khong', 'Tắt', 'Ai cũng chỉ thấy của mình']].map(([k, t, p]) => html`<label><input type="radio" name="bang" value="${k}" ${C.bang === k ? 'checked' : ''}><span><b>${t}</b><small class="mo">${p}</small></span></label>`)}</div>
      <h3>Người được chấm</h3><div class="dg-nguoi">${R.nguoi.map(n => html`<label><input type="checkbox" data-nv="${n.id}" ${C.bo.includes(n.id) ? '' : 'checked'}><span><b>${n.ten}</b><small class="mo">${n.chuc_danh}</small></span></label>`)}</div><p class="mo nho-chu tt-tren">Cộng tác viên, nhân sự AI và Chủ hệ thống không nằm trong diện chấm.</p>`,
  };
  const doi = () => { const b = $('[data-luu]', el); if (b) b.disabled = JSON.stringify(C) === goc || tong() !== 100; };
  const veLai = () => { ve(el, html`<section class="khoi dg-cai"><div class="tab" role="group" aria-label="Phần cài đặt">${[['ts', 'Tiêu chí, trọng số'], ['bac', 'Xếp loại, bậc'], ['ai', 'Ai thấy, ai được chấm']].map(([k, t]) => html`<button type="button" data-muc="${k}" aria-pressed="${String(k === muc)}">${t}</button>`)}</div><div class="dg-cai-than">${THE[muc]()}</div>
    <footer><button type="button" class="nut" data-goc>Về bộ đề xuất</button><button type="button" class="nut chinh" data-luu>Lưu cách chấm</button></footer></section>`); doi(); };
  on(el, 'click', '[data-muc]', b => { muc = b.dataset.muc; veLai(); });
  on(el, 'input', '[data-k]', i => { const d = i.dataset.k.split('.'), c = d.pop(), noi = d.reduce((a, k) => a[k], C); noi[c] = i.type === 'number' ? Math.round(+i.value) || 0 : i.value; const v = $('[data-vach]', el); if (v) ve(v, vach()); doi(); });
  on(el, 'change', '[name=bang]', i => { C.bang = i.value; doi(); });
  on(el, 'change', '[data-nv]', i => { const id = +i.dataset.nv; C.bo = C.bo.filter(x => x !== id).concat(i.checked ? [] : [id]).sort((a, b) => a - b); doi(); });
  on(el, 'click', '[data-them]', () => { C.them.push({ ma: '', ten: '', mo_ta: '', ts: 0 }); veLai(); $(`[data-k="them.${C.them.length - 1}.ten"]`, el).focus(); });
  on(el, 'click', '[data-bo]', b => { C.them.splice(+b.dataset.bo, 1); veLai(); });
  on(el, 'click', '[data-goc]', () => { C = { ...structuredClone(R.goc), bo: C.bo }; veLai(); App.toast('Đã điền bộ đề xuất, bấm Lưu để dùng'); });
  on(el, 'click', '[data-luu]', b => App.lam(b, async () => { const r = await api.post(DG.API + '/cai-dat', C); C = r.cai; goc = JSON.stringify(C); veLai(); App.toast('Đã lưu cách chấm'); }));
  veLai();
};
