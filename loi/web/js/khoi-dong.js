'use strict';
/* Khung trang, đăng nhập, điều hướng */
/* Menu của mọi dự án, một nơi duy nhất quyết định thứ tự. Xếp theo dòng việc: việc trong ngày, đơn và kho, kéo khách về, chăm khách, xem số, rồi tới kết nối và cài đặt.
   Ghi cả màn riêng của dự án (Msmile); dự án không có màn nào thì chỗ đó tự bỏ qua. Màn mới chưa ghi ở đây thì vào cuối nhóm nó khai (nhom) */
const NHOM_MAN = [
  ['Hằng ngày', ['dashboard', 'viec', 'ke-hoach', 'cho-duyet', 'phoi-hop', 'doi-ngu', 'cuoc-hop', 'rui-ro', 'bao-cao-nguoi', 'bao-cao-tuan', 'chat-nb', 'tin-nhan', 'lich', 'tro-ly', 'ban-giao']],
  ['Hồ sơ dự án', ['ho-so-da', 'hop-dong', 'nguon-luc', 'skill', 'tri-thuc']],
  ['Đơn và kho', ['don', 'hoan-hang', 'pos-hoan', 'san-pham', 'pos-kho', 'so-khieu-nai']],
  ['Marketing', ['tro-ly-cm', 'chien-dich', 'khach-muc-tieu', 'lich-noi-dung', 'kenh-lanh-dao', 'san-xuat', 'kpi', 'mkt-nghien-cuu', 'mkt-noi-dung', 'phong-media', 'mkt-quang-cao', 'dao-ads', 'ads-pos', 'phan-tich']],
  ['Kinh doanh', ['kinh-doanh']],
  ['Chăm khách', ['khach', 'tien-trinh', 'khai-thac', 'chia-khach']],
  ['Số liệu', ['bao-cao', 'cham-lai-khach-hang', 'cham-lai', 'ban-do', 'lai-that', 'pos-doi-chieu', 'kiem-so', 'tu-lam', 'cham-diem']],
  ['Kết nối và cài đặt', ['ket-noi', 'dong-bo', 'nap-so-lieu', 'cai-dat']],
];
/* Tên dự án lấy từ thẻ html nên có ngay cả khi chưa đăng nhập. Mọi màn: logo Hải Phong bên trái, tên dự án viết hoa bên phải; logo riêng của dự án chỉ ở menu chọn dự án */
const TEN_DA = document.documentElement.dataset.ten || '';
const LOGO_DA = document.documentElement.dataset.logo || ''; /* bộ nhận diện của dự án có logo riêng (crm/nhan_dien.py) */
const HIEU = html`<div class="cong-hieu"><img class="cong-logo ${LOGO_DA ? 'logo-nd' : ''}" src="${LOGO_DA || '/img/logo-trang.png'}" alt="${LOGO_DA ? TEN_DA : 'Hải Phong Global'}"><b>${TEN_DA}</b></div>`;
const BIEU = alt => html`<img data-bieu ${LOGO_DA ? html`class="logo-nd"` : ''} src="${LOGO_DA || '/img/bieu-tuong-trang.png'}" alt="${LOGO_DA && alt ? TEN_DA : alt}">`;
let _luot = 0;
/* Thanh Tìm khách, Thêm khách ở trên cùng chỉ hiện ở màn làm việc với khách. Màn báo cáo, quảng cáo, kho, cài đặt bỏ hẳn thanh này để nhường chỗ cho số.
   Màn riêng của dự án cần thì khai thanhKhach: true */
const MAN_KHACH = new Set(['viec', 'tro-ly', 'lich', 'khach', 'tien-trinh', 'don']);

/* Các nhóm màn đã xếp, chỉ còn màn mà vao(id) cho vào. Màn Xem thử ở Phân quyền dùng chung hàm này nên luôn khớp menu thật */
const cacNhom = (vao = App.duocVao) => {
  const n = NHOM_MAN.map(([ten, ds]) => [ten, [...ds]]), co = new Set(n.flatMap(x => x[1]));
  for (const [id, p] of Object.entries(App.pages)) {
    if (co.has(id) || !p.nhom) continue;
    let g = n.find(x => x[0] === p.nhom);
    if (!g) n.splice(-1, 0, g = [p.nhom, []]);
    g[1].push(id);
  }
  return n.map(([ten, ds]) => [ten, ds.filter(id => App.pages[id] && (App.pages[id].chung ? App.duocVao(id) : vao(id)))]).filter(x => x[1].length);
};

/* Màn mở đầu: Dashboard cho mọi tài khoản, riêng Sale (được chia khách, chỉ xem số của mình) là Việc hôm nay */
const manDau = ds => { const sale = App.meta.users.find(u => u.id === App.me.id)?.sale && !App.co('xem_het'); return [sale ? 'viec' : 'dashboard', 'viec', 'ke-hoach'].find(i => ds.includes(i)) || ds[0]; };

/* Gọi Trung tâm: cùng địa chỉ nhưng nằm ngoài tiền tố của dự án */
const trungTam = async (duong, than) => {
  if (!than) camLai.xem('/tt/api/' + duong);
  let r, d;
  try { r = await NoiLai.tai('/tt/api/' + duong, () => ({ signal: AbortSignal.timeout(15000), ...(than ? { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify(than) } : {}) })); }
  catch { throw new Error(loiMang()); }
  try { d = await r.json(); } catch { if (r.ok) throw new Error(loiMang()); d = {}; }
  if (!r.ok) { const e = Object.assign(new Error(d.loi || (NoiLai.ngat(r.status, '') ? NoiLai.CAU(!!than) : 'Có lỗi, thao tác chưa được lưu')), { ma: r.status }); if (!than && r.status === 403) camLai.ghi('/tt/api/' + duong, e); throw e; }
  return d;
};

App.dangNhap = async () => {
  $$('dialog').forEach(d => d.remove());
  const me = await api.get('/api/me').catch(e => ({ loi: e.message, ma: e.ma }));
  if (me.ma === 401) return location.replace('/?ve=' + encodeURIComponent(GOC + '/' + location.hash)); /* chạy sau Trung tâm mà chưa đăng nhập */
  if (me.trung_tam && me.user) return App.mo(); /* lần hỏi trước hỏng vì mạng chập chờn, không phải thiếu quyền */
  if (me.trung_tam) return ve($('#app'), html`<main class="cong"><div>${HIEU}<div class="cong-hop"><h1>Chưa vào được dự án</h1><p>Tài khoản của bạn chưa được mở ở dự án này. Nhờ quản lý mở quyền, hoặc chọn dự án khác.</p><a class="nut chinh" href="/?toi=chon">Chọn dự án khác</a></div></div></main>`);
  if (me.loi) return ve($('#app'), html`<main class="cong"><div>${HIEU}<div class="cong-hop"><h1>Chưa kết nối được</h1><p class="mo">${me.loi}</p><button class="nut chinh" id="lai">Thử lại</button></div></div></main>`) && $('#lai').addEventListener('click', App.mo);
  const cai = me.can_cai;
  if (cai && !me.tai_may_chu) return ve($('#app'), html`<main class="cong"><div>${HIEU}<div class="cong-hop"><h1>Chưa cài đặt xong</h1><p>Phần mềm chưa có tài khoản quản lý. Hãy mở trên máy chủ để tạo trước.</p></div></div></main>`);
  ve($('#app'), html`<main class="cong"><div>${HIEU}<form class="cong-hop" novalidate>
    <h1>${cai ? 'Bắt đầu sử dụng' : 'Đăng nhập'}</h1>${cai && me.co_ban_sao ? html`<p class="nhac vang">Dữ liệu trên máy đang trống nhưng có bản sao lưu cũ. Nếu trước đây đã dùng phần mềm, hãy đóng lại và chạy KHOI-PHUC.bat trước khi tạo tài khoản mới.</p>` : ''}<p class="mo">${cai ? 'Tạo tài khoản quản lý đầu tiên. Bạn tự đặt mật khẩu và giữ kín.' : 'Đăng nhập để xem việc hôm nay.'}</p>
    ${cai ? o('Tên của bạn', html`<input name="name" autocomplete="name">`) : ''}
    ${o('Tên đăng nhập', html`<input name="username" autocomplete="username" autocapitalize="none">`, { goi: cai ? 'Viết liền, không dấu' : '' })}
    ${o('Mật khẩu', html`<input name="password" type="password" autocomplete="${cai ? 'new-password' : 'current-password'}">`, { goi: cai ? 'Ít nhất 8 ký tự' : '' })}
    <button class="nut chinh to">${cai ? 'Tạo tài khoản' : 'Đăng nhập'}</button></form></div></main>`);
  const f = $('form'); $('input', f).focus();
  f.addEventListener('submit', async e => {
    e.preventDefault();
    await App.lam($('button', f), async () => { await api.post(cai ? '/api/setup' : '/api/login', App.form(f)); await App.mo(); });
  });
};

/* kiemQuyen: vai trò vừa bị đổi thì dựng lại khung cho đúng quyền mới */
App.taiMeta = async (kiemQuyen, san) => {
  App.meta = await san || await api.get('/api/meta'); App.cdV = App.meta.cd_v;
  if (!kiemQuyen) return;
  const me = (await api.get('/api/me')).user;
  if (me && String(me.quyen) !== String(App.me.quyen) && !$('dialog[open]')) { App.toast('Quyền của bạn vừa được thay đổi'); await App.mo(); }
};

/* Hết phiên giữa chừng: đăng nhập lại ngay trên màn đang làm, chữ đang nhập vẫn còn */
App.hetPhien = () => {
  if (App.choDangNhap) return;
  App.choDangNhap = true;
  const cu = App.me; let xong = false;
  const d = App.modal({
    tieuDe: 'Đăng nhập lại', rong: 'nho', nut: 'Đăng nhập',
    than: html`<p class="mo">Phiên làm việc đã hết. Nội dung bạn đang nhập vẫn còn, đăng nhập xong hãy bấm lưu lại.</p><div class="luoi mot">
      ${o('Tên đăng nhập', html`<input name="username" autocomplete="username" autocapitalize="none" value="${App.trungTam ? '' : cu.username || ''}">`)}${o('Mật khẩu', html`<input name="password" type="password" autocomplete="current-password">`)}</div>`,
    luu: async f => { if (App.trungTam) await trungTam('vao', { ten_dang_nhap: f.username, mat_khau: f.password }); else await api.post('/api/login', f); const me = (await api.get('/api/me')).user; if (!me) throw new Error('Tài khoản này chưa được mở ở dự án'); xong = true; App.choDangNhap = false; if (me.id !== cu.id) return location.reload(); App.me = me; if ($('[data-thu-lai]')) App.lamMoi(); else App.demViec(); },
  });
  d.addEventListener('close', () => { App.choDangNhap = false; if (!xong) { App.me = null; App.dangNhap(); } });
};

App.mo = async () => {
  /* Hỏi cùng lúc thay vì chờ từng câu: sóng yếu mỗi câu chờ cả nửa giây */
  const som = GOC && !App.me ? [api.get('/api/meta').catch(() => null), trungTam('cua-toi').catch(() => null)] : [];
  try { const r = await api.get('/api/me'); App.me = r.user; App.trungTam = !!r.trung_tam; } catch { App.me = null; }
  if (!App.me) return App.dangNhap();
  await App.taiMeta(false, som[0]);
  const nhom = cacNhom(), ds = nhom.flatMap(n => n[1]);
  const daCo = App.trungTam ? await som[1] || await trungTam('cua-toi').catch(() => null) : null, khac = daCo?.ds.length > 1; /* chỉ vào được một dự án thì không có mũi tên chọn; lối sang Quản trị đã có ở nút tài khoản (App.mucNS) */
  App.duAn = daCo;
  const MA = document.documentElement.dataset.ma, laDA = daCo?.ds.find(d => d.ma === MA), caiOQT = !!laDA && daCo.tong_quan && daCo.nhan_su; /* Chủ hệ thống mở Cài đặt dự án từ /admin */
  /* Thanh dưới điện thoại: ba màn hay dùng nhất của từng việc, Chat nội bộ, nút cộng ở giữa để tạo nhanh, còn lại trong Thêm. Thiếu màn thì lấy thêm màn quảng cáo */
  const sua0 = App.co('ghi') && (!App.dv() || (App.co('hm_giao', 'tri_sua') || App.duocVao('lich-noi-dung'))), goiKhach = App.co('ghi') && !App.co('xem_het') && ds.includes('viec');
  const duoi = [...new Set([...(App.dv() ? ['dashboard', 'ke-hoach', 'lich-noi-dung', 'cho-duyet'] : goiKhach ? ['viec', 'don', 'tin-nhan', 'khach', 'tro-ly'] : ['dashboard', 'don', 'bao-cao', 'viec', 'khach', 'lich']), 'mkt-noi-dung', 'dao-ads', 'phan-tich', 'mkt-quang-cao', 'mkt-nghien-cuu', ...ds])].filter(m => ds.includes(m)).filter(m => m !== 'chat-nb').slice(0, (sua0 ? 3 : 4) - (App.duocVao('chat-nb') ? 1 : 0)).concat(App.duocVao('chat-nb') ? 'chat-nb' : []).sort((a, b) => ds.indexOf(a) - ds.indexOf(b));
  const dem = m => ['viec', 'cham-diem', 'tin-nhan', 'chat-nb', 'ke-hoach', 'cho-duyet', 'lich-noi-dung'].includes(m) ? html`<em data-dem="${m}"></em>` : '';
  const TEN_NGAN = { 'lich-noi-dung': 'Nội dung', 'cho-duyet': 'Duyệt', 'tri-thuc': 'Tri thức', viec: 'Việc', 'tin-nhan': 'Tin nhắn', 'chat-nb': 'Chat', khach: 'Khách', don: 'Đơn', 'tro-ly': 'Gọi', dashboard: 'Tổng quan', 'bao-cao': 'Báo cáo', lich: 'Lịch', 'mkt-noi-dung': 'Nội dung', 'mkt-quang-cao': 'Quảng cáo', 'mkt-nghien-cuu': 'Nghiên cứu', 'dao-ads': 'Camp', 'phan-tich': 'Phân tích' };
  const tenMenu = i => App.pages[i].tenMenu || App.pages[i].ten; MenuGap.doc();
  const luuGon = nho.lay('gon'), gon = luuGon ? luuGon === '1' : innerWidth < 1180, sua = sua0;
  ve($('#app'), html`<div class="khung ${gon ? 'gon' : ''}"><nav class="ben" aria-label="Màn hình">
      <div class="ben-dau"><a class="da-hieu" href="#${manDau(ds)}" aria-label="Hải Phong Global, CRM ${TEN_DA}">${BIEU('')}</a>
      ${khac ? html`<button type="button" class="o-du-an" data-chuyen aria-haspopup="menu" title="${TEN_DA}. Bấm để chuyển dự án"><b>${TEN_DA}</b>${icon('xuong')}</button>` : html`<div class="o-du-an" title="${TEN_DA}"><b>${TEN_DA}</b></div>`}</div><button class="nut-icon" id="gon" title="Thu gọn hoặc mở rộng menu" aria-label="Thu gọn hoặc mở rộng menu">${icon('gon')}</button>
      ${nhom.map(([ten, m]) => [ten, m.filter(i => !(i === 'cai-dat' && caiOQT))]).filter(x => x[1].length).map(([ten, m], k) => html`<div class="ben-nhom">${MenuGap.dau(ten, ten, m.length, !k)}${m.map(i => html`<a class="muc" href="#${i}" data-nav="${i}" title="${gon ? App.pages[i].ten : ''}">${icon(App.pages[i].icon)}<span>${tenMenu(i)}</span>${dem(i)}</a>`)}</div>`)}
      <div class="toi"><button type="button" data-ttk>${chuDau(App.me.name, '', App.me)}<span><b>${App.me.name}</b><small>${App.me.vai_tro}</small></span></button></div>${KeoBen.o()}</nav>
    <div class="phai"><header class="tren">
      <div class="ten-man">${khac ? html`<button type="button" class="hieu-dd ngang" data-chuyen aria-haspopup="menu" aria-label="${TEN_DA}. Chuyển dự án">${BIEU('')}<small><b>${TEN_DA}</b>${icon('xuong')}</small></button>` : html`<div class="hieu-dd ngang">${BIEU('Hải Phong Global')}<small><b>${TEN_DA}</b></small></div>`}<span></span></div>
      <div class="tim">${icon('tim')}<input id="tim" type="search" placeholder="Tìm khách theo tên hoặc số điện thoại" aria-label="Tìm khách" autocomplete="off" enterkeyhint="search"><kbd>/</kbd><button type="button" class="nut-icon chi-dd dong-tim" aria-label="Đóng tìm kiếm">${icon('dong')}</button><div id="kq-tim" hidden></div></div>
      ${App.meta.users.some(u => u.mau) ? html`<a class="chip-mau" ${App.co('cd_du_lieu') ? html`href="#cai-dat?tab=du-lieu"` : ''} title="Số liệu đang lẫn khách mẫu, chưa phải số thật">${icon('canh')}Có dữ liệu mẫu</a>` : ''}
      <button type="button" class="nut-icon chi-dd" data-mo-tim aria-label="Tìm khách">${icon('tim')}</button>${sua ? html`
      <button class="nut chinh" id="them-khach" data-them-khach>${icon('them')}Thêm khách</button>` : ''}${nutTaiLai()}</header><main id="trang"></main></div>
    <nav class="duoi" aria-label="Màn hình chính">${duoi.map((i, k) => html`<a href="#${i}" data-nav="${i}">${icon(App.pages[i].icon)}<span>${TEN_NGAN[i] || tenMenu(i)}</span>${dem(i)}</a>${sua && k === 1 ? html`<button type="button" class="cong-nhanh" data-tnh aria-haspopup="menu" aria-label="Tạo nhanh"><i>${icon('them')}</i></button>` : ''}`)}<button type="button" data-them-man>${icon('menu')}<span>Thêm</span></button></nav></div>`);
  const doiMk = () => App.doiMatKhau(), toiLa = App.trungTam ? [{ ten: 'Thông tin của tôi', icon: 'nguoi', lam: () => App.thongTinToi() }] : [];
  const ra = async () => { if (App.trungTam) { try { await trungTam('ra', {}); } catch (e) { return App.toast(e.message, 'loi'); } App.NB?.quen?.(); return App.roi('/'); } await api.post('/api/logout').catch(() => { }); App.me = null; App.dangNhap(); };
  /* Sang dự án khác thì giữ nguyên màn đang xem; dự án kia không có màn đó thì tự về màn đầu */
  const chuyen = b => App.menu(b, [...daCo.ds.map(d => ({ ten: d.ten, anh: d.logo, icon: 'hop', dang: d.ma === MA, lam: () => { if (d.ma !== MA) App.roi(d.duong + (App.hien ? '#' + App.hien : '')); } })),
    (daCo.tong_quan || daCo.nhan_su) && { ten: 'Quản trị', icon: 'caidat', lam: () => App.roi('/admin') }]);
  const goc = $('.khung'); KeoBen.gan(goc);
  on(goc, 'click', '[data-ttk]', b => App.menu(b, [...(App.mucNS?.() || []), MUC_TAI_LAI, { ten: Dong.dangTat() ? 'Bật chuyển động' : 'Giảm chuyển động', icon: 'loc', lam: () => Dong.doi() }, ...toiLa, { ten: 'Đổi mật khẩu', icon: 'khoa', lam: doiMk }, { ten: 'Đăng xuất', icon: 'ra', lam: ra }]));
  on(goc, 'click', '[data-them-khach]', () => App.suaKhach());
  on(goc, 'click', '[data-tnh]', b => App.menu(b, App.dv() ? [App.co('hm_giao') && { ten: 'Thêm hạng mục', icon: 'cot', lam: () => Dv.sua() }, App.duocVao('lich-noi-dung') && { ten: 'Thêm bài nội dung', icon: 'lich', lam: () => App.suaBai() }, App.duocVao('cuoc-hop') && App.co('hm_giao') && { ten: 'Cuộc họp', icon: 'nguoi', lam: () => App.diToi('cuoc-hop') }, App.duocVao('rui-ro') && { ten: 'Rủi ro, vấn đề', icon: 'canh', lam: () => App.diToi('rui-ro') }, { ten: 'Kho tri thức', icon: 'hop', lam: () => App.diToi('tri-thuc') }] : [App.lenDon?.() && { ten: 'Lên đơn', icon: 'don', lam: () => App.taoDon() }, { ten: 'Thêm khách', icon: 'nguoi', lam: () => App.suaKhach() }, { ten: 'Thêm việc', icon: 'lich', lam: () => App.themViec(homNay(), () => App.lamMoi()) }, { ten: 'Tìm khách để gọi', icon: 'tim', lam: () => { oTim.classList.add('mo-ra'); $('#tim').focus(); } }]));
  MenuGap.gan(goc);
  if (khac) on(goc, 'click', '[data-chuyen]', chuyen);
  on(goc, 'click', '#gon', () => { const g = goc.classList.toggle('gon'); nho.dat('gon', g ? '1' : '0'); $$('.ben .muc').forEach(m => { m.title = g ? App.pages[m.dataset.nav].ten : ''; }); });
  on(goc, 'click', '[data-them-man]', () => {
    const cho = nhom.map(([t, ds]) => [t, ds.filter(i => !(i === 'cai-dat' && caiOQT)).map(i => ({ ten: tenMenu(i), icon: App.pages[i].icon, duong: '#' + i }))]), cong = (App.mucNS?.() || []).map(m => ({ ...m, roi: true }));
    const d = tamMan({ logo: '/img/logo.png', ten: TEN_DA, duoi, nhom: [...cho, ['Công của tôi', cong]].filter(n => n[1].length), cuoi: html`
      <div class="tam-toi">${chuDau(App.me.name, '', App.me)}<div><b>${App.me.name}</b><small>${App.me.vai_tro}</small></div>${App.trungTam ? html`<button type="button" class="nut-icon" data-tt-toi aria-label="Thông tin của tôi" title="Thông tin của tôi">${icon('nguoi')}</button>` : ''}<button type="button" class="nut-icon" data-tai-lai aria-label="Tải lại bản mới nhất" title="Tải lại bản mới nhất">${icon('lap')}</button><button type="button" class="nut-icon" data-mk aria-label="Đổi mật khẩu">${icon('khoa')}</button><button type="button" class="nut-icon" data-ra aria-label="Đăng xuất">${icon('ra')}</button></div>` });
    on(d, 'click', '[data-tt-toi]', () => { d.dong(); App.thongTinToi(); }); on(d, 'click', '[data-mk]', () => { d.dong(); doiMk(); }); on(d, 'click', '[data-ra]', () => { d.dong(); ra(); });
  });
  const oTim = $('.tim'), dongTim = App.dongTim = () => { if (!$('#tim')) return; oTim.classList.remove('mo-ra'); $('#tim').value = ''; $('#kq-tim').hidden = true; };
  on(goc, 'click', '[data-mo-tim]', () => { oTim.classList.add('mo-ra'); $('#tim').focus(); });
  on(goc, 'click', '.dong-tim', dongTim);
  const tim = $('#tim'), kq = $('#kq-tim');
  let dangCo = null;  /* chữ mà kết quả đang hiện ứng với */
  const timNgay = async () => {
    const q = tim.value.trim();
    if (q.length < 2) { kq.hidden = true; dangCo = null; return; }
    if (q === dangCo) { kq.hidden = false; return; }
    try {
      const d = await api.get('/api/khach', { q, moi_trang: 8 });
      if (tim.value.trim() !== q) return;
      ve(kq, d.ds.length ? d.ds.map(c => html`<button type="button" data-id="${c.id}">${ddKhach(c, 'be')}<b>${c.name}</b><span>${soMang(c.phone)}</span>${nhanTT(c.status)}</button>`) : html`<p class="mo">Không có khách nào khớp</p>`);
      dangCo = q; kq.hidden = false;
    } catch (e) { App.toast(e.message, 'loi'); }
  };
  tim.addEventListener('input', () => { dangCo = null; kq.hidden = true; });
  tim.addEventListener('input', tre(timNgay));
  tim.addEventListener('focus', () => { dangCo = null; if (tim.value) timNgay(); });
  on(kq, 'click', '[data-id]', b => { dongTim(); App.moKhach(+b.dataset.id); });
  tim.addEventListener('keydown', async e => {
    if (e.key === 'Enter') { e.preventDefault(); await timNgay(); $('[data-id]', kq)?.click(); }
    if (e.key === 'ArrowDown') { e.preventDefault(); $('[data-id]', kq)?.focus(); }
    if (e.key === 'Escape') { dongTim(); tim.blur(); }
  });
  kq.addEventListener('keydown', e => {
    const b = e.target.closest('[data-id]');
    if (e.key === 'Escape') { kq.hidden = true; tim.focus(); }
    if (b && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) { e.preventDefault(); (e.key === 'ArrowDown' ? b.nextElementSibling : b.previousElementSibling || tim)?.focus(); }
  });
  /* Vai không mở màn nào về khách (Marketing): bỏ ô tìm khách và nút Thêm khách vì máy chủ cũng không cho */
  if (!App.co(...(App.meta.man_khach || ['khach']))) $$('.tim, [data-mo-tim], [data-them-khach]', goc).forEach(e => e.remove());
  App._ve().then(() => setTimeout(App.taiTruoc, 2500)); App.nhip('dau'); App.chamNhanh?.(); App.chuong?.(); App.chatNB?.();
  if (App.co('cd_du_lieu') && innerWidth > 860 && nho.lay('anh-gon') !== homNay()) setTimeout(() => App.gonAnh?.(), 12e4); /* thu nhỏ ảnh cũ quá cỡ lúc máy để yên */
};

/* Kéo mép phải của menu để đổi độ rộng, máy nhớ theo từng dự án. Bấm đúp hoặc Enter về mức đầu */
const KeoBen = {
  NHO: 200, TO: 320, DAU: 224,
  kep(n) { return Math.min(this.TO, Math.max(this.NHO, Math.round(+n) || this.DAU)); },
  lay() { return this.kep(nho.lay('rong-ben')); },
  o() { return html`<div class="ben-keo" role="separator" tabindex="0" aria-orientation="vertical" aria-label="Độ rộng menu" aria-valuemin="${this.NHO}" aria-valuemax="${this.TO}" title="Kéo để đổi độ rộng menu, bấm đúp để về như cũ"></div>`; },
  gan(goc) {
    const o = $('.ben-keo', goc); let rong, tu = null, cho = 0;
    const dat = n => { rong = this.kep(n); goc.style.setProperty('--rong-ben', rong + 'px'); goc.classList.toggle('hep', rong < this.DAU); o.setAttribute('aria-valuenow', rong); };
    const luu = () => { nho.dat('rong-ben', rong); dispatchEvent(new Event('resize')); }; /* biểu đồ, bảng tự đo lại chỗ */
    const thoi = () => { if (!tu) return; const doi = rong !== tu.rong; tu = null; o.classList.remove('dang'); if (doi) luu(); };
    dat(this.lay());
    o.addEventListener('pointerdown', e => { if (e.button) return; e.preventDefault(); o.setPointerCapture(e.pointerId); tu = { x: e.clientX, rong }; o.classList.add('dang'); });
    o.addEventListener('pointermove', e => { if (!tu) return; const n = tu.rong + e.clientX - tu.x; cancelAnimationFrame(cho); cho = requestAnimationFrame(() => tu && dat(n)); });
    o.addEventListener('pointerup', e => { if (tu) dat(tu.rong + e.clientX - tu.x); thoi(); });
    o.addEventListener('lostpointercapture', thoi);
    o.addEventListener('dblclick', () => { dat(this.DAU); luu(); });
    o.addEventListener('keydown', e => {
      const n = { ArrowLeft: rong - 8, ArrowRight: rong + 8, Home: this.NHO, End: this.TO, Enter: this.DAU }[e.key];
      if (n) { e.preventDefault(); dat(n); luu(); }
    });
  },
};

App._ve = async giuCuon => {
  const el = $('#trang'); if (!el || !App.me) return;
  const [id, qs] = location.hash.slice(1).split('?');
  const mo = cacNhom().flatMap(n => n[1]), k = mo.includes(id) || App.pages[id]?.ngoaiMenu && App.duocVao(id) ? id : mo.length ? manDau(mo) : '', luot = ++_luot;
  $$('[data-nav]').forEach(a => a.dataset.nav === k ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  $('.ben a.muc[aria-current]')?.scrollIntoView({ block: 'nearest' }); /* menu dài: mục đang mở luôn trong tầm nhìn */
  $('[data-them-man]')?.toggleAttribute('aria-current', !$('.duoi [data-nav][aria-current]')); /* màn không có ở thanh dưới thì sáng nút Thêm */
  document.documentElement.classList.toggle('khong-khach', !!k && !(App.pages[k].thanhKhach ?? MAN_KHACH.has(k)));
  if (!k) return ve(el, html`<div class="trang">${trong('Tài khoản chưa được mở màn hình nào', 'Nhờ quản lý chọn quyền cho vai trò của bạn.')}</div>`);
  document.title = App.pages[k].ten + ' · CRM ' + TEN_DA; $('.ten-man span').textContent = App.pages[k].ten;
  await App.veMan(k, Object.fromEntries(new URLSearchParams(qs)), { conDung: () => luot === _luot, giuCuon });
};

addEventListener('hashchange', () => { App.dongTim?.(); App._ve(); });
addEventListener('click', e => { if (!e.target.closest('.tim, [data-mo-tim]')) { const k = $('#kq-tim'); if (k) k.hidden = true; } });
addEventListener('keydown', e => { if (e.key === '/' && !e.target.closest('input,textarea,select,dialog')) { const o1 = [$('#tim'), ...$$('#trang input[type=search]')].find(x => x?.offsetParent); if (o1) { e.preventDefault(); o1.focus(); } } }); /* màn không có thanh trên thì phím / vào ô tìm của chính màn đó */
addEventListener('input', e => { if (e.target.matches?.('.o-ngay input')) e.target.nextElementSibling.textContent = thuNgay(e.target.value); });
/* Ô tiền tự thêm dấu chấm; chạm vùng tối thì đóng ngăn kéo */
addEventListener('input', e => { if (e.target.classList?.contains('o-tien')) { const n = e.target.value.replace(/\D/g, ''); e.target.value = n ? Number(n).toLocaleString('vi-VN') : ''; } });
addEventListener('mousedown', e => { if (e.target.matches?.('dialog.keo')) e.target.thuDong(); });
App.mo();
