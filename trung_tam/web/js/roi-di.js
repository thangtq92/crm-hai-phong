'use strict';
/* Cài đặt hệ thống, mục Tải dữ liệu: chủ công ty nhận trọn khách, đơn, việc, sản phẩm dạng bảng Excel. Máy chủ: goi_roi_di.py */
(() => {
  const D = '/tt/api/roi-di';
  const byte = n => n >= 2 ** 20 ? `${(n / 2 ** 20).toFixed(1).replace('.', ',')} MB` : `${fmt.so(Math.max(1, Math.ceil(n / 1024)))} KB`;
  App.goiRoiDi = async (el, _D, { dong }) => {
    let S, hen = 0, tuTai = false;
    const duong = () => `${D}/tai?ma=${encodeURIComponent(S.goi.ma)}`;
    const taiVe = () => { const a = document.createElement('a'); a.href = duong(); a.download = ''; document.body.append(a); a.click(); a.remove(); setTimeout(() => lay().catch(() => { }), 1500); };
    const nutTao = chu => html`<button type="button" class="nut ${S.goi?.byte ? '' : 'chinh'}" data-tao ${S.dang || !S.con_luot ? 'disabled' : ''}>${icon('tai')}${chu}</button>`;
    const phanGoi = g => g.dang ? html`<p class="ch-mo" role="status">Đang gom dữ liệu${g.bang.length ? `, đã xong ${g.bang.map(b => b.noi).join(', ')}` : ''}. Xong thì tệp tự tải về máy này. Bạn vẫn dùng CRM bình thường.</p>`
      : g.loi ? html`<div class="nhac do" role="alert">${icon('canh')}<span>${g.loi}</span></div>`
        : html`${g.thieu.length ? html`<div class="nhac do" role="alert">${icon('canh')}<span>Gói này còn thiếu dữ liệu của ${g.thieu.join(', ')}. Hãy báo đơn vị cung cấp phần mềm rồi tạo lại.</span></div>` : ''}
          ${dong(`Gói tạo lúc ${fmt.gio(g.luc)}`, `${byte(g.byte)}. Tải được tới ${fmt.gio(g.het)}, còn ${g.con_tai} lần`, g.con_tai ? html`<a class="nut chinh" href="${duong()}" download data-tai>${icon('tai')}Tải về máy</a>` : '')}
          ${g.bang.map(b => dong(b.noi, b.trang.map(([t, n]) => `${t}: ${n == null ? 'chưa có số' : fmt.so(n)}`).join(' · '), ''))}`;
    const veLai = () => {
      ve($('[data-goi]', el), html`<h2>Tải trọn dữ liệu công ty</h2><p class="mo ch-mo">Một tệp .zip, mỗi dự án một bảng Excel gồm khách hàng, đơn hàng, món trong đơn, việc, sản phẩm. Dữ liệu trong CRM giữ nguyên.</p>
        ${dong('Nhận dữ liệu', !S.con_luot ? `Đã tạo đủ ${S.moi_ngay} gói trong 24 giờ qua` : S.dang && !S.goi ? 'Đang có một gói được tạo ở máy khác' : 'Cần gõ lại mật khẩu của bạn', nutTao(S.goi && !S.goi.dang ? 'Tạo gói mới' : 'Tải trọn dữ liệu'))}${S.goi ? phanGoi(S.goi) : ''}`);
      clearTimeout(hen); if (S.dang) hen = setTimeout(() => el.isConnected && lay().catch(() => veLai()), 2000); /* rời màn thì thôi hỏi */
    };
    const lay = async () => { S = await api.get(D); veLai(); if (tuTai && S.goi && !S.goi.dang) { tuTai = false; if (S.goi.byte) { taiVe(); App.toast(S.goi.thieu.length ? 'Đã tạo gói nhưng còn thiếu dự án' : 'Đã xong, tệp đang tải về máy', S.goi.thieu.length ? 'loi' : undefined); } } };
    ve(el, html`<section class="khoi" data-goi></section>
      <section class="khoi"><h2>Cần biết</h2>${dong('Không có trong gói', 'Mật khẩu, khóa kết nối, tin nhắn, ảnh và hồ sơ nhân sự', '')}${dong('Giữ tệp cẩn thận', 'Trong tệp có tên, số điện thoại khách. Mọi Chủ của công ty nhận được chuông mỗi lần tạo gói', '')}</section>`);
    on(el, 'click', '[data-tao]', () => App.modal({ tieuDe: 'Tải trọn dữ liệu', huongDan: 'cai-dat-ht.dl', rong: 'nho', nut: 'Tạo và tải', than: html`<p>CRM gom dữ liệu mọi dự án thành một tệp rồi tải về máy này. Tệp giữ ${S.phut} phút rồi tự xóa khỏi máy chủ.</p>
        ${o('Mật khẩu của bạn', html`<input type="password" name="mat_khau" autocomplete="current-password" maxlength="200" required>`, { bat: true, goi: 'Nhập lại để chắc là bạn' })}`,
      luu: async f => { S = await api.post(D + '/tao', { mat_khau: f.mat_khau }); tuTai = true; veLai(); } }));
    on(el, 'click', '[data-tai]', () => setTimeout(() => lay().catch(() => { }), 1500));
    await lay();
  };
})();
