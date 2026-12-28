'use strict';
/* Lời khen: hộp Khen (mở từ Chat nội bộ, phiếu việc), thẻ ở Trang của tôi, mục trong Cài đặt hệ thống. Chỉ tải khi cần: await taiJs('/tt/js/loi-khen.js').
   Màn Chat chạy cả trong trang dự án nên ở đây chỉ dùng core.js. Máy chủ: loi_khen.py */
(() => {
  const U = '/tt/api/khen';

  /* goc: { tin } hoặc { viec }; nguoi: [{ id, ten }] những người khen được; xong: gọi sau khi gửi được */
  App.moKhen = async (goc, nguoi, xong) => {
    let D; try { D = await api.get(U); } catch (e) { return App.toast(e.message, 'loi'); }
    if (!D.bat) return App.toast('Công ty chưa bật lời khen', 'loi');
    if (!D.con) return App.toast(`Hôm nay bạn đã khen đủ ${D.moi_ngay} lần. Mai khen tiếp`, 'loi');
    App.modal({
      tieuDe: nguoi.length === 1 ? `Khen ${nguoi[0].ten}` : 'Khen', nut: 'Gửi lời khen', rong: 'nho',
      than: html`<div class="luoi mot">${nguoi.length > 1 ? o('Khen ai', chon('ai', nguoi.map(n => [n.id, n.ten]), '', { rong: 'Chọn người' }), { bat: true }) : ''}
        ${o('Giá trị công ty', chon('gia_tri', D.gia_tri, '', { rong: 'Chọn giá trị' }), { bat: true })}
        ${o('Người đó đã làm việc gì', html`<textarea name="cau" rows="3" maxlength="${D.dai}"></textarea>`, { bat: true })}
        <p class="mo nho-chu" style="margin:0">${D.nhom ? 'Câu này được đăng vào nhóm chat chung, ai trong nhóm cũng đọc được. Đừng ghi chuyện riêng hay thông tin khách.' : 'Người được khen đọc ở Trang của tôi.'} Hôm nay bạn còn ${D.con} lời khen.</p></div>`,
      luu: async f => {
        if (nguoi.length > 1 && !f.ai) throw new Error('Chọn người bạn muốn khen');
        if (!f.gia_tri) throw new Error('Chọn giá trị công ty');
        await api.post(U, { ...goc, ai: +f.ai || nguoi[0].id, gia_tri: f.gia_tri, cau: f.cau });
        App.toast('Đã gửi lời khen'); xong?.();
      },
    });
  };

  /* ---------- Trang của tôi ---------- */
  const dong = k => html`<li>${chuDau(k.boi.ten, '', k.boi)}<div><p><b>${k.boi.ten}</b><span class="tt tot">${k.gia_tri}</span></p><p class="khen-cau">${k.cau}</p><small class="mo">${k.luc.slice(0, 10) === homNay() ? 'Hôm nay' : fmt.ngay(k.luc)}${k.mo ? html` · <a href="${k.mo}">Xem lại</a>` : ''}</small></div></li>`;
  App.khenCuaToi = async el => {
    let trang = 1; const D = await api.get(U); if (!D.bat && !D.ds.length) return;
    ve(el, html`<div class="tto-dau"><h2>${icon('xong')}Lời khen bạn nhận</h2></div><section class="khoi khen-khoi">${D.ds.length ? html`<ul class="khen-ds">${D.ds.map(dong)}</ul>` : html`<p class="mo">Chưa có lời khen nào. Thấy ai làm tốt thì mở tin nhắn hoặc việc đã xong của họ, bấm Khen.</p>`}${D.them ? html`<button type="button" class="nut be" data-khen-them>Xem thêm</button>` : ''}</section>`);
    on(el, 'click', '[data-khen-them]', b => App.lam(b, async () => {
      const r = await api.get(U, { trang: trang + 1 }); trang++;
      $('.khen-ds', el).insertAdjacentHTML('beforeend', String(html`${r.ds.map(dong)}`)); if (!r.them) b.remove();
    }));
  };

  /* ---------- Cài đặt hệ thống, mục Trang của tôi ---------- */
  App.caiDatKhen = async (el, dongCd) => {
    const D = await api.get(U + '/cai-dat'), nhom = D.nhom.map(n => [n.id, n.ten]);
    if (D.phong && !D.hong && !nhom.some(n => n[0] === D.phong)) nhom.push([D.phong, 'Nhóm đã chọn trước đó']);
    ve(el, html`<form>${dongCd('Lời khen gắn với giá trị công ty', `Nhập ${D.it} tới ${D.nhieu} giá trị thì mọi người có nút Khen trên tin nhắn và việc đã xong. Để trống hết thì tắt`, html`<span class="tt ${D.gia_tri.length ? 'tot' : ''}">${D.gia_tri.length ? 'Đang bật' : 'Đang tắt'}</span>`)}
      <div class="khen-gt">${Array.from({ length: D.nhieu }, (_, i) => o(`Giá trị ${i + 1}`, html`<input name="gt${i}" value="${D.gia_tri[i] || ''}" maxlength="40" autocomplete="off">`))}</div>
      ${o('Đăng lời khen vào nhóm chat chung', chon('phong', nhom, D.hong ? '' : D.phong, { rong: 'Không đăng' }), { goi: 'Chỉ chọn được nhóm bạn đang ở trong và không thuộc dự án nào. Nhóm chỉ thấy câu người khen viết' })}
      ${D.hong ? html`<p class="khen-hong">${icon('canh')}Nhóm đã chọn không còn dùng được nên lời khen đang không được đăng. Chọn nhóm khác.</p>` : ''}<div class="ct-duoi"><button class="nut chinh">Lưu lời khen</button></div></form>`);
    $('form', el).onsubmit = async e => {
      e.preventDefault(); const f = App.form(e.target);
      if (await App.lam($('.nut.chinh', el), () => api.post(U + '/cai-dat', { gia_tri: Array.from({ length: D.nhieu }, (_, i) => f['gt' + i]).filter(Boolean), phong: +f.phong || 0 }), 'Đã lưu')) App.caiDatKhen(el, dongCd);
    };
  };
})();
