'use strict';
/* Ô "Trợ lý" dưới cảnh Văn phòng: ai đang cần giúp, vì sao, nhắc hoặc giao việc ngay. Số lấy từ GET /tt/api/tro-ly.
   Trợ lý không tự gửi gì từ đây: người xem bấm Nhắc thì mới gửi, dùng lại đường nhắc của bảng Theo dõi. */
(() => {
  const VP = window.VP, HIEN = 6; // số người bày sẵn, còn lại nằm trong Xem thêm

  const dong = p => html`<li>${chuDau(p.ten, '', p)}<div class="tlvp-ai"><b>${p.ten}</b>${p.chuc ? html`<small>${p.chuc}</small>` : ''}<p>${p.ly.map(([mau, chu]) => html`<span class="tlvp-${mau}">${chu}</span>`)}${p.nghi ? html`<span class="tlvp-xam">hôm nay nghỉ</span>` : ''}</p></div>
      <div class="tlvp-nut">${p.dong.length ? html`<button type="button" class="nut be" data-tl-nhac="${p.id}" title="Gửi ${p.dong.length} tin nhắc về việc trễ, việc chưa nhận" aria-label="Nhắc ${p.ten}">Nhắc</button>` : ''}${App.la('chu', 'lanh_dao') ? html`<a class="nut be" href="#muc-tieu?tab=giao&tao=${p.id}" aria-label="Giao việc cho ${p.ten}">Giao việc</a>` : ''}</div></li>`;

  const than = d => {
    if (!d.pham_vi) return html`<p class="mo">Trợ lý chỉ nêu người bạn quản lý. Hiện chưa có ai trong danh sách của bạn.</p>`;
    if (!d.ds.length) return html`<p class="mo">Lúc này không có ai cần giúp.</p>`;
    const them = d.ds.slice(HIEN), sot = d.tong - d.ds.length;
    return html`<ul class="tlvp-ds">${d.ds.slice(0, HIEN).map(dong)}</ul>${them.length ? html`<details class="tlvp-them"><summary>Xem thêm ${fmt.so(them.length)} người</summary><ul class="tlvp-ds">${them.map(dong)}</ul></details>` : ''}${sot > 0 ? html`<p class="mo">Và ${fmt.so(sot)} người khác.</p>` : ''}`;
  };

  /* Nhắc xong, hoặc vừa có người nhắc rồi, thì khóa nút để không bấm dồn */
  async function nhac(b, p) {
    if (b.disabled) return; b.disabled = true;
    try { await api.post('/tt/api/gui-tb/nhac', { dong: p.dong }); b.textContent = 'Đã nhắc'; App.toast(`Đã nhắc ${p.ten}`); }
    catch (e) { if (/^Vừa nhắc rồi/.test(e.message)) b.textContent = 'Đã nhắc'; else b.disabled = false; App.toast(e.message, 'loi'); }
  }

  VP.troLy = async (o, D) => {
    if (!o) return;
    const luot = o._tl = (o._tl || 0) + 1;
    if (!App.me.tro_ly || !D?.nay) { ve(o, ''); return; }
    let d = null, loi = '';
    try { d = await api._goi('/tt/api/tro-ly'); } catch (e) { loi = e.message; }
    if (luot !== o._tl) return; // đã đổi ngày trong lúc chờ
    const hoi = App.troLyHoi ? html`<button type="button" data-tl-hoi>Hỏi cách dùng</button>` : '';
    ve(o, html`<section class="tm-the tlvp" aria-label="Trợ lý"><h3>${icon('nguoi')}<span>Trợ lý${d?.tong ? html`<em>${fmt.so(d.tong)} người cần giúp</em>` : ''}</span>${hoi}</h3>${loi ? html`<p class="mo" role="status">Trợ lý chưa lấy được số liệu: ${loi}</p>` : than(d)}</section>`);
    o.onclick = e => {
      const b = e.target.closest('[data-tl-nhac]'); if (b) { nhac(b, d.ds.find(p => p.id === +b.dataset.tlNhac)); return; }
      if (e.target.closest('[data-tl-hoi]')) App.troLyHoi?.();
    };
  };
})();
