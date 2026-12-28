'use strict';
/* Cài đặt hệ thống, mục Trang của tôi: xóa hoặc hiện lại dữ liệu mẫu, sửa danh sách câu của ngày */
App.caiDatTrangToi = async (el, dong) => {
  const D = await api.get('/tt/api/cham-ngon'), CD = Object.entries(D.chu_de); let hien = D.mau_hien;
  const hang = r => html`<div class="ct-hang">${chon('cd', CD, r.cd, { nhan: 'Chủ đề' })}<input name="cau" maxlength="${D.dai}" value="${r.cau}" aria-label="Câu"><button type="button" class="nut-icon" data-bo title="Bỏ câu này" aria-label="Bỏ câu này">${icon('dong')}</button></div>`;
  const veMau = () => ve($('[data-mau]', el), dong('Dữ liệu mẫu', hien ? 'Đang hiện ở Trang của tôi và Bảng vinh danh, chỉ ở chỗ chưa có số thật, luôn có nhãn Mẫu. Không lẫn vào khách, đơn, công, lương' : 'Đã xóa hết. Chỗ chưa có số thật sẽ để trống', html`<button type="button" class="nut ${hien ? 'nguy' : ''}" data-mau-doi>${hien ? 'Xóa hết dữ liệu mẫu' : 'Hiện lại dữ liệu mẫu'}</button>`));
  /* Mỗi lúc chỉ hiện câu của một chủ đề cho đỡ dài; mọi câu vẫn nằm trong trang nên bấm Lưu là lưu đủ */
  let cd = CD[0][0];
  const loc = () => { const ds = $$('.ct-hang', el), so = k => ds.filter(h => $('[name=cd]', h).value === k).length; ds.forEach(h => { h.hidden = $('[name=cd]', h).value !== cd; }); $('[data-dem]', el).textContent = `${ds.length} câu`; ve($('[data-cd]', el), CD.map(([k, t]) => html`<button type="button" data-chon-cd="${k}" aria-pressed="${String(k === cd)}">${t} <span class="so">${so(k)}</span></button>`)); };
  const veCau = ds => { ve($('[data-ds]', el), html`${ds.map(hang)}`); loc(); };
  ve(el, html`<section class="khoi" data-mau></section><section class="khoi ct-khoi" data-khen></section><section class="khoi ct-khoi" data-hoi-tham></section><section class="khoi ct-khoi"><div class="khoi-dau"><div><h2>Câu của ngày</h2><small class="mo"><span data-dem></span>. Mỗi ngày mỗi người thấy một câu, ảnh nền đi theo chủ đề</small></div><button type="button" class="nut" data-them>Thêm câu</button></div>
    <div class="tab ct-cd" role="group" aria-label="Chủ đề" data-cd></div><div data-ds></div><div class="ct-duoi"><button type="button" class="nut chinh" data-luu>Lưu danh sách</button><button type="button" class="nut" data-san>Dùng lại các câu có sẵn</button></div></section><div data-tin></div>`);
  veMau(); veCau(D.ds); /* Ba khung dưới tải riêng: một khung hỏng thì báo ở đúng khung đó, các nút khác vẫn chạy */
  const khung = (o, ten, viec) => viec().catch(e => { const k = $(`[data-${o}]`, el); if (k) ve(k, html`<p class="mo">Chưa lấy được phần ${ten}. ${e.message}</p>`); });
  khung('khen', 'Lời khen', async () => { await taiJs('/tt/js/loi-khen.js'); await App.caiDatKhen($('[data-khen]', el), dong); });
  khung('tin', 'Tin tức', async () => App.caiDatTinTuc($('[data-tin]', el), dong));
  khung('hoi-tham', 'Hỏi thăm', async () => { await taiJs('/tt/js/hoi-tham.js'); await App.caiDatHoiTham($('[data-hoi-tham]', el), dong); });
  on(el, 'click', '[data-mau-doi]', async b => {
    if (hien && !await App.hoi('Xóa hết dữ liệu mẫu?', { giaiThich: 'Trang của tôi và Bảng vinh danh của mọi người chỉ còn số thật. Hiện lại được bất cứ lúc nào.', nut: 'Xóa hết', nguy: true })) return;
    if (await App.lam(b, () => api.post('/tt/api/mau-hien', { hien: !hien }), hien ? 'Đã xóa hết dữ liệu mẫu' : 'Đã hiện lại dữ liệu mẫu')) { hien = !hien; veMau(); }
  });
  on(el, 'click', '[data-them]', () => { $('[data-ds]', el).insertAdjacentHTML('afterbegin', String(hang({ cd, cau: '' }))); loc(); $('.ct-hang input', el).focus(); });
  on(el, 'click', '[data-chon-cd]', b => { cd = b.dataset.chonCd; loc(); }); on(el, 'change', '.ct-hang [name=cd]', loc);
  on(el, 'click', '[data-bo]', b => { b.closest('.ct-hang').remove(); loc(); });
  on(el, 'click', '[data-luu]', b => App.lam(b, () => api.post('/tt/api/cham-ngon', { ds: $$('.ct-hang', el).map(h => ({ cd: $('[name=cd]', h).value, cau: $('[name=cau]', h).value })) }), 'Đã lưu danh sách câu'));
  on(el, 'click', '[data-san]', async b => { if (!await App.hoi('Dùng lại các câu có sẵn?', { giaiThich: 'Các câu bạn đã thêm hoặc sửa sẽ mất.', nut: 'Dùng lại', nguy: true })) return; let r; if (await App.lam(b, async () => { r = await api.post('/tt/api/cham-ngon', { san: true }); }, 'Đã trở về các câu có sẵn')) veCau(r.ds); });
};
