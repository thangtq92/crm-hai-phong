'use strict';
/* Màn Dự án: danh sách, tạo dự án theo từng bước, thiết lập dự án có sẵn.
   Đường dẫn: #du-an | #du-an?xem=tao&b=1.. | #du-an?xem=sua&ma=..&tab=.. */
(() => {
  const D = '/tt/api/du-an/', MOI_LAN = 50, NHAP = 'hp-du-an-moi';
  const KIEU = [['chu', 'Chữ ngắn', 'Ví dụ: nghề nghiệp'], ['dai', 'Ghi chú dài', 'Nhiều dòng'], ['chon', 'Chọn một', 'Danh sách có sẵn, chọn một'], ['nhieu', 'Chọn nhiều', 'Danh sách có sẵn, chọn nhiều'],
    ['ngay', 'Ngày', 'Ví dụ: ngày sinh'], ['so', 'Số', 'Ví dụ: chiều cao'], ['co', 'Có / Không', 'Một ô đánh dấu']];
  const TEN_KIEU = Object.fromEntries(KIEU), BIEN = [['mau_sac', 'Màu'], ['size', 'Size']];
  const GOI_Y = [['Mua cho ai', 'chon', ['Bản thân', 'Người nhà', 'Làm quà']], ['Ngày sinh', 'ngay'], ['Nghề nghiệp', 'chu'], ['Chiều cao (cm)', 'so'], ['Cân nặng (kg)', 'so'], ['Dịp cần hàng', 'chu'], ['Đã xem mẫu', 'co']];
  const LOAI = [['ban_le', 'Bán lẻ', 'hop', 'Bán sản phẩm cho người mua: khách, đơn hàng, chăm sóc, quảng cáo'], ['dich_vu', 'Dịch vụ cho công ty khác', 'viec', 'Làm theo kế hoạch, giao người làm, hai bên duyệt từng hạng mục']];
  const BUOC = [['ten', 'Tên', 'Dự án tên là gì?'], ['khung', 'Khung', 'Bắt đầu từ khung nào?'], ['hang', 'Sản phẩm', 'Dự án bán sản phẩm gì?'], ['o', 'Thông tin khách', 'Cần ghi thêm gì về khách?'],
    ['moc', 'Mốc chăm', 'Nhắc chăm khách vào ngày nào?'], ['ql', 'Quản lý', 'Ai quản lý dự án này?'], ['lai', 'Xem lại', 'Xem lại rồi tạo']];
  const TAB = [['ten', 'Chung'], ['o', 'Thông tin khách'], ['moc', 'Mốc chăm'], ['ds', 'Nguồn, lý do']];
  let S = null, dsDA = [], dsNguoi = null;
  const Dv = App.DaDv, laDv = () => S?.loai === 'dich_vu', cacBuoc = () => [['loai', 'Loại dự án', 'Dự án này thuộc loại nào?'], ...(laDv() ? Dv.BUOC : BUOC)];
  const kiem = id => { const l = KIEM[id]?.() || ''; return l || (laDv() && Dv.KIEM(S)[id]?.()) || ''; };
  const vePhan = id => laDv() && Dv.PHAN(S, dsNguoi || [])[id] ? html`${id === 'ng' ? PHAN.ql() : ''}${Dv.PHAN(S, dsNguoi || [])[id]()}${id === 'lai' ? oMau() : ''}` : PHAN[id]();

  /* Mở dự án có thể mất hơn 15 giây nên tự đặt hạn chờ */
  const gui = (viec, body) => api._goi(D + viec, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify(body), signal: AbortSignal.timeout(150000) });
  const khongDau = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLowerCase();
  const taoMa = s => khongDau(s).replace(/[^a-z0-9]+/g, '-').replace(/^[^a-z]+|-+$/g, '').slice(0, 30).replace(/-+$/, '');
  const dongChu = s => { const co = new Set(); return String(s).split(/[\n;]/).map(x => x.trim()).filter(x => x && !co.has(x.toLowerCase()) && co.add(x.toLowerCase())); };
  const cacMuc = s => { const co = new Set(); return String(s).split(/[,;/\n]/).map(x => x.trim()).filter(x => x && !co.has(x.toLowerCase()) && co.add(x.toLowerCase())); };
  /* "320.000đ", "320k", "1,2tr", 320000 -> số */
  const docGia = s => {
    const t = khongDau(s).replace(/\s|vnd|d$/g, ''), m = t.match(/^([\d.,]+)(k|n|nghin|ngan|tr|trieu)?$/);
    if (!m) return null;
    return m[2] ? Math.round(parseFloat(m[1].replace(',', '.')) * (m[2][0] === 't' ? 1e6 : 1e3)) : Number(m[1].replace(/[.,]\d{1,2}$/, '').replace(/\D/g, ''));
  };
  const luuNhap = tre(() => { if (S?.che === 'tao') try { sessionStorage.setItem(NHAP, JSON.stringify(S)); } catch { } }, 300);
  const logo = d => d.co_logo ? html`<img class="da-logo" src="/tt/logo/${d.ma}?v=${d.phien || ''}" alt="" width="48" height="48">` : html`<span class="da-logo da-chu">${chuDau(d.ten, 'to')}</span>`;

  /* ---------- Danh sách ---------- */
  const TT = { chay: ['tot', 'Đang chạy'], dang_mo: ['chu-y', 'Đang mở'], loi: ['xau', 'Gặp lỗi'], tat: ['', 'Đã tắt'], thieu: ['xau', 'Thiếu tệp'] };
  const NHANH = [['khach', 'Khách'], ['don', 'Đơn'], ['bao-cao', 'Báo cáo']];
  async function veDS(el) {
    const { ds, goi } = await api.get(D + 'ds'); dsDA = ds;
    if (goi && !dsDA.length) return App.DaNhanh.ve(el);
    const het = goi && goi.du_an >= goi.so_du_an;
    ve(el, html`<div class="dau da-ds"><div><h1>Dự án</h1><p>${dsDA.length ? `${dsDA.filter(d => d.trang_thai === 'chay').length} trong ${dsDA.length} dự án đang chạy, ${fmt.so(dsDA.reduce((a, d) => a + (d.khach || 0), 0))} khách mua hàng` : ''}</p></div>
      ${goi ? html`<button type="button" class="nut chinh" data-nhanh ${het ? 'disabled' : ''}>${icon('them')}Tạo dự án</button>` : html`<a class="nut chinh" href="#du-an?xem=tao">${icon('them')}Tạo dự án</a>`}</div>${goi ? App.DaNhanh.goi(goi) : ''}
      ${dsDA.length ? html`<div class="da-luoi">${dsDA.map(d => {
        const [mau, chu] = TT[d.trang_thai] || TT.tat;
        return html`<article class="khoi da-the ${mau || 'tat'}"><div class="da-the-dau">${logo(d)}<div><h2 class="cat" title="${d.ten}">${d.ten}</h2><p class="mo" title="${d.mo_ta}">${d.mo_ta || 'Chưa có mô tả'}</p></div><span class="tt ${mau}">${chu}</span></div>
          ${d.loi && d.trang_thai === 'loi' ? html`<p class="nhac do">${icon('canh')}<span>${d.loi}</span></p>` : ''}
          <div class="da-giua">${d.loai === 'dich_vu' ? html`<p class="da-so"><b class="so">${Dv.xong(d)}</b> hạng mục xong</p>` : html`<p class="da-so"><b class="so" data-chay="khach-${d.ma}">${d.khach == null ? '–' : fmt.so(d.khach)}</b> khách</p>`}${d.trang_thai === 'chay' && d.vao ? html`<nav aria-label="Mở nhanh ${d.ten}">${(d.loai === 'dich_vu' ? Dv.NHANH : NHANH).map(([m, t]) => html`<a href="/${d.ma}/#${m}">${t}</a>`)}</nav>` : ''}</div>
          <div class="nhom-nut">${d.trang_thai === 'chay' && d.vao ? html`<a class="nut chinh" href="/${d.ma}/">Vào${icon('phai')}</a>` : d.trang_thai === 'chay' ? html`<a class="nut" href="#nhan-su?id=${App.me.id}" title="Bạn chưa có hồ sơ trong dự án này">Cho tôi vào</a>` : !d.bat ? html`<button type="button" class="nut chinh" data-bat="${d.ma}">Bật lại</button>` : ''}
            ${d.trang_thai !== 'thieu' ? html`<a class="nut" href="#du-an?xem=sua&ma=${d.ma}">${icon('caidat')}Thiết lập</a>` : ''}
            <button type="button" class="nut-icon" data-them="${d.ma}" aria-label="Thao tác khác với ${d.ten}">${icon('ba_cham')}</button></div></article>`;
      })}</div>` : html`<div class="khoi">${trong('Chưa có dự án nào', 'Tạo dự án đầu tiên, mất khoảng 3 phút.', html`<a class="nut chinh" href="#du-an?xem=tao">${icon('them')}Tạo dự án</a>`)}</div>`}`);
    el.onclick = e => {
      const nh = e.target.closest('[data-nhanh]'); if (nh) return App.lam(nh, () => App.DaNhanh.hop());
      const b = e.target.closest('[data-bat]'), t = e.target.closest('[data-them]');
      if (b) batTat(b, b.dataset.bat, true);
      if (t) {
        const d = dsDA.find(x => x.ma === t.dataset.them);
        App.menu(t, [d.bat ? { ten: 'Tắt dự án', icon: 'khoa', do: true, lam: () => batTat(t, d.ma, false) } : { ten: 'Bật dự án', icon: 'lap', lam: () => batTat(t, d.ma, true) },
          d.bat && d.trang_thai !== 'thieu' && { ten: 'Mở lại', icon: 'lap', lam: () => batTat(t, d.ma, true) }]);
      }
    };
  }
  async function batTat(nut, ma, bat) {
    const ten = dsDA.find(d => d.ma === ma).ten;
    if (!bat && !await App.hoi(`Tắt ${ten}?`, { nut: 'Tắt dự án', nguy: true, giaiThich: 'Nhân viên không vào được cho tới khi bật lại. Dữ liệu vẫn giữ nguyên.' })) return;
    await App.lam(nut, () => gui('bat', { ma, bat }), bat ? `Đã mở ${ten}` : `Đã tắt ${ten}`);
    App.lamMoi();
  }

  /* ---------- Các phần nhập, dùng chung cho Tạo và Thiết lập ---------- */
  const PHAN = {
    loai: () => html`<div class="dd-loai" role="radiogroup" aria-label="Loại dự án">${LOAI.map(([k, t, i, g]) => html`<label class="the-chon"><input type="radio" name="da-loai" value="${k}" ${S.loai === k ? 'checked' : ''}><i>${icon(i)}</i><span><b>${t}</b><small>${g}</small></span></label>`)}</div>
      <p class="mo nho-chu dd-vai">Loại quyết định bộ màn hình và quyền, tạo xong không đổi được. Nhân sự, phân quyền, cài đặt, thông báo dùng chung cho mọi loại.</p>`,
    ten: () => html`<div class="da-logo-o"><span class="da-logo-xem">${S.logo?.url ? html`<img src="${S.logo.url}" alt="Logo">` : S.co_logo ? html`<img src="/tt/logo/${S.ma}?v=${S.phien}" alt="Logo">` : icon('hop')}</span>
        <div><label class="nut">${icon('len')}${S.logo || S.co_logo ? 'Đổi logo' : 'Chọn logo'}<input type="file" class="an-chu" accept="image/png,image/jpeg" data-logo></label><small class="mo">PNG hoặc JPG, tối đa 2 MB${S.che === 'tao' ? '. Chưa có thì để sau.' : ''}</small></div></div>
      <div class="luoi mot">${o('Tên dự án', html`<input data-g="ten" value="${S.ten}" maxlength="60" autocomplete="off" placeholder="${laDv() ? 'Ví dụ: Marketing Hoa Sen' : 'Ví dụ: Trà sen Hồ Tây'}">`, { bat: true })}
        ${S.che === 'tao' ? html`<div class="o"><span>Đường dẫn</span><div class="da-ma"><i>${location.host}/</i><input data-g="ma" value="${S.ma}" maxlength="30" autocomplete="off" spellcheck="false" autocapitalize="off" aria-label="Mã đường dẫn"></div><small data-ma-bao>Tự sinh từ tên. Tạo xong không đổi được.</small></div>`
        : html`<div class="o"><span>Đường dẫn</span><p class="mo">${location.host}/${S.ma}/ <small>Không đổi được</small></p></div>`}
        ${laDv() ? Dv.oTen(S) : ''}
        ${o('Mô tả ngắn', html`<input data-g="mo_ta" value="${S.mo_ta}" maxlength="120" autocomplete="off" placeholder="${laDv() ? 'Ví dụ: Xây bộ tài liệu bán hàng và website' : 'Ví dụ: Trà ướp hoa, bán qua Facebook'}">`)}
        ${S.che === 'sua' && !laDv() ? html`${o('Đơn vị tính', html`<input class="da-ngan" data-g="don_vi" value="${S.don_vi}" maxlength="20">`)}<div class="o"><span>Sản phẩm có</span>${bienThe()}<small>Sản phẩm, giá và combo sửa trong Cài đặt của dự án.</small></div>` : ''}</div>`,
    khung: () => html`<div class="da-khung" role="radiogroup" aria-label="Khung">${[{ ma: '', ten: 'Khung chung', mo_ta: 'Bộ câu tư vấn và mốc chăm dùng cho mọi loại hàng', chung: true }, ...dsDA.filter(d => d.trang_thai !== 'thieu' && d.loai !== 'dich_vu')].map(d => html`
        <label class="the-chon"><input type="radio" name="da-khung" value="${d.ma}" ${S.khung === d.ma ? 'checked' : ''}>${d.chung ? html`<span class="da-logo da-chu">${icon('hop')}</span>` : logo(d)}<span><b>${d.chung ? d.ten : 'Giống ' + d.ten}</b><small>${d.chung ? d.mo_ta : 'Chép kịch bản, ô thông tin, mốc chăm, sản phẩm'}</small></span></label>`)}</div>
      ${S.khung ? html`<p class="nhac vang">${icon('canh')}<span>Không chép khách, đơn và các màn làm riêng. Tạo xong nhớ đọc lại kịch bản vì đang viết cho sản phẩm khác.</span></p>` : ''}`,
    hang: () => {
      const n = S.san_pham.length, hien = S.san_pham.slice(0, S.hien || MOI_LAN), bt = BIEN.filter(([k]) => S.bien_the.includes(k));
      return html`<div class="da-hang-dau">${o('Đơn vị tính', html`<input class="da-ngan" data-g="don_vi" value="${S.don_vi}" maxlength="20" placeholder="hộp, chai, bộ">`)}<div class="o"><span>Sản phẩm có</span>${bienThe()}</div></div>
        <div class="khoi-dau"><h3>Sản phẩm${n ? ` (${n})` : ''}</h3><div class="nhom-nut"><button type="button" class="nut be" data-dan>${icon('chep')}Dán từ Excel</button>${n > 3 ? html`<button type="button" class="nut be phu" data-xoa-het>Xóa hết</button>` : ''}</div></div>
        ${n ? html`<div class="da-sp ${bt.length ? 'bt' + bt.length : ''}"><div class="da-sp-dau" aria-hidden="true"><span>Tên</span><span>Giá bán</span>${bt.map(([, t]) => html`<span>${t}, cách nhau dấu phẩy</span>`)}<span></span></div>
          ${hien.map((s, i) => html`<div class="da-sp-dong"><input data-g="san_pham.${i}.ten" value="${s.ten}" maxlength="100" placeholder="Tên sản phẩm" aria-label="Tên sản phẩm ${i + 1}"><input class="so phai-chu" data-g="san_pham.${i}.gia" data-tien inputmode="numeric" value="${s.gia ? fmt.so(s.gia) : ''}" placeholder="0" aria-label="Giá bán ${i + 1}">
            ${bt.map(([k, t]) => html`<input data-g="san_pham.${i}.${k}" data-muc value="${(s[k] || []).join(', ')}" placeholder="${k === 'size' ? 'S, M, L' : 'Đỏ, Xanh'}" aria-label="${t} ${i + 1}">`)}<button type="button" class="nut-icon" data-xoa="san_pham.${i}" aria-label="Xóa dòng ${i + 1}">${icon('dong')}</button></div>`)}</div>
          ${n > hien.length ? html`<button type="button" class="nut phu" data-hien>Xem thêm ${n - hien.length} sản phẩm</button>` : ''}` : ''}
        <button type="button" class="nut ${n ? 'phu' : ''}" data-them-sp>${icon('them')}Thêm sản phẩm</button>
        ${n ? html`<div class="khoi-dau da-combo-dau"><h3>Combo</h3></div>${S.combo.map((c, i) => html`<div class="da-dong"><div><b>${c.ten}</b><small>${c.dong.map(d => `${S.san_pham.find(s => s.k === d.k)?.ten || '?'} x${d.so}`).join(', ')}</small></div>
          <button type="button" class="nut be" data-combo="${i}">Sửa</button><button type="button" class="nut-icon" data-xoa="combo.${i}" aria-label="Xóa ${c.ten}">${icon('dong')}</button></div>`)}
          <button type="button" class="nut phu" data-combo="-1">${icon('them')}Thêm combo</button>` : ''}`;
    },
    o: () => {
      const co = S.truong.map(t => t.ten.toLowerCase()), goiY = GOI_Y.filter(g => !co.includes(g[0].toLowerCase()));
      return html`<p class="mo da-loi-dan">Tên, số điện thoại, khu vực, nguồn, nhu cầu, ngân sách đã có sẵn.</p>
        ${S.truong.map((t, i) => html`<div class="da-dong ${t.an ? 'an' : ''}"><div><b>${t.ten}</b><small>${[TEN_KIEU[t.kieu], t.lua_chon?.length && `${t.lua_chon.length} lựa chọn`, t.loc && 'lọc được', t.nhap && 'có khi nhập Excel', t.an && 'đang ẩn'].filter(Boolean).join(' · ')}</small></div>
          <button type="button" class="nut be" data-o="${i}">Sửa</button><button type="button" class="nut-icon" data-o-them="${i}" aria-label="Thao tác khác với ô ${t.ten}">${icon('ba_cham')}</button></div>`)}
        <button type="button" class="nut" data-o="-1" ${S.truong.length >= 40 ? 'disabled' : ''}>${icon('them')}Thêm ô</button>
        ${goiY.length && S.truong.length < 40 ? html`<div class="da-goi-y"><span class="mo">Hay dùng</span>${goiY.map(g => html`<button type="button" class="nut be" data-goi-y="${g[0]}">${icon('them')}${g[0]}</button>`)}</div>` : ''}`;
    },
    moc: () => html`<div class="da-moc2">${[['moc_follow', 'Khách chưa mua', 'ngày sau lần tư vấn đầu'], ['moc_cskh', 'Khách đã mua', 'ngày sau khi nhận hàng']].map(([k, t, mo]) => html`<section><h3>${t}</h3><p class="mo nho-chu">Số ${mo}</p>
        ${S[k].map((m, i) => html`<div class="da-moc"><label>Ngày<input type="number" class="so" data-g="${k}.${i}.n" data-so min="${k === 'moc_cskh' ? 0 : 1}" max="999" inputmode="numeric" value="${m.n ?? ''}"></label><input data-g="${k}.${i}.ten" value="${m.ten}" maxlength="60" placeholder="Việc cần làm" aria-label="Việc cần làm"><button type="button" class="nut-icon" data-xoa="${k}.${i}" aria-label="Xóa mốc">${icon('dong')}</button></div>`)}
        <button type="button" class="nut phu" data-them-moc="${k}" ${S[k].length >= 20 ? 'disabled' : ''}>${icon('them')}Thêm mốc</button></section>`)}</div>
      ${S.che === 'tao' ? html`<details class="da-mo-them"><summary>Nguồn khách và lý do chưa mua</summary>${PHAN.ds()}</details>` : html`<p class="mo nho-chu">Đổi mốc chỉ áp dụng cho lịch nhắc tạo sau này.</p>`}`,
    ds: () => html`<div class="luoi">${[['nguon', 'Nguồn khách'], ['ly_do', 'Lý do chưa mua']].map(([k, t]) => o(t, html`<textarea data-g="${k}" data-dong-chu rows="${Math.min(12, Math.max(6, S[k].length + 1))}">${S[k].join('\n')}</textarea>`, { goi: 'Mỗi dòng một mục' }))}</div>`,
    ql: () => {
      const toi = App.me.id, khac = S.quan_ly !== toi;
      return html`<div class="luoi mot">${o('Người quản lý', html`<select data-g="quan_ly" data-so data-ve>${dsNguoi.map(n => html`<option value="${n.id}" ${n.id === S.quan_ly ? 'selected' : ''}>${n.ten}${n.id === toi ? ' (tôi)' : ''} · ${n.ten_dang_nhap}</option>`)}</select>`, { goi: `Người này có toàn quyền trong dự án. ${laDv() ? '' : 'Nhân viên khác thêm sau ở màn Nhân sự.'}` })}
        ${khac ? html`<label class="cong-tac"><input type="checkbox" data-g="kem_toi" data-co ${S.kem_toi ? 'checked' : ''}><span>Cho cả tôi vào quản lý dự án này</span></label>` : ''}</div>`;
    },
    lai: () => {
      const dong = (b, ten, nd) => html`<div class="da-dong"><div><small>${ten}</small><b>${nd}</b></div><a class="nut be" href="#du-an?xem=tao&b=${b}">Sửa</a></div>`, k = dsDA.find(d => d.ma === S.khung), chuaGia = S.san_pham.filter(s => !s.gia).length;
      return html`${dong(2, 'Tên và đường dẫn', html`${S.ten || 'Chưa đặt tên'} <span class="mo da-thuong">${location.host}/${S.ma}/</span>`)}${dong(3, 'Khung', k ? 'Giống ' + k.ten : 'Khung chung')}
        ${dong(4, 'Sản phẩm', S.san_pham.length ? `${S.san_pham.length} sản phẩm${S.combo.length ? `, ${S.combo.length} combo` : ''}${chuaGia ? `, ${chuaGia} chưa có giá` : ''}` : 'Thêm sau')}${dong(5, 'Thông tin khách ghi thêm', S.truong.length ? S.truong.map(t => t.ten).join(', ') : 'Không thêm')}
        ${dong(6, 'Mốc chăm', `Chưa mua: ngày ${S.moc_follow.map(m => m.n).join(', ')}. Đã mua: ngày ${S.moc_cskh.map(m => m.n).join(', ')}`)}${dong(7, 'Quản lý', dsNguoi.find(n => n.id === S.quan_ly)?.ten || 'Chưa chọn')}${oMau()}`;
    },
  };
  /* Công tắc nhập dữ liệu mẫu, ở bước Xem lại của cả hai loại dự án */
  const oMau = () => html`<div class="da-mau"><label class="cong-tac"><input type="checkbox" data-g="mau" data-co ${S.mau ? 'checked' : ''}><span><b>Nhập dữ liệu mẫu để dùng thử</b></span></label>
    <p class="mo nho-chu">${laDv() ? `Thêm 18 hạng mục ở mọi bước duyệt, kho tri thức và 4 người mẫu.` : `Thêm khoảng 600 khách giả trong 6 tháng, kèm đơn hàng, lịch chăm, sự cố, phiếu chấm, quảng cáo và 3 nhân viên mẫu.${S.san_pham.length ? '' : ' Chưa có sản phẩm thì thêm 5 món mẫu.'} Số mẫu cộng vào Tổng quan công ty cho tới khi xóa.`} Xóa sạch bằng một nút trong Cài đặt của dự án.</p></div>`;
  const bienThe = () => html`<div class="cac-chon">${BIEN.map(([k, t]) => html`<label class="the-chon"><input type="checkbox" data-bien="${k}" ${S.bien_the.includes(k) ? 'checked' : ''} ${S.bienCu?.includes(k) ? 'disabled' : ''}>Nhiều ${t.toLowerCase()}</label>`)}</div>`;

  /* ---------- Kiểm từng phần trước khi đi tiếp. Trả câu lỗi hoặc '' ---------- */
  const lap = ds => ds.find((x, i) => ds.indexOf(x) !== i);
  const KIEM = {
    ten: () => {
      if (S.ten.trim().length < 2) return 'Nhập tên dự án';
      if (S.che !== 'tao') return '';
      if (!/^[a-z][a-z0-9-]{0,29}[a-z0-9]$/.test(S.ma)) return 'Đường dẫn chỉ gồm chữ thường không dấu, số, gạch nối và bắt đầu bằng chữ';
      return dsDA.some(d => d.ma === S.ma) ? `Đường dẫn "${S.ma}" đã có dự án dùng, đổi tên khác` : '';
    },
    hang: () => { S.san_pham = S.san_pham.filter(s => s.ten.trim() || s.gia); boComboHong(); return S.san_pham.some(s => !s.ten.trim()) ? 'Có sản phẩm chưa có tên' : ''; },
    moc: () => {
      for (const [k, t] of [['moc_follow', 'Khách chưa mua'], ['moc_cskh', 'Khách đã mua']]) {
        S[k] = S[k].filter(m => m.n != null || m.ten.trim());
        if (!S[k].length) return `${t}: cần ít nhất một mốc`;
        if (S[k].some(m => m.n == null || !m.ten.trim())) return `${t}: điền đủ số ngày và việc cần làm`;
        if (S[k].some(m => m.n < (k === 'moc_cskh' ? 0 : 1) || m.n > 999)) return `${t}: số ngày từ ${k === 'moc_cskh' ? 0 : 1} đến 999`;
        if (lap(S[k].map(m => m.n)) != null) return `${t}: ngày ${lap(S[k].map(m => m.n))} bị lặp`;
        S[k].sort((a, b) => a.n - b.n);
      }
      const v = lap([...S.moc_follow, ...S.moc_cskh].map(m => m.ten.trim()));
      return v ? `Việc "${v}" bị lặp, đặt tên khác nhau` : KIEM.ds();
    },
    ds: () => !S.nguon.length ? 'Nhập ít nhất một nguồn khách' : !S.ly_do.length ? 'Nhập ít nhất một lý do chưa mua' : '',
    ql: () => dsNguoi.some(n => n.id === S.quan_ly) ? '' : 'Chọn người quản lý',
  };
  const boComboHong = () => { const co = new Set(S.san_pham.map(s => s.k)); for (const c of S.combo) c.dong = c.dong.filter(d => co.has(d.k)); S.combo = S.combo.filter(c => c.dong.length); };
  const kMoi = () => Math.max(0, ...S.san_pham.map(s => s.k)) + 1;

  /* ---------- Sự kiện chung của các phần nhập ---------- */
  function ganPhan(host, phan) {
    const lai = () => { ve(host, vePhan(phan)); S.doi = true; luuNhap(); };
    const dat = (duong, v) => { const p = duong.split('.'), cuoi = p.pop(); p.reduce((a, k) => a[k], S)[cuoi] = v; S.doi = true; luuNhap(); };
    host.oninput = e => {
      const i = e.target.closest('[data-g]'); if (!i || i.type === 'checkbox') return;
      const d = i.dataset, v = i.value;
      dat(d.g, 'tien' in d ? Number(v.replace(/\D/g, '').slice(0, 10)) : 'so' in d ? (v === '' ? null : Math.trunc(Number(v))) : 'muc' in d ? cacMuc(v) : 'dongChu' in d ? dongChu(v) : v);
      if (d.g === 'ten' && S.che === 'tao' && !S.maTay) { S.ma = taoMa(v); const m = $('[data-g=ma]', host); if (m) m.value = S.ma; }
      if (d.g === 'ma') { S.maTay = !!v; const s = i.selectionStart; i.value = S.ma = v.toLowerCase().replace(/[^a-z0-9-]/g, ''); i.setSelectionRange(s, s); }
      if (['ten', 'ma'].includes(d.g) && S.che === 'tao') { const b = $('[data-ma-bao]', host), trung = dsDA.some(x => x.ma === S.ma); b.textContent = trung ? 'Đường dẫn này đã có dự án dùng' : 'Tự sinh từ tên. Tạo xong không đổi được.'; b.classList.toggle('bat', trung); }
    };
    host.onchange = async e => {
      const i = e.target, d = i.dataset;
      if ('tien' in d) i.value = i.value.replace(/\D/g, '') ? fmt.so(i.value.replace(/\D/g, '').slice(0, 10)) : '';
      if ('co' in d) dat(d.g, i.checked);
      if (i.name === 'da-loai') await layLoai(i.value, lai);
      if ('ve' in d) lai();
      if (d.bien) { S.bien_the = BIEN.map(b => b[0]).filter(k => k === d.bien ? i.checked : S.bien_the.includes(k)); lai(); }
      if (i.name === 'da-khung') await layKhung(i.value, lai);
      if ('logo' in d && i.files[0]) await App.lam(null, async () => {
        const f = i.files[0];
        if (f.size > 2 * 1024 * 1024) throw new Error('Logo nặng quá 2 MB. Chọn ảnh nhẹ hơn');
        const { the } = await api.upload(D + 'logo', f);
        const url = await new Promise((ok, hong) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = hong; r.readAsDataURL(f); });
        S.logo = { the, url }; lai();
      });
    };
    host.onclick = e => {
      const n = e.target.closest('button'); if (!n) return;
      const d = n.dataset;
      if (d.xoa) {
        const [k, i] = d.xoa.split('.'); S[k].splice(+i, 1);
        if (k === 'giai_doan') Dv.boGd(S, +i);
        if (k === 'san_pham') boComboHong();
        lai();
      } else if ('themSp' in d) { S.san_pham.push({ k: kMoi(), ten: '', gia: 0, mau_sac: [], size: [] }); S.hien = Math.max(S.hien || MOI_LAN, S.san_pham.length); lai(); $$('.da-sp-dong', host).at(-1).querySelector('input').focus(); }
      else if ('hien' in d) { S.hien = (S.hien || MOI_LAN) + MOI_LAN; lai(); }
      else if ('xoaHet' in d) App.hoi('Xóa hết sản phẩm và combo trong danh sách?', { nut: 'Xóa hết', nguy: true }).then(r => { if (r) { S.san_pham = []; S.combo = []; lai(); } });
      else if (Object.keys(d).some(k => k.startsWith('dv'))) Dv.nut(S, d, host, lai, dsNguoi || []);
      else if ('dan' in d) hopDan(lai);
      else if (d.combo) hopCombo(+d.combo, lai);
      else if (d.o) hopO(+d.o, lai);
      else if (d.goiY) { const g = GOI_Y.find(x => x[0] === d.goiY); S.truong.push({ khoa: '', ten: g[0], kieu: g[1], lua_chon: (g[2] || []).map(ten => ({ ten })), loc: g[1] === 'chon', nhap: true, an: false, giu: '' }); lai(); }
      else if (d.themMoc) { S[d.themMoc].push({ n: null, ten: '' }); lai(); $$(`[data-g^="${d.themMoc}."][data-so]`, host).at(-1).focus(); }
      else if (d.oThem) menuO(n, +d.oThem, lai);
    };
    ve(host, vePhan(phan));
  }
  function menuO(nut, i, lai) {
    const t = S.truong[i], doi = j => () => { [S.truong[i], S.truong[j]] = [S.truong[j], S.truong[i]]; lai(); };
    App.menu(nut, [i > 0 && { ten: 'Đưa lên', lam: doi(i - 1) }, i < S.truong.length - 1 && { ten: 'Đưa xuống', lam: doi(i + 1) },
      { ten: t.an ? 'Hiện lại' : 'Ẩn ô này', lam: () => { t.an = !t.an; lai(); } },
      !t.giu && { ten: 'Xóa ô', icon: 'xoa', do: true, lam: () => { S.truong.splice(i, 1); lai(); } }]);
  }

  /* ---------- Hộp nhập ---------- */
  function hopO(i, lai) {
    const t = i < 0 ? { ten: '', kieu: 'chu', lua_chon: [], loc: false, nhap: true, giu: '' } : S.truong[i], giu = !!t.giu, doiTen = giu && t.kieu === 'nhieu';
    App.modal({
      tieuDe: i < 0 ? 'Thêm ô thông tin' : 'Sửa ô thông tin', huongDan: 'du-an', nut: 'Xong',
      than: html`<div class="luoi mot">${o('Tên ô', html`<input name="ten" value="${t.ten}" maxlength="60" autocomplete="off" placeholder="Ví dụ: Size hay mặc">`, { bat: true })}
        <div class="o"><span>Kiểu</span><div class="da-kieu">${KIEU.map(([k, ten, vd]) => html`<label class="the-chon" title="${vd}"><input type="radio" name="kieu" value="${k}" ${k === t.kieu ? 'checked' : ''} ${giu ? 'disabled' : ''}>${ten}</label>`)}</div>${giu ? html`<small>${t.giu === 'du_lieu' ? 'Đã có khách điền ô này nên không đổi kiểu, không bỏ lựa chọn cũ.' : 'Phần riêng của dự án đang dùng ô này nên không đổi kiểu, không bỏ lựa chọn cũ.'}</small>` : ''}</div>
        <div data-lc hidden>${giu && t.lua_chon.length ? html`<div class="o"><span>Lựa chọn đang có</span>${doiTen ? html`<div class="da-lc">${t.lua_chon.map((c, j) => html`<input data-lc-ten="${j}" value="${c.ten}" maxlength="100" aria-label="Lựa chọn ${j + 1}">`)}</div>` : html`<p>${t.lua_chon.map(c => c.ten).join(', ')}</p>`}</div>` : ''}
          ${o(giu ? 'Thêm lựa chọn' : 'Các lựa chọn', html`<textarea name="lua_chon" rows="5" placeholder="Mỗi dòng một lựa chọn">${giu ? '' : t.lua_chon.map(c => c.ten).join('\n')}</textarea>`)}</div>
        <label class="cong-tac" data-loc><input type="checkbox" name="loc" ${t.loc ? 'checked' : ''}><span>Lọc danh sách khách theo ô này</span></label>
        <label class="cong-tac"><input type="checkbox" name="nhap" ${t.nhap ? 'checked' : ''}><span>Có trong tệp nhập khách từ Excel</span></label></div>`,
      mo: d => { const k = () => { const v = $('[name=kieu]:checked', d).value; $('[data-lc]', d).hidden = !['chon', 'nhieu'].includes(v); $('[data-loc]', d).hidden = v === 'dai'; }; on(d, 'change', '[name=kieu]', k); k(); },
      luu: async (f, d) => {
        const kieu = giu ? t.kieu : f.kieu;
        if (!f.ten) throw new Error('Nhập tên ô');
        if (S.truong.some((x, j) => j !== i && x.ten.toLowerCase() === f.ten.toLowerCase())) throw new Error('Đã có ô tên này');
        let lc = [];
        if (['chon', 'nhieu'].includes(kieu)) {
          const cu = giu ? t.lua_chon.map((c, j) => ({ ...c, ten: $(`[data-lc-ten="${j}"]`, d)?.value.trim() || c.ten })) : [];
          lc = [...cu, ...dongChu(f.lua_chon).filter(ten => !cu.some(c => c.ten.toLowerCase() === ten.toLowerCase())).map(ten => t.lua_chon.find(c => c.ten === ten) || { ten })];
          if (!lc.length) throw new Error('Nhập ít nhất một lựa chọn');
          if (lc.length > 60) throw new Error('Tối đa 60 lựa chọn');
          if (lap(lc.map(c => c.ten.toLowerCase()))) throw new Error('Có hai lựa chọn trùng tên');
        }
        const moi = { ...t, ten: f.ten, kieu, lua_chon: lc, loc: f.loc && kieu !== 'dai', nhap: f.nhap };
        if (i < 0) S.truong.push(moi); else S.truong[i] = moi;
        lai();
      },
    });
  }
  function hopCombo(i, lai) {
    const c = S.combo[i] || { ten: '', dong: [] }, sp = S.san_pham.filter(s => s.ten.trim());
    if (!sp.length) return App.toast('Nhập tên sản phẩm trước', 'loi');
    App.modal({
      tieuDe: i < 0 ? 'Thêm combo' : 'Sửa combo', huongDan: 'du-an', nut: 'Xong',
      than: html`${o('Tên combo', html`<input name="ten" value="${c.ten}" maxlength="100" autocomplete="off">`, { bat: true })}<div class="da-chon-sp">${sp.map(s => html`<label><span>${s.ten}</span><input type="number" min="0" max="1000" inputmode="numeric" class="so" data-k="${s.k}" name="sl${s.k}" value="${c.dong.find(d => d.k === s.k)?.so || ''}" placeholder="0" aria-label="Số lượng ${s.ten}"></label>`)}</div>`,
      luu: async (f, d) => {
        const dong = $$('[data-k]', d).map(x => ({ k: +x.dataset.k, so: Math.trunc(+x.value || 0) })).filter(x => x.so);
        if (!f.ten) throw new Error('Nhập tên combo');
        if (!dong.length) throw new Error('Nhập số lượng cho ít nhất một sản phẩm');
        if (dong.some(x => x.so < 1 || x.so > 1000)) throw new Error('Số lượng từ 1 đến 1.000');
        if (i < 0) S.combo.push({ ten: f.ten, dong }); else S.combo[i] = { ten: f.ten, dong };
        lai();
      },
    });
  }
  /* Bảng chép từ Excel: cột cách nhau bằng Tab. Có dòng tiêu đề thì đọc theo tên cột, không thì Tên, Giá, Màu, Size */
  function docBang(s) {
    /* Ô có xuống dòng được Excel bọc trong ngoặc kép */
    const bang = []; let o_ = '', dong = [], trongNgoac = false;
    const t = s.replace(/\r\n?/g, '\n') + '\n';
    for (let i = 0; i < t.length; i++) {
      const c = t[i];
      if (trongNgoac) { if (c === '"' && t[i + 1] === '"') { o_ += '"'; i++; } else if (c === '"') trongNgoac = false; else o_ += c; }
      else if (c === '"' && !o_ && t.indexOf('"', i + 1) > 0) trongNgoac = true;
      else if (c === '\t') { dong.push(o_.trim()); o_ = ''; }
      else if (c === '\n') { dong.push(o_.trim()); o_ = ''; if (dong.some(Boolean)) bang.push(dong); dong = []; }
      else o_ += c;
    }
    if (!bang.length) return [];
    let cot = { ten: 0, gia: 1, mau_sac: 2, size: 3 };
    const dau = bang[0].map(khongDau), tim = re => dau.findIndex(x => re.test(x));
    if (bang[0].length > 1 && docGia(bang[0][1]) == null && tim(/gia|ten|san pham/) >= 0) {
      const ten = tim(/^ten|san pham|ten hang/); cot = { ten: ten < 0 ? 0 : ten, gia: tim(/gia/), mau_sac: tim(/mau/), size: tim(/size|kich|co$/) }; bang.shift();
    }
    return bang.map(d => ({ ten: (d[cot.ten] || '').replace(/\s+/g, ' ').slice(0, 100), gia: d[cot.gia] ? docGia(d[cot.gia]) : 0, mau_sac: cacMuc(d[cot.mau_sac] || ''), size: cacMuc(d[cot.size] || '') })).filter(d => d.ten);
  }
  function hopDan(lai) {
    let ds = [];
    App.modal({
      tieuDe: 'Dán danh sách từ Excel', huongDan: 'du-an', rong: 'rong', nut: 'Thêm vào danh sách',
      than: html`<p class="mo da-loi-dan">Chọn các cột Tên, Giá${S.bien_the.length ? ', Màu, Size' : ''} trong Excel, bấm Ctrl+C rồi dán vào đây.</p><textarea name="bang" rows="7" class="so" aria-label="Danh sách" placeholder="Trà sen hộp 100g	180.000&#10;Trà nhài hộp 100g	150.000"></textarea><div data-xem></div>`,
      mo: d => on(d, 'input', 'textarea', tre(() => {
        ds = docBang($('textarea', d).value);
        const sai = ds.filter(x => x.gia == null).length;
        ve($('[data-xem]', d), ds.length ? html`<p class="da-kq"><b>Đọc được ${ds.length} sản phẩm</b>${sai ? html`, <span class="qua-han">${sai} dòng không rõ giá</span>` : ''}</p><table><tbody>${ds.slice(0, 5).map(x => html`<tr><td>${x.ten}<small>${[...x.mau_sac, ...x.size].join(', ')}</small></td><td class="so phai-chu">${x.gia ? fmt.tien(x.gia) : 'Chưa có giá'}</td></tr>`)}</tbody></table>${ds.length > 5 ? html`<p class="mo">và ${ds.length - 5} dòng nữa</p>` : ''}` : '');
      }, 150)),
      luu: async (f, d) => {
        ds = docBang($('textarea', d).value);
        if (!ds.length) throw new Error('Chưa có dòng nào để thêm');
        if (S.san_pham.length + ds.length > 500) throw new Error('Tối đa 500 sản phẩm. Phần còn lại thêm sau trong Cài đặt của dự án');
        let k = kMoi();
        S.san_pham = S.san_pham.filter(s => s.ten.trim()).concat(ds.map(x => ({ ...x, k: k++, gia: Math.min(x.gia || 0, 1e9) })));
        S.bien_the = BIEN.map(b => b[0]).filter(b => S.bien_the.includes(b) || ds.some(x => x[b].length));
        lai();
      },
    });
  }

  /* ---------- Tạo dự án ---------- */
  async function layKhung(ma, lai) {
    if (S.daSua && !await App.hoi('Đổi khung?', { nut: 'Đổi khung', giaiThich: 'Sản phẩm, ô thông tin và mốc chăm đang nhập sẽ được thay bằng của khung mới.' })) return lai();
    await App.lam(null, async () => { const { khung } = await api.get(D + 'khung', { ma }); const { ten, mo_ta, ...k } = khung; Object.assign(S, k, { khung: ma, daSua: false }); });
    lai();
  }
  /* Đổi loại: giữ tên, mô tả, người quản lý đã nhập; phần còn lại lấy theo khung của loại mới */
  async function layLoai(loai, lai) {
    if (loai === S.loai) return;
    const coNhap = laDv() ? S.hang_muc.length || S.khach : S.daSua;
    if (coNhap && !await App.hoi('Đổi loại dự án?', { nut: 'Đổi loại', giaiThich: 'Tên và người quản lý giữ nguyên, các phần khác nhập lại theo loại mới.' })) return lai();
    await App.lam(null, async () => { const { khung } = await api.get(D + 'khung', loai === 'dich_vu' ? { loai } : {}); const { ten, mo_ta, ...k } = khung; S = { ...k, loai, che: 'tao', ten: S.ten, mo_ta: S.mo_ta, ma: S.ma, maTay: S.maTay, logo: S.logo, khung: '', quan_ly: S.quan_ly, kem_toi: S.kem_toi, buoc: 1 }; });
    luuNhap(); App.lamMoi();
  }
  async function veTao(el, q) {
    const cho = [api.get(D + 'ds'), api.get(D + 'nguoi')];
    if (S?.che !== 'tao') { try { S = JSON.parse(sessionStorage.getItem(NHAP)); } catch { S = null; } }
    const moi = S?.che !== 'tao';
    const [a, n, k] = await Promise.all([...cho, moi ? api.get(D + 'khung') : null]);
    dsDA = a.ds; dsNguoi = n.ds;
    if (moi) { const { ten, mo_ta, ...kh } = k.khung; S = { ...kh, loai: 'ban_le', che: 'tao', ten: '', mo_ta: '', ma: '', khung: '', quan_ly: App.me.id, kem_toi: true, buoc: 1 }; }
    S.loai ||= 'ban_le';
    const BUOC = cacBuoc();
    /* Không cho nhảy cóc qua bước chưa điền đúng */
    let b = Math.min(BUOC.length, Math.max(1, +q.b || 1)), loi = '';
    for (let i = 1; i < b && i < BUOC.length; i++) { loi = kiem(BUOC[i - 1][0]); if (loi) { b = i; break; } }
    S.buoc = Math.max(S.buoc || 1, b);
    const [id, , cau] = BUOC[b - 1], cuoi = b === BUOC.length, boQua = ['khung', 'hang', 'o', 'moc', 'gd', 'hm'].includes(id);
    ve(el, html`<div class="dau da-dau"><div><h1>Tạo dự án</h1></div><button type="button" class="nut phu" data-bo>Bỏ, không tạo</button></div>
      <div class="da-tao"><ol class="da-buoc">${BUOC.map(([, ten], i) => html`<li class="${i + 1 < b ? 'xong' : i + 1 === b ? 'nay' : ''}">${i + 1 <= S.buoc && i + 1 !== b ? html`<a href="#du-an?xem=tao&b=${i + 1}">${ten}</a>` : html`<span ${i + 1 === b ? html`aria-current="step"` : ''}>${ten}</span>`}</li>`)}</ol>
        <section class="khoi da-phan ${id === 'hm' ? 'rong' : ''}"><p class="mo nho-chu da-dem">Bước ${b} trong ${BUOC.length}</p><h2>${cau}</h2><div data-phan></div><p class="nhac do" data-bao role="alert" hidden></p>
          <footer class="da-chan">${b > 1 ? html`<a class="nut" href="#du-an?xem=tao&b=${b - 1}">Quay lại</a>` : ''}<span></span>${boQua ? html`<small class="mo">Có thể để sau</small>` : ''}<button type="button" class="nut chinh" data-tiep>${cuoi ? 'Tạo dự án' : 'Tiếp'}</button></footer></section></div>`);
    const host = $('[data-phan]', el), bao = s => { const p = $('[data-bao]', el); p.hidden = !s; ve(p, html`${icon('canh')}<span>${s}</span>`); if (s) p.scrollIntoView({ block: 'nearest' }); };
    ganPhan(host, id);
    if (loi) bao(loi);
    if (['hang', 'o', 'moc'].includes(id)) for (const ev of ['input', 'click']) host.addEventListener(ev, () => { if (S.doi) S.daSua = true; });
    S.doi = false;
    const tiep = async nut => {
      const l = kiem(id);
      bao(l); luuNhap();
      if (l) { ve(host, vePhan(id)); return; }
      if (!cuoi) return App.diToi('du-an', { xem: 'tao', b: b + 1 });
      nut.textContent = S.mau ? 'Đang tạo, nhập dữ liệu mẫu, chờ khoảng 20 giây' : 'Đang tạo, chờ khoảng 10 giây';
      const xong = await App.lam(nut, async () => {
        try {
          const kq = await gui('tao', { ...sach(), ma: S.ma, quan_ly: S.quan_ly, kem_toi: S.kem_toi, mau: !!S.mau, ...(laDv() ? {} : { khung: S.khung, san_pham: S.san_pham, combo: S.combo }) });
          const cong = S.quan_ly === App.me.id || S.kem_toi, tiepDv = laDv() && Dv.LAM_TIEP(S), coSP = S.san_pham?.length, dv = laDv();
          S = null; sessionStorage.removeItem(NHAP);
          ve(el, html`<section class="khoi da-xong"><span class="da-xong-dau">${icon('xong')}</span><h1>Đã tạo ${kq.ten}</h1>${kq.mau ? html`<p class="nhac">${icon('hop')}<span>Đã nhập ${fmt.so(kq.mau)} ${dv ? 'hạng mục' : 'khách'} mẫu. Khi dùng thật thì vào Cài đặt của dự án, mục Dữ liệu và sao lưu, bấm Xóa dữ liệu mẫu.</span></p>` : ''}
            ${kq.mau_loi ? html`<p class="nhac do" role="alert">${icon('canh')}<span>Dự án đã tạo xong nhưng chưa nhập được dữ liệu mẫu: ${kq.mau_loi}</span></p>` : ''}
            <p class="mo">${cong ? 'Vào dự án để làm tiếp:' : 'Người quản lý vào dự án để làm tiếp:'}</p>
            <ol>${tiepDv ? tiepDv : html`${coSP ? html`<li>Duyệt giá sản phẩm trong Cài đặt</li>` : html`<li>Thêm sản phẩm và giá trong Cài đặt</li>`}<li>Đọc lại bộ câu tư vấn</li><li>Nhập khách từ Excel</li>`}</ol>
            <div class="nhom-nut">${cong ? html`<a class="nut chinh" href="/${kq.ma}/">Vào ${kq.ten}</a>` : ''}<button type="button" class="nut" data-ve-ds>Về danh sách dự án</button></div></section>`);
          $('[data-ve-ds]', el).onclick = () => { history.replaceState(null, '', '#du-an'); App.mo(); }; /* vẽ lại cả khung để menu có dự án mới */
          scrollTo(0, 0);
        } catch (e) { bao(e.message); throw e; }
      });
      if (!xong) nut.textContent = 'Tạo dự án';
    };
    $('[data-tiep]', el).onclick = e => tiep(e.currentTarget);
    $('[data-bo]', el).onclick = async () => {
      if (S.ten && !await App.hoi('Bỏ dự án đang tạo?', { nut: 'Bỏ', nguy: true, giaiThich: 'Những gì vừa nhập sẽ mất.' })) return;
      S = null; sessionStorage.removeItem(NHAP); App.diToi('du-an');
    };
    if (id === 'ten') { host.onkeydown = e => { if (e.key === 'Enter' && e.target.matches('input:not([type=file])')) $('[data-tiep]', el).click(); }; $('[data-g=ten]', host).focus({ preventScroll: true }); }
  }
  /* Phần gửi đi giống nhau giữa Tạo và Thiết lập */
  const sach = () => laDv() ? Dv.sach(S) : ({ ten: S.ten, mo_ta: S.mo_ta, don_vi: S.don_vi, bien_the: S.bien_the, logo: S.logo?.the || '', moc_follow: S.moc_follow, moc_cskh: S.moc_cskh, nguon: S.nguon, ly_do: S.ly_do,
    truong: S.truong.map(({ khoa, ten, kieu, lua_chon, loc, nhap, an }) => ({ khoa: khoa || '', ten, kieu, lua_chon: lua_chon || [], loc: !!loc, nhap: !!nhap, an: !!an })) });

  /* ---------- Thiết lập dự án có sẵn ---------- */
  async function veSua(el, q) {
    if (S?.che !== 'sua' || S.ma !== q.ma || !S.doi) { const d = await api.get(D + 'xem', { ma: q.ma }); S = { ...d, che: 'sua', bienCu: d.bien_the, tenCu: d.ten, doi: false }; }
    const TAB_ = laDv() ? TAB.slice(0, 1) : TAB, tab = TAB_.some(t => t[0] === q.tab) ? q.tab : 'ten', doi = S.doi;
    ve(el, html`<div class="dau da-dau"><div><a class="da-ve" href="#du-an" data-ve>${icon('trai')}Dự án</a><h1>Thiết lập ${S.tenCu}</h1></div></div>
      ${TAB_.length > 1 ? html`<div class="tab gach">${TAB_.map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${k === tab}">${t}</button>`)}</div>` : ''}
      <section class="khoi da-phan"><div data-phan></div><p class="nhac do" data-bao role="alert" hidden></p><footer class="da-chan"><small class="mo">${S.bat ? 'Khi lưu, dự án mở lại trong vài giây.' : 'Dự án đang tắt.'}</small><span></span><button type="button" class="nut chinh" data-luu>Lưu thiết lập</button></footer></section>`);
    const bao = s => { const p = $('[data-bao]', el); p.hidden = !s; ve(p, html`${icon('canh')}<span>${s}</span>`); if (s) p.scrollIntoView({ block: 'nearest' }); };
    ganPhan($('[data-phan]', el), tab); S.doi = doi;
    if (TAB_.length > 1) on($('.tab', el), 'click', '[data-tab]', b => { const l = kiem(tab); if (l) return bao(l); App.diToi('du-an', { xem: 'sua', ma: S.ma, tab: b.dataset.tab }); });
    $('[data-ve]', el).onclick = async e => {
      if (!S.doi) return;
      e.preventDefault();
      if (await App.hoi('Bỏ các thay đổi?', { nut: 'Bỏ, không lưu', nguy: true, giaiThich: 'Thiết lập vừa sửa chưa được lưu.' })) { S = null; App.diToi('du-an'); }
    };
    $('[data-luu]', el).onclick = async e => {
      const nut = e.currentTarget;
      for (const [k] of TAB_) { const l = kiem(k); if (l) return bao(l); }
      bao(''); nut.textContent = 'Đang lưu, chờ vài giây';
      if (await App.lam(nut, async () => { try { await gui('sua', { ...sach(), ma: S.ma, phien: S.phien }); } catch (l) { bao(l.message); throw l; } }, 'Đã lưu thiết lập')) { S = null; App.mo(); }
      else nut.textContent = 'Lưu thiết lập';
    };
  }

  addEventListener('beforeunload', e => { if (S?.che === 'sua' && S.doi) e.preventDefault(); });
  App.page('du-an', {
    ten: 'Dự án', icon: 'hop',
    async render(el, q) {
      el.onclick = null;
      if (q.xem === 'tao' && !App.me.khach) return veTao(el, q);
      if (q.xem === 'sua') return veSua(el, q);
      if (S?.che === 'sua') S = null;
      return veDS(el);
    },
  });
})();
