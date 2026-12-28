'use strict';
/* Tạo dự án nhanh cho công ty thuê phần mềm: tên và lĩnh vực là đủ, phần còn lại máy chủ điền theo lĩnh vực (linh_vuc.py). API: tao_nhanh.py */
App.DaNhanh = (() => {
  const lay = () => api.get('/tt/api/du-an/linh-vuc');
  const than = (K, ten) => html`${o('Tên dự án', html`<input name="ten" maxlength="60" autocomplete="off" value="${ten}" placeholder="Ví dụ: ${K.ten || 'Cửa hàng Hoa Sen'}">`, { bat: true, goi: 'Thường là tên cửa hàng hoặc nhãn hàng' })}
    <fieldset class="tdn-lv"><legend>Bạn bán gì?<b class="bat"> *</b></legend><div class="tdn-lv-ds">${K.ds.map(l => html`<label class="the-chon"><input type="radio" name="linh_vuc" value="${l.k}"><span><b>${l.ten}</b><small>${l.mo_ta}</small></span></label>`)}</div></fieldset>
    <label class="cong-tac"><input type="checkbox" name="mau"><span><b>Thêm dữ liệu mẫu để xem thử</b><small class="mo"> Xóa được bất cứ lúc nào</small></span></label>`;
  const gui = async (d, bao = () => { }) => {
    const ten = $('[name=ten]', d).value.trim(), lv = $('[name=linh_vuc]:checked', d)?.value, mau = $('[name=mau]', d).checked;
    if (ten.length < 2) { $('[name=ten]', d).focus(); throw new Error('Nhập tên dự án'); }
    if (!lv) throw new Error('Chọn lĩnh vực');
    bao();
    const r = await api.post('/tt/api/du-an/nhanh', { ten, linh_vuc: lv, mau }, { signal: AbortSignal.timeout(150000) });
    location.href = r.duong;
  };
  return {
    async hop() {
      const K = await lay();
      App.modal({ tieuDe: 'Tạo dự án', nut: 'Tạo và vào dùng', huongDan: 'du-an', than: html`<div class="tdn-nhanh">${than(K, '')}</div>`, luu: async (f, d) => { await gui(d); } });
    },
    /* Chưa có dự án nào: hiện thẳng biểu mẫu trên trang, khỏi bấm thêm bước */
    async ve(el) {
      const K = await lay();
      ve(el, html`<section class="khoi tdn-nhanh tdn-dau"><h1>Bắt đầu với dự án đầu tiên</h1><p class="mo">Chọn lĩnh vực, phần mềm điền sẵn mốc chăm khách và thông tin cần hỏi. Mọi thứ sửa lại được sau.</p>
        <form novalidate>${than(K, K.ten)}<p class="nhac do" role="alert" data-bao hidden></p><button class="nut chinh to">Tạo và vào dùng</button></form></section>`);
      const f = $('form', el), nut = $('.nut.chinh', f), bao = $('[data-bao]', f);
      f.addEventListener('submit', async e => {
        e.preventDefault(); if (nut.disabled) return;
        bao.hidden = true;
        try { await gui(f, () => { nut.disabled = true; nut.textContent = 'Đang tạo, chờ khoảng 10 giây…'; }); }
        catch (l) { bao.hidden = false; ve(bao, html`${icon('canh')}<span>${l.message}</span>`); nut.disabled = false; nut.textContent = 'Tạo và vào dùng'; }
      });
    },
    /* Dòng tóm tắt gói đang dùng trên đầu màn Dự án */
    goi: g => html`<p class="tdn-goi">${icon('hop')}<span>Gói <b>${g.ten_goi || 'đang dùng'}</b>${g.het_han ? `, dùng tới ${g.het_han.split('-').reverse().join('/')}` : ''}</span><span>${g.du_an}/${g.so_du_an} dự án</span><span>${g.nguoi}/${g.so_nguoi} người dùng</span>${g.du_an >= g.so_du_an ? html`<small>Đã đủ số dự án của gói. Cần thêm thì tắt bớt dự án không dùng, hoặc liên hệ đơn vị cung cấp phần mềm để nâng gói.</small>` : ''}</p>`,
  };
})();
