'use strict';
/* Cổng đăng nhập: PC chia đôi cảnh biển và biểu mẫu, điện thoại cảnh ở trên. Cảnh vẽ bằng SVG theo đúng hình trong logo: tia nắng trên mặt sóng */
const canhBien = () => {
  const X = 560, Y = 560, xy = (r, g) => `${(X + r * Math.cos(g)).toFixed(1)} ${(Y - r * Math.sin(g)).toFixed(1)}`;
  const tia = Array.from({ length: 9 }, (_, i) => { const g = Math.PI * (.045 + i * .11375), h = .021; return `M${xy(96, g - h * .7)}L${xy(470, g - h)}A14 14 0 0 0 ${xy(470, g + h)}L${xy(96, g + h * .7)}Z`; }).join('');
  /* Mỗi lớp sóng dài hơn khung đúng một nhịp, trôi hết một nhịp là khớp lại chỗ cũ */
  const song = (y, cao, nhip) => { let d = `M${-nhip} ${y}`; for (let x = -nhip; x < 900 + nhip; x += nhip) d += `c${nhip / 4} ${-cao} ${nhip / 4} ${-cao} ${nhip / 2} 0s${nhip / 4} ${cao} ${nhip / 2} 0`; return d; };
  const LOP = [[566, 9, 300, 'a'], [622, 14, 450, 'b'], [698, 18, 450, 'a'], [796, 22, 600, 'b'], [910, 24, 600, 'a']];
  return html`<svg class="dn-canh" viewBox="0 0 900 1000" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
    <defs><linearGradient id="dn-troi" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c2342"/><stop offset=".56" stop-color="#2a5a94"/></linearGradient>
      <radialGradient id="dn-quang" gradientUnits="userSpaceOnUse" cx="${X}" cy="${Y}" r="520"><stop offset="0" stop-color="#ffeec4" stop-opacity=".95"/><stop offset=".14" stop-color="#fbdc9a" stop-opacity=".5"/><stop offset=".45" stop-color="#8fb0d8" stop-opacity=".2"/><stop offset="1" stop-color="#5f8cc4" stop-opacity="0"/></radialGradient>
      <radialGradient id="dn-tia" gradientUnits="userSpaceOnUse" cx="${X}" cy="${Y}" r="484"><stop offset=".2" stop-color="#f8dfa4"/><stop offset=".55" stop-color="#d9b15c" stop-opacity=".85"/><stop offset="1" stop-color="#c9a961" stop-opacity="0"/></radialGradient></defs>
    <path fill="url(#dn-troi)" d="M0 0h900v1000H0z"/><path fill="url(#dn-quang)" d="M0 0h900v1000H0z"/><path class="dn-tia" fill="url(#dn-tia)" d="${tia}"/>
    ${LOP.map(([y, cao, nhip, k], i) => html`<g class="dn-song ${k} n${nhip}"><path class="dn-nuoc${i}" d="${song(y, cao, nhip)}V1000H${-nhip}Z"/><path class="dn-bot${i}" d="${song(y, cao, nhip)}"/></g>`)}</svg>`;
};

App.dangNhap = async () => {
  $$('dialog').forEach(d => d.remove());
  const me = await api.get('/tt/api/toi').catch(e => ({ loi: e.message })); if (me.cong_ty) CTY = me.cong_ty;
  if (me.user) return App.mo();
  const cong = t => ve($('#app'), html`<main class="dn"><div class="dn-trai">${canhBien()}<img class="dn-logo" src="/tt/img/logo-trang.png" alt="Hải Phong Global" width="512" height="137">
      <div class="dn-loi-chao"><p>Kiến tạo hệ thống,<br>đồng hành tăng trưởng</p><span>Khách hàng, đơn hàng, quảng cáo và nhân sự của mọi dự án ở cùng một nơi.</span></div></div>
    <div class="dn-phai">${t}<p class="dn-chan">Hệ thống nội bộ của ${CTY}</p></div></main>`);
  if (me.loi) { cong(html`<section class="dn-hop"><h1>Chưa kết nối được</h1><p class="mo">${me.loi}</p><button class="nut chinh to" id="lai">Thử lại</button></section>`); return $('#lai').addEventListener('click', App.mo); }
  const cai = me.can_cai;
  if (cai && !me.tai_may_chu) return cong(html`<section class="dn-hop"><h1>Chưa có tài khoản</h1><p class="mo">Hãy mở http://localhost trên máy chủ để tạo tài khoản Chủ hệ thống trước.</p></section>`);
  const oNhap = (ten, nhan, thuoc, goi, sau = '') => html`<div class="dn-o"><label for="dn-${ten}">${nhan}</label><div><input id="dn-${ten}" name="${ten}" ${thuoc} ${goi ? html`aria-describedby="dn-${ten}-goi"` : ''}>${sau}</div>${goi ? html`<small id="dn-${ten}-goi">${goi}</small>` : ''}</div>`;
  cong(html`<form class="dn-hop" novalidate><h1>${cai ? 'Tạo tài khoản đầu tiên' : QT ? 'Đăng nhập Quản trị' : 'Đăng nhập'}</h1><p class="mo">${cai ? 'Đây là tài khoản Chủ hệ thống. Bạn tự đặt mật khẩu và giữ kín.' : QT ? 'Dành cho quản lý và nhân sự.' : 'Một tài khoản, dùng cho mọi dự án của bạn.'}</p>
    ${cai ? oNhap('ten', 'Tên của bạn', html`autocomplete="name"`) : ''}
    ${oNhap('ten_dang_nhap', 'Tên đăng nhập', html`autocomplete="username" autocapitalize="none" spellcheck="false"`, cai ? 'Viết liền, không dấu' : '')}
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
    const chu = gui.textContent; bao(''); gui.disabled = true; gui.textContent = cai ? 'Đang tạo…' : 'Đang đăng nhập…';
    mk.type = 'password'; mat.setAttribute('aria-pressed', false); mat.setAttribute('aria-label', 'Hiện mật khẩu');
    try {
      await api.post(cai ? '/tt/api/cai' : '/tt/api/vao', App.form(f));
      if (!location.hash.includes('?')) history.replaceState(null, '', location.pathname + location.search); /* bỏ màn quản trị còn sót từ lần trước */
      await App.mo();
    } catch (e2) { window.baoLoi?.(e2); if (f.isConnected) { bao(e2.message, cai ? null : mk); mk.select(); } else App.toast(e2.message, 'loi'); }
    gui.disabled = false; gui.textContent = chu;
  });
};
