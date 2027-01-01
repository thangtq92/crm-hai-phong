'use strict';
/* Tab 360 độ trong hồ sơ khách: ba việc nên làm, năm nhóm số, sở thích, điều khách ngại, hội thoại, diễn biến. Số liệu và luật ở crm/khach_360.py.
   Con số, nhận định nào cũng bấm được để xem căn cứ, bấm tiếp căn cứ thì mở đúng đơn, đúng hội thoại, đúng lần gọi. */
(() => {
  const HINH = { tin: 'chat', nhan: 'chat', goi: 'goi', don: 'don', hoan: 'lui', viec: 'lich', su_co: 'canh', ho_so: 'nguoi', ghi: 'sua' };
  const TEN = { tin: 'Tin nhắn', goi: 'Lần liên hệ', don: 'Đơn hàng', viec: 'Việc', su_co: 'Sự cố', ho_so: 'Hồ sơ' };
  const LOC = [['', 'Tất cả'], ['don', 'Mua hàng'], ['tin', 'Tin nhắn'], ['goi', 'Liên hệ'], ['hoan', 'Hoàn, hủy'], ['viec', 'Mốc chăm']];
  const NHOM = { nhan: 'goi', ghi: 'goi', su_co: 'hoan' }; /* dòng nào thuộc nút lọc nào khi khác tên */
  const DAU = 12, MUC = { nong: ['Nóng', 'xau'], am: ['Quan tâm', 'chu-y'] };
  const luc = s => !s ? '' : fmt.ngay(s) + (s.length > 10 && s.slice(11, 16) !== '00:00' ? ` ${s.slice(11, 16)}` : '');
  const daQua = s => { const n = soNgay(s.slice(0, 10), homNay()); return n <= 0 ? 'hôm nay' : n === 1 ? 'hôm qua' : n < 60 ? `${n} ngày trước` : fmt.ngay(s); };

  App.khach360 = async (S, host) => {
    let d;
    try { d = await api.get('/api/khach/360', { id: S.id }); }
    catch (e) { if (host.isConnected && S.tab === '360') ve(host, trong('Chưa mở được phần này', e.message, html`<button type="button" class="nut" data-tab="360">Thử lại</button>`)); return; }
    if (!host.isConnected || S.tab !== '360') return;
    const can = []; /* căn cứ của từng nhận định, nút chỉ giữ số thứ tự */
    const giu = ds => can.push(ds) - 1, ghi = App.co('ghi') && !S.d.khach.dnc, vaoTin = App.duocVao('tin-nhan');
    let loc = '', het = false;

    const dongCan = c => {
      const mo = c.loai !== 'tin' || (vaoTin && c.hoi), than = html`${icon(HINH[c.loai])}<span class="hs-gian"><span>${c.loai === 'tin' ? html`“${c.chu || 'Ảnh hoặc nhãn dán'}”` : c.chu || TEN[c.loai]}</span><small>${[TEN[c.loai], luc(c.luc)].filter(Boolean).join(', ')}</small></span>`;
      return html`<li>${mo ? html`<button type="button" data-k3-mo="${c.loai}" data-id="${c.id}" data-hoi-thoai="${c.hoi || ''}" title="Mở chỗ gốc">${than}${icon('phai')}</button>` : html`<div>${than}</div>`}</li>`;
    };
    const veCan = ds => html`<ul class="k3-can">${ds.map(dongCan)}</ul>`;
    const the = (t, chu = t.ten) => html`<button type="button" class="k3-the" data-k3-can="${giu(t.can_cu)}" aria-expanded="false" title="Xem căn cứ">${chu}${t.so ? html`<small class="so">${fmt.so(t.so)}</small>` : ''}</button>`;
    const hang = (ten, noi) => noi ? html`<div class="k3-hang"><dt>${ten}</dt><dd>${noi}</dd></div>` : '';

    /* ---------- Ba việc nên làm ---------- */
    const TEN_NUT = { tin: ['Mở tin nhắn', 'chat'], goi: ['Gọi khách', 'goi'], don: ['Lên đơn', 'don'], sua: ['Ghi vào hồ sơ', 'sua'], su_co: ['Xem sự cố', 'canh'] };
    const nutViec = v => {
      if (!ghi) return '';
      let n = v.nut;
      if (n === 'tin' && !(vaoTin && v.hoi)) n = 'goi';
      if (n === 'don' && (!App.lenDon() || S.d.chan_ban.length)) n = 'goi';
      const [ten, ic] = TEN_NUT[n];
      return n === 'goi' && !App.duocVao('tro-ly') ? html`<button class="nut be" ${nutBamGoi(S.d.khach.phone, { ten: S.d.khach.name, id: S.d.khach.id })}>${icon(ic)}${ten}</button>` : html`<button type="button" class="nut be" data-k3-lam="${n}" data-hoi-thoai="${v.hoi || ''}">${icon(ic)}${ten}</button>`;
    };
    const veViec = () => html`<section class="k3-viec" aria-label="Việc nên làm"><h3>${d.goi_y.length > 1 ? `${d.goi_y.length} việc nên làm với khách này` : 'Việc nên làm với khách này'}</h3>
      ${d.goi_y.length ? html`<ol>${d.goi_y.map(v => html`<li class="${v.gap ? 'gap' : ''}"><div class="hs-gian"><b>${v.ten}</b><p>${v.lam}</p>${v.noi ? html`<p class="k3-noi">${v.noi}</p>` : ''}
        <div class="k3-nut">${nutViec(v)}${v.noi && ghi ? html`<button type="button" class="nut be" data-k3-chep="${v.noi}">${icon('chep')}Chép lời nhắn</button>` : ''}<button type="button" class="nut be phu" data-k3-can="${giu(v.can_cu)}" aria-expanded="false">Vì sao (${v.can_cu.length})</button></div><div data-k3-noi></div></div></li>`)}</ol>`
        : html`<p class="mo">${d.tu_choi ? 'Khách đã từ chối liên hệ, không gọi, không nhắn.' : 'Chưa có đủ dữ liệu để gợi ý.'}</p>`}</section>`;

    /* ---------- Năm nhóm số ---------- */
    const { mua, chat, goi, hoan, cham } = d.so;
    const o = (k, ten, so, phu, xau) => html`<button type="button" data-k3-loc="${k}" title="Xem trong Diễn biến"><small>${ten}</small><b class="so ${xau ? 'do' : ''}">${so}</b><small>${phu}</small></button>`;
    const veSo = () => html`<div class="k3-so">
      ${o('don', 'Mua hàng', mua.don ? fmt.tien(mua.tien) : 'Chưa mua', mua.don ? `${mua.don} đơn, trung bình ${fmt.tien(mua.tb)}` : mua.cuoi ? 'Đơn đang đi' : '')}
      ${o('tin', 'Tin nhắn', chat.hoi ? `${fmt.so(chat.tin)} tin` : 'Chưa có', chat.cuoi ? `Nhắn ${daQua(chat.cuoi)}` : '')}
      ${o('goi', 'Cuộc gọi', goi.so ? `${goi.nghe}/${goi.so} nghe` : 'Chưa gọi', goi.cuoi ? `Gọi ${daQua(goi.cuoi)}` : '')}
      ${o('hoan', 'Hoàn hàng', hoan.tl == null ? 'Chưa có' : `${hoan.tl}%`, [hoan.tl != null && `Nhận ${hoan.nhan}, hoàn ${hoan.hoan}`, hoan.huy && `hủy ${hoan.huy}`, hoan.theo_crm && 'theo đơn trong CRM'].filter(Boolean).join(', '), hoan.muc === 2)}
      ${o('viec', 'Mốc chăm', cham.tre ? `${cham.tre} trễ` : `${cham.cho} đang chờ`, `Đã làm ${cham.xong}`, cham.tre)}</div>`;

    /* ---------- Sở thích ---------- */
    const t = d.thich, cao = Math.max(1, ...d.gio.buoi.map(b => b.tin + b.don + b.nghe));
    const veGio = () => cao < 2 && !d.gio.hop ? '' : html`<div class="k3-gio" role="img" aria-label="Số lần khách nhắn, đặt hàng, nghe máy theo buổi">${[1, 2, 3, 4, 0].map(i => d.gio.buoi[i]).map(b => { const n = b.tin + b.don + b.nghe; return html`<span class="${b.ten === d.gio.hop ? 'k3-hop' : ''}" title="Nhắn ${b.tin}, đặt hàng ${b.don}, nghe máy ${b.nghe}, không nghe ${b.nho}"><b class="so">${n || ''}</b><i style="height:${Math.round(n / cao * 34) + 2}px"></i><small>${b.ten.split(' ')[1]}</small></span>`; })}</div>`;
    const veThich = () => {
      const g = t.gia, ds = [
        hang('Màu', t.mau.length && t.mau.map(x => the(x))), hang('Size', (t.size.length || t.so_do) && html`${t.size.map(x => the(x))}${t.so_do ? the(t.so_do) : ''}`),
        hang('Món đã mua', t.mon.length && t.mon.map(x => the(x))), hang('Đang hỏi', t.hoi_mon.length && t.hoi_mon.map(x => the(x))),
        hang('Mức giá', (g || t.ngan_sach) && html`<span>${[g && (g.thap === g.cao ? `${fmt.tien(g.giua)} một món` : `${fmt.tien(g.thap)} tới ${fmt.tien(g.cao)} một món, hay lấy ${fmt.tien(g.giua)}`), t.ngan_sach && `Ngân sách: ${t.ngan_sach}`].filter(Boolean).join('. ')}</span>`),
        hang('Nhịp mua', mua.nhip && html`<span>Khoảng ${mua.nhip} ngày một lần</span>`), hang('Giờ hay rảnh', veGio() && html`<div>${d.gio.hop ? html`<b>Hợp nhất: ${d.gio.hop}</b>` : ''}${veGio()}</div>`)].filter(Boolean);
      return html`<section><h3>Sở thích, thói quen</h3>${ds.length ? html`<dl>${ds}</dl>` : html`<p class="mo">Chưa có đơn hoặc tin nhắn để rút ra.</p>`}<div data-k3-noi></div></section>`;
    };
    const veNgai = () => html`<section><h3>Khách ngại gì</h3>${d.ngai.length ? html`<div class="k3-cac">${d.ngai.map(n => html`<span class="${n.con ? 'con' : ''}">${the(n)}</span>`)}</div>${d.ngai.some(n => !n.con) && mua.cuoi ? html`<p class="mo k3-nho">Màu nhạt là chuyện trước lần mua gần nhất.</p>` : ''}` : html`<p class="mo">Chưa thấy khách nói ngại điều gì.</p>`}
      ${d.quan_tam.length ? html`<h4>Hay hỏi về</h4><div class="k3-cac">${d.quan_tam.map(x => the(x))}</div>` : ''}<div data-k3-noi></div></section>`;

    /* ---------- Facebook, hội thoại ---------- */
    const coAnh = d.hoi.find(h => h.anh), layAnh = async () => {
      const r = await fetch(GOC + '/api/chat/anh', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify({ hoi: coAnh.id }), signal: AbortSignal.timeout(20000) });
      if (!r.ok) throw new Error('Chưa lấy được ảnh Facebook của khách');
      return r.blob();
    };
    const dongHoi = h => html`<li><div class="hs-gian"><div class="k3-hoi-dau"><b>${h.ten || 'Khách'}</b>${MUC[h.muc] ? html`<span class="tt ${MUC[h.muc][1]}">${MUC[h.muc][0]}</span>` : ''}${h.cho ? html`<span class="tt chu-y">Chờ trả lời</span>` : ''}</div>
      <small class="mo">${[h.page, h.loai === 'COMMENT' ? 'Bình luận' : '', `${h.so_tin} tin`, h.khach_luc && `nhắn ${daQua(h.khach_luc)}`].filter(Boolean).join(', ')}</small>${h.the.length ? html`<small class="mo">Thẻ: ${h.the.join(', ')}</small>` : ''}
      ${h.ai ? html`<p>${h.ai.tom_tat}</p>${h.ai.ban_khoan ? html`<p><b>Còn ngại:</b> ${h.ai.ban_khoan}</p>` : ''}<small class="mo">AI đọc ${luc(h.ai.luc)}${h.ai.cu ? ', khách đã nhắn thêm' : ''}</small>` : ''}
      <div class="k3-nut"><button type="button" class="nut be" data-k3-mo="tin" data-hoi-thoai="${h.id}">${icon('chat')}Mở hội thoại</button><a class="nut be phu" href="${h.lien_ket}" target="_blank" rel="noopener noreferrer">${icon('ra')}Pancake</a>${d.ai_bat && h.loai === 'INBOX' && (!h.ai || h.ai.cu) ? html`<button type="button" class="nut be phu" data-k3-ai="${h.id}">${h.ai ? 'Nhờ AI đọc lại' : 'Nhờ AI đọc'}</button>` : ''}</div></div></li>`;
    const veFB = () => html`<section class="ca"><h3>Facebook và hội thoại</h3>
      <div class="k3-fb"><span class="k3-anh" data-k3-anh>${ddKhach(S.d.khach, 'lon')}</span><div class="hs-gian">${d.link_fb ? html`<a href="${d.link_fb}" target="_blank" rel="noopener noreferrer">Trang Facebook của khách</a>` : html`<span class="mo">Chưa có link Facebook</span>`}${d.page.length ? html`<small class="mo">Mua qua Page: ${d.page.join(', ')}</small>` : ''}
        <div class="k3-nut">${ghi ? html`<button type="button" class="nut be phu" data-k3-lam="sua">${d.link_fb ? 'Sửa link' : 'Thêm link'}</button>` : ''}${ghi && coAnh && !S.d.khach.anh ? html`<button type="button" class="nut be phu" data-k3-lay-anh>Lấy ảnh Facebook làm ảnh khách</button>` : ''}</div></div></div>
      ${d.hoi.length ? html`<ul class="k3-hoi">${d.hoi.map(dongHoi)}</ul>` : vaoTin && !d.hoi_an ? html`<p class="mo">Chưa có hội thoại nào khớp số điện thoại của khách.</p>` : ''}
      ${d.hoi_an ? html`<p class="mo">${d.hoi_an} hội thoại do người khác phụ trách nên không hiện.</p>` : ''}${d.tu ? html`<p class="mo k3-nho">Tin nhắn giữ từ ${fmt.ngay(d.tu)}.</p>` : ''}</section>`;

    /* ---------- Diễn biến ---------- */
    const loaiCua = x => NHOM[x.loai] || x.loai;
    const dongDB = x => {
      const mo = x.loai === 'tin' ? vaoTin && x.hoi : x.loai !== 'ghi', noi = html`<i>${icon(HINH[x.loai])}</i><span class="hs-gian"><b>${x.ten}</b>${x.tien ? html` <span class="so">${fmt.tien(x.tien)}</span>` : ''}${x.phu ? html`<span class="k3-phu">${x.phu}</span>` : ''}</span><small class="mo so">${luc(x.luc)}${x.nguoi ? html`<br>${x.nguoi}` : ''}</small>`;
      return html`<li class="${x.loai}">${mo ? html`<button type="button" data-k3-mo="${{ hoan: 'don', nhan: 'goi' }[x.loai] || x.loai}" data-id="${x.id || ''}" data-hoi-thoai="${x.hoi || ''}">${noi}</button>` : html`<div>${noi}</div>`}</li>`;
    };
    const veDB = () => {
      const ds = d.dien_bien.filter(x => !loc || loaiCua(x) === loc), moc = !loc || loc === 'viec' ? d.moc : [];
      ve($('[data-k3-db]', host), html`<div class="tab" role="group" aria-label="Lọc diễn biến">${LOC.map(([k, ten]) => html`<button type="button" data-k3-loc="${k}" aria-pressed="${String(k === loc)}">${ten}</button>`)}</div>
        ${moc.length ? html`<p class="k3-moc"><b>Sắp tới</b>${moc.map(v => html`<button type="button" data-tab="viec" class="${v.due < homNay() ? 'tre' : ''}">${v.title}, ${hanChu(v.due).toLowerCase()}${v.gio ? ` ${v.gio}` : ''}</button>`)}</p>` : ''}
        ${ds.length ? html`<ul class="k3-db">${ds.slice(0, het ? 999 : DAU).map(dongDB)}</ul>${!het && ds.length > DAU ? html`<button type="button" class="nut to" data-k3-het>Xem thêm ${ds.length - DAU} dòng</button>` : ''}` : moc.length ? '' : html`<p class="mo">Chưa có gì ở mục này.</p>`}`);
    };

    ve(host, html`<div class="k3-man">${veViec()}${veSo()}<div class="k3-doi">${veThich()}${veNgai()}</div>${veFB()}<section class="ca" data-k3-dau-db><h3>Diễn biến</h3><div data-k3-db></div></section></div>`);
    veDB();
    if (coAnh && !S.d.khach.anh) layAnh().then(b => { const u = URL.createObjectURL(b), i = new Image(), cho = $('[data-k3-anh]', host); i.className = 'dd lon'; i.alt = ''; i.onload = () => URL.revokeObjectURL(u); i.src = u; cho?.replaceChildren(i); }).catch(() => {}); /* không có ảnh thì giữ hình mặc định */

    /* ---------- Bấm. Gắn vào khối vừa vẽ nên mỗi lần vẽ lại không bị gắn chồng ---------- */
    const goc = $('.k3-man', host), sangTab = k => $(`.hs-tab [data-tab="${k}"]`, S.dlg)?.click();
    const mo = {
      tin: b => { S.doi = false; S.dlg.dong(); App.diToi('tin-nhan', { id: b.dataset.hoiThoai }); },
      don: b => S.lam('xem-don', b), goi: () => { sangTab('lich-su'); $('[data-loc=lien_he]', S.dlg)?.click(); }, viec: () => sangTab('viec'), su_co: () => sangTab('su-co'), ho_so: () => S.lam('sua'),
    };
    on(goc, 'click', '[data-k3-mo]', b => mo[b.dataset.k3Mo](b));
    on(goc, 'click', '[data-k3-lam]', b => ({ tin: mo.tin, su_co: mo.su_co })[b.dataset.k3Lam]?.(b) ?? (['goi', 'don', 'sua'].includes(b.dataset.k3Lam) && S.lam(b.dataset.k3Lam)));
    on(goc, 'click', '[data-k3-chep]', b => App.chep(b.dataset.k3Chep, 'Đã chép lời nhắn'));
    on(goc, 'click', '[data-k3-can]', b => {
      const khung = b.closest('li, section'), noi = $('[data-k3-noi]', khung), dang = b.getAttribute('aria-expanded') === 'true';
      $$('[data-k3-can]', khung).forEach(x => x.setAttribute('aria-expanded', 'false'));
      if (dang) return ve(noi, '');
      b.setAttribute('aria-expanded', 'true'); ve(noi, veCan(can[+b.dataset.k3Can]));
    });
    on(goc, 'click', '[data-k3-loc]', b => { loc = b.dataset.k3Loc; het = false; veDB(); if (b.closest('.k3-so')) $('[data-k3-dau-db]', goc).scrollIntoView({ block: 'start' }); });
    on(goc, 'click', '[data-k3-het]', () => { het = true; veDB(); });
    /* AI đọc tin đi qua đúng đường của màn Tin nhắn khách, cùng trần số lần và chi phí */
    on(goc, 'click', '[data-k3-ai]', async b => { if (await App.lam(b, () => api.post('/api/chat/doc_ai', { id: b.dataset.k3Ai }), 'AI đã đọc xong') && host.isConnected && S.tab === '360') App.khach360(S, host); });
    on(goc, 'click', '[data-k3-lay-anh]', b => App.lam(b, async () => { const anh = await App.taiAnh(await layAnh(), { lon: 512 }); await api.post('/api/khach/luu', { id: S.id, anh, goc: { anh: S.d.khach.anh } }); S.doi = true; await S.lam('tai'); }, 'Đã lấy ảnh'));
  };
})();
