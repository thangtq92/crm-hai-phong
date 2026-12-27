'use strict';
/* Màn Dự án, phần của loại Dịch vụ (làm cho khách hàng là công ty khác): các bước tạo, thiết lập, thẻ trong danh sách. du-an.js gọi vào qua App.DaDv.
   Dùng chung cách ghi ô data-g và nút data-xoa của du-an.js. */
App.DaDv = (() => {
  const BUOC = [['ten', 'Tên, khách hàng', 'Làm cho ai, dự án tên gì?'], ['gd', 'Giai đoạn', 'Dự án chia mấy giai đoạn?'], ['hm', 'Hạng mục', 'Phải giao cho khách những gì?'], ['ng', 'Người tham gia', 'Ai làm, ai duyệt?'], ['lai', 'Xem lại', 'Xem lại rồi tạo']];
  const VAI = [['pho_ql', 'Người duyệt', 'lập kế hoạch, giao việc, duyệt'], ['nv', 'Nhân viên làm', 'chỉ thấy phần được giao'], ['ke_toan', 'Kế toán', 'xem tiến độ, không sửa']];
  const oChonNgay = (g, v, nhan) => html`<span class="o-ngay"><input type="date" data-g="${g}" value="${v || ''}" aria-label="${nhan}"><i>${thuNgay(v)}</i></span>`;
  const nutXoa = (g, nhan) => html`<button type="button" class="nut-icon" data-xoa="${g}" aria-label="${nhan}">${icon('dong')}</button>`;
  const luaChon = (ds, gt) => ds.map(([v, t]) => html`<option value="${v}" ${String(v) === String(gt ?? '') ? 'selected' : ''}>${t}</option>`);
  const xong = d => d.dich_vu?.tong ? `${d.dich_vu.xong}/${d.dich_vu.tong}` : '–';

  /* Ô riêng ở phần Tên, dùng cho cả Tạo và Thiết lập */
  const oTen = S => html`${o('Khách hàng', html`<input data-g="khach" value="${S.khach}" maxlength="60" autocomplete="off" placeholder="Ví dụ: Công ty Hoa Sen">`, { bat: true, goi: 'Tên này hiện ở bước khách duyệt' })}
    ${o('Đội làm phía khách', html`<input data-g="doi_lam" value="${S.doi_lam}" maxlength="60" autocomplete="off" placeholder="Để trống nếu chỉ Hải Phong làm">`)}
    ${S.che === 'sua' ? o('Loại hạng mục', html`<textarea data-g="nhom" data-dong-chu rows="${Math.min(10, S.nhom.length + 2)}">${S.nhom.join('\n')}</textarea>`, { goi: 'Mỗi dòng một loại. Giai đoạn và hạng mục sửa trong màn Kế hoạch của dự án.' }) : ''}`;

  const PHAN = (S, nguoi) => ({
    gd: () => html`<div class="dd-gd"><div class="dd-dau" aria-hidden="true"><span>Tên giai đoạn</span><span>Từ ngày</span><span>Đến ngày</span><span></span></div>
        ${S.giai_doan.map((g, i) => html`<div class="dd-dong"><input data-g="giai_doan.${i}.ten" value="${g.ten}" maxlength="80" placeholder="Tên giai đoạn" aria-label="Tên giai đoạn ${i + 1}">${oChonNgay(`giai_doan.${i}.tu`, g.tu, 'Từ ngày')}${oChonNgay(`giai_doan.${i}.den`, g.den, 'Đến ngày')}${nutXoa(`giai_doan.${i}`, `Xóa giai đoạn ${i + 1}`)}</div>`)}</div>
      <button type="button" class="nut phu" data-dv-gd ${S.giai_doan.length >= 40 ? 'disabled' : ''}>${icon('them')}Thêm giai đoạn</button>`,
    hm: () => html`<p class="mo da-loi-dan">Mỗi hạng mục đi qua: người làm gửi, Hải Phong duyệt, rồi ${S.khach || 'khách'} duyệt nếu có tích. Người làm giao sau, trong dự án.</p>
      <div class="khoi-dau"><h3>Hạng mục${S.hang_muc.length ? ` (${S.hang_muc.length})` : ''}</h3><button type="button" class="nut be" data-dv-dan>${icon('chep')}Dán từ Excel</button></div>
      ${S.hang_muc.length ? html`<div class="dd-hm"><div class="dd-dau" aria-hidden="true"><span>Tên hạng mục</span><span>Giai đoạn</span><span>Loại</span><span>Hạn</span><span>Khách duyệt</span><span></span></div>
        ${S.hang_muc.map((h, i) => html`<div class="dd-dong"><input data-g="hang_muc.${i}.ten" value="${h.ten}" maxlength="160" placeholder="Tên hạng mục" aria-label="Tên hạng mục ${i + 1}">
          <select data-g="hang_muc.${i}.gd" data-so aria-label="Giai đoạn">${luaChon([['', 'Chưa xếp'], ...S.giai_doan.map((g, j) => [j, g.ten || `Giai đoạn ${j + 1}`])], h.gd)}</select>
          <select data-g="hang_muc.${i}.nhom" aria-label="Loại">${luaChon([['', 'Chưa chọn'], ...[...new Set([...S.nhom, h.nhom].filter(Boolean))].map(n => [n, n])], h.nhom)}</select>
          ${oChonNgay(`hang_muc.${i}.han`, h.han, 'Hạn')}<label class="kiem"><input type="checkbox" data-g="hang_muc.${i}.khach_duyet" data-co ${h.khach_duyet !== false ? 'checked' : ''}><span>Khách duyệt</span></label>${nutXoa(`hang_muc.${i}`, `Xóa hạng mục ${i + 1}`)}</div>`)}</div>` : ''}
      <button type="button" class="nut ${S.hang_muc.length ? 'phu' : ''}" data-dv-hm ${S.hang_muc.length >= 300 ? 'disabled' : ''}>${icon('them')}Thêm hạng mục</button>
      <details class="da-mo-them"><summary>Loại hạng mục và câu cấm dùng</summary><div class="luoi">${o('Loại hạng mục', html`<textarea data-g="nhom" data-dong-chu rows="7">${S.nhom.join('\n')}</textarea>`, { goi: 'Mỗi dòng một loại' })}${o('Câu cấm trong nội dung của khách', html`<textarea data-g="cau_cam" data-dong-chu rows="7">${S.cau_cam.join('\n')}</textarea>`, { goi: 'Mỗi dòng một câu. Kho tri thức soi giúp trước khi gửi duyệt' })}</div></details>`,
    ng: () => {
      const con = nguoi.filter(n => n.id !== S.quan_ly && !(S.kem_toi && n.id === App.me.id)), chua = con.filter(n => !S.nguoi.some(x => x.id === n.id));
      return html`<div class="dd-ng">${S.nguoi.map((n, i) => html`<div class="dd-dong"><select data-g="nguoi.${i}.id" data-so data-ve aria-label="Người tham gia ${i + 1}">${luaChon(con.filter(c => c.id === n.id || chua.includes(c)).map(c => [c.id, c.ten]), n.id)}</select>
          <select data-g="nguoi.${i}.vai" aria-label="Vai trò">${luaChon(VAI, n.vai)}</select>${nutXoa(`nguoi.${i}`, 'Bỏ người này')}</div>`)}</div>
        <button type="button" class="nut ${S.nguoi.length ? 'phu' : ''}" data-dv-ng ${chua.length ? '' : 'disabled'}>${icon('them')}Thêm người tham gia</button>
        <p class="mo nho-chu dd-vai">${VAI.map(([, t, g], i) => html`${i ? '. ' : ''}<b>${t}</b>: ${g}`)}. Người chưa có tài khoản thì thêm sau ở màn Nhân sự.</p>`;
    },
    lai: () => {
      const dong = (b, ten, nd) => html`<div class="da-dong"><div><small>${ten}</small><b>${nd}</b></div><a class="nut be" href="#du-an?xem=tao&b=${b}">Sửa</a></div>`, ten = i => nguoi.find(n => n.id === i)?.ten || '', khach = S.hang_muc.filter(h => h.khach_duyet !== false).length, chuaHan = S.hang_muc.filter(h => !h.han).length;
      return html`${dong(2, 'Tên, khách hàng', html`${S.ten}, làm cho ${S.khach} <span class="mo da-thuong">${location.host}/${S.ma}/</span>`)}${dong(3, 'Giai đoạn', S.giai_doan.length ? S.giai_doan.map(g => g.ten).join(', ') : 'Không chia')}
        ${dong(4, 'Hạng mục', S.hang_muc.length ? `${S.hang_muc.length} hạng mục, ${khach} cần khách duyệt${chuaHan ? `, ${chuaHan} chưa có hạn` : ''}` : 'Thêm sau trong dự án')}
        ${dong(5, 'Quản lý', `${ten(S.quan_ly)}${S.kem_toi && S.quan_ly !== App.me.id ? ', ' + App.me.ten : ''}`)}${dong(5, 'Người tham gia', S.nguoi.length ? S.nguoi.map(n => `${ten(n.id)} (${VAI.find(v => v[0] === n.vai)[1].toLowerCase()})`).join(', ') : 'Thêm sau')}`;
    },
  });
  const KIEM = S => ({
    ten: () => S.khach.trim().length < 2 ? 'Nhập tên khách hàng' : '',
    gd: () => {
      const giu = S.giai_doan.map(g => g.ten.trim() || g.tu || g.den);
      if (giu.some(g => !g)) { const moi = []; giu.reduce((n, g, i) => (moi[i] = g ? n : null, g ? n + 1 : n), 0); S.giai_doan = S.giai_doan.filter((_, i) => giu[i]); S.hang_muc.forEach(h => { h.gd = h.gd == null ? null : moi[h.gd]; }); }
      if (S.giai_doan.some(g => !g.ten.trim())) return 'Có giai đoạn chưa có tên';
      const n = S.giai_doan.find(g => g.tu && g.den && g.tu > g.den);
      return n ? `${n.ten}: ngày kết thúc phải sau ngày bắt đầu` : '';
    },
    hm: () => { S.hang_muc = S.hang_muc.filter(h => h.ten.trim() || h.han); return S.hang_muc.some(h => !h.ten.trim()) ? 'Có hạng mục chưa có tên' : ''; },
    ng: () => { S.nguoi = S.nguoi.filter(n => n.id !== S.quan_ly && !(S.kem_toi && n.id === App.me.id)); return ''; },
  });

  /* Bỏ một giai đoạn thì các hạng mục phía sau lùi số theo */
  const boGd = (S, i) => S.hang_muc.forEach(h => { if (h.gd === i) h.gd = null; else if (h.gd > i) h.gd -= 1; });
  const hmMoi = S => { const c = S.hang_muc.at(-1); return { ten: '', gd: c ? c.gd : S.giai_doan.length ? 0 : null, nhom: c?.nhom || '', han: '', khach_duyet: c ? c.khach_duyet !== false : true }; };
  const nut = (S, d, host, lai, nguoi) => {
    const cuoi = sel => $$(sel, host).at(-1)?.focus();
    if ('dvGd' in d) { S.giai_doan.push({ ten: '', tu: '', den: '' }); lai(); cuoi('.dd-gd .dd-dong > input:first-child'); }
    else if ('dvHm' in d) { S.hang_muc.push(hmMoi(S)); lai(); cuoi('.dd-hm .dd-dong > input:first-child'); }
    else if ('dvNg' in d) { const n = nguoi.find(x => x.id !== S.quan_ly && !(S.kem_toi && x.id === App.me.id) && !S.nguoi.some(y => y.id === x.id)); if (n) { S.nguoi.push({ id: n.id, vai: 'nv' }); lai(); } }
    else if ('dvDan' in d) hopDan(S, lai);
  };

  /* Bốn cột: Tên, Giai đoạn, Loại, Hạn (ngày/tháng/năm). Giai đoạn chưa có thì tự thêm */
  const docNgay = s => { const m = String(s || '').trim().match(/^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$/); if (!m) return ''; const n = `${m[3]}-${m[2].padStart(2, '0')}-${m[1].padStart(2, '0')}`, d = new Date(n + 'T00:00:00'); return d.getDate() === +m[1] && d.getMonth() + 1 === +m[2] ? n : ''; };
  const doc = s => s.split(/\r?\n/).map(d => d.split('\t').map(x => x.trim().replace(/^"|"$/g, ''))).filter(d => d[0] && !(/^(tên|hạng mục)/i.test(d[0]) && /giai đoạn/i.test(d[1] || ''))).map(d => ({ ten: d[0].slice(0, 160), gd: (d[1] || '').slice(0, 80), nhom: (d[2] || '').slice(0, 40), han: docNgay(d[3]), sai: !!d[3] && !docNgay(d[3]) }));
  function hopDan(S, lai) {
    App.modal({
      tieuDe: 'Dán hạng mục từ Excel', huongDan: 'du-an', rong: 'rong', nut: 'Thêm vào danh sách',
      than: html`<p class="mo da-loi-dan">Chọn các cột Tên, Giai đoạn, Loại, Hạn trong Excel hay Google Sheet, bấm Ctrl+C rồi dán vào đây.</p><textarea name="bang" rows="7" aria-label="Danh sách" placeholder="Hồ sơ năng lực&#9;Giai đoạn 1&#9;Tài liệu bán hàng&#9;31/01/2027"></textarea><div data-xem></div>`,
      mo: d => on(d, 'input', 'textarea', tre(() => { const ds = doc($('textarea', d).value), sai = ds.filter(x => x.sai).length; ve($('[data-xem]', d), ds.length ? html`<p class="da-kq"><b>Đọc được ${ds.length} hạng mục</b>${sai ? html`, <span class="qua-han">${sai} dòng không rõ hạn, cần ghi ngày/tháng/năm</span>` : ''}</p>` : ''); }, 150)),
      luu: async (f, d) => {
        const ds = doc($('textarea', d).value);
        if (!ds.length) throw new Error('Chưa có dòng nào để thêm');
        if (S.hang_muc.length + ds.length > 300) throw new Error('Tối đa 300 hạng mục');
        for (const x of ds) {
          let gd = x.gd ? S.giai_doan.findIndex(g => g.ten.trim().toLowerCase() === x.gd.toLowerCase()) : null;
          if (gd === -1) { if (S.giai_doan.length >= 40) throw new Error('Tối đa 40 giai đoạn'); gd = S.giai_doan.push({ ten: x.gd, tu: '', den: '' }) - 1; }
          if (x.nhom && !S.nhom.includes(x.nhom) && S.nhom.length < 30) S.nhom.push(x.nhom);
          S.hang_muc.push({ ten: x.ten, gd, nhom: S.nhom.includes(x.nhom) ? x.nhom : '', han: x.han, khach_duyet: true });
        }
        lai();
      },
    });
  }

  const sach = S => ({ loai: 'dich_vu', ten: S.ten, mo_ta: S.mo_ta, logo: S.logo?.the || '', khach: S.khach, doi_lam: S.doi_lam, nhom: S.nhom, ...(S.che === 'tao' ? { giai_doan: S.giai_doan, hang_muc: S.hang_muc, cau_cam: S.cau_cam, nguoi: S.nguoi } : {}) });
  const NHANH = [['ke-hoach', 'Kế hoạch'], ['cho-duyet', 'Chờ duyệt'], ['tri-thuc', 'Tri thức']];
  const LAM_TIEP = S => html`<li>Mở Kế hoạch, giao người làm và hạn cho từng hạng mục</li><li>Đưa link tài liệu của ${S.khach} vào Kho tri thức</li>${S.nguoi.length ? '' : html`<li>Thêm người tham gia ở màn Nhân sự</li>`}`;
  return { BUOC, PHAN, KIEM, oTen, boGd, nut, sach, xong, NHANH, LAM_TIEP };
})();
