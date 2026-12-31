'use strict';
/* Bảng phí vận chuyển: nơi bán không trả phí theo hãng nên quản lý khai ở đây. xong(ds hãng) sau khi lưu. Bấm mới tải (giao_dien.py), hình hãng dùng của di-don.js */
App.bangPhi = (xong, nut = null) => App.lam(nut, async () => {
  const { hang } = await api.get('/api/di-don/phi');
  const dong = g => html`<div class="di-phi"><input data-p="ten" maxlength="60" value="${g?.ten || ''}" placeholder="Tiêu chuẩn" aria-label="Tên dịch vụ" autocomplete="off"><input data-p="phi" class="o-tien so" inputmode="numeric" value="${g ? fmt.so(g.phi) : ''}" placeholder="30.000" aria-label="Phí giao" autocomplete="off"><input data-p="mien_tu" class="o-tien so" inputmode="numeric" value="${g?.mien_tu ? fmt.so(g.mien_tu) : ''}" placeholder="Không" aria-label="Miễn phí khi tiền hàng từ" autocomplete="off"><button type="button" class="nut-icon" data-bo-phi aria-label="Bỏ dòng này">${icon('dong')}</button></div>`;
  App.modal({
    tieuDe: 'Bảng phí vận chuyển', rong: 'di-hop', nut: hang.length ? 'Lưu bảng phí' : undefined,
    than: hang.length ? html`<p class="mo">Phí thu của khách, tự điền khi sale chọn hãng lúc lên đơn.</p>${hang.map(h => html`<section class="di-phi-hang" data-phi-hang="${h.id}"><h3>${App.hinhHang(h.ten)} ${h.ten}</h3>${h.so_don ? html`<small class="mo">Hãng đang thu của shop trung bình ${fmt.tien(h.phi_tb)} mỗi đơn, tính trên ${fmt.so(h.so_don)} đơn</small>` : ''}
      <div class="di-phi di-phi-dau" aria-hidden="true"><small>Dịch vụ</small><small>Phí giao</small><small>Miễn phí từ</small></div><div data-ds-phi>${h.goi.length ? h.goi.map(dong) : dong()}</div><button type="button" class="nut be" data-them-phi>${icon('them')}Thêm dịch vụ</button></section>`)}`
      : html`<p>Chưa có hãng nào đang nối ở ${App.meta.don_ngoai?.ten || 'POS'}. Nối hãng ở đó rồi lấy lại danh sách hãng trong hộp Đi đơn.</p>`,
    mo: dlg => {
      on(dlg, 'click', '[data-them-phi]', b => { const ds = b.previousElementSibling; ds.insertAdjacentHTML('beforeend', String(dong())); $('input', ds.lastElementChild).focus(); });
      on(dlg, 'click', '[data-bo-phi]', b => { const d = b.closest('.di-phi'); d.parentElement.children.length > 1 ? d.remove() : $$('input', d).forEach(i => { i.value = ''; }); });
    },
    luu: async (_, dlg) => {
      const bang = Object.fromEntries($$('[data-phi-hang]', dlg).map(s => [s.dataset.phiHang, $$('[data-ds-phi] .di-phi', s).map(d => Object.fromEntries($$('[data-p]', d).map(i => [i.dataset.p, i.value.trim() && i.dataset.p !== 'ten' ? Number(i.value.replace(/\D/g, '')) : i.value.trim()]))).filter(g => g.ten || g.phi !== '' || g.mien_tu !== '')]));
      const r = await api.post('/api/di-don/phi', { bang });
      App.toast('Đã lưu bảng phí'); xong?.(r.hang);
    },
  });
});
