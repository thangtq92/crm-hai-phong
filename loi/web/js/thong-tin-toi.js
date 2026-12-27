'use strict';
/* Thông tin của tôi và đổi mật khẩu: một hộp dùng chung cho Trung tâm và mọi dự án. Dữ liệu ở Trung tâm (/tt/api/toi/ho-so).
   Mỗi người tự đổi avatar, giới tính, email, ngày sinh, mật khẩu; họ tên và tên đăng nhập chỉ xem */
(() => {
  const TT = document.documentElement.dataset.ma === 'tt';
  const goi = (duong, than) => than ? api.post('/tt/api/' + duong, than) : api.get('/tt/api/' + duong);

  App.doiMatKhau = (it = App.me.mk_it || 8) => App.modal({
    tieuDe: 'Đổi mật khẩu', rong: 'nho', nut: 'Đổi mật khẩu', than: html`<div class="luoi mot">${o('Mật khẩu hiện tại', html`<input type="password" name="cu" autocomplete="current-password">`)}
      ${o('Mật khẩu mới', html`<input type="password" name="moi" autocomplete="new-password">`, { goi: `Ít nhất ${it} ký tự. Các máy khác đang vào sẽ bị đăng xuất` })}</div>`,
    luu: async d => { if (TT || App.trungTam) await goi('doi-mk', d); else await api.post('/api/password', { old: d.cu, new: d.moi }); App.toast('Đã đổi mật khẩu'); },
  });

  App.thongTinToi = async () => {
    let h; try { h = await goi('toi/ho-so'); } catch (e) { return App.toast(e.message, 'loi'); }
    const mac = g => String(chuDau(h.ten, 'lon', { gioi: g })), khoa = gt => html`<input value="${gt}" readonly>`;
    const d = App.modal({
      tieuDe: 'Thông tin của tôi', than: html`<div class="tt-toi">${oAnh('anh', h.anh, new An(mac(h.gioi)))}<div class="luoi">${o('Họ tên', khoa(h.ten))}${o('Tên đăng nhập', khoa(h.ten_dang_nhap), { goi: 'Không tự đổi được. Sai thì báo quản trị nhân sự' })}
        ${o('Email', html`<input name="email" type="email" autocomplete="email" autocapitalize="none" value="${h.email}">`)}${o('Ngày sinh', oNgay('ngay_sinh', h.ngay_sinh))}${o('Giới tính', chon('gioi', [['nam', 'Nam'], ['nu', 'Nữ']], h.gioi, { rong: 'Chưa chọn' }))}</div>
        <div><button type="button" class="nut" data-doi-mk>${icon('khoa')}Đổi mật khẩu</button></div></div>`,
      luu: async f => {
        const kq = await goi('toi/ho-so', f), moi = { anh: f.anh, gioi: f.gioi };
        Object.assign(App.me, moi); const u = App.meta?.users.find(u => u.id === App.me.id); if (u) Object.assign(u, moi);
        for (const x of $$('.toi .dd')) x.outerHTML = String(chuDau(h.ten, '', moi));
        App.toast(kq.loi.length ? 'Đã lưu. ' + kq.loi.join('. ') : 'Đã lưu thông tin');
        if (TT && ['nhan-su', 'ho-so-toi'].includes(App.hien)) App.lamMoi();
      },
    });
    $('[data-o-anh]', d).dataset.tt = ''; // avatar luôn ở kho của Trung tâm, kể cả khi mở trong dự án
    on(d, 'change', '[name=gioi]', s => { const g = $('[data-o-anh]', d); $('template', g).innerHTML = mac(s.value); if (!$('[name=anh]', g).value) $('[data-xem]', g).innerHTML = mac(s.value); });
    on(d, 'click', '[data-doi-mk]', () => App.doiMatKhau(h.mk_it));
  };
})();
