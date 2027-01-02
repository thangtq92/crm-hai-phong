'use strict';
/* Nhân sự, mảng Hồ sơ: danh sách nhân viên, ngăn kéo hồ sơ, phòng ban (Quản trị nhân sự) và hồ sơ của tôi (mọi người) */
(() => {
  const A = '/tt/api/ns/ho-so', GIOI = [['nam', 'Nam'], ['nu', 'Nữ']], VO_HAN = 'Không xác định thời hạn';
  const LOAI = Object.entries(NS.LOAI), MAU = { thu_viec: 'chu-y', chinh_thuc: 'tot', ban_tg: 'moi', ctv: 'dang', thuc_tap: 'moi' };
  let D = null; /* lần tải danh sách gần nhất */
  const conChu = n => n < 0 ? `quá hạn ${-n} ngày` : n === 0 ? 'hết hôm nay' : `còn ${n} ngày`;
  const chua = (v, chu = 'Chưa có') => v || html`<span class="mo">${chu}</span>`;
  const nhanNV = (n, nay) => n.nghi_viec ? NS.nhan(n.ngay_nghi < nay ? ['Đã nghỉ', 'dung'] : [`Nghỉ sau ${fmt.ngayNgan(n.ngay_nghi)}`, 'xau']) : NS.nhan([NS.LOAI[n.loai], MAU[n.loai]]);
  const dl = ds => html`<dl class="nh-dl">${ds.filter(Boolean).map(([t, v, ca]) => html`<div class="${ca ? 'ca' : ''}"><dt>${t}</dt><dd>${v}</dd></div>`)}</dl>`;
  const goi = s => s ? html`<a href="tel:${s}">${soMang(s)}</a>` : chua('');
  const thamNien = (tu, nay) => { const [a, b] = tu.split('-').map(Number), [c, d] = nay.split('-').map(Number), t = (c - a) * 12 + d - b - (tu.slice(8) > nay.slice(8)); return t < 1 ? '' : t < 12 ? `${t} tháng` : `${Math.floor(t / 12)} năm${t % 12 ? ` ${t % 12} tháng` : ''}`; };
  /* Ngày cuối của kỳ hạn tính từ ngày bắt đầu: thử việc 60 ngày, còn lại một năm */
  const hetHan = (loai, tu) => { if (!tu) return ''; if (loai === 'Thử việc') return congNgay(tu, 59); const [y, m, d] = tu.split('-').map(Number); return congNgay(`${y + 1}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`, -1); };
  const phepChu = p => html`<b>Còn ${NS.cong(p.con)} ngày</b> <span class="mo">(cả năm ${NS.cong(p.quyen + p.sua)}, đã duyệt ${NS.cong(p.dung)}${p.cho ? `, chờ duyệt ${NS.cong(p.cho)}` : ''})</span>`;
  const baoThem = (chu, bao) => App.toast([chu, ...bao || []].join('. '), 'ok', bao?.length ? { lau: 6000 } : {});

  /* ---------- Vị trí: một vị trí chính, nhiều vị trí kiêm nhiệm ---------- */
  const phongMo = (c, id) => c.phong.filter(p => !p.an || p.id === id).map(p => [p.id, p.ten]);
  /* sua: null = đang xem, 0 = đang thêm, số = đang sửa vị trí đó. c: danh mục, chỉ có khi được sửa */
  const khoiVT = (h, c, sua) => {
    const n = h.nv, ds = h.kiem_nhiem || [], con = ds.filter(k => k.tt !== 'cu'), cu = ds.filter(k => k.tt === 'cu');
    const ngay = k => k.tt === 'sap' ? `Bắt đầu ${fmt.ngay(k.tu)}` : `Từ ${fmt.ngay(k.tu)}${k.den ? ` tới ${fmt.ngay(k.den)}` : ''}`;
    const mau = k => html`<li class="nh-vt-sua" data-vt="${k?.id || 0}"><div class="luoi">${o('Phòng', chon('vt_phong', phongMo(c, k?.phong_id), k?.phong_id || '', { rong: 'Chọn phòng' }), { bat: true })}${o('Chức danh', NS.oChuc(c, 'vt_chuc', k?.chuc_danh), { bat: true })}
      ${o('Từ ngày', oNgay('vt_tu', k?.tu || h.nay))}${o('Tới hết ngày', oNgay('vt_den', k?.den || ''), { goi: 'Để trống nếu chưa biết' })}</div><div class="nhom-nut"><button type="button" class="nut chinh" data-vt-luu>${k ? 'Lưu vị trí' : 'Thêm vị trí'}</button><button type="button" class="nut" data-vt-huy>Hủy</button></div></li>`;
    return html`<ul class="nh-vt"><li class="chinh"><span class="nh-vt-nhan">Chính</span><div><b>${chua(h.nguoi.phong, 'Chưa xếp phòng')}</b><span>${n.chuc_danh || html`<span class="mo">Chưa có chức danh</span>`}</span><small>${h.quan_ly ? `Quản lý: ${h.quan_ly}` : 'Quản lý theo trưởng phòng'}</small></div></li>
      ${con.map(k => c && sua === k.id ? mau(k) : html`<li><span class="nh-vt-nhan">Kiêm nhiệm</span><div><b>${k.phong}</b><span>${k.chuc_danh || html`<span class="mo">Chưa có chức danh</span>`}</span><small>${ngay(k)}</small></div>${c ? html`<span class="nhom-nut">${k.tt === 'dang' ? html`<button type="button" class="nut be" data-vt-chinh="${k.id}">Đặt làm chính</button>` : ''}<button type="button" class="nut-icon" data-vt-menu="${k.id}" aria-label="Sửa hoặc thôi kiêm nhiệm ${k.phong}">${icon('menu')}</button></span>` : ''}</li>`)}
      ${c && sua === 0 ? mau() : ''}</ul>
      ${c && sua === null && con.length < 10 ? n.phong_id ? html`<button type="button" class="nut be nh-vt-them" data-vt-them>${icon('them')}Thêm kiêm nhiệm</button>` : html`<p class="mo nho-chu">Bấm Sửa để xếp phòng chính, sau đó mới thêm được kiêm nhiệm.</p>` : ''}
      ${cu.length ? html`<details class="nh-vt-cu"><summary>Đã thôi ${cu.length} vị trí</summary>${cu.map(k => html`<p>${NS.tenVT(k)}<small>${ngay(k)}</small></p>`)}</details>` : ''}`;
  };
  const ganVT = (d, lay, ve_, tai) => {
    let sua = null, c = null;
    const mo = async s => { c = await NS.chung(); sua = s; ve_(); if (s !== null) $('.nh-vt-sua select', d)?.focus(); };
    on(d, 'click', '[data-vt-them]', b => App.lam(b, () => mo(0))); on(d, 'click', '[data-vt-huy]', () => mo(null));
    on(d, 'click', '[data-vt-luu]', b => App.lam(b, async () => {
      const f = b.closest('.nh-vt-sua'), v = x => $(`[name=vt_${x}]`, f).value.trim(), id = +f.dataset.vt;
      await api.post(A + '/kiem-nhiem', { ...(id ? { id } : { nv_id: lay().nv.id }), phong_id: +v('phong') || '', chuc_danh: v('chuc'), tu: v('tu'), den: v('den') });
      NS.bo(); sua = null; App.toast(id ? 'Đã lưu vị trí' : 'Đã thêm kiêm nhiệm'); await tai();
    }));
    on(d, 'keydown', '.nh-vt-sua input', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); $('[data-vt-luu]', d).click(); } });
    on(d, 'click', '[data-vt-chinh]', b => App.lam(b, async () => { const kq = await api.post(A + '/kiem-nhiem/chinh', { id: +b.dataset.vtChinh }); NS.bo(); sua = null; baoThem('Đã đổi vị trí chính', kq.bao); await tai(); }));
    on(d, 'click', '[data-vt-menu]', b => { const k = lay().kiem_nhiem.find(i => i.id === +b.dataset.vtMenu); App.menu(b, [{ ten: 'Sửa vị trí', icon: 'sua', lam: () => mo(k.id) },
      { ten: 'Thôi kiêm nhiệm', icon: 'dong', do: true, lam: async () => { if (await App.hoi(`Thôi kiêm nhiệm ${NS.tenVT(k)}?`, { nut: 'Thôi kiêm nhiệm', nguy: true, giaiThich: 'Tính từ hôm nay. Vị trí chính, công và lương không đổi.' })) App.lam(null, async () => { await api.post(A + '/kiem-nhiem/bo', { id: k.id }); NS.bo(); App.toast('Đã thôi kiêm nhiệm'); await tai(); }); } }]); });
    return { sua: () => sua, c: () => c, nap: async () => { c = await NS.chung(); } };
  };

  /* ---------- Biểu mẫu ---------- */
  /* n = null: thêm người mới. Sửa thì chỉ gửi ô đã đổi, để không đè lên chỗ người khác vừa sửa */
  const hopHoSo = async (n, tk, xong) => {
    const c = await NS.chung(), minh = !!n && n.tai_khoan_id === App.me.id && !App.la('chu'), nay = D?.nay || homNay();
    const cac = [...(tk ? [[tk.id, `${tk.ten} (${tk.ten_dang_nhap})`]] : []), ...(D?.nhac.tai_khoan || []).filter(t => t.id !== tk?.id).map(t => [t.id, `${t.ten} (${t.ten_dang_nhap})`])];
    const giu = (ds, id) => ds.filter(i => !i.an || i.id === id).map(i => [i.id, i.ten]);
    const khoa = x => minh ? new An(String(x).replace(/<(input|select)/, '<$1 disabled')) : x;
    const d = App.modal({
      tieuDe: n ? `Sửa hồ sơ ${n.ten}` : 'Thêm nhân viên', nut: n ? 'Lưu' : 'Thêm nhân viên', huongDan: n ? 'nhan-vien' : 'nhan-vien.them',
      than: html`${minh ? html`<p class="nhac tt-duoi">Đây là hồ sơ của bạn. Ngày vào làm, loại, ca làm và chấm công phải nhờ Chủ hệ thống đổi.</p>` : ''}<div class="luoi">
        ${o('Họ tên', html`<input name="ten" value="${n?.ten || ''}" autocomplete="off">`, { bat: true })}${o('Tài khoản CRM', khoa(chon('tai_khoan_id', cac, n?.tai_khoan_id || '', { rong: 'Chưa có tài khoản' })), { goi: n ? '' : 'Có tài khoản thì mới tự chấm công, gửi đơn được' })}
        ${o('Phòng chính', chon('phong_id', giu(c.phong, n?.phong_id), n?.phong_id || '', { rong: 'Chưa xếp phòng' }))}${o('Chức danh', NS.oChuc(c, 'chuc_danh', n?.chuc_danh, 'Chưa có chức danh'))}
        ${n ? '' : html`<div class="ca nh-kn"><div data-kn></div><button type="button" class="nut be" data-kn-them>${icon('them')}Kiêm nhiệm phòng khác</button></div>`}
        ${o('Quản lý trực tiếp', NS.chonNV('quan_ly_id', c.nv.filter(i => i.id !== n?.id && (!i.nghi_viec || i.id === n?.quan_ly_id)), n?.quan_ly_id || '', { rong: 'Theo trưởng phòng' }), { goi: 'Người này duyệt đơn và xem công' })}${o('Loại nhân viên', khoa(chon('loai', LOAI, n?.loai || 'thu_viec')))}
        ${o('Ngày vào làm', khoa(oNgay('ngay_vao', n?.ngay_vao || nay)), { bat: true })}${o('Ngày chính thức', khoa(oNgay('ngay_chinh', n?.ngay_chinh || '')), { goi: 'Đang thử việc thì là ngày dự kiến' })}
        ${o('Mã nhân viên', html`<input name="ma" value="${n?.ma || ''}" autocomplete="off" autocapitalize="characters" placeholder="${n ? '' : D?.ma_moi || ''}">`, { goi: n ? '' : 'Để trống thì tự đặt' })}${c.ca.length > 1 ? o('Ca làm', khoa(chon('ca_id', giu(c.ca, n?.ca_id), n?.ca_id || '', { rong: 'Ca chung' }))) : ''}
        <label class="kiem ca">${khoa(html`<input type="checkbox" name="cham" ${!n || n.cham ? 'checked' : ''}>`)}Phải chấm công hằng ngày</label>
        ${n ? '' : html`<label class="kiem ca"><input type="checkbox" name="viec" checked>Tạo sẵn 5 việc nhận người mới (hợp đồng, tài khoản, thiết bị...)</label>`}</div>
        <details class="nh-them" ${n ? 'open' : ''}><summary>Thông tin cá nhân</summary><div class="luoi">
        ${o('Số điện thoại', html`<input name="sdt" type="tel" inputmode="tel" value="${n?.sdt || ''}">`)}${o('Email', html`<input name="email" type="email" value="${n?.email || ''}" autocapitalize="none">`)}
        ${o('Ngày sinh', oNgay('ngay_sinh', n?.ngay_sinh || ''))}${o('Giới tính', chon('gioi', GIOI, n?.gioi || '', { rong: 'Chưa chọn' }))}
        ${o('Địa chỉ', html`<input name="dia_chi" value="${n?.dia_chi || ''}">`, { ca: true })}${o('Người liên hệ khẩn', html`<input name="khan_ten" value="${n?.khan_ten || ''}" placeholder="Tên, quan hệ">`)}${o('SĐT người liên hệ khẩn', html`<input name="khan_sdt" type="tel" inputmode="tel" value="${n?.khan_sdt || ''}">`)}
        ${minh ? '' : o('Ghi chú riêng của nhân sự', html`<textarea name="ghi_chu" rows="2">${n?.ghi_chu || ''}</textarea>`, { ca: true, goi: 'Nhân viên không xem được ô này' })}</div></details>`,
      luu: async f => {
        let g = Object.fromEntries(Object.entries(f).filter(([k]) => !k.startsWith('kn_')));
        if (!n) g.kiem = $$('.nh-kn-dong', d).map(r => ({ phong_id: $('select', r).value, chuc_danh: $('[name=kn_chuc]', r).value, tu: f.ngay_vao > nay ? f.ngay_vao : '' }));
        if (n) { g = { id: n.id, sua: n.sua || '' }; for (const k in f) if (!k.startsWith('kn_') && String(k === 'cham' ? +f[k] : f[k]) !== String(n[k] ?? '')) g[k] = f[k]; }
        const kq = await api.post(A + '/luu', g); NS.bo(); baoThem(n ? 'Đã lưu hồ sơ' : `Đã thêm ${f.ten}, mã ${kq.ma}`, kq.bao); xong(kq.id);
      },
    });
    if (n) return;
    on(d, 'click', '[data-kn-them]', b => { const t = document.createElement('div'); t.className = 'nh-kn-dong'; ve(t, html`${chon('kn_phong', phongMo(c), '', { rong: 'Phòng kiêm nhiệm', nhan: 'Phòng kiêm nhiệm' })}${NS.oChuc(c, 'kn_chuc')}<button type="button" class="nut-icon" data-kn-bo aria-label="Bỏ vị trí này">${icon('dong')}</button>`); $('[data-kn]', d).append(t); b.hidden = $$('.nh-kn-dong', d).length >= 10; $('select', t).focus(); });
    on(d, 'click', '[data-kn-bo]', b => { b.closest('.nh-kn-dong').remove(); $('[data-kn-them]', d).hidden = false; });
    /* Chọn tài khoản thì điền luôn tên, giới tính; vào làm đã lâu thì không cần việc nhận người */
    on(d, 'change', '[name=tai_khoan_id]', s => { const t = D?.nhac.tai_khoan.find(i => i.id === +s.value); if (!t) return; const a = $('[name=ten]', d), g = $('[name=gioi]', d); a.value ||= t.ten; g.value ||= t.gioi; });
    on(d, 'change', '[name=ngay_vao]', i => { $('[name=viec]', d).checked = soNgay(i.value, nay) <= 30; });
  };

  /* cu = hợp đồng vừa hết (gia hạn); sua = chỉ sửa số, đường dẫn, ghi chú */
  const hopHD = (nv, { cu, sua, loaiHD, nay, vao }, xong) => {
    const loai = sua?.loai || (cu ? cu.loai === 'Thử việc' ? 'Xác định thời hạn' : cu.loai : nv.loai === 'thu_viec' ? 'Thử việc' : nv.loai === 'ctv' ? 'Cộng tác viên' : nv.loai === 'thuc_tap' ? 'Thực tập' : 'Xác định thời hạn'), tu = cu?.den ? congNgay(cu.den, 1) : vao && !cu ? vao : nay;
    const d = App.modal({
      tieuDe: sua ? 'Sửa hợp đồng' : cu ? `Hợp đồng mới cho ${nv.ten}` : `Thêm hợp đồng cho ${nv.ten}`, nut: 'Lưu hợp đồng',
      than: html`${sua ? html`<p class="mo tt-duoi">${sua.loai}, từ ${fmt.ngay(sua.tu)}${sua.den ? ` tới ${fmt.ngay(sua.den)}` : ''}. Sai loại hoặc ngày thì bỏ bản này rồi thêm lại.</p>` : cu ? html`<p class="mo tt-duoi">Bản đang có: ${cu.loai}${cu.den ? `, hết hạn ${fmt.ngay(cu.den)}` : ''}. Bản cũ vẫn giữ trong hồ sơ.</p>` : ''}<div class="luoi">
        ${sua ? '' : html`${o('Loại hợp đồng', chon('loai', loaiHD, loai))}`}${o('Số hợp đồng', html`<input name="so" value="${sua?.so || ''}" autocomplete="off" placeholder="HD-2026-01">`)}
        ${sua ? '' : html`${o('Từ ngày', oNgay('tu', tu), { bat: true })}<div data-den>${o('Tới hết ngày', oNgay('den', loai === VO_HAN ? '' : hetHan(loai, tu)), { bat: true })}</div>`}
        ${o('Đường dẫn bản ký', html`<input name="link" type="url" value="${sua?.link || ''}" autocapitalize="none" placeholder="https://drive.google.com/...">`, { ca: true })}${o('Ghi chú', html`<input name="ghi_chu" value="${sua?.ghi_chu || ''}">`, { ca: true })}</div>`,
      luu: async f => { await api.post(A + '/hop-dong', sua ? { id: sua.id, ...f } : { nv_id: nv.id, ...f }); App.toast('Đã lưu hợp đồng'); xong(); },
    });
    if (sua) return;
    let tuSua = false;
    const doi = () => { const l = $('[name=loai]', d).value, e = $('[name=den]', d); $('[data-den]', d).hidden = l === VO_HAN; if (!tuSua) { e.value = l === VO_HAN ? '' : hetHan(l, $('[name=tu]', d).value); e.nextElementSibling.textContent = thuNgay(e.value); } };
    on(d, 'input', '[name=den]', () => { tuSua = true; }); on(d, 'change', '[name=loai], [name=tu]', doi); doi();
  };

  const hopChinh = (nv, het, nay, xong) => App.modal({
    tieuDe: `${nv.ten} đạt thử việc?`, rong: 'nho', nut: 'Chuyển chính thức', than: html`${o('Chính thức từ ngày', oNgay('ngay_chinh', het > nay ? congNgay(het, 1) : nay))}<p class="mo tt-tren">Nhớ thêm hợp đồng mới. Nếu không đạt thì mở hồ sơ rồi chọn Ghi nghỉ việc.</p>`,
    luu: async f => { await api.post(A + '/luu', { id: nv.id, loai: 'chinh_thuc', ...f }); NS.bo(); App.toast('Đã chuyển chính thức'); xong(); },
  });

  const hopNghi = async (h, xong) => {
    const c = h.cap_duoi.length && await NS.chung(), n = h.nv;
    App.modal({
      tieuDe: `Ghi nghỉ việc: ${n.ten}`, nut: 'Ghi nghỉ việc',
      than: html`<div class="luoi mot">${o('Ngày làm việc cuối cùng', oNgay('ngay', h.nay), { bat: true, goi: 'Chọn trước ngày tới được. Người này vẫn chấm công bình thường tới hết ngày đó' })}${o('Lý do', html`<input name="ly_do" autocomplete="off">`, { bat: true })}
        ${c ? o(`Ai quản lý thay ${h.cap_duoi.length} người dưới quyền?`, NS.chonNV('giao_cho', [...c.nv.filter(i => !i.nghi_viec && i.id !== n.id), { id: 0, ten: 'Để trống, xếp sau' }], '', { rong: 'Chọn người' }), { bat: true, goi: h.cap_duoi.join(', ') + '. Chuyển ngay khi lưu' }) : ''}</div>
        ${h.truong.length ? html`<p class="nhac vang tt-tren">${n.ten} đang là trưởng phòng ${h.truong.join(', ')}. Lưu xong phòng này sẽ trống trưởng phòng.</p>` : ''}<p class="mo tt-tren">Từ 0 giờ ngày kế tiếp, tài khoản CRM của người này tự khóa và phiên đang mở bị thoát. Chọn ngày đã qua thì khóa ngay. Chia lại khách họ đang giữ trước ngày đó. Lưu xong, phần mềm mở danh sách việc cần làm khi nghỉ.</p>`,
      luu: async f => { const kq = await api.post(A + '/nghi-viec', { id: n.id, ...f }); NS.bo(); baoThem('Đã ghi nghỉ việc', kq.bao); xong('viec'); },
    });
  };

  const hopLai = (h, xong) => App.modal({
    tieuDe: `${h.nv.ten} đi làm lại`, rong: 'nho', nut: 'Lưu', than: html`${o('Đi làm lại từ ngày', oNgay('ngay', h.da_nghi ? h.nay : congNgay(h.nv.ngay_nghi, 1)))}<ul class="nh-giai mo"><li>Ghi nhầm: chọn ${fmt.ngay(congNgay(h.nv.ngay_nghi, 1))}, coi như chưa nghỉ.</li><li>Nghỉ trong 30 ngày: khoảng giữa thành nghỉ không lương.</li><li>Nghỉ lâu hơn: tính ngày vào làm mới.</li></ul>`,
    luu: async f => { const kq = await api.post(A + '/di-lam-lai', { id: h.nv.id, ...f }); NS.bo(); baoThem('Đã ghi đi làm lại', ['Kiểm tra lại quản lý và tài khoản CRM', ...kq.bao || []]); xong('tin'); },
  });

  const hopTS = (nv, nay, xong) => App.modal({
    tieuDe: `Giao thiết bị cho ${nv.ten}`, nut: 'Ghi đã giao', than: html`<div class="luoi">${o('Tên thiết bị', html`<input name="ten" autocomplete="off" placeholder="Laptop Dell">`, { bat: true })}${o('Mã hoặc số máy', html`<input name="ma" autocomplete="off">`)}${o('Ngày giao', oNgay('giao', nay, { max: nay }))}${o('Ghi chú', html`<input name="ghi_chu" placeholder="Kèm sạc, chuột">`)}</div>`,
    luu: async f => { await api.post(A + '/tai-san', { nv_id: nv.id, ...f }); App.toast('Đã ghi giao thiết bị'); xong(); },
  });

  /* ---------- Ngăn kéo hồ sơ ---------- */
  /* Tệp Word, Excel, PDF: loai hd là của một hợp đồng, nv là của cả hồ sơ */
  const tepHS = (loai, id, ds, sua, them = {}) => oTep({ ds, sua, duong: A + '/tep', q: { loai, id }, ...them });
  const theHD = (h, sua) => html`<li class="${h.bo ? 'nh-bo' : ''}"><div><b>${h.loai}</b>${h.bo ? NS.nhan(['Đã bỏ', 'dung']) : h.con != null && h.con < 0 ? NS.nhan(['Hết hạn', 'dung']) : h.con != null && h.con <= 30 ? NS.nhan([`Còn ${h.con} ngày`, 'chu-y']) : ''}
    <small>${fmt.ngay(h.tu)}${h.den ? ` tới ${fmt.ngay(h.den)}` : ', không thời hạn'}${h.so ? `, số ${h.so}` : ''}</small>${h.ghi_chu ? html`<small>${h.ghi_chu}</small>` : ''}${h.tep.length || sua && !h.bo ? tepHS('hd', h.id, h.tep, sua && !h.bo, { rong: '' }) : ''}</div>
    <span class="nhom-nut">${h.link ? html`<a class="nut be" href="${h.link}" target="_blank" rel="noopener noreferrer">Xem bản ký</a>` : ''}${sua && !h.bo ? html`<button type="button" class="nut-icon" data-hd-menu="${h.id}" aria-label="Thêm thao tác">${icon('menu')}</button>` : ''}</span></li>`;
  const theTS = (t, sua) => html`<li><div><b>${t.ten}</b>${t.tra ? NS.nhan(['Đã trả', 'dung']) : ''}<small>${t.ma ? t.ma + ', ' : ''}giao ${fmt.ngay(t.giao)}${t.tra ? `, trả ${fmt.ngay(t.tra)}` : ''}</small>${t.ghi_chu ? html`<small>${t.ghi_chu}</small>` : ''}</div>${sua && !t.tra ? html`<button type="button" class="nut be" data-tra="${t.id}">Ghi đã trả</button>` : ''}</li>`;

  const TAB = { tin: 'Thông tin', hd: 'Hợp đồng', tep: 'Tài liệu', ts: 'Tài sản', viec: 'Việc cần làm' };
  const moHoSo = async (id, tab = 'tin', sau) => {
    let h, doiRoi = false;
    try { h = await api.get(A + '/mot', { id }); } catch (e) { return App.toast(e.message, 'loi'); }
    const d = App.modal({ tieuDe: 'Hồ sơ nhân viên', keo: true, rong: 'nh-keo', than: html`<div data-hs></div>` }), khung = $('[data-hs]', d);
    d.addEventListener('close', () => { if (doiRoi) App.lamMoi(); });
    const tai = async t => { doiRoi = true; if (t in TAB) tab = t; h = await App.nap(khung, () => api.get(A + '/mot', { id })); hien(); };
    const than = {
      tin: () => { const n = h.nv, t = h.tai_khoan; return html`<h3>Vị trí</h3>${n.nghi_viec ? khoiVT(h, null, null) : html`${khoiVT(h, vt.c(), vt.sua())}`}<h3>Công việc</h3>${dl([['Mã nhân viên', n.ma], ['Loại', NS.LOAI[n.loai]],
        ['Vào làm', html`${fmt.ngay(n.ngay_vao)}${thamNien(n.ngay_vao, h.nay) && !h.da_nghi ? html` <span class="mo">(${thamNien(n.ngay_vao, h.nay)})</span>` : ''}`], ['Chính thức từ', chua(fmt.ngay(n.ngay_chinh))], n.nghi_viec && ['Làm việc tới hết', fmt.ngay(n.ngay_nghi)], n.ly_do_nghi && ['Lý do nghỉ', n.ly_do_nghi],
        ['Ca làm', n.cham ? h.ca : 'Không phải chấm công'], ['Tài khoản CRM', t ? html`${t.ten_dang_nhap}${t.hoat_dong ? '' : ' (đã khóa)'}` : chua('')], [`Phép năm ${h.nam}`, phepChu(h.phep), true]])}
        <h3>Cá nhân</h3>${dl([['Số điện thoại', goi(n.sdt)], ['Email', n.email ? html`<a href="mailto:${n.email}">${n.email}</a>` : chua('')], ['Ngày sinh', chua(fmt.ngay(n.ngay_sinh))], ['Giới tính', chua(Object.fromEntries(GIOI)[n.gioi])],
          ['Địa chỉ', chua(n.dia_chi), true], ['Người liên hệ khẩn', html`${n.khan_ten || n.khan_sdt ? html`${n.khan_ten} ${n.khan_sdt ? goi(n.khan_sdt) : ''}` : chua('')}`, true], n.ghi_chu && ['Ghi chú riêng của nhân sự', html`<span class="nh-dong">${n.ghi_chu}</span>`, true]])}`; },
      hd: () => { const con = h.hop_dong.some(i => !i.bo); return html`${h.nv.nghi_viec ? '' : html`<div class="nh-tren"><button type="button" class="nut ${con ? '' : 'chinh'}" data-them-hd>${icon('them')}${con ? 'Gia hạn, ký mới' : 'Thêm hợp đồng'}</button></div>`}${h.hop_dong.length ? html`<ul class="nh-ds">${h.hop_dong.map(i => theHD(i, true))}</ul>` : trong('Chưa có hợp đồng', 'Thêm vào để được nhắc trước khi hết hạn.')}`; },
      tep: () => h.tep ? tepHS('nv', h.nv.id, h.tep, true, { rong: 'Chưa có tệp nào. Tải đơn xin việc, sơ yếu lý lịch, bằng cấp, quyết định lên đây.', goi: 'Chỉ Quản trị nhân sự và Chủ hệ thống thấy. Hợp đồng thì tải ở tab Hợp đồng để nhân viên cũng xem được' }) : html`<p class="mo">Tệp trong hồ sơ của bạn do Chủ hệ thống giữ.</p>`,
      ts: () => html`${h.nv.nghi_viec ? '' : html`<div class="nh-tren"><button type="button" class="nut" data-them-ts>${icon('them')}Giao thiết bị</button></div>`}${h.tai_san.length ? html`<ul class="nh-ds">${h.tai_san.map(t => theTS(t, true))}</ul>` : trong('Chưa giao thiết bị nào', 'Ghi laptop, điện thoại, thẻ... để khi nghỉ việc biết cần thu gì.')}`,
      viec: () => { const nhom = [['nghi', 'Khi nghỉ việc'], ['vao', 'Khi nhận người']].map(([k, t]) => [k, t, h.viec.filter(v => v.nhom === k)]).filter(i => i[2].length), k = h.nv.nghi_viec ? 'nghi' : 'vao';
        return html`${nhom.length ? nhom.map(([, t, ds]) => html`<h3>${t} <span class="mo so">${ds.filter(v => v.xong_luc).length}/${ds.length}</span></h3><ul class="nh-ds nh-viec">${ds.map(v => html`<li><label class="kiem"><input type="checkbox" data-xong="${v.id}" ${v.xong_luc ? 'checked' : ''}><span>${v.ten}${v.xong_luc ? html`<small>${[v.ai, fmt.ngayNgan(v.xong_luc)].filter(Boolean).join(', ')}</small>` : ''}</span></label>
          ${!v.xong_luc && v.ten.startsWith('Khóa tài khoản') && h.tai_khoan?.hoat_dong || !v.xong_luc && v.ten.startsWith('Tạo tài khoản') ? html`<button type="button" class="nut be" data-tk>Mở tài khoản</button>` : !v.xong_luc && v.ten === 'Thu hồi thiết bị' && h.tai_san.some(t => !t.tra) ? html`<button type="button" class="nut be" data-tab="ts">Xem thiết bị</button>` : ''}</li>`)}</ul>`) : trong('Không có việc nào', 'Việc tự có khi nhận người mới hoặc ghi nghỉ việc.')}
          <div class="nh-them-viec" data-nhom="${k}"><input name="viec_moi" autocomplete="off" maxlength="150" placeholder="Thêm việc khác" aria-label="Việc mới"><button type="button" class="nut">Thêm</button></div>`; },
    };
    const hien = () => {
      const n = h.nv, so = { tep: h.tep?.length, hd: h.hop_dong.filter(i => !i.bo).length, ts: h.tai_san.filter(t => !t.tra).length, viec: h.viec.filter(v => !v.xong_luc && (v.nhom === 'nghi' || !n.nghi_viec)).length };
      ve(khung, html`<div class="nh-dau">${chuDau(n.ten, 'lon', h.nguoi)}<div><h2>${n.ten}</h2><p class="mo">${[n.chuc_danh, h.nguoi.phong].filter(Boolean).join(', ') || n.ma}${NS.kiem(h.nguoi)}</p>${nhanNV(n, h.nay)}</div>
        <div class="nhom-nut"><button type="button" class="nut" data-sua>${icon('sua')}Sửa</button><button type="button" class="nut-icon" data-khac aria-label="Thêm thao tác">${icon('menu')}</button></div></div>
        ${h.nhac_hd ? html`<div class="nhac vang nh-nhac"><span>Hợp đồng ${conChu(h.nhac_hd.con)} (${fmt.ngay(h.nhac_hd.het)})</span><button type="button" class="nut be" data-them-hd>Ký hợp đồng mới</button></div>` : ''}
        ${h.nhac_tv ? html`<div class="nhac vang nh-nhac"><span>Thử việc ${conChu(h.nhac_tv.con)} (${fmt.ngay(h.nhac_tv.het)})</span><button type="button" class="nut be" data-chinh>Chuyển chính thức</button></div>` : ''}
        <div class="tab gach">${Object.entries(TAB).map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${k === tab}">${t}${so[k] ? html` ${dem(so[k])}` : ''}</button>`)}</div><div class="nh-than">${than[tab]()}</div>`);
    };
    const vt = ganVT(d, () => h, () => hien(), tai); await vt.nap();
    const moTK = () => { const t = h.tai_khoan; d.dong(); App.diToi('nhan-su', t ? { id: t.id } : {}); };
    const ctx = cu => ({ cu, loaiHD: h.loai_hd, nay: h.nay, vao: h.nv.ngay_vao });
    const cuoi = () => h.hop_dong.filter(i => !i.bo).sort((a, b) => (b.den || '9999').localeCompare(a.den || '9999'))[0];
    const viec = { hd: () => hopHD(h.nv, ctx(cuoi()), () => tai('hd')), chinh: () => hopChinh(h.nv, h.nhac_tv.het, h.nay, tai) };
    on(d, 'click', '[data-tab]', b => { tab = b.dataset.tab; hien(); }); d.addEventListener('doi-tep', () => tai());
    on(d, 'click', '[data-sua]', () => hopHoSo(h.nv, h.tai_khoan, tai));
    on(d, 'click', '[data-tk]', moTK); on(d, 'click', '[data-chinh]', viec.chinh); on(d, 'click', '[data-them-hd]', viec.hd);
    on(d, 'click', '[data-them-ts]', () => hopTS(h.nv, h.nay, tai));
    on(d, 'click', '[data-khac]', b => App.menu(b, [{ ten: h.tai_khoan ? 'Mở tài khoản CRM' : 'Mở màn Tài khoản', icon: 'khoa', lam: moTK },
      h.nv.nghi_viec ? { ten: 'Ghi đi làm lại', icon: 'lap', lam: () => hopLai(h, tai) } : { ten: 'Ghi nghỉ việc', icon: 'ra', do: true, lam: () => hopNghi(h, tai) }]));
    on(d, 'click', '[data-hd-menu]', b => { const i = h.hop_dong.find(x => x.id === +b.dataset.hdMenu); App.menu(b, [{ ten: 'Sửa số, bản ký, ghi chú', icon: 'sua', lam: () => hopHD(h.nv, { ...ctx(), sua: i }, tai) },
      { ten: 'Bỏ hợp đồng này', icon: 'dong', do: true, lam: async () => { if (await App.hoi('Bỏ hợp đồng này?', { nut: 'Bỏ hợp đồng', nguy: true, giaiThich: `${i.loai}, từ ${fmt.ngay(i.tu)}. Dùng khi nhập sai. Bản này vẫn hiện mờ trong hồ sơ, không khôi phục được.` })) App.lam(null, async () => { await api.post(A + '/hop-dong/bo', { id: i.id }); App.toast('Đã bỏ hợp đồng'); await tai(); }); } }]); });
    on(d, 'click', '[data-tra]', b => { const t = h.tai_san.find(x => x.id === +b.dataset.tra); App.modal({ tieuDe: `Nhận lại ${t.ten}`, rong: 'nho', nut: 'Ghi đã trả', than: html`<div class="luoi mot">${o('Ngày trả', oNgay('tra', h.nay, { min: t.giao, max: h.nay }))}${o('Tình trạng', html`<input name="ghi_chu" placeholder="Còn tốt, đủ phụ kiện">`)}</div>`,
      luu: async f => { await api.post(A + '/tai-san/tra', { id: t.id, ...f }); App.toast('Đã ghi trả thiết bị'); await tai(); } }); });
    on(d, 'change', '[data-xong]', async i => { const muon = i.checked; if (await App.lam(null, () => api.post(A + '/viec/xong', { id: +i.dataset.xong, xong: muon }))) await tai(); else i.checked = !muon; });
    /* Enter trong ô này là thêm việc, không được đóng ngăn kéo */
    const themViec = () => { const f = $('.nh-them-viec', d), i = $('input', f); return App.lam($('button', f), async () => { await api.post(A + '/viec', { nv_id: h.nv.id, nhom: f.dataset.nhom, ten: i.value }); await tai(); }); };
    on(d, 'click', '.nh-them-viec button', themViec);
    on(d, 'keydown', '.nh-them-viec input', (b, e) => { if (e.key === 'Enter') { e.preventDefault(); themViec(); } });
    hien();
    if (sau && viec[sau]) viec[sau]();
  };

  /* ---------- Phòng ban ---------- */
  const hopPhong = async () => {
    let ds = (await api.get(A + '/phong')).ds, doiRoi = false;
    const d = App.modal({ tieuDe: 'Phòng ban', than: html`<div data-p></div><div class="tt-tren"><button type="button" class="nut" data-them-p>${icon('them')}Thêm phòng</button></div>` }), khung = $('[data-p]', d);
    const hien = () => ve(khung, html`<ul class="nh-ds">${ds.map(p => html`<li class="${p.an ? 'nh-bo' : ''}"><div><b>${p.ten}</b>${p.an ? NS.nhan(['Đang ẩn', 'dung']) : ''}<small>${p.so - p.sap} người${p.sap ? `, ${p.sap} sắp vào` : ''}${p.kiem ? `, thêm ${p.kiem} kiêm nhiệm` : ''}, ${p.truong ? `trưởng phòng ${p.truong}` : 'chưa có trưởng phòng'}</small></div><button type="button" class="nut be" data-p-sua="${p.id}">Sửa</button></li>`)}</ul>`);
    d.addEventListener('close', () => { if (doiRoi) App.lamMoi(); });
    const sua = async p => {
      const c = await NS.chung();
      App.modal({
        tieuDe: p ? `Sửa phòng ${p.ten}` : 'Thêm phòng', rong: 'nho', than: html`<div class="luoi mot">${o('Tên phòng', html`<input name="ten" value="${p?.ten || ''}" autocomplete="off">`, { bat: true })}
          ${o('Trưởng phòng', NS.chonNV('truong_id', c.nv.filter(n => !n.nghi_viec || n.id === p?.truong_id), p?.truong_id || '', { rong: 'Chưa có' }), { goi: 'Xem công, duyệt đơn của người trong phòng chưa có quản lý riêng' })}${p ? html`<label class="kiem"><input type="checkbox" name="an" ${p.an ? 'checked' : ''}>Ẩn phòng này</label>` : ''}</div>`,
        luu: async f => { await api.post(A + '/phong', { ...f, ...(p ? { id: p.id } : {}) }); NS.bo(); doiRoi = true; App.toast('Đã lưu phòng ban'); ds = (await api.get(A + '/phong')).ds; hien(); },
      });
    };
    on(d, 'click', '[data-p-sua]', b => sua(ds.find(p => p.id === +b.dataset.pSua))); on(d, 'click', '[data-them-p]', () => sua());
    hien();
  };

  /* Tạo hồ sơ hàng loạt: chọn phòng cho ai thì tạo cho người đó, không cần thêm ô đánh dấu */
  const hopTuTK = async () => {
    const c = await NS.chung(), ds = D.nhac.tai_khoan, phong = c.phong.filter(p => !p.an).map(p => [p.id, p.ten]);
    App.modal({
      tieuDe: 'Tạo hồ sơ từ tài khoản CRM', nut: 'Tạo hồ sơ', than: html`<p class="mo tt-duoi">Chọn phòng cho ai thì tạo hồ sơ cho người đó, bỏ trống thì để sau. Ngày vào làm đang điền theo ngày lập tài khoản, sửa lại cho đúng vì phép năm tính từ ngày này.</p>
        <ul class="nh-ds nh-tk">${ds.map(t => html`<li><div class="co-dd">${chuDau(t.ten, 'be', t)}<div><b>${t.ten}</b><small>${t.ten_dang_nhap}</small></div></div>${chon('p' + t.id, phong, '', { rong: 'Chọn phòng', nhan: 'Phòng của ' + t.ten })}<input type="date" name="v${t.id}" value="${/^\d{4}-/.test(t.tao || '') ? t.tao : D.nay}" aria-label="Ngày vào làm của ${t.ten}"></li>`)}</ul>`,
      luu: async f => {
        const gui = ds.filter(t => f['p' + t.id]).map(t => ({ tai_khoan_id: t.id, phong_id: +f['p' + t.id], ngay_vao: f['v' + t.id] }));
        if (!gui.length) throw new Error('Chọn phòng cho ít nhất một người');
        const kq = await api.post(A + '/tu-tai-khoan', { ds: gui }); NS.bo(); baoThem(`Đã tạo ${kq.so} hồ sơ`, kq.bao); App.lamMoi();
      },
    });
  };

  /* ---------- Màn Nhân viên ---------- */
  const NHAC_GON = 4;
  const dongNhac = n => [
    ...n.hop_dong.map(i => ({ i, chu: html`${i.loai === 'Thử việc' ? 'Hợp đồng thử việc' : i.loai === 'Cộng tác viên' ? 'Hợp đồng cộng tác' : 'Hợp đồng'} ${conChu(i.con)}`, gap: i.con < 0, nut: 'Ký mới', viec: 'hd', tab: 'hd' })),
    ...n.thu_viec.map(i => ({ i, chu: html`Thử việc ${conChu(i.con)}`, gap: i.con < 0, nut: 'Chính thức', viec: 'chinh', tab: 'tin' })),
    ...n.viec.map(i => ({ i, chu: html`${i.nhom === 'nghi' ? 'Nghỉ việc' : 'Nhận người mới'}, còn ${i.so} việc`, gap: i.nhom === 'nghi', nut: 'Xem việc', viec: '', tab: 'viec' })),
  ].sort((a, b) => b.gap - a.gap);
  const khoiNhac = n => {
    const ds = dongNhac(n);
    return !ds.length && !n.sinh_nhat.length && !n.tai_khoan.length ? '' : Tam.the({ icon: ds.length ? 'canh' : 'lich', ten: ds.length ? html`Cần xử lý ${dem(ds.length)}` : 'Sắp tới' }, html`${n.tai_khoan.length ? html`<div class="nhac nh-nhac"><span>${n.tai_khoan.length} tài khoản CRM chưa có hồ sơ nên chưa chấm công được</span><button type="button" class="nut be" data-tu-tk>Tạo hồ sơ</button></div>` : ''}
      ${ds.length ? html`<ul class="nh-can">${ds.map((x, k) => html`<li ${k >= NHAC_GON ? 'hidden' : ''}><button type="button" class="nh-ai" data-mo="${x.i.nv}" data-o="${x.tab}">${chuDau(x.i.nguoi.ten, 'be', x.i.nguoi)}<span><b>${x.i.nguoi.ten}</b><small class="${x.gap ? 'qua-han' : ''}">${x.chu}</small></span></button><button type="button" class="nut be" data-mo="${x.i.nv}" data-o="${x.tab}" data-viec="${x.viec}">${x.nut}</button></li>`)}</ul>
        ${ds.length > NHAC_GON ? html`<button type="button" class="nut phu be" data-het>Xem thêm ${ds.length - NHAC_GON}</button>` : ''}` : ''}
      ${n.sinh_nhat.length ? html`<p class="nh-sn">${icon('lich')}<span>Sinh nhật: ${n.sinh_nhat.map((i, k) => html`${k ? '; ' : ''}<b>${i.nguoi.ten}</b> ${i.con ? `${i.ngay}` : 'hôm nay'}`)}</span></p>` : ''}`);
  };
  /* Đầu màn: ô lọc theo tình trạng, rồi quân số đi lên hay xuống, phòng nào bao nhiêu người, việc nào phải làm */
  const oLoc = q => { const h = D.hinh, d = D.dem; return Tam.nhom({ thuoc: 'data-tt', dang: q.tt, nhan: 'Lọc theo tình trạng', ds: [
    { khoa: 'lam', ten: 'Đang làm', so: d.lam, icon: 'khach', mau: 'xanh', phu: h ? `${h.phong.filter(p => p.id).length} phòng` : '' }, (D.sap_vao > 0 || q.tt === 'sap_vao') && { khoa: 'sap_vao', ten: 'Sắp vào', so: D.sap_vao, icon: 'lich', mau: 'xanh', phu: 'Chưa tới ngày vào làm' }, { khoa: 'thu_viec', ten: 'Thử việc', so: d.thu_viec, icon: 'viec', mau: 'cam', phu: d.thu_viec ? `${D.nhac.thu_viec.length} người sắp hết` : 'Không có ai' },
    d.sap_het != null && { khoa: 'sap_het', ten: 'Sắp hết hạn', so: d.sap_het, icon: 'canh', mau: d.sap_het ? 'do' : 'xam', phu: 'Hợp đồng, thử việc' }, { khoa: 'nghi', ten: 'Đã nghỉ', so: d.nghi, icon: 'ra', mau: 'xam', phu: h ? `${h.nghi} người trong 12 tháng` : '' }, D.so_ai > 0 && { khoa: 'ai', ten: 'Nhân sự AI', so: D.so_ai, icon: 'may', mau: 'tim', phu: 'Không tính lương, công' }].filter(Boolean) }); };
  const cacTam = q => { const h = D.hinh, s = h?.quan_so, doi = s && s.at(-1).so - s[0].so, chuT = t => `${t.slice(5)}/${t.slice(0, 4)}`, ten = h?.phong.filter(p => p.id) || [], trong_ = h?.phong.find(p => !p.id)?.so;
    return Tam.luoi([s?.at(-1).so ? Tam.tien({ icon: 'bieudo', ten: 'Quân số 12 tháng', so: doi > 0 ? `Tăng ${doi}` : doi < 0 ? `Giảm ${-doi}` : 'Không đổi', phu: `${doi ? 'người ' : ''}so với cuối tháng ${chuT(s[0].thang)}`, cot: s.map(x => ({ nhan: chuT(x.thang), so: x.so, chu: `${x.so} người` })),
      duoi: [[h.vao, 'vào mới'], [h.nghi, 'nghỉ việc'], [h.tham_nien < 12 ? `${h.tham_nien} tháng` : `${(h.tham_nien / 12).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} năm`, 'gắn bó trung bình', 'Tính từ ngày vào làm của người đang làm']] }) : '',
      ten.length ? Tam.the({ icon: 'van_phong', ten: 'Người theo phòng', phu: trong_ ? `${trong_} người chưa xếp` : 'Tính theo phòng chính' }, NS.thanh(ten.map(p => ({ khoa: p.id, ten: p.ten, so: p.so })), { thuoc: 'data-loc-phong', dang: q.phong })) : '', khoiNhac(D.nhac)]); };
  const chuHD = h => !h ? html`<span class="mo">Chưa có</span>` : !h.den ? 'Không thời hạn' : html`<span class="${h.con < 0 ? 'qua-han' : ''}" title="${h.loai}">${h.con < 0 ? 'Hết hạn' : 'Tới'} ${fmt.ngay(h.den)}</span>`;
  /* Nhân sự AI (nv_ai.py): không có lương, hợp đồng, chấm công */
  const bangAi = () => html`<table><thead><tr><th>Nhân sự AI</th><th>Việc phụ trách</th><th>Ai duyệt</th><th>Việc</th><th>30 ngày qua</th><th></th></tr></thead><tbody>${D.ai.map(n => html`<tr><td class="dau-the"><div class="co-dd"><img class="dd" src="/tt/img/dt-${n.ma}.svg" alt="" width="36" height="36"><div><b>${n.ten}</b><small>${n.chuc}</small></div></div></td><td class="ca-dong">${n.viec}</td><td class="ca-dong"><small class="mo">Người duyệt</small> ${n.duyet || 'Chủ hệ thống'}</td>${n.bao == null ? html`<td>${fmt.so(n.mo)} đang mở</td><td>${fmt.so(n.xong)} xong</td>` : html`<td></td><td>${fmt.so(n.bao)} chỗ kẹt đã báo</td>`}<td class="goc-the phai-chu"><span class="tt ns-ai">AI</span></td></tr>`)}</tbody></table>`;
  const bang = (q, nay) => q.tt === 'ai' ? bangAi() : html`${phanTrang({ tong: D.tong, trang: D.trang, moi: q.moi })}${D.ds.length ? html`<table><thead><tr><th>Nhân viên</th><th>Phòng</th><th>Dự án phụ trách</th><th>Quản lý</th><th>Điện thoại</th><th>${q.tt === 'nghi' ? 'Ngày cuối' : 'Vào làm'}</th><th>Hợp đồng</th><th></th></tr></thead><tbody>${D.ds.map(n => html`<tr data-id="${n.id}" tabindex="0">
    <td class="dau-the">${NS.nguoi(n, [n.ma, n.chuc_danh].filter(Boolean).join(', '))}</td><td data-nhan="Phòng"><b class="nh-phong">${chua(n.phong, 'Chưa xếp')}</b>${q.phong && n.phong_id !== +q.phong ? html`<em class="ns-kn">Kiêm nhiệm</em>` : NS.kiem(n)}</td><td data-nhan="Dự án" class="nh-da ${n.du_an.length ? '' : 'bo-dd'}">${n.du_an.length ? html`<span title="${n.du_an.join(', ')}">${n.du_an.slice(0, 3).map(t => html`<i>${t}</i>`)}${n.du_an.length > 3 ? html`<i>+${n.du_an.length - 3}</i>` : ''}</span>` : html`<span class="mo">Chưa có</span>`}</td><td class="bo-dd">${n.quan_ly}</td><td data-nhan="Điện thoại" class="so nh-sdt ${n.sdt ? '' : 'bo-dd'}">${goi(n.sdt)}</td>
    <td class="so bo-dd">${fmt.ngay(q.tt === 'nghi' ? n.ngay_nghi : n.ngay_vao)}</td><td class="bo-dd">${chuHD(n.hd)}</td><td class="goc-the phai-chu">${D.so_ai ? html`<span class="tt">Người</span> ` : ''}${nhanNV(n, nay)}</td></tr>`)}</tbody></table>`
    : q.tim || q.phong ? trong('Không có ai khớp', 'Thử bỏ bớt điều kiện lọc.') : q.tt === 'nghi' ? trong('Chưa có ai nghỉ việc') : q.tt === 'sap_vao' ? trong('Không có ai sắp vào làm') : q.tt === 'thu_viec' ? trong('Không có ai đang thử việc') : q.tt === 'sap_het' ? trong('Chưa có hợp đồng nào sắp hết hạn') : trong('Chưa có nhân viên nào', D.nhac.tai_khoan.length ? 'Bấm Tạo hồ sơ ở trên để lấy sẵn từ tài khoản CRM.' : 'Bấm Thêm nhân viên để bắt đầu.')}`;

  App.page('nhan-vien', {
    ten: 'Nhân viên', icon: 'khach',
    async render(el, q0) {
      const q = { tt: ['sap_vao', 'nghi', 'thu_viec', 'sap_het', 'ai'].includes(q0.tt) ? q0.tt : 'lam', tim: q0.tim || '', phong: q0.phong || '', trang: +q0.trang || 1, moi: soDong() };
      const lay = () => api.get(A, NS.sach({ ...q }));
      const [d1, c] = await Promise.all([lay(), NS.chung()]); D = d1;
      const soNhac = dongNhac(D.nhac).length + !!D.nhac.tai_khoan.length;
      ve(el, html`<div class="dau"><h1>Nhân viên</h1>${soNhac || D.nhac.sinh_nhat.length ? html`<button type="button" class="nut nh-mo-nhac ${soNhac ? 'co' : ''}" data-mo-nhac aria-expanded="false" aria-label="${soNhac ? `${soNhac} việc cần xử lý` : 'Sinh nhật sắp tới'}">${icon(soNhac ? 'canh' : 'lich')}${soNhac || D.nhac.sinh_nhat.length}</button>` : ''}<button type="button" class="nut nh-may" data-phong-ban>${icon('van_phong')}Phòng ban</button><button type="button" class="nut nh-may" data-chuc-danh>${icon('cot')}Chức danh</button><button type="button" class="nut nh-dt" data-co-cau aria-label="Phòng ban, chức danh">${icon('van_phong')}</button><button type="button" class="nut chinh" data-them aria-label="Thêm nhân viên">${icon('them')}Thêm<span class="ns-dai">nhân viên</span></button></div>
        <div data-o-loc>${oLoc(q)}</div>${NS.khoiHinh('nhan-vien', 'Cơ cấu và việc cần làm', html`<div data-tam>${cacTam(q)}</div>`, 'Bấm vào phòng để lọc danh sách bên dưới')}
        <div class="loc"><input type="search" name="tim" value="${q.tim}" placeholder="Tìm tên, mã, số điện thoại" aria-label="Tìm nhân viên">${chon('phong', c.phong.filter(p => !p.an).map(p => [p.id, p.ten]), q.phong, { rong: 'Tất cả phòng', nhan: 'Phòng' })}${NS.nutHinh('nhan-vien')}</div><div class="bang the" data-ds>${bang(q, D.nay)}</div>`);
      const host = $('[data-ds]', el); let luot = 0;
      const tai = async (them, giuTrang) => {
        Object.assign(q, giuTrang ? {} : { trang: 1 }, them); const l = ++luot;
        history.replaceState(history.state, '', '#nhan-vien' + ((s => s && '?' + s)(new URLSearchParams(NS.sach({ tt: q.tt === 'lam' ? '' : q.tt, tim: q.tim, phong: q.phong, trang: q.trang > 1 ? q.trang : '' })).toString())));
        let m; try { m = await App.nap(host, lay); } catch (e) { return App.toast(e.message, 'loi'); }
        if (l !== luot) return;
        D = m; q.trang = D.trang; ve(host, bang(q, D.nay)); ve($('[data-o-loc]', el), oLoc(q)); ve($('[data-tam]', el), cacTam(q));
      };
      NS.ganHinh(el); on(el, 'click', '[data-tt]', b => tai({ tt: b.dataset.tt }));
      on(el, 'click', '[data-loc-phong]', b => { const p = b.dataset.locPhong === String(q.phong) ? '' : b.dataset.locPhong; $('[name=phong]', el).value = p; tai({ phong: p }); });
      /* Điện thoại: nút cảnh báo cạnh tên màn mở khối hình, cuộn tới việc cần làm */
      on(el, 'click', '[data-mo-nhac]', b => { const m = $('[data-mo-hinh]', el); m.click(); const mo = m.getAttribute('aria-expanded'); b.setAttribute('aria-expanded', mo); if (mo === 'true') $('.nh-can, .nh-sn, .nh-nhac', el)?.closest('.tm-the').scrollIntoView({ block: 'center' }); });
      on(el, 'input', '[name=tim]', tre(i => tai({ tim: i.value.trim() }))); on(el, 'change', '[name=phong]', s => tai({ phong: s.value }));
      on(host, 'click', '[data-trang]', b => tai({ trang: +b.dataset.trang }, true)); on(host, 'change', '[name=moi]', s => tai({ moi: +s.value }));
      on(host, 'click', 'tr[data-id]', (r, e) => { if (!e.target.closest('a')) moHoSo(+r.dataset.id); });
      on(host, 'keydown', 'tr[data-id]', (r, e) => { if (e.key === 'Enter' && e.target === r) moHoSo(+r.dataset.id); });
      on(el, 'click', '[data-mo]', b => moHoSo(+b.dataset.mo, b.dataset.o, b.dataset.viec));
      on(el, 'click', '[data-het]', b => { $$('.nh-can li', el).forEach(l => { l.hidden = false; }); b.remove(); });
      on(el, 'click', '[data-tu-tk]', b => App.lam(b, hopTuTK)); on(el, 'click', '[data-phong-ban]', b => App.lam(b, hopPhong)); on(el, 'click', '[data-chuc-danh]', b => App.lam(b, NS.hopChuc)); on(el, 'click', '[data-co-cau]', b => App.menu(b, [{ ten: 'Phòng ban', icon: 'van_phong', lam: hopPhong }, { ten: 'Chức danh', icon: 'cot', lam: NS.hopChuc }]));
      on(el, 'click', '[data-them]', b => App.lam(b, () => hopHoSo(null, null, async id => { await App.lamMoi(); moHoSo(id, 'viec'); })));
      if (/^\d+$/.test(q0.id || '')) { history.replaceState(null, '', '#nhan-vien'); setTimeout(() => moHoSo(+q0.id, q0.o in TAB ? q0.o : 'tin')); }
    },
  });

  /* ---------- Hồ sơ của tôi ---------- */
  App.page('ho-so-toi', {
    ten: 'Hồ sơ của tôi', icon: 'nguoi',
    async render(el) {
      const h = await api.get(A + '/mot'), n = h.nv, thieu = [!n.sdt && 'số điện thoại', !n.email && 'email', !n.ngay_sinh && 'ngày sinh', !n.dia_chi && 'địa chỉ', !n.khan_sdt && 'người liên hệ khẩn'].filter(Boolean), viec = h.viec.filter(v => !v.xong_luc);
      ve(el, html`<div class="dau"><h1>Hồ sơ của tôi</h1></div>
        <div class="o-luoi"><section class="khoi r6"><div class="nh-dau">${chuDau(n.ten, 'lon', h.nguoi)}<div><h2>${n.ten}</h2><p class="mo">${[n.chuc_danh, h.nguoi.phong].filter(Boolean).join(', ')}${NS.kiem(h.nguoi)}</p>${nhanNV(n, h.nay)}</div></div>
          ${h.kiem_nhiem.length ? khoiVT(h, null, null) : ''}${dl([['Mã nhân viên', n.ma], !h.kiem_nhiem.length && ['Quản lý trực tiếp', chua(h.quan_ly, 'Theo trưởng phòng')], ['Vào làm', html`${fmt.ngay(n.ngay_vao)}${thamNien(n.ngay_vao, h.nay) ? html` <span class="mo">(${thamNien(n.ngay_vao, h.nay)})</span>` : ''}`], ['Ca làm', n.cham ? h.ca : 'Không phải chấm công'], [`Phép năm ${h.nam}`, html`${phepChu(h.phep)}${NS.thanhPhep(h.phep)}`, true]])}
          <p class="mo nho-chu tt-tren">Sai thông tin ở phần này thì báo Quản trị nhân sự sửa.</p></section>
        <section class="khoi r6"><div class="khoi-dau"><h2>Liên hệ của tôi</h2><button type="button" class="nut ${thieu.length ? 'chinh' : ''}" data-sua>${icon('sua')}Sửa</button></div>${thieu.length ? html`<p class="nhac vang tt-duoi">${icon('canh')}<span>Còn thiếu ${thieu.join(', ')}. Bấm Sửa để điền.</span></p>` : ''}
          ${dl([n.sdt && ['Số điện thoại', goi(n.sdt)], ['Email', chua(n.email)], ['Ngày sinh', n.ngay_sinh ? fmt.ngay(n.ngay_sinh) : chua('')], ['Tên đăng nhập', h.tai_khoan.ten_dang_nhap], n.dia_chi && ['Địa chỉ', n.dia_chi, true], (n.khan_ten || n.khan_sdt) && ['Người liên hệ khẩn', html`${n.khan_ten} ${n.khan_sdt ? goi(n.khan_sdt) : ''}`, true]])}</section>
        <section class="khoi r6"><h2>Hợp đồng</h2>${h.hop_dong.length ? html`<ul class="nh-ds">${h.hop_dong.map(i => theHD(i))}</ul>` : html`<p class="mo">Chưa có hợp đồng trong hồ sơ.</p>`}</section>
        <section class="khoi r6"><h2>Thiết bị đang giữ</h2>${h.tai_san.some(t => !t.tra) ? html`<ul class="nh-ds">${h.tai_san.filter(t => !t.tra).map(t => theTS(t))}</ul>` : html`<p class="mo">Bạn chưa giữ thiết bị nào của công ty.</p>`}</section>
        ${viec.length ? html`<section class="khoi"><h2>Việc còn chờ nhân sự làm cho bạn</h2><ul class="nh-cho">${viec.map(v => html`<li>${v.ten}</li>`)}</ul></section>` : ''}</div>`);
      on(el, 'click', '[data-sua]', () => App.modal({
        tieuDe: 'Sửa liên hệ của tôi', than: html`<div class="luoi">${o('Số điện thoại', html`<input name="sdt" type="tel" inputmode="tel" autocomplete="tel" value="${n.sdt}">`)}${o('Email', html`<input name="email" type="email" autocomplete="email" autocapitalize="none" value="${n.email}">`)}${o('Ngày sinh', oNgay('ngay_sinh', n.ngay_sinh))}${o('Địa chỉ đang ở', html`<input name="dia_chi" autocomplete="street-address" value="${n.dia_chi}">`, { ca: true })}
          ${o('Người liên hệ khẩn', html`<input name="khan_ten" value="${n.khan_ten}" placeholder="Tên, quan hệ">`, { goi: 'Người công ty gọi khi có việc gấp' })}${o('SĐT người liên hệ khẩn', html`<input name="khan_sdt" type="tel" inputmode="tel" value="${n.khan_sdt}">`)}</div>`,
        luu: async f => { await api.post(A + '/toi', f); App.toast('Đã lưu'); App.lamMoi(); },
      }));
    },
  });
})();
