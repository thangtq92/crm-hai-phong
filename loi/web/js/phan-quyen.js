'use strict';
/* Cài đặt > Phân quyền: App.vePhanQuyen(vùng, tham số, vùng nút). Danh mục quyền do máy chủ trả (crm/quyen.py), tệp này không chép lại */
(() => {
  const HINH = { 'Phạm vi': 'dich', 'Màn hình': 'cot', 'Báo cáo': 'bieudo', 'Khách hàng': 'khach', 'Đơn hàng và chăm sóc': 'don', 'Marketing': 'loa', 'Hạng mục': 'viec', 'Kho tri thức': 'hop', 'Cài đặt': 'caidat' };
  const LOAI = { xem: ['Quyền xem', 'Xem'], sua: ['Quyền sửa', 'Sửa'] };
  /* Máy chủ buộc quyền nào đi kèm "Thêm và sửa dữ liệu" thì đó là quyền sửa. Được chia khách không phải xem, cũng không phải sửa */
  const loai = q => q.khoa === 'ghi' || q.can.includes('ghi') ? 'sua' : q.khoa === 'nhan_khach' ? '' : 'xem';
  let S = null; /* { el, ds, nhom, mac_dinh, ma, nhap:Set, soSanh, mo:Set } */

  const vai = () => S.ds.find(v => v.id === S.ma);
  const moiQuyen = () => S.nhom.flatMap(n => n.quyen);
  const ten = k => moiQuyen().find(q => q.khoa === k).ten;
  /* Quyền chỉ Chủ hệ thống cấp được. Vai đang có thì người khác vẫn tắt được, tắt rồi chỉ Chủ bật lại */
  const giu = k => !S.chu && S.chu_cap.includes(k) && !vai().quyen.includes(k);
  const chan = k => vai().khoa ? !(S.chu && k === S.chu_giu) : giu(k);
  const soDoi = () => { const g = new Set(vai().quyen); return moiQuyen().filter(q => g.has(q.khoa) !== S.nhap.has(q.khoa)).length; };
  const ban = () => !!S && soDoi() > 0;
  const coDo = () => S?.el.isConnected && ban();

  App.vePhanQuyen = async (el, q, nut) => {
    const d = await api.get('/api/vai_tro'), giu = coDo() ? S : null; /* màn bị vẽ lại khi đang sửa dở thì giữ phần đang sửa */
    d.nhom.sort((a, b) => (b.ten === 'Phạm vi') - (a.ten === 'Phạm vi')); /* phạm vi quyết định các quyền khác nên đứng đầu */
    const ma = [giu?.ma, q.vai, S?.ma].find(m => d.ds.some(v => v.id === m)) || d.ds.find(v => !v.khoa)?.id || d.ds[0].id;
    S = { ...d, el, nut, ma, soSanh: giu ? giu.soSanh : q.xem === 'so-sanh', mo: S?.mo || new Set(['Phạm vi']), khac: S?.khac || false };
    S.nhap = giu?.ma === ma ? giu.nhap : new Set(vai().quyen);
    App.giuLai(el, ban);
    ve(nut, html`<div class="tab" role="group" aria-label="Cách xem"><button type="button" data-xem="">Vai trò</button><button type="button" data-xem="1">So sánh</button></div><button type="button" class="nut phan-quyen-them" data-them title="Thêm vai trò" aria-label="Thêm vai trò">${icon('them')}<span>Thêm vai trò</span></button>`);
    on(nut, 'click', '[data-xem]', b => { S.soSanh = !!b.dataset.xem; veHet(); });
    on(nut, 'click', '[data-them]', () => themVai(['sale', 'nv'].find(k => S.ds.some(v => v.id === k)) || S.ma));
    on(el, 'click', '[data-vai]', async b => {
      if (b.dataset.vai === S.ma && !S.soSanh) return;
      if (b.dataset.vai !== S.ma && ban() && !await App.hoi(`Bỏ thay đổi của ${vai().ten}?`, { nut: 'Bỏ thay đổi', nguy: true, giaiThich: 'Những thay đổi vừa rồi chưa được lưu.' })) return;
      if (b.dataset.vai !== S.ma) mo(b.dataset.vai);
      S.soSanh = false; veHet();
    });
    on(el, 'change', '[data-q]', i => bat([i.dataset.q], i.checked));
    on(el, 'change', '[data-ca]', i => bat(S.nhom[i.dataset.ca].quyen.map(q => q.khoa), i.checked));
    on(el, 'click', '[data-mo]', b => { const n = b.dataset.mo, h = b.closest('.phan-quyen-nhom'); S.mo.has(n) ? S.mo.delete(n) : S.mo.add(n); h.classList.toggle('mo-ra', S.mo.has(n)); b.setAttribute('aria-expanded', S.mo.has(n)); });
    on(el, 'click', '[data-mo-het]', () => { const het = S.nhom.every(n => S.mo.has(n.ten)); S.mo = new Set(het ? [] : S.nhom.map(n => n.ten)); $$('.phan-quyen-nhom', el).forEach(h => { h.classList.toggle('mo-ra', !het); $('[data-mo]', h).setAttribute('aria-expanded', String(!het)); }); });
    on(el, 'click', '[data-thu]', xemThu);
    on(el, 'click', '[data-viec]', menuVai);
    on(el, 'click', '[data-bo]', () => { mo(S.ma); dongBo(); });
    on(el, 'click', '[data-luu]', luu);
    on(el, 'change', '[data-khac]', i => { S.khac = i.checked; veHet(); });
    veHet();
  };

  function mo(ma) { S.ma = ma; S.kem = ''; S.nhap = new Set(vai().quyen); }

  function veHet() {
    const p = new URLSearchParams({ tab: 'phan-quyen', vai: S.ma, ...(S.soSanh ? { xem: 'so-sanh' } : {}) });
    if (location.hash.startsWith('#cai-dat')) history.replaceState(null, '', '#cai-dat?' + p); /* đổi đường dẫn mà không vẽ lại màn */
    $$('[data-xem]', S.nut).forEach(b => b.setAttribute('aria-pressed', !!b.dataset.xem === S.soSanh));
    S.soSanh ? veSoSanh() : veVai();
  }

  /* ---------- Quyền của một vai trò ---------- */
  function veVai() {
    const v = vai(), nguoi = App.meta.users.filter(u => u.role === v.id && u.active);
    ve(S.el, html`<div class="phan-quyen">
      <nav class="phan-quyen-ds" aria-label="Vai trò">${S.ds.map(x => html`<button type="button" data-vai="${x.id}" ${x.id === v.id ? html`aria-current="true"` : ''}><b>${x.ten}</b><small>${x.so_nguoi ? x.so_nguoi + ' người' : 'Chưa có ai'}</small>${x.khoa ? icon('khoa') : ''}</button>`)}</nav>
      <div class="phan-quyen-ct">
        <div class="phan-quyen-dau"><div><h3>${v.ten}</h3>${v.mo_ta ? html`<p class="mo">${v.mo_ta}</p>` : ''}</div>
          ${nguoi.length ? html`<span class="phan-quyen-nguoi" title="${nguoi.map(u => u.name).join(', ')}">${nguoi.slice(0, 4).map(u => chuDau(u.name, 'be'))}${nguoi.length > 4 ? html`<span class="dd be">+${nguoi.length - 4}</span>` : ''}</span>` : ''}
          <button type="button" class="nut-icon" data-mo-het title="Mở hết hoặc gập hết các nhóm" aria-label="Mở hết hoặc gập hết các nhóm">${icon('gap')}</button><button type="button" class="nut" data-thu>Xem thử</button><button type="button" class="nut-icon" data-viec aria-label="Thao tác với vai trò ${v.ten}">${icon('ba_cham')}</button></div>
        ${v.khoa ? html`<p class="nhac">${icon('khoa')}<span>Quản lý luôn đủ quyền, để lúc nào cũng còn người mở lại được quyền cho người khác. Muốn bớt quyền ai, hãy đổi vai trò của người đó.${S.chu ? html` Riêng ${ten(S.chu_giu)} thì bạn bật, tắt được ở nhóm Cài đặt.` : ''}</span></p>` : S.chu ? '' : html`<p class="nhac">${icon('khoa')}<span>Chỉ Chủ hệ thống cấp được: ${S.chu_cap.map(ten).join(', ')}.</span></p>`}
        <div class="phan-quyen-tom">${Object.entries(LOAI).map(([k, [t]]) => html`<div class="${k}"><i class="o-icon">${icon(k === 'xem' ? 'tim' : 'sua')}</i><div><b>${t} <span class="so" data-tom="${k}"></span></b><span class="bc-vach"><i></i></span><small data-tom-chu="${k}"></small></div></div>`)}</div>
        ${S.nhom.map((n, i) => html`<section class="phan-quyen-nhom ${S.mo.has(n.ten) ? 'mo-ra' : ''}"><header>
          <button type="button" data-mo="${n.ten}" aria-expanded="${String(S.mo.has(n.ten))}">${icon(HINH[n.ten] || 'caidat')}<b>${n.ten}</b><span class="phan-quyen-dem" data-so="${i}"></span>${icon('phai')}</button>
          <label class="cong-tac" title="Bật hoặc tắt cả nhóm"><span class="an-chu">Cả nhóm ${n.ten}</span><input type="checkbox" role="switch" data-ca="${i}" ${v.khoa ? 'disabled' : ''}></label></header>
          <div class="phan-quyen-o">${['xem', 'sua', ''].map(k => [k, n.quyen.filter(q => loai(q) === k)]).filter(x => x[1].length).map(([k, ds]) => html`<div class="phan-quyen-loai ${ds.length === 1 ? 'mot' : ''}">${k ? html`<h4 class="${k}">${LOAI[k][0]}</h4>` : html`<h4>Vai trò trong đội</h4>`}${ds.map(q => html`<label class="cong-tac"><span>${q.ten}${q.giai ? html`<small>${q.giai}</small>` : ''}</span><input type="checkbox" role="switch" data-q="${q.khoa}" ${chan(q.khoa) ? 'disabled' : ''}></label>`)}</div>`)}</div></section>`)}
        <div class="cai-dat-luu" hidden><span data-doi></span><button type="button" class="nut" data-bo>Bỏ thay đổi</button><button type="button" class="nut chinh" data-luu>Lưu</button></div>
      </div></div>`);
    dongBo();
    /* Điện thoại: danh sách vai trò vuốt ngang, đưa vai trò đang chọn vào tầm nhìn */
    const dua = (lan = 0) => {
      const b = $('.phan-quyen-ds [aria-current]', S.el), h = b?.parentElement;
      if (!h?.isConnected) return lan < 20 && setTimeout(dua, 50, lan + 1); /* lần vẽ đầu, màn chưa được gắn vào trang */
      if (h.scrollWidth > h.clientWidth) h.scrollLeft += b.getBoundingClientRect().left - h.getBoundingClientRect().left - 40;
    };
    dua();
  }

  /* [[loại, đang bật, tổng]] */
  const dem2 = ds => Object.keys(LOAI).map(k => { const c = ds.filter(q => loai(q) === k); return [k, c.filter(q => S.nhap.has(q.khoa)).length, c.length]; });

  /* Đưa S.nhap ra màn, không vẽ lại để giữ chỗ đang bấm */
  function dongBo() {
    const goc = new Set(vai().quyen), n = soDoi();
    for (const i of $$('[data-q]', S.el)) { i.checked = S.nhap.has(i.dataset.q); i.closest('label').classList.toggle('quyen-doi', i.checked !== goc.has(i.dataset.q)); }
    S.nhom.forEach((g, i) => {
      const co = g.quyen.filter(q => S.nhap.has(q.khoa)).length, ca = $(`[data-ca="${i}"]`, S.el);
      ca.checked = co === g.quyen.length; ca.indeterminate = co > 0 && !ca.checked;
      ve($(`[data-so="${i}"]`, S.el), html`${dem2(g.quyen).filter(x => x[2]).map(([k, c, t]) => html`<em class="${c ? k : ''} so">${LOAI[k][1]} ${c}/${t}</em>`)}`);
    });
    const ghi = S.nhap.has('ghi');
    for (const [k, c, t] of dem2(moiQuyen())) {
      $(`[data-tom=${k}]`, S.el).textContent = `${c}/${t}`; $(`.phan-quyen-tom .${k} .bc-vach i`, S.el).style.width = c / t * 100 + '%';
      $(`[data-tom-chu=${k}]`, S.el).textContent = k === 'xem' ? S.nhap.has('xem_het') ? App.dv() ? 'Thấy mọi hạng mục' : 'Thấy khách và số liệu cả đội' : 'Chỉ thấy phần mình phụ trách' : ghi ? 'Sửa được ở những màn đang mở' : 'Chỉ xem, không lưu được gì';
    }
    $('.cai-dat-luu', S.el).hidden = !n;
    const so = vai().so_nguoi;
    ve($('[data-doi]', S.el), html`<b>${n} thay đổi</b>${S.kem || so ? html`<small class="mo">${S.kem || `Áp dụng ngay cho ${so} người`}</small>` : ''}`);
    $('.phan-quyen-ds [aria-current]', S.el).classList.toggle('quyen-doi', n > 0);
  }

  /* Bật thì bật luôn quyền đi kèm; tắt thì tắt luôn những quyền cần nó */
  function bat(khoa, len) {
    const duoc = k => !giu(k) && moiQuyen().find(q => q.khoa === k).can.every(c => S.nhap.has(c) || duoc(c));
    const xin = khoa; if (len) khoa = khoa.filter(k => S.nhap.has(k) || duoc(k));
    const them = new Set(), di = k => {
      if (len === S.nhap.has(k)) return;
      len ? S.nhap.add(k) : S.nhap.delete(k);
      if (!khoa.includes(k)) them.add(k);
      if (len) moiQuyen().find(q => q.khoa === k).can.forEach(di);
      else moiQuyen().filter(q => q.can.includes(k)).forEach(q => di(q.khoa));
    };
    khoa.forEach(di);
    /* Báo ngay trong thanh lưu: thông báo nổi sẽ che nút Lưu trên điện thoại */
    S.kem = them.size ? `${len ? 'Bật kèm' : 'Tắt kèm'} ${them.size > 2 ? `${them.size} quyền liên quan` : [...them].map(ten).join(', ')}` : '';
    if (khoa.length < xin.length) App.toast('Có quyền chỉ Chủ hệ thống cấp được nên chưa bật');
    dongBo();
  }

  async function luu(b) {
    const v = vai();
    await App.lam(b, async () => {
      await api.post('/api/vai_tro/luu', { id: v.id, ten: v.ten, mo_ta: v.mo_ta, quyen: [...S.nhap] });
      await taiLai(v.id);
    }, `Đã lưu quyền của ${v.ten}`);
  }

  /* Tải lại từ máy chủ rồi mở vai trò ma. giuNhap: đổi tên thì không mất quyền đang sửa dở */
  async function taiLai(ma, giuNhap) {
    const [d] = await Promise.all([api.get('/api/vai_tro'), App.taiMeta()]);
    S.ds = d.ds;
    if (giuNhap) S.ma = ma; else mo(S.ds.some(v => v.id === ma) ? ma : S.ds.find(v => !v.khoa)?.id || 'quanly');
    veHet();
  }

  /* ---------- Thêm, nhân bản, đổi tên, đặt lại, xóa ---------- */
  function menuVai(b) {
    const v = vai(), md = S.mac_dinh[v.id];
    App.menu(b, [
      !v.khoa && { ten: 'Đổi tên', icon: 'sua', lam: doiTen },
      { ten: 'Nhân bản', icon: 'chep', lam: () => themVai(v.id, true) },
      !v.khoa && md && { ten: 'Đặt lại như ban đầu', icon: 'lui', lam: () => {
        S.nhap = new Set(md); S.kem = 'Đã đặt lại, bấm Lưu để áp dụng'; dongBo();
        if (!ban()) App.toast('Vai trò này đang đúng như ban đầu');
      } },
      !v.khoa && !v.co_san && { ten: 'Xóa vai trò', icon: 'xoa', do: true, lam: xoa },
    ]);
  }

  const oTen = (t = '', mo = '') => html`${o('Tên vai trò', html`<input name="ten" maxlength="40" autocomplete="off" value="${t}">`, { bat: true })}${o('Mô tả ngắn', html`<input name="mo_ta" maxlength="100" autocomplete="off" value="${mo}" placeholder="Ví dụ: Lo giao hàng, thu tiền">`)}`;
  const canTen = (f, dlg) => { if (!f.ten) { $('[name=ten]', dlg).focus(); throw new Error('Nhập tên vai trò'); } };

  async function themVai(tu, banSao) {
    if (ban() && !await App.hoi(`Bỏ thay đổi của ${vai().ten}?`, { nut: 'Bỏ thay đổi', nguy: true, giaiThich: 'Lưu trước nếu bạn muốn giữ những thay đổi vừa rồi.' })) return;
    const g = S.ds.find(v => v.id === tu);
    App.modal({
      tieuDe: banSao ? `Nhân bản ${g.ten}` : 'Thêm vai trò', rong: 'nho', nut: banSao ? 'Nhân bản' : 'Thêm vai trò',
      than: html`<div class="luoi mot">${banSao ? oTen(g.ten + ' (bản sao)', g.mo_ta) : html`${oTen()}${o('Bắt đầu từ quyền của', chon('tu', S.ds.map(v => [v.id, v.ten]), tu), { goi: 'Thêm xong bạn bật tắt lại từng quyền' })}`}</div>`,
      mo: d => banSao && $('[name=ten]', d).select(),
      luu: async (f, dlg) => {
        canTen(f, dlg);
        const { id } = await api.post('/api/vai_tro/luu', { ten: f.ten, mo_ta: f.mo_ta, quyen: S.ds.find(v => v.id === (f.tu || tu)).quyen });
        S.soSanh = false; await taiLai(id);
        App.toast(`Đã thêm vai trò ${f.ten}`);
      },
    });
  }

  function doiTen() {
    const v = vai();
    App.modal({
      tieuDe: 'Đổi tên vai trò', rong: 'nho', than: html`<div class="luoi mot">${oTen(v.ten, v.mo_ta)}</div>`,
      luu: async (f, dlg) => { canTen(f, dlg); await api.post('/api/vai_tro/luu', { id: v.id, ten: f.ten, mo_ta: f.mo_ta, quyen: v.quyen }); await taiLai(v.id, true); App.toast('Đã đổi tên'); },
    });
  }

  async function xoa(b) {
    const v = vai(), khoa = v.so_tk - v.so_nguoi;
    if (v.so_tk) {
      if (await App.hoi(`Chưa xóa được ${v.ten}`, { nut: 'Xem nhân viên', giaiThich: `Còn ${v.so_tk} tài khoản dùng vai trò này${khoa ? ` (${khoa} đã khóa)` : ''}. Đổi vai trò cho họ trước rồi quay lại xóa.` })) App.diToi('cai-dat', { tab: 'nhan-vien', vai: v.id });
      return;
    }
    if (!await App.hoi(`Xóa vai trò ${v.ten}?`, { nut: 'Xóa vai trò', nguy: true, giaiThich: 'Không lấy lại được. Chưa có tài khoản nào dùng vai trò này.' })) return;
    await App.lam(b, async () => { await api.post('/api/vai_tro/xoa', { id: v.id }); await taiLai(); }, 'Đã xóa vai trò');
  }

  /* ---------- Xem thử: menu và việc làm được, tính từ quyền đang bật trên màn (kể cả chưa lưu) ---------- */
  function xemThu() {
    const v = vai(), co = k => S.nhap.has(k), man = id => App.pages[id] && !App.meta.du_an.tat_man?.includes(id) && (App.pages[id].quyen || [id]).some(co) && (App.pages[id].kem || []).every(co);
    const nhom = cacNhom(man), coMan = nhom.flatMap(n => n[1]), dau = [co('nhan_khach') && !co('xem_het') ? 'viec' : 'dashboard', 'viec'].find(i => coMan.includes(i)) || coMan[0];
    const viec = S.nhom.filter(n => !['Phạm vi', 'Màn hình', 'Báo cáo'].includes(n.ten)).flatMap(n => n.quyen), duoc = viec.filter(q => co(q.khoa)), khong = viec.filter(q => !co(q.khoa));
    const bc = (S.nhom.find(n => n.ten === 'Báo cáo')?.quyen || []).filter(q => co(q.khoa));
    const ds = (i, lop, x) => html`<ul class="${lop}">${x.map(t => html`<li>${icon(i)}${t}</li>`)}</ul>`;
    App.modal({
      tieuDe: `${v.ten} sẽ thấy`, rong: 'phan-quyen-thu', than: html`<div class="phan-quyen-hai">
        <div class="phan-quyen-menu" aria-label="Menu của ${v.ten}">${nhom.length ? nhom.map(([t, m]) => html`<h4>${t}</h4>${m.map(id => html`<span class="${id === dau ? 'vao' : ''}">${icon(App.pages[id].icon)}${App.pages[id].ten}</span>`)}`) : html`<p>Chưa có màn hình nào</p>`}</div>
        <div class="phan-quyen-lam">
          <h4>Phạm vi</h4>${ds(co('xem_het') ? 'khach' : 'nguoi', '', [App.dv() ? co('xem_het') ? 'Mọi hạng mục của dự án' : 'Chỉ phần được giao' : co('xem_het') ? 'Khách và số liệu cả đội' : 'Chỉ khách của mình'])}${ds(co('ghi') ? 'sua' : 'khoa', '', [co('ghi') ? 'Thêm và sửa được' : 'Chỉ xem, không sửa được gì'])}
          ${bc.length ? html`<h4>${App.meta.du_an.tat_man?.includes('bao-cao') ? 'Số trên Dashboard' : 'Báo cáo'}</h4><p>${bc.map(q => q.ten).join(', ')}</p>` : ''}
          ${duoc.length ? html`<h4>Làm được</h4>${ds('xong', 'duoc', duoc.map(q => q.ten))}` : ''}
          ${khong.length ? html`<h4>Không làm được</h4><p class="mo">${khong.map(q => q.ten).join(', ')}${v.khoa ? '' : ', Phân quyền'}</p>` : ''}
        </div></div>`,
    });
  }

  /* ---------- So sánh các vai trò ---------- */
  function veSoSanh() {
    const co = v => v.id === S.ma ? S.nhap : new Set(v.quyen), cot = S.ds.map(v => [v, co(v)]), thuong = cot.filter(([v]) => !v.khoa);
    /* Quản lý luôn đủ quyền nên không tính khi tìm chỗ khác nhau */
    const nhom = S.nhom.map(n => [n.ten, n.quyen.filter(q => !S.khac || new Set(thuong.map(([, c]) => c.has(q.khoa))).size > 1)]).filter(n => n[1].length);
    ve(S.el, html`<div class="phan-quyen-ss-dau"><label class="cong-tac"><input type="checkbox" role="switch" data-khac ${S.khac ? 'checked' : ''}><span>Chỉ hiện chỗ khác nhau</span></label>${ban() ? html`<span class="tt chu-y">${vai().ten}: ${soDoi()} thay đổi chưa lưu</span>` : ''}</div>
      ${nhom.length && dienThoai() ? nhom.map(([t, ds]) => html`<section class="khoi phan-quyen-ai"><h3>${t}</h3><ul>${ds.map(q => {
        const co_ = thuong.filter(([, c]) => c.has(q.khoa)), l = loai(q);
        return html`<li><p>${q.ten}${l ? html`<em class="${l}">${LOAI[l][1]}</em>` : ''}</p><div>${!co_.length ? html`<span class="mo">Chỉ Quản lý</span>` : co_.length === thuong.length ? html`<span class="tt tot">Mọi vai trò</span>` : co_.map(([v]) => html`<button type="button" data-vai="${v.id}">${v.ten}</button>`)}</div></li>`;
      })}</ul></section>`)
      : nhom.length ? html`<div class="bang phan-quyen-ss" tabindex="0" role="region" aria-label="So sánh các vai trò"><table><thead><tr><th><span class="an-chu">Quyền</span></th>${cot.map(([v, c]) => html`<th scope="col"><button type="button" data-vai="${v.id}" title="Mở quyền của ${v.ten}">${v.ten}<small class="so">${c.size} quyền</small></button></th>`)}</tr></thead>
        ${nhom.map(([t, ds]) => html`<tbody><tr class="nhom"><th scope="rowgroup">${t}</th><td colspan="${cot.length}"></td></tr>${ds.map(q => html`<tr><th scope="row"><span>${q.ten}${loai(q) ? html`<em class="${loai(q)}">${LOAI[loai(q)][1]}</em>` : ''}</span></th>${cot.map(([, c]) => html`<td>${c.has(q.khoa) ? html`${icon('xong')}<span class="an-chu">Có</span>` : html`<i aria-hidden="true"></i><span class="an-chu">Không</span>`}</td>`)}</tr>`)}</tbody>`)}</table></div>`
        : html`<div class="bang">${trong('Các vai trò đang giống hệt nhau')}</div>`}`);
  }
})();
