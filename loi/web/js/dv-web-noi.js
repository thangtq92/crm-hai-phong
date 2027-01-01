'use strict';
/* Website: hộp Nối website, bỏ kết nối, bỏ theo dõi bài ở website cũ, chỉ Chủ hệ thống. Khóa chỉ gửi đi một lần lúc nối, máy chủ không bao giờ trả lại. */
(() => {
  const BUOC = [
    ['Tạo tài khoản WordPress riêng cho CRM', html`Vào trang quản trị WordPress, mở <b>Thành viên</b>, bấm <b>Thêm mới</b> (bản tiếng Anh: Users, Add New). Đặt tên dễ nhận, ví dụ <b>crm</b>. Ô <b>Vai trò</b> chọn <b>Biên tập viên</b> (Editor), hoặc <b>Tác giả</b> (Author) nếu CRM chỉ đăng bài của mình.`],
    ['Đăng nhập bằng tài khoản vừa tạo', html`Đăng xuất tài khoản quản trị, vào lại bằng tài khoản <b>crm</b>, rồi mở <b>Hồ sơ</b> (Profile).`],
    ['Tạo Mật khẩu ứng dụng', html`Kéo xuống gần cuối trang tới mục <b>Mật khẩu ứng dụng</b> (Application Passwords). Gõ tên <b>CRM</b> rồi bấm <b>Thêm mật khẩu ứng dụng mới</b>.`],
    ['Chép dãy chữ vừa hiện', html`WordPress hiện một dãy 24 chữ và số, chia sáu cụm, chỉ hiện một lần. Chép cả dãy rồi dán vào ô bên dưới. Đây không phải mật khẩu đăng nhập.`],
  ];
  Wb.moNoi = () => {
    const n = Wb.T().noi;
    App.modal({
      tieuDe: n.co ? 'Nối lại website' : 'Nối website', rong: 'wb-hop-noi', nut: 'Thử rồi lưu',
      than: html`<p class="nhac vang">${icon('khoa')}<span><b>Không dùng tài khoản quản trị.</b> Tài khoản riêng quyền Biên tập viên hoặc Tác giả chỉ đụng được vào bài viết. Lỡ lộ khóa thì xóa riêng tài khoản đó, website không sao.</span></p>
        <ol class="wb-buoc">${BUOC.map(([t, c], i) => html`<li><i>${i + 1}</i><div><b>${t}</b><p>${c}</p></div></li>`)}</ol>
        <details class="wb-gap"><summary>Không thấy mục Mật khẩu ứng dụng?${icon('xuong')}</summary><p class="mo">Website phải chạy bằng https. Nếu đã có https mà vẫn không thấy, thường là một plugin bảo mật đang tắt mục này. Nhờ Phòng Công nghệ bật lại.</p></details>
        <div class="luoi wb-o-noi">${o('Địa chỉ website', html`<input name="dia_chi" type="url" inputmode="url" maxlength="200" autocomplete="off" autocapitalize="none" spellcheck="false" placeholder="https://" value="${n.dia_chi || ''}">`, { bat: true, ca: true })}
          ${o('Tên đăng nhập WordPress', html`<input name="tai_khoan" maxlength="100" autocomplete="off" autocapitalize="none" spellcheck="false" placeholder="crm" value="${n.tai_khoan || ''}">`, { bat: true })}
          ${o('Mật khẩu ứng dụng', html`<input name="khoa" class="o-khoa" type="text" maxlength="100" autocomplete="off" autocapitalize="none" spellcheck="false" placeholder="Dán dãy 24 ký tự">`, { bat: true, goi: n.co ? 'Lần nào nối lại cũng phải dán, CRM không hiện khóa cũ' : '' })}
          <div class="ca">${App.oMk()}<small class="mo">Mật khẩu CRM của bạn, để chắc đúng là Chủ đang nối.</small></div></div>`,
      luu: async f => {
        const dc = f.dia_chi && !/^[a-z]+:\/\//i.test(f.dia_chi) ? 'https://' + f.dia_chi : f.dia_chi;
        if (!/^https:\/\/[^/\s]+\.[^/\s]+/i.test(dc || '')) throw new Error('Địa chỉ website phải bắt đầu bằng https://');
        if (!f.tai_khoan) throw new Error('Nhập tên đăng nhập WordPress');
        if (f.khoa.replace(/\s/g, '').length < 16) throw new Error('Mật khẩu ứng dụng có 24 ký tự. Dán lại cả dãy WordPress vừa hiện');
        if (!f.mat_khau) throw new Error('Nhập mật khẩu CRM của bạn để xác nhận');
        const r = await api.post(Wb.G + '/noi', { ...f, dia_chi: dc }); App.toast(r.chu || 'Đã nối website'); await App.lamMoi();
      },
    });
  };
  /* dich: { id } một bài, { trang } mọi bài của website cũ đó. cu: { dia_chi, so, chua_ro, hen } máy chủ đếm sẵn */
  Wb.boCu = async (dich, cu, sau) => {
    const mot = dich.id != null, web = Wb.mien(cu.dia_chi); let chu = '';
    const them = [cu.hen && `${mot ? 'Bài' : `${+cu.hen} bài`} đã hẹn giờ ở đó vẫn tự đăng, muốn dừng thì vào WordPress của website cũ.`, cu.chua_ro && `${mot ? 'Lệnh cuối' : `${+cu.chua_ro} bài có lệnh`} chưa rõ kết quả, nên website cũ có thể đã có bài mà CRM không biết.`].filter(Boolean).join(' ');
    if (await App.hoiMk(mot ? 'Bỏ theo dõi bài này ở website cũ?' : `Bỏ theo dõi ${cu.so} bài ở website cũ?`, { nut: 'Bỏ theo dõi', nguy: true, giaiThich: `Bài ở ${web} để nguyên, CRM không xóa, không sửa và không theo dõi nữa. Ở CRM, bài về chưa đưa lên để đưa lên website đang nối. ${them}` }, async mat_khau => { chu = (await api.post(Wb.G + '/bo-cu', { ...dich, mat_khau })).chu; })) { App.toast(chu, 'ok', { lau: 8000 }); await sau(); }
  };
  Wb.boNoi = async () => {
    let chu = ''; if (await App.hoiMk('Bỏ kết nối với website?', { nut: 'Bỏ kết nối', nguy: true, giaiThich: 'CRM xóa khóa đã lưu, không đưa bài lên và không đo được nữa. Bài đang có trên website vẫn giữ nguyên, bài đã hẹn giờ vẫn tự lên. Nên vào WordPress xóa luôn mật khẩu ứng dụng tên CRM.' }, async mat_khau => { chu = (await api.post(Wb.G + '/bo', { mat_khau })).chu; })) { App.toast(chu || 'Đã bỏ kết nối', 'ok', { lau: 8000 }); await App.lamMoi(); }
  };
})();
