'use strict';
App.page('nhat-ky', {
  ten: 'Nhật ký', icon: 'viec',
  async render(el, q) {
    const [k, tu, den] = ky.doc(q), trang = +q.trang || 1, moi = soDong(), d = await api.get('/tt/api/nhat-ky', { trang, moi, q: q.q, ma: q.ma, tu, den });
    const di = them => App.diToi('nhat-ky', Object.fromEntries(Object.entries({ ...q, trang: '', ...them }).filter(([, v]) => v)));
    ve(el, html`<div class="dau"><h1>Nhật ký</h1></div>${thanhKy(k, tu, den, { them: html`<input type="search" name="q" placeholder="Tìm người, việc" aria-label="Tìm trong nhật ký" value="${q.q || ''}">${chon('ma', d.du_an.map(x => [x.ma, x.ten]), q.ma, { rong: 'Mọi dự án', nhan: 'Dự án' })}` })}
      <div class="bang the">${d.ds.length ? html`${phanTrang({ tong: d.tong, trang, moi })}<table><thead><tr><th>Lúc</th><th>Người</th><th>Việc</th><th>Chi tiết</th><th>Dự án</th></tr></thead><tbody>${d.ds.map(n => html`<tr>
        <td class="so mo goc-the">${fmt.gio(n.luc)}</td><td data-nhan="Người">${n.nguoi || 'Hệ thống'}</td><td class="dau-the"><b>${n.viec}</b></td><td class="ca-dong tt-xuong">${n.chi_tiet}</td><td data-nhan="Dự án">${n.du_an || ''}</td></tr>`)}</tbody></table>`
        : trong(q.q || q.ma ? 'Không có dòng nào khớp trong khoảng ngày này' : 'Khoảng ngày này chưa có việc nào', '', k === 'thang' ? '' : html`<button type="button" class="nut" data-thang>Xem Tháng này</button>`)}</div>`);
    ganKy(el, r => di(ky.q(r.ky, r.tu, r.den)));
    on(el, 'click', '[data-thang]', () => di(ky.q('thang')));
    on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang }));
    on(el, 'change', '[name=moi]', () => di({}));
    on(el, 'change', '[name=ma]', s => di({ ma: s.value }));
    on(el, 'change', '[name=q]', s => di({ q: s.value.trim() }));
  },
});
