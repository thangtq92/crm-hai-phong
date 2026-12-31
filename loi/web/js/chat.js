'use strict';
/* Tin nhắn khách: hội thoại Pancake, khách tiềm năng, AI đọc tin, đơn soạn sẵn. Máy chủ ở crm/api_chat.py.
   Bố cục theo Pancake cho sale quen tay: cột lọc, danh sách, khung chat có bảng thẻ và ô trả lời, cột Thông tin và Tạo đơn. Điện thoại: danh sách, chạm vào thì mở cả màn */
(() => {
  const G = '/api/chat', NHIP = 8000, MAN = 'tin-nhan';
  const LAU = ms => ({ signal: AbortSignal.timeout(ms) });
  const MUC = { nong: ['Nóng', 'nong'], am: ['Quan tâm', 'am'] };
  const phut = s => Math.max(0, Math.floor((Date.now() - Date.parse(s)) / 60000));
  const lau = p => p < 60 ? `${p} phút` : p < 1440 ? `${Math.floor(p / 60)} giờ` : `${Math.floor(p / 1440)} ngày`;
  const luc = s => !s ? '' : s.slice(0, 10) === homNay() || phut(s) < 720 ? s.slice(11, 16) : s.slice(0, 10) === congNgay(homNay(), -1) ? 'Hôm qua' : fmt.ngayNgan(s);
  const nhanMuc = m => MUC[m] ? html`<span class="tnk-muc ${MUC[m][1]}">${MUC[m][0]}</span>` : '';
  const anToan = u => /^https:\/\//.test(u || '') ? u : '';
  const ghi = () => App.co('ghi');
  const boDau = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase().trim();
  const gioMay = () => { const n = new Date(); return new Date(n - n.getTimezoneOffset() * 60000).toISOString().slice(0, 19); };
  const HINH = { sao: 'M12 4l2.4 5 5.6.7-4.1 3.8 1.1 5.5-5-2.8L7 19l1.1-5.5L4 9.7 9.6 9z', thu: 'M4 6h16v12H4zM4 7l8 6 8-6', bl: 'M12 4c5 0 9 3.1 9 7s-4 7-9 7l-1.6-.1L6 20.5v-3.700C4.2 15.5 3 13.4 3 11c0-3.9 4-7 9-7', khongSo: 'M5 4h4l2 5-2.5 1.500a11 11 0 0 0 5 5L15 13l5 2v4a1 1 0 0 1-1 1A15 15 0 0 1 4 5a1 1 0 0 1 1-1M15.5 4l4.5 4.500M20 4l-4.5 4.5', gio: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M12 7v5l3.5 2',
    loa: 'M4 10v4h3l8 4V6L7 10zM18.5 9.500a4 4 0 0 1 0 5M8 14.500l1.5 5H12L10.5 15.6', gui: 'M4 12l16-8-5.5 16-3-6.500zM11.5 13.500L20 4', anh: 'M4 5h16v14H4zM4 16l5-5 4 4 2-2 5 5M15.5 9.500v.1', set: 'M13 3L5 14h6l-1 7 8-11h-6z', the: 'M4 4h8l8 8-8 8-8-8zM8.5 8.500v.1', traLoi: 'M9 7L4 12l5 5M4 12h9a7 7 0 0 1 7 6', chuaDoc: 'M4 6h10M4 6v12h16v-7M4 7l8 6 4-3M19 7a2 2 0 1 0 0-4 2 2 0 0 0 0 4', mo: 'M14 4h6v6M20 4l-9 9M18 14v6H4V6h6' };
  const h_ = t => new An(`<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${HINH[t]}"/></svg>`);
  /* Chữ trên thẻ màu: trắng hoặc đậm tùy nền sáng hay tối */
  const chuThe = m => { const [r, g, b] = [1, 3, 5].map(i => { const v = parseInt(m.slice(i, i + 2), 16) / 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b > .36 ? '#1c2a41' : '#fff'; };
  const mauThe = m => `background:${m};color:${chuThe(m)}`;
  const nhanThe = ([, t, m]) => html`<span class="tnk-the" style="${mauThe(m)}">${t}</span>`;

  /* ---------- Ảnh: máy chủ lấy hộ, màn chỉ tải ảnh đang thấy ---------- */
  const khoAnh = new Map(), hangAnh = []; let dangAnh = 0;
  const gan = (e, u) => { if (!u) { e.classList.add('khong'); return; } if (e.querySelector('img.that')) return; const i = new Image(); i.className = 'that'; i.alt = ''; i.onload = () => e.classList.add('co'); i.src = u; e.append(i); };
  const layAnh = async () => {
    if (dangAnh >= 4 || !hangAnh.length) return; const e = hangAnh.shift(), k = e.dataset.anhXa;
    if (!e.isConnected) return layAnh(); if (khoAnh.has(k)) { gan(e, khoAnh.get(k)); return layAnh(); }
    dangAnh++; const [loai, id, i] = k.split('\n');
    try { const r = await fetch(GOC + G + '/anh', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify(loai === 'h' ? { hoi: id } : { tin: id, i: +i }), signal: AbortSignal.timeout(20000) }); if (r.ok || r.status === 404) khoAnh.set(k, r.ok ? URL.createObjectURL(await r.blob()) : ''); }
    catch { /* đứt mạng: lần vẽ sau thử lại */ }
    if (khoAnh.size > 400) { const [k0, u0] = khoAnh.entries().next().value; khoAnh.delete(k0); if (u0) URL.revokeObjectURL(u0); }
    dangAnh--; for (const x of $$('[data-anh-xa]')) if (x.dataset.anhXa === k && khoAnh.has(k)) gan(x, khoAnh.get(k)); layAnh();
  };
  const mat = new IntersectionObserver(ds => { for (const d of ds) if (d.isIntersecting) { mat.unobserve(d.target); hangAnh.push(d.target); layAnh(); } }, { rootMargin: '200px' });
  const napAnh = goc => { for (const e of $$('[data-anh-xa]', goc)) khoAnh.has(e.dataset.anhXa) ? gan(e, khoAnh.get(e.dataset.anhXa)) : mat.observe(e); };
  const daiDien = (h, co = '') => html`<span class="tnk-av ${co}" ${h.anh ? new An(`data-anh-xa="${esc(`h\n${h.id}`)}"`) : ''}>${chuDau(h.ten || 'Khách')}</span>`;

  /* ---------- Danh sách ---------- */
  const MAU_PAGE = ['#f08c1b', '#1fa35b', '#2f62b5', '#cf4fa0', '#7d5fc4', '#1f8f9a', '#b3261e', '#8a6d1d'];
  const dongDS = (h, dang, page) => html`<button type="button" class="tnk-dong ${h.chua_doc ? 'moi' : ''}" data-hoi="${h.id}" aria-current="${String(h.id === dang)}" style="--pg:${MAU_PAGE[Math.max(0, page.findIndex(p => p.id === h.page_id)) % MAU_PAGE.length]}" title="${page.find(p => p.id === h.page_id)?.ten || ''}">
    <span class="tnk-avo">${daiDien(h)}${h.chua_doc ? html`<b class="tnk-so-moi so">${h.chua_doc > 99 ? '99+' : h.chua_doc}</b>` : ''}</span><span class="tnk-giua">
    <span class="tnk-dau"><b class="cat">${h.ten || 'Khách chưa rõ tên'}</b><time class="so">${luc(h.cap_nhat)}</time></span>
    <span class="tnk-trich cat">${h.cuoi_shop ? h_('traLoi') : ''}${h.trich || 'Ảnh hoặc nhãn dán'}</span>
    <span class="tnk-nhan">${h.co_don ? html`<span class="tnk-muc don">Đã có đơn</span>` : nhanMuc(h.muc)}${h.the.slice(0, 3).map(nhanThe)}${h.the.length > 3 ? html`<span class="mo">+${h.the.length - 3}</span>` : ''}${h.cho_tu && h.mo && h.loai === 'INBOX' && phut(h.cho_tu) >= 5 ? html`<span class="tnk-cho ${phut(h.cho_tu) >= 15 ? 'lau' : ''}">Chờ ${lau(phut(h.cho_tu))}</span>` : ''}
      <span class="tnk-dau-hieu">${h.sdt ? html`<i class="co-so" title="Đã có số điện thoại">${icon('goi')}</i>` : ''}<i class="${h.chua_doc ? 'thu-moi' : ''}" title="${h.loai === 'INBOX' ? h.chua_doc ? 'Tin nhắn chưa đọc' : 'Tin nhắn' : 'Bình luận'}">${h_(h.loai === 'INBOX' ? 'thu' : 'bl')}</i></span></span></span></button>`;

  /* ---------- Tin nhắn ---------- */
  const oDinh = (m, [loai, u, chu, xem], i) => xem ? html`<a class="tnk-hinh ${loai === 'Nhãn dán' ? 'nd' : ''}" ${anToan(u) ? html`href="${u}" target="_blank" rel="noopener noreferrer"` : ''} aria-label="${loai}" data-anh-xa="${`t\n${m.id}\n${i}`}"><span>${h_('anh')}${loai}</span></a>${chu ? html`<p class="tnk-chu-anh">${chu}</p>` : ''}`
    : anToan(u) ? html`<a class="tnk-dinh" href="${u}" target="_blank" rel="noopener noreferrer">${icon('ra')}${loai}${chu ? `: ${chu}` : ''}</a>` : html`<span class="tnk-dinh">${loai}${chu ? `: ${chu}` : ''}</span>`;
  const oTin = (m, chung) => html`<div class="tnk-tin ${m.ben} ${chung.has(m.id) ? 'chung' : ''}" data-tin="${m.id}">${m.chu ? html`<p>${m.chu}</p>` : ''}${m.dinh.map((k, i) => oDinh(m, k, i))}
    ${!m.chu && !m.dinh.length ? html`<p class="mo">Tin không có chữ</p>` : ''}<small class="so">${m.dang ? 'Đang gửi...' : html`${m.luc.slice(11, 16)}${m.ben === 'may' ? ' · Tự động' : m.ben === 'shop' && m.ten ? ` · ${m.ten}` : ''}`}</small></div>`;
  const cacTin = (d, cho) => {
    const chung = new Set(d.ai?.kq?.tin_chung || []), ds = [...d.tin, ...cho]; let ngay = '';
    return ds.length ? ds.map(m => { const n = m.luc.slice(0, 10), dau = n !== ngay ? html`<div class="tnk-ngay"><span>${n === homNay() ? 'Hôm nay' : n === congNgay(homNay(), -1) ? 'Hôm qua' : fmt.ngay(n)}</span></div>` : ''; ngay = n; return html`${dau}${oTin(m, chung)}`; })
      : trong('Chưa tải được tin nhắn', 'CRM đang lấy từ Pancake, chờ ít phút.');
  };

  /* ---------- Cột phải: Thông tin, Tạo đơn ---------- */
  const nguoiNhan = d => { const t = App.tachTin(d.nhap.tin_giao); return { sdt: d.nhap.sdt || t.so, ten: t.ten || d.khach?.ten || d.ten || '', dia_chi: t.dia_chi, xung_ho: t.xung_ho }; };
  const khoiAI = d => {
    const a = d.ai, k = a?.kq;
    if (!k) return !d.dau.length && !a?.loi && !(d.ai_bat && ghi()) ? '' : html`<section class="tnk-khoi tnk-ai"><h3>Khách muốn gì ${nhanMuc(d.muc)}</h3>${d.dau.length ? html`<div class="tnk-dauhieu">${d.dau.map(t => html`<span>${t}</span>`)}</div>` : html`<p class="mo">Khách chưa hỏi gì về hàng</p>`}
      ${a?.loi ? html`<p class="mo">${a.loi}</p>` : ''}${d.ai_bat && ghi() ? html`<button type="button" class="nut be" data-doc-ai>AI đọc tin này</button>` : ''}</section>`;
    return html`<section class="tnk-khoi tnk-ai"><h3>Khách muốn gì ${nhanMuc(k.muc)}</h3><p>${k.tom_tat}</p>${k.ban_khoan ? html`<p class="tnk-ngai"><b>Còn ngại:</b> ${k.ban_khoan}</p>` : ''}
      <div class="tnk-chan-ai"><small class="mo">AI đọc lúc ${luc(a.luc)}${a.cu ? ', khách đã nhắn thêm' : ''}</small>${d.ai_bat && a.cu && ghi() ? html`<button type="button" class="nut be phu" data-doc-ai>Đọc lại</button>` : ''}</div></section>`;
  };
  const khoiGhi = d => html`<section class="tnk-khoi"><h3>Ghi chú</h3>${duocGui(d) && d.co_ghi_chu ? html`<div class="tnk-ghi-moi"><textarea rows="1" data-ghi-chu maxlength="1000" placeholder="Nhập ghi chú (Enter để lưu)" aria-label="Ghi chú về khách"></textarea></div>` : ''}
    ${d.ghi_chu.length ? d.ghi_chu.map(([, chu, ai, l]) => html`<div class="tnk-gc"><p>${chu}</p><small class="mo">${[ai, l && `${l.slice(11, 16)} ${fmt.ngayNgan(l)}`].filter(Boolean).join(', ')}</small></div>`) : html`<p class="mo">Chưa có ghi chú nào</p>`}</section>`;
  const theDon = (x, i, d) => html`<details class="tnk-the-don" ${i ? '' : 'open'}><summary><b class="so">#${x.ma_pos || x.id}</b>${nhanTT(x.status)}<span class="so">${fmt.tien(x.total)}</span></summary><dl>
    ${x.receiver ? html`<div><dt>${icon('nguoi')}</dt><dd>${x.receiver}</dd></div>` : ''}${x.address ? html`<div><dt>${icon('kho')}</dt><dd>${x.address}</dd></div>` : ''}${x.phone ? html`<div><dt>${icon('goi')}</dt><dd><span class="so">${soMang(x.phone, { ten: x.receiver, dnc: d.khong_goi })}</span></dd></div>` : ''}
    ${x.mon.length ? html`<div><dt>${icon('don')}</dt><dd>${x.mon.map(m => html`<span class="tnk-dong-mon">${[m.ma, m.mau_sac, m.size].filter(Boolean).join(', ')} <b class="so">x${m.so_luong}</b></span>`)}</dd></div>` : ''}${x.ma_vd ? html`<div><dt>${icon('xe')}</dt><dd class="so">${x.ma_vd}</dd></div>` : ''}
    <div><dt>${h_('gio')}</dt><dd><span class="so">${x.created.slice(11, 16)} ${fmt.ngay(x.created)}</span>${x.user_id ? html`, ${App.tenNV(x.user_id)}` : ''}</dd></div>${x.note ? html`<div><dt>${icon('sua')}</dt><dd>${x.note}</dd></div>` : ''}</dl></details>`;
  const khoiKhach = d => html`<section class="tnk-khoi"><h3>Đơn hàng${d.don.length ? ` (${d.don.length})` : ''}${d.don_dem?.tl != null ? html`<span class="tnk-hoan ${['', 'y', 'cao'][d.don_dem.muc] || ''}" title="Đơn khách đã nhận và đã hoàn">Nhận ${d.don_dem.nhan}, hoàn ${d.don_dem.hoan}</span>` : ''}${d.khach?.mo && App.co(...(App.meta.man_khach || ['khach'])) ? html`<button type="button" class="nut be phu" data-ho-so="${d.khach.id}">Hồ sơ khách</button>` : ''}</h3>
    ${d.don.length ? d.don.map((x, i) => theDon(x, i, d)) : html`<p class="mo">Khách chưa có đơn nào</p>`}</section>`;
  const tenMon = ma => App.meta.san_pham.find(s => s.ma === ma);
  const khoiDon = d => {
    const n = nguoiNhan(d), thieuAI = d.ai?.kq?.thieu || [], mon = d.nhap.mon, coMa = mon.filter(m => m.ma);
    if (d.co_don) return html`<section class="tnk-khoi tnk-nhap"><p class="tnk-du">${icon('xong')}Lần hỏi này đã có đơn</p>${App.lenDon() ? html`<button type="button" class="nut" data-len-don>${icon('don')}Lên thêm đơn</button>` : ''}</section>`;
    const thieu = [...new Set([...coMa.flatMap(m => { const s = tenMon(m.ma); return [!m.mau_sac && s?.mau_sac.length > 1 && 'Màu', !m.size && s?.size.length > 1 && 'Size'].filter(Boolean); }), !mon.length && 'Món khách lấy', !n.sdt && 'Số điện thoại', !n.dia_chi && 'Địa chỉ',
      ...thieuAI.filter(t => !/màu|size|điện thoại|sđt|địa chỉ|món|mẫu|sản phẩm|mã/i.test(t)).map(t => t[0].toUpperCase() + t.slice(1))].filter(Boolean))];
    return html`<section class="tnk-khoi tnk-nhap"><h3>${d.ai?.kq ? 'Đơn AI soạn sẵn' : 'Đơn nháp'}</h3>
      ${mon.map(m => html`<div class="tnk-mon">${m.ma ? anhSP(m.ma) : html`<span class="tnk-chua">?</span>`}<span><b>${m.ma ? tenMon(m.ma)?.ten || m.ma : m.mo_ta || 'Món chưa rõ mã'}</b><small>${[m.mau_sac, m.size && `size ${m.size}`].filter(Boolean).join(', ') || (m.ma ? 'Chưa rõ màu, size' : 'Tìm mã khi lên đơn')}</small></span><span class="so">x${m.so_luong}</span></div>`)}
      <dl class="tnk-nhan-hang">${n.sdt ? html`<div><dt>Người nhận</dt><dd>${n.ten}<br><span class="so">${soMang(n.sdt, { ten: n.ten, dnc: d.khong_goi })}</span></dd></div>` : ''}${n.dia_chi ? html`<div><dt>Địa chỉ</dt><dd>${n.dia_chi}</dd></div>` : ''}${d.ai?.kq?.gia_bao ? html`<div><dt>Đã báo giá</dt><dd class="so">${fmt.tien(d.ai.kq.gia_bao)}</dd></div>` : ''}</dl>
      ${thieu.length ? html`<p class="tnk-thieu"><b>Còn thiếu:</b> ${thieu.join(', ')}</p>` : html`<p class="tnk-du">${icon('xong')}Đủ thông tin, xem lại rồi lên đơn</p>`}
      <div class="nhom-nut">${App.lenDon() ? html`<button type="button" class="nut chinh" data-len-don>${icon('don')}Lên đơn</button>` : ''}${coMa.length || n.sdt ? html`<button type="button" class="nut ${App.lenDon() ? '' : 'chinh'}" data-chep-don>${icon('chep')}Chép đơn</button>` : ''}</div>
      ${!App.lenDon() && App.co('don_tao') && App.meta.don_ngoai ? html`<small class="mo">CRM chưa bật đẩy đơn sang ${App.meta.don_ngoai.ten}. Chép đơn rồi dán vào ${App.meta.don_ngoai.ten}.</small>` : ''}</section>`;
  };
  const chuDon = d => {
    const n = nguoiNhan(d);
    return [n.ten, n.sdt, n.dia_chi, ...d.nhap.mon.map(m => `${m.ma ? `${m.ma} ${tenMon(m.ma)?.ten || ''}`.trim() : m.mo_ta}${m.mau_sac ? `, màu ${m.mau_sac}` : ''}${m.size ? `, size ${m.size}` : ''} x${m.so_luong}`), d.ai?.kq?.gia_bao ? `Đã báo khách ${fmt.tien(d.ai.kq.gia_bao)}` : ''].filter(Boolean).join('\n');
  };
  const duocGui = d => ghi() && d.gui;

  /* ---------- Một hội thoại. Vẽ khung một lần cho mỗi khách, sau đó chỉ thay phần đổi để không mất chữ đang gõ ---------- */
  const nhapDo = new Map(), nhapAnh = new Map(); let tab = 'tt'; // chữ và ảnh đang soạn dở của từng khách
  const soanAnh = async f => {
    let a; try { a = await createImageBitmap(f); } catch { throw new Error('Không mở được ảnh này. Dùng ảnh JPG, PNG hoặc WebP'); }
    for (const [canh, net] of [[1600, .85], [1280, .8], [1000, .75], [800, .7]]) {
      const tl = Math.min(1, canh / Math.max(a.width, a.height)), c = document.createElement('canvas'); c.width = Math.round(a.width * tl); c.height = Math.round(a.height * tl);
      const v = c.getContext('2d'); v.fillStyle = '#fff'; v.fillRect(0, 0, c.width, c.height); v.drawImage(a, 0, 0, c.width, c.height);
      const b = await new Promise(r => c.toBlob(r, 'image/jpeg', net)); if (b.size < 480000) return b;
    }
    throw new Error('Ảnh quá nặng, chọn ảnh khác');
  };
  const moHoi = (host, d0, { trongHop = false, sau }) => {
    let d = d0, cho = [], vet = {}, tat = false; const id = d.id;
    ve(host, html`<div class="tnk-chat"><header class="tnk-dau-chat" data-p="dau"></header>${trongHop ? html`<div class="tab tnk-tab-dt" role="group">${[['chat', 'Tin nhắn'], ['tt', 'Thông tin'], ['don', 'Tạo đơn']].map(([k, t]) => html`<button type="button" data-o="${k}" aria-pressed="${String(k === 'chat')}">${t}</button>`)}</div>` : ''}
        <div class="tnk-tins" tabindex="0" aria-label="Tin nhắn" data-p="tins"></div><div class="tnk-bang-the" data-p="the"></div><div class="tnk-soan" data-soan></div></div>
      <aside class="tnk-viec"><div class="tnk-tab" role="group">${[['tt', 'Thông tin'], ['don', 'Tạo đơn']].map(([k, t]) => html`<button type="button" data-tab="${k}">${t}</button>`)}</div><div class="tnk-viec-than" data-p="viec"></div></aside>`);
    host.dataset.phan = 'chat';
    const o_ = k => $(`[data-p=${k}]`, host), tins = o_('tins'), xuong = () => { tins.scrollTop = tins.scrollHeight; };
    /* Ảnh tải xong làm khung chat dài ra: đang ở cuối thì giữ ở cuối */
    let cuoi = true; tins.addEventListener('scroll', () => { cuoi = tins.scrollHeight - tins.scrollTop - tins.clientHeight < 80; }, { passive: true }); tins.addEventListener('load', () => { if (cuoi) xuong(); }, true);
    const thay = (k, nd) => { const s = String(nd); if (vet[k] === s) return false; vet[k] = s; ve(o_(k), nd); return true; };
    const veSoan = () => {
      const s = $('[data-soan]', host);
      if (!duocGui(d)) return ve(s, html`<p class="mo tnk-khong-gui">${ghi() ? 'Quản lý đang tắt trả lời từ CRM.' : 'Tài khoản này chỉ được xem.'} <a href="${d.lien_ket}" target="_blank" rel="noopener noreferrer">Trả lời ở Pancake</a></p>`);
      ve(s, html`<div class="cs-canh" data-p="canh"></div><div class="tnk-goi-y" data-goi-y hidden></div><div class="tnk-pop-mau" data-pop-mau hidden></div><div class="tnk-khay" data-khay hidden></div><textarea rows="1" data-chu placeholder="${d.loai === 'INBOX' ? `Trả lời từ ${App.tenPage(d.page, d.page_id)}` : 'Trả lời bình luận, mọi người đều thấy'}" aria-label="Nội dung trả lời">${nhapDo.get(id) || ''}</textarea>
        <div class="tnk-soan-duoi"><small class="mo" data-han></small><span class="tnk-soan-nut">${d.tin_mau.length ? html`<button type="button" class="nut-icon" data-mau title="Câu trả lời nhanh, gõ / để tìm" aria-label="Câu trả lời nhanh">${h_('set')}</button>` : ''}${d.loai === 'INBOX' ? html`<label class="nut-icon" title="Kèm ảnh, hoặc dán ảnh vào ô" aria-label="Kèm ảnh">${h_('anh')}<input type="file" accept="image/*" multiple hidden data-tep></label>` : ''}<button type="button" class="nut chinh be" data-gui>${h_('gui')}Gửi</button></span></div>`);
      cao();
    };
    const oChu = () => $('textarea[data-chu]', host), cao = () => { const t = oChu(); if (t) { t.style.height = 'auto'; t.style.height = Math.min(150, t.scrollHeight + 2) + 'px'; } };
    const coGoiY = () => !!d.ai?.kq?.goi_y && !d.ai.cu && !!d.cho_tu && !ChatSoan.giau(d);
    const veHet = giu => {
      if (tat) return; // đã sang khách khác: khung này đang là của người đó
      const sat = tins.scrollHeight - tins.scrollTop - tins.clientHeight < 80, coDon = !d.co_don && d.nhap.mon.some(m => m.ma);
      thay('dau', html`${trongHop ? '' : daiDien(d)}<div class="tnk-ten">${trongHop ? '' : html`<b class="cat">${d.ten || 'Khách chưa rõ tên'}</b>`}<small class="cat">${App.oPage(d.page, d.page_id)}${d.loai === 'INBOX' ? '' : ', bình luận'}${d.qc ? ', từ quảng cáo' : ''}${d.nguoi ? `, ${App.tenNV(d.nguoi)} phụ trách` : ', chưa ai nhận'}</small></div>
        <div class="tnk-nut">${d.sdt ? !goiDuoc(d.sdt, { dnc: d.khong_goi }) ? html`<span class="so tnk-khong-goi">${soMang(d.sdt)}</span>` : html`<button class="nut be so tnk-goi" ${nutBamGoi(d.sdt, { ten: d.ten })}>${icon('goi')}<span class="tnk-dai">${soMang(d.sdt)}</span><span class="tnk-ngan">Gọi</span></button>` : ''}
        ${!ghi() ? '' : html`${d.nhan === App.me.id ? html`<button type="button" class="nut be" data-nhan="0">Trả lại</button>` : d.nguoi === App.me.id ? '' : html`<button type="button" class="nut be" data-nhan="1">Nhận <span class="tnk-dai">khách</span></button>`}<button type="button" class="nut be" data-xong="${d.mo ? 1 : 0}" title="${d.mo ? 'Bỏ khỏi khách tiềm năng, khách nhắn tiếp thì tự hiện lại' : ''}">${d.mo ? html`${icon('xong')}Xong` : 'Mở lại'}</button>`}
        ${duocGui(d) ? html`<button type="button" class="nut-icon" data-chua-doc title="Để lại chưa đọc" aria-label="Để lại chưa đọc">${h_('chuaDoc')}</button>` : ''}<a class="nut-icon" href="${d.lien_ket}" target="_blank" rel="noopener noreferrer" title="Mở ở Pancake" aria-label="Mở ở Pancake">${h_('mo')}</a></div>`);
      if (thay('tins', html`${cacTin(d, cho)}`)) { napAnh(tins); if (!giu || sat) { xuong(); setTimeout(xuong); } }
      napAnh(o_('dau'));
      const co = new Set(d.the.map(t => String(t[0])));
      thay('the', duocGui(d) ? html`${d.the_page.map(([i, t, m]) => html`<button type="button" data-the="${i}" aria-pressed="${String(co.has(String(i)))}" style="--m:${m};--c:${chuThe(m)}" title="${t}">${t}</button>`)}` : html`${d.the.map(nhanThe)}`);
      const go = $('[data-ghi-chu]', host);
      if (!(go && (go.value || go === document.activeElement))) { const mo = $$('.tnk-the-don', host).map(x => x.open); if (thay('viec', tab === 'don' ? khoiDon(d) : html`${khoiAI(d)}${khoiGhi(d)}${khoiKhach(d)}`) && mo.length) $$('.tnk-the-don', host).forEach((x, i) => { if (i in mo) x.open = mo[i]; }); }
      for (const b of $$('[data-tab]', host)) { b.setAttribute('aria-pressed', String(b.dataset.tab === tab)); if (b.dataset.tab === 'don') b.classList.toggle('co', coDon); }
      for (const b of $$('[data-o=don]', host)) b.classList.toggle('co', coDon);
      const han = $('[data-han]', host), con = d.khach_luc ? 7 - phut(d.khach_luc) / 1440 : 0;
      if (han) { han.textContent = d.loai !== 'INBOX' ? '' : con <= 0 ? 'Khách im quá 7 ngày, có thể không gửi được' : `Còn ${con < 1 ? `${Math.max(1, Math.floor(con * 24))} giờ` : `${Math.ceil(con)} ngày`} nhắn tin tư vấn`; han.classList.toggle('tnk-loi', d.loai === 'INBOX' && con < 1); }
      const g = d.ai?.kq?.goi_y, og = $('[data-goi-y]', host), hien = coGoiY();
      if (o_('canh')) thay('canh', ChatSoan.canh(d));
      if (og) { og.hidden = !hien || !!oChu().value; if (hien && og.dataset.chu !== g) { og.dataset.chu = g; ve(og, html`<button type="button" data-dung-goi-y title="Đưa vào ô trả lời để sửa rồi gửi"><b>AI gợi ý</b> ${g}</button>`); } }
    };
    const moi = m => { if (!tat && m.id === id) { d = m; veHet(true); } };
    const taiLai = async () => { const m = await api.get(G + '/xem', { id }); moi(m); };
    const xongViec = () => Promise.all([taiLai(), sau()]);
    /* Khay ảnh: ảnh của câu trả lời nhanh và ảnh tự chọn nằm chờ ở đây, bấm Gửi mới đi */
    const khay = () => nhapAnh.get(id) || [];
    const datKhay = ds => { for (const a of khay()) if (!ds.includes(a) && a.url) URL.revokeObjectURL(a.url); if (ds.length) nhapAnh.set(id, ds); else nhapAnh.delete(id); veKhay(); };
    const veKhay = () => { const k = $('[data-khay]', host); if (!k || tat) return; const ds = khay(); k.hidden = !ds.length; ve(k, html`${ds.map((a, i) => html`<span class="tnk-kem ${a.loi ? 'loi' : ''}" title="${a.loi || ''}">${a.url ? html`<img src="${a.url}" alt="Ảnh ${i + 1}">` : html`<i>${a.loi ? 'Lỗi' : '...'}</i>`}<button type="button" data-bo-kem="${i}" aria-label="Bỏ ảnh ${i + 1}">×</button></span>`)}`); };
    const napKem = async (a, lay) => { try { const b = await lay(); a.blob = b.size < 480000 && /jpeg|png/.test(b.type) ? b : await soanAnh(b); a.url = URL.createObjectURL(a.blob); } catch (e) { a.loi = e.message || 'Không tải được ảnh'; } veKhay(); };
    const themAnh = fs => { const moi_ = fs.map(f => ({ f })); datKhay([...khay(), ...moi_]); moi_.forEach(a => napKem(a, async () => a.f)); };
    const layMau = async ma => { const r = await fetch(GOC + G + '/anh', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify({ hoi: id, mau: ma }), ...LAU(30000) }); if (!r.ok) throw new Error('Không tải được ảnh này từ Pancake'); return r.blob(); };
    const chonMau = async ([, chu, anh, tep]) => {
      chen(chu.replace(/#\{FULL_?NAME\}/gi, d.ten || 'anh chị'));
      const ds = d.loai === 'INBOX' ? anh.map(ma => ({ ma })) : []; datKhay([...khay().filter(a => !a.ma), ...ds]);
      if (anh.length && !ds.length) App.toast('Bình luận chỉ gửi được chữ, ảnh của mẫu này không đi kèm');
      if (tep) App.toast('Mẫu này có tệp hoặc video, CRM chưa gửi được. Mở Pancake để gửi tệp');
      const hang = [...ds]; await Promise.all([1, 2, 3, 4].map(async () => { for (let a; (a = hang.shift());) if (khay().includes(a)) await napKem(a, () => layMau(a.ma)); }));
    };
    const chen = t => { const o = oChu(); if (!o) return; o.value = t; nhapDo.set(id, t); $('[data-pop-mau]', host).hidden = true; $('[data-goi-y]', host).hidden = true; cao(); o.focus(); };
    const gui = async () => {
      const o = oChu(), ds = khay(); let t = o.value.trim(), con = ds, daGui = false; if (!t && !ds.length || cho.length) return;
      if (ds.some(a => a.loi)) return App.toast('Có ảnh bị lỗi trong khay. Bỏ ảnh đó rồi gửi', 'loi');
      if (ds.some(a => !a.blob)) return App.toast('Ảnh đang tải, chờ một chút rồi gửi');
      ds.forEach((a, i) => khoAnh.set(`t\ndang\n${i}`, a.url));
      cho = [{ id: 'dang', luc: gioMay(), ben: 'shop', chu: t, dinh: ds.map(() => ['Ảnh', '', '', true]), dang: true }]; o.value = ''; nhapDo.delete(id); cao(); $('[data-pop-mau]', host).hidden = true; $('[data-khay]', host).hidden = true; veHet();
      try {
        /* Đưa hết ảnh lên trước, xong mới gửi chữ rồi tới ảnh: ảnh hỏng thì khách chưa nhận gì, không bị tin nửa chừng */
        const hang = ds.filter(a => !a.len);
        await Promise.all([1, 2, 3].map(async () => { for (let a; (a = hang.shift());) a.len = (await api._goi(`${G}/len_anh?id=${encodeURIComponent(id)}`, { method: 'POST', headers: { 'Content-Type': 'application/octet-stream', 'X-CRM': '1' }, body: a.blob, ...LAU(60000) })).ma; }));
        if (t) { await api.post(G + '/gui', { id, chu: t }, LAU(60000)); t = ''; daGui = true; }
        while (con.length) { await api.post(G + '/gui', { id, anh: con.slice(0, 10).map(a => a.len) }, LAU(90000)); con = con.slice(10); daGui = true; }
      } catch (e) {
        /* Chưa rõ khách nhận chưa thì giữ mã ảnh: bấm lại là đúng lệnh cũ, máy chủ không gửi lần hai */
        if (!e.mang && !(e.ma >= 502)) for (const a of ds) delete a.len;
        if (t) { if (!tat && !o.value) { o.value = t; cao(); } nhapDo.set(id, t); } App.toast(daGui ? `Đã gửi một phần, còn ${con.length} ảnh chưa gửi. ${e.message}` : e.message, 'loi'); }
      cho = []; ds.forEach((a, i) => khoAnh.delete(`t\ndang\n${i}`)); datKhay([...con, ...khay().filter(a => !ds.includes(a))]);
      if (daGui && ds.length) await api.post(G + '/tai', { id }, LAU(30000)).catch(() => { });
      if (daGui) await xongViec().catch(() => { }); else veHet(true);
    };
    const veMau = tim => {
      const p = $('[data-pop-mau]', host), k = boDau(tim), ds = d.tin_mau.map((m, i) => [...m, i]).filter(([t, c]) => !k || boDau(t).includes(k) || boDau(c).includes(k)).sort((x, y) => boDau(y[0]).startsWith(k) - boDau(x[0]).startsWith(k)).slice(0, 40);
      p.hidden = false; ve(p, ds.length ? html`${ds.map(([t, c, a, , i]) => html`<button type="button" data-chon-mau="${i}"><b>/${t}</b><span>${c || 'Mẫu chỉ có ảnh'}</span>${a.length ? html`<i class="tnk-so-anh">${h_('anh')}${a.length} ảnh</i>` : ''}</button>`)}` : html`<p class="mo">Không có tin mẫu nào khớp</p>`);
    };
    const NGHE = new AbortController(), nghe = (kieu, sel, fn) => host.addEventListener(kieu, e => { const b = e.target.closest?.(sel); if (b && host.contains(b)) fn(b, e); }, { signal: NGHE.signal });
    /* Ghi chú đang gõ dở thì mang theo qua lại giữa hai tab */
    let ghiDo = ''; const doiTab = t => { const g = $('[data-ghi-chu]', host); if (g) { ghiDo = g.value; g.remove(); } tab = t; vet.viec = null; veHet(true); const m = $('[data-ghi-chu]', host); if (m) m.value = ghiDo; };
    nghe('click', '[data-tab]', b => doiTab(b.dataset.tab));
    nghe('click', '[data-o]', b => { host.dataset.phan = b.dataset.o; $$('[data-o]', host).forEach(x => x.setAttribute('aria-pressed', String(x === b))); doiTab(b.dataset.o === 'chat' ? tab : b.dataset.o); if (b.dataset.o === 'chat') xuong(); });
    nghe('click', '[data-nhan]', b => App.lam(b, async () => { await api.post(G + '/nhan', { id, bo: b.dataset.nhan === '0' }); await xongViec(); }, b.dataset.nhan === '1' ? 'Đã nhận khách' : 'Đã trả lại'));
    nghe('click', '[data-xong]', b => App.lam(b, async () => { await api.post(G + '/xong', { id, mo: b.dataset.xong === '0' }); await xongViec(); }, b.dataset.xong === '1' ? 'Đã xong. Khách nhắn tiếp thì tự hiện lại' : 'Đã mở lại'));
    nghe('click', '[data-chua-doc]', b => App.lam(b, async () => { await api.post(G + '/doc', { id, chua: true }, LAU(30000)); await sau(); }, 'Đã để lại chưa đọc'));
    nghe('click', '[data-doc-ai]', b => App.lam(b, async () => { b.textContent = 'AI đang đọc...'; try { await api.post(G + '/doc_ai', { id }, LAU(90000)); } finally { vet.viec = null; await xongViec(); } }));
    nghe('click', '[data-chep-don]', () => App.chep(chuDon(d), 'Đã chép đơn'));
    nghe('click', '[data-ho-so]', b => App.moKhach(+b.dataset.hoSo));
    nghe('click', '[data-len-don]', b => App.lam(b, () => App.taoDon(null, xongViec, undefined, { ...nguoiNhan(d), chat_id: id, dong: d.co_don ? [] : d.nhap.mon.filter(m => m.ma) })));
    nghe('click', '[data-the]', b => App.lam(b, async () => { const them = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', String(them)); try { await api.post(G + '/the', { id, the: b.dataset.the, them }, LAU(30000)); } catch (e) { b.setAttribute('aria-pressed', String(!them)); throw e; } await xongViec(); }));
    nghe('click', '[data-gui]', gui);
    nghe('click', '[data-dung-goi-y]', () => chen(d.ai.kq.goi_y));
    nghe('click', '[data-mau]', () => { const p = $('[data-pop-mau]', host); if (p.hidden) veMau(''); else p.hidden = true; });
    nghe('click', '[data-chon-mau]', b => chonMau(d.tin_mau[+b.dataset.chonMau]));
    nghe('click', '[data-bo-kem]', b => datKhay(khay().filter((_, i) => i !== +b.dataset.boKem)));
    nghe('change', '[data-tep]', i => { const f = [...i.files]; i.value = ''; themAnh(f); });
    nghe('paste', 'textarea[data-chu]', (_, e) => { const f = [...e.clipboardData?.files || []].filter(x => x.type.startsWith('image/')); if (f.length && d.loai === 'INBOX') { e.preventDefault(); themAnh(f); } });
    nghe('input', 'textarea[data-chu]', o => { nhapDo.set(id, o.value); cao(); if (o.value.startsWith('/') && d.tin_mau.length) veMau(o.value.slice(1)); else $('[data-pop-mau]', host).hidden = true; const g = $('[data-goi-y]', host); g.hidden = !!o.value || !g.dataset.chu || !coGoiY(); });
    nghe('keydown', 'textarea[data-chu]', (o, e) => {
      const p = $('[data-pop-mau]', host); if (e.isComposing) return;
      if (e.key === 'Escape' && !p.hidden) { p.hidden = true; e.preventDefault(); e.stopPropagation(); }
      if (e.key === 'Enter' && !e.shiftKey && !dienThoai()) { e.preventDefault(); if (!p.hidden && o.value.startsWith('/')) $('[data-chon-mau]', p)?.click(); else gui(); }
    });
    nghe('keydown', '[data-ghi-chu]', (o, e) => { if (e.key !== 'Enter' || e.shiftKey || e.isComposing) return; e.preventDefault(); const chu = o.value.trim(); if (chu) App.lam(o, async () => { await api.post(G + '/ghi_chu', { id, chu }, LAU(30000)); if (ghiDo.trim() === chu) ghiDo = ''; /* đổi tab lúc đang lưu thì chữ đã sang ô mới, xóa cả ở đó */ for (const x of [o, tat ? null : $('[data-ghi-chu]', host)]) if (x?.value.trim() === chu) { x.value = ''; x.blur(); } vet.viec = null; await xongViec(); }, 'Đã lưu ghi chú'); });
    veSoan(); veKhay(); veHet(); setTimeout(xuong);
    return { id, moi, tai: taiLai, get d() { return d; }, tat: () => { tat = true; NGHE.abort(); } };
  };

  /* ---------- Cột lọc ---------- */
  const TRONG_LOC = { loc: 'het', loai: '', tin: '', so: '', cho: '', the: '', qc: '', tu: '', den: '', kieu: '', nguoi: '', toi: '' };
  const TIEM = [['can', 'Cần làm, chưa có đơn'], ['nong', 'Nóng: cho số, muốn chốt'], ['im', 'Quan tâm nhưng im gần một ngày'], ['don', 'Đã có đơn']];
  const CHO = [['moi', 'Mới nhất trước'], ['lau', 'Đợi phản hồi lâu nhất'], ['doc', 'Đã đọc nhưng chưa trả lời']];
  const KHOANG = () => { const n = homNay(), t = new Date(n + 'T00:00:00').getDay() || 7, d1 = congNgay(n, 1 - t), th = n.slice(0, 8) + '01', cuoi = congNgay(th, -1); return [['Hôm nay', n, n], ['Hôm qua', congNgay(n, -1), congNgay(n, -1)], ['Tuần này', d1, n], ['Tuần trước', congNgay(d1, -7), congNgay(d1, -1)], ['7 ngày trước', congNgay(n, -6), n], ['Tháng này', th, n], ['Tháng trước', cuoi.slice(0, 8) + '01', cuoi], ['30 ngày trước', congNgay(n, -29), n], ['60 ngày trước', congNgay(n, -59), n]]; };

  /* ---------- Màn: chiếm cả trang như Pancake, menu CRM ẩn bằng CSS (.trang-tin-nhan), nút Về CRM trả lại đúng màn đang xem dở ---------- */
  const laChat = h => h.slice(1).split('?')[0] === MAN;
  let manTruoc = laChat(location.hash) ? '' : location.hash;
  addEventListener('hashchange', () => { if (!laChat(location.hash)) manTruoc = location.hash; });
  App.page(MAN, {
    ten: 'Tin nhắn khách', tenMenu: 'Tin nhắn', icon: 'chat', nhom: 'Hằng ngày',
    get quyen() { return App.meta?.du_an?.ket_noi?.chat ? [MAN] : []; },
    async render(el, q) {
      const S = { ...TRONG_LOC, page: '', q: '', id: '', ...Object.fromEntries(Object.entries(q).filter(([k]) => k in TRONG_LOC || ['page', 'q', 'id'].includes(k))), trang: +q.trang || 1, moi_trang: Math.max(20, soDong()) };
      const hoi = them => { const { id, ...r } = S; return api.get(G, { ...r, ...them }); };
      let d = await hoi(), mo = null, hop = null, luot = 0, luotX = 0, veLuc = Date.now(), popK = '';
      const nhoURL = () => { const p = Object.fromEntries(Object.entries({ ...S, loc: S.loc === 'het' ? '' : S.loc, moi_trang: '', trang: S.trang > 1 ? S.trang : '', id: dienThoai() ? '' : S.id }).filter(e => e[1])); history.replaceState(null, '', '#' + MAN + (Object.keys(p).length ? '?' + new URLSearchParams(p) : '')); };
      const RAIL = [['het', icon('chat'), 'Tất cả hội thoại'], ['tiem', h_('sao'), 'Khách tiềm năng'], ['nguoi', icon('nguoi'), 'Lọc theo người phụ trách'], ['bl', h_('bl'), 'Lọc bình luận'], ['tin', h_('thu'), 'Lọc tin nhắn'], ['co', icon('goi'), 'Lọc có số điện thoại'], ['khong', h_('khongSo'), 'Lọc chưa có số điện thoại'], ['cho', h_('gio'), 'Lọc chưa trả lời'], ['ngay', icon('lich'), 'Lọc theo khoảng thời gian'], ['qc', h_('loa'), 'Lọc theo quảng cáo']];
      ve(el, html`<div class="tnk"><div class="dau"><div class="tnk-ve"><button type="button" class="nut" data-ve-crm title="Quay lại CRM" aria-label="Quay lại CRM">${icon('trai')}Về CRM</button><h1>Tin nhắn khách</h1></div><div class="nhom-nut"><select data-page aria-label="Page"></select><button type="button" class="nut" data-bao-may></button>${App.co('khach_giao') ? html`<button type="button" class="nut" data-cho-khach>${icon('dong_ho')}Khách chờ</button>` : ''}${App.co('cd_du_lieu') ? html`<button type="button" class="nut" data-cai>${icon('caidat')}Cài đặt</button>` : ''}</div></div>
        <div data-nhac></div>
        <div class="tnk-ba"><nav class="tnk-rail" aria-label="Lọc hội thoại">${RAIL.map(([k, i, t]) => html`<button type="button" data-ray="${k}" aria-label="${t}" data-chu-goi="${t}">${i}<b class="so" data-so="${k}" hidden></b></button>`)}</nav>
          <div class="tnk-ds"><div class="tnk-tim"><span class="tnk-o-tim">${icon('tim')}<input type="search" data-tim placeholder="Tìm tên, số, nội dung" aria-label="Tìm hội thoại" value="${S.q}"></span><div class="tnk-o-the" data-o-the></div></div><div data-dang-loc></div><div class="tnk-ds-than" data-ds></div></div>
          <div class="tnk-mot" data-mot></div><div class="tnk-pop" data-pop hidden></div></div></div>`);
      on(el, 'click', '[data-ve-crm]', () => { location.hash = manTruoc || '#'; });
      const oDs = $('[data-ds]', el), oMot = $('[data-mot]', el), pop = $('[data-pop]', el);
      const dangThe = () => S.the ? S.the.split('\n') : [];
      const batRay = () => ({ het: S.loc === 'het' && !Object.keys(TRONG_LOC).some(k => k !== 'loc' && k !== 'kieu' && S[k]), tiem: !['het', 'cho'].includes(S.loc), nguoi: !!(S.nguoi || S.toi), bl: S.loai === 'COMMENT', tin: S.loai === 'INBOX' || !!S.tin, co: S.so === '1', khong: S.so === '0', cho: !!S.cho, ngay: !!(S.tu || S.den), qc: !!S.qc });
      const nhanLoc = () => [S.loc !== 'het' && ['loc', S.loc === 'cho' ? 'Chưa bấm Xong' : TIEM.find(t => t[0] === S.loc)?.[1].split(/[:,]/)[0] || 'Khách tiềm năng'], (S.toi || S.nguoi) && ['nguoi', S.toi ? 'Của tôi' : S.nguoi === 'chua' ? 'Chưa ai phụ trách' : App.tenNV(maSale(S.nguoi))], S.loai && ['loai', S.loai === 'COMMENT' ? 'Bình luận' : 'Tin nhắn'], S.tin && ['tin', S.tin === 'chot' ? 'AI báo khách chốt' : 'Chưa đọc'], S.so && ['so', S.so === '1' ? 'Có số' : 'Chưa có số'],
        S.cho && ['cho', S.cho === 'lau' ? 'Chưa trả lời, lâu nhất' : S.cho === 'doc' ? 'Đã đọc, chưa trả lời' : 'Chưa trả lời'], (S.tu || S.den) && ['tu', S.tu === S.den ? fmt.ngay(S.tu) : `${S.tu ? fmt.ngay(S.tu) : '...'} đến ${S.den ? fmt.ngay(S.den) : 'nay'}`], S.qc && ['qc', `${S.qc.split(',').length} quảng cáo`], ...dangThe().map(t => ['the:' + t, t])].filter(Boolean);

      const veDs = () => {
        const t = d.tt, ray = batRay(), so = { tiem: d.dem.can, cho: d.dem.cho, tin: d.dem.chua_doc }; veLuc = Date.now();
        for (const b of $$('[data-ray]', el)) b.setAttribute('aria-pressed', String(ray[b.dataset.ray]));
        for (const s of $$('[data-so]', el)) { const n = so[s.dataset.so]; s.hidden = !n; s.textContent = n > 99 ? '99+' : n || ''; }
        const sp = $('[data-page]', el); ve(sp, html`<option value="">Tất cả Page</option>${d.page.map(p => html`<option value="${p.id}" title="${p.ten}" ${p.id === S.page ? 'selected' : ''}>${App.tenPage(p.ten, p.id)}</option>`)}`); sp.hidden = d.page.length < 2;
        const chon = dangThe(); ve($('[data-o-the]', el), d.the.length ? html`${d.the.slice(0, 9).map(([ten, m]) => html`<button type="button" data-loc-the="${ten}" title="${ten}" aria-label="Lọc thẻ ${ten}" aria-pressed="${String(chon.includes(ten))}" style="--m:${m}"></button>`)}<button type="button" class="them" data-ray="the" aria-label="Tất cả thẻ" title="Tất cả thẻ">${icon('xuong')}</button>` : '');
        const nl = nhanLoc(); ve($('[data-dang-loc]', el), nl.length ? html`<div class="tnk-dang-loc">${nl.map(([k, ten]) => html`<button type="button" data-bo-loc="${k}" aria-label="Bỏ lọc ${ten}">${ten}${icon('dong')}</button>`)}${nl.length > 1 ? html`<button type="button" class="het" data-bo-loc="het">Bỏ hết</button>` : ''}</div>` : '');
        ve($('[data-nhac]', el), html`${t.loi.map(l => html`<p class="nhac do" role="alert">${icon('canh')}<span>${l}</span></p>`)}${t.ai_dung && nho.lay('ai-dung') !== t.ai_dung_luc ? html`<p class="nhac vang">${icon('canh')}<span>AI đọc tin đã dừng. ${t.ai_dung}</span><button type="button" class="nut" data-an-ai>Ẩn</button></p>` : ''}${t.co_page && !t.bat ? html`<p class="nhac vang">${icon('canh')}<span>Đang tắt lấy tin từ Pancake, danh sách không cập nhật.</span></p>` : ''}${t.con > 20 ? html`<p class="nhac">${icon('dong_ho')}<span>Đang tải tin nhắn, còn ${fmt.so(t.con)} hội thoại.</span></p>` : ''}`);
        const cuon = $('.tnk-cuon', oDs)?.scrollTop || 0, tieu = oDs.contains(document.activeElement) && document.activeElement.dataset.hoi;
        ve(oDs, html`${d.tong > S.moi_trang ? phanTrang({ tong: d.tong, trang: d.trang, moi: S.moi_trang }) : ''}<div class="tnk-cuon">${d.ds.length ? d.ds.map(h => dongDS(h, S.id, d.page))
          : !t.co_page ? trong('Chưa nối Pancake', App.co('cd_du_lieu') && App.laChu() ? 'Dán khóa để tin nhắn khách chạy về đây.' : 'Nhờ Chủ hệ thống nối Pancake ở nút Cài đặt của màn này.', App.co('cd_du_lieu') && App.laChu() ? html`<button type="button" class="nut chinh" data-cai>Nối Pancake</button>` : '')
            : S.q || nl.length ? trong('Không có hội thoại nào khớp', nl.length ? 'Bỏ bớt lọc rồi thử lại.' : 'Thử tên hoặc số khác.') : trong('Chưa có hội thoại nào', '')}</div>`);
        const c = $('.tnk-cuon', oDs); c.scrollTop = cuon; if (tieu) $$('[data-hoi]', c).find(b => b.dataset.hoi === tieu)?.focus({ preventScroll: true }); napAnh(c); veBaoMay(el);
      };
      const dongMo = () => { mo?.tat(); mo = null; };
      const trongMot = () => { dongMo(); ve(oMot, html`<div class="tnk-chua-chon">${d.ds.length ? trong('Chọn một khách để xem', '') : ''}</div>`); };
      const docRoi = () => { const h = d.ds.find(r => r.id === S.id); if (h?.chua_doc && mo?.id === S.id && mo.d.gui && ghi()) { h.chua_doc = 0; veDs(); api.post(G + '/doc', { id: h.id }, LAU(30000)).catch(() => { }); } };
      const taiX = async () => {
        const l = ++luotX; if (!S.id) return trongMot(); let m; try { m = await api.get(G + '/xem', { id: S.id }); } catch (e) { if (l === luotX) throw e; }
        if (l !== luotX) return; dongMo(); mo = moHoi(hop ? $('.tnk-hop', hop) : oMot, m, { trongHop: !!hop, sau });
      };
      const xemLoi = e => { S.id = ''; veDs(); trongMot(); App.toast(e.message, 'loi'); };
      const tai = async () => { const l = ++luot, m = await hoi(); if (l !== luot) return; d = m; S.trang = d.trang; veDs(); nhoURL(); };
      const sau = async () => { await tai(); App.hoiChat(); };
      const doiLoc = v => {
        Object.assign(S, v, { trang: v.trang || 1 }); dongPop();
        return App.nap(oDs, tai).then(() => { if (!dienThoai() && !d.ds.some(h => h.id === S.id)) { S.id = d.ds[0]?.id || ''; veDs(); nhoURL(); return taiX(); } }).catch(e => App.toast(e.message, 'loi'));
      };

      /* Bảng chọn của từng mục lọc, mở cạnh cột lọc; điện thoại thì trượt từ dưới lên */
      const dongPop = () => { pop.hidden = true; popK = ''; };
      const chonMot = (tieu, khoa, ds, gt) => html`<h4>${tieu}</h4>${ds.map(([k, t]) => html`<label class="tnk-chon"><input type="radio" name="p-${khoa}" value="${k}" ${k === gt ? 'checked' : ''}>${t}</label>`)}`;
      const moPop = async (k, nut) => {
        if (popK === k) return dongPop(); popK = k; let nd;
        if (k === 'tiem') nd = chonMot('Khách tiềm năng', 'loc', [['het', 'Tất cả hội thoại'], ...TIEM], S.loc);
        else if (k === 'cho') nd = chonMot('Lọc chưa trả lời', 'cho', [['', 'Không lọc'], ...CHO], S.cho);
        else if (k === 'tin') nd = chonMot('Lọc tin nhắn', 'tin', [['', 'Không lọc'], ['inbox', 'Chỉ tin nhắn, bỏ bình luận'], ['chua_doc', 'Chưa đọc'], ...(d.tt.ai ? [['chot', 'AI báo khách muốn chốt']] : [])], S.tin || (S.loai === 'INBOX' ? 'inbox' : ''));
        else if (k === 'nguoi') nd = chonMot('Người phụ trách', 'nguoi', [['', 'Tất cả nhân viên'], ['toi', 'Khách của tôi'], ['chua', 'Chưa ai phụ trách'], ...(App.co('xem_het') ? dsSale(S.nguoi).filter(([i]) => i !== App.me.id).map(([i, t]) => [String(i), t]) : [])], S.toi ? 'toi' : S.nguoi);
        else if (k === 'the') { const c = dangThe(); nd = html`<h4>Lọc theo thẻ</h4><div class="tnk-luoi-the">${d.the.map(([ten, m]) => html`<button type="button" data-loc-the="${ten}" aria-pressed="${String(c.includes(ten))}" style="${mauThe(m)}">${ten}</button>`)}</div>`; }
        else if (k === 'ngay') nd = html`<div class="tnk-pop-ngay"><div class="tnk-khoang">${KHOANG().map(([t, a, b]) => html`<button type="button" data-khoang="${a} ${b}" aria-pressed="${String(S.tu === a && S.den === b)}">${t}</button>`)}</div><div><h4>Khoảng thời gian</h4><div class="tnk-hai-ngay">${o('Từ ngày', oNgay('tu', S.tu, { max: homNay() }))}${o('Đến ngày', oNgay('den', S.den, { max: homNay() }))}</div>
          <div class="tab" role="group">${[['', 'Thời gian cập nhật'], ['tao', 'Thời gian tạo']].map(([v, t]) => html`<button type="button" data-kieu="${v}" aria-pressed="${String(S.kieu === v)}">${t}</button>`)}</div><div class="nhom-nut"><button type="button" class="nut chinh" data-loc-ngay>Lọc</button></div></div></div>`;
        else nd = html`<h4>Nguồn quảng cáo</h4><p class="mo">Đang tải...</p>`;
        pop.className = 'tnk-pop ' + k; ve(pop, nd); pop.hidden = false;
        if (!dienThoai()) { const r = nut.getBoundingClientRect(), g = pop.parentElement.getBoundingClientRect(); pop.style.left = (k === 'the' ? 62 : r.right - g.left + 6) + 'px'; pop.style.top = Math.max(6, Math.min(k === 'the' ? r.bottom - g.top + 8 : r.top - g.top, g.height - pop.offsetHeight - 8)) + 'px'; } else pop.style.left = pop.style.top = '';
        if (k !== 'qc') return;
        let r; try { r = await api.get(G + '/nguon'); } catch (e) { dongPop(); return App.toast(e.message, 'loi'); } if (popK !== 'qc') return;
        const chon = new Set(S.qc ? S.qc.split(',') : []);
        const veQC = tim => { const t = boDau(tim); ve($('[data-ds-qc]', pop), (ds => ds.length ? html`${ds.slice(0, 80).map(a => html`<label class="tnk-qc"><input type="checkbox" value="${a.id}" ${chon.has(a.id) ? 'checked' : ''}><span><b>${a.ten || 'Quảng cáo Facebook'}</b><small class="cat">${a.camp || a.id}</small></span><small class="so">${fmt.so(a.so)} khách<br>${a.don ? `${fmt.so(a.don)} có đơn` : 'chưa có đơn'}</small></label>`)}` : html`<p class="mo">Không có quảng cáo nào khớp</p>`)(r.ds.filter(a => !t || boDau(`${a.ten} ${a.camp} ${a.id}`).includes(t)))); };
        ve(pop, r.ds.length ? html`<h4>Nguồn quảng cáo</h4><input type="search" data-tim-qc placeholder="Tìm tên hoặc ID quảng cáo" aria-label="Tìm quảng cáo"><div class="tnk-ds-qc" data-ds-qc></div><div class="tnk-chan-pop"><small class="mo">Chọn nhiều thì lấy khách từ bất kỳ quảng cáo nào đã chọn</small><button type="button" class="nut chinh" data-loc-qc>Lọc</button></div>` : html`<h4>Nguồn quảng cáo</h4><p class="mo">Chưa có khách nào đến từ quảng cáo.</p>`);
        if (r.ds.length) { veQC(''); $('[data-tim-qc]', pop).addEventListener('input', e => veQC(e.target.value)); pop.style.top = Math.max(6, Math.min(pop.offsetTop, pop.parentElement.clientHeight - pop.offsetHeight - 8)) + 'px'; on(pop, 'change', '.tnk-qc input', i => { i.checked ? chon.add(i.value) : chon.delete(i.value); }); $('[data-loc-qc]', pop).addEventListener('click', () => doiLoc({ qc: [...chon].join(',') })); }
      };
      on(el, 'click', '[data-ray]', b => {
        const k = b.dataset.ray;
        if (k === 'het') return doiLoc({ ...TRONG_LOC }); if (k === 'bl') return doiLoc({ loai: S.loai === 'COMMENT' ? '' : 'COMMENT', tin: '' });
        if (k === 'co' || k === 'khong') { const v = k === 'co' ? '1' : '0'; return doiLoc({ so: S.so === v ? '' : v }); }
        moPop(k, b);
      });
      on(pop, 'change', '.tnk-chon input', i => { const k = i.name.slice(2), v = i.value; doiLoc(k === 'nguoi' ? { toi: v === 'toi' ? '1' : '', nguoi: v === 'toi' ? '' : v } : k === 'tin' ? { loai: v ? 'INBOX' : '', tin: v === 'inbox' ? '' : v } : { [k]: v }); });
      on(pop, 'click', '[data-khoang]', b => { const [tu, den] = b.dataset.khoang.split(' '); doiLoc({ tu, den }); });
      on(pop, 'click', '[data-kieu]', b => { S.kieu = b.dataset.kieu; $$('[data-kieu]', pop).forEach(x => x.setAttribute('aria-pressed', String(x === b))); });
      on(pop, 'click', '[data-loc-ngay]', () => { const tu = $('[name=tu]', pop).value, den = $('[name=den]', pop).value; if (tu && den && tu > den) return App.toast('Ngày bắt đầu phải trước ngày kết thúc', 'loi'); doiLoc({ tu, den }); });
      on(el, 'click', '[data-loc-the]', b => { const t = b.dataset.locThe, c = dangThe(); doiLoc({ the: (c.includes(t) ? c.filter(x => x !== t) : [...c, t]).join('\n') }); });
      on(el, 'click', '[data-bo-loc]', b => { const k = b.dataset.boLoc; doiLoc(k === 'het' ? { ...TRONG_LOC } : k === 'loc' ? { loc: 'het' } : k === 'nguoi' ? { nguoi: '', toi: '' } : k === 'tu' ? { tu: '', den: '' } : k.startsWith('the:') ? { the: dangThe().filter(t => t !== k.slice(4)).join('\n') } : { [k]: '' }); });
      el.addEventListener('pointerdown', e => { if (!pop.hidden && !pop.contains(e.target) && !e.target.closest('[data-ray]')) dongPop(); });
      el.addEventListener('keydown', e => { if (e.key === 'Escape' && !pop.hidden) dongPop(); });
      on(el, 'click', '.phan-trang [data-trang]', b => doiLoc({ trang: +b.dataset.trang }));
      on(el, 'change', '.phan-trang [name=moi]', s => doiLoc({ moi_trang: +s.value }));
      on(el, 'change', '[data-page]', s => doiLoc({ page: s.value }));
      $('[data-tim]', el).addEventListener('input', tre(e => doiLoc({ q: e.target.value.trim() }), 350));
      const moCho = ngay => App.moChoKhach({ ngay, sau: () => tai().catch(() => { }) }); on(el, 'click', '[data-cho-khach]', () => moCho()); if (q.ca && App.co('khach_giao')) moCho(q.ca);
      on(el, 'click', '[data-an-ai]', () => { nho.dat('ai-dung', d.tt.ai_dung_luc); veDs(); });
      on(el, 'click', '[data-cai]', () => moCai(() => tai().catch(() => { })));
      on(el, 'click', '[data-bao-may]', batBaoMay);
      const moHop = async () => {
        const h = d.ds.find(r => r.id === S.id);
        hop = App.modal({ tieuDe: h?.ten || 'Tin nhắn', keo: true, rong: 'tnk-keo', than: html`<div class="tnk-hop"></div>`, mo: g => { hop = g; } });
        hop.addEventListener('close', () => { dongMo(); hop = null; S.id = ''; veDs(); });
        try { await taiX(); docRoi(); } catch (e) { hop?.close(); App.toast(e.message, 'loi'); }
      };
      on(oDs, 'click', '[data-hoi]', b => {
        S.id = b.dataset.hoi; $$('[data-hoi]', oDs).forEach(e => e.setAttribute('aria-current', String(e === b)));
        if (dienThoai()) return App.lam(b, moHop);
        nhoURL(); App.nap(oMot, taiX).then(docRoi).catch(xemLoi);
      });

      if (!S.id && !dienThoai()) S.id = d.ds[0]?.id || '';
      veDs(); trongMot();
      if (S.id && dienThoai()) setTimeout(moHop); else if (S.id) await taiX().catch(xemLoi);
      /* Đang mở màn thì tự lấy tin mới. Máy chủ chỉ trả danh sách khi có gì đổi, nên hỏi dày mà vẫn nhẹ */
      const nhip = setInterval(async () => {
        if (!el.isConnected) { dongMo(); return clearInterval(nhip); } if (document.hidden) return;
        const l = luot; let m; try { const { id, ...r } = S; m = await api._goi(G + '?' + new URLSearchParams(Object.entries({ ...r, ban: d.ban }).filter(e => e[1]))); } catch { return; }
        if (l !== luot || !el.isConnected) return; if (m.cu) { if (Date.now() - veLuc > 60000) veDs(); return; }
        d = m; veDs(); if (mo) mo.tai().catch(() => { });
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
  /* Số và lời báo đi theo nhịp chung của trang (App.nhip). Gọi riêng khi vừa xử lý xong một khách để số đổi ngay */
  App.baoRaMay = () => !!App.pages[MAN] && App.duocVao(MAN) && nho.lay('chat-bao') === '1' && window.Notification?.permission === 'granted';
  App.hoiChat = async () => { if (App.me && App.pages[MAN] && App.duocVao(MAN) && !App.choDangNhap) try { App.nhanChat(await api._goi(G + '/dem')); } catch { /* nhịp sau có số */ } };
  App.nhanChat = r => {
    if (!App.pages[MAN] || !App.duocVao(MAN)) return;
    for (const b of $$(`[data-dem="${MAN}"]`)) { b.textContent = r.can || ''; b.title = r.can ? `${r.can} khách cần làm` : ''; b.classList.toggle('do', r.nong > 0); }
    const moi = r.bao.filter(b => b.id > daBao); App.chatCuoi = r.cuoi; daBao = Math.max(daBao, r.cuoi);
    const dau = lanDau; lanDau = false;
    if (!moi.length || App.hien === MAN && dau) return;
    /* Một khách nhiều lời báo thì chỉ nói lời mới nhất */
    const khach = [...new Map([...moi].reverse().map(b => [b.hoi_id, b])).values()], b = khach.at(-1), mo = () => { App.diToi(MAN, khach.length === 1 ? { id: b.hoi_id } : { loc: 'can' }); };
    if (nho.lay('chat-bao') === '1' && window.Notification?.permission === 'granted' && document.hidden) {
      try { const n = new Notification(khach.length === 1 ? `Có khách ${b.cau}` : `${khach.length} khách tiềm năng cần làm`, { tag: 'chat-' + document.documentElement.dataset.ma, icon: '/img/bieu-tuong-trang.png' }); n.onclick = () => { window.focus(); mo(); n.close(); }; } catch { /* điện thoại không cho mở kiểu này */ }
    }
    if (App.hien !== MAN && !$('dialog[open]')) App.toast(khach.length === 1 ? `${b.ten || 'Khách'} ${b.cau}` : `${khach.length} khách tiềm năng cần làm`, 'ok', { lau: 9000, nut: [['Xem', mo]] });
  };

  /* ---------- Cài đặt ---------- */
  const moCai = async xong => {
    let c, tk = null; /* tk: {khoa, ds, chon} trong lúc chọn Page, chỉ nằm ở trang này */
    try { c = await api.get(G + '/cai'); } catch (e) { return App.toast(e.message, 'loi'); }
    const nv = App.meta.users.filter(u => u.active), tien = () => App.co('cd_tien');
    const veCai = () => html`<section class="tnk-cai"><div class="khoi-dau"><h3>1. Nối Page Pancake</h3>${c.page.length ? html`<label class="cong-tac"><input type="checkbox" data-bat ${c.bat ? 'checked' : ''} ${tien() ? '' : 'disabled'}>Lấy tin nhắn về CRM</label>` : ''}</div>
        ${c.page.map(p => html`<div class="tnk-pg"><div><b>${p.ten}</b><small class="${p.loi ? 'tnk-loi' : 'mo'}">${p.loi || (p.luc ? `Cập nhật ${luc(p.luc)}, ${fmt.so(p.so)} hội thoại` : 'Chưa lấy lần nào')}</small></div><label class="cong-tac"><input type="checkbox" data-pg="${p.id}" ${p.bat ? 'checked' : ''} ${tien() ? '' : 'disabled'} aria-label="Lấy tin Page ${p.ten}"></label>${App.laChu() ? html`<button type="button" class="nut-icon" data-go="${p.id}" aria-label="Gỡ Page ${p.ten}">${icon('xoa')}</button>` : ''}</div>`)}
        ${c.page.length ? html`<label class="cong-tac tnk-cho-gui"><input type="checkbox" data-cho-gui ${c.gui ? 'checked' : ''} ${tien() ? '' : 'disabled'}>Cho nhân viên trả lời, gắn thẻ, ghi chú từ CRM</label>` : ''}${tien() || !c.page.length ? '' : html`<p class="mo">${App.chiTien}</p>`}
        ${tk ? html`<div class="tnk-chon"><div class="khoi-dau"><b>Chọn Page cần nối</b><small>Đã chọn ${tk.chon.size}/${tk.ds.length}</small></div>
          ${tk.ds.length > 8 ? html`<input data-tk-tim value="${tk.tim}" placeholder="Tìm tên Page" aria-label="Tìm tên Page" autocomplete="off">` : ''}
          <div class="tnk-chon-ds">${tk.ds.map(p => html`<label data-ten="${boDau(p.ten)}"><input type="checkbox" data-tk-chon="${p.id}" ${tk.chon.has(p.id) ? 'checked' : ''}><span class="cat">${p.ten}</span><small>${p.da ? 'Đã nối' : p.co ? 'Sẵn khóa' : 'CRM tạo khóa'}${p.so ? `, ${fmt.so(p.so)} đơn 30 ngày` : ''}</small></label>`)}</div>
          ${tk.ds.some(p => tk.chon.has(p.id) && !p.co) ? html`<p class="tnk-nhanh">Page ghi "CRM tạo khóa" sẽ được tạo khóa mới. Nếu Page đó đang nối với phần mềm khác bằng khóa cũ thì bên kia phải dán lại khóa.</p>` : ''}
          <div class="tnk-chon-nut"><button type="button" class="nut" data-tk-huy>Quay lại</button><button type="button" class="nut chinh" data-tk-noi ${tk.chon.size ? '' : 'disabled'}>${tk.chon.size ? `Nối ${tk.chon.size} Page` : 'Chọn Page để nối'}</button></div></div>` : ''}
        ${App.laChu() ? html`<details class="tnk-them" ${tk ? 'hidden' : ''} ${c.page.length ? '' : 'open'}><summary>${c.page.length ? 'Thêm Page, đổi khóa' : 'Dán khóa để nối'}</summary>
          <p class="tnk-nhanh"><b>Cách nhanh, nối mọi Page một lần.</b> Trong Pancake: bấm tên tài khoản, Personal Settings, API Access Token. Khóa này chỉ dùng một lần để lấy khóa từng Page, CRM không lưu.</p>
          <div class="tnk-hang"><input type="text" class="o-khoa" autocomplete="off" spellcheck="false" autocapitalize="none" data-1p-ignore data-lpignore="true" data-k-tk placeholder="Khóa tài khoản" aria-label="Khóa tài khoản Pancake"><button type="button" class="nut chinh" data-lay-page>Lấy các Page</button></div>
          <p class="tnk-nhanh"><b>Hoặc nối từng Page.</b> Trong Pancake: chọn Page, Settings, Tools, Public API access token.</p>
          <div class="tnk-hang ba"><input data-k-id list="tnk-goi-y" placeholder="Mã Page" aria-label="Mã Page" autocomplete="off"><datalist id="tnk-goi-y">${c.goi_y.map(g => html`<option value="${g.id}">${g.ten || 'Page'}, ${g.so} đơn 30 ngày qua</option>`)}</datalist><input data-k-ten placeholder="Tên Page" aria-label="Tên Page" maxlength="120" autocomplete="off"><input type="text" class="o-khoa" autocomplete="off" spellcheck="false" autocapitalize="none" data-1p-ignore data-lpignore="true" data-k-pg placeholder="Khóa Page" aria-label="Khóa Page"><button type="button" class="nut" data-luu-page>Nối</button></div></details>` : html`<p class="mo">Thêm, gỡ Page: chỉ Chủ hệ thống làm được, ngay ở hộp này.</p>`}</section>
      <section class="tnk-cai"><div class="khoi-dau"><h3>2. AI đọc tin, soạn đơn</h3><label class="cong-tac"><input type="checkbox" data-ai-bat ${c.ai.bat ? 'checked' : ''} ${tien() || c.ai.bat ? '' : 'disabled'}>${c.ai.bat ? 'Đang bật' : 'Đang tắt'}</label></div>
        ${c.ai.dung ? html`<p class="nhac vang">${icon('canh')}<span>${c.ai.dung}</span></p>` : ''}
        <p class="mo">Bật lên là nội dung chat được gửi sang Claude (Anthropic) để đọc. CRM bỏ tên khách, che số điện thoại, email và dòng địa chỉ trước khi gửi, nhưng cách viết lạ có thể lọt. Opus lưu nội dung 30 ngày theo quy định của Anthropic. Chưa bật vẫn có lọc khách tiềm năng và lời báo.</p>
        <div class="luoi">${!App.laChu() ? o('Khóa Claude', html`<span class="mo">${c.ai.khoa ? `Đã có, đuôi ${c.ai.khoa}. ` : 'Chưa có. '}${App.chiChu}</span>`, { ca: true }) : o('Khóa Claude', html`<input type="text" class="o-khoa" autocomplete="off" spellcheck="false" autocapitalize="none" data-1p-ignore data-lpignore="true" data-ai-khoa placeholder="${c.ai.khoa ? `Đã có, đuôi ${c.ai.khoa}` : 'Dán khóa bắt đầu bằng sk-ant-'}">`, { ca: true })}
          ${o('Loại AI', html`<select data-ai-model ${tien() ? '' : 'disabled'}>${c.ai.models.map(([k, t]) => html`<option value="${k}" ${k === c.ai.model ? 'selected' : ''}>${t}</option>`)}</select>`)}${o('Trần mỗi ngày (USD)', html`<input type="number" data-ai-usd min="0.1" max="200" step="0.5" value="${c.ai.tran_usd}" ${tien() ? '' : 'disabled'}>`, tien() ? {} : { goi: App.chiTien })}</div>
        <details class="tnk-them tnk-cach"><summary>Cách tư vấn AI làm theo${c.ai.cach_rieng ? ' (đã sửa)' : ''}</summary>
          <p class="tnk-nhanh">AI dùng phần này khi soạn câu trả lời cho nhân viên. Đừng ghi giá hay mức giảm theo đợt, AI lấy giá từ danh mục. Xóa trắng rồi lưu để về bản mẫu.</p>
          <textarea data-ai-cach maxlength="6000" aria-label="Cách tư vấn AI làm theo">${c.ai.cach}</textarea></details>
        <div class="tnk-chi"><span class="so">Hôm nay ${fmt.so(c.ai.nay.lan)} lượt, ${c.ai.nay.usd.toFixed(2)} USD. Tháng này ${fmt.so(c.ai.thang.lan)} lượt, ${c.ai.thang.usd.toFixed(2)} USD</span><button type="button" class="nut chinh" data-ai-luu>Lưu</button></div>${ChatSoan.khungDo()}</section>
      ${c.nv.length ? html`<section class="tnk-cai"><div class="khoi-dau"><h3>3. Ai là ai</h3><small>Để khách giao cho ai bên Pancake thì người đó nhận báo trong CRM</small></div>${c.nv.map(n => html`<div class="tnk-nv"><span class="cat">${n.ten || 'Không tên'}</span><select data-nv="${n.id}" aria-label="Nhân viên CRM của ${n.ten}"><option value="">Chưa nối</option>${nv.map(u => html`<option value="${u.id}" ${u.id === n.uid ? 'selected' : ''}>${u.name}</option>`)}</select></div>`)}</section>` : ''}
      <p class="mo tnk-ghi">CRM không bao giờ tự nhắn khách, chỉ gửi khi nhân viên bấm. Nội dung tin tự xóa sau ${c.giu} ngày.</p>`;
    const g = App.modal({ tieuDe: 'Cài đặt tin nhắn khách', keo: true, than: html`<div data-cai-than>${veCai()}</div>` }), than = $('[data-cai-than]', g);
    const lai = async () => { const mo = $('.tnk-them', than)?.open, cach = $('.tnk-cach', than)?.open; c = await api.get(G + '/cai'); ve(than, veCai()); if (mo) $('.tnk-them', than).open = c.page.length === 0; if (cach) $('.tnk-cach', than).open = true; };
    const gui = (b, duong, body, cau) => App.lam(b, async () => { try { await api.post(G + '/cai/' + duong, body, LAU(40000)); } finally { await lai(); } }, cau);
    const v = s => $(s, than).value.trim();
    g.addEventListener('close', () => xong?.()); ChatSoan.ganDo(than);
    on(than, 'change', '[data-bat]', i => gui(i, 'bat', { bat: i.checked }, i.checked ? 'Đang lấy tin nhắn, vài phút là đủ' : 'Đã tắt lấy tin nhắn'));
    on(than, 'change', '[data-cho-gui]', i => gui(i, 'gui', { bat: i.checked }, i.checked ? 'Đã cho trả lời từ CRM' : 'Đã tắt trả lời từ CRM'));
    on(than, 'change', '[data-pg]', i => gui(i, 'page_doi', { id: i.dataset.pg, bat: i.checked }, 'Đã lưu'));
    on(than, 'click', '[data-go]', async b => { if (await App.hoiMk('Gỡ Page này?', { nut: 'Gỡ', nguy: true, giaiThich: 'CRM bỏ khóa và ngừng lấy tin mới. Tin đã lấy vẫn còn tới khi hết hạn giữ.' }, mat_khau => api.post(G + '/cai/page_doi', { id: b.dataset.go, bo: true, mat_khau }, LAU(40000)))) { App.toast('Đã gỡ'); await lai(); } });
    on(than, 'click', '[data-lay-page]', b => App.lam(b, async () => {
      const khoa = v('[data-k-tk]'), r = await api.post(G + '/cai/tai_khoan', { khoa }, LAU(40000));
      tk = { khoa, ds: r.page, tim: '', chon: new Set(r.page.filter(p => p.so && !p.da).map(p => p.id)) }; ve(than, veCai());
    }));
    const locPage = () => { for (const l of $$('.tnk-chon-ds label', than)) l.hidden = !l.dataset.ten.includes(boDau(tk.tim.trim())); };
    on(than, 'input', '[data-tk-tim]', i => { tk.tim = i.value; locPage(); });
    on(than, 'change', '[data-tk-chon]', i => {
      tk.chon[i.checked ? 'add' : 'delete'](i.dataset.tkChon); const cu = $('.tnk-chon-ds', than).scrollTop, id = i.dataset.tkChon;
      ve(than, veCai()); locPage(); $('.tnk-chon-ds', than).scrollTop = cu; $(`[data-tk-chon="${CSS.escape(id)}"]`, than)?.focus({ preventScroll: true });
    });
    on(than, 'click', '[data-tk-huy]', () => { tk = null; ve(than, veCai()); });
    on(than, 'click', '[data-tk-noi]', async () => {
      let r; if (!await App.hoiMk(`Nối ${tk.chon.size} Page`, { nut: 'Nối' }, async mat_khau => { r = await api.post(G + '/cai/tai_khoan', { khoa: tk.khoa, chon: [...tk.chon], mat_khau }, LAU(90000)); })) return;
      if (r.co.length) tk = null; await lai();
      const hong = r.hong.length ? `${r.hong.length} Page chưa nối được. ${r.hong[0].ten}: ${r.hong[0].vi}` : '';
      App.toast(r.co.length ? `Đã nối ${r.co.length} Page. ${hong || (c.bat ? 'Đang lấy tin nhắn' : 'Bật "Lấy tin nhắn về CRM" để bắt đầu')}` : hong, r.co.length ? 'ok' : 'loi', { lau: 9000 });
    });
    on(than, 'click', '[data-luu-page]', b => gui2(b));
    const gui2 = async () => {
      const p = { id: v('[data-k-id]'), ten: v('[data-k-ten]'), khoa: v('[data-k-pg]') };
      if (await App.hoiMk('Lưu khóa Page', { nut: 'Lưu khóa', giaiThich: 'CRM hỏi thử Pancake trước, khóa dùng được mới lưu.' }, mat_khau => api.post(G + '/cai/page', { ...p, mat_khau }, LAU(40000)))) { App.toast('Đã nối Page'); await lai(); }
    };
    const aiThan = bat => ({ bat, model: v('[data-ai-model]'), tran_usd: v('[data-ai-usd]'), khoa: $('[data-ai-khoa]', than)?.value.trim() || undefined });
    /* Có dán khóa mới thì hỏi mật khẩu, chỉ sửa phần khác thì không */
    const guiAi = async (nut, body, cau) => { if (!body.khoa) return gui(nut, 'ai', body, cau); const xong = await App.hoiMk('Lưu khóa Claude', { nut: 'Lưu khóa', giaiThich: 'CRM hỏi thử Claude trước, khóa dùng được mới lưu.' }, mat_khau => api.post(G + '/cai/ai', { ...body, mat_khau }, LAU(40000))); if (xong) { App.toast(cau); await lai(); } else if (nut.type === 'checkbox') nut.checked = c.ai.bat; };
    on(than, 'change', '[data-ai-bat]', i => guiAi(i, aiThan(i.checked), i.checked ? 'Đã bật AI đọc tin' : 'Đã tắt AI'));
    on(than, 'click', '[data-ai-luu]', b => guiAi(b, { ...aiThan(c.ai.bat), cach: v('[data-ai-cach]') }, $('[data-ai-khoa]', than)?.value.trim() ? 'Khóa dùng được, đã lưu' : 'Đã lưu'));
    on(than, 'change', '[data-nv]', s => gui(s, 'nv', { id: s.dataset.nv, uid: s.value }, 'Đã nối'));
  };
})();
