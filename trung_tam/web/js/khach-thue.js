'use strict';
/* Bàn điều hành khách thuê phần mềm, chỉ Chủ hệ thống. Chỉ có gói, hạn, tên miền và số đếm, ngày dùng, tiền AI; không có dữ liệu bán hàng của khách. API: khach_thue.py. Thẻ Khách mẫu dùng cùng màn, đọc và ghi ở bảng riêng: khach_mau.py */
(() => {
  const D = '/tt/api/khach-thue', ngay = s => s ? s.split('-').reverse().join('/') : '';
  const TT = { chay: ['tot', 'Đang chạy'], khoa: ['', 'Đang khóa'], dung: ['xau', 'Không chạy'], hong: ['xau', 'Khởi tạo chưa xong'], cho: ['chu-y', 'Đang khởi tạo'], moi: ['', 'Chưa khởi tạo'] };
  const byte = n => n == null ? '–' : n > 1e9 ? `${(n / 1e9).toFixed(1).replace('.', ',')} GB` : `${Math.max(1, Math.round(n / 1e6))} MB`;
  const cong = n => { const d = new Date(); d.setMonth(d.getMonth() + n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
  const han = k => k.con < 0 ? html`<b class="do-chu">Quá hạn ${-k.con} ngày</b>` : k.con <= 7 ? html`<b class="cam-chu">${k.con ? `Còn ${k.con} ngày` : 'Hết hôm nay'}</b>` : html`Còn ${fmt.so(k.con)} ngày`;
  const usd = n => n > 0 && n < .01 ? 'dưới 0,01 USD' : `${n.toLocaleString('vi-VN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} USD`;
  const gon = n => n < 1e3 ? String(n) : n < 1e6 ? `${Math.round(n / 1e3)} nghìn` : `${(n / 1e6).toFixed(1).replace('.', ',')} triệu`;
  const truoc = s => { const n = Math.round((new Date(new Date().toDateString()) - new Date(s + 'T00:00:00')) / 864e5); return n <= 0 ? 'Hôm nay' : n === 1 ? 'Hôm qua' : `${fmt.so(n)} ngày trước`; };
  /* Bản khách cũ chưa gửi số thì nói Chưa có số, không hiện 0 để khỏi hiểu nhầm là không ai dùng */
  const chuaSo = html`<span class="mo">Chưa có số</span>`;
  const dungO = k => k.lan_dung == null ? chuaSo : html`${k.lan_dung ? k.hoi ? html`<b class="cam-chu">${truoc(k.lan_dung)}</b>` : truoc(k.lan_dung) : html`<b class="${k.hoi ? 'cam-chu' : ''}">Chưa ai vào</b>`}<small>${k.dung_7 == null ? 'Chưa có số người' : `${fmt.so(k.dung_7)} người trong 7 ngày`}</small>`;
  const aiO = a => !a ? chuaSo : !a.lan && !a.usd && !a.hong ? html`<span class="mo">Chưa dùng</span>` : html`<span title="Token gửi đi ${fmt.so(a.vao)}, nhận về ${fmt.so(a.ra)}">${usd(a.usd)}<small>${fmt.so(a.lan)} lượt, ${gon(a.vao + a.ra)} token</small></span>${a.ngay_80 ? html`<small class="cam-chu">Đã chạm 80% trần ${a.ngay_80} ngày</small>` : ''}${a.thieu ? html`<small class="cam-chu">${fmt.so(a.thieu)} lần gọi chưa có giá</small>` : ''}${a.hong ? html`<small class="do-chu">Thiếu số của ${a.hong} dự án</small>` : ''}`;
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
  const suaGoi = (S, k) => { let goi; const d = App.modal({ tieuDe: k.ten, nut: 'Lưu', than: html`<div class="luoi mot">${o('Tên công ty', html`<input name="ten" maxlength="40" value="${k.ten}">`, { bat: true, goi: S.mau ? 'Khách mẫu, tên luôn có chữ (mẫu)' : 'Đổi tên thì CRM của khách mở lại trong vài giây' })}</div>${oGoi(S, k)}`,
    luu: async f => { await api.post(D + (S.mau ? '/mau' : '') + '/sua', { id: k.id, ...lay(f, goi) }); App.toast('Đã lưu'); App.lamMoi(); } }); goi = App.GoiThue.gan(d, S, k); };
  const kiemLai = async k => { const d = App.modal({ tieuDe: k.mien, rong: 'nho', than: html`<div data-buoc><p class="mo">Đang kiểm tên miền…</p></div>` }); try { const r = await api.get(`${D}/kiem?id=${k.id}`); if (d.isConnected) ve($('[data-buoc]', d), buoc(r.buoc)); } catch (e) { if (d.isConnected) ve($('[data-buoc]', d), html`<p class="nhac do">${icon('canh')}<span>${e.message}</span></p>`); } };

  const THE = [['', 'Khách'], ['goi', 'Gói và tính năng'], ['nganh', 'Theo ngành'], ['mau', 'Khách mẫu']], CHU = { goi: 'Mỗi gói gồm những tính năng nào, giá và mức dùng', nganh: 'Mỗi kiểu kinh doanh nên có phần nào', mau: 'Công ty bịa để xem thử, không tính chung với khách thật' };
  const thuLai = (k, coThu) => { /* kết quả nằm ở cột Dung lượng, ngay dưới ngày sao lưu */
    if (!k.thu_luc && !k.sao_luc) return '';
    const dang = k.cho && !k.lau && k.yc_viec === 'thu', kq = k.thu_luc ? `${ngay(k.thu_luc.slice(0, 10)).slice(0, 5)} ${k.thu_luc.slice(11, 16)}: ${k.thu_dat ? 'đạt' : 'hỏng'}, so ${k.thu_bang} bảng, lệch ${k.thu_lech}` : '';
    return html`${dang ? html`<small class="cam-chu">Đang thử khôi phục</small>` : ''}${kq ? html`<small class="kt-thu-kq ${k.thu_dat || dang ? '' : 'do-chu'}">${dang ? 'Lần trước' : 'Thử khôi phục'} ${kq}</small>` : dang || !coThu ? '' : html`<small>Chưa thử khôi phục</small>`}`;
  };
  const dong = (S, k) => {
    const [mau, chu] = k.cho && k.tt !== 'cho' ? ['chu-y', 'Đang làm'] : TT[k.tt] || TT.moi, du = k.nguoi >= k.so_nguoi, t = (ds, x) => ds.find(i => i.k === x)?.ten;
    return html`<tr data-id="${k.id}"><td class="dau-the" title="${[t(S.mo_hinh, k.mo_hinh), k.ghi_chu].filter(Boolean).join('. ')}"><b>${k.ten}</b><small>${k.tt === 'chay' && !S.mau ? html`<a href="https://${k.mien}/" target="_blank" rel="noopener noreferrer">${ten(k.mien)}</a>` : ten(k.mien)}</small>${k.linh_vuc ? html`<small>${t(S.linh_vuc, k.linh_vuc)}</small>` : ''}${k.lien_he ? html`<small>Liên hệ: ${k.lien_he}</small>` : ''}</td>
      <td data-nhan="Tình trạng"><span class="tt ${mau}">${chu}</span>${k.can.map(c => html`<small class="${k.loi || k.lau || k.tt === 'dung' ? 'do-chu' : 'cam-chu'}">${c}</small>`)}</td>
      <td data-nhan="Hạn dùng">${han(k)}<small>${ngay(k.het_han)}</small><small>Gói ${k.ten_goi}</small><small data-tk>${k.nguoi ?? 0}/${k.so_nguoi} tài khoản đang mở${du ? ', đã đủ' : ''}</small><small>${k.tinh_nang.length}/${S.tinh_nang.length} tính năng</small>${k.co_rieng ? html`<small>Chỉnh riêng</small>` : ''}</td>
      <td data-nhan="Dung lượng" class="so">${byte(k.byte)}<small>${k.sao_luc ? `Sao lưu ${ngay(k.sao_luc.slice(0, 10)).slice(0, 5)}` : 'Chưa có bản sao'}</small>${S.mau ? '' : thuLai(k, S.may.thu)}</td>
      <td data-nhan="Dùng gần nhất">${dungO(k)}</td>
      <td data-nhan="AI tháng này" class="so">${aiO(k.ai)}</td>
      <td class="kt-nut"><button type="button" class="nut be" data-sua>Sửa gói</button><button type="button" class="nut-icon" data-them aria-label="Thao tác khác với ${k.ten}">${icon('ba_cham')}</button></td></tr>`;
  };
  const baBuoc = S => html`<section class="khoi kt-trong"><h2>Thêm một khách trong ba bước</h2><ol><li><b>Tạo tên miền</b><span>Ở nơi quản lý tên miền, thêm bản ghi A cho tenkhach.${S.duoi} trỏ về máy chủ CRM</span></li><li><b>Kiểm rồi khởi tạo</b><span>Bấm Thêm khách, nhập tên công ty, kiểm tên miền đạt thì khởi tạo</span></li><li><b>Gửi link kích hoạt</b><span>Chủ công ty tự đặt mật khẩu, tự thêm nhân viên và dự án</span></li></ol>
    <p class="kt-thu">Muốn xem màn này khi có nhiều khách? <button type="button" class="nut be" data-the="mau">Xem khách mẫu</button></p></section>`;
  const mauTrong = html`<section class="khoi">${trong('Chưa có khách mẫu', 'Thêm 12 công ty bịa đủ ngành, đủ tình trạng để xem và bấm thử. Không mở CRM nào, không đụng khách thật, xóa hết bằng một nút.', html`<button type="button" class="nut chinh" data-mau-tao>${icon('them')}Thêm khách mẫu</button>`)}</section>`;

  App.page('khach-thue', {
    ten: 'Khách thuê', icon: 'hop',
    async render(el, q) {
      const the = THE.some(t => t[0] === q.the) ? q.the : '', laMau = the === 'mau';
      const dau = (nut = '') => html`<div class="dau"><div><h1>Khách thuê phần mềm</h1><p>${CHU[the] || 'Mỗi công ty một CRM riêng, dữ liệu riêng'}</p></div>${nut}</div><div class="tab gach gtn-the" role="group" aria-label="Phần xem">${THE.map(([v, t]) => html`<button type="button" data-the="${v}" aria-pressed="${String(the === v)}">${t}</button>`)}</div>`;
      on(el, 'click', '[data-the]', b => App.diToi('khach-thue', b.dataset.the ? { the: b.dataset.the } : {}));
      el.onclick = null;
      if (the === 'goi') return App.GoiThue.veBang(el, dau());
      if (the === 'nganh') return App.GoiY.veBang(el, dau());
      const loc = { the, q: q.q, loc: q.loc, linh_vuc: q.linh_vuc, mo_hinh: q.mo_hinh }, sach = o_ => Object.fromEntries(Object.entries(o_).filter(([, v]) => v)), di = them_ => App.diToi('khach-thue', sach({ ...loc, ...them_ }));
      const trang = +q.trang || 1, S = await api.get(`${D}?${new URLSearchParams(sach({ ...loc, the: '', mau: laMau ? 1 : '', trang }))}`), m = S.may, n = S.dem, het = !laMau && S.san_sang && m.nhan_them === 0;
      const o1 = (khoa, ten_, icon_, mau, phu) => ({ khoa, ten: ten_, so: n[khoa || 'tat'], icon: icon_, mau, phu });
      const nut = laMau ? S.co ? html`<button type="button" class="nut" data-mau-xoa>${icon('xoa')}Xóa hết khách mẫu</button>` : '' : html`<button type="button" class="nut chinh" data-moi ${S.san_sang ? '' : 'disabled'}>${icon('them')}Thêm khách</button>`;
      ve(el, html`${dau(nut)}
        ${laMau ? S.co ? html`<p class="nhac kt-mau">${icon('hop')}<span>Dữ liệu mẫu, không phải khách thật. Bấm thử thoải mái, máy chủ không bị đụng.</span></p>` : '' : !S.san_sang ? html`<p class="nhac vang">${icon('canh')}<span>Máy chủ chưa cài phần khởi tạo khách thuê nên chưa thêm khách được.</span></p>` : het ? html`<p class="nhac vang">${icon('canh')}<span>Máy chủ còn trống ${fmt.so(m.ram_trong)} MB bộ nhớ, chưa đủ cho khách mới. Nâng máy trước khi thêm.</span></p>` : ''}
        ${S.co ? html`${Tam.nhom({ nhan: 'Lọc theo tình hình', thuoc: 'data-loc', dang: q.loc || '', ds: [o1('', 'Tất cả', 'hop', 'xanh', 'khách thuê'), o1('chay', 'Đang chạy', 'xong', 'la', `trong ${n.tat} khách`), o1('xem', 'Cần xem', 'canh', 'tim', 'lỗi, AI gần chạm trần'), o1('hoi', 'Cần hỏi thăm', 'nguoi', 'cam', 'không ai vào 7 ngày'), o1('han', 'Sắp hết hạn', 'dong_ho', 'cam', 'trong 7 ngày tới'), o1('qua', 'Quá hạn', 'canh', 'do', 'chỉ xem được')] })}
        <section class="khoi kt-khoi"><div class="kt-loc"><form class="kt-tim" role="search"><input type="search" name="q" value="${q.q || ''}" maxlength="60" placeholder="Tìm công ty, tên miền, người liên hệ" aria-label="Tìm khách thuê"></form>
            ${chon('linh_vuc', S.linh_vuc.map(l => [l.k, l.ten]), q.linh_vuc || '', { rong: 'Mọi lĩnh vực', nhan: 'Lĩnh vực' })}${chon('mo_hinh', S.mo_hinh.map(l => [l.k, l.ten]), q.mo_hinh || '', { rong: 'Mọi mô hình', nhan: 'Mô hình kinh doanh' })}
            <p class="kt-dl">Dữ liệu <b class="so">${n.byte ? byte(n.byte) : '0 MB'}</b>${laMau ? '' : html`${m.dia_trong ? html`, ổ đĩa còn <b class="so">${byte(m.dia_trong)}</b>` : ''}${m.nhan_them == null ? '' : html`, nhận thêm được <b class="so">${m.nhan_them}</b> khách nhỏ`}`}${n.ai ? html`<br>AI tháng này <b class="so">${usd(n.ai.usd)}</b>, ${fmt.so(n.ai.lan)} lượt${n.ai.chua ? `, ${n.ai.chua} khách chưa có số` : ''}${n.ai.hong ? `, thiếu số của ${n.ai.hong} dự án` : ''}${n.ai.thieu ? `, ${fmt.so(n.ai.thieu)} lần gọi chưa có giá` : ''}` : ''}</p></div>
          <div class="bang the kt-bang">${S.ds.length ? html`${phanTrang({ tong: S.tong, trang, moi: S.moi, coTrang: [S.moi] })}<table><thead><tr><th>Công ty</th><th>Tình trạng</th><th>Hạn dùng, gói</th><th class="so">Dung lượng</th><th>Dùng gần nhất</th><th class="so">AI tháng này</th><th></th></tr></thead><tbody>${S.ds.map(k => dong(S, k))}</tbody></table>` : trong('Không có khách nào khớp', 'Bỏ bớt ô lọc hoặc thử tên khác.')}</div></section>` : laMau ? mauTrong : baBuoc(S)}`);
      const dang = $('.tm-nhom > [aria-pressed=true]', el); /* hẹp thì hàng ô lọc cuộn ngang: kéo ô đang chọn vào giữa */
      if (dang) requestAnimationFrame(() => { const h = dang.parentElement, a = dang.getBoundingClientRect(), b = h.getBoundingClientRect(); h.scrollLeft += a.left - b.left - (b.width - a.width) / 2; });
      const cua = nut_ => S.ds.find(k => k.id === +nut_.closest('[data-id]').dataset.id);
      const viec = async (nut_, k, v, xong) => { let r; await App.lam(nut_, async () => { r = await api.post(D + (laMau ? '/mau' : '') + '/viec', { id: k.id, viec: v }); }, xong); App.lamMoi(); if (r?.link) hienLink(k.ten, r.link); };
      el.onclick = async e => {
        const b = e.target.closest('button'); if (!b) return;
        if (b.matches('[data-moi]')) return them(S);
        if (b.matches('[data-sua]')) return suaGoi(S, cua(b));
        if (b.dataset.loc != null) return di({ loc: b.dataset.loc === (q.loc || '') ? '' : b.dataset.loc });
        if (b.dataset.trang) return di({ trang: b.dataset.trang });
        if (b.matches('[data-mau-tao]')) { await App.lam(b, () => api.post(D + '/mau/tao'), 'Đã thêm khách mẫu'); return App.lamMoi(); }
        if (b.matches('[data-mau-xoa]')) { if (await App.hoi('Xóa hết khách mẫu?', { nut: 'Xóa hết', nguy: true, giaiThich: 'Chỉ xóa công ty bịa ở thẻ này. Khách thật giữ nguyên.' })) { await App.lam(b, () => api.post(D + '/mau/xoa'), 'Đã xóa hết khách mẫu'); App.diToi('khach-thue', { the: 'mau' }); App.lamMoi(); } return; }
        if (!b.matches('[data-them]')) return;
        const k = cua(b);
        const viecCo = [!laMau && { ten: 'Kiểm tên miền', icon: 'tim', lam: () => kiemLai(k) },
          !laMau && { ten: 'Sơ cứu', icon: 'canh', lam: () => App.soCuu(k, [...viecCo, { ten: 'Sửa gói', lam: () => suaGoi(S, k) }]) },
          (k.tt === 'hong' || (k.tt === 'cho' && k.lau)) && { ten: 'Khởi tạo lại', icon: 'lap', lam: () => viec(b, k, 'lam_lai', 'Đang khởi tạo lại') },
          !laMau && k.tt === 'chay' && !k.kich_hoat && { ten: 'Cấp lại link kích hoạt', icon: 'lap', lam: async () => { let r; await App.lam(b, async () => { r = await api.post(D + '/link', { id: k.id }); }); if (r?.link) hienLink(k.ten, r.link); } },
          ['chay', 'khoa'].includes(k.tt) && { ten: 'Sao lưu ngay', icon: 'len', lam: () => viec(b, k, 'sao', 'Đang sao lưu') },
          !laMau && m.thu && k.sao_luc && ['chay', 'dung', 'khoa'].includes(k.tt) && { ten: 'Thử khôi phục', icon: 'lap', lam: () => viec(b, k, 'thu', 'Đang mở thử bản sao gần nhất') },
          k.tt === 'khoa' && { ten: 'Mở lại', icon: 'lap', lam: () => viec(b, k, 'mo', 'Đang mở lại') },
          ['chay', 'dung'].includes(k.tt) && { ten: 'Khóa khách này', icon: 'khoa', do: true, lam: async () => { if (await App.hoi(`Khóa ${k.ten}?`, { nut: 'Khóa', nguy: true, giaiThich: laMau ? 'Đây là khách mẫu, chỉ đổi tình trạng trên màn này.' : 'Cả công ty không vào được cho tới khi mở lại. Dữ liệu vẫn giữ nguyên.' })) viec(b, k, 'khoa', 'Đang khóa'); } }]; App.menu(b, viecCo);
      };
      $('.kt-tim', el)?.addEventListener('submit', e => { e.preventDefault(); di({ q: e.target.q.value.trim() }); });
      for (const s of el.querySelectorAll('.kt-loc select')) s.addEventListener('change', () => di({ [s.name]: s.value }));
      if (S.ds.some(k => k.cho && !k.lau)) setTimeout(() => { if (el.isConnected && location.hash.startsWith('#khach-thue') && !$('dialog[open]')) App.lamMoi(); }, 4000);
    },
  });
})();
