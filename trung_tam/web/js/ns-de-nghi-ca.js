'use strict';
/* Đề nghị đổi giờ ca của người đang làm ca đó: hiện ở Ca làm việc và ở Đơn từ, tab Chờ duyệt */
NS.deNghiCa = (h, ds, xong) => {
  ve(h, ds.map(r => html`<article class="khoi tt-duoi" data-dn="${r.id}"><div class="khoi-dau"><div><h3>Đổi giờ ca ${r.ten}</h3><p class="mo nho-chu">${r.boi} gửi ${fmt.gio(r.luc)}, là ca của chính người gửi. ${r.nguoi} người đang làm ca này</p></div><span class="tt chu-y">Chờ Chủ hệ thống duyệt</span></div>
    <dl class="nd-ct">${r.khac.map(k => html`<dt>${k.ten}</dt><dd>${k.cu} thành <b>${k.moi}</b></dd>`)}</dl>
    <p class="mo nho-chu tt-tren">Giờ cũ vẫn áp dụng tới khi được duyệt. Duyệt thì công, trễ của ngày cũ trong tháng chưa chốt tính lại theo giờ mới.</p>${r.lech ? html`<p class="nhac vang tt-tren">${icon('canh')}<span>Ca đã đổi sau lúc gửi nên không duyệt được. Từ chối rồi nhờ người gửi sửa lại theo giờ hiện tại.</span></p>` : ''}
    ${r.duyet_duoc || r.rut_duoc ? html`<div class="nhom-nut nd-nut">${r.rut_duoc ? html`<button type="button" class="nut" data-dn-lam="rut">Rút đề nghị</button>` : ''}${r.duyet_duoc ? html`<button type="button" class="nut" data-dn-lam="tu_choi">Từ chối</button><button type="button" class="nut chinh" data-dn-lam="duyet" ${r.lech ? 'disabled' : ''}>Duyệt</button>` : ''}</div>` : ''}</article>`));
  const gui = (id, viec, ly_do) => api.post('/tt/api/ns/cong/ca-de-nghi', { id, viec, ly_do });
  on(h, 'click', '[data-dn-lam]', b => {
    const id = +b.closest('[data-dn]').dataset.dn, viec = b.dataset.dnLam;
    if (viec === 'tu_choi') return App.modal({ tieuDe: 'Từ chối đổi giờ ca', rong: 'nho', nut: 'Từ chối', huy: 'Quay lại', than: o('Lý do', html`<textarea name="ly_do" rows="3" maxlength="300"></textarea>`, { bat: true, goi: 'Người gửi đọc được lý do này' }),
      luu: async f => { if (!f.ly_do) throw new Error('Ghi lý do để người gửi biết'); await gui(id, viec, f.ly_do); App.toast('Đã từ chối'); xong(); } });
    App.lam(b, async () => { try { await gui(id, viec); } catch (e) { if (e.ma === 409) xong(); throw e; } xong(); }, viec === 'duyet' ? 'Đã duyệt, giờ ca mới đang áp dụng' : 'Đã rút đề nghị');
  });
};
