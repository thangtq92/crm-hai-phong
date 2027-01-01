'use strict';
/* Đồng bộ POS: hai chiều tách hẳn nhau. LẤY VỀ (xanh, POS Cake sang CRM) và ĐẨY ĐI (nâu đồng, CRM sang POS Cake).
   App.soPos(ids, xong) mở hộp so từng ô của đơn ở hai bên, dùng được từ màn khác */
(() => {
  const G = '/api/dong-bo', SO_TOI_DA = 20, MOI_LUOT = 100;
  const LAU = () => ({ signal: AbortSignal.timeout(90000) }); /* đọc thẳng POS Cake nên có thể lâu */
  const TAB = [['loi', 'Cần xử lý'], ['cho', 'Đang chờ'], ['xong', 'Đã sang POS']];
  const VIEC = { tao: 'Đơn mới', sua: 'Sửa đơn', huy: 'Hủy đơn' };
  const NHAN = { cho: ['Đang chờ', 'chu-y'], dang: ['Đang gửi', 'dang'], xong: ['Đã sang POS', 'tot'], loi: ['Chưa sang được', 'xau'] };
  const XONG = { tao: 'Đã tạo ở POS', sua: 'Đã sửa ở POS', huy: 'Đã hủy ở POS' };
  const huong = (d, chay) => html`<span class="dp-huong ${d} ${chay ? 'chay' : ''}"><b>${d === 've' ? 'POS Cake' : 'CRM'}</b>${icon('phai')}<b>${d === 've' ? 'CRM' : 'POS Cake'}</b></span>`;
  const dangChay = d => d.keo.dang || d.day.dang > 0;
  const cau = s => String(s || '').trim().replace(/\.+$/, '');

  /* Lỗi máy chủ báo -> việc nên làm. Xét từ trên xuống, trúng dòng nào dùng dòng đó */
  const NEN = [
    [/quyền|khóa/i, 'Đổi khóa có quyền ghi đơn ở màn Kết nối, rồi bấm Gửi lại', ['Mở Kết nối', '#ket-noi']],
    [/đã gửi hàng|sang hãng|hãng vận chuyển|đang giao/i, 'Hàng đã rời kho, xử lý tiếp ở POS Cake'],
    [/vừa đổi|đã đổi|khác với/i, 'Bấm So hai bên rồi chọn giữ bản nào'],
    [/địa chỉ|số điện thoại|người nhận/i, 'Mở đơn, sửa thông tin người nhận rồi bấm Gửi lại'],
    [/mẫu|màu|size|sản phẩm|mã hàng|khớp/i, 'Khớp lại sản phẩm, rồi bấm Gửi lại', ['Khớp sản phẩm', '#ket-noi?tab=sp']],
    [/kho(?!\p{L})/iu, 'Chọn lại kho ở khối Đẩy đi, rồi bấm Gửi lại'],
    [/mạng|không rõ|chưa rõ|trả lời|kết nối|quá lâu|bận/i, 'Bấm Gửi lại. CRM tự tra POS Cake trước nên không sinh đơn trùng'],
  ];
  const nenLam = s => NEN.find(n => n[0].test(s)) || [0, 'Bấm Gửi lại. Vẫn lỗi thì bấm So hai bên để xem khác ở đâu'];

  /* Đơn máy chủ không nhận làm, kèm lý do */
  const baoBoQua = (ds, tieuDe) => App.modal({ tieuDe, than: html`<ul class="dp-bo-qua">${ds.map(x => html`<li><b>Đơn #${x.id}${x.ten ? `, ${x.ten}` : ''}</b><span>${x.vi}</span></li>`)}</ul>` });

  /* POS Cake có đơn trông giống hệt: người dùng xác nhận là hai đơn thì CRM mới gửi. Trả true nếu đã nhận */
  const donKhac = async (nut, id, maPos) => {
    if (!await App.hoi(`Đơn #${id} khác với đơn ${maPos || 'giống nó'} ở POS Cake?`, { nut: 'Là đơn khác, gửi tiếp', huy: 'Xem lại', nguy: true, giaiThich: 'CRM sẽ gửi đơn này sang thành một đơn mới. Nếu nhầm, POS Cake sẽ có hai đơn cho cùng một lần mua, khách có thể bị giao hai lần.' })) return false;
    let r; if (!await App.lam(nut, async () => { r = await api.post(G + '/khong_phai', { ids: [id] }, LAU()); })) return false;
    if (r.bo_qua?.length) { baoBoQua(r.bo_qua, 'Chưa gửi được'); return false; }
    App.toast(`Đang gửi đơn #${id} sang POS Cake`); return true;
  };
  const NEN_GIONG = [0, 'Bấm So hai bên. Cùng một đơn thì lấy bản POS về, hai đơn khác nhau thì bấm Là đơn khác'];

  /* Khối tình trạng: một câu, một màu. mau: tot | vang | do | dang | tat. Màn Kết nối cũng dùng */
  App.tinhTrangNoi = ({ mau, icon: i, ten, phu, nut = '' }) => html`<section class="noi-tt ${mau}" role="${mau === 'do' ? 'alert' : 'status'}"><i>${icon(i || { tot: 'xong', dang: 'lap', tat: 'khoa' }[mau] || 'canh')}</i><div><h2>${ten}</h2><p>${phu}</p></div>${nut}</section>`;

  /* Hình đơn, hàng, tồn kho đi từ POS Cake sang CRM. chay = đang lấy thật nên hình chuyển động */
  App.luongPos = (chay = false) => html`<div class="pos-luong ${chay ? 'chay' : ''}" aria-hidden="true"><b>POS Cake</b><span>${['don', 'hop', 'kho'].map(i => html`<i>${icon(i)}</i>`)}</span><b>CRM</b></div>`;

  /* ---------- Màn ---------- */
  App.page('dong-bo', {
    ten: 'Đồng bộ POS', icon: 'hai_chieu', nhom: 'Kết nối và cài đặt',
    get quyen() { return App.meta?.du_an?.ket_noi?.pancake?.day === true ? ['cd_du_lieu'] : []; }, /* dự án không cho phép thì không ai thấy màn này */
    async render(el, q) {
      const S = { tt: TAB.some(t => t[0] === q.tt) ? q.tt : '', trang: +q.trang || 1, moi: soDong() }, chon = new Map();
      let d = await api.get(G), x = null, luot = 0, hen = 0, cuChu = '';
      ve(el, html`<div class="dong-bo"><div class="dau"><h1>Đồng bộ POS</h1><a class="nut" href="#ket-noi">${icon('khoa')}Kết nối</a></div>
        <div data-bao></div><div class="dp-hai" data-hai></div><section data-ds></section></div>`);
      const oHai = $('[data-hai]', el), oDs = $('[data-ds]', el), ghi = App.co('don_tao');

      const veTren = () => {
        ve($('[data-bao]', el), html`${d.thu ? html`<p class="nhac">${icon('canh')}<span>Đây là bản xem thử. Mọi việc ở đây chỉ chạy với POS giả, không đụng cửa hàng thật.</span></p>` : ''}
          ${App.tinhTrangNoi(d.noi ? tinhTrang(d) : { mau: 'tat', ten: 'Chưa nối POS Cake', phu: 'Nối xong mới lấy đơn về hoặc đẩy đơn đi được', nut: html`<a class="nut chinh" href="#ket-noi">Nối POS Cake</a>` })}`);
        ve(oHai, d.noi ? html`${khoiVe(d)}${khoiDay(d, ghi)}` : html`${khoiChua('ve', 'Đơn mới, tình trạng giao, tồn kho từ POS Cake tự vào CRM. Không đổi gì ở POS Cake.', 'Tự chạy ngay khi nối xong')}${khoiChua('day', 'Đơn lên hoặc sửa ở CRM tự sang POS Cake, không phải nhập hai lần.', 'Bật riêng sau khi nối, có xem trước')}`);
      };

      /* ---------- Danh sách đơn đẩy đi ---------- */
      const soTab = k => k === 'cho' ? x.dem.cho + (x.dem.dang || 0) : x.dem[k] || 0;
      const veChon = () => {
        const n = chon.size, thanh = $('[data-thanh]', oDs); if (!thanh) return;
        ve(thanh, n ? html`<b class="so" aria-live="polite">Đã chọn ${fmt.so(n)} đơn</b><button type="button" class="nut be" data-so-chon>${icon('cot')}So hai bên</button>${S.tt === 'xong' || !d.bat ? '' : html`<button type="button" class="nut be" data-gui-chon>${icon('len')}Gửi lại</button>`}<button type="button" class="nut be phu" data-bo-chon>Bỏ chọn</button>` : '');
        thanh.hidden = !n;
        const o1 = $$('[data-chon]', oDs), het = $('[data-chon-het]', oDs);
        for (const i of o1) { i.checked = chon.has(+i.dataset.chon); i.closest('tr').classList.toggle('dp-duoc-chon', i.checked); }
        if (het) { const c = o1.filter(i => i.checked).length; het.checked = c > 0 && c === o1.length; het.indeterminate = c > 0 && c < o1.length; }
      };
      const dong = r => {
        const nghi = r.tt === 'loi' && !!r.giong, nen = nghi ? NEN_GIONG : r.tt === 'loi' ? nenLam(r.loi) : null, [ten, mau] = NHAN[r.tt] || NHAN.cho;
        return html`<tr>
          ${ghi ? html`<td class="dp-o-chon"><label><input type="checkbox" data-chon="${r.id}" aria-label="Chọn đơn ${r.id}"></label></td>` : ''}
          <td class="dau-the"><a class="so" href="#don?ky=het&amp;q=${r.id}">#${r.id}</a> <span class="dp-viec">${VIEC[r.viec] || ''}</span><small class="so">${r.ma_pos ? `POS Cake: ${r.ma_pos}` : 'Chưa có ở POS Cake'}</small></td>
          <td data-nhan="Khách">${r.ten}<small class="so">${soMang(r.sdt)}</small></td>
          <td data-nhan="Đơn hàng"><span class="dp-hang" title="${r.hang}">${r.hang}</span><small class="so">${fmt.tien(r.total)}</small></td>
          <td class="ca-dong dp-tinh"><span class="tt ${mau}">${r.tt === 'xong' ? XONG[r.viec] || ten : ten}</span>${r.loi ? html`<p>${cau(r.loi)}.</p>` : ''}${nen ? html`<p class="dp-nen"><b>Nên làm:</b> ${nen[1]}. ${nen[2] ? html`<a href="${nen[2][1]}">${nen[2][0]}</a>` : ''}</p>` : ''}</td>
          <td data-nhan="Lúc" class="so">${fmt.gio(r.luc)}${r.lan > 1 ? html`<small>đã thử ${fmt.so(r.lan)} lần</small>` : ''}</td>
          ${ghi ? html`<td class="ca-dong"><div class="nhom-nut dp-nut">${d.bat && nghi ? html`<button type="button" class="nut be" data-don-khac="${r.id}">Là đơn khác, gửi tiếp</button>` : d.bat && (r.tt === 'loi' || r.tt === 'cho') ? html`<button type="button" class="nut be" data-gui="${r.id}">${r.tt === 'loi' ? 'Gửi lại' : 'Gửi ngay'}</button>` : ''}${r.ma_pos || r.giong ? html`<button type="button" class="nut be ${r.tt === 'xong' ? '' : 'phu'}" data-so="${r.id}">So hai bên</button>` : ''}${r.tt === 'loi' || r.tt === 'cho' ? html`<button type="button" class="nut-icon" data-khac="${r.id}" aria-label="Việc khác với đơn ${r.id}">${icon('ba_cham')}</button>` : ''}</div></td>` : ''}</tr>`;
      };
      const RONG = { loi: ['Không có đơn nào vướng', 'Đơn chưa sang được POS Cake sẽ hiện ở đây, kèm lý do và việc nên làm.'], cho: ['Không có đơn nào đang chờ', 'Đơn vừa lên hoặc vừa sửa ở CRM nằm đây ít phút rồi tự sang POS Cake.'], xong: ['Chưa có đơn nào sang POS Cake', 'Đơn đẩy xong sẽ hiện ở đây kèm mã bên POS Cake.'] };
      const veDs = () => {
        if (!x) return ve(oDs, '');
        const cuTab = $('.tab.gach', oDs)?.scrollLeft || 0;
        ve(oDs, html`<div class="dp-ds-dau"><h2>Đơn đẩy từ CRM sang POS Cake</h2>${d.bat ? '' : html`<small class="mo">Chiều đẩy đang tắt, đơn dưới đây đứng yên</small>`}</div>
          <div class="tab gach" role="group" aria-label="Tình trạng đẩy">${TAB.map(([k, t]) => html`<button type="button" data-tt="${k}" aria-pressed="${String(k === S.tt)}">${t} ${dem(soTab(k))}</button>`)}</div>
          <div class="dp-thanh" data-thanh role="toolbar" aria-label="Việc với các đơn đã chọn" hidden></div>
          <div class="bang the dp-bang">${x.ds.length ? html`${phanTrang({ tong: x.tong, trang: x.trang, moi: S.moi })}<table><thead><tr>${ghi ? html`<th class="dp-o-chon"><label><input type="checkbox" data-chon-het aria-label="Chọn cả trang này"></label></th>` : ''}<th>Đơn</th><th>Khách</th><th>Đơn hàng</th><th>Tình trạng</th><th>Lúc</th>${ghi ? html`<th><span class="an-chu">Việc</span></th>` : ''}</tr></thead><tbody>${x.ds.map(dong)}</tbody></table>` : trong(...RONG[S.tt])}</div>`);
        $('.tab.gach', oDs).scrollLeft = cuTab;
        veChon();
      };
      /* Máy chủ tách riêng đơn đang gửi (chỉ vài giây): cho lên đầu tab Đang chờ */
      const layDs = async q => {
        const r = await api.get(G + '/ds', { tt: q.tt || 'loi', trang: q.trang, moi_trang: q.moi });
        if (q.tt === 'cho' && r.dem.dang && r.trang === 1) { const g = await api.get(G + '/ds', { tt: 'dang', moi_trang: q.moi }), co = new Set(r.ds.map(o1 => o1.id)); r.ds = [...g.ds.filter(o1 => !co.has(o1.id)), ...r.ds]; }
        return r;
      };
      /* Đơn của trang đang xem. Trang vừa hết đơn thì lùi về trang có đơn. Lượt l đã cũ thì bỏ, để danh sách về muộn không đè danh sách đang hiện */
      const taiDs = async l => {
        if (!d.noi) { x = null; return; }
        const q = { tt: S.tt, trang: S.trang, moi: S.moi };
        let r = await layDs(q);
        if (!q.tt) { q.tt = r.dem.loi || !(r.dem.cho + (r.dem.dang || 0)) ? 'loi' : 'cho'; if (q.tt !== 'loi') r = await layDs(q); }
        if (l !== luot) return;
        x = r; S.tt = q.tt; S.trang = r.trang;
      };
      const ghiDuong = () => { const h = '#dong-bo?' + new URLSearchParams({ tt: S.tt, ...(S.trang > 1 ? { trang: S.trang } : {}) }); if (el.isConnected && location.hash.startsWith('#dong-bo') && h !== location.hash) history.replaceState(null, '', h); };

      /* Vẽ lại chỗ nào đổi, giữ nút đang chọn bằng bàn phím */
      const veLai = () => {
        const a = document.activeElement, khoa = el.contains(a) && Object.entries(a.dataset)[0], ten = khoa && `[data-${khoa[0].replace(/[A-Z]/g, c => '-' + c.toLowerCase())}="${CSS.escape(khoa[1])}"]`;
        veTren(); veDs(); cuChu = JSON.stringify([d, x]);
        if (ten) $(ten, el)?.focus({ preventScroll: true });
      };
      const tai = async (im = false) => {
        const l = ++luot, lam = async () => { const d1 = await api.get(G); if (l !== luot) return; d = d1; await taiDs(l); };
        clearTimeout(hen);
        try { await (im ? lam() : App.nap(oDs, lam)); if (l === luot && (!im || JSON.stringify([d, x]) !== cuChu)) veLai(); }
        catch (e) { if (!im) App.toast(e.message, 'loi'); }
        finally { if (l === luot) henLai(); }
      };
      /* Tự làm mới: đang chạy thì 4 giây, còn đơn chờ thì 15 giây, xong hết thì nghỉ. Ẩn tab, đang mở hộp hay menu thì không hỏi máy chủ; rời màn thì dừng hẳn */
      const henLai = () => {
        clearTimeout(hen);
        const n = !d.noi ? 0 : dangChay(d) ? 4000 : d.bat && !d.dung && d.day.cho ? 15000 : 0;
        if (n) hen = setTimeout(() => { if (!el.isConnected) return; document.hidden || $('dialog[open], .menu:popover-open') ? henLai() : tai(true); }, n);
      };
      const doi = async them => { Object.assign(S, { trang: 1 }, them); await tai(); ghiDuong(); };

      /* ---------- Việc trên từng chiều ---------- */
      const guiLai = async (nut, ids) => {
        const xong = [], boQua = [];
        const ok = await App.lam(nut, async () => { for (let i = 0; i < ids.length; i += MOI_LUOT) { const r = await api.post(G + '/gui_lai', { ids: ids.slice(i, i + MOI_LUOT) }, LAU()); xong.push(...r.xong || []); boQua.push(...r.bo_qua || []); } });
        if (xong.length) App.toast(`Đang gửi ${fmt.so(xong.length)} đơn sang POS Cake`);
        if (boQua.length) baoBoQua(boQua, `${fmt.so(boQua.length)} đơn chưa gửi lại được`);
        if (ok || xong.length) { chon.clear(); await tai(); }
      };
      const dayNgay = async nut => {
        let ids = [];
        if (!await App.lam(nut, async () => {
          for (const tt of ['cho', 'loi']) for (let t = 1, n = 1; t <= n; t++) { const r = await api.get(G + '/ds', { tt, trang: t, moi_trang: MOI_LUOT }); n = Math.ceil(r.tong / MOI_LUOT); ids.push(...r.ds.filter(o1 => o1.tt !== 'dang').map(o1 => o1.id)); }
          ids = [...new Set(ids)];
        })) return;
        if (!ids.length) { App.toast('Không còn đơn nào phải đẩy'); return tai(); }
        if (await App.hoi(`Đẩy ${fmt.so(ids.length)} đơn sang POS Cake?`, { nut: 'Đẩy đi', giaiThich: 'Gồm đơn đang chờ và đơn lần trước chưa sang được. Đơn nào đã có ở POS Cake thì bản CRM ghi đè lên.' })) await guiLai(nut, ids);
      };
      const tatDay = async nut => {
        const con = d.day.cho + d.day.dang + d.day.loi;
        if (await App.hoi('Tắt chiều đẩy đi?', { nut: 'Tắt đẩy đi', giaiThich: `Đơn mới lại lên ở POS Cake, CRM chỉ lấy về.${con ? ` Còn ${fmt.so(con)} đơn chưa sang POS Cake sẽ đứng yên tới khi bật lại.` : ''} ${d.xn_cho ? ` Riêng ${fmt.so(d.xn_cho)} đơn đang chờ báo Đã xác nhận sẽ bị bỏ, bật lại không tự gửi. Phải xác nhận lại hoặc xác nhận ở POS Cake.` : ''} Đơn đã sang POS Cake giữ nguyên.` })
          && await App.lam(nut, () => api.post(G + '/bat', { bat: false }), 'Đã tắt chiều đẩy đi')) { await App.taiMeta(); await tai(); }
      };
      const sauBat = async () => { await App.taiMeta(); await tai(); };
      /* Đơn đổi hàng: mặc định vẫn lên ở POS Cake, quản lý bật riêng thì lên ở CRM rồi sang như đơn bán */
      const doiDoi = async () => {
        if (!d.doi && !await App.hoi('Đẩy cả đơn đổi hàng?', { nut: 'Bật', giaiThich: 'Từ giờ đơn đổi lên ở CRM và tự sang POS Cake như một đơn mới. Đừng lên lại đơn đổi đó ở POS Cake, sẽ bị trùng. Món khách trả về thì vẫn nhận hàng ở POS Cake.' })) return;
        if (await App.lam(null, () => api.post(G + '/doi', { bat: !d.doi }), d.doi ? 'Đơn đổi lại lên ở POS Cake' : 'Đơn đổi giờ lên ở CRM')) await tai();
      };
      /* Đã xác nhận: mặc định hai bên riêng nhau, quản lý bật thì đi cùng nhau */
      const doiXn = async () => {
        if (d.xn) {
          let cho = 0; if (!await App.lam(null, async () => { cho = (await api.get(G)).xn_cho; })) return;
          if (!await App.hoi('Thôi đồng bộ Đã xác nhận?', { nut: 'Thôi đồng bộ', nguy: true, giaiThich: `Từ giờ xác nhận ở bên nào thì chỉ bên đó biết.${cho ? ` Còn ${fmt.so(cho)} đơn đã xác nhận ở CRM chưa gửi được sang POS Cake sẽ bị bỏ, bật lại cũng không tự gửi. Các đơn đó phải xác nhận tay ở POS Cake.` : ' Không có đơn nào đang chờ gửi.'} Đơn đã gửi sang POS Cake giữ nguyên.` })) return;
        } else if (!await App.hoi('Đồng bộ Đã xác nhận với POS Cake?', { nut: 'Bật', giaiThich: 'Ghi kết quả gọi Đã xác nhận ở CRM thì đơn ở POS Cake tự sang bước Đã xác nhận, và ngược lại. Chỉ tính từ lúc bật. Kết quả khác như Không nghe, Khách báo hủy vẫn chỉ nằm trong CRM. Nên thử một đơn trước.' })) return;
        if (await App.lam(null, () => api.post(G + '/xac_nhan', { bat: !d.xn }), d.xn ? 'Đã xác nhận ở hai bên lại riêng nhau' : 'Đã xác nhận ở hai bên giờ đi cùng nhau')) await tai();
      };

      on(el, 'click', '[data-lay]', b => App.lam(b, async () => { await api.post(G + '/lay_ngay'); App.toast('Đang lấy từ POS Cake về'); await new Promise(r => setTimeout(r, 700)); }).then(ok => ok && tai()));
      on(el, 'click', '[data-day]', dayNgay);
      on(el, 'click', '[data-chay-tiep]', b => App.lam(b, () => api.post(G + '/bat', { bat: true, kho: d.kho, kho_cu: d.kho }), 'Đã chạy tiếp chiều đẩy đi').then(tai));
      on(el, 'click', '[data-bat-day]', () => hopBat(d, sauBat));
      on(el, 'click', '[data-them-day]', b => App.menu(b, [...(App.co('cd_gia') ? [{ ten: 'Bảng phí vận chuyển', icon: 'xe', lam: () => App.bangPhi() }] : []), { ten: 'Đổi kho', icon: 'kho', lam: () => hopKho(d, sauBat) }, ...(App.doiHang && App.co('cd_tien') ? [{ ten: d.doi ? 'Thôi đẩy đơn đổi hàng' : 'Đẩy cả đơn đổi hàng', icon: 'lap', lam: () => doiDoi() }] : []), App.co('cd_tien') && { ten: d.xn ? 'Thôi đồng bộ Đã xác nhận' : 'Đồng bộ Đã xác nhận', icon: 'xong', lam: () => doiXn() }, App.co('cd_tien') && { ten: 'Tắt đẩy đi', icon: 'dong', do: true, lam: () => tatDay(null) }]));
      on(el, 'click', '[data-xem-loi]', async () => { chon.clear(); await doi({ tt: 'loi' }); oDs.scrollIntoView({ block: 'start', behavior: 'smooth' }); });
      on(el, 'click', '[data-tt]', b => { chon.clear(); doi({ tt: b.dataset.tt }); });
      on(el, 'click', '.phan-trang [data-trang]', b => doi({ trang: +b.dataset.trang }));
      on(el, 'change', '.phan-trang [name=moi]', s => doi({ moi: +s.value }));
      on(el, 'change', '[data-chon]', i => { i.checked ? chon.set(+i.dataset.chon, 1) : chon.delete(+i.dataset.chon); veChon(); });
      on(el, 'change', '[data-chon-het]', h => { for (const r of x.ds) h.checked ? chon.set(r.id, 1) : chon.delete(r.id); veChon(); });
      on(el, 'click', '[data-bo-chon]', () => { chon.clear(); veChon(); });
      on(el, 'click', '[data-gui]', b => guiLai(b, [+b.dataset.gui]));
      on(el, 'click', '[data-don-khac]', async b => { const id = +b.dataset.donKhac; if (await donKhac(b, id, x.ds.find(r => r.id === id)?.giong)) await tai(); });
      on(el, 'click', '[data-gui-chon]', b => guiLai(b, [...chon.keys()]));
      const soXong = () => { chon.clear(); tai(); };
      on(el, 'click', '[data-so]', b => App.soPos([+b.dataset.so], soXong));
      on(el, 'click', '[data-so-chon]', () => App.soPos([...chon.keys()], soXong));
      on(el, 'click', '[data-khac]', b => {
        const id = +b.dataset.khac;
        App.menu(b, [{ ten: 'Mở đơn', icon: 'don', lam: () => App.diToi('don', { ky: 'het', q: id }) }, d.bat && x.ds.find(r => r.id === id)?.giong && { ten: 'Gửi lại', icon: 'len', lam: () => guiLai(null, [id]) }, {
          ten: 'Thôi đẩy đơn này', icon: 'xoa', do: true, lam: async () => {
            if (!await App.hoi(`Thôi đẩy đơn #${id}?`, { nut: 'Thôi đẩy', nguy: true, giaiThich: x.ds.find(r => r.id === id)?.ma_pos ? 'Lần thay đổi này không sang POS Cake nữa, hai bên có thể khác nhau. Đơn trong CRM giữ nguyên.' : 'Đơn này sẽ chỉ có trong CRM. POS Cake không biết đơn này nên kho không trừ và không gửi hàng qua POS Cake được.' })) return;
            let r; if (!await App.lam(null, async () => { r = await api.post(G + '/bo', { ids: [id] }); })) return;
            r.bo_qua?.length ? baoBoQua(r.bo_qua, 'Chưa bỏ được') : App.toast('Đã bỏ khỏi danh sách đẩy');
            chon.delete(id); await tai();
          },
        }]);
      });

      await taiDs(luot); veLai(); henLai();
    },
  });

  /* ---------- Hai khối chiều ---------- */
  /* Câu trả lời đầu màn: hai chiều có chạy không, giờ phải làm gì */
  const loiVe = d => { const phan = (d.phan || []).filter(p => p.loi), chu = typeof d.keo.loi === 'string' ? d.keo.loi : ''; return { phan, chu, n: (typeof d.keo.loi === 'number' ? d.keo.loi : chu ? 1 : 0) + phan.length }; };
  function tinhTrang(d) {
    const loi = d.day.loi, ve_ = loiVe(d).n;
    if (d.bat && d.dung) return { mau: 'do', ten: 'Chiều đẩy đi đang tạm dừng', phu: html`${cau(d.dung)}. Đơn chưa đẩy vẫn nằm chờ, không mất. <a href="#ket-noi">Mở Kết nối để đổi khóa</a>, rồi quay lại bấm nút ở khối Đẩy đi để chạy tiếp. Chiều lấy về vẫn chạy.` };
    if (loi) return { mau: 'vang', ten: `${fmt.so(loi)} đơn chưa sang được POS Cake`, phu: 'Mỗi đơn có ghi lý do và việc nên làm', nut: html`<button type="button" class="nut" data-xem-loi>Xem đơn</button>` };
    if (ve_) return { mau: 'vang', ten: 'Lấy về có chỗ lỗi', phu: 'Xem dòng chữ đỏ ở khối Lấy về' };
    if (dangChay(d)) return { mau: 'dang', ten: 'Đang chạy', phu: 'Số tự cập nhật, không cần tải lại' };
    return d.bat ? { mau: 'tot', ten: 'Hai chiều đang chạy tốt', phu: 'Không có việc nào phải làm' } : { mau: 'tot', ten: 'Đang lấy đơn về đều', phu: 'Chiều đẩy đi đang tắt, đơn lên ở POS Cake' };
  }
  const dongTin = (ten, gt, phu = '') => html`<div><dt>${ten}</dt><dd>${gt}${phu ? html`<small>${phu}</small>` : ''}</dd></div>`;
  const lucGan = s => s ? fmt.gio(s) : 'Chưa có lần nào';
  const dauKhoi = (h, chay) => html`<header>${icon(h === 've' ? 'tai' : 'len')}<h2>${h === 've' ? 'Lấy về' : 'Đẩy đi'}</h2>${huong(h, chay)}</header>`;
  const khoiChua = (h, cau1, phu) => html`<section class="khoi dp-khoi ${h}">${dauKhoi(h)}<div class="dp-than"><p>${cau1}</p><p class="mo dp-se">${icon('dong_ho')}${phu}</p></div></section>`;
  const khung = (huongDi, { cauDau, tt, tin, quyet, nut, chay = false, them = '' }) => html`<section class="khoi dp-khoi ${huongDi}" aria-label="${huongDi === 've' ? 'Lấy về: POS Cake sang CRM' : 'Đẩy đi: CRM sang POS Cake'}">
      ${dauKhoi(huongDi, chay)}
      <div class="dp-than"><dl>${dongTin('Hiện tại', tt)}${tin}</dl>${them}
        <details class="dp-quyet"><summary>${huongDi === 've' ? 'Lấy những gì, bên nào quyết' : 'Đẩy những gì, bên nào quyết'}${icon('xuong')}</summary><p>${cauDau}</p><p>${quyet}</p></details><div class="nhom-nut dp-chan">${nut}</div></div></section>`;

  function khoiVe(d) {
    const k = d.keo, { phan: phanLoi, chu, n } = loiVe(d);
    return khung('ve', { chay: k.dang,
      cauDau: 'Chép đơn mới và tình trạng giao từ POS Cake vào CRM. Không đổi gì ở POS Cake.',
      tt: k.dang ? html`<span class="tt dang">Đang lấy</span>` : html`<span class="tt ${n ? 'chu-y' : 'tot'}">${n ? 'Đang bật, có chỗ lỗi' : 'Đang bật, tự chạy'}</span>`,
      tin: html`${k.dang ? dongTin('Đã đọc', html`<span class="so">${k.tong ? `${fmt.so(k.da_doc)} trong ${fmt.so(k.tong)} đơn` : `${fmt.so(k.da_doc)} đơn`}</span>`) : ''}
        ${dongTin('Lần gần nhất', html`<span class="so">${lucGan(k.luc)}</span>`, k.luc ? `${fmt.so(k.moi)} đơn mới, ${fmt.so(k.sua)} đơn cập nhật` : '')}
        ${dongTin('Lỗi', n ? html`<b class="qua-han so">${icon('canh')}${fmt.so(n)}</b>` : 'Không có')}`,
      quyet: html`<b>POS Cake quyết:</b> tình trạng giao, mã vận đơn, tồn kho. Kho trừ khi đơn sang Chờ chuyển hàng.`,
      them: chu || phanLoi.length ? html`<ul class="dp-loi">${chu ? html`<li>${cau(chu)}.</li>` : ''}${phanLoi.map(p => html`<li><b>${p.ten}:</b> ${cau(p.loi)}.</li>`)}</ul>` : '',
      nut: html`<button type="button" class="nut dp-nut-ve" data-lay ${k.dang ? 'disabled' : ''}>${icon('tai')}${k.dang ? 'Đang lấy về' : 'Lấy về ngay'}</button>${n ? html`<a class="nut phu" href="#ket-noi">Xem ở Kết nối</a>` : ''}`,
    });
  }

  function khoiDay(d, ghi) {
    const y = d.day, con = y.cho + y.loi, quyet = html`<b>CRM quyết:</b> khách, địa chỉ, ghi chú. Hai bên khác nhau thì bản CRM ghi đè lên POS Cake. Bấm Sửa đơn ở CRM thì sản phẩm, giá, phí giao mới cũng sang POS Cake, khi đơn còn Chờ giao.`;
    const kho = (d.ds_kho || []).find(k => String(k.id) === String(d.kho))?.ten;
    if (!d.bat) return khung('day', {
      cauDau: 'Đơn lên hoặc sửa ở CRM tự sang POS Cake, không phải nhập hai lần.',
      tt: html`<span class="tt">Đang tắt</span>`, quyet,
      tin: html`${dongTin('Lần gần nhất', html`<span class="so">${lucGan(y.luc)}</span>`)}${dongTin('Lỗi', y.loi ? html`<b class="qua-han so">${icon('canh')}${fmt.so(y.loi)} đơn</b>` : 'Không có')}`,
      nut: html`${App.co('cd_tien') ? html`<button type="button" class="nut dp-nut-day" data-bat-day>${icon('len')}Bật đẩy đi</button><small class="mo">Xem trước những gì sẽ đổi rồi mới bật</small>` : html`<small class="mo">${App.chiTien}</small>`}`,
    });
    return khung('day', {
      cauDau: 'Đơn lên hoặc sửa ở CRM tự sang POS Cake.', quyet, chay: y.dang > 0,
      tt: d.dung ? html`<span class="tt xau">Tạm dừng</span>` : y.dang ? html`<span class="tt dang">Đang gửi ${fmt.so(y.dang)} đơn</span>` : html`<span class="tt tot">Đang bật, tự chạy</span>`,
      tin: html`${dongTin('Đang chờ', html`<span class="so">${fmt.so(y.cho)} đơn</span>`)}
        ${dongTin('Lần gần nhất', html`<span class="so">${lucGan(y.luc)}</span>`, `Hôm nay đã sang ${fmt.so(y.xong_nay)} đơn`)}
        ${dongTin('Lỗi', y.loi ? html`<button type="button" class="dp-xem-loi so" data-xem-loi>${icon('canh')}${fmt.so(y.loi)} đơn, xem</button>` : 'Không có')}
        ${dongTin('Kho xuất hàng', kho || html`<b class="qua-han">Chưa chọn</b>`)}`,
      nut: html`${d.dung && !(ghi && con) ? html`<button type="button" class="nut dp-nut-day" data-chay-tiep>${icon('len')}Chạy tiếp</button>` : ghi ? html`<button type="button" class="nut dp-nut-day" data-day ${con ? '' : 'disabled'}>${icon('len')}${con ? `Đẩy ngay ${fmt.so(con)} đơn` : 'Không có đơn chờ đẩy'}</button>` : ''}<button type="button" class="nut-icon" data-them-day aria-label="Đổi kho hoặc tắt chiều đẩy đi">${icon('ba_cham')}</button>`,
    });
  }

  /* ---------- Bật chiều đẩy, đổi kho ---------- */
  const oKho = d => o('Kho xuất hàng ở POS Cake', chon('kho', d.ds_kho.map(k => [k.id, k.ten]), d.kho || (d.ds_kho.length === 1 ? d.ds_kho[0].id : ''), { rong: 'Chọn kho' }), { goi: 'Đơn đẩy sang sẽ nằm ở kho này' });
  const nutToi = (den, ten) => html`<a class="nut chinh di-lay" href="${den}">${ten}</a>`, dongKhiDi = dlg => on(dlg, 'click', 'a.di-lay', () => dlg.dong());
  const baoThieuKho = () => App.modal({ tieuDe: 'Chưa có danh sách kho', rong: 'nho', than: html`<p>CRM chưa lấy được kho từ POS Cake. Ở màn Đồng bộ POS bấm <b>Lấy về ngay</b>, chờ xong rồi thử lại.</p>${App.hien === 'dong-bo' ? '' : nutToi('#dong-bo', 'Mở Đồng bộ POS')}`, mo: dongKhiDi });
  function hopKho(d, xong) {
    if (!d.ds_kho?.length) return baoThieuKho();
    App.modal({ tieuDe: 'Đổi kho xuất hàng', rong: 'nho', nut: 'Đổi kho', than: html`<div class="luoi mot">${oKho(d)}</div><p class="mo">Chỉ áp dụng cho đơn đẩy từ bây giờ. Đơn đã sang POS Cake giữ kho cũ.</p>`,
      luu: async f => {
        if (!f.kho) throw new Error('Chọn kho trước');
        try { await api.post(G + '/bat', { bat: true, kho: f.kho, kho_cu: d.kho }, LAU()); App.toast('Đã đổi kho'); }
        catch (e) { if (e.ma !== 409) throw e; App.toast(e.message.replace('Tải lại rồi chọn lại', 'Màn đã tải lại, xem rồi chọn lại'), 'loi'); } /* màn đã cũ: đóng hộp, tải số mới */
        await xong();
      } });
  }
  /* Gửi lệnh bật. Mất mạng lúc chờ thì hỏi lại máy chủ xem đã bật chưa, không đoán. Ném lỗi có chuaRo khi vẫn chưa hỏi được */
  const nghi = ms => new Promise(r => setTimeout(r, ms));
  const guiBat = async kho => {
    try { return await api.post(G + '/bat', { bat: true, kho, moi: true }, { signal: AbortSignal.timeout(20000) }); }
    catch (e) {
      if (!e.mang && !(e.ma >= 502)) throw e;
      for (const cho of [800, 2000, 4000]) {
        await nghi(cho);
        let t; try { t = await api.get(G); } catch { continue; }
        if (t.bat) return { da_bat: true, kho: t.kho, kho_ten: (t.ds_kho || []).find(k => String(k.id) === String(t.kho))?.ten || t.kho, nguoi: '', dung: t.dung };
        throw new Error('Mạng đứt nên chưa bật được. Bấm Bật đẩy đi lần nữa');
      }
      throw Object.assign(new Error('Mạng đứt, chưa rõ đã bật chưa. Có mạng lại thì CRM tự kiểm'), { chuaRo: true });
    }
  };
  /* Đóng hộp lúc còn chưa rõ: theo tiếp khoảng mười phút, thấy đã bật thì làm tiếp như vừa bật xong */
  const theoBat = async xong => {
    for (let i = 0; i < 48; i++) {
      await nghi(i < 12 ? 5000 : 15000);
      let t; try { t = await api.get(G); } catch { continue; }
      if (t.bat) { App.toast('Đẩy đơn sang POS Cake đã bật từ lệnh lúc nãy'); await xong(); }
      return t.bat;
    }
    return false;
  };
  function hopBat(d, xong) {
    if (!d.ds_kho?.length) return void baoThieuKho();
    const DOI = [['don', 'Từ nay lên đơn ở CRM', 'Đơn tự sang POS Cake. Đừng lên lại đơn đó ở POS Cake, sẽ thành hai đơn.'],
      ['sua', 'Sửa hoặc hủy ở CRM thì POS Cake đổi theo', 'Hai bên khác nhau thì bản CRM ghi đè lên POS Cake.'],
      ['kho', 'Kho trừ khi đơn sang Chờ chuyển hàng', 'POS Cake trừ kho. CRM không tự trừ.'],
      ['dong_ho', 'Đơn cũ không tự đẩy', 'Đơn đã có trong CRM trước lúc bật giữ nguyên như bây giờ.'], ...(d.xn ? [['xong', 'Đã xác nhận chỉ đồng bộ từ lúc bật', 'Đơn xác nhận ở CRM trước đó hoặc trong lúc tắt không tự sang. Ghi lại Đã xác nhận, hoặc xác nhận ở POS Cake.']] : [])];
    let dangGui = false, chuaRo = false;
    const dlg = App.modal({
      tieuDe: 'Bật đẩy đơn từ CRM sang POS Cake', nut: 'Bật đẩy đi', huy: 'Để sau', rong: 'dp-hop-bat',
      than: html`${huong('day')}<h3>Bật xong sẽ khác thế này</h3><ul class="dp-doi">${DOI.map(([i, t, n]) => html`<li>${icon(i)}<div><b>${t}</b><span>${n}</span></div></li>`)}</ul>
        <div class="luoi mot">${oKho(d)}</div>
        <label class="kiem dp-dong-y"><input type="checkbox" name="khoa"><span>Khóa POS Cake đang dùng đã có quyền ghi đơn<small>Khóa chỉ đọc thì lấy về được nhưng không đẩy đi được. <a href="#ket-noi">Xem hoặc đổi khóa ở màn Kết nối</a></small></span></label>`,
      luu: async f => {
        if (!f.kho) throw new Error('Chọn kho xuất hàng trước');
        if (!f.khoa) throw new Error('Xem lại khóa đã có quyền ghi đơn chưa, rồi đánh dấu vào ô');
        let r; dangGui = true;
        dlg.tabIndex = -1; dlg.focus?.({ preventScroll: true }); /* nút gửi bị khóa thì con trỏ rơi ra ngoài hộp, bấm Esc nhiều lần trình duyệt sẽ ép đóng */
        try { r = await guiBat(f.kho); chuaRo = false; } catch (e) { chuaRo = !!e.chuaRo; if (chuaRo && dlg.open === false) theoBat(xong); throw e; } finally { dangGui = false; }
        if (String(r.kho) !== String(f.kho)) dlg.cho = new Promise(daXem => App.modal({ tieuDe: 'Đã có người bật trước', rong: 'nho', than: html`<p>${r.nguoi || 'Người khác'} vừa bật đẩy đơn với kho <b>${r.kho_ten}</b>, nên CRM giữ kho đó, không dùng kho bạn vừa chọn.</p><p>Muốn đổi thì vào Đồng bộ POS, bấm nút ba chấm, chọn Đổi kho.</p>` }).addEventListener('close', daXem)); /* đọc xong báo này mới mở phiếu, kẻo phiếu che mất */
        else App.toast(r.dung ? 'Đẩy đơn đã bật nhưng đang tạm dừng vì lỗi. Vào Đồng bộ POS bấm Chạy tiếp' : 'Đã bật. Đơn lên ở CRM từ giờ tự sang POS Cake', r.dung ? 'loi' : undefined);
        await xong();
      },
    });
    /* Lệnh đã đi thì Để sau không rút lại được: giữ hộp tới khi biết kết quả */
    const dongThu = dlg.thuDong;
    dlg.thuDong = async () => dangGui ? App.toast('Đang gửi lệnh bật, chờ một chút') : dongThu();
    dlg.addEventListener('close', () => { if (chuaRo) theoBat(xong); });
    return dlg;
  }

  /* Bật ngay tại màn đang đứng, ví dụ bấm Lên đơn lúc đẩy đơn còn tắt. sau() chạy khi hộp đã đóng và chiều đẩy đang bật */
  let dangHoi = false, hopDangMo = null; /* mạng chậm mà bấm hai lần thì vẫn chỉ một hộp: hai hộp là bật hai lần, lần sau đổi mất kho */
  const batDay = async sau => {
    if (dangHoi || hopDangMo?.open) return;
    let d, bat = false;
    dangHoi = true;
    try { if (!await App.lam(null, async () => { d = await api.get(G); })) return; } finally { dangHoi = false; }
    const moi = async () => { await App.taiMeta(); App.lamMoi(); };
    if (d.bat) { await moi(); return void sau?.(); } /* người khác vừa bật */
    if (!d.noi) return void App.modal({ tieuDe: 'Chưa nối POS Cake', rong: 'nho', than: html`<p>Nối POS Cake xong mới đẩy đơn từ CRM sang được.</p>${nutToi('#ket-noi', 'Nối POS Cake')}`, mo: dongKhiDi });
    /* Hộp đóng trước khi biết kết quả thì biết xong mới chạy tiếp, trừ khi người dùng đã sang việc khác */
    let daDong = false; const noi = location.hash;
    const hop = hopDangMo = hopBat(d, async () => { bat = true; await moi(); if (daDong && location.hash === noi && !$('dialog[open]')) sau?.(); });
    hop?.addEventListener('close', async () => { daDong = true; if (!bat) return; await hop.cho; sau?.(); });
  };

  /* Đẩy đơn đang tắt: người bật được thì bật luôn tại chỗ, xong chạy tiếp sau(). Người khác thì nói lên đơn ở đâu, ai bật */
  App.dayDangTat = (viec, sau) => {
    const quanLy = App.co('cd_du_lieu');
    if (quanLy && App.co('cd_tien')) return batDay(sau);
    App.modal({
      tieuDe: viec, rong: 'nho', mo: dongKhiDi,
      than: quanLy ? html`<p>Dự án này chưa bật đẩy đơn sang POS Cake, nên CRM chưa ghi gì sang đó.</p><p>Bật xong thì đơn lên, sửa, hủy ở CRM tự sang POS Cake, và gửi hãng được ngay từ đây.</p><p>${App.chiTien}</p>${nutToi('#dong-bo', 'Mở Đồng bộ POS')}`
        : html`<p>Dự án này chưa bật đẩy đơn sang POS Cake. Bạn lên đơn ở POS Cake, CRM tự lấy về sau ít phút.</p><p>Muốn lên ngay tại đây thì nhờ quản lý bật ở màn Đồng bộ POS.</p>`,
    });
  };

  /* ---------- So hai bên ---------- */
  /* Vì sao một ô không đẩy được, đoán theo loại ô */
  const viSao = c => {
    const s = `${c.k} ${c.ten}`;
    return c.vi || (/kho(?!\p{L})/iu.test(s) ? 'Kho do POS Cake quyết' : /món|hàng|dong|items/i.test(s) && !/giao|trạng/i.test(s) ? 'Muốn đổi món thì bấm Sửa đơn'
      : /giao|trạng|status|vận|ma_vd/i.test(s) ? 'POS Cake quyết ô này' : 'POS Cake không cho sửa ô này từ ngoài vào');
  };
  const oChu = v => v == null || v === '' ? html`<span class="mo">Trống</span>` : typeof v === 'number' ? fmt.so(v) : Array.isArray(v) ? v.join(', ') : String(v);

  App.soPos = (ids, xong) => {
    ids = [...new Set([].concat(ids).map(Number))].filter(Boolean);
    if (!ids.length) return;
    const du = ids.length - SO_TOI_DA; ids = ids.slice(0, SO_TOI_DA);
    const duocLay = App.co('cd_du_lieu'), duocDay = App.co('don_tao');
    let ds = [], thieu = [], huongDi = '', chiKhac = ids.length > 1, bo = new Set(), dangLam = false, luot = 0;
    const dlg = App.modal({ tieuDe: ids.length === 1 ? `So đơn #${ids[0]} ở hai bên` : `So ${ids.length} đơn ở hai bên`, rong: 'rong dp-hop-so', than: html`<div data-so-than><p class="dp-doc" role="status">Đang đọc đơn ở POS Cake...</p></div>` });
    $('form', dlg).insertAdjacentHTML('beforeend', '<footer data-so-chan hidden></footer>');
    const than = $('[data-so-than]', dlg), chan = $('[data-so-chan]', dlg);

    const khac = r => (r.o || []).filter(c => c.khac), dayDuoc = r => khac(r).filter(c => c.day_duoc);
    /* Đơn nào làm được theo từng chiều. Chiều lấy về cần đọc được bản POS */
    const giong = r => !!r.giong, lamDuoc = (r, h) => h === 've' ? !!r.ma_pos && (khac(r).length > 0 || giong(r)) : !r.chan && dayDuoc(r).length > 0;
    const seLam = h => ds.filter(r => lamDuoc(r, h) && !bo.has(r.id));

    const theHuong = (h, tieuDe, moTa, tat) => html`<label class="the-chon dp-chieu ${h}"><input type="radio" name="chieu" value="${h}" ${huongDi === h ? 'checked' : ''} ${tat ? 'disabled' : ''}><span>${huong(h)}<b>${tieuDe}</b><small>${tat || moTa}</small></span></label>`;
    const oBang = r => {
      const hien = chiKhac ? khac(r) : r.o, h = huongDi && lamDuoc(r, huongDi) && !bo.has(r.id) ? huongDi : ''; /* đơn không làm thì không đánh dấu giữ, thay */
      return html`<table class="dp-so ${h}"><thead><tr><th>Ô</th><th class="crm">Trong CRM${h ? html`<small>${h === 'day' ? 'Bản được giữ' : 'Sẽ bị thay'}</small>` : ''}</th><th class="pos">Ở POS Cake${h ? html`<small>${h === 've' ? 'Bản được giữ' : 'Sẽ bị thay'}</small>` : ''}</th></tr></thead><tbody>${hien.map(c => {
        const thay = c.khac && (h === 've' || h === 'day' && c.day_duoc);
        return html`<tr class="${c.khac ? 'khac' : ''}"><th scope="row">${c.ten}${c.khac ? html`<span class="dp-nhan-khac">Khác</span>` : ''}</th>
          <td class="crm ${thay ? (h === 'day' ? 'giu' : 'mat') : ''}" data-ben="CRM"><span>${oChu(c.crm)}</span></td><td class="pos ${thay ? (h === 've' ? 'giu' : 'mat') : ''}" data-ben="POS Cake"><span>${oChu(c.pos)}</span></td></tr>
          ${c.khac && !c.day_duoc && h !== 've' ? html`<tr class="dp-vi"><td colspan="3">${icon('khoa')}<b>${c.ten}</b> không đẩy đi được: ${viSao(c)}</td></tr>` : ''}`;
      })}</tbody></table>`;
    };
    const oDon = r => {
      const n = khac(r).length, nhieu = ds.length > 1, duoc = huongDi && lamDuoc(r, huongDi);
      return html`<section class="dp-don"><div class="dp-don-dau">${nhieu && huongDi ? html`<input type="checkbox" data-lam-don="${r.id}" aria-label="Làm với đơn ${r.id}" ${duoc && !bo.has(r.id) ? 'checked' : ''} ${duoc ? '' : 'disabled'}>` : ''}
          <h3>#${r.id} ${r.ten || ''}</h3><small class="mo so">${r.ma_pos ? `POS Cake: ${r.ma_pos}` : r.ten ? 'Chưa có ở POS Cake' : ''}</small>${(r.o || []).length ? html`<span class="tt ${n ? 'chu-y' : 'tot'}">${n ? `Khác ${n} ô` : 'Giống nhau'}</span>` : ''}</div>
        ${r.chan && (n || giong(r) || !r.o?.length) ? html`<p class="nhac vang">${icon('canh')}<span>${(r.o || []).length && !giong(r) ? 'Chưa đẩy đè được: ' : ''}${cau(r.chan)}.${giong(r) && duocDay ? html`<button type="button" class="nut be" data-khong-phai="${r.id}">Là đơn khác, gửi tiếp</button>` : ''}</span></p>` : ''}
        ${(r.o || []).length && (n || !chiKhac) ? oBang(r) : ''}</section>`;
    };
    const veSo = () => {
      const coKhac = ds.some(r => khac(r).length || giong(r)), y = than.closest('.than').scrollTop;
      const tatDay = !App.meta.don_ngoai?.day ? 'Chiều đẩy đi đang tắt' : !duocDay ? 'Tài khoản của bạn chưa có quyền này' : !ds.some(r => lamDuoc(r, 'day')) ? 'Không có ô nào đẩy đi được' : '';
      const tatVe = !duocLay ? 'Cần người có quyền quản lý dữ liệu' : !ds.some(r => lamDuoc(r, 've')) ? 'Đơn chưa có ở POS Cake' : '';
      ve(than, html`${du > 0 ? html`<p class="nhac vang">${icon('canh')}<span>Mỗi lần so được ${SO_TOI_DA} đơn. Còn ${fmt.so(du)} đơn, làm xong lượt này rồi so tiếp.</span></p>` : ''}
        ${thieu.length ? html`<div class="nhac vang">${icon('canh')}<div>${thieu.map(t => html`<p>Đơn #${t.id}: ${cau(t.vi)}.</p>`)}</div></div>` : ''}
        ${coKhac ? html`<fieldset class="dp-chon-chieu"><legend>Giữ bản nào?</legend><div>${theHuong('day', 'Giữ bản CRM', 'Ghi đè lên đơn ở POS Cake', tatDay)}${theHuong('ve', 'Giữ bản POS Cake', 'Ghi đè lên đơn trong CRM', tatVe)}</div></fieldset>` : ds.some(r => r.o?.length) ? html`<p class="nhac">${icon('xong')}<span>Hai bên giống nhau, không phải làm gì.</span></p>` : ''}
        ${ds.some(r => r.o?.length) ? html`<label class="kiem dp-chi-khac"><input type="checkbox" data-chi-khac ${chiKhac ? 'checked' : ''}><span>Chỉ hiện ô khác nhau</span></label>` : ''}${ds.map(oDon)}`);
      than.closest('.than').scrollTop = y;
      const n = huongDi ? seLam(huongDi).length : 0, kem = ds.length > 1 && n ? ` (${n} đơn)` : '';
      chan.hidden = false;
      ve(chan, html`<button type="button" class="nut" data-dong>Đóng</button>${coKhac ? html`<button type="button" class="nut ${huongDi === 'day' ? 'dp-nut-day' : huongDi ? 'dp-nut-ve' : ''}" data-chot ${n ? '' : 'disabled'}>${!huongDi ? 'Chọn giữ bản nào trước' : huongDi === 'day' ? html`${icon('len')}Ghi đè lên POS Cake${kem}` : html`${icon('tai')}Lấy bản POS về CRM${kem}`}</button>` : ''}`);
    };
    const doc = async () => {
      const l = ++luot; huongDi = ''; bo = new Set(); chan.hidden = true;
      ve(than, html`<p class="dp-doc" role="status">Đang đọc đơn ở POS Cake...</p>`);
      try {
        const r = await api.post(G + '/so', { ids }, LAU()); if (l !== luot || !dlg.isConnected) return;
        ds = r.ds || []; const co = new Set(ds.map(x => x.id)), vi = new Map((r.bo_qua || []).map(x => [x.id, x.vi]));
        thieu = ids.filter(i => !co.has(i)).map(id => ({ id, vi: vi.get(id) || 'Chưa so được đơn này' }));
        veSo();
      } catch (e) { if (l === luot && dlg.isConnected) ve(than, trong('Chưa đọc được đơn ở POS Cake', e.message, html`<button type="button" class="nut" data-doc-lai>Thử lại</button>`)); }
    };
    const chot = async nut => {
      const h = huongDi, lam = seLam(h); if (!lam.length || dangLam) return;
      const soO = lam.reduce((t, r) => t + (h === 'day' ? dayDuoc(r) : khac(r)).length, 0), tenDon = lam.length === 1 ? `đơn #${lam[0].id}` : `${lam.length} đơn`;
      const noiMoi = h === 've' && lam.some(giong), conKhac = h === 'day' && lam.some(r => khac(r).length > dayDuoc(r).length);
      const dongY = await App.hoi(h === 'day' ? `Ghi đè ${tenDon} lên POS Cake?` : `Lấy bản POS về, thay ${tenDon} trong CRM?`, {
        nut: h === 'day' ? 'Ghi đè lên POS Cake' : 'Lấy bản POS về CRM', nguy: true,
        giaiThich: h === 'day' ? `${fmt.so(soO)} ô ở POS Cake sẽ đổi theo CRM. Nội dung cũ của các ô này ở POS Cake sẽ mất.${conKhac ? ' Ô không đẩy được vẫn khác nhau.' : ''}`
          : `${fmt.so(soO)} ô trong CRM sẽ đổi theo POS Cake. Nội dung cũ trong CRM sẽ mất, thay đổi đang chờ đẩy của đơn này cũng bỏ.${noiMoi ? ' Đơn CRM sẽ gắn với đơn đang xem ở POS Cake, không gửi thêm đơn mới.' : ''}`,
      });
      if (!dongY || !dlg.isConnected) return;
      dangLam = true; let r;
      const ok = await App.lam(nut, async () => { r = await api.post(G + (h === 'day' ? '/day' : '/lay'), { ids: lam.map(x => x.id), ...(h === 'day' ? { dau: Object.fromEntries(lam.map(x => [x.id, x.dau])) } : {}) }, LAU()); });
      dangLam = false; if (!ok) return;
      const n = r.xong?.length || 0;
      if (n) App.toast(h === 'day' ? `Đang ghi đè ${fmt.so(n)} đơn lên POS Cake` : `Đã lấy ${fmt.so(n)} đơn từ POS Cake về CRM`);
      if (n) xong?.();
      /* Còn đơn chưa làm được (vd POS Cake vừa đổi): nói lý do. Chưa đơn nào xong thì giữ hộp và đọc lại bản mới */
      if (r.bo_qua?.length) { if (n) dlg.dong(); else doc(); baoBoQua(r.bo_qua, `${fmt.so(r.bo_qua.length)} đơn chưa làm được`); } else dlg.dong();
    };
    on(dlg, 'change', '[name=chieu]', i => { huongDi = i.value; veSo(); $(`[name=chieu][value=${huongDi}]`, dlg)?.focus({ preventScroll: true }); });
    on(dlg, 'change', '[data-chi-khac]', i => { chiKhac = i.checked; veSo(); $('[data-chi-khac]', dlg).focus({ preventScroll: true }); });
    on(dlg, 'change', '[data-lam-don]', i => { const id = +i.dataset.lamDon; i.checked ? bo.delete(id) : bo.add(id); veSo(); $(`[data-lam-don="${id}"]`, dlg)?.focus({ preventScroll: true }); });
    on(dlg, 'click', '[data-chot]', chot);
    on(dlg, 'click', '[data-doc-lai]', doc);
    on(dlg, 'click', '[data-khong-phai]', async b => { const id = +b.dataset.khongPhai; if (!await donKhac(b, id, ds.find(r => r.id === id)?.ma_pos)) return; xong?.(); ds.length > 1 ? doc() : dlg.dong(); });
    doc();
    return dlg;
  };
})();
