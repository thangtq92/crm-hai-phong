'use strict';
/* Khung Trung tâm: menu, điều hướng. Trang này chỉ gửi cho người đã đăng nhập; trang đăng nhập là một trang riêng (vao.js, dang-nhap.js) */
/* Hai khu dùng chung khung và chung màn: '/' là phần việc của chính mình, '/admin' là quản trị. Máy chủ chặn nhân viên thường ở /admin (may_chu.quan_tri).
   Thứ tự menu chỉ khai ở đây. Nhân sự đi theo dòng việc: có hồ sơ, xếp ca, duyệt đơn, chốt công, trả lương */
const NHOM_QT = [
  ['Điều hành', ['dieu-hanh', 'tong-quan', 'bao-sang', 'van-hanh', 'muc-tieu', 'bo-nao', 'ban-do']],
  ['Trao đổi', ['chat-nb', 'gui-tb', 'van-phong']],
  ['Phòng AI', ['van-phong-ai', 'phong-lap-trinh', 'so-yeu-cau', 'dac-ta', 'lo-trinh', 'cau-truc', 'phong-claude', 'phong-marketing', 'phong-media', 'phong-quang-cao']],
  ['Dự án và khách', ['du-an', 'khach-web', 'khach-thue', 'gioi-thieu']],
  ['Nhân sự', ['nhan-vien', 'cham-cong', 'xep-ca', 'don-tu', 'bang-cong', 'thu-hang', 'bang-luong']],
  ['Hệ thống', ['cai-dat-ht', 'nhan-su', 'khoa-ket-noi']],
  ['Giám sát', ['suc-khoe', 'so-loi', 'kiem-so', 'nhat-ky']],
];
/* Màn nằm trong thẻ của màn khác: vào được màn cha thì menu chỉ hiện màn cha */
const CHA = { 'so-yeu-cau': 'phong-lap-trinh', 'dac-ta': 'phong-lap-trinh', 'lo-trinh': 'phong-lap-trinh', 'cau-truc': 'phong-lap-trinh', 'phong-claude': 'phong-lap-trinh' }, chaCua = i => CHA[i] && App.duocVao(CHA[i]) ? CHA[i] : i;
const NHOM_ND = [
  ['Việc của tôi', ['trang-toi', 'chon', 'muc-tieu', 'khach-web', 'thong-bao']],
  ['Trao đổi', ['chat-nb', 'noi-chuyen', 'yeu-cau']],
  ['Nhân sự', ['cham-cong', 'don-tu', 'bang-cong', 'xep-ca', 'thu-hang', 'phieu-luong', 'ho-so-toi']],
];
const QT = location.pathname === '/admin', NHOM = QT ? NHOM_QT : NHOM_ND, QT_MAN = [...NHOM_QT.flatMap(n => n[1]), 'thong-bao'], ND_MAN = NHOM_ND.flatMap(n => n[1]), MAN = [...new Set([...ND_MAN, ...QT_MAN])];
const VE = /^\/([a-z][a-z0-9-]{1,30})\/(#[a-z][a-z0-9-]{1,30}(?:\?[\w=&%.+-]*)?)?$/;
/* Dòng chữ dưới logo Hải Phong, cùng chỗ với tên dự án ở trong từng dự án */
const TEN_KHU = QT ? 'Quản trị' : 'Trang làm việc';
let CTY = 'Hải Phong', NHAC_GOI = '', _luot = 0, _cua = null, _toi = '';
/* Có dự án thì màn đầu luôn là chọn dự án; chưa được gắn dự án nào mới vào màn quản trị */
const manDau = ds => QT ? ['tong-quan', 'don-tu'].find(i => ds.includes(i)) || ds[0] : 'trang-toi';
App.laQT = () => !!App.me && App.me.vai !== 'thanh_vien';
/* Màn thuộc khu đang mở. Người quản trị: bảng công cả công ty ở /admin; chưa có hồ sơ nhân viên thì khu làm việc không có chấm công, đơn từ */
const oKhu = id => App.duocVao(id) && (QT ? QT_MAN.includes(id) && (id !== 'cham-cong' || App.me.ns.hr)
  : ND_MAN.includes(id) && !(App.laQT() && (['bang-cong', 'xep-ca', 'khach-web'].includes(id) || ['cham-cong', 'don-tu'].includes(id) && !App.me.ns.nv_id)));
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

/* Hết phiên giữa chừng: đăng nhập lại ngay trên màn đang làm, chữ đang nhập vẫn còn */
App.hetPhien = () => {
  if (App.choDangNhap) return;
  App.choDangNhap = true;
  const cu = App.me; let xong = false;
  const d = App.modal({
    tieuDe: 'Đăng nhập lại', rong: 'nho', nut: 'Đăng nhập', than: html`<p class="mo">Phiên làm việc đã hết. Nội dung bạn đang nhập vẫn còn, đăng nhập xong hãy bấm lưu lại.</p><div class="luoi mot tt-cach">
      ${o('Tên đăng nhập', html`<input name="ten_dang_nhap" autocomplete="username" autocapitalize="none" value="${cu.ten_dang_nhap}">`)}${o('Mật khẩu', html`<input name="mat_khau" type="password" autocomplete="current-password">`)}</div>`,
    luu: async f => { App.me = null; try { await api.post('/tt/api/vao', f); } finally { App.me = cu; } const me = (await api.get('/tt/api/toi')).user; xong = true; App.choDangNhap = false; if (me.id !== cu.id) location.reload(); else if ($('#trang [data-thu-lai]')) App.lamMoi(); },
  });
  d.addEventListener('close', () => { App.choDangNhap = false; if (!xong) { App.me = null; App.dangNhap(); } });
};

/* Không còn phiên: mở lại trang, máy chủ sẽ gửi trang đăng nhập */
App.dangNhap = async () => {
  $$('dialog').forEach(d => d.remove());
  const me = await api.get('/tt/api/toi').catch(e => ({ loi: e.message }));
  if (me.user) return App.mo(); /* lần hỏi trước hỏng vì mạng chập chờn, phiên vẫn còn */
  if (!me.loi) return location.reload();
  ve($('#app'), html`<main class="cong"><div><img class="cong-logo" src="/tt/img/logo-trang.png" alt="Hải Phong Global"><div class="cong-hop"><h1>Chưa kết nối được</h1><p class="mo">${me.loi}</p><button class="nut chinh to" id="lai">Thử lại</button></div></div></main>`);
  $('#lai').addEventListener('click', App.mo);
};

App.mo = async () => {
  const q = new URLSearchParams(location.search), noi = q.get('ve') || '', vaiTro = q.get('toi') || '';
  try { const r = await api.get('/tt/api/toi'); App.me = r.user; NHAC_GOI = r.nhac || ''; if (r.cong_ty) CTY = r.cong_ty; } catch { App.me = null; }
  if (!App.me) return App.dangNhap();
  if (QT && !App.laQT()) return location.replace('/'); /* vừa đăng nhập ở /admin bằng tài khoản nhân viên */
  _cua = await api.get('/tt/api/cua-toi');
  if (App.me.khach && !QT && App.la('chu') && !_cua.ds.length && !location.hash && !q.has('o')) return location.replace('/admin#du-an'); /* công ty thuê chưa có dự án: mở thẳng chỗ tạo nhanh */
  const kia = MAN.includes(vaiTro) ? khuKia(vaiTro) : location.hash && !noi ? khuKia(location.hash) : '';
  if (kia) return location.replace(kia);
  const [, ma, manVe] = noi.match(VE) || [], dich = _cua.ds.find(d => d.ma === ma);
  /* Vừa được dự án đẩy về mà lại gửi sang ngay thì có thể lặp mãi: trong 10 giây chỉ gửi một lần */
  const vuaGui = Date.now() - (+sessionStorage.getItem('tt-ve') || 0) < 10000;
  if (dich && !vuaGui) { sessionStorage.setItem('tt-ve', Date.now()); return location.replace(dich.duong + (manVe || (VE.test('/da/' + location.hash) ? location.hash : ''))); } /* mở link có màn sẵn mà chưa đăng nhập: vào đúng màn đó */
  if (location.search) history.replaceState(null, '', (QT ? '/admin' : App.la('thanh_vien') && MAN.includes(vaiTro) && vaiTro !== 'chon' || q.has('o') ? '/?o=1' : '/') + location.hash); /* o=1: tải lại trang vẫn ở phần Nhân sự, không bị đẩy sang dự án */
  App.me.name = App.me.ten; _toi = vaiTro;
  if (MAN.includes(vaiTro)) location.hash = '#' + vaiTro;
  if (App.pages['cham-cong'] && QT) App.pages['cham-cong'].ten = 'Ca làm việc';
  const ds = manKhu(), gon = localStorage.getItem('tt:gon') === '1' || (localStorage.getItem('tt:gon') == null && innerWidth < 1180);
  const dau = manDau(ds), TEN_NGAN = { 'thu-hang': 'Điểm, hạng', 'van-phong-ai': 'VP Agent', 'bao-sang': 'Báo sáng', 'muc-tieu': 'Giao việc', 'bo-nao': 'Bộ não', 'ban-do': 'Bản đồ', 'trang-toi': 'Của tôi', 'yeu-cau': 'Yêu cầu', 'chat-nb': 'Chat', 'noi-chuyen': 'Nói riêng', 'thong-bao': 'Thông báo', 'gui-tb': 'Gửi tin', 'cai-dat-ht': 'Cài đặt', 'suc-khoe': 'Sức khỏe', 'phong-claude': 'Claude', 'phong-lap-trinh': 'Công nghệ', 'phong-marketing': 'Marketing', 'phong-media': 'Media', 'phong-quang-cao': 'Quảng cáo', 'cham-cong': QT ? 'Ca làm' : 'Chấm công', 'xep-ca': 'Xếp ca', 'ho-so-toi': 'Hồ sơ', 'phieu-luong': 'Lương', 'khoa-ket-noi': 'Khóa', 'khach-web': 'Khách web', 'gioi-thieu': 'Đối tác' }, demO = i => html`<em data-dem="${i}"></em>`;
  const khu = QT ? 'qt' : 'nd', ghim = Ghim.lay(App.me.ghim?.rieng[khu], App.me.ghim?.vai[khu], ds.filter(i => NHOM.some(n => n[1].includes(i)) && chaCua(i) === i)); /* thanh dưới điện thoại cũng ưu tiên menu ghim */
  const macDinh = [...(App.me.vai === 'ke_toan' ? ['bang-luong'] : []), ...(QT ? [dau, 'muc-tieu', 'du-an', 'suc-khoe', 'phong-lap-trinh', 'so-loi'] : [...(App.me.ns.cham ? ['cham-cong'] : []), 'trang-toi', 'chon', 'muc-tieu', 'don-tu', 'bang-cong'])];
  const ra = async () => { await api.post('/tt/api/ra').catch(() => { }); App.NB?.quen(); App.me = null; location.hash = ''; App.dangNhap(); };
  /* Lối sang khu kia, và phần cài đặt của từng dự án (Chủ hệ thống; người khác vào từ menu của dự án) */
  const sangKhu = QT ? { ten: 'Về trang làm việc', icon: 'phai', duong: '/' } : App.laQT() ? { ten: 'Quản trị', icon: 'caidat', duong: '/admin' } : null;
  const ngoai = [...(QT ? (App.la('chu') ? _cua.ds : []).map(d => ({ ten: 'Cài đặt ' + d.ten, icon: 'caidat', anh: d.logo, duong: d.duong + '#cai-dat' })) : []), sangKhu].filter(Boolean);
  const cuaDA = ngoai.filter(m => m !== sangKhu); /* nhiều dự án thì phần cài đặt từng dự án gập sẵn */
  const tenMenu = i => App.pages[i].tenMenu || App.pages[i].ten, mucMenu = i => html`<a class="muc" href="#${i}" data-nav="${i}" title="${App.pages[i].ten}">${icon(App.pages[i].icon)}<span>${tenMenu(i)}</span>${demO(i)}</a>`;
  const nhomMenu = NHOM.map(([ten, m]) => [ten, m.filter(i => ds.includes(i) && chaCua(i) === i)]).filter(([, m]) => m.length); MenuGap.doc([...MenuGap.san(nhomMenu), ...(cuaDA.length > 2 ? ['cd-da'] : [])]);
  const mucNgoai = m => html`<a class="muc" href="${m.duong}" title="${m.ten}" data-roi>${m.anh ? html`<img class="logo-da" src="${m.anh}" alt="">` : icon(m.icon)}<span>${m.ten}</span></a>`;
  ve($('#app'), html`<div class="khung ${gon ? 'gon' : ''}"><nav class="ben" aria-label="Màn hình">
      <a class="hieu" href="#${dau}" aria-label="CRM Hải Phong"><img class="to" src="/tt/img/logo-trang.png" alt=""><img class="nho" src="/tt/img/bieu-tuong-trang.png" alt=""></a>
      <div class="o-du-an" title="${TEN_KHU}"><b>${TEN_KHU}</b>${MenuGap.nut()}</div>
      <button type="button" class="ben-cn" data-chuc-nang title="Mọi chức năng, gõ là ra (Ctrl K)" aria-label="Tìm chức năng">${icon('menu')}<span>Tìm chức năng</span><kbd>Ctrl K</kbd></button>
      ${Ghim.nhom(ghim, mucMenu)}${nhomMenu.map(([ten, ca]) => [ten, ca.filter(i => !ghim.includes(i)), ca]).filter(([, m, ca]) => m.length || ca.includes('du-an')).map(([ten, m, ca]) => html`<div class="ben-nhom">${ten && m.length ? MenuGap.dau(ten, ten, m.length) : ''}${m.map(mucMenu)}</div>${QT && ca.includes('du-an') && cuaDA.length ? html`<div class="ben-nhom">${MenuGap.dau('cd-da', 'Cài đặt từng dự án', cuaDA.length)}${cuaDA.map(mucNgoai)}</div>` : ''}`)}
      ${sangKhu ? html`<div class="ben-nhom">${mucNgoai(sangKhu)}</div>` : ''}
      <div class="toi"><button type="button" data-ttk>${chuDau(App.me.ten, '', App.me)}<span><b>${App.me.ten}</b><small>${App.me.ten_vai}</small></span></button><button class="nut-icon" id="gon" title="Thu gọn hoặc mở rộng menu" aria-label="Thu gọn hoặc mở rộng menu">${icon('gon')}</button></div></nav>
    <div class="phai"><header class="tren"><b class="tt-ten">${(QT ? 'Quản trị ' : 'CRM ') + CTY}</b><div class="ten-man"><div class="hieu-dd"><img src="/tt/img/logo-trang.png" alt="Hải Phong Global"><small><b>${TEN_KHU}</b></small></div><span></span></div>${nutTaiLai()}
      <button type="button" class="nut-icon chi-dd" data-ttk aria-label="Tài khoản của tôi">${App.me.anh ? chuDau(App.me.ten, 'be', App.me) : icon('nguoi')}</button></header>${NHAC_GOI ? html`<p class="goi-nhac ${/hết hạn|Chưa đọc/.test(NHAC_GOI) ? 'het' : ''}" role="status">${NHAC_GOI}${App.me.vai === 'chu' && /hết hạn|Chưa đọc/.test(NHAC_GOI) ? html` <a href="/admin#cai-dat-ht?muc=dl">Tải dữ liệu</a>` : ''}</p>` : ''}<main id="trang"></main></div>
    <nav class="duoi" aria-label="Màn hay dùng"></nav></div>`);
  const goc = $('.khung'); App.khungApp();
  App.thanhDuoi({ nhom: nhomMenu.map(n => n[1]), ghim, macDinh, ten: i => TEN_NGAN[i] || tenMenu(i), o: 5, giua: '', khoa: `hay-mo:${khu}:${App.me.id}` }); /* đổi theo nhóm đang mở, xem khung-app.js */
  on(goc, 'click', '[data-ttk]', b => App.menu(b, [...(dienThoai() ? _cua.ds.map(d => ({ ten: 'Vào ' + d.ten, anh: d.logo, icon: 'hop', lam: () => App.roi(d.duong) })) : []), ...ngoai.slice(-1).map(m => ({ ...m, lam: () => App.roi(m.duong) })), { ten: 'Ghim menu hay dùng', icon: 'ghim', lam: () => moGhim() }, { ten: 'Thông báo của tôi', icon: 'chuong', lam: () => App.diToi('thong-bao') }, { ten: 'Máy đang đăng nhập', icon: 'khoa', lam: () => App.mayDangVao() }, MUC_TAI_LAI, { ten: 'Thông tin của tôi', icon: 'nguoi', lam: () => App.thongTinToi() }, { ten: 'Đổi mật khẩu', icon: 'khoa', lam: () => App.doiMatKhau() }, { ten: 'Đăng xuất', icon: 'ra', lam: ra }]));
  MenuGap.gan(goc);
  const moGhim = () => App.ghimMenu({ noi: TEN_KHU, ten: tenMenu, dang: ghim, coRieng: !!App.me.ghim?.rieng[khu], nhom: nhomMenu, gui: '/tt/api/ghim', vai: App.la('chu') && '/tt/api/ghim/vai', them: { khu } });
  App.moChucNang = () => App.chucNang({ noi: TEN_KHU, ten: tenMenu, nhom: nhomMenu, con: nhomMenu.flatMap(n => n[1]).map(i => [i, ds.filter(c => c !== i && chaCua(c) === i)]), duAn: _cua.ds });
  on(goc, 'click', '[data-mo-ghim]', (b, e) => { e.preventDefault(); moGhim(); });
  on(goc, 'click', 'a[data-roi]', (a, e) => { e.preventDefault(); App.roi(a.getAttribute('href')); });
  on(goc, 'click', '#gon', () => localStorage.setItem('tt:gon', goc.classList.toggle('gon') ? '1' : '0'));
  await App._ve(); App.demViec(); App.chamNhanh(); App.chuong(); App.chatNB();
  if (_toi === 'mk') App.doiMatKhau();
};

App._ve = async giuCuon => {
  const el = $('#trang'); if (!el || !App.me) return;
  const kia = khuKia(location.hash); if (kia) return location.replace(kia);
  const [id, qs] = location.hash.slice(1).split('?');
  /* Gói có Chat mà chưa có Mục tiêu và giao việc: chuông, link trỏ tới phiếu thì mở phiếu ngay trên màn Chat */
  if (id === 'muc-tieu' && !App.duocVao(id) && App.duocVao('chat-nb')) {
    const v = +new URLSearchParams(qs).get('viec'), goi = App.pages[id]?._sau; location.replace('#chat-nb?x=viec');
    return void (v && (goi ? taiJs(goi) : Promise.resolve()).then(() => App.MT?.moViec(v)).catch(() => App.toast('Chưa mở được phiếu. Tải lại trang rồi bấm lại', 'loi')));
  }
  const k = MAN.includes(id) && oKhu(id) ? id : manDau(manKhu()), luot = ++_luot;
  MenuGap.theo(chaCua(k)); App.doiThanhDuoi(chaCua(k)); $$('[data-nav]').forEach(a => a.dataset.nav === chaCua(k) ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  $('.ben a.muc[aria-current]')?.scrollIntoView({ block: 'nearest' }); /* menu dài: mục đang mở luôn trong tầm nhìn */
  document.title = App.pages[k].ten + (QT ? ' · Quản trị ' : ' · CRM ') + CTY; $('.ten-man span').textContent = App.pages[k].ten;
  await App.veMan(k, Object.fromEntries(new URLSearchParams(qs)), { conDung: () => luot === _luot, giuCuon });
};

addEventListener('hashchange', () => App._ve());
addEventListener('pageshow', e => { if (e.persisted) location.reload(); }); /* bấm Quay lại từ dự án: lấy lại số và quyền mới */
addEventListener('input', e => { if (e.target.matches?.('.o-ngay input')) e.target.nextElementSibling.textContent = thuNgay(e.target.value); });
addEventListener('input', e => { if (e.target.classList?.contains('o-tien')) { const n = e.target.value.replace(/\D/g, ''); e.target.value = n ? Number(n).toLocaleString('vi-VN') : ''; } });
addEventListener('mousedown', e => { if (e.target.matches?.('dialog.keo')) e.target.thuDong(); });
/* Google trả về /admin?code&state sau khi nối Drive: cất lại cho sao-luu.js, xóa khỏi thanh địa chỉ ngay, mở đúng mục Sao lưu.
   Phải đọc ở đây: sao-luu.js tải sau, tới lượt nó thì App.mo đã xóa phần này */
const _gg = new URLSearchParams(location.search);
if (QT && _gg.has('state') && (_gg.has('code') || _gg.has('error'))) {
  App.tuGoogle = { code: _gg.get('code') || '', state: _gg.get('state') };
  history.replaceState(null, '', '/admin#cai-dat-ht?muc=sl');
}
App.mo();
/* Nút Phóng to, Về đầu trang, thanh cuộn trên đầu bảng: không cần cho lần hiện đầu nên tải khi trang đã mở xong */
addEventListener('load', () => { document.head.append(Object.assign(document.createElement('link'), { rel: 'stylesheet', href: '/tt/css/phong-to.css' })); for (const t of ['phong-to', 'cot']) taiJs(`/tt/js/${t}.js`).catch(() => { }); });
