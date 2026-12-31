'use strict';
/* Đi đơn từ CRM: chọn hãng vận chuyển lấy ở nơi bán, gửi, theo dõi tới khi có mã vận đơn; huy hiệu hãng và nhãn đẩy đơn dùng chung */
(() => {
  /* ---------- Huy hiệu hãng: chữ viết tắt trên nền màu gợi nhớ, không dùng logo của hãng ---------- */
  const HANG = [
    [/\bj\s?(&|n|and)?\s?t\b|\bjnt\b/, 'J&T', 'jt'], [/viettel|\bvtp\b/, 'VTP', 'vtp'], [/tiet kiem|ghtk/, 'GHTK', 'ghtk'], [/giao hang nhanh|\bghn/, 'GHN', 'ghn'],
    [/vn ?post|vietnam post|buu dien|\bems\b/, 'VNP', 'vnp'], [/ninja/, 'NJV', 'njv'], [/\bbest\b/, 'BEST', 'best'], [/\bspx\b|shopee/, 'SPX', 'spx'],
  ];
  App.hinhHang = ten => {
    const t = String(ten || '').normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/gi, 'd').toLowerCase(), h = HANG.find(x => x[0].test(t));
    const tu = t.split(/[^a-z0-9]+/).filter(Boolean), chu = h ? h[1] : (tu.length > 1 ? tu.slice(0, 3).map(x => x[0]).join('') : (tu[0] || '?').slice(0, 2)).toUpperCase();
    return html`<span class="di-hinh ${h ? h[2] : 'k' + [...t].reduce((a, c) => a + c.codePointAt(0), 0) % 4}" aria-hidden="true">${chu}</span>`;
  };

  /* ---------- Nhãn nhỏ trên đơn: đơn yên ổn thì không hiện gì ---------- */
  const noi = () => App.meta.don_ngoai?.ten || 'POS';
  const nhan = (mau, chu, ly_do = '') => html`<span class="di-nhan"><span class="tt ${mau}" title="${ly_do || chu}">${chu}</span>${ly_do ? html`<small class="cat" title="${ly_do}">${ly_do}</small>` : ''}</span>`;
  const CHU_DAY = { tao: ['Đang sang', 'Chưa sang'], sua: ['Đang sửa ở', 'Chưa sửa ở'], huy: ['Đang hủy ở', 'Chưa hủy ở'] };
  App.nhanDay = d => {
    const v = App.dayBat() && d.day;
    if (!v || !['cho', 'dang', 'loi'].includes(v.tt)) return '';
    const hong = v.tt === 'loi';
    return nhan(hong ? 'xau' : 'dang', `${(CHU_DAY[v.viec] || CHU_DAY.tao)[+hong]} ${noi().split(' ')[0]}`, v.loi);
  };
  App.nhanDi = d => {
    const v = App.dayBat() && d.di;
    if (!v || v.ma_vd || d.ma_vd || d.status && d.status !== 'Chờ giao') return '';
    if (v.tt === 'loi') return nhan('xau', 'Chưa đi đơn được', v.loi);
    return ['cho', 'dang'].includes(v.tt) ? nhan('dang', 'Đang gửi hãng') : ['cho_ma', 'xong'].includes(v.tt) ? nhan('chu-y', 'Chờ mã vận đơn', v.loi) : '';
  };

  /* ---------- Cột Đẩy đơn ở màn Đơn hàng: đơn đã ở nơi bán chưa. App.dayKhai: dự án có chiều đẩy, kể cả khi đang tắt ---------- */
  App.dayKhai = () => 'day' in (App.meta.don_ngoai || {});
  const DAY = { tao: ['Đang đẩy', 'Lỗi đẩy đơn'], sua: ['Đang đẩy bản sửa', 'Lỗi đẩy bản sửa'], huy: ['Đang đẩy lệnh hủy', 'Lỗi đẩy lệnh hủy'] };
  /* Đơn có sẵn ở CRM được gắn với đơn ở nơi bán (dự án giữ đơn cũ) thì nguon vẫn trống, chỉ có ma_ngoai */
  const oNoi = d => d.nguon === App.meta.don_ngoai.ma || !d.cu && !!d.ma_ngoai;
  /* -> [mã, màu, chữ, dòng nhỏ], null khi không có gì để nói */
  App.tinhDay = d => {
    const v = d.day, sang = oNoi(d), hong = v?.tt === 'loi';
    if (d.pos?.de_so) return null;
    if (v && ['cho', 'dang', 'loi'].includes(v.tt)) return [hong ? 'loi' : 'dang', hong ? 'xau' : 'dang', (DAY[v.viec] || DAY.tao)[+hong], App.dayBat() ? v.loi : `Đứng yên, đẩy đơn đang tắt${v.loi ? '. ' + v.loi : ''}`];
    if (sang) return ['xong', 'tot', v ? `Đã sang ${noi()}` : `Có ở ${noi()}`, d.ma_ngoai ? `Mã ${d.ma_ngoai}` : ''];
    return d.cu ? null : dayTay(d) ? ['chua', 'chu-y', 'Chưa đẩy', ''] : ['crm', '', 'Chỉ có ở CRM', ''];
  };
  /* Đơn chỉ có trong CRM mà còn đẩy được; máy chủ kiểm lại đủ điều kiện */
  const dayTay = d => !oNoi(d) && !d.cu && d.loai === 'Bán' && d.status === 'Chờ giao' && !d.ma_vd && !['cho', 'dang', 'loi'].includes(d.day?.tt);
  App.dayTay = d => App.dayKhai() && dayTay(d);
  App.oDay = d => { const t = App.tinhDay(d); return t ? html`<div class="don-day-tt ${t[0]}"><span class="tt ${t[1]}">${t[2]}</span>${t[3] ? html`<small title="${t[3]}">${t[3]}</small>` : ''}</div>` : ''; };

  /* Đẩy đơn đang tắt: nói vì sao chưa làm được và ai bật. Chỉ người bật được mới thấy các nút dẫn tới đây */
  App.dayDangTat = viec => App.modal({
    tieuDe: viec, rong: 'nho',
    than: html`<p>Dự án này chưa bật đẩy đơn sang ${noi()}, nên CRM chưa ghi gì sang đó.</p><p>Bật xong thì đơn lên, sửa, hủy ở CRM tự sang ${noi()}, và gửi hãng được ngay từ đây. Nên bật lúc vắng đơn, thử một đơn trước.</p><a class="nut chinh di-lay" href="#dong-bo">Mở Đồng bộ POS</a>`,
    mo: dlg => on(dlg, 'click', 'a[href="#dong-bo"]', () => dlg.dong()),
  });
  /* Đẩy các đơn chỉ có trong CRM. xong() gọi khi có đơn đã vào hàng đợi */
  App.dayDon = async (ids, xong = App.lamMoi, nut = null) => {
    ids = [...new Set([].concat(ids))];
    if (!App.dayBat()) return void App.dayDangTat('Đẩy đơn');
    if (ids.length > 20) return void App.toast('Mỗi lượt đẩy tối đa 20 đơn', 'loi');
    if (!await App.hoi(ids.length > 1 ? `Đẩy ${fmt.so(ids.length)} đơn sang ${noi()}?` : `Đẩy đơn #${ids[0]} sang ${noi()}?`, { nut: 'Đẩy đơn', giaiThich: `CRM tra ở ${noi()} trước, thấy đơn giống thì dừng và báo, không tạo đơn trùng.` })) return;
    let r;
    if (!await App.lam(nut, async () => { r = await api.post('/api/dong-bo/dua_len', { ids }); if (!r.xong.length && ids.length === 1) throw new Error(`Đơn #${ids[0]}: ${r.bo_qua[0].vi}`); })) return;
    if (r.xong.length) App.toast(`Đang đẩy ${ids.length > 1 ? `${fmt.so(r.xong.length)} đơn` : `đơn #${ids[0]}`} sang ${noi()}`);
    if (r.bo_qua.length) App.modal({ tieuDe: 'Đơn chưa đẩy được', rong: 'nho', than: App.veBoQua(r.bo_qua) });
    if (r.xong.length) xong();
  };

  /* ---------- Hộp Đi đơn ---------- */
  const mon = t => typeof t === 'string' ? t : `${t.ten || t.ma || 'Món chưa rõ tên'}${t.con != null ? `, còn ${fmt.so(t.con)}` : ''}${t.can != null ? `, cần ${fmt.so(t.can)}` : ''}`;
  const chuaCoHang = (h, ids, xong) => {
    const dlg = App.modal({
      tieuDe: 'Đi đơn', rong: 'nho',
      than: html`<p>${h.hang.length ? `Các hãng ở ${noi()} chưa nối tài khoản nào: ${h.hang.map(x => x.ten).join(', ')}. Nối ở ${noi()} rồi lấy lại danh sách.` : `Chưa có hãng vận chuyển nào lấy từ ${noi()}.`}</p>${h.loi ? html`<div class="nhac do">${icon('canh')}<div>${h.loi}</div></div>` : ''}
        ${App.co('cd_du_lieu') ? html`<button type="button" class="nut chinh di-lay" data-lay>Lấy danh sách hãng</button>` : html`<p class="mo">Nhờ quản lý lấy danh sách hãng về.</p>`}`,
    });
    on(dlg, 'click', '[data-lay]', b => App.lam(b, async () => {
      await api.post('/api/di-don/dong_bo');
      const m = await api.get('/api/di-don/hang');
      if (!m.hang.some(x => x.tk.length)) throw new Error(m.loi || `Ở ${noi()} chưa nối tài khoản hãng nào`);
      dlg.addEventListener('close', () => App.diDon(ids, xong), { once: true }); dlg.dong();
    }));
  };
  const nhacThieu = (ds, nhieu) => !ds.length ? '' : html`<div class="nhac vang">${icon('canh')}<div><b>${nhieu ? `${fmt.so(ds.length)} đơn có món thiếu hàng` : 'Có món thiếu hàng'}</b>
    ${ds.slice(0, 5).map(x => html`<p>${nhieu ? `#${x.id}: ` : ''}${x.thieu_hang.map(mon).join('; ')}</p>`)}${ds.length > 5 ? html`<p>và ${ds.length - 5} đơn khác</p>` : ''}<p>Vẫn gửi được, nhưng nên hỏi kho trước.</p></div></div>`;

  const nhacSoHoan = (ds, nhieu) => !ds.length ? '' : html`<div class="nhac ${ds.some(x => x.so_hoan.canh_bao === 2) ? 'do' : 'vang'}">${icon('canh')}<div><b>${nhieu ? `${fmt.so(ds.length)} đơn có số từng hoàn hàng` : 'Số này từng hoàn hàng'}</b>
    ${ds.slice(0, 5).map(x => html`<p>${nhieu ? `#${x.id} ${x.ten}: ` : ''}${App.chuSoHoan(x.so_hoan)}</p>`)}${ds.length > 5 ? html`<p>và ${ds.length - 5} đơn khác</p>` : ''}<p>Vẫn gửi được, nhưng nên gọi xác nhận hoặc xin cọc trước.</p></div></div>`;

  /* App.diDon([mã đơn], xong): xong() gọi khi đóng hộp theo dõi. nut = nút vừa bấm, để khóa trong lúc hỏi máy chủ */
  App.diDon = (ids, xong = App.lamMoi, nut = null) => App.lam(nut, async () => {
    ids = [...new Set([].concat(ids))];
    const [h, p] = await Promise.all([api.get('/api/di-don/hang'), api.post('/api/di-don/xem', { ids })]), n = p.duoc.length;
    if (!n) return void App.modal({ tieuDe: 'Đi đơn', rong: 'nho', than: html`<p>${ids.length > 1 ? 'Không có đơn nào đi được.' : 'Đơn này chưa đi được.'}</p>${App.veBoQua(p.bo_qua)}` });
    const hang = h.hang.filter(x => x.tk.length), chuaNoi = h.hang.filter(x => !x.tk.length).map(x => x.ten); /* hãng chưa nối tài khoản thì không gửi được */
    if (!hang.length) return chuaCoHang(h, ids, xong);
    const daChon = [...new Set(p.duoc.map(d => d.van_chuyen).filter(Boolean))]; /* hãng sale chọn lúc lên đơn */
    const tim = id => hang.find(x => String(x.id) === String(id)), macHang = daChon.length === 1 && hang.find(x => x.ten === daChon[0]) || tim(h.mac?.hang) || (hang.length === 1 ? hang[0] : null);
    const cong = k => p.duoc.reduce((a, d) => a + (d[k] || 0), 0);
    const oTk = x => {
      if (!x || x.tk.length < 2) return ''; /* một tài khoản thì dùng luôn */
      const cu = nho.lay('di-tk-' + x.id) || (String(h.mac?.hang) === String(x.id) ? String(h.mac.tk || '') : '');
      return o(`Tài khoản ${x.ten}`, chon('di_tk', x.tk.map(t => [t.id, t.ten || t.id]), x.tk.some(t => String(t.id) === cu) ? cu : '', { rong: 'Chọn tài khoản' }), { bat: true });
    };
    App.modal({
      tieuDe: n > 1 ? 'Đi đơn' : `Đi đơn #${p.duoc[0].id}`, rong: 'di-hop', huy: 'Đóng', nut: n > 1 ? `Gửi ${fmt.so(n)} đơn` : 'Gửi đơn',
      than: html`<div class="di-so"><div><span>Đi được</span><b class="so">${fmt.so(n)} đơn</b></div><div><span>Tiền hàng</span><b class="so">${fmt.tien(cong('tong'))}</b></div><div><span>Thu hộ</span><b class="so">${fmt.tien(cong('thu_ho'))}</b></div></div>
        ${App.veBoQua(p.bo_qua)}${nhacSoHoan(p.duoc.filter(d => d.so_hoan), n > 1)}${nhacThieu(p.duoc.filter(d => d.thieu_hang?.length), n > 1)}
        <fieldset class="di-cac-hang"><legend>Hãng vận chuyển</legend>${hang.map(x => html`<label><input type="radio" name="di_hang" value="${x.id}" ${x === macHang ? 'checked' : ''}>${App.hinhHang(x.ten)}<b>${x.ten}</b></label>`)}</fieldset>${chuaNoi.length ? html`<small class="mo">Chưa nối tài khoản ở ${noi()}: ${chuaNoi.join(', ')}</small>` : ''}
        ${daChon.length > 1 ? html`<div class="nhac vang">${icon('canh')}<div>Lúc lên đơn chọn ${daChon.length} hãng khác nhau: ${daChon.join(', ')}. Muốn đúng hãng đã chọn thì gửi riêng từng hãng.</div></div>` : ''}
        <div data-tk>${oTk(macHang)}</div>
        <p class="mo di-kho">${icon('kho')}<span>Kho trừ khi hãng nhận hàng.</span></p>
        <ul class="di-ds">${p.duoc.map(d => html`<li><div><b class="cat">${d.ten}</b><small class="so">#${d.id}, ${soMang(d.sdt)}</small><small>${d.dia_chi}</small><small>${d.hang}</small>${daChon.length > 1 && d.van_chuyen ? html`<small>Đã chọn ${d.van_chuyen}</small>` : ''}${App.suaDon && App.co('don_tao') ? html`<button type="button" class="nut be di-sua" data-sua-don="${d.id}">${icon('sua')}Sửa đơn</button>` : ''}</div><div class="so di-thu"><b>${fmt.tien(d.thu_ho)}</b><small>${d.thu_ho ? 'thu hộ' : 'không thu hộ'}</small></div></li>`)}</ul>`,
      mo: dlg => {
        dlg.thuDong = dlg.dong; /* chọn hãng không phải nhập liệu, đóng thì khỏi hỏi lại */
        on(dlg, 'click', '[data-sua-don]', b => { /* sửa xong thì mở lại hộp này với số mới */
          dlg.addEventListener('close', () => App.suaDon(+b.dataset.suaDon, () => App.diDon(ids, xong)), { once: true }); dlg.dong();
        });
        on(dlg, 'change', '[name=di_hang]', i => ve($('[data-tk]', dlg), oTk(tim(i.value))));
      },
      luu: async (dl, dlg) => {
        const x = tim(dl.di_hang);
        if (!x) { $('[name=di_hang]', dlg).focus(); throw new Error('Chọn hãng vận chuyển'); }
        if (x.tk.length > 1 && !dl.di_tk) { $('[name=di_tk]', dlg).focus(); throw new Error(`Chọn tài khoản ${x.ten}`); }
        const gui = { hang: x.id, tk: x.tk.length > 1 ? x.tk.find(t => String(t.id) === dl.di_tk).id : x.tk[0].id };
        const r = await api.post('/api/di-don/gui', { ids: p.duoc.map(d => d.id), ...gui });
        if (x.tk.length > 1) nho.dat('di-tk-' + x.id, dl.di_tk);
        const bo = new Map((r.bo_qua || []).map(b => [b.id, b.vi]));
        const dong = p.duoc.map(d => ({ id: d.id, ten: d.ten, hang_ten: x.ten, ma_vd: '', loi: bo.get(d.id) || '', tt: bo.has(d.id) ? 'bo' : 'cho' }));
        const mo = () => theoDoi(dong, gui, xong, p.bo_qua);
        dlg.open ? dlg.addEventListener('close', mo, { once: true }) : mo(); /* đã đóng hộp trong lúc gửi thì vẫn phải báo kết quả */
      },
    });
  });

  /* ---------- Bảng phí: nơi bán không trả phí theo hãng nên quản lý khai ở đây. xong(ds hãng) sau khi lưu ---------- */
  App.bangPhi = (xong, nut = null) => App.lam(nut, async () => {
    const { hang } = await api.get('/api/di-don/phi');
    const dong = g => html`<div class="di-phi"><input data-p="ten" maxlength="60" value="${g?.ten || ''}" placeholder="Tiêu chuẩn" aria-label="Tên dịch vụ" autocomplete="off"><input data-p="phi" class="o-tien so" inputmode="numeric" value="${g ? fmt.so(g.phi) : ''}" placeholder="30.000" aria-label="Phí giao" autocomplete="off"><input data-p="mien_tu" class="o-tien so" inputmode="numeric" value="${g?.mien_tu ? fmt.so(g.mien_tu) : ''}" placeholder="Không" aria-label="Miễn phí khi tiền hàng từ" autocomplete="off"><button type="button" class="nut-icon" data-bo-phi aria-label="Bỏ dòng này">${icon('dong')}</button></div>`;
    App.modal({
      tieuDe: 'Bảng phí vận chuyển', rong: 'di-hop', nut: hang.length ? 'Lưu bảng phí' : undefined,
      than: hang.length ? html`<p class="mo">Phí thu của khách, tự điền khi sale chọn hãng lúc lên đơn.</p>${hang.map(h => html`<section class="di-phi-hang" data-phi-hang="${h.id}"><h3>${App.hinhHang(h.ten)} ${h.ten}</h3>${h.so_don ? html`<small class="mo">Hãng đang thu của shop trung bình ${fmt.tien(h.phi_tb)} mỗi đơn, tính trên ${fmt.so(h.so_don)} đơn</small>` : ''}
        <div class="di-phi di-phi-dau" aria-hidden="true"><small>Dịch vụ</small><small>Phí giao</small><small>Miễn phí từ</small></div><div data-ds-phi>${h.goi.length ? h.goi.map(dong) : dong()}</div><button type="button" class="nut be" data-them-phi>${icon('them')}Thêm dịch vụ</button></section>`)}`
        : html`<p>Chưa có hãng nào đang nối ở ${noi()}. Nối hãng ở đó rồi lấy lại danh sách hãng trong hộp Đi đơn.</p>`,
      mo: dlg => {
        on(dlg, 'click', '[data-them-phi]', b => { const ds = b.previousElementSibling; ds.insertAdjacentHTML('beforeend', String(dong())); $('input', ds.lastElementChild).focus(); });
        on(dlg, 'click', '[data-bo-phi]', b => { const d = b.closest('.di-phi'); d.parentElement.children.length > 1 ? d.remove() : $$('input', d).forEach(i => { i.value = ''; }); });
      },
      luu: async (_, dlg) => {
        const bang = Object.fromEntries($$('[data-phi-hang]', dlg).map(s => [s.dataset.phiHang, $$('[data-ds-phi] .di-phi', s).map(d => Object.fromEntries($$('[data-p]', d).map(i => [i.dataset.p, i.value.trim() && i.dataset.p !== 'ten' ? Number(i.value.replace(/\D/g, '')) : i.value.trim()]))).filter(g => g.ten || g.phi !== '' || g.mien_tu !== '')]));
        const r = await api.post('/api/di-don/phi', { bang });
        App.toast('Đã lưu bảng phí'); xong?.(r.hang);
      },
    });
  });

  /* ---------- Theo dõi: chỉ báo xong khi đã có mã vận đơn ---------- */
  const DUNG = ['xong', 'loi', 'bo'], HONG = ['loi', 'bo'];
  const NHAN = { cho: ['dang', 'Đang chờ gửi'], dang: ['dang', 'Đang gửi hãng'], cho_ma: ['chu-y', 'Chờ mã vận đơn'], xong: ['tot', 'Đã có mã'], loi: ['xau', 'Chưa đi được'], bo: ['xau', 'Chưa gửi'] };
  const TOI_DA = 5 * 60000; /* hỏi máy chủ tối đa ngần này, sau đó để máy chủ tự làm tiếp */
  App.xemDi = (ds, xong = App.lamMoi) => theoDoi(ds.map(d => ({ id: d.id, ten: d.name || d.receiver, hang_ten: d.di.hang_ten, ma_vd: d.di.ma_vd || '', loi: d.di.loi || '', tt: d.di.tt })), null, xong);

  /* dong: [{id, ten, hang_ten, tt, ma_vd, loi}]. gui = {hang, tk} vừa dùng, để thử lại đúng hãng đó. boQua: đơn đã loại ở bước xem trước, nhắc lại kèm lý do */
  function theoDoi(dong, gui, xong, boQua = []) {
    let hen = 0, luot = 0, dau = Date.now(), lan = 0, mang = '', cu = '', mo = true, lau = false, sangHop = false;
    const con = () => dong.filter(d => !DUNG.includes(d.tt)), hong = () => dong.filter(d => HONG.includes(d.tt));
    const nhanTin = r => {
      const d = dong.find(x => x.id === r.id);
      if (!d || d.tt === 'bo' && r.tt === 'loi') return;
      Object.assign(d, { tt: r.tt === 'xong' && !r.ma_vd ? 'cho_ma' : r.tt, ma_vd: r.ma_vd || '', loi: r.loi || '', hang_ten: r.hang_ten || d.hang_ten });
    };
    const tom = () => `${dong.filter(d => d.tt === 'xong').length} trong ${dong.length} đơn đã có mã vận đơn${hong().length ? `, ${hong().length} đơn chưa đi được` : ''}`;
    const dlg = App.modal({ tieuDe: 'Theo dõi đi đơn', rong: 'di-hop', than: html`<p class="di-tom" role="status"></p><p class="mo" data-nhac></p>${App.veBoQua(boQua)}<ul class="di-ds"></ul>` });
    const chan = document.createElement('footer'); $('form', dlg).append(chan);
    const ve1 = () => {
      const k = JSON.stringify([dong, mang, lau]);
      if (!mo || k === cu) return;
      cu = k;
      const c = con().length;
      $('.di-tom', dlg).textContent = tom();
      $('[data-nhac]', dlg).textContent = mang ? `${mang}. Đang hỏi lại, đơn đã gửi vẫn chạy.` : lau ? 'Hãng trả mã chậm. Máy chủ vẫn theo dõi, có mã thì tự hiện ở bảng đơn.' : c ? 'Đóng hộp này thì việc vẫn chạy.' : 'Kho trừ khi hãng nhận hàng.';
      ve($('.di-ds', dlg), dong.map(d => html`<li>${App.hinhHang(d.hang_ten)}<div><b class="cat">${d.ten}</b><small class="so">#${d.id}, ${d.hang_ten}</small>${d.ma_vd ? html`<button type="button" class="di-ma so" data-chep="${d.ma_vd}" title="Chép mã vận đơn">${d.ma_vd}${icon('chep')}</button>` : ''}${d.loi && d.tt !== 'xong' ? html`<small class="${HONG.includes(d.tt) ? 'qua-han' : ''}">${d.loi}</small>` : ''}</div>
        <div class="di-tt"><span class="tt ${NHAN[d.tt]?.[0] || 'dang'}">${NHAN[d.tt]?.[1] || 'Đang gửi hãng'}</span>${HONG.includes(d.tt) ? html`<button type="button" class="nut be" data-lai="${d.id}">Thử lại</button>` : ''}</div></li>`));
      ve(chan, html`${hong().length && gui ? html`<button type="button" class="nut" data-hang-khac>Chọn hãng khác</button>` : ''}${dong.some(d => d.tt === 'cho_ma') ? html`<button type="button" class="nut" data-kiem>Kiểm tra lại</button>` : ''}<button type="button" class="nut ${c ? '' : 'chinh'}" data-dong>Đóng</button>`);
    };
    /* Lần đầu hỏi cả đơn bị bỏ qua: có thể lần bấm trước đã gửi rồi mà mạng chậm nên chưa kịp báo */
    const hoi = async () => {
      const l = ++luot, can = dong.filter(d => !DUNG.includes(d.tt) || d.tt === 'bo' && !lan).map(d => d.id);
      clearTimeout(hen);
      try {
        for (let i = 0; i < can.length; i += 100) {
          const r = await api.get('/api/di-don/tt', { ids: can.slice(i, i + 100).join(',') });
          if (l !== luot) return;
          r.ds.forEach(nhanTin);
        }
        mang = '';
      } catch (e) { if (l !== luot || e.ma === 401 || App.choDangNhap) return; mang = e.message; }
      lan++; lau = con().length > 0 && Date.now() - dau > TOI_DA; ve1();
      if (con().length && !lau) hen = setTimeout(hoi, lan < 10 ? 2000 : 5000);
      else if (!mo) {
        App.toast(`Đi đơn: ${tom()}`, hong().length ? 'loi' : 'ok', { nut: hong().length ? [['Xem', () => theoDoi(dong, gui, xong, boQua)]] : [], lau: 6000 });
        if (App.hien === 'don' && !$('dialog[open]') && !$('.trang-don.dang-chon')) App.lamMoi(); /* bảng đang hiện tình trạng lúc đóng hộp */
      }
    };
    const chayLai = () => { dau = Date.now(); lan = Math.min(lan, 1); return hoi(); };
    const chonLai = ids => { sangHop = true; dlg.addEventListener('close', () => App.diDon(ids, xong), { once: true }); dlg.dong(); };
    on(dlg, 'click', '[data-chep]', b => App.chep(b.dataset.chep, 'Đã chép mã vận đơn'));
    on(dlg, 'click', '[data-hang-khac]', () => chonLai(hong().map(d => d.id)));
    on(dlg, 'click', '[data-lai]', b => {
      const d = dong.find(x => x.id === +b.dataset.lai);
      if (!gui) return chonLai([d.id]);
      App.lam(b, async () => {
        const r = await api.post('/api/di-don/gui', { ids: [d.id], ...gui }), bo = r.bo_qua?.find(x => x.id === d.id);
        if (bo) { d.loi = bo.vi; ve1(); throw new Error(`Đơn #${d.id}: ${bo.vi}`); }
        Object.assign(d, { tt: 'cho', loi: '', ma_vd: '' }); ve1(); chayLai();
      });
    });
    on(dlg, 'click', '[data-kiem]', b => App.lam(b, async () => { await api.post('/api/di-don/kiem', { ids: dong.filter(d => d.tt === 'cho_ma').map(d => d.id) }); await chayLai(); }));
    dlg.addEventListener('close', () => { mo = false; if (!sangHop) xong(); });
    ve1(); hoi();
    return dlg;
  }
})();
