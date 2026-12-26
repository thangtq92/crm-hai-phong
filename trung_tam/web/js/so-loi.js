'use strict';
App.page('so-loi', {
  ten: 'Sổ lỗi', icon: 'canh',
  async render(el, q) {
    const tt = ['mo', 'da_sua', 'bo_qua'].includes(q.tt) ? q.tt : 'mo', trang = +q.trang || 1, moi = soDong(), d = await api.get('/tt/api/so-loi', { tt, ma: q.ma });
    const di = them => App.diToi('so-loi', Object.fromEntries(Object.entries({ ...q, trang: '', ...them }).filter(([, v]) => v)));
    const MAU = { tai_phat: 'hong', moi: 'cho', da_sua: 'tot', bo_qua: '' }, NOI = { 'may-chu': 'Máy chủ', 'trinh-duyet': 'Trình duyệt' };
    const ten = s => s.muc === 'cham' ? 'Trả lời quá chậm' : s.muc === 'canh-bao' ? 'Cảnh báo' : s.loai;
    ve(el, html`<div class="dau"><div><h1>Sổ lỗi</h1><p class="mo">CRM tự ghi khi phần mềm hỏng, gộp lỗi giống nhau. Không lưu tên, số điện thoại hay nội dung khách.</p></div></div>
      <div class="sl-loc"><div class="tab" role="group" aria-label="Trạng thái">${[['mo', 'Chưa sửa'], ['da_sua', 'Đã sửa'], ['bo_qua', 'Bỏ qua']].map(([k, t]) => html`<button type="button" data-tt="${k}" aria-pressed="${k === tt}">${t} (${d.dem[k]})</button>`)}</div>
        ${chon('ma', d.du_an.map(x => [x.ma, x.ten]), q.ma, { rong: 'Mọi dự án', nhan: 'Dự án' })}<span class="mo">Hôm nay ${fmt.so(d.nay)} lần${d.dem.tai_phat ? `, ${d.dem.tai_phat} lỗi tái phát` : ''}</span></div>
      <div class="bang the">${d.ds.length ? html`${phanTrang({ tong: d.ds.length, trang, moi })}<table><thead><tr><th>Lỗi</th><th>Dự án</th><th class="so">Số lần</th><th class="so">Người gặp</th><th>Gần nhất</th><th>Trạng thái</th></tr></thead>
        <tbody>${d.ds.slice((trang - 1) * moi, trang * moi).map(s => html`<tr><td class="dau-the"><button type="button" class="sl-ten" data-mo="${s.id}"><b>${ten(s)}</b><small>${[s.noi, s.loi].filter(Boolean).join(': ')}</small></button></td><td data-nhan="Dự án">${s.ten}<small class="mo sl-nho">${NOI[s.nguon] || ''}</small></td>
          <td class="so" data-nhan="Số lần">${fmt.so(s.lan)}<small class="mo sl-nho">${s.nay ? `Hôm nay ${fmt.so(s.nay)}` : ''}</small></td><td class="so" data-nhan="Người gặp">${s.nguoi || '–'}</td><td data-nhan="Gần nhất">${fmt.gio(s.cuoi)}</td>
          <td data-nhan="Trạng thái"><span class="nhan ${MAU[s.tt]}">${s.ten_tt}</span>${s.sua_ban ? html`<small class="mo sl-nho">Bản ${s.sua_ban}</small>` : ''}</td></tr>`)}</tbody></table>`
        : trong(tt === 'mo' ? 'Không có lỗi nào chưa sửa' : 'Chưa có lỗi nào ở mục này')}</div>`);
    on(el, 'click', '[data-tt]', b => di({ tt: b.dataset.tt === 'mo' ? '' : b.dataset.tt }));
    on(el, 'change', '[name=ma]', s => di({ ma: s.value }));
    on(el, 'change', '[name=moi]', () => di({}));
    on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang }));
    on(el, 'click', '[data-mo]', b => {
      const s = d.ds.find(x => x.id === +b.dataset.mo), dat = async (n, tt2) => { if (await App.lam(n, () => api.post('/tt/api/so-loi/danh-dau', { id: s.id, tt: tt2 }), 'Đã lưu')) { m.close(); App.lamMoi(); } };
      const m = App.modal({ tieuDe: ten(s), keo: true, than: html`<dl class="sl-ct"><dt>Dự án</dt><dd>${s.ten}, ${(NOI[s.nguon] || '').toLowerCase()}</dd><dt>Chỗ gặp</dt><dd>${s.noi || '–'}</dd><dt>Nội dung</dt><dd>${s.loi || '–'}</dd>
        <dt>Lần đầu</dt><dd>${fmt.gio(s.dau_tien)}</dd><dt>Gần nhất</dt><dd>${fmt.gio(s.cuoi)}, ${fmt.so(s.lan)} lần</dd>${s.kem.may ? html`<dt>Thiết bị</dt><dd>${s.kem.may}</dd>` : ''}<dt>Mã bản</dt><dd>${s.ban || '–'}</dd>${s.ghi ? html`<dt>Ghi chú</dt><dd>${s.ghi}</dd>` : ''}</dl>
        ${s.dau.length ? html`<h3>Vết trong mã</h3><pre class="sl-vet">${s.dau.join('\n')}</pre>` : ''}
        <div class="sl-nut">${s.tt === 'bo_qua' || s.tt === 'da_sua' ? html`<button type="button" class="nut" data-dat="moi">Mở lại</button>` : html`<button type="button" class="nut" data-dat="bo_qua">Bỏ qua lỗi này</button>`}</div>` });
      on(m, 'click', '[data-dat]', n => dat(n, n.dataset.dat));
    });
  },
});