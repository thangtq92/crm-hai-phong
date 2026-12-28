'use strict';
/* Đóng khách phải có một lý do (luật ở crm/mat_khach.py). Mọi màn đóng khách dùng chung mấy hàm này:
   App.oMat(lý do cũ, ẩn) = hàng nút chọn một chạm, chọn "Khác" thì hiện ô ghi thêm, không bắt buộc.
   App.docMat(hộp) = {lost_reason, lost_note} để gửi đi, chưa chọn thì báo lỗi.
   App.hoiMat({tieuDe, nut, nhac}) = hộp nhỏ hỏi riêng, trả như docMat, đóng hộp thì trả null.
   App.dongMat(khách, đã mua) = [nhãn, chữ] cho hồ sơ. */
(() => {
  const KHAC = 'Khác', DONG = ['Không nhu cầu', 'Từ chối liên hệ'];
  App.oMat = (cu = '', an = false) => {
    const ds = App.meta.ly_do.includes(KHAC) ? App.meta.ly_do : [...App.meta.ly_do, KHAC];
    return html`<div class="ca" data-mat ${an ? 'hidden' : ''}><b id="mat-nhan">Vì sao khách dừng? <span class="bat">*</span></b>
      <div class="cac-chon mat-chon" role="radiogroup" aria-labelledby="mat-nhan">${ds.map(t => html`<label class="the-chon"><input type="radio" name="mat_ly_do" value="${t}" ${t === cu ? 'checked' : ''}>${t}</label>`)}</div>
      <input name="mat_ghi" maxlength="200" autocomplete="off" placeholder="Ghi ngắn vì sao, không bắt buộc" aria-label="Ghi thêm lý do khác" ${cu === KHAC ? '' : 'hidden'}></div>`;
  };
  on(document, 'change', '[name=mat_ly_do]', i => { $('[name=mat_ghi]', i.closest('[data-mat]')).hidden = i.value !== KHAC; });
  App.docMat = d => {
    const o = $('[data-mat]', d), chon1 = $('[name=mat_ly_do]:checked', o);
    if (!chon1) { $('[name=mat_ly_do]', o).focus(); throw new Error('Chọn một lý do vì sao khách dừng'); }
    return { lost_reason: chon1.value, lost_note: chon1.value === KHAC ? $('[name=mat_ghi]', o).value.trim() : '' };
  };
  App.hoiMat = ({ tieuDe, nut, nhac, cu }) => new Promise(xong => {
    let kq = null;
    const d = App.modal({ tieuDe, nut, rong: 'nho', than: html`<div class="luoi mot"><p class="nhac vang">${icon('canh')}<span>${nhac}</span></p>${App.oMat(cu)}</div>`, luu: () => { kq = App.docMat(d); } });
    d.addEventListener('close', () => xong(kq), { once: true });
  });
  App.dongMat = (c, daMua) => DONG.includes(c.status) ? ['Vì sao dừng', c.lost_reason ? c.lost_reason + (c.dong_ghi ? ': ' + c.dong_ghi : '') : c.dong_luc ? 'Chưa có lý do' : 'Chưa ghi lý do'] : ['Lý do chưa mua', daMua ? '' : c.lost_reason];
})();
