'use strict';
/* Đối tác giới thiệu khách thuê phần mềm, chỉ Chủ hệ thống: đối tác và hợp đồng, khách, hoa hồng từng khoản, chính sách và tỷ lệ. API: api_gioi_thieu.py. Hộp nhập: gioi-thieu-hop.js */
(() => {
  const U = '/tt/api/gioi-thieu', THE = [['', 'Đối tác'], ['khach', 'Khách'], ['khoan', 'Hoa hồng'], ['chinh-sach', 'Chính sách và tỷ lệ']], MAU = { cho: 'chu-y', duyet: '', tra: 'tot' }, MAU_HD = { hieu_luc: 'tot', chua: 'chu-y' };
  const TT = [['cho', 'Chờ duyệt'], ['duyet', 'Đã duyệt'], ['tra', 'Đã trả']], thangTen = t => `Tháng ${t.slice(5)}/${t.slice(0, 4)}`;
  const sach = q => Object.fromEntries(Object.entries(q).filter(([, v]) => v)), H = () => App.GTHop;
  const dau = (the, nut = '') => html`<div class="dau"><div><h1>Đối tác giới thiệu</h1><p>Cộng tác viên giới thiệu khách thuê phần mềm</p></div>${nut}</div><div class="tab gach" role="group" aria-label="Phần xem">${THE.map(([v, t]) => html`<button type="button" data-the="${v}" aria-pressed="${String(the === v)}">${t}</button>`)}</div>`;
  const oNam = (t, phu) => html`<div class="dai-so gth-so">${oSo({ ten: 'Doanh số trước VAT', so: fmt.tien(t.doanh_so), phu })}${oSo({ ten: 'Hoa hồng', so: fmt.tien(t.hoa_hong), phu: `thuế ${fmt.tien(t.thue)}` })}${oSo({ ten: 'Đã trả', so: fmt.tien(t.da_tra), icon: 'xong', mau: 'la' })}${oSo({ ten: 'Còn lại chưa trả', so: fmt.tien(t.con_lai), phu: t.khong_tinh ? `không tính ${fmt.tien(t.khong_tinh)} thu sau ngày chấm dứt` : '', icon: 'dong_ho', mau: 'vang' })}</div>`;
  const oTim = (q, chu) => html`<form class="gth-tim" role="search"><input type="search" name="q" value="${q || ''}" maxlength="60" placeholder="${chu}" aria-label="${chu}"></form>`;
  const bang = (d, dauBang, dong, trong_) => html`<div class="bang the gth-bang">${d.ds.length ? html`${phanTrang({ tong: d.tong, trang: d.trang, moi: d.moi, coTrang: [d.moi] })}<table><thead><tr>${dauBang}</tr></thead><tbody>${d.ds.map(dong)}</tbody></table>` : trong_}</div>`;

  const MAN = {
    async ''(el, q) {
      const S = await api.get(U, { q: q.q, trang: q.trang });
      ve(el, html`${dau('', html`<button type="button" class="nut chinh" data-moi>${icon('them')}Thêm đối tác</button>`)}${S.so.khoan ? oNam(S.so, 'mọi đối tác') : ''}
        <section class="khoi">${S.tong || q.q ? oTim(q.q, 'Tìm tên, số hợp đồng') : ''}${bang(S, html`<th>Đối tác</th><th>Hợp đồng</th><th class="so">Khách</th><th class="so">Doanh số</th><th class="so">Hoa hồng</th><th class="so">Còn lại</th><th></th>`, p => html`<tr data-id="${p.id}"><td class="dau-the"><b>${p.ten}</b><small>${p.vao ? 'Đã có tài khoản' : 'Chưa có tài khoản'}</small></td>
          <td data-nhan="Hợp đồng"><span class="tt ${MAU_HD[p.tt_hd] || ''}">${p.ten_hd}</span>${p.so_hd ? html`<small>${p.so_hd}, ${fmt.ngay(p.ngay_ky)}</small>` : ''}${p.tt_hd === 'cham_dut' ? html`<small>${p.ngay_het ? `Chấm dứt ${fmt.ngay(p.ngay_het)}` : 'Chưa ghi ngày chấm dứt'}</small>` : ''}</td><td data-nhan="Khách" class="so">${fmt.so(p.khach)}</td><td data-nhan="Doanh số" class="so">${fmt.tien(p.doanh_so)}</td><td data-nhan="Hoa hồng" class="so">${fmt.tien(p.hoa_hong)}</td><td data-nhan="Còn lại" class="so"><b>${fmt.tien(p.con_lai)}</b></td>
          <td class="gth-cuoi"><button type="button" class="nut be" data-tk>Tài khoản</button><button type="button" class="nut-icon" data-them aria-label="Thao tác khác với ${p.ten}">${icon('ba_cham')}</button></td></tr>`,
        q.q ? trong('Không có đối tác nào khớp', 'Thử tên khác.') : trong('Chưa có đối tác nào', 'Thêm đối tác, gắn khách họ giới thiệu, rồi ghi khoản đã thu.'))}</section>`);
      const cua = b => S.ds.find(p => p.id === +b.closest('[data-id]').dataset.id);
      on(el, 'click', '[data-moi]', () => H().doiTac(S.hd)); on(el, 'click', '[data-tk]', b => App.lam(b, () => H().taiKhoan(cua(b))));
      on(el, 'click', '[data-them]', b => { const p = cua(b); App.menu(b, [{ ten: 'Sửa', icon: 'sua', lam: () => H().doiTac(S.hd, p) }, { ten: 'Gắn khách', icon: 'them', lam: () => H().khach(p.id).catch(e => App.toast(e.message, 'loi')) }, { ten: 'Xem khách', icon: 'khach', lam: () => App.diToi('gioi-thieu', { the: 'khach', dt: p.id }) }, { ten: 'Xem hoa hồng', icon: 'tien', lam: () => App.diToi('gioi-thieu', { the: 'khoan', dt: p.id }) }]); });
    },
    async khach(el, q) {
      const [S, C] = await Promise.all([api.get(U + '/khach', { q: q.q, dt: q.dt, trang: q.trang }), api.get(U + '/chon')]);
      ve(el, html`${dau('khach', html`<button type="button" class="nut chinh" data-moi>${icon('them')}Gắn khách</button>`)}<section class="khoi">${C.khach.length ? html`<div class="gth-loc">${oTim(q.q, 'Tìm tên khách')}${chon('dt', C.dt.map(p => [p.id, p.ten]), q.dt || '', { rong: 'Mọi đối tác', nhan: 'Đối tác' })}</div>` : ''}
        ${bang(S, html`<th>Khách</th><th>Đối tác</th><th class="so">Gia hạn</th><th class="so">Doanh số</th><th class="so">Hoa hồng</th><th></th>`, k => html`<tr data-id="${k.id}"><td class="dau-the"><b>${k.ten}</b><small>Giới thiệu ${fmt.ngay(k.ngay)}</small></td><td data-nhan="Đối tác">${k.dt}</td><td data-nhan="Gia hạn" class="so">${k.gia_han} lần</td><td data-nhan="Doanh số" class="so">${fmt.tien(k.doanh_so)}${k.cuoi ? html`<small>Gần nhất ${fmt.ngay(k.cuoi)}</small>` : ''}</td><td data-nhan="Hoa hồng" class="so">${fmt.tien(k.hoa_hong)}</td>
          <td class="gth-cuoi"><button type="button" class="nut be" data-thu>Ghi khoản thu</button><button type="button" class="nut-icon" data-them aria-label="Thao tác khác với ${k.ten}">${icon('ba_cham')}</button></td></tr>`, trong('Chưa có khách nào', 'Mỗi khách gắn với đúng một đối tác.'))}</section>`);
      const cua = b => S.ds.find(k => k.id === +b.closest('[data-id]').dataset.id);
      on(el, 'click', '[data-moi]', b => App.lam(b, () => H().khach(q.dt))); on(el, 'click', '[data-thu]', b => { const k = cua(b); App.lam(b, () => H().thu(k.id, k.khoan ? 'gia_han' : 'moi')); });
      on(el, 'click', '[data-them]', b => { const k = cua(b); App.menu(b, [{ ten: 'Sửa', icon: 'sua', lam: () => H().khach(0, k).catch(e => App.toast(e.message, 'loi')) }, { ten: 'Xem từng khoản', icon: 'tien', lam: () => App.diToi('gioi-thieu', { the: 'khoan', khach: k.id }) }]); });
    },
    async khoan(el, q) {
      const [S, C] = await Promise.all([api.get(U + '/khoan', { dt: q.dt, khach: q.khach, tt: q.tt, thang: q.thang, theo: q.theo, trang: q.trang }), api.get(U + '/chon')]), t = q.thang || homNay().slice(0, 7), theo = q.theo || 'thu';
      const cacThang = [...new Set([...C.thang, homNay().slice(0, 7), q.thang])].filter(Boolean).sort().reverse();
      ve(el, html`${dau('khoan', html`<div class="nhom-nut"><button type="button" class="nut" data-excel>${icon('tai')}Tải Excel</button><button type="button" class="nut chinh" data-moi>${icon('them')}Ghi khoản thu</button></div>`)}${oNam(S.so, q.thang ? thangTen(q.thang).toLowerCase() : 'theo ô lọc')}
        <section class="khoi"><div class="gth-loc">${chon('thang', cacThang.map(x => [x, thangTen(x)]), q.thang || '', { rong: 'Mọi tháng', nhan: 'Tháng' })}${chon('theo', [['thu', 'Theo ngày thu'], ['tra', 'Theo ngày trả']], theo, { nhan: 'Tính tháng theo' })}${chon('dt', C.dt.map(p => [p.id, p.ten]), q.dt || '', { rong: 'Mọi đối tác', nhan: 'Đối tác' })}${chon('tt', TT, q.tt || '', { rong: 'Mọi tình trạng', nhan: 'Tình trạng' })}${q.khach ? html`<button type="button" class="nut be" data-bo-khach>Bỏ lọc một khách</button>` : ''}</div>
        <div class="gth-chon" data-chon hidden></div>
        ${bang(S, html`<th class="gth-o"><input type="checkbox" data-het aria-label="Chọn cả trang"></th><th>Khách</th><th>Khoản</th><th class="so">Trước VAT</th><th class="so">Hoa hồng</th><th class="so">Thuế</th><th class="so">Thực nhận</th><th>Tình trạng</th><th></th>`, k => html`<tr data-id="${k.id}" class="${k.loai === 'hoan' ? 'gth-am' : ''}"><td class="gth-o"><input type="checkbox" data-mot aria-label="Chọn khoản số ${k.id}" ${k.khong_tinh && k.tt === 'cho' ? 'disabled' : ''}></td><td class="dau-the"><b>${k.khach}</b><small>${k.dt}</small></td>
          <td data-nhan="Khoản"><span>${k.ten_loai}${k.goc_id ? ` cho khoản số ${k.goc_id}` : ''}</span><small>Số ${k.id}, ${fmt.ngay(k.ngay)}${k.so_ct ? `, ${k.so_ct}` : ''}</small></td><td data-nhan="Trước VAT" class="so">${fmt.tien(k.truoc_vat)}<small>VAT ${fmt.tien(k.vat)}</small></td><td data-nhan="Hoa hồng" class="so">${fmt.tien(k.hoa_hong)}<small>${H().pt(k.ty_le)}</small></td><td data-nhan="Thuế" class="so">${fmt.tien(k.thue)}<small>${H().pt(k.ty_thue)}</small></td><td data-nhan="Thực nhận" class="so"><b>${fmt.tien(k.thuc_nhan)}</b></td>
          <td data-nhan="Tình trạng"><span class="tt ${k.khong_tinh ? '' : MAU[k.tt]}">${k.ten_tt}</span>${k.khong_tinh ? html`<small>Thu sau ngày chấm dứt hợp đồng</small>` : ''}${k.tra_ngay ? html`<small>${fmt.ngay(k.tra_ngay)}</small>` : ''}${k.cho_ai.length ? html`<small>Chờ người khác ghi đã trả</small>` : ''}</td><td class="gth-cuoi">${k.loai !== 'hoan' && k.con > 0 ? html`<button type="button" class="nut be" data-hoan>Hoàn, hủy</button>` : ''}</td></tr>`, trong('Chưa có khoản nào', 'Chỉ ghi khi đã thu tiền thật.'))}</section>`);
      const cua = b => S.ds.find(k => k.id === +b.closest('[data-id]').dataset.id), di = them => App.diToi('gioi-thieu', sach({ the: 'khoan', dt: q.dt, khach: q.khach, tt: q.tt, thang: q.thang, theo: q.theo, ...them }));
      const daChon = () => $$('[data-mot]:checked', el).map(cua), veChon = () => { const ds = daChon(), h = $('[data-chon]', el), co = tt => ds.length && ds.every(k => k.tt === tt), khac = ds.find(k => k.cho_ai.length); h.hidden = !ds.length; if (!ds.length) return;
        ve(h, html`<b>Đã chọn ${ds.length} khoản, thực nhận ${fmt.tien(ds.reduce((s, k) => s + k.thuc_nhan, 0))}</b>${co('cho') ? html`<button type="button" class="nut chinh" data-buoc="duyet">Duyệt</button>` : co('duyet') ? html`<button type="button" class="nut" data-buoc="bo_duyet">Bỏ duyệt</button>${khac ? html`<span class="mo">Khoản số ${khac.id} do bạn ghi hoặc duyệt. Người ghi đã trả được: ${khac.cho_ai.slice(0, 5).join(', ')}</span>` : html`<button type="button" class="nut chinh" data-buoc="tra">Ghi đã trả</button>`}` : co('tra') ? html`<button type="button" class="nut" data-buoc="bo_tra">Bỏ ghi đã trả</button>` : html`<span class="mo">Chọn các khoản cùng tình trạng</span>`}`); };
      on(el, 'change', '[data-mot]', veChon); on(el, 'change', '[data-het]', b => { for (const i of $$('[data-mot]:enabled', el)) i.checked = b.checked; veChon(); });
      on(el, 'click', '[data-buoc]', async b => { const ds = daChon(), ids = ds.map(k => k.id), viec = b.dataset.buoc; if (viec === 'tra') return H().tra(ids, ds.reduce((s, k) => s + k.thuc_nhan, 0)); const gui = chac => api.post(U + '/khoan/buoc', { ids, viec, ...(chac ? { chac } : {}) });
        /* Bỏ ghi đã trả một khoản thu sau ngày chấm dứt thì nó thành Không tính: máy chủ nêu hậu quả, người bấm đọc rồi mới gửi lại đúng câu đó */
        const lam = async chac => { try { await gui(chac); return true; } catch (e) { if (viec !== 'bo_tra' || e.ma !== 409 || !e.message.includes('Không tính')) throw e; return await App.hoi('Bỏ ghi đã trả, chuyển thành Không tính?', { nut: 'Bỏ ghi đã trả', nguy: true, giaiThich: e.message + '.' }) ? lam(e.message) : false; } };
        let xong; if (await App.lam(b, async () => { xong = await lam(); }) && xong) { App.toast(viec === 'duyet' ? 'Đã duyệt' : 'Đã lùi một bước'); App.lamMoi(); } });
      on(el, 'click', '[data-moi]', b => App.lam(b, () => H().thu(q.khach))); on(el, 'click', '[data-hoan]', b => H().hoan(cua(b))); on(el, 'click', '[data-bo-khach]', () => di({ khach: '' }));
      on(el, 'change', '.gth-loc select', s => di({ [s.name]: s.value }));
      on(el, 'click', '[data-excel]', b => App.menu(b, [['1', 'Mỗi đối tác một dòng'], ['', 'Từng khoản']].map(([gom, chu]) => ({ ten: `${chu}, ${thangTen(t).toLowerCase()}`, icon: 'tai', lam: () => { const a = document.createElement('a'); a.href = `${U}/excel?${new URLSearchParams({ thang: t, theo, gom })}`; a.download = ''; a.click(); } }))));
    },
    async 'chinh-sach'(el) {
      const [T, C] = await Promise.all([api.get(U + '/ty-le'), api.get(U + '/chinh-sach')]), m = T.nay, tu = s => s ? `Từ ${fmt.ngay(s)}` : 'Mức ban đầu', sap = C.ds.filter(c => c.tu_ngay > homNay());
      ve(el, html`${dau('chinh-sach')}<section class="khoi"><div class="gth-dau"><h2>Tỷ lệ đang áp dụng</h2><button type="button" class="nut" data-ty-le>${icon('sua')}Đổi tỷ lệ</button></div>
          <div class="dai-so">${oSo({ ten: 'Hoa hồng ký mới', so: H().pt(m.moi), phu: 'trên tiền trước VAT' })}${oSo({ ten: 'Hoa hồng mỗi lần gia hạn', so: H().pt(m.gia_han), phu: 'trọn vòng đời khách', icon: 'lap', mau: 'xanh' })}${oSo({ ten: 'Thuế khấu trừ', so: H().pt(m.thue), phu: 'trên tiền hoa hồng', icon: 'chep', mau: 'vang' })}</div>
          ${T.ds.length ? html`<div class="bang the"><table><thead><tr><th>Áp dụng</th><th class="so">Ký mới</th><th class="so">Gia hạn</th><th class="so">Thuế</th><th>Người đổi</th></tr></thead><tbody>${T.ds.map(r => html`<tr><td class="dau-the">${tu(r.tu_ngay)}</td><td data-nhan="Ký mới" class="so">${H().pt(r.moi)}</td><td data-nhan="Gia hạn" class="so">${H().pt(r.gia_han)}</td><td data-nhan="Thuế" class="so">${H().pt(r.thue)}</td><td data-nhan="Người đổi">${r.boi || ''}<small>${fmt.gio(r.tao)}</small></td></tr>`)}</tbody></table></div>` : ''}</section>
        <section class="khoi"><div class="gth-dau"><h2>Chính sách hợp tác</h2><button type="button" class="nut" data-cs>${icon('sua')}Sửa chính sách</button></div><p class="mo">${C.nay.tu_ngay ? tu(C.nay.tu_ngay) : 'Bản soạn sẵn, đọc lại và sửa trước khi mời đối tác'}${sap.length ? `. Có bản mới áp dụng từ ${fmt.ngay(sap[sap.length - 1].tu_ngay)}` : ''}</p><div class="gth-nd">${C.nay.nd}</div></section>`);
      on(el, 'click', '[data-ty-le]', () => H().tyLe(m)); on(el, 'click', '[data-cs]', () => H().chinhSach((sap[0] || C.nay).nd));
    },
  };

  App.page('gioi-thieu', {
    ten: 'Đối tác giới thiệu', icon: 'hai_ben',
    async render(el, q) {
      const the = MAN[q.the] ? q.the : '';
      await MAN[the](el, q);
      on(el, 'click', '[data-the]', b => App.diToi('gioi-thieu', sach({ the: b.dataset.the }))); on(el, 'click', '[data-trang]', b => App.diToi('gioi-thieu', sach({ ...q, trang: b.dataset.trang })));
      $('.gth-tim', el)?.addEventListener('submit', e => { e.preventDefault(); App.diToi('gioi-thieu', sach({ the, dt: q.dt, q: e.target.q.value.trim() })); });
      if (the === 'khach') $('.gth-loc select', el)?.addEventListener('change', e => App.diToi('gioi-thieu', sach({ the, q: q.q, dt: e.target.value })));
    },
  });
})();
