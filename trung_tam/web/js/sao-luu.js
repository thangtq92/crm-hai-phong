'use strict';
/* Cài đặt hệ thống, mục Sao lưu: nối Google Drive, khóa mở, lịch, và xóa dữ liệu mẫu. Máy chủ: api_sao_luu.py */
(() => {
  const byte = n => n >= 2 ** 30 ? (n / 2 ** 30).toFixed(1).replace('.', ',') + ' GB' : n >= 2 ** 20 ? fmt.so(Math.round(n / 2 ** 20)) + ' MB' : fmt.so(Math.ceil(n / 1024)) + ' KB';
  const nut = (viec, chu, kieu = '') => html`<button type="button" class="nut ${kieu}" data-sl="${viec}">${chu}</button>`;
  const the = (chu, kieu = '') => html`<span class="tt ${kieu}">${chu}</span>`;
  const ngoai = (duong, chu) => html`<a href="${duong}" target="_blank" rel="noopener noreferrer">${chu}</a>`;

  const oMk = () => o('Mật khẩu của bạn', html`<input type="password" name="mat_khau" autocomplete="current-password" maxlength="200" required>`, { bat: true, goi: 'Nhập lại để chắc là bạn' });
  const hoiMk = (tieuDe, chu, nut, lam) => App.modal({ tieuDe, huongDan: 'cai-dat-ht.sl', rong: 'nho', nut, than: html`<p>${chu}</p>${oMk()}`, luu: f => lam(f.mat_khau) });

  const khaiUngDung = (S, xong) => App.modal({
    tieuDe: 'Chuẩn bị nối Google Drive', huongDan: 'cai-dat-ht.sl', nut: 'Lưu và nối', than: html`<p>Chỉ làm một lần, khoảng 10 phút. Đăng nhập Google bằng tài khoản sẽ giữ bản sao lưu.</p>
      <ol class="sl-buoc"><li>Mở ${ngoai('https://console.cloud.google.com/projectcreate', 'Google Cloud')}, tạo một dự án, đặt tên bất kỳ.</li>
      <li>Mở ${ngoai('https://console.cloud.google.com/apis/library/drive.googleapis.com', 'Google Drive API')}, bấm <b>Enable</b>.</li>
      <li>Mở ${ngoai('https://console.cloud.google.com/auth/overview', 'Google Auth Platform')}, bấm <b>Get started</b>, điền tên và email, chọn <b>External</b>. Xong vào <b>Audience</b>, bấm <b>Publish app</b>. Bỏ bước này thì cứ 7 ngày phải nối lại.</li>
      <li>Vào <b>Clients</b>, bấm <b>Create client</b>, chọn <b>Web application</b>. Ở <b>Authorized redirect URIs</b> dán đúng địa chỉ này:<span class="sl-dia"><code>${S.ve}</code><button type="button" class="nut be" data-chep>Chép</button></span></li>
      <li>Bấm <b>Create</b>, rồi <b>Download JSON</b>. Chọn tệp vừa tải ở dưới.</li></ol>
      ${o('Tệp JSON của Google', html`<input type="file" name="tep" accept=".json,application/json">`, { goi: 'Tệp này là khóa riêng của bạn, đừng gửi cho ai. Lưu xong có thể xóa khỏi máy.' })}${oMk()}`,
    luu: async (f, d) => {
      const t = $('[name=tep]', d).files[0];
      if (!t) throw new Error('Chọn tệp JSON vừa tải về');
      if (t.size > 5000) throw new Error('Tệp chưa đúng. Chọn tệp JSON tải ở bước 5');
      xong(await api.post('/tt/api/sao-luu/ung-dung', { json: await t.text(), mat_khau: f.mat_khau }));
    },
    mo: d => on(d, 'click', '[data-chep]', b => App.lam(b, () => navigator.clipboard.writeText(S.ve), 'Đã chép')),
  });

  const taoKhoa = (S, xong) => App.modal({
    tieuDe: S.khoa ? 'Tạo khóa mở mới' : 'Tạo khóa mở bản sao', huongDan: 'cai-dat-ht.sl', rong: 'nho', nut: 'Tạo và tải khóa', than: html`<p>Bản sao được khóa lại trước khi gửi đi, nên người khác vào được Drive cũng không đọc được dữ liệu khách.</p>
      <p>Tệp khóa chỉ tải về <b>một lần</b>, CRM không giữ lại. Mất tệp hoặc quên mật khẩu thì không ai mở được bản sao, kể cả người làm phần mềm. Hãy cất tệp ở USB hoặc máy công ty, đừng để trong cùng Drive.</p>
      ${S.khoa ? html`<p class="nhac">Giữ cả khóa cũ: các bản đã gửi trước đây vẫn phải mở bằng khóa cũ.</p>` : ''}
      <div class="luoi mot tt-cach">${o('Mật khẩu của khóa', html`<input type="password" name="mk_tep" autocomplete="new-password">`, { goi: 'Ít nhất 12 ký tự, khác mật khẩu đăng nhập' })}${o('Gõ lại mật khẩu', html`<input type="password" name="lai" autocomplete="new-password">`)}${oMk()}</div>`,
    luu: async f => {
      if (f.mk_tep.length < 12) throw new Error('Mật khẩu cần ít nhất 12 ký tự');
      if (f.mk_tep !== f.lai) throw new Error('Hai lần gõ chưa giống nhau');
      const r = await api.post('/tt/api/sao-luu/khoa', { mk_tep: f.mk_tep, mat_khau: f.mat_khau, doi: S.khoa });
      const u = URL.createObjectURL(new Blob([Uint8Array.from(atob(r.tep), c => c.charCodeAt(0))], { type: 'application/x-pkcs12' })), a = document.createElement('a');
      a.href = u; a.download = r.ten; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 10000);
      xong();
    },
  });

  const xoaMau = (r, xong) => App.modal({
    tieuDe: `Xóa dữ liệu mẫu của ${r.ten}`, huongDan: 'cai-dat-ht.sl', rong: 'nho', nut: 'Xóa dữ liệu mẫu', than: html`<p>Sẽ xóa hẳn ${r.hang_muc != null ? html`<b>${fmt.so(r.hang_muc)}</b> hạng mục và <b>${fmt.so(r.nv)}</b> người giả` : html`<b>${fmt.so(r.khach)}</b> khách, <b>${fmt.so(r.don)}</b> đơn, <b>${fmt.so(r.nv)}</b> nhân viên và <b>${fmt.so(r.phieu)}</b> phiếu chấm giả`}, kể cả phần bạn đã sửa trên đó.${r.giu_khach ? ` Giữ lại ${fmt.so(r.giu_khach)} khách mẫu đã được sửa thành khách thật hoặc đã lên đơn, cùng các đơn đó.` : ''}</p>
      <p>${r.hang_muc != null ? 'Hạng mục bạn tự thêm giữ nguyên.' : r.that ? `${fmt.so(r.that)} khách thật giữ nguyên.` : r.giu_khach ? '' : 'Dự án này chưa có khách thật nào, xóa xong danh sách khách sẽ trống.'} Nhân viên mẫu đang có người thật đăng nhập thì được giữ lại. CRM sao lưu dự án trước khi xóa.</p>
      ${o('Gõ XÓA để xác nhận', html`<input name="go" autocomplete="off" autocapitalize="characters">`)}`,
    luu: async f => { await api.post('/tt/api/mau/xoa', { ma: r.ma, go: f.go }); App.toast(`Đã xóa dữ liệu mẫu của ${r.ten}`); xong(); },
    mo: d => $('footer .chinh', d).classList.add('nguy'),
  });

  App.saoLuu = async (el, D, { dong, mo, muc }) => {
    if (App.tuGoogle) { /* vừa từ Google quay về, khoi-dong.js cất */
      const g = App.tuGoogle; App.tuGoogle = null;
      if (g.code) await App.lam(null, () => api.post('/tt/api/sao-luu/xong', g), 'Đã nối Google Drive'); else App.toast('Bạn chưa đồng ý ở Google nên chưa nối được', 'loi');
    }
    let S, hen;
    const drive = () => {
      const du = S.email && S.khoa;
      return html`<h2>Google Drive</h2>
        ${S.loi ? html`<div class="nhac do" role="alert">${icon('canh')}<span>${S.loi}</span></div>` : ''}
        ${dong(S.email ? 'Đã nối' : 'Chưa nối', S.email || 'Bản sao đang nằm chung máy với dữ liệu. Mất máy chủ là mất cả hai', S.email ? html`${S.loi ? nut('noi', 'Kết nối lại', 'chinh') : the('Đang dùng', 'tot')}${nut('ngat', 'Ngắt', 'be')}` : S.ung_dung ? html`${nut('khai', 'Khai lại', 'be')}${nut('noi', 'Kết nối Google Drive', 'chinh')}` : nut('khai', 'Nối Google Drive', 'chinh'))}
        ${dong('Khóa mở bản sao', S.khoa ? 'Đã tạo. Cần tệp khóa và mật khẩu của bạn mới mở được bản trên Drive' : 'Chưa có khóa thì CRM chưa gửi, vì dữ liệu khách phải được khóa lại trước', nut('khoa', S.khoa ? 'Tạo khóa mới' : 'Tạo khóa', S.khoa ? 'be' : S.email ? 'chinh' : ''))}
        ${dong(S.luc ? `Gửi gần nhất ${fmt.gio(S.luc)}` : 'Chưa gửi lần nào', S.drive ? `Trên Drive đang có ${fmt.so(S.drive.so)} tệp, ${byte(S.drive.byte)}` : du ? 'Lần đầu gửi cả các bản cũ nên lâu hơn' : 'Nối Drive và tạo khóa xong là tự gửi mỗi đêm', html`${S.thu_muc && S.email ? ngoai('https://drive.google.com/drive/folders/' + S.thu_muc, 'Xem trên Drive') : ''}<button type="button" class="nut" data-sl="ngay" ${S.dang ? 'disabled' : ''}>${S.dang ? 'Đang sao lưu' : 'Sao lưu ngay'}</button>`)}`;
    };
    const veLai = () => {
      const k = $('[data-drive]', el); if (!k) return;
      ve(k, drive()); $('[data-may]', el).textContent = `${fmt.so(S.may.so)} bản, ${byte(S.may.byte)}. ${S.email && S.khoa ? 'Bản quá hạn chỉ bị xóa khi Drive đã nhận' : 'Chưa nối Drive thì chỉ nén lại, chưa dọn theo số ngày này'}`;
      clearTimeout(hen); if (S.dang) hen = setTimeout(() => el.isConnected && tai().catch(() => veLai()), 3000); // rời màn thì thôi hỏi
    };
    const tai = async () => { const truoc = S?.dang; S = await api.get('/tt/api/sao-luu'); if (truoc && !S.dang) App.toast(S.loi || 'Đã sao lưu xong', S.loi ? 'loi' : undefined); veLai(); };
    const K = D.sao;
    ve(el, html`<section class="khoi" data-drive></section>
      <section class="khoi">${dong('Sao lưu hằng ngày', 'Dữ liệu mọi dự án, Trung tâm, Nhân sự và ảnh', chon('sl_gio', D.chon.sl_gio.map(v => [v, `Từ ${v}:00`]), D.sl_gio, { nhan: 'Sao lưu hằng ngày' }))}
        ${dong('Giữ trên Google Drive', 'Thêm bản đầu mỗi tháng trong 12 tháng', muc(D, 'sl_drive', 'ngày'))}
        <div class="ch-dong"><div><b>Giữ trên máy chủ</b><small class="mo" data-may></small></div>${muc(D, 'sl_may', 'ngày')}</div>
        ${dong('Kiểm tra dữ liệu và bản sao', K.kiem ? `Lần gần nhất ${fmt.gio(K.kiem)}, ${K.so} nơi` : 'Chưa kiểm lần nào', the(!K.kiem ? 'Chưa có' : K.hong.length ? `${K.hong.length} nơi hỏng` : 'Đều tốt', !K.kiem ? '' : K.hong.length ? 'xau' : 'tot'))}</section>
      <section class="khoi" data-mau><h2>Dữ liệu mẫu</h2><p class="mo ch-mo">Đang đếm…</p></section>
      <section class="khoi">${dong('Sức khỏe máy chủ', 'Tốc độ, ổ đĩa, từng dự án', mo('#suc-khoe', 'Mở sức khỏe'))}${dong('Lịch sử Golive', 'Từng bản đã lên: cập nhật, lỗi đã sửa, chỗ cần lưu ý', mo('#suc-khoe?the=golive', 'Xem lịch sử'))}${dong('Nhật ký', 'Giữ mãi, không tự xóa', mo('#nhat-ky', 'Mở nhật ký'))}</section>`);
    await tai();
    let M = [];
    const taiMau = async () => {
      M = (await api.get('/tt/api/mau')).ds;
      const co = r => r.khach || r.nv || r.phieu;
      const k = $('[data-mau]', el); if (k) ve(k, html`<h2>Dữ liệu mẫu</h2><p class="mo ch-mo">Khách, đơn, nhân viên giả để tập dùng. Xóa trước khi chạy thật để báo cáo đúng.</p>
        ${M.map(r => dong(r.ten, r.loi || (co(r) && r.hang_muc != null ? `${fmt.so(r.hang_muc)} hạng mục, ${fmt.so(r.nv)} người mẫu` : co(r) ? `${fmt.so(r.khach)} khách, ${fmt.so(r.don)} đơn, ${fmt.so(r.nv)} nhân viên, ${fmt.so(r.phieu)} phiếu chấm` : 'Không có dữ liệu mẫu'), r.loi ? the('Chưa đọc được', 'xau') : co(r) ? html`<button type="button" class="nut" data-xoa-mau="${r.ma}">Xóa dữ liệu mẫu</button>` : the('Sạch', 'tot')))}`);
    };
    const VIEC = {
      khai: () => khaiUngDung(S, r => { location.href = r.url; }),
      noi: () => hoiMk('Kết nối Google Drive', 'Bấm Tiếp tục để sang Google chọn tài khoản giữ bản sao lưu.', 'Tiếp tục', async mk => { location.href = (await api.post('/tt/api/sao-luu/noi', { mat_khau: mk })).url; }),
      khoa: () => taoKhoa(S, () => { tai(); App.toast('Đã tạo khóa. Kiểm tra tệp vừa tải về'); }),
      ngay: b => App.lam(b, async () => { S = await api.post('/tt/api/sao-luu/ngay'); veLai(); }),
      ngat: () => hoiMk('Ngắt Google Drive?', 'CRM thôi gửi bản sao. Các bản đã có trên Drive vẫn giữ nguyên.', 'Ngắt', async mk => { S = await api.post('/tt/api/sao-luu/ngat', { mat_khau: mk }); veLai(); App.toast('Đã ngắt'); }),
    };
    on(el, 'click', '[data-sl]', b => VIEC[b.dataset.sl](b));
    on(el, 'click', '[data-xoa-mau]', b => xoaMau(M.find(r => r.ma === b.dataset.xoaMau), taiMau));
    taiMau().catch(e => { const k = $('[data-mau] .ch-mo', el); if (k) k.textContent = e.message; });
  };
})();
