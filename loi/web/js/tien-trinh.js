'use strict';
/* Bảng tiến trình khách + App.doiTrangThai */
(() => {
  const DUNG = ['Từ chối liên hệ', 'Không nhu cầu', 'Sai số'];
  const giaiDoan = () => {
    const p = App.meta.pipeline;
    return [['Tư vấn', p.slice(0, 5)], ['Đơn hàng', p.slice(5, 8)], ['Chăm sóc & mua lại', p.slice(8)], ['Ngoại lệ', App.meta.ngoai_le]];
  };
  const tuDong = s => App.meta.tu_dong.includes(s);
  const viSao = s => s === 'Khiếu nại' ? 'Tự cập nhật từ phiếu sự cố' : 'Tự cập nhật từ đơn hàng';

  /* ---- Đổi trạng thái ----
     Theo doi_trang_thai trong crm/rules.py. so_don chỉ có ở khách lấy từ bảng; thiếu thì để máy chủ trả lời. */
  const canLyDo = (k, s) => !!k.dnc || DUNG.includes(s);
  /* Vì sao không chuyển được sang s; rỗng = chuyển được */
  const chan = (k, s) => {
    if (s === 'Từ chối liên hệ') return '';
    if (k.status === 'Khiếu nại') return 'Khách đang có sự cố chưa xử lý xong';
    if (['Đã chốt đơn', 'Đang giao hàng'].includes(k.status)) return 'Khách còn đơn chưa giao xong. Cập nhật đơn hàng, trạng thái sẽ tự đổi';
    if (k.so_don == null) return '';
    const can = { 'Đang CSKH': 1, 'Đến kỳ Resale': 1, 'Khách mua lại': 2, 'Khách trung thành': App.meta.settings.so_don_trung_thanh }[s] || 0;
    if (k.so_don < can) return `"${s}" chỉ dành cho khách đã nhận từ ${can} đơn`;
    return k.so_don && !can && !k.dnc && !DUNG.includes(k.status) && s !== 'Sai số' ? 'Khách đã mua hàng, trạng thái đi theo đơn và lịch chăm sóc' : '';
  };

  async function gui(k, status, ly_do, xong, lost_reason) {
    await api.post('/api/khach/trang_thai', { id: k.id, status, ly_do, lost_reason });
    /* Khách đã mua mà mở lại thì máy chủ đặt trạng thái theo đơn */
    const theoDon = k.so_don && DUNG.includes(k.status) && !DUNG.includes(status);
    App.toast(theoDon ? `Đã mở lại chăm sóc cho ${k.name}, trạng thái đi theo đơn hàng` : `Đã chuyển ${k.name} sang "${status}"`);
    if (xong) xong(); else App.lamMoi();
  }

  /* Máy chủ từ chối thì câu báo nằm lại trong hộp */
  const oLoi = html`<p class="nhac do" role="alert" data-loi hidden></p>`;
  const trongHop = async (d, fn) => {
    const p = $('[data-loi]', d); p.hidden = true;
    try { await fn(); } catch (e) { p.textContent = e.message; p.hidden = false; p.scrollIntoView({ block: 'nearest' }); throw e; }
  };

  function hoiLyDo(k, s, xong) {
    const nhac = k.dnc ? 'Khách đã từ chối liên hệ. Chuyển trạng thái là cho phép liên hệ lại.'
      : s === 'Từ chối liên hệ' ? 'Mọi lịch gọi và chăm sóc sẽ dừng. Chỉ quản lý mở lại được.'
        : 'Các lịch gọi và chăm sóc đang chờ của khách sẽ bị hủy.';
    const chuaMua = s === 'Không nhu cầu' && !k.so_don;
    App.modal({
      tieuDe: `${k.name}: chuyển sang "${s}"`, rong: 'nho', nut: 'Chuyển',
      than: html`<div class="luoi mot">${oLoi}<p class="nhac vang">${icon('canh')}<span>${nhac}</span></p>
        ${chuaMua ? o('Lý do chưa mua', chon('chua_mua', App.meta.ly_do, k.lost_reason, { rong: 'Chọn lý do' }), { bat: true }) : ''}
        ${o(k.dnc ? 'Lý do mở lại liên hệ' : chuaMua ? 'Ghi thêm' : 'Lý do', html`<textarea name="ly_do" maxlength="400"></textarea>`, { bat: !!k.dnc, goi: k.dnc ? 'Ví dụ: khách chủ động nhắn lại' : '' })}</div>`,
      luu: (f, d) => trongHop(d, async () => {
        if (chuaMua && !f.chua_mua) { $('select', d).focus(); throw new Error('Chọn lý do khách chưa mua'); }
        if (k.dnc && !f.ly_do) { $('textarea', d).focus(); throw new Error('Ghi lý do mở lại liên hệ'); }
        await gui(k, s, [f.chua_mua, f.ly_do].filter(Boolean).join(': '), xong, f.chua_mua);
      }),
    });
  }

  function chonTrangThai(k, xong) {
    const nhom = giaiDoan().map(([ten, ds]) => [ten, ds.filter(s => !tuDong(s) && s !== k.status && !chan(k, s))]).filter(([, ds]) => ds.length);
    const vuong = chan(k, 'Đang Follow');
    App.modal({
      tieuDe: `Đổi trạng thái: ${k.name}`, nut: 'Chuyển',
      than: html`<div class="luoi mot">${oLoi}<p>Đang ở ${nhanTT(k.status)}</p>${vuong ? html`<p class="nhac">${vuong}</p>` : ''}
        ${nhom.map(([ten, ds]) => html`<fieldset class="tien-trinh-nhom"><legend>${ten}</legend><div class="cac-chon">${ds.map(s => html`<label class="the-chon"><input type="radio" name="status" value="${s}"><span>${s}</span></label>`)}</div></fieldset>`)}
        <p class="mo nho-chu">Trạng thái đơn hàng và khiếu nại tự đổi khi cập nhật đơn hoặc phiếu sự cố.</p></div>`,
      luu: (f, d) => trongHop(d, async () => {
        if (!f.status) throw new Error('Chọn trạng thái mới');
        /* Đợi hộp này đóng rồi mới mở hộp lý do */
        if (canLyDo(k, f.status)) setTimeout(() => hoiLyDo(k, f.status, xong)); else await gui(k, f.status, '', xong);
      }),
    });
  }

  App.doiTrangThai = async (khach, status, xong) => {
    if (!App.co('ghi')) return App.toast('Vai trò của bạn chỉ xem, không đổi được trạng thái', 'loi');
    if (khach.dnc && !App.co('khach_mo_lai')) return App.toast('Khách đã từ chối liên hệ. Chỉ quản lý được mở lại', 'loi');
    if (!status) return chonTrangThai(khach, xong);
    if (status === khach.status) return;
    if (tuDong(status)) return App.toast(`"${status}": ${viSao(status).toLowerCase()}, không chuyển tay được`, 'loi');
    const vuong = chan(khach, status);
    if (vuong) return App.toast(vuong, 'loi');
    if (canLyDo(khach, status)) return hoiLyDo(khach, status, xong);
    /* Bị từ chối nghĩa là màn đang cũ: vẽ lại theo dữ liệu mới, thẻ vẫn ở cột cũ */
    if (!await App.lam(null, () => gui(khach, status, '', xong))) (xong || App.lamMoi)();
  };

  /* ---- Bảng ---- */
  const BUOC = 20, XEP = [['viec', 'Việc tới trước'], ['lau', 'Ở cột lâu nhất'], ['moi', 'Mới cập nhật']];
  const NGAN = { 'Chăm sóc & mua lại': 'Chăm sóc', 'Đơn hàng': 'Đơn' };
  /* Hình và màu của giai đoạn, của từng cột: cùng cột thì luôn cùng hình */
  const HINH_GD = [['chat', 'xanh'], ['xe', 'cam'], ['hai_chieu', 'ngoc'], ['canh', 'do']];
  const HINH = { 'Data mới': ['them', 'xanh'], 'Đã liên hệ': ['goi', 'tim'], 'Đã khai thác nhu cầu': ['tim', 'ngoc'], 'Đã tư vấn giải pháp': ['chat', 'vang'], 'Đang Follow': ['lap', 'la'], 'Đã chốt đơn': ['don', 'vang'], 'Đang giao hàng': ['xe', 'xanh'], 'Giao hàng thành công': ['xong', 'la'],
    'Đang CSKH': ['chat', 'xanh'], 'Đến kỳ Resale': ['lich', 'vang'], 'Khách mua lại': ['hai_chieu', 'ngoc'], 'Khách trung thành': ['tim_yeu', 'tim'], 'Không nghe máy': ['goi', 'vang'], 'Sai số': ['dong', 'tim'], 'Không nhu cầu': ['nguoi', 'xanh'], 'Từ chối liên hệ': ['khoa', 'do'], 'Hủy đơn': ['xoa', 'tim'], 'Hoàn hàng': ['lui', 'vang'], 'Khiếu nại': ['canh', 'do'] };
  const hinhCot = s => HINH[s] || ['khach', 'xanh'];
  const oHinh = ([i, m]) => html`<i class="o-icon ${m}" aria-hidden="true">${icon(i)}</i>`;
  const dt = matchMedia('(max-width: 860px)');
  /* Giữ khi màn được vẽ lại: giai đoạn, cột đang xem trên điện thoại, số thẻ đã tải và chỗ cuộn của từng cột */
  const MOI = () => ({ me: App.me.id, tab: 0, chon: {}, owner: '', xep: 'viec', tai: {}, cuon: {} });
  let st = { me: 0 };

  const hanNgan = d => { const n = soNgay(homNay(), d); return n < 0 ? `Trễ ${-n} ngày` : n === 0 ? 'Hôm nay' : n === 1 ? 'Ngày mai' : fmt.ngayNgan(d); };
  const tre = k => !!k.next_due && k.next_due < homNay();
  const dangDi = s => s === 'Đã chốt đơn' || s === 'Đang giao hàng';

  App.page('tien-trinh', {
    ten: 'Tiến trình', icon: 'cot',
    async render(el, q = {}) {
      if (st.me !== App.me.id) st = MOI();
      /* Khoảng ngày nằm trên đường dẫn: ky, tu, den như mọi màn; ngay=tat là xem mọi ngày. Đổi khoảng thì bỏ chỗ cuộn và số thẻ đã nhớ */
      const [k0, tu0, den0] = ky.doc(q), kyMoi = { tat: q.ngay === 'tat', ky: k0, tu: tu0, den: den0 };
      if (Object.keys(kyMoi).some(k => kyMoi[k] !== st[k])) Object.assign(st, kyMoi, { tai: {}, cuon: {} });
      const ghi = App.co('ghi'), het = App.co('xem_het'), gd = giaiDoan(), gdCua = s => gd.findIndex(g => g[1].includes(s));
      const doiDuoc = k => ghi && (!k.dnc || App.co('khach_mo_lai'));
      const loc = () => ({ owner: het ? st.owner : '', xep: st.xep, ...(st.tat ? {} : { tu: st.tu, den: st.den }) });
      /* Chưa chọn cột nào thì mở cột đầu tiên có khách, khỏi gặp màn trống */
      const chonCot = i => st.chon[i] || gd[i][1].find(s => cot[s]?.tong) || gd[i][1][0];
      const cot = {}, khach = new Map(), daTai = new Set();
      let luot = 0, dotLoc = 0, keo = null;

      const the = k => {
        const n = soNgay(k.vao_cot.slice(0, 10), homNay()), dung = k.dnc || DUNG.includes(k.status), doi = doiDuoc(k);
        return html`<article class="tien-trinh-the ${tre(k) ? 'tre' : ''}" tabindex="-1" data-id="${k.id}" ${doi && !dt.matches ? html`draggable="true"` : ''} aria-label="${k.name}">
          ${ddKhach(k, dt.matches ? '' : 'be')}<div class="tien-trinh-tin"><b class="cat">${k.name}</b><p class="tien-trinh-sdt so">${nhanMang(k.phone)}<span>${fmt.sdt(k.phone)}</span></p>
            ${k.next_due ? html`<p class="cat" title="${k.next_title}, ${fmt.ngay(k.next_due)}"><span class="${tre(k) ? 'tien-trinh-tre' : k.next_due === homNay() ? 'tien-trinh-nay' : 'tien-trinh-han'}">${tre(k) ? icon('canh') : ''}${hanNgan(k.next_due)}</span> ${k.next_title}</p>`
              : dung ? '' : html`<p class="tien-trinh-thieu">Chưa có lịch</p>`}
            <p class="tien-trinh-chan"><span class="cat" title="Vào cột ngày ${fmt.ngay(k.vao_cot)}${het ? `, ${k.owner_name || 'chưa giao'}` : ''}">${n > 0 ? `Ở cột ${fmt.so(n)} ngày` : 'Mới vào cột'}${het && !st.owner ? html` · <span class="tien-trinh-nv">${ddNV(k.owner_id)}</span>${k.owner_name || 'Chưa giao'}` : ''}</span>${k.gia_tri ? html`<b class="so" title="${dangDi(k.status) ? 'Đơn chưa giao xong' : 'Đã mua'}: ${fmt.tien(k.gia_tri)}">${BD.tienGon(k.gia_tri)}</b>` : ''}</p></div>
          ${k.dnc ? '' : html`<a class="nut-icon tien-trinh-goi" href="tel:${k.phone}" data-goi-k="${k.id}" tabindex="-1" aria-label="Gọi ${k.name}">${icon('goi')}</a>`}
          ${doi ? html`<button type="button" class="nut-icon" data-doi tabindex="-1" title="Đổi trạng thái (phím cách)" aria-label="Đổi trạng thái của ${k.name}">${icon('ba_cham')}</button>` : ''}</article>`;
      };
      const nutThem = c => c.ds.length < c.tong ? html`<button type="button" class="nut phu be" data-them="${c.status}">Còn ${fmt.so(c.tong - c.ds.length)} khách, tải thêm</button>` : '';
      let treCua = null; // số khách trễ theo cột do máy chủ đếm đủ
      /* Máy chủ chưa trả số trễ thì đếm trong các thẻ đã tải. Còn thẻ chưa tải mà thẻ cuối vẫn trễ, hoặc không xếp theo việc, thì chỉ biết là "từ N trở lên" */
      const soTre = c => { const n = treCua ? treCua[c.status] || 0 : c.ds.filter(tre).length, them = !treCua && n && c.ds.length < c.tong && (st.xep !== 'viec' || tre(c.ds.at(-1))); return n ? html`<span class="tien-trinh-tre" title="${them ? 'Tính trên các thẻ đã tải' : 'Khách có việc quá hạn'}">${icon('canh')}${fmt.so(n)}${them ? '+' : ''} trễ</span>` : ''; };
      const veCot = (s, coTien, max) => {
        const c = cot[s], tr_ = treCua?.[s] || 0, k = tuDong(s), h = hinhCot(s), bang = App.duocVao('khach') ? '#khach?' + new URLSearchParams({ status: s, ...(het && st.owner ? { owner: st.owner } : {}) }) : '';
        return html`<section class="tien-trinh-cot ${h[1]} ${s === chonCot(gdCua(s)) ? 'chon' : ''}" data-cot="${s}" aria-label="${s}, ${c.tong} khách">
          <header>${oHinh(h)}<h2 class="cat" title="${k ? viSao(s) : s}">${s}</h2>${k ? html`<span class="tien-trinh-tu" title="${viSao(s)}">${icon('khoa')}</span>` : ''}
            ${bang && st.tat ? html`<a class="tien-trinh-so" href="${bang}" title="Mở dạng bảng">${fmt.so(c.tong)}</a>` : html`<span class="tien-trinh-so">${fmt.so(c.tong)}</span>`}
            <p>${coTien ? html`<span title="${fmt.tien(c.gia_tri)}">${dangDi(s) ? 'Đơn đang đi' : 'Đã mua'} <b class="so">${BD.tienGon(c.gia_tri)}</b></span>` : ''}<span data-tre="${s}">${soTre(c)}</span></p>
            <span class="tien-trinh-ty" title="${fmt.so(c.tong)} khách${tr_ ? `, ${fmt.so(tr_)} trễ việc` : ''}" aria-hidden="true"><i class="tre" style="width:${BD.phan(tr_, max).toFixed(1)}%"></i><i style="width:${BD.phan(c.tong - tr_, max).toFixed(1)}%"></i></span></header>
          <p class="tien-trinh-khoa"></p>
          <div class="tien-trinh-ds" data-ds="${s}">${c.ds.length ? c.ds.map(the) : html`<p class="tien-trinh-rong">${c.ngoai ? html`Không có trong khoảng này, còn ${dem(c.ngoai)} ở ngày khác` : 'Không có khách'}</p>`}${nutThem(c)}</div></section>`;
      };

      const thanh = () => thanhKy(...(st.tat ? ['het', '', ''] : [st.ky, st.tu, st.den]), { het: true, them: html`
          ${het ? chon('owner', [['0', 'Chưa giao'], ...App.meta.users.filter(u => u.active && u.sale || String(u.id) === st.owner).map(u => [u.id, u.name])], st.owner, { rong: 'Tất cả nhân viên', nhan: 'Lọc theo nhân viên' }) : ''}` });
      ve(el, html`<div class="dau"><h1>Tiến trình</h1><div class="tien-trinh-loc">${chon('xep', XEP, st.xep, { nhan: 'Xếp thẻ theo' })}</div></div>
        ${thanh()}
        <p class="tien-trinh-nghia"></p>
        <div class="tien-trinh-gd"></div>
        <div class="tab gach tien-trinh-tab" role="group" aria-label="Trạng thái"></div>
        ${gd.map((_, i) => html`<div class="tien-trinh-bang" data-bang="${i}" hidden></div>`)}
        <p class="an-chu" id="tien-trinh-phim">Phím mũi tên chuyển thẻ, Enter mở hồ sơ${ghi ? ', phím cách đổi trạng thái' : ''}.</p>`);
      const oBang = i => $(`[data-bang="${i}"]`, el), oCot = s => $(`[data-cot="${s}"]`, el), oThe = id => $(`.tien-trinh-bang:not([hidden]) [data-id="${id}"]`, el);

      /* Mỗi cột chỉ một thẻ nhận phím Tab, đi tiếp bằng mũi tên */
      const datPhim = () => $$('.tien-trinh-ds', el).forEach(d => { if (!$('[data-id][tabindex="0"]', d)) $('[data-id]', d)?.setAttribute('tabindex', 0); });
      const mat = new IntersectionObserver(ds => ds.forEach(x => x.isIntersecting && taiThem(x.target.dataset.them)));
      const ngam = () => $$('[data-them]', el).forEach(b => mat.observe(b));

      const ngoai = () => st.tat ? 0 : Object.values(cot).reduce((t, c) => t + (c.ngoai || 0), 0);
      const veDau = () => {
        ve($('.tien-trinh-gd', el), Tam.nhom({ thuoc: 'data-tab', dang: st.tab, nhan: 'Giai đoạn', ds: gd.map(([ten, ds], i) => {
          const cong = f => ds.reduce((t, s) => t + (f(s) || 0), 0), tien = cong(s => cot[s].gia_tri), tr_ = treCua ? cong(s => treCua[s]) : 0;
          return { khoa: i, ten: NGAN[ten] || ten, icon: HINH_GD[i][0], mau: HINH_GD[i][1], so: cong(s => cot[s].tong), giai: `${ten}${tien ? ', ' + fmt.tien(tien) : ''}`,
            phu: [tr_ && `${fmt.so(tr_)} trễ việc`, tien && `${i === 1 ? 'Đơn' : 'Đã mua'} ${BD.tienGon(tien)}`].filter(Boolean).join(', ') || (!cong(s => cot[s].tong) ? 'Chưa có khách' : treCua ? 'Không trễ ai' : '') };
        }) }));
        ve($('.tien-trinh-tab', el), gd[st.tab][1].map(s => html`<button type="button" data-chon="${s}" aria-pressed="${s === chonCot(st.tab)}">${s} ${dem(cot[s].tong)}</button>`));
        ve($('.tien-trinh-nghia', el), html`<span>${st.tat ? 'Đang xem mọi khách trong tiến trình, không lọc ngày.' : html`Khách mới hoặc có cập nhật trong khoảng này<span class="dai"> (đổi giai đoạn, liên hệ, ghi chú, đơn)</span>`}</span>
          ${ngoai() ? html`<button type="button" data-moi-ngay>Còn ${dem(ngoai())} khách ngoài khoảng này</button>` : ''}`);
      };
      const veBang = i => {
        const ds = gd[i][1], b = oBang(i);
        ve(b, Object.values(cot).some(c => c.tong) ? ds.map(s => veCot(s, ds.some(x => cot[x].gia_tri), Math.max(...ds.map(x => cot[x].tong))))
          : html`<div class="khoi">${ngoai() ? trong('Chưa có khách mới hay cập nhật trong khoảng này', `Còn ${fmt.so(ngoai())} khách ở những ngày khác.`, html`<div class="tien-trinh-nut">${st.ky === 'thang' ? '' : html`<button type="button" class="nut" data-thang-nay>Tháng này</button>`}<button type="button" class="nut chinh" data-moi-ngay>Xem mọi ngày</button></div>`) : st.owner ? trong('Người này chưa có khách nào') : trong('Chưa có khách nào', ghi ? 'Thêm khách đầu tiên, khách sẽ nằm ở cột Data mới.' : '', ghi ? html`<button type="button" class="nut chinh" data-them-dau>Thêm khách</button>` : '')}</div>`);
        ds.forEach(s => { const d = $(`[data-ds="${s}"]`, b); if (d) d.scrollTop = st.cuon[s] || 0; });
        datPhim(); ngam(); if (keo) danhDauKeo();
      };
      const hienBang = () => gd.forEach((_, i) => { oBang(i).hidden = i !== st.tab; });
      /* Cột đang chọn trên điện thoại luôn nằm trong tầm nhìn của dải tab */
      const cuonTab = () => { const d = $('.tien-trinh-tab', el), b = $('[aria-pressed=true]', d); if (b) d.scrollLeft = b.offsetLeft - (d.clientWidth - b.offsetWidth) / 2; };

      const tai = async () => {
        const l = ++luot, i = st.tab, dai = gd[i][1].filter(s => st.tai[s] > BUOC);
        const kq = await Promise.all([api.get('/api/bang', { ...loc(), giai_doan: i }), ...dai.map(s => api.get('/api/bang', { ...loc(), status: s, moi_trang: Math.min(200, st.tai[s]) }))]);
        if (l !== luot) return;
        /* Số thì mới cho mọi cột, thẻ chỉ thay ở giai đoạn đang xem */
        for (const c of kq.flatMap(k => k.cot)) cot[c.status] = gd[i][1].includes(c.status) || !cot[c.status] ? c : { ...cot[c.status], tong: c.tong, gia_tri: c.gia_tri, ngoai: c.ngoai };
        treCua = kq[0].tre || null; khach.clear(); Object.values(cot).forEach(c => c.ds.forEach(k => khach.set(k.id, k)));
        daTai.add(i); veDau(); veBang(i); hienBang(); cuonTab();
      };
      const taiThem = async s => {
        const c = cot[s];
        if (c.dang || c.ds.length >= c.tong) return;
        c.dang = true;
        try {
          const r = (await api.get('/api/bang', { ...loc(), status: s, bo_qua: c.ds.length, moi_trang: BUOC })).cot[0];
          if (cot[s] !== c) return;
          const moi = r.ds.filter(k => !khach.has(k.id));
          moi.forEach(k => { khach.set(k.id, k); c.ds.push(k); });
          c.tong = moi.length ? r.tong : c.ds.length; st.tai[s] = c.ds.length;
          const nut = $(`[data-them="${s}"]`, el), t = document.createElement('template');
          ve(t, html`${moi.map(the)}${nutThem(c)}`);
          mat.unobserve(nut); nut.replaceWith(t.content); ngam(); const o = $(`[data-tre="${s}"]`, el); if (o) ve(o, soTre(c));
        } catch (e) { App.toast(e.message, 'loi'); }
        c.dang = false;
      };
      const taiBao = () => App.lam(null, tai);

      /* Đổi bộ lọc ngay tại chỗ: bảng cũ đứng yên tới khi có số mới; hỏng mạng thì trả thanh lọc về như cũ cho khớp với bảng */
      const veLoc = () => {
        const h = $('.thanh-ky', el), co = h.contains(document.activeElement);
        h.outerHTML = String(thanh()); $('[name=xep]', el).value = st.xep;
        if (co) $('.thanh-ky .ky-gon', el)?.focus({ preventScroll: true });
        const p = new URLSearchParams(Object.entries(st.tat ? { ngay: 'tat' } : st.ky === ky.MD ? {} : ky.q(st.ky, st.tu, st.den)).filter(([, v]) => v));
        history.replaceState(null, '', '#tien-trinh' + (p.size ? '?' + p : ''));
      };
      const doiLoc = async moi => {
        const cu = Object.fromEntries(Object.keys(moi).map(k => [k, st[k]])), n = ++dotLoc;
        Object.assign(st, moi, { cuon: {}, tai: {} }); daTai.clear();
        if (!('owner' in moi || 'xep' in moi)) veLoc();
        if (!await App.nap(oBang(st.tab), taiBao) && n === dotLoc && el.isConnected) { Object.assign(st, cu); veLoc(); }
      };
      const moTab = async i => { st.tab = i; st.daTab = true; if (daTai.has(i)) { luot++; veDau(); hienBang(); cuonTab(); $$('[data-ds]', oBang(i)).forEach(d => { d.scrollTop = st.cuon[d.dataset.ds] || 0; }); } else await taiBao(); };
      const moCot = s => {
        st.chon[st.tab] = s;
        $$('[data-chon]', el).forEach(b => b.setAttribute('aria-pressed', b.dataset.chon === s));
        $$('[data-cot]', oBang(st.tab)).forEach(c => c.classList.toggle('chon', c.dataset.cot === s));
        cuonTab(); scrollTo(0, 0);
      };

      /* Đổi xong: tải lại số và thẻ, đưa bàn phím về thẻ vừa đổi, hoặc thẻ thế chỗ nó nếu nó sang giai đoạn khác */
      const doiXong = k => {
        const cu = oThe(k.id), s = k.status, cho = cu ? [...cu.parentNode.children].indexOf(cu) : 0;
        return async () => {
          daTai.clear(); await taiBao(); App.demViec();
          const moi = oThe(k.id), t = moi?.offsetParent ? moi : $$(`[data-ds="${s}"] [data-id]`, el).slice(0, cho + 1).pop();
          moi?.classList.add('vua-doi');
          if (!$('dialog[open]')) t?.focus({ preventScroll: t !== moi });
        };
      };
      const moMenu = (k, nut) => {
        const ds = gd.flatMap(g => g[1]).filter(s => !tuDong(s) && s !== k.status && !chan(k, s)), xong = doiXong(k);
        /* Gần như không đổi được thì mở hộp có giải thích vì sao */
        if (ds.length < 2) return App.doiTrangThai(k, '', xong);
        App.menu(nut, ds.map(s => ({ ten: s, do: s === 'Từ chối liên hệ', lam: () => App.doiTrangThai(k, s, xong) })));
        const p = document.createElement('p'); p.className = 'tien-trinh-nhan'; p.textContent = `Chuyển ${k.name} sang`; $('.menu')?.prepend(p);
        /* Điện thoại bấm đúp nút ⋮: cú thứ hai không được trúng một trạng thái vừa hiện ra dưới ngón tay */
        const luc = Date.now(); if (dt.matches) $('.menu')?.addEventListener('click', e => { if (Date.now() - luc < 400) e.stopPropagation(); }, true);
      };

      on(el, 'click', '[data-tab]', b => { moTab(+b.dataset.tab).then(() => $(`[data-tab="${st.tab}"]`, el).focus({ preventScroll: true })); scrollTo(0, 0); });
      on(el, 'click', '[data-chon]', b => moCot(b.dataset.chon));
      ganKy(el, r => doiLoc(r.ky === 'het' ? { tat: true } : { tat: false, ...r }));
      on(el, 'click', '[data-moi-ngay]', () => { if (!st.tat) doiLoc({ tat: true }); });
      on(el, 'click', '[data-thang-nay]', () => { const [tu, den] = ky.khoang('thang'); doiLoc({ tat: false, ky: 'thang', tu, den }); });
      on(el, 'change', '[name=xep], [name=owner]', s => doiLoc({ [s.name]: s.value }));
      on(el, 'click', '[data-them]', b => taiThem(b.dataset.them));
      on(el, 'click', '[data-them-dau]', () => App.suaKhach());
      on(el, 'click', '[data-id]', (t, e) => {
        const k = khach.get(+t.dataset.id), nut = e.target.closest('[data-doi]');
        if (nut) moMenu(k, nut); else if (!e.target.closest('a')) App.moKhach(k.id);
      });
      on(el, 'focusin', '[data-id]', t => { $$('[tabindex="0"]', t.parentNode).forEach(x => { x.tabIndex = -1; }); t.tabIndex = 0; t.setAttribute('aria-describedby', 'tien-trinh-phim'); });
      on(el, 'keydown', '[data-id]', (t, e) => {
        if (e.target !== t || e.ctrlKey || e.altKey || e.metaKey) return;
        const k = khach.get(+t.dataset.id), ke = (c, h) => { let x = c; while ((x = x[h])) { const y = x.matches('[data-id]') ? x : $$('[data-id]', x)[Math.min([...t.parentNode.children].indexOf(t), $$('[data-id]', x).length - 1)]; if (y) return y; } };
        if (e.key === 'Enter') App.moKhach(k.id);
        else if (e.key === ' ') { if (doiDuoc(k)) moMenu(k, $('[data-doi]', t)); }
        else {
          const den = { ArrowDown: () => ke(t, 'nextElementSibling'), ArrowUp: () => ke(t, 'previousElementSibling'), ArrowRight: () => ke(t.closest('[data-cot]'), 'nextElementSibling'), ArrowLeft: () => ke(t.closest('[data-cot]'), 'previousElementSibling') }[e.key];
          if (!den) return;
          den()?.focus();
        }
        e.preventDefault();
      });
      el.addEventListener('scroll', e => { const s = e.target.dataset?.ds; if (s && e.target.isConnected && e.target.offsetParent) st.cuon[s] = e.target.scrollTop; }, true);

      /* Điện thoại: vuốt ngang trên danh sách để sang cột bên cạnh */
      let cham = null;
      el.addEventListener('touchstart', e => { cham = dt.matches && e.touches.length === 1 && e.target.closest('.tien-trinh-bang') ? e.touches[0] : null; }, { passive: true });
      el.addEventListener('touchend', e => {
        if (!cham) return;
        const x = e.changedTouches[0].clientX - cham.clientX, y = e.changedTouches[0].clientY - cham.clientY, ds = gd[st.tab][1];
        const s = Math.abs(x) > 70 && Math.abs(x) > 2 * Math.abs(y) && ds[ds.indexOf(chonCot(st.tab)) + (x < 0 ? 1 : -1)];
        if (s) moCot(s);
      }, { passive: true });

      /* Kéo thả. Giữ thẻ trên một giai đoạn một nhịp thì mở giai đoạn đó để thả tiếp vào cột */
      let tabCho = null, hen = 0;
      const lyDoCam = s => tuDong(s) ? viSao(s) : s === keo.status ? '' : chan(keo, s);
      const danhDauKeo = () => $$('[data-cot]', el).forEach(c => { const l = lyDoCam(c.dataset.cot); c.classList.toggle('cam', !!l); $('.tien-trinh-khoa', c).textContent = l; });
      const sang = c => { $$('.nhan-tha', el).forEach(x => x !== c && x.classList.remove('nhan-tha')); c?.classList.add('nhan-tha'); };
      const choTab = t => {
        if (t === tabCho) return;
        clearTimeout(hen); tabCho = t;
        if (t && +t.dataset.tab !== st.tab) hen = setTimeout(() => moTab(+t.dataset.tab), 400);
      };
      const hetKeo = () => { keo = null; sang(null); choTab(null); el.classList.remove('dang-keo'); $$('.nhac-len, .cam', el).forEach(x => x.classList.remove('nhac-len', 'cam')); };
      on(el, 'dragstart', '[data-id]', (t, e) => {
        keo = khach.get(+t.dataset.id);
        e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', keo.name);
        /* Đổi giao diện sau khi trình duyệt chụp xong hình thẻ */
        setTimeout(() => { if (keo) { t.classList.add('nhac-len'); el.classList.add('dang-keo'); danhDauKeo(); } });
      });
      el.addEventListener('dragover', e => {
        if (!keo) return;
        const t = e.target.closest?.('[data-tab]') || null, c = e.target.closest?.('[data-cot]') || null;
        if (t || c) e.preventDefault();
        sang(c || t); choTab(t);
      });
      el.addEventListener('dragleave', e => { if (!el.contains(e.relatedTarget)) { sang(null); choTab(null); } });
      el.addEventListener('dragend', hetKeo);
      el.addEventListener('drop', e => {
        if (!keo) return;
        e.preventDefault();
        const k = keo, t = e.target.closest?.('[data-tab]'), c = e.target.closest?.('[data-cot]');
        hetKeo();
        if (t) moTab(+t.dataset.tab); else if (c) App.doiTrangThai(k, c.dataset.cot, doiXong(k));
      });

      await tai();
      /* Lần đầu vào mà giai đoạn đầu trống thì mở giai đoạn đầu tiên có khách */
      if (!st.daTab && !gd[st.tab][1].some(s => cot[s]?.tong)) { const i = gd.findIndex(g => g[1].some(s => cot[s]?.tong)); if (i > 0) { st.tab = i; await tai(); } }
      requestAnimationFrame(() => { if (!el.isConnected) return; cuonTab(); $$('[data-ds]', el).forEach(d => { d.scrollTop = st.cuon[d.dataset.ds] || 0; }); });
    },
  });
})();
