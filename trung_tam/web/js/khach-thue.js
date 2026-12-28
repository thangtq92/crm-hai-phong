'use strict';
/* Bàn điều hành khách thuê phần mềm, chỉ Chủ hệ thống. Chỉ có gói, hạn, tên miền và số đếm; không có dữ liệu bán hàng của khách. API: khach_thue.py */
(() => {
  const D = '/tt/api/khach-thue', ngay = s => s ? s.split('-').reverse().join('/') : '';
  const TT = { chay: ['tot', 'Đang chạy'], khoa: ['', 'Đang khóa'], dung: ['xau', 'Không chạy'], hong: ['xau', 'Khởi tạo chưa xong'], cho: ['chu-y', 'Đang khởi tạo'], moi: ['', 'Chưa khởi tạo'] };
  const byte = n => n == null ? '–' : n > 1e9 ? `${(n / 1e9).toFixed(1).replace('.', ',')} GB` : `${Math.max(1, Math.round(n / 1e6))} MB`;
  const cong = n => { const d = new Date(); d.setMonth(d.getMonth() + n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
  const han = k => k.con < 0 ? html`<b class="do-chu">Quá hạn ${-k.con} ngày</b>` : k.con <= 7 ? html`<b class="cam-chu">${k.con ? `Còn ${k.con} ngày` : 'Hết hôm nay'}</b>` : html`Còn ${fmt.so(k.con)} ngày`;
  const ten = m => html`${m.split('.')[0]}<wbr>.${m.split('.').slice(1).join('.')}`; /* hẹp thì xuống dòng ở dấu chấm */
  const buoc = ds => html`<ol class="kt-buoc">${ds.map(b => html`<li class="${b.dat ? 'dat' : b.dat === false ? 'hong' : ''}"><i>${b.dat == null ? '' : icon(b.dat ? 'xong' : 'dong')}</i><span><b>${b.ten}</b>${b.chu ? html`<small>${b.chu}</small>` : ''}</span></li>`)}</ol>`;

  /* Link kích hoạt chỉ hiện đúng một lần: hệ thống chỉ giữ dạng băm */
  const hienLink = (ten, link) => {
    const d = App.modal({ tieuDe: 'Link kích hoạt', rong: 'nho', than: html`<p>Gửi link này cho chủ của <b>${ten}</b>. Mở link, tự đặt mật khẩu là vào dùng được ngay.</p>
      <div class="kt-link"><input readonly value="${link}" aria-label="Link kích hoạt"><button type="button" class="nut chinh" data-chep>${icon('chep')}Chép</button></div>
      <p class="mo nho-chu">Dùng được một lần, trong 7 ngày. Link chỉ hiện ở đây, quên chép thì bấm Cấp lại link.</p>` });
    on(d, 'click', '[data-chep]', async () => { try { await navigator.clipboard.writeText(link); App.toast('Đã chép link'); } catch { $('input', d).select(); App.toast('Bấm Ctrl+C để chép'); } });
  };

  const oGoi = (S, k = {}) => html`${App.GoiThue.o(S, k)}<div class="luoi">
      ${o('Dùng tới hết ngày', html`<input name="het_han" type="date" value="${k.het_han || cong(1)}">`, { bat: true, goi: 'Quá ngày này khách chỉ xem và tải, không mất dữ liệu' })}
      ${o('Người liên hệ', html`<input name="lien_he" maxlength="120" autocomplete="off" value="${k.lien_he || ''}" placeholder="Tên, số điện thoại">`)}
      ${o('Ghi chú', html`<textarea name="ghi_chu" rows="2" maxlength="500">${k.ghi_chu || ''}</textarea>`, { ca: true })}</div>`;
  const lay = (f, goi) => ({ ten: f.ten, het_han: f.het_han, lien_he: f.lien_he, ghi_chu: f.ghi_chu, ...goi() });

  const them = S => {
    let goi;
    const d = App.modal({
      tieuDe: 'Thêm khách thuê', nut: 'Khởi tạo', than: html`<div class="luoi mot">${o('Tên công ty', html`<input name="ten" maxlength="40" autocomplete="off" placeholder="Ví dụ: Trà Hoa Sen">`, { bat: true, goi: 'Hiện ở trang đăng nhập, menu và logo của khách' })}
        <div class="o"><span>Tên miền<b class="bat"> *</b></span><div class="kt-mien"><input name="dau" maxlength="24" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Phần đầu tên miền" placeholder="hoasen"><i>.${S.duoi}</i><button type="button" class="nut" data-kiem>Kiểm tên miền</button></div>
          <small>Tạo bản ghi tên miền trước ở nơi quản lý tên miền, rồi bấm Kiểm</small></div></div><div data-buoc></div>${oGoi(S)}`,
      luu: async f => {
        const con = lay(f, goi), dau = f.dau, r = await api._goi(D + '/tao', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify({ ...con, mien: `${dau.trim()}.${S.duoi}` }), signal: AbortSignal.timeout(60000) });
        App.lamMoi(); setTimeout(() => hienLink(con.ten, r.link), 60);
      },
    });
    goi = App.GoiThue.gan(d, S);
    on(d, 'click', '[data-kiem]', b => App.lam(b, async () => { const r = await api.get(`${D}/kiem?mien=${encodeURIComponent(`${$('[name=dau]', d).value.trim()}.${S.duoi}`)}`); if (d.isConnected) ve($('[data-buoc]', d), buoc(r.buoc)); }));
  };
  const suaGoi = (S, k) => { let goi; const d = App.modal({ tieuDe: k.ten, nut: 'Lưu', than: html`<div class="luoi mot">${o('Tên công ty', html`<input name="ten" maxlength="40" value="${k.ten}">`, { bat: true, goi: 'Đổi tên thì CRM của khách mở lại trong vài giây' })}</div>${oGoi(S, k)}`,
    luu: async f => { await api.post(D + '/sua', { id: k.id, ...lay(f, goi) }); App.toast('Đã lưu'); App.lamMoi(); } }); goi = App.GoiThue.gan(d, S, k); };
  const kiemLai = async k => { const d = App.modal({ tieuDe: k.mien, rong: 'nho', than: html`<div data-buoc><p class="mo">Đang kiểm tên miền…</p></div>` }); try { const r = await api.get(`${D}/kiem?id=${k.id}`); if (d.isConnected) ve($('[data-buoc]', d), buoc(r.buoc)); } catch (e) { if (d.isConnected) ve($('[data-buoc]', d), html`<p class="nhac do">${icon('canh')}<span>${e.message}</span></p>`); } };

  App.page('khach-thue', {
    ten: 'Khách thuê', icon: 'hop',
    async render(el, q, { conDung } = {}) {
      const the = html`<div class="tab gach gtn-the" role="group" aria-label="Phần xem">${[['', 'Khách'], ['goi', 'Gói và tính năng']].map(([v, t]) => html`<button type="button" data-the="${v}" aria-pressed="${String((q.the || '') === v)}">${t}</button>`)}</div>`;
      on(el, 'click', '[data-the]', b => App.diToi('khach-thue', b.dataset.the ? { the: b.dataset.the } : {}));
      if (q.the === 'goi') { el.onclick = null; return App.GoiThue.veBang(el, html`<div class="dau"><div><h1>Khách thuê phần mềm</h1><p>Mỗi gói gồm những tính năng nào, giá và mức dùng</p></div></div>${the}`); }
      const trang = +q.trang || 1, S = await api.get(`${D}?trang=${trang}&q=${encodeURIComponent(q.q || '')}`), dem = f => S.ds.filter(f).length;
      const dong = k => {
        const [mau, chu] = k.cho && k.tt !== 'cho' ? ['chu-y', 'Đang làm'] : TT[k.tt] || TT.moi;
        return html`<tr data-id="${k.id}"><td data-nhan="Công ty"><b>${k.ten}</b><small>${k.lien_he || 'Chưa ghi người liên hệ'}</small></td>
          <td data-nhan="Tên miền">${k.tt === 'chay' ? html`<a href="https://${k.mien}/" target="_blank" rel="noopener noreferrer">${ten(k.mien)}</a>` : ten(k.mien)}${k.tt === 'chay' && !k.kich_hoat ? html`<small>Chủ công ty chưa kích hoạt</small>` : ''}</td>
          <td data-nhan="Tình trạng"><span class="tt ${mau}">${chu}</span>${k.loi ? html`<small class="do-chu">${k.loi}</small>` : k.lau ? html`<small class="do-chu">Quá 5 phút chưa xong, xem lại máy chủ</small>` : ''}</td>
          <td data-nhan="Người dùng" class="so">${k.nguoi ?? 0}/${k.so_nguoi}</td><td data-nhan="Gói">${k.ten_goi}<small>${k.tinh_nang.length}/${S.tinh_nang.length} tính năng${k.co_rieng ? ', chỉnh riêng' : ''}</small></td><td data-nhan="Hạn dùng">${han(k)}<small>${ngay(k.het_han)}</small></td>
          <td data-nhan="Dữ liệu" class="so">${byte(k.byte)}<small>${k.sao_luc ? `Sao lưu ${ngay(k.sao_luc.slice(0, 10)).slice(0, 5)}` : 'Chưa có bản sao'}</small></td>
          <td class="kt-nut"><button type="button" class="nut be" data-sua>Sửa gói</button><button type="button" class="nut-icon" data-them aria-label="Thao tác khác với ${k.ten}">${icon('ba_cham')}</button></td></tr>`;
      };
      const m = S.may, het = S.san_sang && m.nhan_them === 0;
      ve(el, html`<div class="dau"><div><h1>Khách thuê phần mềm</h1><p>Mỗi công ty một CRM riêng, dữ liệu riêng</p></div><button type="button" class="nut chinh" data-moi ${S.san_sang ? '' : 'disabled'}>${icon('them')}Thêm khách</button></div>${the}
        ${!S.san_sang ? html`<p class="nhac vang">${icon('canh')}<span>Máy chủ chưa cài phần khởi tạo khách thuê nên chưa thêm khách được.</span></p>` : het ? html`<p class="nhac vang">${icon('canh')}<span>Máy chủ còn trống ${fmt.so(m.ram_trong)} MB bộ nhớ, chưa đủ cho khách mới. Nâng máy trước khi thêm.</span></p>` : ''}
        ${S.tong ? Tam.nhom({ nhan: 'Tình hình khách thuê', ds: [{ ten: 'Đang chạy', so: dem(k => k.tt === 'chay'), icon: 'xong', mau: 'la', phu: `trong ${S.tong} khách` }, { ten: 'Sắp hết hạn', so: dem(k => k.con >= 0 && k.con <= 7), icon: 'dong_ho', mau: 'cam', phu: 'trong 7 ngày tới' }, { ten: 'Quá hạn', so: dem(k => k.con < 0), icon: 'canh', mau: 'do', phu: 'chỉ xem được' },
          { ten: 'Nhận thêm được', so: m.nhan_them == null ? '–' : `${m.nhan_them}`, icon: 'hop', mau: 'xanh', phu: m.ram_trong ? `khách nhỏ, trống ${fmt.so(m.ram_trong)} MB` : 'ước tính' }] }) : ''}
        ${S.tong || q.q ? html`<section class="khoi kt-khoi"><form class="kt-tim" role="search"><input type="search" name="q" value="${q.q || ''}" maxlength="60" placeholder="Tìm công ty, tên miền, người liên hệ" aria-label="Tìm khách thuê"></form>
          <div class="bang the kt-bang">${S.ds.length ? html`${phanTrang({ tong: S.tong, trang, moi: S.moi, coTrang: [S.moi] })}<table><thead><tr><th>Công ty</th><th>Tên miền</th><th>Tình trạng</th><th class="so">Người dùng</th><th>Gói</th><th>Hạn dùng</th><th class="so">Dữ liệu</th><th></th></tr></thead><tbody>${S.ds.map(dong)}</tbody></table>` : trong('Không tìm thấy khách nào', 'Thử tên khác hoặc xóa ô tìm.')}</div></section>`
          : html`<section class="khoi kt-trong"><h2>Thêm một khách trong ba bước</h2><ol><li><b>Tạo tên miền</b><span>Ở nơi quản lý tên miền, thêm bản ghi A cho tenkhach.${S.duoi} trỏ về máy chủ CRM</span></li><li><b>Kiểm rồi khởi tạo</b><span>Bấm Thêm khách, nhập tên công ty, kiểm tên miền đạt thì khởi tạo</span></li><li><b>Gửi link kích hoạt</b><span>Chủ công ty tự đặt mật khẩu, tự thêm nhân viên và dự án</span></li></ol></section>`}`);
      const cua = n => S.ds.find(k => k.id === +n.closest('[data-id]').dataset.id), di = o_ => App.diToi('khach-thue', o_);
      const viec = async (nut, k, v, xong) => { let r; await App.lam(nut, async () => { r = await api.post(D + '/viec', { id: k.id, viec: v }); }, xong); App.lamMoi(); if (r?.link) hienLink(k.ten, r.link); };
      el.onclick = async e => {
        const b = e.target.closest('button'); if (!b) return;
        if (b.matches('[data-moi]')) return them(S);
        if (b.matches('[data-sua]')) return suaGoi(S, cua(b));
        if (b.dataset.trang) return di({ q: q.q, trang: b.dataset.trang });
        if (!b.matches('[data-them]')) return;
        const k = cua(b);
        App.menu(b, [{ ten: 'Kiểm tên miền', icon: 'tim', lam: () => kiemLai(k) },
          (k.tt === 'hong' || (k.tt === 'cho' && k.lau)) && { ten: 'Khởi tạo lại', icon: 'lap', lam: () => viec(b, k, 'lam_lai', 'Đang khởi tạo lại') },
          k.tt === 'chay' && !k.kich_hoat && { ten: 'Cấp lại link kích hoạt', icon: 'lap', lam: async () => { let r; await App.lam(b, async () => { r = await api.post(D + '/link', { id: k.id }); }); if (r?.link) hienLink(k.ten, r.link); } },
          ['chay', 'khoa'].includes(k.tt) && { ten: 'Sao lưu ngay', icon: 'len', lam: () => viec(b, k, 'sao', 'Đang sao lưu') },
          k.tt === 'khoa' && { ten: 'Mở lại', icon: 'lap', lam: () => viec(b, k, 'mo', 'Đang mở lại') },
          ['chay', 'dung'].includes(k.tt) && { ten: 'Khóa khách này', icon: 'khoa', do: true, lam: async () => { if (await App.hoi(`Khóa ${k.ten}?`, { nut: 'Khóa', nguy: true, giaiThich: 'Cả công ty không vào được cho tới khi mở lại. Dữ liệu vẫn giữ nguyên.' })) viec(b, k, 'khoa', 'Đang khóa'); } }]);
      };
      $('.kt-tim', el)?.addEventListener('submit', e => { e.preventDefault(); di({ q: e.target.q.value.trim() }); });
      if (S.ds.some(k => k.cho && !k.lau)) setTimeout(() => { if (el.isConnected && location.hash.startsWith('#khach-thue') && !$('dialog[open]')) App.lamMoi(); }, 4000);
    },
  });
})();
