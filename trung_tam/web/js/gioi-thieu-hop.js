'use strict';
/* Các hộp nhập của màn Đối tác giới thiệu (gioi-thieu.js). Mọi số tiền do máy chủ tính (gt_tien.py), ở đây chỉ hiện */
(() => {
  const U = '/tt/api/gioi-thieu', ma = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
  const pt = n => (n / 100).toLocaleString('vi-VN') + '%', oTien = (name, v = 0) => html`<input class="o-tien so" name="${name}" inputmode="numeric" autocomplete="off" value="${v ? fmt.so(v) : ''}" placeholder="0">`;
  const xong = chu => { App.toast(chu); App.lamMoi(); };
  const noiSo = (nhan, name, v) => o(nhan, html`<input name="${name}" type="number" min="0" max="100" step="0.01" inputmode="decimal" value="${v / 100}">`, { bat: true });

  const doiTac = (HD, p = {}) => { const d = App.modal({ tieuDe: p.id ? 'Sửa đối tác' : 'Thêm đối tác', huongDan: 'gioi-thieu', than: html`<div class="luoi">${o('Tên đối tác', html`<input name="ten" maxlength="80" autocomplete="off" value="${p.ten || ''}">`, { bat: true })}
      ${o('Liên hệ', html`<input name="lien_he" maxlength="120" autocomplete="off" value="${p.lien_he || ''}" placeholder="Số điện thoại, email">`)}
      ${o('Hợp đồng cộng tác viên', chon('tt_hd', Object.entries(HD), p.tt_hd || 'chua'), { goi: 'Đang hiệu lực mới duyệt được hoa hồng. Đã chấm dứt thì vẫn duyệt, trả khoản thu tới hết ngày chấm dứt' })}
      ${o('Số hợp đồng', html`<input name="so_hd" maxlength="60" autocomplete="off" value="${p.so_hd || ''}">`)}
      ${o('Ngày ký', html`<input name="ngay_ky" type="date" max="${homNay()}" value="${p.ngay_ky || ''}">`)}
      <div data-het ${p.tt_hd === 'cham_dut' ? '' : 'hidden'}>${o('Ngày chấm dứt', html`<input name="ngay_het" type="date" max="${homNay()}" value="${p.ngay_het || ''}">`, { bat: true, goi: 'Khoản thu sau ngày này không tính hoa hồng' })}</div>
      ${o('Ghi chú', html`<textarea name="ghi_chu" rows="2" maxlength="500">${p.ghi_chu || ''}</textarea>`, { ca: true, goi: 'Chỉ Chủ hệ thống thấy. Đừng ghi số giấy tờ tùy thân, số tài khoản ngân hàng' })}</div>`,
    luu: async f => { await api.post(U + '/luu', { ...f, id: p.id }); xong('Đã lưu'); } });
    on(d, 'change', '[name=tt_hd]', s => { $('[data-het]', d).hidden = s.value !== 'cham_dut'; }); };

  const khach = async (dt, k = {}) => { const C = await api.get(U + '/chon'); if (!C.dt.length) return App.toast('Thêm đối tác trước đã', 'loi');
    const thue = [...C.thue.map(t => [t.id, t.ten]), ...(k.khach_thue_id ? [[k.khach_thue_id, `${k.ten} (đang gắn)`]] : [])];
    const d = App.modal({ tieuDe: k.id ? 'Sửa khách' : 'Gắn khách với đối tác', than: html`<div class="luoi">${o('Đối tác', chon('dt_id', C.dt.map(p => [p.id, p.ten]), k.dt_id || dt || '', { rong: 'Chọn đối tác' }), { bat: true, goi: k.khoan ? 'Đã có khoản hoa hồng nên không đổi được' : '' })}
      ${thue.length ? o('Khách ở màn Khách thuê', chon('khach_thue_id', thue, k.khach_thue_id || '', { rong: 'Không chọn' })) : ''}
      ${o('Tên khách', html`<input name="ten" maxlength="80" autocomplete="off" value="${k.ten || ''}">`, { bat: true, goi: 'Đối tác thấy đúng tên này. Ghi vừa đủ để nhận ra' })}
      ${o('Ngày giới thiệu', html`<input name="ngay" type="date" max="${homNay()}" value="${k.ngay || homNay()}">`, { bat: true })}
      ${o('Ghi chú', html`<input name="ghi_chu" maxlength="300" autocomplete="off" value="${k.ghi_chu || ''}">`, { ca: true, goi: 'Chỉ Chủ hệ thống thấy' })}</div>`,
      luu: async f => { await api.post(U + '/khach/luu', { ...f, id: k.id }); xong('Đã lưu'); } });
    on(d, 'change', '[name=khach_thue_id]', s => { const i = $('[name=ten]', d); if (s.value && !i.value) i.value = s.selectedOptions[0].textContent; }); };

  /* Ghi khoản đã thu: máy chủ tính thử, hiện ngay trước khi lưu */
  const thu = async (khachId, loai = 'moi') => { const C = await api.get(U + '/chon'), ma_gui = ma(); if (!C.khach.length) return App.toast('Gắn khách với đối tác trước đã', 'loi');
    const d = App.modal({ tieuDe: 'Ghi khoản đã thu', nut: 'Ghi khoản thu', huongDan: 'gioi-thieu', than: html`<div class="luoi">${o('Khách', chon('khach_id', C.khach.map(k => [k.id, `${k.ten} (${k.dt})`]), khachId || '', { rong: 'Chọn khách' }), { bat: true, ca: true })}
      ${o('Loại', chon('loai', [['moi', 'Ký mới'], ['gia_han', 'Gia hạn']], loai), { bat: true })}${o('Ngày thu tiền', html`<input name="ngay" type="date" max="${homNay()}" value="${homNay()}">`, { bat: true })}
      ${o('Tiền trước VAT', oTien('truoc_vat'), { bat: true })}${o('VAT', oTien('vat'))}
      ${o('Số phiếu thu, hóa đơn', html`<input name="so_ct" maxlength="60" autocomplete="off">`, { bat: true, goi: 'Mỗi số chỉ ghi một lần' })}${o('Ghi chú', html`<input name="ghi_chu" maxlength="300" autocomplete="off">`, { goi: 'Chỉ Chủ hệ thống thấy' })}</div><div class="gth-tinh" data-tinh aria-live="polite"></div>`,
      luu: async f => { await api.post(U + '/khoan/ghi', { ...f, ma_gui }); xong('Đã ghi khoản thu'); } });
    let luot = 0; const tinh = tre(async () => { const f = App.form($('form', d)), t = ++luot, h = $('[data-tinh]', d); if (!f.truoc_vat || !f.ngay) return ve(h, '');
      try { const r = await api.get(U + '/khoan/tinh', { loai: f.loai, ngay: f.ngay, truoc_vat: f.truoc_vat }); if (t === luot) ve(h, html`<span>Hoa hồng ${pt(r.ty_le)}<b class="so">${fmt.tien(r.hoa_hong)}</b></span><span>Thuế ${pt(r.ty_thue)}<b class="so">${fmt.tien(r.thue)}</b></span><span>Thực nhận<b class="so">${fmt.tien(r.thuc_nhan)}</b></span>`); }
      catch (e) { if (t === luot) ve(h, html`<span class="do-chu">${e.message}</span>`); } }, 300);
    d.addEventListener('input', tinh); d.addEventListener('change', tinh); };

  const hoan = k => { const ma_gui = ma(); App.modal({ tieuDe: 'Hoàn tiền hoặc hủy', nut: 'Ghi hoàn tiền', than: html`<p class="mo">${k.khach}, ${k.ten_loai.toLowerCase()} ngày ${fmt.ngay(k.ngay)}. Khoản cũ giữ nguyên, CRM ghi thêm một khoản âm. Hủy hết thì để nguyên số tiền.</p>
      <div class="luoi tt-tren">${o('Tiền hoàn trước VAT', oTien('truoc_vat', k.con), { bat: true, goi: `Nhiều nhất ${fmt.tien(k.con)}` })}${o('VAT hoàn', oTien('vat', k.con_vat), { goi: `Nhiều nhất ${fmt.tien(k.con_vat)}` })}
      ${o('Ngày hoàn', html`<input name="ngay" type="date" min="${k.ngay}" max="${homNay()}" value="${homNay()}">`, { bat: true })}${o('Số phiếu chi', html`<input name="so_ct" maxlength="60" autocomplete="off">`)}
      ${o('Lý do', html`<input name="ghi_chu" maxlength="300" autocomplete="off">`, { bat: true, ca: true })}</div>`,
    luu: async f => { await api.post(U + '/khoan/hoan', { ...f, id: k.id, ma_gui }); xong('Đã ghi hoàn tiền'); } }); };

  const tra = (ids, tien) => App.modal({ tieuDe: `Ghi đã trả ${ids.length} khoản`, nut: 'Ghi đã trả', rong: 'nho', than: html`<p>Tổng thực nhận <b class="so">${fmt.tien(tien)}</b>.</p><p class="mo">CRM không chuyển tiền. Chuyển xong rồi mới ghi ở đây.</p>${o('Ngày trả', html`<input name="ngay" type="date" max="${homNay()}" value="${homNay()}">`, { bat: true })}`,
    luu: async f => { await api.post(U + '/khoan/buoc', { ids, viec: 'tra', ngay: f.ngay }); xong('Đã ghi trả tiền'); } });

  const tyLe = m => App.modal({ tieuDe: 'Đổi tỷ lệ', than: html`<div class="luoi">${noiSo('Ký mới (%)', 'moi', m.moi)}${noiSo('Mỗi lần gia hạn (%)', 'gia_han', m.gia_han)}${noiSo('Thuế khấu trừ (%)', 'thue', m.thue)}
      ${o('Áp dụng từ ngày', html`<input name="tu_ngay" type="date" min="${homNay()}" value="${homNay()}">`, { bat: true })}</div><p class="mo">Tính theo ngày thu tiền. Khoản đã ghi giữ nguyên tỷ lệ cũ.</p>`,
    luu: async f => { const n = v => v === '' ? null : Number(v); await api.post(U + '/ty-le', { tu_ngay: f.tu_ngay, moi: n(f.moi), gia_han: n(f.gia_han), thue: n(f.thue) }); xong('Đã lưu tỷ lệ'); } });

  const chinhSach = nd => App.modal({ tieuDe: 'Sửa chính sách', rong: 'rong', than: html`${o('Áp dụng từ ngày', html`<input name="tu_ngay" type="date" min="${homNay()}" value="${homNay()}">`, { bat: true })}<div class="tt-tren">${o('Nội dung', html`<textarea name="nd" rows="14" maxlength="10000">${nd}</textarea>`, { bat: true, goi: 'Đối tác đọc đúng nội dung này. Bản cũ vẫn được giữ' })}</div>`,
    luu: async f => { await api.post(U + '/chinh-sach', f); xong('Đã lưu chính sách'); } });

  /* Tài khoản của đối tác ở cổng. Link chỉ hiện một lần, tự chép rồi gửi */
  const taiKhoan = async p => { const T = await api.get(U + '/tk', { dt: p.id });
    const d = App.modal({ tieuDe: `Tài khoản của ${p.ten}`, rong: 'nho', than: html`<p>${T.vao ? html`Đang mở, đăng nhập bằng <b>${T.vao.ten_dang_nhap}</b>.${T.vao.vao_luc ? ` Vào lần cuối ${fmt.gio(T.vao.vao_luc)}.` : ''}` : T.moi ? `Đã tạo link, chưa vào. Link hết hạn ${fmt.gio(T.moi.het_han)}.` : 'Chưa có tài khoản.'}</p>
      ${T.mo ? '' : html`<p class="nhac vang">${icon('canh')}<span>Cổng đối tác đang tắt nên chưa mời được. Xem trước thì vẫn được.</span></p>`}<div data-link></div>
      <div class="gth-nut"><a class="nut" href="/doi-tac#gt=1&amp;nhu=${p.id}" target="_blank" rel="noopener">Xem như đối tác</a><button type="button" class="nut chinh" data-moi ${T.mo ? '' : 'disabled'}>${T.vao ? 'Tạo link đặt lại mật khẩu' : T.moi ? 'Tạo lại link' : 'Tạo link mời'}</button>${T.vao || T.moi ? html`<button type="button" class="nut do-chu" data-thu-hoi>Thu hồi</button>` : ''}</div>` });
    on(d, 'click', '[data-moi]', b => App.lam(b, async () => { const r = await api.post(U + '/tk/moi', { dt: p.id }), link = `${location.origin}/doi-tac#moi=${r.ma}`; b.hidden = true;
      ve($('[data-link]', d), html`<div class="gth-link"><input readonly value="${link}" aria-label="Link"><button type="button" class="nut chinh" data-chep>${icon('chep')}Chép</button></div><p class="mo">Dùng một lần, trong ${r.gio} giờ. Gửi riêng cho đối tác. Link chỉ hiện ở đây.</p>`); }));
    on(d, 'click', '[data-chep]', async () => { try { await navigator.clipboard.writeText($('[data-link] input', d).value); App.toast('Đã chép link'); } catch { $('[data-link] input', d).select(); App.toast('Bấm Ctrl+C để chép'); } });
    on(d, 'click', '[data-thu-hoi]', async b => { if (await App.hoi(`Thu hồi tài khoản của ${p.ten}?`, { nut: 'Thu hồi', nguy: true, giaiThich: 'Đối tác bị đăng xuất ngay, link cũ hết dùng. Khách và hoa hồng giữ nguyên.' })) { await App.lam(b, () => api.post(U + '/tk/thu-hoi', { dt: p.id }), 'Đã thu hồi'); d.dong(); App.lamMoi(); } }); };

  App.GTHop = { doiTac, khach, thu, hoan, tra, tyLe, chinhSach, taiKhoan, pt };
})();
