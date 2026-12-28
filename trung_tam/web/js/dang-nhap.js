'use strict';
/* Cổng đăng nhập: cảnh cảng biển phủ kín (canh-cang-3d.js), dòng việc của công ty và tấm biểu mẫu nổi bên trên. Trang công khai nên không để tên dự án hay số liệu ở đây.
   Chạy trên nền nhỏ vao.js, không có core.js: cần thêm hàm nào thì thêm ở vao.js */
const DONG_VIEC = [['loa', 'Quảng cáo'], ['chat', 'Tin nhắn'], ['don', 'Đơn hàng'], ['xe', 'Giao hàng'], ['lap', 'Chăm lại']];

/* Cảnh 3D tải riêng cho trang này; máy không vẽ được hoặc mất kết nối đồ họa thì mới tải cảnh phẳng canh-cang.js */
const duaCanh = async khung => {
  const thay = () => { const cu = $('.dn-canh', khung), moi = cu.cloneNode(); cu.replaceWith(moi); return moi; };
  const phang = async () => { try { await taiJs('/tt/js/canh-cang.js'); if (khung.isConnected) canhCang(thay()); } catch (e) { window.baoLoi?.(e); } };
  khung.addEventListener('mat-3d', () => { phang(); }, { once: true });
  try { await taiJs('/tt/js/canh-cang-3d.js'); if (!khung.isConnected || canhCang3D($('.dn-canh', khung), khung)) return; } catch (e) { window.baoLoi?.(e); }
  phang();
};

App.dangNhap = async () => {
  const me = await api.get('/tt/api/toi').catch(e => ({ loi: e.message })); if (me.cong_ty) CTY = me.cong_ty;
  if (me.user && !App.vuaVao()) return App.vao();
  const cong = t => {
    ve($('#app'), html`<main class="dn"><canvas class="dn-canh" aria-hidden="true"></canvas><img class="dn-logo" src="/tt/img/logo-trang.png" alt="Hải Phong Global" width="512" height="137">
      <div class="dn-chao"><p>${me.khach ? 'Hiểu từng khách,' : 'Kiến tạo hệ thống,'}<b>${me.khach ? 'chăm lại đúng lúc' : 'đồng hành tăng trưởng'}</b></p><span>Từ quảng cáo đầu tiên tới lần mua lại, mọi dự án của ${CTY} chạy trên một dòng chảy.</span></div>
      <ol class="dn-dong">${DONG_VIEC.map(([i, ten]) => html`<li><i>${icon(i)}</i><b>${ten}</b></li>`)}</ol>
      <div class="dn-tam">${t}</div></main>`);
    duaCanh($('.dn'));
  };
  if (me.user) { cong(html`<section class="dn-hop"><h1>Chưa mở được</h1><p class="mo">Bạn đã đăng nhập, nhưng trình duyệt chưa đưa phiên cho máy chủ.</p><button class="nut chinh to" id="lai">Mở CRM</button></section>`); return $('#lai').addEventListener('click', App.vao); }
  if (me.loi) { cong(html`<section class="dn-hop"><h1>Chưa kết nối được</h1><p class="mo">${me.loi}</p><button class="nut chinh to" id="lai">Thử lại</button></section>`); return $('#lai').addEventListener('click', App.dangNhap); }
  const cai = me.can_cai;
  /* Bản của khách thuê: chủ công ty mở link kích hoạt được gửi. Mã nằm sau dấu # nên không vào nhật ký máy chủ */
  const link = me.khach ? (location.hash.match(/^#kich-hoat=([\w-]{20,80})$/) || [])[1] : '';
  if (cai && me.khach && !link) return cong(html`<section class="dn-hop"><h1>Chưa kích hoạt</h1><p class="mo">Mở link kích hoạt mà đơn vị cung cấp phần mềm đã gửi cho chủ công ty để đặt mật khẩu.</p></section>`);
  if (cai && !me.khach && !me.tai_may_chu) return cong(html`<section class="dn-hop"><h1>Chưa có tài khoản</h1><p class="mo">Hãy mở http://localhost trên máy chủ để tạo tài khoản Chủ hệ thống trước.</p></section>`);
  const oNhap = (ten, nhan, thuoc, goi, sau = '') => html`<div class="dn-o"><label for="dn-${ten}">${nhan}</label><div><input id="dn-${ten}" name="${ten}" ${thuoc} ${goi ? html`aria-describedby="dn-${ten}-goi"` : ''}>${sau}</div>${goi ? html`<small id="dn-${ten}-goi">${goi}</small>` : ''}</div>`;
  const gio = new Date().getHours(), chao = gio < 11 ? 'Chào buổi sáng' : gio < 14 ? 'Chào buổi trưa' : gio < 18 ? 'Chào buổi chiều' : 'Chào buổi tối';
  cong(html`<form class="dn-hop" novalidate><p class="dn-ngay">${icon('lich')}${thuNgay(homNay())}</p><h1>${cai ? me.khach ? 'Kích hoạt CRM' : 'Tạo tài khoản đầu tiên' : QT ? 'Đăng nhập Quản trị' : chao}</h1><p class="mo">${cai ? `${me.khach ? 'Bạn là chủ công ty, có toàn quyền' : 'Đây là tài khoản Chủ hệ thống'}. Tự đặt mật khẩu và giữ kín.` : QT ? 'Dành cho quản lý và nhân sự.' : 'Đăng nhập một lần, dùng cho mọi dự án của bạn.'}</p>
    ${cai ? oNhap('ten', 'Tên của bạn', html`autocomplete="name"`) : ''}
    ${oNhap('ten_dang_nhap', cai ? 'Tên đăng nhập' : 'Email hoặc số điện thoại', html`autocomplete="username" autocapitalize="none" spellcheck="false"`, cai ? 'Email hoặc số điện thoại' : '')}
    ${oNhap('mat_khau', 'Mật khẩu', html`type="password" autocomplete="${cai ? 'new-password' : 'current-password'}"`, cai ? 'Ít nhất 10 ký tự' : '', html`<button type="button" class="dn-mat" aria-pressed="false" aria-label="Hiện mật khẩu"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M2.500 12S6 5.500 12 5.500 21.500 12 21.500 12 18 18.500 12 18.500 2.500 12 2.500 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6"/><path class="gach" d="M4 4l16 16"/></svg></button>`)}
    <p class="dn-hoa" hidden>${icon('canh')}Đang bật Caps Lock</p><p class="dn-loi" role="alert" hidden></p>
    <button class="nut chinh to">${cai ? 'Tạo tài khoản' : 'Đăng nhập'}</button>${cai ? '' : html`<p class="dn-quen">Quên mật khẩu? Nhờ quản trị nhân sự đặt lại giúp bạn.</p>`}</form>`);
  const f = $('.dn-hop'), mk = f.mat_khau, loi = $('.dn-loi', f), mat = $('.dn-mat', f), gui = $('.nut.chinh', f);
  const bao = (s, o_) => { loi.textContent = s; loi.hidden = !s; $$('input', f).forEach(x => x.toggleAttribute('aria-invalid', x === o_)); o_?.focus(); };
  if (matchMedia('(pointer: fine)').matches) $('input', f).focus(); /* điện thoại: để yên, khỏi bật bàn phím che mất trang */
  mat.addEventListener('click', () => { const hien = mk.type === 'password'; mk.type = hien ? 'text' : 'password'; mat.setAttribute('aria-pressed', hien); mat.setAttribute('aria-label', hien ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'); mk.focus(); });
  for (const k of ['keydown', 'keyup']) mk.addEventListener(k, e => { $('.dn-hoa', f).hidden = !e.getModifierState?.('CapsLock'); });
  mk.addEventListener('blur', () => { $('.dn-hoa', f).hidden = true; });
  f.addEventListener('input', () => { if (!loi.hidden) bao(''); });
  f.addEventListener('submit', async e => {
    e.preventDefault();
    if (gui.disabled) return;
    const thieu = $$('input', f).find(x => !x.value.trim());
    if (thieu) return bao(`Bạn chưa nhập ${$(`label[for="${thieu.id}"]`, f).textContent.toLowerCase()}`, thieu);
    const chu = gui.textContent; bao(''); gui.disabled = true; gui.textContent = cai ? me.khach ? 'Đang chuẩn bị phần mềm, chờ khoảng nửa phút…' : 'Đang tạo…' : 'Đang đăng nhập…';
    mk.type = 'password'; mat.setAttribute('aria-pressed', false); mat.setAttribute('aria-label', 'Hiện mật khẩu');
    try {
      /* Kích hoạt có làm luôn dự án đầu tiên nên chờ lâu hơn bình thường; xong thì vào thẳng dự án đó */
      const r = await api.post(cai ? '/tt/api/cai' : '/tt/api/vao', cai && link ? { ...App.form(f), link } : App.form(f), cai && me.khach ? { signal: AbortSignal.timeout(120000) } : {});
      if (r?.vao) return location.replace(r.vao);
      if (cai && me.khach) return location.replace('/admin#du-an');
      if (!location.hash.includes('?')) history.replaceState(null, '', location.pathname + location.search); /* bỏ màn quản trị còn sót từ lần trước */
      App.vao(); return;
    } catch (e2) { window.baoLoi?.(e2); if (f.isConnected) { bao(e2.message, cai ? null : mk); mk.select(); } else App.toast(e2.message, 'loi'); }
    gui.disabled = false; gui.textContent = chu;
  });
};
App.dangNhap();
