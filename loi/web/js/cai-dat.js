'use strict';
/* Cài đặt: mỗi mục một quyền cd_ riêng, chọn mục bằng ?tab=. Mục Phân quyền nằm ở phan-quyen.js, Quy trình chăm lại ở quy-trinh.js */
(() => {
  const MUC = [
    ['chinh-sach', 'Chính sách', 'chat', 'Mức giảm, ưu đãi, đổi trả', () => App.co('cd_gia'), 'Bán hàng', 'vang', 'Lưu xong là áp dụng cho cả đội.'],
    ['quy-trinh', 'Quy trình chăm lại', 'lap', 'Ngày nào gọi khách, nói gì', () => App.co('cd_gia'), 'Bán hàng', 'ngoc', 'Đổi mốc là đổi lịch nhắc gọi khách của cả đội.'],
    ['ty-le-hoan', 'Tỷ lệ hoàn', 'lui', 'Mỗi kỳ một số, tính hoa hồng', () => App.co('cd_hoan'), 'Bán hàng', 'la', 'Sửa kỳ nào thì tỷ lệ ads, hoa hồng của kỳ đó tính lại ở mọi màn. Kỳ khác giữ nguyên.'],
    ['nhan-vien', 'Nhân viên', 'khach', 'Tài khoản, vai trò', () => App.co('cd_nhan_vien'), 'Con người', 'xanh', 'Đổi vai trò là đổi ngay phần người đó thấy và làm được.'],
    ['phan-quyen', 'Phân quyền', 'khoa', 'Mỗi vai trò thấy và làm được gì', () => App.me.role === 'quanly', 'Con người', 'do', 'Lưu xong là áp dụng ngay cho mọi người trong vai trò.'],
    ['nhan-dien', 'Bộ nhận diện', 'bang_mau', 'Màu, logo, kiểu dáng của dự án', () => App.me.role === 'quanly', 'Hệ thống', 'tim', 'Xem thử chỉ mình bạn thấy. Bấm Dùng cho dự án thì cả đội thấy sau khi tải lại trang.'],
    ['du-lieu', 'Dữ liệu và sao lưu', 'hop', document.documentElement.dataset.loai === 'dich_vu' ? 'Sao lưu, lấy lại dữ liệu cũ' : 'Sao lưu, nhập, xuất Excel', () => App.co('cd_du_lieu'), 'Hệ thống', 'la', document.documentElement.dataset.loai === 'dich_vu' ? 'Sao lưu không làm đổi dữ liệu đang dùng.' : 'Sao lưu và xuất tệp không làm đổi số liệu. Nhập và xóa thì có.'],
    ['nhat-ky', 'Nhật ký', 'dong_ho', 'Ai đã làm gì, lúc nào', () => App.co('cd_nhat_ky'), 'Hệ thống', 'xanh', 'Chỉ để xem lại, không sửa được.'],
  ];
  /* Từng việc nhỏ trong mỗi mục, để gõ là ra: [mục, tên, chữ hay gõ khác, ô cần đưa tới] */
  const VIEC = [
    ['chinh-sach', 'Mức sale tự giảm', 'giảm giá khuyến mại xin duyệt', 'giam_toi_da_sale'], ['chinh-sach', 'Khách trung thành từ mấy đơn', 'vip thân thiết', 'so_don_trung_thanh'], ['chinh-sach', 'Số lần gọi không nghe máy', 'gọi nhỡ gọi lại', 'so_lan_goi_nho'],
    ['chinh-sach', 'Nội dung ưu đãi', 'khuyến mại quà', 'chinh_sach_uu_dai'], ['chinh-sach', 'Nội dung đổi trả', 'bảo hành hoàn', 'chinh_sach_doi_tra'], ['chinh-sach', 'Nội dung giao hàng', 'phí ship vận chuyển', 'chinh_sach_giao_hang'],
    ['quy-trinh', 'Ngày gọi khách chưa mua', 'mốc lịch nhắc tư vấn', 'follow'], ['quy-trinh', 'Ngày gọi khách đã mua', 'mốc lịch nhắc chăm sóc', 'cskh'], ['quy-trinh', 'Ngày mời mua lại, lời nhắn mẫu', 'zalo tin nhắn', 'cskh'],
    ['ty-le-hoan', 'Tỷ lệ hoàn từng kỳ', 'phần trăm hoàn hoa hồng ads'],
    ['nhan-vien', 'Đổi vai trò, khóa tài khoản', 'nghỉ việc mật khẩu thêm người'], ['phan-quyen', 'Quyền xem, quyền sửa', 'mở màn hình báo cáo cho phép'], ['phan-quyen', 'Thêm, nhân bản vai trò', 'chức vụ'],
    ['nhan-dien', 'Đổi màu, logo của dự án', 'thương hiệu giao diện theme style font'], ['nhan-dien', 'Tạo bộ riêng từ logo, bảng màu', 'hướng dẫn nhận diện brand guideline'],
    ['du-lieu', 'Sao lưu ngay, lấy lại dữ liệu cũ', 'khôi phục backup'], ...(document.documentElement.dataset.loai === 'dich_vu' ? [] : [['du-lieu', 'Nhập khách từ Excel, xuất danh sách', 'tải tệp file'], ['du-lieu', 'Dữ liệu mẫu', 'xóa thử demo']]), ['nhat-ky', 'Xem ai đã sửa gì', 'lịch sử'],
  ];
  /* Người nghỉ thì phần đang giữ phải có người nhận: khách ở dự án bán lẻ, hạng mục ở dự án Dịch vụ */
  const giu1 = () => App.dv() ? 'hạng mục' : 'khách';
  const khongDau = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');

  App.page('cai-dat', {
    ten: 'Cài đặt', icon: 'caidat', quyen: ['cd_gia', 'cd_hoan', 'cd_nhan_vien', 'cd_du_lieu', 'cd_nhat_ky'],
    async render(el, q) {
      /* Sản phẩm đã tách thành màn riêng, đường dẫn cũ vẫn mở đúng chỗ */
      if (q.tab === 'san-pham') { location.replace('#san-pham'); return new Promise(r => setTimeout(r, 300)); }
      const muc = MUC.filter(m => m[4]()), chonTay = muc.some(m => m[0] === q.tab), [tab, ten, , , , , , anhHuong] = muc.find(m => m[0] === q.tab) || muc[0], nhieu = muc.length > 1;
      const o1 = ([k, t, i, mo, , , mau], chu = t, phu = mo, toi = '') => html`<a href="#cai-dat?tab=${k}${toi && '&toi=' + toi}" ${k === tab && !toi && chu === t ? html`aria-current="page"` : ''}><i class="o-icon ${mau}">${icon(i)}</i><span>${chu}<small>${phu}</small></span>${icon('phai')}</a>`;
      const danhMuc = () => [...new Set(muc.map(m => m[5]))].map(n => html`<h3>${n}</h3><div>${muc.filter(m => m[5] === n).map(m => o1(m))}</div>`);
      const timMuc = chu => {
        const tu = khongDau(chu).split(/\s+/).filter(Boolean), hop = s => { const k = khongDau(s); return tu.every(t => k.includes(t)); };
        if (!tu.length) return danhMuc();
        const kq = [...muc.filter(m => hop(m[1] + ' ' + m[3])).map(m => o1(m)), ...VIEC.filter(v => muc.some(m => m[0] === v[0]) && hop(v[1] + ' ' + v[2])).map(v => { const m = muc.find(x => x[0] === v[0]); return o1(m, v[1], 'Trong ' + m[1], v[3]); })];
        return kq.length ? html`<div class="tim-ra">${kq}</div>` : html`<p class="mo">Không có mục nào khớp</p>`;
      };
      /* Điện thoại: chưa chọn mục thì hiện danh sách mục, chọn rồi thì hiện nội dung kèm nút quay lại */
      ve(el, html`<div class="dau"><h1>Cài đặt</h1></div>
        <div class="cai-dat ${nhieu ? '' : 'mot-muc'} ${chonTay || !nhieu ? '' : 'chua-chon'}">
          ${nhieu ? html`<div class="cai-dat-ben"><label class="cai-dat-tim">${icon('tim')}<input type="search" data-tim-cd placeholder="Tìm mục cài đặt" aria-label="Tìm mục cài đặt" autocomplete="off"></label><nav class="cai-dat-muc" aria-label="Mục cài đặt">${danhMuc()}</nav><div data-bat-dau></div></div>` : ''}
          <section class="cai-dat-noi"><header class="cai-dat-dau">${nhieu ? html`<a class="nut-icon cai-dat-ve" href="#cai-dat" aria-label="Về danh sách cài đặt">${icon('trai')}</a>` : ''}<h2>${ten}</h2><div class="nhom-nut" data-nut></div><p>${anhHuong}</p></header><div data-than></div></section>
        </div>`);
      on(el, 'click', '[data-bat-dau-nhap]', (a, e) => { e.preventDefault(); App.nhapKhach(); });
      on(el, 'input', '[data-tim-cd]', i => ve($('.cai-dat-muc', el), html`${timMuc(i.value)}`));
      const noi = $('[data-than]', el), nut = $('[data-nut]', el);
      await Promise.all([
        { 'chinh-sach': veChinhSach, 'quy-trinh': App.veQuyTrinh, 'ty-le-hoan': veTyLeHoan, 'nhan-vien': veNhanVien, 'phan-quyen': App.vePhanQuyen, 'nhan-dien': App.veNhanDien, 'du-lieu': veDuLieu, 'nhat-ky': veNhatKy }[tab](noi, q, nut),
        nhieu && batDau($('[data-bat-dau]', el)),
      ]);
      /* Tới từ ô tìm: đưa đúng ô cần sửa vào giữa màn và làm sáng nhẹ */
      const dich = /^[a-z_]+$/.test(q.toi || '') && $(`[name=${q.toi}], [data-bo=${q.toi}]`, noi);
      if (dich) setTimeout(() => { if (!dich.isConnected) return; const k = dich.closest('.cai-dat-o') || dich; k.scrollIntoView({ block: 'center' }); k.classList.add('vua-doi'); if (dich.name && !dienThoai()) dich.focus({ preventScroll: true }); }, 80);
    },
  });

  /* ---------- Giữ lại khi rời đi mà chưa lưu ----------
     App.giuLai(vùng, hàm trả true khi đang có thay đổi). Dùng cho màn sửa ngay trên trang, không phải hộp thoại. App.giuLai() = bỏ giữ */
  let giu = null, dangHoi = false;
  App.giuLai = (el, ban) => { giu = el ? { el, ban } : null; };
  const dangDo = () => !!giu && giu.el.isConnected && giu.ban();
  addEventListener('beforeunload', e => { if (dangDo()) e.preventDefault(); });
  /* khoi-dong.js gọi trước khi vẽ màn mới; trả true là đang hỏi, chưa vẽ. Tệp này tải sau nên tự nghe hashchange thì chậm hơn lần vẽ */
  App.chanDi = e => {
    if (!dangDo()) return false;
    e.stopImmediatePropagation(); hoiDi(location.hash, e.oldURL); return true;
  };
  async function hoiDi(toi, cu) {
    history.replaceState(null, '', new URL(cu).hash || '#cai-dat');
    if (dangHoi) return;
    dangHoi = true;
    const bo = await App.hoi('Rời đi mà chưa lưu?', { nut: 'Bỏ thay đổi', nguy: true, giaiThich: 'Những thay đổi vừa rồi chưa được lưu.' });
    dangHoi = false;
    if (bo) { App.giuLai(); diHash(toi); }
  }

  /* ---------- Bắt đầu dùng: chỉ quản lý thấy, xong hết thì ẩn hẳn ---------- */
  async function batDau(el) {
    if (App.dv() || App.me.role !== 'quanly' || nho.lay('bat-dau-xong')) return;
    const [mau, { tong }] = await Promise.all([api.get('/api/mau/co'), api.get('/api/khach', { moi_trang: 1 })]);
    const buoc = [
      [App.meta.san_pham.length > 0 && App.meta.san_pham.every(s => s.gia_duyet), App.meta.san_pham.length ? 'Duyệt giá bán' : 'Thêm sản phẩm', 'san-pham'],
      [App.meta.users.some(u => u.active && !u.mau && u.id !== App.me.id), 'Thêm nhân viên', 'nhan-vien'],
      [tong > mau.so, 'Nhập khách từ Excel', 'du-lieu', 'nhap'],
      mau.co && [false, 'Xóa dữ liệu mẫu', 'du-lieu'],
    ].filter(Boolean);
    const xong = buoc.filter(b => b[0]).length;
    if (xong === buoc.length) return nho.dat('bat-dau-xong', '1');
    ve(el, html`<section class="cai-dat-bat-dau"><h3>Bắt đầu dùng <span class="mo so">${xong}/${buoc.length}</span></h3><ol>${buoc.map(([ok, t, k, nhap], i) => html`<li>
      ${ok ? html`${icon('xong')}<span class="mo">${t}<span class="an-chu"> (đã xong)</span></span>` : html`<b class="so">${i + 1}</b><a href="${k === 'nhan-vien' && App.trungTam ? '/' : k === 'san-pham' ? '#san-pham' : '#cai-dat?tab=' + k}" ${nhap ? 'data-bat-dau-nhap' : ''}>${t}</a>`}</li>`)}</ol></section>`);
  }

  const oTien = (name, v) => html`<span class="cai-dat-tien"><input class="o-tien" name="${name}" inputmode="numeric" autocomplete="off" value="${v === '' ? '' : fmt.so(v)}"><i>đ</i></span>`;

  /* Một ô cài đặt: hình, tên, đổi thì ảnh hưởng gì, ô nhập bên phải */
  const oDat = (i, mau, ten, anhHuong, o_) => html`<label class="cai-dat-o"><i class="o-icon ${mau}">${icon(i)}</i><span class="cai-dat-chu"><b>${ten}</b><small>${anhHuong}</small></span>${o_}</label>`;

  /* ---------- Chính sách ---------- */
  let formGia = null;
  async function veChinhSach(el) {
    const s = App.meta.settings, cu = formGia?.isConnected && dangDo() ? App.form(formGia) : null;
    ve(el, html`<form class="cai-dat-form" novalidate>
      <section class="khoi"><h2>Quy định</h2>
        ${oDat('tien', 'la', 'Sale tự giảm tối đa', 'Tính gộp cho mỗi khách trong một ngày. Giảm quá mức này thì sale phải xin duyệt. Để 0 là không được tự giảm.', oTien('giam_toi_da_sale', s.giam_toi_da_sale))}
        ${oDat('diem', 'vang', 'Thành khách trung thành khi đã nhận', 'Khách nhận đủ số đơn này được xếp vào Khách trung thành.', html`<span class="cai-dat-tien"><input type="number" name="so_don_trung_thanh" min="2" step="1" value="${s.so_don_trung_thanh}"><i>đơn</i></span>`)}
        ${oDat('goi', 'do', 'Thôi gọi lại hằng ngày sau khi không nghe máy', 'Chưa đủ số lần thì hôm sau nhắc gọi lại. Đủ rồi thì giãn ra, chuyển sang nhắn Zalo hoặc gọi thử.', html`<span class="cai-dat-tien"><input type="number" name="so_lan_goi_nho" min="1" step="1" value="${s.so_lan_goi_nho}"><i>lần</i></span>`)}</section>
      <section class="khoi"><h2>Lời sale được nói với khách</h2><p class="mo">Sale đọc phần này trong Trợ lý cuộc gọi. Để trống thì sale được nhắc hỏi quản lý trước khi hứa với khách.</p>
        <div class="cai-dat-loi-noi">
          ${[['Ưu đãi', 'chinh_sach_uu_dai', 'tien', 'la'], ['Đổi trả', 'chinh_sach_doi_tra', 'hai_chieu', 'vang'], ['Giao hàng', 'chinh_sach_giao_hang', 'xe', 'xanh']].map(([t, k, i, mau]) => html`<label class="cai-dat-o doc"><i class="o-icon ${mau}">${icon(i)}</i><b>${t}</b><textarea name="${k}" maxlength="2000" rows="5" placeholder="Chưa có">${s[k]}</textarea></label>`)}
        </div></section>
      <div class="cai-dat-luu" hidden><span>Có thay đổi chưa lưu</span><button type="button" class="nut" data-bo>Bỏ thay đổi</button><button class="nut chinh">Lưu</button></div>
    </form>`);
    const f = formGia = $('form', el), goc = App.form(f);
    const khac = () => { const d = App.form(f); return Object.keys(goc).some(k => d[k] !== goc[k]); };
    const xem = () => { $('.cai-dat-luu', f).hidden = !khac(); };
    /* Màn được vẽ lại khi đang sửa dở: điền lại chữ đang nhập */
    if (cu) for (const i of $$('[name]', f)) i.value = i.classList.contains('o-tien') ? fmt.so(cu[i.name]) : cu[i.name];
    xem();
    App.giuLai(f, khac);
    f.addEventListener('input', xem);
    on(f, 'click', '[data-bo]', () => { App.giuLai(); App.lamMoi(); });
    f.addEventListener('submit', async e => {
      e.preventDefault();
      await App.lam($('.cai-dat-luu .chinh', f), async () => {
        const d = App.form(f);
        for (const k in d) if (d[k] === goc[k]) delete d[k]; /* chỉ gửi mục đã đổi */
        if (!Object.keys(d).length) return;
        const so = (k, min, loi) => {
          if (!(k in d)) return;
          d[k] = Number(d[k]);
          if (!Number.isInteger(d[k]) || d[k] < min) { f.elements[k].focus(); throw new Error(loi); }
        };
        so('so_don_trung_thanh', 2, 'Số đơn để thành khách trung thành ít nhất là 2');
        so('so_lan_goi_nho', 1, 'Số lần gọi nhỡ ít nhất là 1');
        const kq = await api.post('/api/cai_dat/luu', d);
        App.meta.settings = kq.settings; App.cdV = kq.cd_v;
        App.giuLai();
        await App.lamMoi();
        App.toast('Đã lưu cài đặt');
      });
    });
  }

  /* ---------- Tỷ lệ hoàn từng kỳ: chỉ dự án có quyền cd_hoan ---------- */
  async function veTyLeHoan(el) {
    const { ds, toi_da } = await api.get('/api/ads/ty_le_hoan'), chu = v => v.toLocaleString('vi-VN', { maximumFractionDigits: 2, useGrouping: false });
    ve(el, html`<form class="cai-dat-form" novalidate><section class="khoi"><h2>Tỷ lệ hoàn từng kỳ</h2>
      ${ds.map(k => oDat('lich', k.nay ? 'la' : 'xanh', k.ten + (k.nay ? ', kỳ đang chạy' : k.tu > homNay() ? ', kỳ sau' : ''), `${fmt.ngay(k.tu)} đến ${fmt.ngay(k.den)}. ${k.dien ? 'Đã điền' : `Chưa điền, đang tạm dùng ${chu(k.hoan)}%`}`, html`<span class="cai-dat-tien"><input name="${k.tu}" inputmode="decimal" autocomplete="off" maxlength="6" value="${k.dien ? chu(k.hoan) : ''}" placeholder="${chu(k.hoan)}"><i>%</i></span>`))}</section>
      <div class="cai-dat-luu" hidden><span>Có thay đổi chưa lưu</span><button type="button" class="nut" data-bo>Bỏ thay đổi</button><button class="nut chinh">Lưu</button></div></form>`);
    const f = $('form', el), doi = () => $$('input', f).filter(i => i.value.trim() !== i.defaultValue), ten = i => ds.find(k => k.tu === i.name).ten;
    App.giuLai(f, () => doi().length > 0);
    f.addEventListener('input', () => { $('.cai-dat-luu', f).hidden = !doi().length; });
    on(f, 'click', '[data-bo]', () => { App.giuLai(); App.lamMoi(); });
    f.addEventListener('submit', async e => {
      e.preventDefault(); const d = doi(); if (!d.length) return;
      await App.lam($('.cai-dat-luu .chinh', f), async () => {
        for (const i of d) { const t = i.value.trim().replace('%', '').replace(',', '.'); if (!/^[0-9]+([.][0-9]+)?$/.test(t) || +t > toi_da) { i.focus(); throw new Error(`${ten(i)}: điền số từ 0 tới ${toi_da}, ví dụ 18 hoặc 18,5`); } }
        await api.post('/api/ads/ty_le_hoan', { ds: d.map(i => ({ ngay: i.name, so: i.value })) });
        App.giuLai(); await App.lamMoi(); App.toast(`Đã lưu tỷ lệ hoàn ${d.map(ten).join(', ')}. Kỳ khác giữ nguyên`);
      });
    });
  }

  /* ---------- Nhân viên ---------- */
  const locNV = { khoa: false, vai: '' }; /* giữ bộ lọc sau khi lưu */
  const tenVai = id => App.meta.vai_tro.find(v => v.id === id)?.ten || id;
  async function veNhanVien(el, q, nut) {
    const kq = await api.get('/api/nhan_vien'), { ds } = kq;
    if ('vai' in q) { locNV.vai = q.vai; locNV.khoa = !ds.some(u => u.role === q.vai && u.active); }
    /* Chạy sau Trung tâm thì tài khoản đăng nhập do Trung tâm giữ, ở đây chỉ đặt tên, vai trò, khóa */
    const tt = App.trungTam;
    if (tt) ve(nut, html`<a class="nut" href="/" title="Thêm người và đặt mật khẩu ở Trung tâm">${icon('ra')}Thêm người ở Trung tâm</a>`);
    else { ve(nut, html`<button type="button" class="nut chinh" data-them>${icon('them')}Thêm nhân viên</button>`); on(nut, 'click', '[data-them]', () => suaNV(null, kq)); }
    ve(el, html`<div class="loc"><div class="tab" role="group" aria-label="Tình trạng">${[[false, 'Đang dùng'], [true, 'Đã khóa']].map(([k, t]) => html`<button type="button" data-khoa="${k ? 1 : ''}">${t} ${dem(ds.filter(u => !u.active === k).length)}</button>`)}</div>
      ${chon('vai', App.meta.vai_tro.filter(v => ds.some(u => u.role === v.id)).map(v => [v.id, v.ten]), locNV.vai, { rong: 'Tất cả vai trò', nhan: 'Vai trò' })}</div><div class="bang the" data-bang></div>`);
    const loc = () => ds.filter(u => !u.active === locNV.khoa && (!locNV.vai || u.role === locNV.vai));
    const doi = App.chiaTrang($('[data-bang]', el), loc(), d1 => d1.length ? html`<table><thead><tr><th>Nhân viên</th><th>Vai trò</th><th class="phai-chu">${App.dv() ? 'Hạng mục đang giữ' : 'Khách phụ trách'}</th><th>Trạng thái</th><th><span class="an-chu">Thao tác</span></th></tr></thead>
      <tbody>${d1.map(u => html`<tr ${u.sua ? html`data-id="${u.id}"` : ''}>
        <td class="dau-the"><div class="co-dd">${ddNV(u.id, '') || chuDau(u.name)}<div><b>${u.name}</b>${u.id === App.me.id ? html` <span class="mo">(bạn)</span>` : ''}${tt ? '' : html`<small>${u.username || 'Chưa có tên đăng nhập'}</small>`}</div></div></td>
        <td data-nhan="Vai trò">${tenVai(u.role)}</td><td class="phai-chu so" data-nhan="${App.dv() ? 'Hạng mục đang giữ' : 'Khách phụ trách'}">${fmt.so(u.so_khach)}</td>
        <td data-nhan="Trạng thái" class="ca-dong ${u.active && (tt || u.co_mk) ? 'bo-dd' : ''}">${!u.active ? html`<span class="tt">Đã khóa</span>` : tt || u.co_mk ? html`<span class="tt tot">Đang dùng</span>` : html`<span class="tt chu-y">Chưa có mật khẩu</span>`}</td>
        <td class="goc-the phai-chu">${u.sua ? html`<button type="button" class="nut-icon" data-them-viec="${u.id}" aria-label="Thao tác với ${u.name}">${icon('ba_cham')}</button>` : html`<span class="cai-dat-khoa" title="Tài khoản có quyền cao hơn bạn, chỉ quản lý sửa được">${icon('khoa')}</span>`}</td></tr>`)}</tbody></table>`
      : trong(locNV.khoa ? 'Không có tài khoản nào bị khóa' : 'Không có nhân viên nào khớp'));
    const xem = () => $$('[data-khoa]', el).forEach(b => b.setAttribute('aria-pressed', !!b.dataset.khoa === locNV.khoa));
    xem();
    on(el, 'click', '[data-khoa]', b => { locNV.khoa = !!b.dataset.khoa; xem(); doi(loc()); });
    on(el, 'change', '[name=vai]', s => { locNV.vai = s.value; doi(loc()); });
    const tim = id => ds.find(u => u.id === +id);
    on(el, 'click', 'tr[data-id]', (r, e) => { if (!e.target.closest('button')) suaNV(tim(r.dataset.id), kq); });
    on(el, 'click', '[data-them-viec]', b => {
      const u = tim(b.dataset.themViec), minh = u.id === App.me.id;
      App.menu(b, [
        { ten: 'Sửa', icon: 'sua', lam: () => suaNV(u, kq) },
        !tt && !minh && u.active && { ten: u.co_mk ? 'Đổi mật khẩu' : 'Đặt mật khẩu', icon: 'khoa', lam: () => suaNV(u, kq, 'password') },
        App.co('cd_nhat_ky') && { ten: 'Xem nhật ký', icon: 'dong_ho', lam: () => App.diToi('cai-dat', { tab: 'nhat-ky', nv: u.id, ky: '7' }) },
        !minh && !u.chu && (u.active || u.mo_duoc) && (u.active ? { ten: 'Khóa tài khoản', icon: 'dong', do: true, lam: () => khoaNV(u, ds) } : { ten: 'Mở khóa', icon: 'xong', lam: () => doiKhoa(b, u, true) }),
      ]);
    });
  }

  const xongNV = async () => { await App.taiMeta(); await App.lamMoi(); };
  const doiKhoa = (nut, u, active) => App.lam(nut, async () => { await api.post('/api/nhan_vien/luu', { id: u.id, active }); await xongNV(); }, active ? 'Đã mở khóa tài khoản' : 'Đã khóa tài khoản');

  async function khoaNV(u, ds) {
    const giao = App.co('khach_giao', 'hm_giao');
    if (!u.so_khach || !giao) {
      if (await App.hoi(`Khóa tài khoản ${u.name}?`, { nut: 'Khóa tài khoản', nguy: true, giaiThich: 'Người này bị đăng xuất ngay và không vào được nữa.' + (u.so_khach ? ` ${fmt.so(u.so_khach)} ${App.dv() ? 'hạng mục họ đang giữ sẽ về chưa giao.' : 'khách vẫn đứng tên họ, hãy nhờ người có quyền chia khách giao lại.'}` : '') })) await doiKhoa(null, u, false);
      return;
    }
    const nhan = ds.filter(n => n.active && n.id !== u.id && (App.dv() || n.role === 'quanly' || App.meta.users.find(m => m.id === n.id)?.sale)).map(n => [n.id, `${n.name} (${tenVai(n.role).toLowerCase()})`]);
    const d = App.modal({
      tieuDe: `Khóa tài khoản ${u.name}?`, rong: 'nho', nut: 'Khóa tài khoản',
      than: html`<div class="luoi mot"><p class="mo">Người này bị đăng xuất ngay và không vào được nữa.</p>
        ${o(`Giao ${fmt.so(u.so_khach)} ${giu1()} của họ cho`, chon('giao_cho', [...nhan, ['0', App.dv() ? 'Chưa giao ai, tôi giao sau' : 'Để nguyên, tôi giao sau']], '', { rong: 'Chọn người nhận' }), { goi: App.dv() ? 'Chỉ chuyển hạng mục chưa xong' : 'Lịch hẹn của khách chuyển theo người nhận' })}</div>`,
      luu: async (f, dlg) => {
        if (!f.giao_cho) { $('select', dlg).focus(); throw new Error(`Chọn người nhận ${giu1()}`); }
        await api.post('/api/nhan_vien/luu', { id: u.id, active: false, giao_cho: +f.giao_cho });
        App.toast(+f.giao_cho ? `Đã khóa tài khoản và giao ${fmt.so(u.so_khach)} ${giu1()} cho ${App.tenNV(+f.giao_cho)}` : 'Đã khóa tài khoản');
        await xongNV();
      },
    });
    $('footer .chinh', d).classList.add('nguy');
  }

  function suaNV(u, { vai_tro }, nham) {
    const tt = App.trungTam, minh = u?.id === App.me.id, macDinh = ['sale', 'nv'].find(k => vai_tro.some(v => v.id === k)) || vai_tro[0]?.id;
    const dlg = App.modal({
      tieuDe: u ? u.name : 'Thêm nhân viên', nut: u ? 'Lưu' : 'Thêm nhân viên',
      than: html`<div class="luoi">
        ${o('Tên', html`<input name="name" maxlength="80" autocomplete="off" value="${u?.name || ''}">`, { bat: true })}
        ${tt ? '' : o('Tên đăng nhập', html`<input name="username" maxlength="40" autocomplete="off" autocapitalize="none" spellcheck="false" value="${u?.username || ''}">`, { bat: true, goi: 'Viết liền, không dấu' })}
        ${minh ? tt ? '' : html`<p class="mo ca">Đổi mật khẩu của bạn: bấm vào tên mình ${matchMedia('(max-width: 860px)').matches ? 'ở cuối menu, mở bằng nút ba gạch góc trên bên trái' : 'ở góc dưới bên trái'}.</p>` : html`
        ${o('Vai trò', chon('role', [...new Set([...(u ? [u.role] : []), ...(u?.chu ? [] : vai_tro.map(v => v.id))])].map(i => [i, tenVai(i)]), u?.role || macDinh), { goi: html`<span data-mo-ta></span>${u?.chu ? html`<span>Đây là Chủ hệ thống, không đổi vai được.</span>` : App.laChu() ? '' : html`<span> Vai quản lý, xem cả đội, xuất khách do Chủ hệ thống cấp.</span>`}` })}
        ${tt ? '' : o(u?.co_mk ? 'Mật khẩu mới' : 'Mật khẩu', html`<span class="cai-dat-mk"><input type="password" name="password" autocomplete="new-password" placeholder="${u?.co_mk ? 'Để trống nếu không đổi' : ''}"><button type="button" class="nut phu be" data-hien>Hiện</button></span>`, { goi: u?.co_mk ? 'Ít nhất 8 ký tự' : 'Ít nhất 8 ký tự. Để trống thì chưa đăng nhập được' })}
        <p class="nhac vang ca" data-luu-y hidden>${icon('canh')}<span></span></p>`}</div>`,
      mo: d => {
        const xem = () => {
          const id = $('[name=role]', d)?.value; if (!id) return;
          $('[data-mo-ta]', d).textContent = App.meta.vai_tro.find(v => v.id === id)?.mo_ta || '';
          const ket = !App.dv() && u?.so_khach && id !== u.role && id !== 'quanly' && !vai_tro.find(v => v.id === id)?.nhan_khach;
          $('[data-luu-y]', d).hidden = !ket; if (ket) $('[data-luu-y] span', d).textContent = `Vai trò này không được chia khách. ${fmt.so(u.so_khach)} khách vẫn đứng tên ${u.name}, nhớ giao cho người khác.`;
        };
        xem(); on(d, 'change', '[name=role]', xem);
        on(d, 'click', '[data-hien]', b => { const i = $('[name=password]', d), hien = i.type === 'password'; i.type = hien ? 'text' : 'password'; b.textContent = hien ? 'Ẩn' : 'Hiện'; });
      },
      luu: async (d, dlg) => {
        const sai = (k, loi) => { $(`[name=${k}]`, dlg).focus(); throw new Error(loi); };
        if (!d.name) sai('name', 'Nhập tên nhân viên');
        if (!tt) d.username = d.username.toLowerCase();
        const mauTrong = u && !u.co_mk && !d.username && !d.password; /* nhân viên mẫu chưa có tên đăng nhập */
        if (!tt && !mauTrong && !/^[a-z0-9._-]{3,40}$/.test(d.username)) sai('username', 'Tên đăng nhập viết liền, không dấu, từ 3 ký tự');
        /* App.form cắt khoảng trắng hai đầu, còn lúc đăng nhập cũng cắt như vậy nên khớp nhau */
        if (d.password && d.password.length < 8) sai('password', 'Mật khẩu cần ít nhất 8 ký tự');
        if (!d.password) delete d.password;
        await api.post('/api/nhan_vien/luu', { ...(u ? { id: u.id } : {}), ...d });
        App.toast(u ? 'Đã lưu nhân viên' : 'Đã thêm nhân viên');
        if (minh) return App.mo();
        await xongNV();
      },
    });
    if (nham) $(`[name=${nham}]`, dlg)?.focus();
  }

  /* ---------- Dữ liệu và sao lưu ---------- */
  async function veDuLieu(el) {
    const [mau, sl] = await Promise.all([api.get('/api/mau/co'), api.get('/api/sao_luu')]);
    const dong = (i, mau, ten, mo, nut) => html`<div class="cai-dat-dong"><span class="cai-dat-hinh o-icon ${mau}">${icon(i)}</span><div><h3>${ten}</h3><p class="mo">${mo}</p></div>${nut}</div>`;
    ve(el, html`<div class="cai-dat-form"><section class="khoi">
      ${sl.loi ? html`<div class="nhac do cai-dat-loi" role="alert">${icon('canh')}<span>${sl.loi}</span></div>` : ''}
      <div class="cai-dat-dong"><span class="cai-dat-hinh ${sl.loi || !sl.gan_nhat ? 'xau' : 'tot'}">${icon(sl.loi || !sl.gan_nhat ? 'canh' : 'xong')}</span><div><h3>${sl.gan_nhat ? `Đã sao lưu lúc ${fmt.gio(sl.gan_nhat)}` : 'Chưa có bản sao lưu nào'}</h3>
        <p class="mo">Tự sao lưu khi phần mềm đang mở.${sl.so_ban ? ` Đang giữ ${sl.so_ban} bản.` : ''}</p></div><button type="button" class="nut chinh" data-sao-luu>Sao lưu ngay</button></div>
      <details class="cai-dat-cach"><summary>Lấy lại dữ liệu cũ</summary><ol><li>Đóng cửa sổ CRM trên máy chủ.</li><li>Mở <b>KHOI-PHUC.bat</b>, gõ số thứ tự của bản cần lấy.</li><li>Mở lại bằng <b>MO-CRM.bat</b>.</li></ol>
        ${sl.thu_muc ? html`<p class="mo">Bản sao nằm ở <span class="cai-dat-duong">${sl.thu_muc}</span>. Thỉnh thoảng chép thư mục này sang USB để phòng hỏng máy.</p>` : ''}</details></section>
      ${App.dv() && !mau.co ? '' : html`<section class="khoi">
      ${App.co('khach_nhap') && !App.dv() ? dong('len', 'la', 'Nhập khách từ Excel, Google Sheet', 'Xem trước từng dòng rồi mới nhập. Số đã có thì bỏ qua.', html`<button type="button" class="nut" data-nhap>Nhập khách</button>`) : ''}
      ${App.co('khach_xuat') && !App.dv() ? dong('tai', 'xanh', 'Xuất danh sách khách', 'Tệp có số điện thoại khách, hãy giữ kín.', html`<button type="button" class="nut" data-xuat>Xuất Excel</button>`) : ''}
      ${!mau.co && !mau.tao_duoc ? '' : dong('hop', 'vang', 'Dữ liệu mẫu', mau.co ? `Đang có ${mau.so ? fmt.so(mau.so) + ' khách mẫu' : 'dữ liệu mẫu'}. Xóa trước khi dùng thật để số liệu đúng.` : 'Khách và nhân viên giả để tập dùng, không tính vào số của công ty. Xóa được bất cứ lúc nào.',
        mau.co ? html`<button type="button" class="nut" data-mau="xoa">Xóa dữ liệu mẫu</button>` : html`<button type="button" class="nut" data-mau="tao">Tạo dữ liệu mẫu</button>`)}
      </section>`}</div>`);
    on(el, 'click', '[data-sao-luu]', async b => { await App.lam(b, () => api.post('/api/sao_luu/ngay'), 'Đã sao lưu'); App.lamMoi(); });
    on(el, 'click', '[data-nhap]', () => App.nhapKhach());
    on(el, 'click', '[data-xuat]', b => App.lam(b, xuatKhach, 'Đã tải tệp danh sách khách'));
    on(el, 'click', '[data-mau]', async b => {
      const xoa = b.dataset.mau === 'xoa', m = xoa ? (await api.get('/api/mau/co')).xoa : null, n = (so, chu) => html`<b>${fmt.so(so)}</b> ${chu}`;
      if (!await App.hoi(xoa ? 'Xóa toàn bộ dữ liệu mẫu?' : 'Tạo dữ liệu mẫu?', {
        nut: xoa ? 'Xóa dữ liệu mẫu' : 'Tạo dữ liệu mẫu', nguy: xoa,
        giaiThich: !xoa ? 'Khách giả, đơn giả chỉ hiện trong dự án này, không tính vào số của công ty. Xóa trước khi nhập khách thật.'
          : !m ? 'Dữ liệu mẫu đã được xóa rồi.'
            : App.dv() ? html`Sẽ xóa hẳn ${n(m.hang_muc, 'hạng mục mẫu')}, ${n(m.nv, 'người mẫu')} cùng tri thức mẫu, kể cả phần bạn đã sửa. Hạng mục bạn tự thêm giữ nguyên. CRM sao lưu trước, không sao lưu được thì không xóa.`
              : html`Sẽ xóa hẳn ${n(m.khach, 'khách')}, ${n(m.don, 'đơn')}, ${n(m.nv, 'nhân viên')} và ${n(m.phieu, 'phiếu chấm')} mẫu, kể cả phần bạn đã sửa trên đó. ${m.giu_khach ? html`Giữ lại ${n(m.giu_khach, 'khách mẫu')} đã được sửa thành khách thật hoặc đã lên đơn, cùng các đơn đó. ` : ''}${m.that ? html`${n(m.that, 'khách thật')} giữ nguyên.` : m.giu_khach ? '' : 'Dự án chưa có khách thật nào.'}${m.ve_chua_giao ? html` ${n(m.ve_chua_giao, 'khách thật')} đang giao cho nhân viên mẫu sẽ về mục chưa giao.` : ''}${m.giu ? html` Giữ lại ${n(m.giu, 'nhân viên mẫu')} đang đứng tên phiếu thật.` : ''} CRM sao lưu trước, không sao lưu được thì không xóa.`,
      })) return;
      /* App.mo dựng lại cả khung để nhãn "Có dữ liệu mẫu" trên thanh đầu đổi theo */
      await App.lam(b, async () => { await api.post('/api/mau/' + b.dataset.mau); await App.mo(); }, xoa ? 'Đã xóa dữ liệu mẫu' : 'Đã tạo dữ liệu mẫu');
    });
  }

  async function xuatKhach() {
    let r;
    try { r = await fetch(GOC + '/api/xuat/khach'); } catch { throw new Error('Mất kết nối với máy chủ CRM'); }
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).loi || 'Chưa xuất được danh sách');
    const a = document.createElement('a'), url = URL.createObjectURL(await r.blob());
    a.href = url; a.download = `khach-${App.meta.du_an.ma}-${homNay()}.xlsx`;
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  }

  /* ---------- Nhật ký ---------- */
  async function veNhatKy(el, q) {
    const trang = Math.max(1, parseInt(q.trang, 10) || 1), moi = soDong(), nv = q.nv || '', [k, tu, den] = ky.doc(q);
    const di = them => App.diToi('cai-dat', Object.fromEntries(Object.entries({ tab: 'nhat-ky', nv, ...ky.q(k, tu, den), ...them }).filter(([, v]) => v)));
    const d = await api.get('/api/nhat_ky', { trang, moi_trang: moi, user_id: nv, tu, den });
    const ngay = Object.entries(d.ds.reduce((a, n) => { (a[n.created.slice(0, 10)] ||= []).push(n); return a; }, {})), xemKhach = App.co('xem_het') && App.co(...(App.meta.man_khach || ['khach']));
    ve(el, html`${thanhKy(k, tu, den, { them: chon('nv', App.meta.users.map(u => [u.id, u.active ? u.name : u.name + ' (đã khóa)']), nv, { rong: 'Tất cả nhân viên', nhan: 'Nhân viên' }) })}
      <div class="bang cai-dat-nk">${phanTrang({ tong: d.tong, trang, moi })}${ngay.length ? ngay.map(([ng, ds]) => html`<h3>${ng === homNay() ? 'Hôm nay' : thuNgay(ng)}</h3><ul>${ds.map(n => html`<li>
        <time class="so mo">${n.created.slice(11, 16)}</time>${ddNV(n.user_id) || chuDau(n.user_name || '?', 'be')}
        <div><p><b>${n.user_name || 'Không rõ'}</b> ${n.viec}${n.khach ? html` · ${xemKhach ? html`<button type="button" data-khach="${n.customer_id}">${n.khach}</button>` : n.khach}` : ''}</p>${n.chi_tiet ? html`<p class="mo cai-dat-ct" title="Bấm để xem đủ">${n.chi_tiet}</p>` : ''}</div></li>`)}</ul>`)
        : trong(k === 'nay' ? 'Hôm nay chưa có gì trong nhật ký' : 'Khoảng ngày này chưa có gì trong nhật ký', nv ? 'Đang lọc riêng một nhân viên.' : '', k === 'thang' ? '' : html`<button type="button" class="nut" data-thang>Xem tháng này</button>`)}</div>`);
    $('.thanh-ky select', el).classList.toggle('dang-loc', !!nv);
    ganKy(el, r => di({ tu: '', den: '', ...ky.q(r.ky, r.tu, r.den) }));
    on(el, 'change', '.thanh-ky [name=nv]', s => di({ nv: s.value }));
    on(el, 'click', '[data-thang]', () => di({ ky: 'thang', tu: '', den: '' }));
    on(el, 'click', '[data-trang]', b => di({ trang: +b.dataset.trang > 1 ? b.dataset.trang : '' }));
    on(el, 'change', '[name=moi]', () => di({}));
    on(el, 'click', '.cai-dat-ct', p => p.classList.toggle('mo-het'));
    on(el, 'click', '[data-khach]', b => App.moKhach(+b.dataset.khach));
  }
})();
