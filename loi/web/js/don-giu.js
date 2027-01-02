'use strict';
/* Đơn đổi hàng thu thiếu: đứng lại tới khi có người duyệt. Người duyệt được thì quyết ngay trong hộp này */
App.hopGiu = (d, xong) => {
  const duyet = App.co('don_giam') && d.giu.tt === 'cho';
  const quyet = async ok => { await api.post('/api/giam/duyet', { id: d.giu.phieu, ok }); App.toast(ok ? 'Đã đồng ý, đơn đi tiếp được' : 'Đã từ chối'); (xong || App.lamMoi)(); };
  const h = App.modal({ tieuDe: `Đơn đổi #${d.id} thu thiếu`, rong: 'nho', nut: duyet ? 'Đồng ý' : undefined, huy: 'Đóng', than: html`<p><b class="so">${fmt.tien(d.giu.thieu)}</b></p><p>${d.giu.ly_do}</p><p class="mo">${d.giu.chu}</p>${duyet ? html`<p><button type="button" class="nut" data-tu-choi>Từ chối</button></p>` : ''}`, luu: duyet ? () => quyet(true) : undefined });
  on(h, 'click', '[data-tu-choi]', b => App.lam(b, async () => { await quyet(false); h.dong(); }));
};
