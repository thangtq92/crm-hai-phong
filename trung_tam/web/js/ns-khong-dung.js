'use strict';
/* Ca làm việc > Nhắc khi lâu không thao tác, và Hộp thư gửi email của Nhân sự. Dữ liệu: trung_tam/ns_khong_dung.py, gui_thu.py */
(() => {
  const API = '/tt/api/ns/cong/', THU = { gui: ['Đã gửi', 'tot'], cho: ['Đang gửi', 'dang'], hong: ['Không gửi được', 'xau'], khong: ['Chưa có email', 'an-tt'], chua: ['Chưa khai hộp thư', 'an-tt'], '': ['–', ''] };
  const lau = p => p < 60 ? `${p} phút` : `${Math.floor(p / 60)} giờ${p % 60 ? ` ${p % 60} phút` : ''}`;

  /* ---------- Hộp thư ---------- */
  const oMk = () => o('Mật khẩu của bạn', html`<input type="password" name="mat_khau" autocomplete="current-password" maxlength="200" required>`, { bat: true, goi: 'Mật khẩu đăng nhập CRM, nhập lại để chắc là bạn' });
  const khaiThu = (T, xong) => {
    const gmail = !T.co || T.may === 'smtp.gmail.com';
    const d = App.modal({
      tieuDe: 'Hộp thư gửi email', nut: 'Kiểm tra và lưu',
      than: html`<p class="mo">Dùng một hộp thư của công ty. Thư nhắc gửi từ địa chỉ này, ký tên Bộ phận Nhân sự.</p>
        <div class="luoi">${o('Loại hộp thư', html`<select name="loai"><option value="g">Gmail, Google Workspace</option><option value="k" ${gmail ? '' : 'selected'}>Hộp thư khác</option></select>`)}${o('Tên người gửi', html`<input name="ten" value="${T.ten || 'Bộ phận Nhân sự'}" maxlength="60">`, { bat: true })}</div>
        <div class="luoi" data-khac ${gmail ? 'hidden' : ''}>${o('Máy chủ gửi thư (SMTP)', html`<input name="may" value="${T.may || 'smtp.gmail.com'}" autocomplete="off" spellcheck="false">`)}${o('Cổng', html`<select name="cong"><option value="465">465</option><option value="587" ${T.cong === 587 ? 'selected' : ''}>587</option></select>`)}</div>
        ${o('Địa chỉ email', html`<input name="dia_chi" type="email" value="${T.dia_chi}" autocomplete="off" spellcheck="false">`, { bat: true })}
        ${o('Mật khẩu ứng dụng', html`<input name="mk" type="password" autocomplete="new-password" placeholder="${T.co ? 'Để trống nếu giữ mật khẩu cũ' : ''}">`, { goi: 'Không phải mật khẩu đăng nhập' })}
        <details data-gm ${gmail ? '' : 'hidden'} class="nk-cach"><summary>Lấy mật khẩu ứng dụng của Gmail</summary><ol><li>Đăng nhập hộp thư đó, vào <a href="https://myaccount.google.com/apppasswords" target="_blank" rel="noopener">trang Mật khẩu ứng dụng của Google</a>. Hộp thư phải bật Xác minh 2 bước trước.</li><li>Gõ tên “CRM”, bấm Tạo.</li><li>Chép 16 ký tự Google đưa ra, dán vào ô trên.</li></ol></details>${oMk()}`,
      luu: async f => { const g = f.loai === 'g'; await api.post('/tt/api/thu/luu', { may: g ? 'smtp.gmail.com' : f.may, cong: g ? 465 : +f.cong, dia_chi: f.dia_chi, ten: f.ten, mk: f.mk || '', mat_khau: f.mat_khau }); App.toast('Đã nối hộp thư'); xong(); },
    });
    on(d, 'change', '[name=loai]', s => { const g = s.value === 'g'; $('[data-khac]', d).hidden = g; $('[data-gm]', d).hidden = !g; });
  };

  /* ---------- Nhắc gần đây ---------- */
  const veLichSu = async (h, trang = 1) => {
    const moi = soDong(), r = await api.get('/tt/api/ns/kd/lich-su', { trang, moi });
    ve(h, r.tong ? html`${phanTrang({ tong: r.tong, trang, moi })}<div class="bang"><table><thead><tr><th>Nhân viên</th><th>Không thao tác từ</th><th>Nhắc lúc</th><th>Làm lại lúc</th><th>Email</th></tr></thead><tbody>${r.ds.map(k => html`<tr><td class="dau-the">${k.ten}</td><td class="so" data-nhan="Không thao tác từ">${k.tu.slice(11, 16)} <small class="mo">${fmt.ngayNgan(k.ngay)}</small></td><td class="so" data-nhan="Nhắc lúc">${k.luc.slice(11, 16)}<small class="mo"> sau ${lau(k.phut)}</small></td><td class="so" data-nhan="Làm lại lúc">${k.lai ? k.lai.slice(11, 16) : '–'}</td><td data-nhan="Email"><span class="tt ${THU[k.thu][1]}">${THU[k.thu][0]}</span></td></tr>`)}</tbody></table></div>` : html`<p class="mo">Chưa nhắc ai trong 30 ngày qua.</p>`);
  };

  NS.veKhongDung = (h, D) => {
    const luu = (o_, bao) => App.lam(null, async () => { const m = { bat: D.kd_bat, phut: D.kd_phut, thu: D.kd_thu, ...o_ }; await api.post(API + 'cai-dat', { viec: 'khong_dung', ...m }); D.kd_bat = m.bat; D.kd_phut = m.phut; D.kd_thu = m.thu; NS.bo?.(); }, bao);
    const lai = async () => { const r = await api.get(API + 'cai-dat'); D.thu = r.thu; D.thieu_email = r.thieu_email; veLai(); };
    const veLai = () => {
      const T = D.thu, thieu = D.thieu_email;
      ve(h, html`<div class="khoi-dau"><h2>Nhắc khi lâu không thao tác</h2></div>
        <label class="cong-tac"><input type="checkbox" name="kd_bat" ${D.kd_bat ? 'checked' : ''}><span>Nhắc người đang trong ca mà không động tới CRM<small class="mo">Tính từ lúc bấm Bắt đầu, liên tục không bấm, không gõ gì trên CRM. Không tính giờ nghỉ trưa, lúc Tạm dừng, ngày lễ, buổi có đơn nghỉ hoặc làm ngoài. Chỉ nhắc, không trừ công hay lương</small></span></label>
        <div class="nx-cai"><label for="kd-phut">Nhắc sau</label><input type="number" id="kd-phut" name="kd_phut" inputmode="numeric" min="15" max="240" value="${D.kd_phut}"><span>phút</span></div>
        <label class="cong-tac tt-cach"><input type="checkbox" name="kd_thu" ${D.kd_thu ? 'checked' : ''}><span>Gửi thêm email từ Bộ phận Nhân sự<small class="mo">Gửi cùng lúc với chuông, tới email ghi trong hồ sơ nhân viên</small></span></label>
        ${D.kd_thu && !T.co ? html`<p class="nhac vang">${icon('canh')}<span>Chưa có hộp thư để gửi nên hiện chỉ báo chuông. ${D.chu ? '' : 'Chủ hệ thống khai hộp thư ở đây.'}</span></p>` : ''}
        ${D.kd_thu && thieu.length ? html`<p class="nhac vang">${icon('canh')}<span>${thieu.length} người chưa có email trong hồ sơ: ${thieu.slice(0, 8).join(', ')}${thieu.length > 8 ? '…' : '.'} <a href="#nhan-vien">Mở Nhân viên để điền</a></span></p>` : ''}
        ${T.loi ? html`<p class="nhac do">${icon('canh')}<span>Lần gửi gần nhất bị lỗi: ${T.loi}</span></p>` : ''}
        ${T.co ? html`<p>Gửi từ <b>${T.ten}</b>, ${T.dia_chi}${T.luc ? html`<small class="mo">, lần gần nhất ${T.luc.slice(11, 16)} ${fmt.ngayNgan(T.luc)}</small>` : ''}</p>` : ''}
        ${D.chu ? html`<div class="nhom-nut tt-cach"><button type="button" class="nut ${T.co ? '' : 'chinh'}" data-khai>${T.co ? 'Đổi hộp thư' : 'Khai hộp thư gửi'}</button>${T.co ? html`<button type="button" class="nut" data-thu>Gửi thư thử</button><button type="button" class="nut" data-bo>Bỏ hộp thư</button>` : ''}</div>` : ''}
        <h3 class="nc-h3 tt-cach">Đã nhắc gần đây</h3><div data-ls><p class="mo">Đang tải</p></div>`);
      veLichSu($('[data-ls]', h)).catch(e => ve($('[data-ls]', h), html`<p class="mo">${e.message}</p>`));
    };
    veLai();
    on(h, 'change', '[name=kd_bat]', async i => { const bat = i.checked; if (!await luu({ bat }, bat ? 'Đã bật nhắc' : 'Đã tắt nhắc')) i.checked = !bat; });
    on(h, 'change', '[name=kd_thu]', async i => { const thu = i.checked; if (await luu({ thu }, thu ? 'Sẽ gửi thêm email' : 'Chỉ báo chuông')) veLai(); else i.checked = !thu; });
    on(h, 'change', '[name=kd_phut]', async i => { if (!await luu({ phut: i.value === '' ? 0 : +i.value }, 'Đã lưu')) i.value = D.kd_phut; });
    on(h, 'click', '[data-khai]', () => khaiThu(D.thu, lai));
    on(h, 'click', '[data-thu]', async b => { await App.lam(b, () => api.post('/tt/api/thu/thu', {}), `Đã gửi thư thử tới ${D.thu.dia_chi}`); lai(); });
    on(h, 'click', '[data-bo]', () => App.modal({ tieuDe: 'Bỏ hộp thư gửi?', rong: 'nho', nut: 'Bỏ hộp thư', than: html`<p>CRM quên mật khẩu ứng dụng và chỉ còn nhắc bằng chuông.</p>${oMk()}`, luu: async f => { await api.post('/tt/api/thu/bo', { mat_khau: f.mat_khau }); App.toast('Đã bỏ hộp thư'); lai(); } }));
    on(h, 'click', '[data-ls] [data-trang]', b => App.lam(b, () => veLichSu($('[data-ls]', h), +b.dataset.trang))); on(h, 'change', '[data-ls] [name=moi]', () => veLichSu($('[data-ls]', h)));
  };
})();
