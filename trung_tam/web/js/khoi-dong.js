'use strict';
/* Khung Trung tâm: đăng nhập, menu, điều hướng */
const MAN = ['chon', 'thong-bao', 'tong-quan', 'ban-do', 'cham-cong', 'don-tu', 'bang-cong', 'bang-luong', 'nhan-vien', 'ho-so-toi', 'phieu-luong', 'du-an', 'nhan-su', 'nhat-ky', 'so-loi', 'suc-khoe', 'gui-tb', 'cai-dat-ht'];
/* Hai khu dùng chung khung và chung màn: '/' là phần việc của chính mình, '/admin' là quản trị. Máy chủ chặn nhân viên thường ở /admin (may_chu.quan_tri) */
const QT = location.pathname === '/admin', QT_MAN = ['tong-quan', 'ban-do', 'don-tu', 'bang-cong', 'bang-luong', 'nhan-vien', 'cham-cong', 'du-an', 'nhan-su', 'gui-tb', 'cai-dat-ht', 'nhat-ky', 'so-loi', 'suc-khoe', 'thong-bao'], ND_MAN = ['chon', 'thong-bao', 'cham-cong', 'don-tu', 'bang-cong', 'ho-so-toi', 'phieu-luong'];
const NHOM = QT ? [['', ['tong-quan', 'ban-do']], ['Nhân sự', ['don-tu', 'bang-cong', 'bang-luong', 'nhan-vien', 'cham-cong']], ['Hệ thống', ['du-an', 'nhan-su', 'gui-tb', 'cai-dat-ht', 'suc-khoe', 'nhat-ky', 'so-loi']]]
  : [['', ['chon', 'thong-bao']], ['Nhân sự', ['cham-cong', 'don-tu', 'bang-cong', 'ho-so-toi', 'phieu-luong']]];
const VE = /^\/([a-z][a-z0-9-]{1,30})\/$/;
/* Dòng chữ dưới logo Hải Phong, cùng chỗ với tên dự án ở trong từng dự án */
const TEN_KHU = QT ? 'Quản trị' : 'Trang làm việc', HIEU = html`<div class="cong-hieu"><img class="cong-logo" src="/tt/img/logo-trang.png" alt="Hải Phong Global">${QT ? html`<b>${TEN_KHU}</b>` : ''}</div>`;
let CTY = 'Hải Phong', _luot = 0, _cua = null, _toi = '';
/* Có dự án thì màn đầu luôn là chọn dự án; chưa được gắn dự án nào mới vào màn quản trị */
const manDau = ds => QT ? ds[0] : (!_cua.ds.length && ds.find(i => !['chon', 'thong-bao'].includes(i))) || 'chon';
App.laQT = () => !!App.me && App.me.vai !== 'thanh_vien';
/* Màn thuộc khu đang mở. Người quản trị: bảng công cả công ty ở /admin; chưa có hồ sơ nhân viên thì khu làm việc không có chấm công, đơn từ */
const oKhu = id => App.duocVao(id) && (QT ? QT_MAN.includes(id) && (id !== 'cham-cong' || App.me.ns.hr)
  : ND_MAN.includes(id) && !(App.laQT() && (id === 'bang-cong' || ['cham-cong', 'don-tu'].includes(id) && !App.me.ns.nv_id)));
const manKhu = () => (QT ? QT_MAN : MAN).filter(oKhu);
/* Đường dẫn cũ hoặc nút trỏ tới màn của khu kia: trả địa chỉ đúng khu, không thì '' */
const khuKia = h => {
  const [id, qs] = h.replace(/^#/, '').split('?');
  if (!App.laQT() || !MAN.includes(id) || !App.duocVao(id)) return '';
  const caiCa = !QT && id === 'cham-cong' && App.me.ns.hr && /(^|&)tab=ca(&|$)/.test(qs || '');
  return oKhu(id) && !caiCa ? '' : (QT ? '/?o=1#' : '/admin#') + id + (qs ? '?' + qs : '');
};

App.la = (...v) => v.includes(App.me?.vai);
App.demViec = () => NS.dem();
App.duAnCuaToi = () => _cua.ds;

App.page('chon', {
  ten: 'Vào dự án', icon: 'phai',
  async render(el) {
    _cua = await api.get('/tt/api/cua-toi');
    ve(el, html`<div class="dau"><h1>Vào dự án</h1></div>${_cua.ds.length ? html`<div class="tt-luoi">${_cua.ds.map(d => html`<a class="tt-the" href="${d.duong}">${ttLogo(d)}<b>${d.ten}</b>${icon('phai')}</a>`)}</div>`
      : html`<div class="khoi">${trong('Bạn chưa được cấp dự án nào', App.la('chu') ? 'Mở Quản trị, Tài khoản, bấm tên mình rồi chọn vai trò ở từng dự án.' : 'Nhờ quản trị nhân sự cấp quyền, rồi tải lại trang.')}</div>`}`);
  },
});
const ttLogo = d => d.logo ? html`<span class="tt-logo"><img src="${d.logo}" alt="" loading="lazy"></span>` : html`<span class="tt-logo">${chuDau(d.ten)}</span>`;

App.dangNhap = async () => {
  $$('dialog').forEach(d => d.remove());
  const me = await api.get('/tt/api/toi').catch(e => ({ loi: e.message })); if (me.cong_ty) CTY = me.cong_ty;
  const cong = t => ve($('#app'), html`<main class="cong"><div>${HIEU}${t}</div></main>`);
  if (me.loi) { cong(html`<div class="cong-hop"><h1>Chưa kết nối được</h1><p class="mo">${me.loi}</p><button class="nut chinh" id="lai">Thử lại</button></div>`); return $('#lai').addEventListener('click', App.mo); }
  if (me.user) return App.mo();
  const cai = me.can_cai;
  if (cai && !me.tai_may_chu) return cong(html`<div class="cong-hop"><h1>CRM Hải Phong</h1><p>Phần mềm chưa có tài khoản. Hãy mở http://localhost trên máy chủ để tạo tài khoản Chủ hệ thống trước.</p></div>`);
  cong(html`<form class="cong-hop" novalidate><h1>${QT ? 'Đăng nhập' : 'CRM ' + CTY}</h1><p class="mo">${cai ? 'Tạo tài khoản Chủ hệ thống. Bạn tự đặt mật khẩu và giữ kín.' : 'Đăng nhập một lần, dùng cho mọi dự án của bạn.'}</p>
    ${cai ? o('Tên của bạn', html`<input name="ten" autocomplete="name">`) : ''}
    ${o('Tên đăng nhập', html`<input name="ten_dang_nhap" autocomplete="username" autocapitalize="none" spellcheck="false">`, { goi: cai ? 'Viết liền, không dấu' : '' })}
    ${o('Mật khẩu', html`<input name="mat_khau" type="password" autocomplete="${cai ? 'new-password' : 'current-password'}">`, { goi: cai ? 'Ít nhất 10 ký tự' : '' })}
    <button class="nut chinh to">${cai ? 'Tạo tài khoản' : 'Đăng nhập'}</button></form>`);
  const f = $('form'); $('input', f).focus();
  f.addEventListener('submit', async e => {
    e.preventDefault();
    await App.lam($('button', f), async () => { await api.post(cai ? '/tt/api/cai' : '/tt/api/vao', App.form(f)); if (!location.hash.includes('?')) history.replaceState(null, '', location.pathname + location.search); /* bỏ màn quản trị còn sót từ lần trước */ await App.mo(); });
  });
};

/* Hết phiên giữa chừng: đăng nhập lại ngay trên màn đang làm, chữ đang nhập vẫn còn */
App.hetPhien = () => {
  if (App.choDangNhap) return;
  App.choDangNhap = true;
  const cu = App.me; let xong = false;
  const d = App.modal({
    tieuDe: 'Đăng nhập lại', rong: 'nho', nut: 'Đăng nhập', than: html`<p class="mo">Phiên làm việc đã hết. Nội dung bạn đang nhập vẫn còn, đăng nhập xong hãy bấm lưu lại.</p><div class="luoi mot tt-cach">
      ${o('Tên đăng nhập', html`<input name="ten_dang_nhap" autocomplete="username" autocapitalize="none" value="${cu.ten_dang_nhap}">`)}${o('Mật khẩu', html`<input name="mat_khau" type="password" autocomplete="current-password">`)}</div>`,
    luu: async f => { App.me = null; try { await api.post('/tt/api/vao', f); } finally { App.me = cu; } const me = (await api.get('/tt/api/toi')).user; xong = true; App.choDangNhap = false; if (me.id !== cu.id) location.reload(); },
  });
  d.addEventListener('close', () => { App.choDangNhap = false; if (!xong) { App.me = null; App.dangNhap(); } });
};

App.doiMatKhau = () => App.modal({
  tieuDe: 'Đổi mật khẩu', rong: 'nho', nut: 'Đổi mật khẩu', than: html`<div class="luoi mot">${o('Mật khẩu hiện tại', html`<input type="password" name="cu" autocomplete="current-password">`)}
    ${o('Mật khẩu mới', html`<input type="password" name="moi" autocomplete="new-password">`, { goi: `Ít nhất ${App.me.mk_it} ký tự. Các máy khác đang vào sẽ bị đăng xuất` })}</div>`,
  luu: async d => { await api.post('/tt/api/doi-mk', d); App.toast('Đã đổi mật khẩu'); },
});

App.doiAvatar = () => {
  const me = App.me, mac = g => String(chuDau(me.ten, 'lon', { gioi: g })), d = App.modal({
    tieuDe: 'Avatar của tôi', rong: 'nho', than: html`${oAnh('anh', me.anh, new An(mac(me.gioi)))}<div class="tt-tren">${o('Giới tính', chon('gioi', [['nam', 'Nam'], ['nu', 'Nữ']], me.gioi, { rong: 'Chưa chọn' }))}</div>`,
    luu: async f => { const kq = await api.post('/tt/api/toi/anh', f); Object.assign(me, f); for (const x of $$('.toi .dd')) x.outerHTML = String(chuDau(me.ten, '', me)); App.toast(kq.loi.length ? 'Đã lưu. ' + kq.loi.join('. ') : 'Đã lưu avatar'); if (App.hien === 'nhan-su') App.lamMoi(); },
  });
  on(d, 'change', '[name=gioi]', s => { const h = $('[data-o-anh]', d); $('template', h).innerHTML = mac(s.value); if (!$('[name=anh]', h).value) $('[data-xem]', h).innerHTML = mac(s.value); });
};

App.mo = async () => {
  const q = new URLSearchParams(location.search), noi = q.get('ve') || '', vaiTro = q.get('toi') || '';
  try { const r = await api.get('/tt/api/toi'); App.me = r.user; if (r.cong_ty) CTY = r.cong_ty; } catch { App.me = null; }
  if (!App.me) return App.dangNhap();
  if (QT && !App.laQT()) return location.replace('/'); /* vừa đăng nhập ở /admin bằng tài khoản nhân viên */
  _cua = await api.get('/tt/api/cua-toi');
  const kia = MAN.includes(vaiTro) ? khuKia(vaiTro) : location.hash ? khuKia(location.hash) : !QT && App.laQT() && !_cua.ds.length && !vaiTro && !noi && !q.has('o') ? '/admin' : '';
  if (kia) return location.replace(kia);
  const ma = noi.match(VE)?.[1], dich = _cua.ds.find(d => d.ma === ma);
  /* Vừa được dự án đẩy về mà lại gửi sang ngay thì có thể lặp mãi: trong 10 giây chỉ gửi một lần */
  const vuaGui = Date.now() - (+sessionStorage.getItem('tt-ve') || 0) < 10000;
  if (dich && !vuaGui) { sessionStorage.setItem('tt-ve', Date.now()); return location.replace(dich.duong); }
  if (!QT && !vaiTro && !noi && (!location.hash || App.la('thanh_vien') && !q.has('o')) && _cua.ds.length === 1 && !vuaGui) return location.replace(_cua.ds[0].duong);
  if (location.search) history.replaceState(null, '', (QT ? '/admin' : App.la('thanh_vien') && MAN.includes(vaiTro) && vaiTro !== 'chon' || q.has('o') ? '/?o=1' : '/') + location.hash); /* o=1: tải lại trang vẫn ở phần Nhân sự, không bị đẩy sang dự án */
  App.me.name = App.me.ten; _toi = vaiTro;
  if (MAN.includes(vaiTro)) location.hash = '#' + vaiTro;
  if (App.pages['cham-cong'] && QT) App.pages['cham-cong'].ten = 'Ca làm việc';
  const ds = manKhu(), gon = localStorage.getItem('tt:gon') === '1' || (localStorage.getItem('tt:gon') == null && innerWidth < 1180);
  const dau = manDau(ds), TEN_NGAN = { 'tong-quan': 'Tổng quan', 'ban-do': 'Bản đồ', chon: 'Vào dự án', 'thong-bao': 'Thông báo', 'gui-tb': 'Gửi tin', 'cai-dat-ht': 'Cài đặt', 'du-an': 'Dự án', 'nhan-su': 'Tài khoản', 'nhat-ky': 'Nhật ký', 'so-loi': 'Sổ lỗi', 'suc-khoe': 'Sức khỏe', 'cham-cong': QT ? 'Ca làm' : 'Chấm công', 'don-tu': 'Đơn từ', 'bang-cong': 'Bảng công', 'nhan-vien': 'Nhân viên', 'ho-so-toi': 'Hồ sơ', 'bang-luong': 'Bảng lương', 'phieu-luong': 'Lương' }, demO = i => html`<em data-dem="${i}"></em>`;
  const duoi = ds.length > 5 ? [...(App.me.vai === 'ke_toan' ? ['bang-luong'] : []), ...(App.me.ns.cham && !QT ? ['cham-cong'] : []), 'don-tu', 'bang-cong', dau, ...ds].filter((i, k, a) => ds.includes(i) && a.indexOf(i) === k).slice(0, 4).sort((a, b) => ds.indexOf(a) - ds.indexOf(b)) : ds;
  const ra = async () => { await api.post('/tt/api/ra').catch(() => { }); App.me = null; location.hash = ''; App.dangNhap(); };
  /* Lối sang khu kia, và phần cài đặt của từng dự án (Chủ hệ thống; người khác vào từ menu của dự án) */
  const sangKhu = QT ? { ten: 'Về trang làm việc', icon: 'phai', duong: _cua.ds.length ? '/' : '/?o=1' } : App.laQT() ? { ten: 'Quản trị', icon: 'caidat', duong: '/admin' } : null;
  const ngoai = [...(QT ? (App.la('chu') ? _cua.ds : []).map(d => ({ ten: 'Cài đặt ' + d.ten, icon: 'caidat', duong: d.duong + '#cai-dat' })) : []), sangKhu].filter(Boolean);
  const mucNgoai = m => html`<a class="muc" href="${m.duong}" title="${m.ten}" data-roi>${icon(m.icon)}<span>${m.ten}</span></a>`;
  ve($('#app'), html`<div class="khung ${gon ? 'gon' : ''}"><nav class="ben" aria-label="Màn hình">
      <a class="hieu" href="#${dau}" aria-label="CRM Hải Phong"><img class="to" src="/tt/img/logo-trang.png" alt=""><img class="nho" src="/tt/img/bieu-tuong-trang.png" alt=""></a>
      <div class="o-du-an" title="${TEN_KHU}"><b>${TEN_KHU}</b></div>
      ${NHOM.map(([ten, m]) => [ten, m.filter(i => ds.includes(i))]).filter(([, m]) => m.length).map(([ten, m]) => html`<div class="ben-nhom">${ten ? html`<h3 class="ns-nhom">${ten}</h3>` : ''}${m.map(i => html`<a class="muc" href="#${i}" data-nav="${i}" title="${App.pages[i].ten}">${icon(App.pages[i].icon)}<span>${App.pages[i].ten}</span>${demO(i)}</a>`)}</div>`)}
      ${QT && ngoai.length > 1 ? html`<div class="ben-nhom"><h3 class="ns-nhom">Cài đặt dự án</h3>${ngoai.slice(0, -1).map(mucNgoai)}</div>` : ''}${sangKhu ? html`<div class="ben-nhom">${mucNgoai(sangKhu)}</div>` : ''}
      <div class="toi"><button type="button" data-toi>${chuDau(App.me.ten, '', App.me)}<span><b>${App.me.ten}</b><small>${App.me.ten_vai}</small></span></button></div></nav>
    <div class="phai"><header class="tren"><button class="nut-icon" id="gon" title="Thu gọn hoặc mở rộng menu" aria-label="Thu gọn hoặc mở rộng menu">${icon('gon')}</button>
      <b class="tt-ten">${(QT ? 'Quản trị ' : 'CRM ') + CTY}</b><div class="ten-man"><div class="hieu-dd"><img src="/tt/img/logo-trang.png" alt="Hải Phong Global"><small><b>${TEN_KHU}</b></small></div><span></span></div>
      <button type="button" class="nut-icon chi-dd" data-toi aria-label="Tài khoản của tôi">${App.me.anh ? chuDau(App.me.ten, 'be', App.me) : icon('nguoi')}</button></header><main id="trang"></main></div>
    <nav class="duoi" aria-label="Màn hình chính">${duoi.map(i => html`<a href="#${i}" data-nav="${i}">${icon(App.pages[i].icon)}<span>${TEN_NGAN[i]}</span>${demO(i)}</a>`)}${ds.length > 5 ? html`<button type="button" data-them-man>${icon('menu')}<span>Thêm</span></button>` : ''}</nav></div>`);
  const goc = $('.khung');
  on(goc, 'click', '[data-toi]', b => App.menu(b, [...(dienThoai() ? _cua.ds.map(d => ({ ten: 'Vào ' + d.ten, anh: d.logo, icon: 'hop', lam: () => App.roi(d.duong) })) : []), ...ngoai.slice(-1).map(m => ({ ...m, lam: () => App.roi(m.duong) })), { ten: 'Thông báo của tôi', icon: 'chuong', lam: () => App.diToi('thong-bao') }, { ten: 'Máy đang đăng nhập', icon: 'khoa', lam: () => App.mayDangVao() }, { ten: 'Đổi avatar', icon: 'nguoi', lam: App.doiAvatar }, { ten: 'Đổi mật khẩu', icon: 'khoa', lam: App.doiMatKhau }, { ten: 'Đăng xuất', icon: 'ra', lam: ra }]));
  on(goc, 'click', '[data-them-man]', () => { const d = App.modal({ tieuDe: 'Tất cả màn hình', than: html`<div class="tam-hieu"><img src="/tt/img/logo.png" alt="Hải Phong Global"><b>${TEN_KHU}</b></div><div class="tam-man">${ds.map(i => html`<a href="#${i}" ${i === App.hien ? html`aria-current="page"` : ''}>${icon(App.pages[i].icon)}${App.pages[i].ten}</a>`)}${ngoai.map(m => html`<a href="${m.duong}" data-roi>${icon(m.icon)}${m.ten}</a>`)}</div>` }); on(d, 'click', '.tam-man a', () => d.close()); });
  on(goc, 'click', 'a[data-roi]', (a, e) => { e.preventDefault(); App.roi(a.getAttribute('href')); });
  on(goc, 'click', '#gon', () => localStorage.setItem('tt:gon', goc.classList.toggle('gon') ? '1' : '0'));
  await App._ve(); App.demViec(); App.chamNhanh(); App.chuong();
  if (_toi === 'mk') App.doiMatKhau();
};

App._ve = async giuCuon => {
  const el = $('#trang'); if (!el || !App.me) return;
  const kia = khuKia(location.hash); if (kia) return location.replace(kia);
  const [id, qs] = location.hash.slice(1).split('?');
  const k = MAN.includes(id) && oKhu(id) ? id : manDau(manKhu()), luot = ++_luot;
  $$('[data-nav]').forEach(a => a.dataset.nav === k ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  document.title = App.pages[k].ten + (QT ? ' · Quản trị ' : ' · CRM ') + CTY; $('.ten-man span').textContent = App.pages[k].ten;
  await App.veMan(k, Object.fromEntries(new URLSearchParams(qs)), { conDung: () => luot === _luot, giuCuon });
};

addEventListener('hashchange', () => App._ve());
addEventListener('pageshow', e => { if (e.persisted) location.reload(); }); /* bấm Quay lại từ dự án: lấy lại số và quyền mới */
addEventListener('input', e => { if (e.target.matches?.('.o-ngay input')) e.target.nextElementSibling.textContent = thuNgay(e.target.value); });
addEventListener('input', e => { if (e.target.classList?.contains('o-tien')) { const n = e.target.value.replace(/\D/g, ''); e.target.value = n ? Number(n).toLocaleString('vi-VN') : ''; } });
addEventListener('mousedown', e => { if (e.target.matches?.('dialog.keo')) e.target.thuDong(); });
App.mo();
