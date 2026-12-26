'use strict';
/* Kết nối: lấy đơn từ Pancake POS. Khóa chỉ gửi đi một chiều, máy chủ chỉ trả lại 4 ký tự cuối */
(() => {
  const G = '/api/nguon/pancake', KHONG_THEO = '-';
  const NGAY = [[0, 'Chỉ đơn từ bây giờ'], [7, '7 ngày'], [30, '30 ngày'], [90, '90 ngày'], [180, '6 tháng'], [365, '1 năm']];
  let cho = 0; /* hẹn giờ xem lại khi đang lấy đơn */

  App.page('ket-noi', {
    ten: 'Kết nối', icon: 'tai', nhom: 'Đội ngũ', quyen: ['cd_du_lieu'],
    async render(el, q) {
      clearTimeout(cho);
      const d = await api.get(G);
      ve(el, html`<div class="ket-noi"><div class="dau"><div><h1>Kết nối</h1><p>Lấy đơn từ Pancake POS về CRM</p></div>${d.bat ? html`<div class="nhom-nut"><button type="button" class="nut chinh" data-ngay ${d.chay.dang ? 'disabled' : ''}>${icon('lap')}${d.chay.dang ? 'Đang lấy đơn' : 'Lấy ngay'}</button><button type="button" class="nut-icon" data-them aria-label="Thao tác với kết nối">${icon('ba_cham')}</button></div>` : ''}</div>
        <div data-tren></div><div data-duoi></div></div>`);
      on(el, 'click', '[data-ngay]', b => App.lam(b, async () => { await api.post(G + '/ngay'); b.disabled = true; setTimeout(App.lamMoi, 700); }));
      on(el, 'click', '[data-them]', b => App.menu(b, [{ ten: 'Đổi khóa', icon: 'khoa', lam: doiKhoa }, { ten: 'Tắt kết nối', icon: 'dong', lam: tat }, { ten: 'Xóa khóa', icon: 'xoa', do: true, lam: xoaKhoa }]));
      on(el, 'click', '[data-doi-khoa]', doiKhoa);
      on(el, 'click', '[data-xoa-khoa]', xoaKhoa);
      const tren = $('[data-tren]', el);
      d.bat ? veDang(tren, d) : veCai(tren, d);
      if (d.bat || d.so_don || d.so_can) await veTab($('[data-duoi]', el), d, q);
      if (d.chay.dang) cho = setTimeout(() => { if (el.isConnected && !$('dialog[open]') && !el.contains(document.activeElement?.closest('select,input'))) App.lamMoi(); }, 2500);
    },
  });

  /* ---------- Đang bật ---------- */
  function veDang(el, d) {
    const cuoi = d.lan.find(l => l.xong), loi = d.dung || (cuoi?.loi ?? '');
    ve(el, html`${loi ? html`<p class="nhac ${d.dung ? 'do' : 'vang'}" role="alert">${icon('canh')}<span>${loi}. ${d.dung ? html`Đã tạm dừng lấy đơn. <a href="#" data-doi-khoa>Đổi khóa</a>, hoặc bấm Lấy ngay sau khi sửa xong ở Pancake.` : ''}</span></p>` : ''}
      <div class="dai-so">
        ${oSo({ ten: 'Lần lấy gần nhất', icon: 'dong_ho', so: d.chay.dang ? 'Đang lấy' : cuoi ? fmt.gio(cuoi.xong).slice(0, 5) : 'Chưa có', phu: d.chay.dang ? `${fmt.so(d.chay.da_doc)} trong ${fmt.so(d.chay.tong)} đơn` : cuoi ? `${fmt.ngay(cuoi.xong)}, ${d.nhip} phút một lần` : `${d.nhip} phút một lần`, chinh: true })}
        ${oSo({ ten: 'Đơn đã lấy về', icon: 'don', so: fmt.so(d.so_don), phu: d.ten_shop, href: '#don' })}
        ${oSo({ ten: 'Đơn cần xử lý', icon: 'canh', so: fmt.so(d.so_can), phu: d.so_can ? 'Chưa vào được CRM' : 'Không có', href: '#ket-noi?tab=can' })}
        ${oSo({ ten: 'Sản phẩm chưa khớp', icon: 'hop', so: fmt.so(d.so_sp), phu: d.so_sp ? 'Đơn vẫn vào, đủ tiền' : 'Đã khớp hết', href: '#ket-noi?tab=sp' })}
      </div>`);
  }

  async function tat(b) {
    if (await App.hoi('Tắt kết nối Pancake?', { nut: 'Tắt', giaiThich: 'CRM thôi lấy đơn mới. Đơn đã lấy về vẫn còn và sửa được ngay trong CRM.' }) && await App.lam(b, () => api.post(G + '/tat'), 'Đã tắt kết nối')) App.lamMoi();
  }
  async function xoaKhoa(b, e) {
    e?.preventDefault?.();
    if (await App.hoi('Xóa khóa Pancake?', { nut: 'Xóa khóa', nguy: true, giaiThich: 'Kết nối cũng tắt theo. Đơn đã lấy về vẫn còn. Muốn khóa hết hiệu lực hẳn, hãy xóa cả ở Pancake.' }) && await App.lam(b, () => api.post(G + '/xoa_khoa'), 'Đã xóa khóa')) App.lamMoi();
  }
  const oKhoa = () => o('Khóa API', html`<input type="password" name="khoa" autocomplete="off" spellcheck="false" placeholder="Dán khóa vào đây">`);
  function doiKhoa(b, e) {
    e?.preventDefault?.();
    App.modal({ tieuDe: 'Đổi khóa Pancake', rong: 'nho', nut: 'Lưu khóa', than: html`<div class="luoi mot">${oKhoa()}</div>`, luu: async f => { await api.post(G + '/khoa', f); App.toast('Đã lưu khóa'); App.lamMoi(); } });
  }

  /* ---------- Cài lần đầu, hoặc đang tắt ---------- */
  function veCai(el, d) {
    if (!d.khoa) {
      ve(el, html`<div class="ket-noi-cai"><section class="khoi"><h2>Dán khóa Pancake</h2>
        <ol class="ket-noi-huong"><li>Mở Pancake POS, vào Cấu hình › Ứng dụng › Webhook/API.</li><li>Tạo khóa mới, chọn <b>Chỉ đọc</b> và cho xem đơn hàng, khách hàng.</li><li>Chép khóa rồi dán vào ô dưới.</li></ol>
        <form class="ket-noi-hang" novalidate>${oKhoa()}<button class="nut chinh">Lưu khóa</button></form></section></div>`);
      $('form', el).addEventListener('submit', e => { e.preventDefault(); App.lam($('button', e.target), async () => { await api.post(G + '/khoa', App.form(e.target)); e.target.reset(); App.lamMoi(); }, 'Đã lưu khóa'); });
      return;
    }
    ve(el, html`<div class="ket-noi-cai"><section class="khoi"><div class="ket-noi-khoa">${icon('khoa')}<span>Đã lưu khóa, 4 ký tự cuối <b class="so">${d.khoa}</b></span><button type="button" class="nut be" data-doi-khoa>Đổi</button><button type="button" class="nut be" data-xoa-khoa>Xóa</button></div></section>
      <section class="khoi"><div class="khoi-dau"><h2>${d.shop ? 'Bật lại kết nối' : 'Chọn cửa hàng'}</h2><button type="button" class="nut" data-kiem>Kiểm tra kết nối</button></div><div data-chon><p class="mo">Bấm Kiểm tra kết nối để lấy danh sách cửa hàng.</p></div></section></div>`);
    const vung = $('[data-chon]', el);
    on(el, 'click', '[data-kiem]', b => App.lam(b, async () => {
      const { ds } = await api.post(G + '/kiem');
      if (!ds.length) return ve(vung, trong('Khóa này chưa xem được cửa hàng nào', 'Tạo lại khóa trong đúng cửa hàng ở Pancake.'));
      ve(vung, html`<form class="ket-noi-hang" novalidate>${o('Cửa hàng', chon('shop', ds.map(s => [s.id, s.ten]), d.shop))}${o('Lấy lùi', chon('ngay', NGAY, d.ngay))}<button class="nut">Xem trước</button></form><div data-xem></div>`);
      on(vung, 'change', 'select', () => ve($('[data-xem]', vung), ''));
    }, 'Kết nối được với Pancake'));
    on(vung, 'submit', 'form', (f, e) => {
      e.preventDefault();
      const chonDang = App.form(f);
      App.lam($('button', f), async () => veXem($('[data-xem]', vung), await api.post(G + '/xem', chonDang), chonDang));
    });
  }

  function veXem(el, x, chonDang) {
    ve(el, html`<div class="ket-noi-xem">
      <div><h3>${fmt.so(x.tong)} đơn có cập nhật trong khoảng này</h3><div class="ket-noi-tt">${x.tt.map(([t, n]) => html`<span>${nhanTT(t)}<b class="so">${fmt.so(n)}</b></span>`)}</div>${x.doc < x.tong ? html`<small class="mo">Đếm trên ${fmt.so(x.doc)} đơn mới nhất</small>` : ''}</div>
      ${x.mau.length ? html`<div><h3>Đối chiếu thử với Pancake</h3><div class="bang"><table><thead><tr><th>Mã Pancake</th><th>Lúc tạo</th><th>Trạng thái</th><th class="phai-chu">Tổng tiền</th></tr></thead><tbody>${x.mau.map(m => html`<tr><td class="so">${m.ma}</td><td class="so">${fmt.gio(m.tao)}</td><td>${nhanTT(m.tt)}</td><td class="phai-chu so">${fmt.tien(m.tong)}</td></tr>`)}</tbody></table></div></div>` : ''}
      ${x.so_sp_chua ? html`<div><h3>${x.so_sp_chua} trong ${x.so_sp} sản phẩm chưa khớp</h3><p class="mo">${x.sp_chua.slice(0, 6).map(s => s[0]).join(', ')}${x.so_sp_chua > 6 ? '…' : ''}. Bật xong khớp sau cũng được.</p></div>` : ''}
      ${x.nv_chua.length ? html`<p class="mo">Nhân viên chưa nối: ${x.nv_chua.join(', ')}. Khách của họ tạm chưa giao cho ai.</p>` : ''}
      ${x.che ? html`<p class="nhac vang">${icon('canh')}<span>${x.che} đơn bị che số điện thoại. Mở quyền xem khách hàng cho khóa ở Pancake để lấy đủ số.</span></p>` : ''}
      ${x.hong ? html`<p class="nhac vang">${icon('canh')}<span>${x.hong} đơn CRM chưa đọc được, sẽ nằm ở mục Cần xử lý.</span></p>` : ''}
      <p class="mo">Chưa ghi gì vào CRM. Đơn tạo trước lúc bật chỉ lưu làm lịch sử mua: không tính doanh số, không sinh việc gọi.</p>
      <button type="button" class="nut chinh" data-bat>Bật kết nối</button></div>`);
    $('[data-bat]', el).addEventListener('click', e => App.lam(e.currentTarget, async () => { await api.post(G + '/bat', chonDang); setTimeout(App.lamMoi, 700); }, 'Đã bật, đang lấy đơn về'));
  }

  /* ---------- Cần xử lý, sản phẩm, nhân viên, các lần chạy ---------- */
  async function veTab(el, d, q) {
    const nvChua = d.nv.filter(v => !v.uid).length, so = (t, n) => n ? `${t} (${fmt.so(n)})` : t;
    const TAB = [['can', so('Cần xử lý', d.so_can)], ['sp', so('Sản phẩm', d.so_sp)], ['nv', so('Nhân viên', nvChua)], ['lan', 'Các lần lấy']];
    const tab = TAB.some(t => t[0] === q.tab) ? q.tab : d.so_can ? 'can' : d.so_sp ? 'sp' : nvChua ? 'nv' : 'lan';
    ve(el, html`<div class="tab gach">${TAB.map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${String(k === tab)}">${t}</button>`)}</div><div data-bang></div>`);
    const di = them => App.diToi('ket-noi', { tab, ...(q.moi ? { moi: q.moi } : {}), ...them }), bang = $('[data-bang]', el);
    on(el, 'click', '[data-tab]', b => App.diToi('ket-noi', { tab: b.dataset.tab }));
    if (tab === 'can' || tab === 'sp') {
      on(bang, 'click', '.phan-trang [data-trang]', b => di({ trang: b.dataset.trang }));
      on(bang, 'change', '.phan-trang [name=moi]', s => di({ moi: s.value }));
    }
    await { can: veCan, sp: veSP, nv: veNV, lan: veLan }[tab](bang, d, { trang: +q.trang || 1, moi: +q.moi || 20 });
  }

  async function veCan(el, d, p) {
    const x = await api.get(G + '/can', { trang: p.trang, moi_trang: p.moi });
    ve(el, html`<div class="bang the">${x.ds.length ? html`<table><thead><tr><th>Đơn Pancake</th><th>Khách</th><th>Vướng gì</th><th class="phai-chu">Tổng tiền</th><th></th></tr></thead><tbody>${x.ds.map((r, i) => html`<tr>
      <td class="dau-the so" data-nhan="Đơn">${r.ma_ngoai}${r.tao ? html`<br><small class="mo">${fmt.ngay(r.tao)}</small>` : ''}</td><td data-nhan="Khách">${r.ten || 'Chưa rõ'}${r.sdt_goc ? html`<br><small class="mo so">${r.sdt_goc}</small>` : ''}</td><td data-nhan="Vướng gì">${r.loi}</td><td class="phai-chu so" data-nhan="Tổng tiền">${r.tong == null ? '' : fmt.tien(r.tong)}</td>
      <td class="ca-dong"><div class="nhom-nut">${r.can_sdt ? html`<button type="button" class="nut be" data-so="${i}">Nhập số</button>` : ''}<button type="button" class="nut be phu" data-bo="${i}">Bỏ qua</button></div></td></tr>`)}</tbody></table>`
      : trong('Không có đơn nào vướng', 'Đơn bị che số điện thoại hoặc CRM chưa đọc được sẽ hiện ở đây.')}${phanTrang({ tong: x.tong, trang: x.trang, moi: p.moi })}</div>`);
    const gui = (r, them) => api.post(G + '/xu_ly', { shop: r.shop, ma: r.ma_ngoai, ...them });
    on(el, 'click', '[data-so]', b => {
      const r = x.ds[b.dataset.so];
      App.modal({ tieuDe: `Số điện thoại đơn ${r.ma_ngoai}`, rong: 'nho', nut: 'Đưa đơn vào CRM', than: html`<div class="luoi mot">${o(`Số của ${r.ten || 'khách'}`, html`<input name="phone" type="tel" inputmode="tel" autocomplete="off">`, { goi: 'Xem số đầy đủ của đơn này ở Pancake' })}</div>`, luu: async f => { await gui(r, f); App.toast('Đơn đã vào CRM'); App.lamMoi(); } });
    });
    on(el, 'click', '[data-bo]', async b => {
      const r = x.ds[b.dataset.bo];
      if (await App.hoi(`Bỏ qua đơn ${r.ma_ngoai}?`, { nut: 'Bỏ qua', giaiThich: 'Đơn này sẽ không vào CRM, kể cả khi Pancake cập nhật.' }) && await App.lam(b, () => gui(r, { bo_qua: true }))) App.lamMoi();
    });
  }

  async function veSP(el, d, p) {
    const x = await api.get(G + '/sp', { trang: p.trang, moi_trang: p.moi });
    const lua = [...x.sp.map(s => [s.ma, s.ten === s.ma ? s.ma : `${s.ten} (${s.ma})`]), [KHONG_THEO, 'Không theo dõi (quà, túi…)']];
    ve(el, html`<div class="bang the">${x.ds.length ? html`<table><thead><tr><th>Sản phẩm ở Pancake</th><th>Sản phẩm trong CRM</th></tr></thead><tbody>${x.ds.map(r => html`<tr><td class="dau-the">${r.ten}</td><td class="ca-dong" data-sp="${r.ma_ngoai}">${chon('ma', lua, r.ma, { rong: 'Chưa khớp', nhan: `Khớp ${r.ten}` })}</td></tr>`)}</tbody></table>`
      : trong('Chưa có sản phẩm nào', 'Sản phẩm trong đơn Pancake sẽ hiện ở đây để khớp với CRM.')}${phanTrang({ tong: x.tong, trang: x.trang, moi: p.moi })}</div>`);
    on(el, 'change', '[data-sp] select', s => App.lam(s, async () => {
      const r = await api.post(G + '/sp', { ma_ngoai: s.closest('[data-sp]').dataset.sp, ma: s.value });
      App.toast(!s.value ? 'Đã bỏ khớp' : r.giu_cu ? 'Đã đổi, áp dụng cho đơn từ nay về sau' : r.so_don ? `Đã khớp, cập nhật ${r.so_don} đơn` : 'Đã khớp');
    }).then(xong => xong || App.lamMoi()));
  }

  async function veNV(el, d) {
    ve(el, html`<div class="bang the">${d.nv.length ? html`<table><thead><tr><th>Nhân viên ở Pancake</th><th>Nhân viên trong CRM</th></tr></thead><tbody>${d.nv.map(v => html`<tr><td class="dau-the">${v.ten || 'Không tên'}</td><td class="ca-dong" data-nv="${v.id}">${nvChon('uid', v.uid, { rong: 'Chưa nối', nhan: `Nối ${v.ten}` })}</td></tr>`)}</tbody></table>`
      : trong('Chưa có nhân viên nào', 'Người phụ trách đơn ở Pancake sẽ hiện ở đây để nối với nhân viên CRM.')}</div>`);
    on(el, 'change', '[data-nv] select', s => App.lam(s, async () => {
      const r = await api.post(G + '/nv', { id: s.closest('[data-nv]').dataset.nv, uid: s.value });
      App.toast(!s.value ? 'Đã bỏ nối' : r.so_don ? `Đã nối, giao ${r.so_don} đơn` : 'Đã nối');
    }).then(xong => xong || App.lamMoi()));
  }

  async function veLan(el, d) {
    const host = document.createElement('div'); host.className = 'bang the'; el.replaceChildren(host);
    if (!d.lan.length) return ve(host, trong('Chưa lấy lần nào'));
    App.chiaTrang(host, d.lan, ds => html`<table><thead><tr><th>Lúc</th><th class="phai-chu">Đơn mới</th><th class="phai-chu">Cập nhật</th><th class="phai-chu">Vướng</th><th>Kết quả</th></tr></thead><tbody>${ds.map(l => html`<tr>
      <td class="dau-the so">${fmt.gio(l.bat_dau)}</td><td class="phai-chu so" data-nhan="Đơn mới">${fmt.so(l.so_moi)}</td><td class="phai-chu so" data-nhan="Cập nhật">${fmt.so(l.so_sua)}</td><td class="phai-chu so" data-nhan="Vướng">${fmt.so(l.so_loi)}</td>
      <td class="ca-dong">${l.loi ? html`<span class="qua-han">${l.loi}</span>` : l.xong ? html`<span class="tt tot">Xong</span>` : d.chay.dang && l === d.lan[0] ? html`<span class="tt dang">Đang lấy</span>` : html`<span class="tt">Bị ngắt giữa chừng</span>`}</td></tr>`)}</tbody></table>`);
  }
})();
