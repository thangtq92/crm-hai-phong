'use strict';
/* Hộp Sơ cứu của một khách thuê, mở từ nút ba chấm ở màn Khách thuê. Chỉ đọc: gợi ý do máy chủ tính bằng luật viết sẵn (so_cuu.py), người trực tự bấm việc cần làm. Nút lấy từ chính menu của khách đó: menu không có việc nào thì ở đây cũng không có. */
(() => {
  const MUC = { gap: ['xau', 'Gấp'], som: ['chu-y', 'Nên làm sớm'], biet: ['', 'Để biết'] };
  const vanDe = (v, co) => html`<section class="sc-vd"><h3>${v.ten} <span class="tt ${MUC[v.muc][0]}">${MUC[v.muc][1]}</span></h3><p>${v.vi}</p><ol>${v.lam.map(l => html`<li>${l}</li>`)}</ol>
    <div class="sc-nut">${v.nut.filter(t => co[t]).map(t => html`<button type="button" class="nut" data-viec="${t}">${t}</button>`)}<a href="/huong-dan/${v.bai.replace('#', '.html#')}" target="_blank" rel="noopener">Đọc hướng dẫn</a></div></section>`;
  const than = (r, co) => html`${r.van_de.length ? r.van_de.map(v => vanDe(v, co)) : html`<p class="nhac">${icon('xong')}<span>Không thấy vấn đề nào từ các số đang có. Khách vẫn báo lỗi thì bấm Kiểm tên miền và hỏi khách đang ở màn nào.</span></p>`}
    <h3>Số đang có</h3><dl class="sc-so">${r.so.map(s => html`<div><dt>${s.ten}</dt><dd class="${s.chu == null ? 'mo' : ''}">${s.chu ?? 'Chưa biết'}</dd></div>`)}</dl>
    <p class="mo nho-chu">Chỉ có tình trạng và số đếm, không có khách hàng hay đơn hàng của công ty này.</p>`;
  App.soCuu = async (k, viec) => {
    const co = Object.fromEntries(viec.filter(Boolean).map(v => [v.ten, v.lam])), d = App.modal({ tieuDe: `Sơ cứu: ${k.ten}`, than: html`<div data-sc><p class="mo">Đang xem số của khách…</p></div>` }), o = $('[data-sc]', d);
    on(d, 'click', '[data-viec]', b => { const lam = co[b.dataset.viec]; d.dong(); lam(); });
    try { const r = await api.get(`/tt/api/khach-thue/so-cuu?id=${k.id}`); if (d.isConnected) ve(o, than(r, co)); }
    catch (e) { if (d.isConnected) ve(o, html`<p class="nhac do">${icon('canh')}<span>${e.message}</span></p>`); }
  };
})();
