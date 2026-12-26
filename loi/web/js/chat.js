'use strict';
/* Tin nhắn khách: hội thoại Pancake, khách tiềm năng, AI đọc tin, đơn soạn sẵn. Máy chủ ở crm/api_chat.py.
   Máy tính ba cột: danh sách, tin nhắn, việc cần làm. Điện thoại: danh sách, chạm vào thì mở cả màn */
(() => {
  const G = '/api/chat', NHIP = 30000, MAN = 'tin-nhan';
  const LAU = ms => ({ signal: AbortSignal.timeout(ms) });
  const LOC = [['can', 'Cần làm'], ['nong', 'Nóng'], ['cho', 'Chờ trả lời'], ['so', 'Có số'], ['im', 'Im lâu'], ['don', 'Đã có đơn'], ['het', 'Tất cả']];
  const TRONG = { can: ['Không còn khách nào cần làm', 'Khách hỏi mua mà chưa có đơn sẽ hiện ở đây.'], nong: ['Chưa có khách nóng', 'Khách để lại số, muốn chốt sẽ hiện ở đây.'], cho: ['Đã trả lời hết', 'Không khách nào đang chờ.'],
    so: ['Chưa có khách nào để lại số', 'Khách có số mà chưa lên đơn sẽ hiện ở đây.'], im: ['Không có khách nào im lâu', 'Khách quan tâm nhưng ngừng nhắn gần một ngày sẽ hiện ở đây.'], don: ['Chưa có hội thoại nào thành đơn', ''], het: ['Chưa có hội thoại nào', ''] };
  const MUC = { nong: ['Nóng', 'nong'], am: ['Quan tâm', 'am'] };
  const phut = s => Math.max(0, Math.floor((Date.now() - Date.parse(s)) / 60000));
  const lau = p => p < 60 ? `${p} phút` : p < 1440 ? `${Math.floor(p / 60)} giờ` : `${Math.floor(p / 1440)} ngày`;
  const luc = s => !s ? '' : s.slice(0, 10) === homNay() || phut(s) < 720 ? s.slice(11, 16) : s.slice(0, 10) === congNgay(homNay(), -1) ? 'Hôm qua' : fmt.ngayNgan(s);
  const nhanMuc = m => MUC[m] ? html`<span class="tnk-muc ${MUC[m][1]}">${MUC[m][0]}</span>` : '';
  const anToan = u => /^https:\/\//.test(u || '') ? u : '';
  const ghi = () => App.co('ghi');

  /* ---------- Danh sách ---------- */
  const dongDS = (h, dang) => html`<button type="button" class="tnk-dong" data-hoi="${h.id}" aria-current="${String(h.id === dang)}">${chuDau(h.ten || 'Khách')}<span class="tnk-giua">
    <span class="tnk-dau"><b class="cat">${h.ten || 'Khách chưa rõ tên'}</b><time class="so">${luc(h.khach_luc)}</time></span><span class="tnk-trich">${h.tom_tat || h.trich || 'Ảnh hoặc nhãn dán'}</span>
    <span class="tnk-nhan">${h.co_don ? html`<span class="tnk-muc don">Đã có đơn</span>` : nhanMuc(h.muc)}${h.cho_tu && h.mo && h.loai === 'INBOX' ? html`<span class="tnk-cho ${phut(h.cho_tu) >= 15 ? 'lau' : ''}">Chờ ${lau(phut(h.cho_tu))}</span>` : ''}${h.loai !== 'INBOX' ? html`<span>Bình luận</span>` : ''}
      ${h.co_don ? '' : h.dau.filter(t => t !== 'Từ quảng cáo').slice(0, 2).map(t => html`<span>${t}</span>`)}${App.co('xem_het') && h.nguoi ? html`<span class="tnk-nguoi cat">${App.tenNV(h.nguoi)}</span>` : ''}</span></span></button>`;

  /* ---------- Tin nhắn ---------- */
  const oTin = (m, chung) => html`<div class="tnk-tin ${m.ben} ${chung.has(m.id) ? 'chung' : ''}" data-tin="${m.id}">${m.chu ? html`<p>${m.chu}</p>` : ''}${m.dinh.map(([loai, u, chu]) => anToan(u) ? html`<a class="tnk-dinh" href="${u}" target="_blank" rel="noopener noreferrer">${icon('ra')}${loai}${chu ? `: ${chu}` : ''}</a>` : html`<span class="tnk-dinh">${loai}${chu ? `: ${chu}` : ''}</span>`)}
    ${!m.chu && !m.dinh.length ? html`<p class="mo">Tin không có chữ</p>` : ''}<small class="so">${m.luc.slice(11, 16)}${m.ben === 'may' ? ' · Tự động' : m.ben === 'shop' && m.ten ? ` · ${m.ten}` : ''}</small></div>`;
  const cacTin = d => {
    const chung = new Set(d.ai?.kq?.tin_chung || []); let ngay = '';
    return d.tin.length ? d.tin.map(m => { const n = m.luc.slice(0, 10), dau = n !== ngay ? html`<div class="tnk-ngay"><span>${n === homNay() ? 'Hôm nay' : n === congNgay(homNay(), -1) ? 'Hôm qua' : fmt.ngay(n)}</span></div>` : ''; ngay = n; return html`${dau}${oTin(m, chung)}`; })
      : trong('Chưa tải được tin nhắn', 'CRM đang lấy từ Pancake, chờ ít phút.');
  };

  /* ---------- Việc cần làm: AI, đơn soạn sẵn, khách ---------- */
  const nguoiNhan = d => { const t = App.tachTin(d.nhap.tin_giao); return { sdt: d.nhap.sdt || t.so, ten: t.ten || d.khach?.ten || d.ten || '', dia_chi: t.dia_chi, xung_ho: t.xung_ho }; };
  const khoiAI = d => {
    const a = d.ai, k = a?.kq;
    if (!k) return html`<section class="tnk-khoi tnk-ai"><h3>Khách muốn gì</h3>${d.dau.length ? html`<div class="tnk-dauhieu">${d.dau.map(t => html`<span>${t}</span>`)}</div>` : html`<p class="mo">Khách chưa hỏi gì về hàng</p>`}
      ${a?.loi ? html`<p class="mo">${a.loi}</p>` : ''}${d.ai_bat && ghi() ? html`<button type="button" class="nut be" data-doc-ai>AI đọc tin này</button>` : ''}</section>`;
    return html`<section class="tnk-khoi tnk-ai"><h3>Khách muốn gì ${nhanMuc(k.muc)}</h3><p>${k.tom_tat}</p>
      ${k.ban_khoan ? html`<p class="tnk-ngai"><b>Còn ngại:</b> ${k.ban_khoan}</p>` : ''}
      ${k.goi_y ? html`<div class="tnk-goi-y"><small>Gợi ý trả lời</small><p>${k.goi_y}</p><button type="button" class="nut be" data-chep-goi-y>${icon('chep')}Chép</button></div>` : ''}
      <div class="tnk-chan-ai"><small class="mo">AI đọc lúc ${luc(a.luc)}${a.cu ? ', khách đã nhắn thêm' : ''}</small>${d.ai_bat && a.cu && ghi() ? html`<button type="button" class="nut be phu" data-doc-ai>Đọc lại</button>` : ''}</div></section>`;
  };
  const khoiDon = d => {
    if (d.co_don) return '';
    const n = nguoiNhan(d), thieuAI = d.ai?.kq?.thieu || [], mon = d.nhap.mon, coMa = mon.filter(m => m.ma);
    const thieu = [...new Set([...mon.filter(m => m.ma).flatMap(m => { const s = App.meta.san_pham.find(x => x.ma === m.ma); return [!m.mau_sac && s?.mau_sac.length > 1 && 'Màu', !m.size && s?.size.length > 1 && 'Size'].filter(Boolean); }), !mon.length && 'Món khách lấy', !n.sdt && 'Số điện thoại', !n.dia_chi && 'Địa chỉ',
      ...thieuAI.filter(t => !/màu|size|điện thoại|sđt|địa chỉ|món|mẫu|sản phẩm|mã/i.test(t)).map(t => t[0].toUpperCase() + t.slice(1))].filter(Boolean))];
    return html`<section class="tnk-khoi tnk-nhap"><h3>${d.ai?.kq ? 'Đơn soạn sẵn' : 'Đơn nháp'}</h3>
      ${mon.map(m => html`<div class="tnk-mon">${m.ma ? anhSP(m.ma) : html`<span class="tnk-chua">?</span>`}<span><b>${m.ma ? App.meta.san_pham.find(s => s.ma === m.ma)?.ten || m.ma : m.mo_ta || 'Món chưa rõ mã'}</b><small>${[m.mau_sac, m.size && `size ${m.size}`].filter(Boolean).join(', ') || (m.ma ? 'Chưa rõ màu, size' : 'Tìm mã khi lên đơn')}</small></span><span class="so">x${m.so_luong}</span></div>`)}
      <dl class="tnk-nhan-hang">${n.sdt ? html`<div><dt>Người nhận</dt><dd>${n.ten}<br><span class="so">${fmt.sdt(n.sdt)}</span></dd></div>` : ''}${n.dia_chi ? html`<div><dt>Địa chỉ</dt><dd>${n.dia_chi}</dd></div>` : ''}${d.ai?.kq?.gia_bao ? html`<div><dt>Đã báo giá</dt><dd class="so">${fmt.tien(d.ai.kq.gia_bao)}</dd></div>` : ''}</dl>
      ${thieu.length ? html`<p class="tnk-thieu"><b>Còn thiếu:</b> ${thieu.join(', ')}</p>` : html`<p class="tnk-du">${icon('xong')}Đủ thông tin, xem lại rồi lên đơn</p>`}
      <div class="nhom-nut">${App.lenDon() ? html`<button type="button" class="nut chinh" data-len-don>${icon('don')}Lên đơn</button>` : ''}${coMa.length || n.sdt ? html`<button type="button" class="nut ${App.lenDon() ? '' : 'chinh'}" data-chep-don>${icon('chep')}Chép đơn</button>` : ''}</div>
      ${!App.lenDon() && App.co('don_tao') && App.meta.don_ngoai ? html`<small class="mo">CRM chưa bật đẩy đơn sang ${App.meta.don_ngoai.ten}. Chép đơn rồi dán vào ${App.meta.don_ngoai.ten}.</small>` : ''}</section>`;
  };
  const khoiKhach = d => !d.khach && !d.don.length && !d.the.length ? '' : html`<section class="tnk-khoi"><h3>Khách này</h3>
    ${d.khach ? html`<div class="tnk-kh"><span><b>${d.khach.ten}</b>${nhanTT(d.khach.tt)}</span>${d.khach.mo && App.co(...(App.meta.man_khach || ['khach'])) ? html`<button type="button" class="nut be" data-ho-so="${d.khach.id}">Hồ sơ</button>` : ''}</div>` : ''}
    ${d.don.map(x => html`<div class="tnk-don"><span class="so">${fmt.ngayNgan(x.created)}</span>${nhanTT(x.status)}<b class="so">${fmt.tien(x.total)}</b></div>`)}
    ${d.the.length ? html`<div class="tnk-dauhieu">${d.the.map(t => html`<span>${t}</span>`)}</div>` : ''}</section>`;

  const chuDon = d => {
    const n = nguoiNhan(d), sp = ma => App.meta.san_pham.find(s => s.ma === ma);
    return [n.ten, n.sdt, n.dia_chi, ...d.nhap.mon.map(m => `${m.ma ? `${m.ma} ${sp(m.ma)?.ten || ''}`.trim() : m.mo_ta}${m.mau_sac ? `, màu ${m.mau_sac}` : ''}${m.size ? `, size ${m.size}` : ''} x${m.so_luong}`), d.ai?.kq?.gia_bao ? `Đã báo khách ${fmt.tien(d.ai.kq.gia_bao)}` : ''].filter(Boolean).join('\n');
  };

  const veMot = (d, trongHop) => html`<div class="tnk-chat"><header class="tnk-dau-chat">${trongHop ? '' : chuDau(d.ten || 'Khách')}<div class="tnk-ten">${trongHop ? '' : html`<b class="cat">${d.ten || 'Khách chưa rõ tên'}</b>`}<small class="cat">${d.page}${d.qc ? ', từ quảng cáo' : ''}${d.nguoi ? `, ${App.tenNV(d.nguoi)} phụ trách` : ', chưa ai nhận'}</small></div>
      <div class="tnk-nut">${d.sdt ? html`<a class="nut be so" href="tel:${d.sdt}">${icon('goi')}<span class="tnk-dai">${fmt.sdt(d.sdt)}</span><span class="tnk-ngan">Gọi</span></a>` : ''}<a class="nut be" href="${d.lien_ket}" target="_blank" rel="noopener noreferrer"><span class="tnk-dai">Mở</span> Pancake</a>
      ${!ghi() ? '' : html`${d.nhan === App.me.id ? html`<button type="button" class="nut be" data-nhan="0">Trả lại</button>` : d.nguoi === App.me.id ? '' : html`<button type="button" class="nut be" data-nhan="1">Nhận <span class="tnk-dai">khách</span></button>`}<button type="button" class="nut be" data-xong="${d.mo ? 1 : 0}">${d.mo ? html`${icon('xong')}Xong` : 'Mở lại'}</button>`}</div></header>
      <div class="tnk-tins" tabindex="0" aria-label="Tin nhắn">${cacTin(d)}</div></div>
    <aside class="tnk-viec">${khoiAI(d)}${khoiDon(d)}${khoiKhach(d)}</aside>`;

  /* Gắn các nút của một hội thoại. lay() trả hội thoại đang xem, doi() tải lại */
  const ganNut = (host, lay, doi) => {
    on(host, 'click', '[data-nhan]', b => App.lam(b, async () => { await api.post(G + '/nhan', { id: lay().id, bo: b.dataset.nhan === '0' }); await doi(); }, b.dataset.nhan === '1' ? 'Đã nhận khách' : 'Đã trả lại'));
    on(host, 'click', '[data-xong]', b => App.lam(b, async () => { await api.post(G + '/xong', { id: lay().id, mo: b.dataset.xong === '0' }); await doi(); }, b.dataset.xong === '1' ? 'Đã xong. Khách nhắn tiếp thì tự hiện lại' : 'Đã mở lại'));
    on(host, 'click', '[data-doc-ai]', b => App.lam(b, async () => { b.textContent = 'AI đang đọc...'; try { await api.post(G + '/doc_ai', { id: lay().id }, LAU(90000)); } finally { await doi(); } }));
    on(host, 'click', '[data-chep-goi-y]', () => App.chep(lay().ai.kq.goi_y, 'Đã chép, dán vào Pancake để gửi khách'));
    on(host, 'click', '[data-chep-don]', () => App.chep(chuDon(lay()), 'Đã chép đơn'));
    on(host, 'click', '[data-ho-so]', b => App.moKhach(+b.dataset.hoSo));
    on(host, 'click', '[data-len-don]', b => { const d = lay(); App.lam(b, () => App.taoDon(null, doi, undefined, { ...nguoiNhan(d), chat_id: d.id, dong: d.nhap.mon.filter(m => m.ma) })); });
  };
  const xuongCuoi = host => { const t = $('.tnk-tins', host); if (t) t.scrollTop = t.scrollHeight; };

  /* ---------- Màn ---------- */
  App.page(MAN, {
    ten: 'Tin nhắn khách', tenMenu: 'Tin nhắn', icon: 'chat', nhom: 'Hằng ngày',
    get quyen() { return App.meta?.du_an?.ket_noi?.chat ? [MAN] : []; },
    async render(el, q) {
      const S = { loc: LOC.some(l => l[0] === q.loc) ? q.loc : 'can', page: q.page || '', q: q.q || '', toi: q.toi === '1' ? '1' : '', trang: +q.trang || 1, moi_trang: soDong(), id: q.id || '' };
      let d = await api.get(G, { loc: S.loc, page: S.page, q: S.q, toi: S.toi, trang: S.trang, moi_trang: S.moi_trang }), x = null, hop = null, luot = 0, luotX = 0;
      const nhoURL = () => { const p = Object.fromEntries(Object.entries({ loc: S.loc === 'can' ? '' : S.loc, page: S.page, q: S.q, toi: S.toi, trang: S.trang > 1 ? S.trang : '', id: dienThoai() ? '' : S.id }).filter(e => e[1])); history.replaceState(null, '', '#' + MAN + (Object.keys(p).length ? '?' + new URLSearchParams(p) : '')); };
      ve(el, html`<div class="tnk"><div class="dau"><div><h1>Tin nhắn khách</h1></div><div class="nhom-nut"><button type="button" class="nut" data-bao-may></button>${App.co('cd_du_lieu') ? html`<button type="button" class="nut" data-cai>${icon('caidat')}Cài đặt</button>` : ''}</div></div>
        <div data-nhac></div>
        <div class="tnk-loc"><div class="tab" role="group" aria-label="Lọc hội thoại">${LOC.map(([k, t]) => html`<button type="button" data-loc="${k}">${t}${k === 'het' ? '' : html` <span class="so" data-so="${k}"></span>`}</button>`)}</div>
          <input type="search" data-tim placeholder="Tìm tên, số điện thoại" aria-label="Tìm hội thoại" value="${S.q}"><select data-page aria-label="Page"></select>${App.co('xem_het') || App.co('nhan_khach') ? html`<label class="kiem"><input type="checkbox" data-toi ${S.toi ? 'checked' : ''}>Khách của tôi</label>` : ''}</div>
        <div class="tnk-ba"><div class="tnk-ds" data-ds></div><div class="tnk-mot" data-mot></div></div></div>`);
      const oDs = $('[data-ds]', el), oMot = $('[data-mot]', el);

      const veDs = () => {
        const t = d.tt;
        for (const b of $$('[data-loc]', el)) b.setAttribute('aria-pressed', String(b.dataset.loc === S.loc));
        for (const s of $$('[data-so]', el)) s.textContent = d.dem[s.dataset.so] ? fmt.so(d.dem[s.dataset.so]) : '';
        const sp = $('[data-page]', el); ve(sp, html`<option value="">Mọi Page</option>${d.page.map(p => html`<option value="${p.id}" ${p.id === S.page ? 'selected' : ''}>${p.ten}</option>`)}`); sp.hidden = d.page.length < 2;
        ve($('[data-nhac]', el), html`${t.loi.map(l => html`<p class="nhac do" role="alert">${icon('canh')}<span>${l}</span></p>`)}${t.ai_dung ? html`<p class="nhac vang">${icon('canh')}<span>AI đọc tin đã dừng. ${t.ai_dung}</span></p>` : ''}${t.co_page && !t.bat ? html`<p class="nhac vang">${icon('canh')}<span>Đang tắt lấy tin từ Pancake, danh sách không cập nhật.</span></p>` : ''}${t.con > 20 ? html`<p class="nhac">${icon('dong_ho')}<span>Đang tải tin nhắn, còn ${fmt.so(t.con)} hội thoại.</span></p>` : ''}`);
        const cuon = $('.tnk-cuon', oDs)?.scrollTop || 0;
        ve(oDs, html`${d.tong > 0 ? phanTrang({ tong: d.tong, trang: d.trang, moi: S.moi_trang }) : ''}<div class="tnk-cuon">${d.ds.length ? d.ds.map(h => dongDS(h, S.id))
          : !t.co_page ? trong('Chưa nối Pancake', App.co('cd_du_lieu') ? 'Dán khóa của từng Page để tin nhắn khách chạy về đây.' : 'Nhờ quản lý nối Pancake ở nút Cài đặt của màn này.', App.co('cd_du_lieu') ? html`<button type="button" class="nut chinh" data-cai>Nối Pancake</button>` : '')
            : S.q ? trong('Không có hội thoại nào khớp', 'Thử tìm ở mục Tất cả.') : trong(...TRONG[S.loc])}</div>`);
        $('.tnk-cuon', oDs).scrollTop = cuon;
        veBaoMay(el);
      };
      const veX = giu => {
        const host = hop ? $('.tnk-hop', hop) : dienThoai() ? null : oMot; if (!host) return;
        const cu = $('.tnk-tins', host), y = cu && giu ? cu.scrollTop : null, sat = cu && cu.scrollHeight - cu.scrollTop - cu.clientHeight < 60;
        ve(host, x ? veMot(x, !!hop) : html`<div class="tnk-chua-chon">${d.ds.length ? trong('Chọn một khách để xem', '') : ''}</div>`);
        if (x) y == null || sat ? xuongCuoi(host) : $('.tnk-tins', host).scrollTop = y;
      };
      const taiX = async giu => {
        const l = ++luotX; if (!S.id) { x = null; return veX(); }
        try { const m = await api.get(G + '/xem', { id: S.id }); if (l !== luotX) return; x = m; veX(giu); }
        catch (e) { if (l !== luotX || giu) return; x = null; S.id = ''; veX(); App.toast(e.message, 'loi'); }
      };
      const tai = async () => {
        const l = ++luot, m = await api.get(G, { loc: S.loc, page: S.page, q: S.q, toi: S.toi, trang: S.trang, moi_trang: S.moi_trang });
        if (l !== luot) return; d = m; S.trang = d.trang; veDs(); nhoURL();
      };
      const doiLoc = v => { Object.assign(S, v, { trang: v.trang || 1 }); return App.nap(oDs, tai).then(() => { if (!dienThoai() && !d.ds.some(h => h.id === S.id)) { S.id = d.ds[0]?.id || ''; veDs(); taiX(); } }).catch(e => App.toast(e.message, 'loi')); };
      const sau = async () => { await Promise.all([tai(), taiX(true)]); hoiBao(); };

      on(el, 'click', '[data-loc]', b => doiLoc({ loc: b.dataset.loc }));
      on(el, 'click', '.phan-trang [data-trang]', b => doiLoc({ trang: +b.dataset.trang }));
      on(el, 'change', '.phan-trang [name=moi]', s => doiLoc({ moi_trang: +s.value }));
      on(el, 'change', '[data-page]', s => doiLoc({ page: s.value }));
      on(el, 'change', '[data-toi]', s => doiLoc({ toi: s.checked ? '1' : '' }));
      $('[data-tim]', el).addEventListener('input', tre(e => doiLoc({ q: e.target.value.trim() }), 350));
      on(el, 'click', '[data-cai]', () => moCai(() => tai().catch(() => { })));
      on(el, 'click', '[data-bao-may]', batBaoMay);
      const moHop = async () => {
        await taiX(); if (!x) return;
        hop = App.modal({ tieuDe: x.ten || 'Khách chưa rõ tên', keo: true, rong: 'tnk-keo', than: html`<div class="tnk-hop"></div>`, mo: g => { hop = g; ganNut($('.tnk-hop', g), () => x, sau); } });
        hop.addEventListener('close', () => { hop = null; S.id = ''; veDs(); }); veX();
      };
      on(oDs, 'click', '[data-hoi]', b => {
        S.id = b.dataset.hoi; $$('[data-hoi]', oDs).forEach(e => e.setAttribute('aria-current', String(e === b)));
        if (dienThoai()) return App.lam(b, moHop);
        nhoURL(); App.nap(oMot, taiX);
      });
      ganNut(oMot, () => x, sau);

      if (!S.id && !dienThoai()) S.id = d.ds[0]?.id || '';
      veDs(); veX();
      if (S.id && dienThoai()) setTimeout(moHop); else if (S.id) await taiX();
      setTimeout(() => xuongCuoi(oMot)); /* màn được gắn vào trang sau khi vẽ xong */
      /* Đang mở màn thì tự lấy tin mới, không giật chỗ đang đọc */
      const nhip = setInterval(() => {
        if (!el.isConnected) return clearInterval(nhip);
        if (document.hidden || $$('dialog[open]').some(g => g !== hop) || el.contains(document.activeElement) && document.activeElement.matches('input, select')) return;
        const moc = x && d.ds.find(h => h.id === x.id)?.khach_luc;
        tai().then(() => { if (S.id && (d.ds.find(h => h.id === S.id)?.khach_luc !== moc || phut(x?.khach_luc || '2020-01-01') < 60)) taiX(true); }).catch(() => { });
      }, NHIP);
      if (App.chatCuoi) api.post(G + '/da_xem', { den: App.chatCuoi }).catch(() => { });
    },
  });

  /* ---------- Báo khách tiềm năng ở mọi màn ---------- */
  let daBao = 0, lanDau = true;
  const veBaoMay = (goc = document) => { for (const b of $$('[data-bao-may]', goc)) { const bat = nho.lay('chat-bao') === '1' && window.Notification?.permission === 'granted'; b.hidden = !window.Notification || dienThoai(); b.setAttribute('aria-pressed', String(bat)); ve(b, html`${icon(bat ? 'xong' : 'canh')}${bat ? 'Đang báo ra máy' : 'Báo ra máy'}`); b.title = 'Hiện thông báo của trình duyệt khi có khách tiềm năng, kể cả lúc đang mở trang khác'; } };
  const batBaoMay = async () => {
    if (nho.lay('chat-bao') === '1' && Notification.permission === 'granted') { nho.dat('chat-bao', '0'); veBaoMay(); return App.toast('Đã tắt báo ra máy'); }
    const p = await Notification.requestPermission(); nho.dat('chat-bao', p === 'granted' ? '1' : '0'); veBaoMay();
    App.toast(p === 'granted' ? 'Có khách tiềm năng là máy báo ngay' : 'Trình duyệt đang chặn thông báo. Mở khóa ở biểu tượng cạnh địa chỉ trang', p === 'granted' ? 'ok' : 'loi');
  };
  const hoiBao = async () => {
    if (!App.me || !App.pages[MAN] || !App.duocVao(MAN) || App.choDangNhap) return;
    let r; try { r = await api._goi(G + '/dem'); } catch { return; }
    for (const b of $$(`[data-dem="${MAN}"]`)) { b.textContent = r.can || ''; b.title = r.can ? `${r.can} khách cần làm` : ''; b.classList.toggle('do', r.nong > 0); }
    const moi = r.bao.filter(b => b.id > daBao); App.chatCuoi = r.cuoi; daBao = Math.max(daBao, r.cuoi);
    const dau = lanDau; lanDau = false;
    if (!moi.length || App.hien === MAN && dau) return;
    /* Một khách nhiều lời báo thì chỉ nói lời mới nhất */
    const khach = [...new Map([...moi].reverse().map(b => [b.hoi_id, b])).values()], b = khach.at(-1), mo = () => { App.diToi(MAN, khach.length === 1 ? { id: b.hoi_id } : {}); };
    if (nho.lay('chat-bao') === '1' && window.Notification?.permission === 'granted' && document.hidden) {
      try { const n = new Notification(khach.length === 1 ? `Có khách ${b.cau}` : `${khach.length} khách tiềm năng cần làm`, { tag: 'chat-' + document.documentElement.dataset.ma, icon: '/img/bieu-tuong-trang.png' }); n.onclick = () => { window.focus(); mo(); n.close(); }; } catch { /* điện thoại không cho mở kiểu này */ }
    }
    if (App.hien !== MAN && !$('dialog[open]')) App.toast(khach.length === 1 ? `${b.ten || 'Khách'} ${b.cau}` : `${khach.length} khách tiềm năng cần làm`, 'ok', { lau: 9000, nut: [['Xem', mo]] });
  };
  setInterval(hoiBao, NHIP); App.hoiChat = hoiBao;

  /* ---------- Cài đặt ---------- */
  const moCai = async xong => {
    let c; try { c = await api.get(G + '/cai'); } catch (e) { return App.toast(e.message, 'loi'); }
    const nv = App.meta.users.filter(u => u.active);
    const veCai = () => html`<section class="tnk-cai"><div class="khoi-dau"><h3>1. Nối Page Pancake</h3>${c.page.length ? html`<label class="cong-tac"><input type="checkbox" data-bat ${c.bat ? 'checked' : ''}>Lấy tin nhắn về CRM</label>` : ''}</div>
        ${c.page.map(p => html`<div class="tnk-pg"><div><b>${p.ten}</b><small class="${p.loi ? 'tnk-loi' : 'mo'}">${p.loi || (p.luc ? `Cập nhật ${luc(p.luc)}, ${fmt.so(p.so)} hội thoại` : 'Chưa lấy lần nào')}</small></div><label class="cong-tac"><input type="checkbox" data-pg="${p.id}" ${p.bat ? 'checked' : ''} aria-label="Lấy tin Page ${p.ten}"></label><button type="button" class="nut-icon" data-go="${p.id}" aria-label="Gỡ Page ${p.ten}">${icon('xoa')}</button></div>`)}
        <details class="tnk-them" ${c.page.length ? '' : 'open'}><summary>${c.page.length ? 'Thêm Page, đổi khóa' : 'Dán khóa để nối'}</summary>
          <p class="tnk-nhanh"><b>Cách nhanh, nối mọi Page một lần.</b> Trong Pancake: bấm tên tài khoản, Personal Settings, API Access Token. Khóa này chỉ dùng một lần để lấy khóa từng Page, CRM không lưu.</p>
          <div class="tnk-hang"><input type="password" data-k-tk placeholder="Khóa tài khoản" aria-label="Khóa tài khoản Pancake" autocomplete="off"><button type="button" class="nut chinh" data-lay-page>Lấy các Page</button></div>
          <p class="tnk-nhanh"><b>Hoặc nối từng Page.</b> Trong Pancake: chọn Page, Settings, Tools, Public API access token.</p>
          <div class="tnk-hang ba"><input data-k-id list="tnk-goi-y" placeholder="Mã Page" aria-label="Mã Page" autocomplete="off"><datalist id="tnk-goi-y">${c.goi_y.map(g => html`<option value="${g.id}">${g.ten || 'Page'}, ${g.so} đơn 30 ngày qua</option>`)}</datalist><input data-k-ten placeholder="Tên Page" aria-label="Tên Page" maxlength="120" autocomplete="off"><input type="password" data-k-pg placeholder="Khóa Page" aria-label="Khóa Page" autocomplete="off"><button type="button" class="nut" data-luu-page>Nối</button></div></details></section>
      <section class="tnk-cai"><div class="khoi-dau"><h3>2. AI đọc tin, soạn đơn</h3><label class="cong-tac"><input type="checkbox" data-ai-bat ${c.ai.bat ? 'checked' : ''}>${c.ai.bat ? 'Đang bật' : 'Đang tắt'}</label></div>
        ${c.ai.dung ? html`<p class="nhac vang">${icon('canh')}<span>${c.ai.dung}</span></p>` : ''}
        <p class="mo">Bật lên là nội dung chat được gửi sang Claude (Anthropic) để đọc. CRM bỏ tên khách, che số điện thoại, email và dòng địa chỉ trước khi gửi, nhưng cách viết lạ có thể lọt. Opus lưu nội dung 30 ngày theo quy định của Anthropic. Chưa bật vẫn có lọc khách tiềm năng và lời báo.</p>
        <div class="luoi">${o('Khóa Claude', html`<input type="password" data-ai-khoa placeholder="${c.ai.khoa ? `Đã có, đuôi ${c.ai.khoa}` : 'Tạo ở platform.claude.com, mục API keys'}" autocomplete="off">`, { ca: true })}
          ${o('Loại AI', html`<select data-ai-model>${c.ai.models.map(([k, t]) => html`<option value="${k}" ${k === c.ai.model ? 'selected' : ''}>${t}</option>`)}</select>`)}${o('Trần mỗi ngày (USD)', html`<input type="number" data-ai-usd min="0.1" max="200" step="0.5" value="${c.ai.tran_usd}">`)}</div>
        <div class="tnk-chi"><span class="so">Hôm nay ${fmt.so(c.ai.nay.lan)} lượt, ${c.ai.nay.usd.toFixed(2)} USD. Tháng này ${fmt.so(c.ai.thang.lan)} lượt, ${c.ai.thang.usd.toFixed(2)} USD</span><button type="button" class="nut chinh" data-ai-luu>Lưu</button></div></section>
      ${c.nv.length ? html`<section class="tnk-cai"><div class="khoi-dau"><h3>3. Ai là ai</h3><small>Để khách giao cho ai bên Pancake thì người đó nhận báo trong CRM</small></div>${c.nv.map(n => html`<div class="tnk-nv"><span class="cat">${n.ten || 'Không tên'}</span><select data-nv="${n.id}" aria-label="Nhân viên CRM của ${n.ten}"><option value="">Chưa nối</option>${nv.map(u => html`<option value="${u.id}" ${u.id === n.uid ? 'selected' : ''}>${u.name}</option>`)}</select></div>`)}</section>` : ''}
      <p class="mo tnk-ghi">CRM chỉ đọc tin, không nhắn thay cửa hàng. Nội dung tin tự xóa sau ${c.giu} ngày.</p>`;
    const g = App.modal({ tieuDe: 'Cài đặt tin nhắn khách', keo: true, than: html`<div data-cai-than>${veCai()}</div>` }), than = $('[data-cai-than]', g);
    const lai = async () => { const mo = $('.tnk-them', than)?.open; c = await api.get(G + '/cai'); ve(than, veCai()); if (mo) $('.tnk-them', than).open = c.page.length === 0; };
    const gui = (b, duong, body, cau) => App.lam(b, async () => { try { await api.post(G + '/cai/' + duong, body, LAU(40000)); } finally { await lai(); } }, cau);
    const v = s => $(s, than).value.trim();
    g.addEventListener('close', () => xong?.());
    on(than, 'change', '[data-bat]', i => gui(i, 'bat', { bat: i.checked }, i.checked ? 'Đang lấy tin nhắn, vài phút là đủ' : 'Đã tắt lấy tin nhắn'));
    on(than, 'change', '[data-pg]', i => gui(i, 'page_doi', { id: i.dataset.pg, bat: i.checked }, 'Đã lưu'));
    on(than, 'click', '[data-go]', async b => { if (await App.hoi('Gỡ Page này?', { nut: 'Gỡ', nguy: true, giaiThich: 'CRM bỏ khóa và ngừng lấy tin mới. Tin đã lấy vẫn còn tới khi hết hạn giữ.' })) gui(b, 'page_doi', { id: b.dataset.go, bo: true }, 'Đã gỡ'); });
    on(than, 'click', '[data-lay-page]', b => App.lam(b, async () => {
      const r = await api.post(G + '/cai/tai_khoan', { khoa: v('[data-k-tk]') }, LAU(40000)); await lai();
      App.toast(r.co.length ? `Đã nối ${r.co.length} Page${r.thieu.length ? `. ${r.thieu.length} Page chưa có khóa hoặc bạn không phải quản trị: ${r.thieu.slice(0, 3).join(', ')}` : ''}` : 'Chưa Page nào có khóa. Vào từng Page ở Pancake bấm tạo khóa trước', r.co.length ? 'ok' : 'loi', { lau: 7000 });
    }));
    on(than, 'click', '[data-luu-page]', b => gui2(b));
    const gui2 = b => App.lam(b, async () => { await api.post(G + '/cai/page', { id: v('[data-k-id]'), ten: v('[data-k-ten]'), khoa: v('[data-k-pg]') }, LAU(40000)); await lai(); }, 'Đã nối Page');
    const aiThan = bat => ({ bat, model: v('[data-ai-model]'), tran_usd: v('[data-ai-usd]'), khoa: v('[data-ai-khoa]') || undefined });
    on(than, 'change', '[data-ai-bat]', i => gui(i, 'ai', aiThan(i.checked), i.checked ? 'Đã bật AI đọc tin' : 'Đã tắt AI'));
    on(than, 'click', '[data-ai-luu]', b => gui(b, 'ai', aiThan(c.ai.bat), 'Đã lưu'));
    on(than, 'change', '[data-nv]', s => gui(s, 'nv', { id: s.dataset.nv, uid: s.value }, 'Đã nối'));
  };
})();
