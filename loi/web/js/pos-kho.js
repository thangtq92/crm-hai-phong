'use strict';
/* Tồn kho, xuất nhập tồn, combo, khuyến mại lấy từ POS Cake. Chỉ xem */
(() => {
  const TAB = [['', 'Tồn kho'], ['xnt', 'Xuất nhập tồn'], ['nhap', 'Gợi ý nhập'], ['combo', 'Combo'], ['km', 'Khuyến mại'], ['cho', 'Khách chờ']];
  const coCho = () => App.veChoHang && ['khach', 'tien-trinh', 'tro-ly', 'don', 'lich', 'viec'].some(k => App.co(k)); /* có xem được khách */
  const TT = { con: ['Còn hàng', 'tot'], sap: ['Sắp hết', 'chu-y'], thieu: ['Thiếu màu, size', 'chu-y'], het: ['Hết hàng', 'xau'], ngung: ['Ngừng bán', ''], an: ['Chưa rõ số', ''] };
  const LOC = [['', 'Tất cả', 'tat_ca'], ['con', 'Còn hàng'], ['sap', 'Mẫu sắp hết'], ['thieu', 'Thiếu màu, size'], ['het', 'Mẫu hết hàng'], ['ve', 'Đang hoàn về'], ['ngung', 'Ngừng bán']];
  const HINH = { '': ['hop', 'xanh'], con: ['xong', 'la'], sap: ['dong_ho', 'vang'], thieu: ['cot', 'cam'], het: ['canh', 'do'], ve: ['lui', 'tim'], ngung: ['dong', 'xam'] };
  const CON = [['d7', '1 tuần', 'Hết trong 7 ngày'], ['d14', '2 tuần', 'Còn 8 đến 14 ngày'], ['d30', '1 tháng', 'Còn 15 đến 30 ngày'], ['d90', '3 tháng', 'Còn 31 đến 90 ngày'], ['dai', 'Lâu hơn', 'Còn hơn 90 ngày'], ['khong', 'Nằm im', 'Còn hàng mà 14 ngày không bán được cái nào']];
  const GAP = App.gapHinh('kho-hinh');
  const nhan = t => html`<span class="tt ${TT[t][1]}">${t === 'sap' ? 'Có màu, size sắp hết' : TT[t][0]}</span>`; /* nhãn của cả sản phẩm */
  const ngayChu = n => n == null ? '' : n < 1 ? 'dưới 1 ngày' : n > 365 ? 'hơn 1 năm' : `${fmt.so(n)} ngày`;
  const khoa = s => s.ma || s.sp; /* mỗi dòng một mã CRM, chưa khớp mã thì một sản phẩm ở POS Cake */
  const duong = q => Object.fromEntries(Object.entries(q).filter(([, v]) => v));

  App.page('pos-kho', {
    ten: 'Tồn kho', icon: 'kho', nhom: 'Đơn và kho', quyen: ['cd_gia', 'don'],
    async render(el, q) {
      const tabs = TAB.filter(t => t[0] !== 'cho' || coCho()), tab = tabs.some(t => t[0] === q.tab) ? q.tab : '';
      ve(el, html`<div class="dau"><div><h1>Tồn kho</h1><p data-luc>Số lấy từ POS Cake</p></div></div>
        <div class="tab gach" role="group" aria-label="Phần">${tabs.map(([k, t]) => html`<button type="button" data-phan="${k}" aria-pressed="${String(k === tab)}">${t}</button>`)}</div><div data-bao></div><div data-than></div>`);
      on(el, 'click', '[data-phan]', b => App.diToi('pos-kho', duong({ tab: b.dataset.phan })));
      if (tab === 'cho') return App.veChoHang($('[data-than]', el), q, d => baoTinh(el, d));
      await (tab === 'xnt' ? veXNT : tab === 'nhap' ? NhapHang.ve : tab ? veUuDai : veTon)($('[data-than]', el), q, tab, d => baoTinh(el, d));
    },
  });

  /* Dòng giờ lấy số và lời nhắc khi số đã cũ, bị lỗi hay kho nào không xem được */
  function baoTinh(el, d) {
    $('[data-luc]', el).textContent = d.luc ? `Số lấy từ POS Cake lúc ${fmt.gio(d.luc)}` : 'Số lấy từ POS Cake';
    const nhac = [];
    if (d.co && d.chua_nhap) nhac.push('Cửa hàng này chưa nhập tồn ở POS Cake, số đang là 0 hết nên CRM không biết còn hay hết hàng. Nhập tồn ở POS Cake thì số tự về đây');
    if (d.co && !d.bat) nhac.push('Kết nối POS Cake đang tắt nên số dưới đây không còn cập nhật');
    else if (d.co && d.loi) nhac.push(`${d.loi}. Đang hiện số lấy lần trước`);
    else if (d.co && d.cu) nhac.push('Hơn 1 giờ chưa lấy được số mới, xem lại ở POS Cake trước khi hứa với khách');
    if (d.an?.length) nhac.push(`Khóa POS Cake chưa được xem số lượng ở ${d.an.join(', ')}`);
    if (d.loi_kho) nhac.push(d.loi_kho);
    ve($('[data-bao]', el), nhac.map(t => html`<p class="nhac vang pk-nhac">${icon('canh')}<span>${t}</span></p>`));
  }
  const chuaCo = (d, ten) => html`<div class="bang">${trong(d.loi ? `Chưa lấy được ${ten}` : d.bat ? `Đang chờ lấy ${ten}` : 'Chưa bật kết nối POS Cake',
    d.loi || (d.bat ? 'CRM lấy từ POS Cake 10 phút một lần. Quay lại sau ít phút.' : `Bật kết nối thì ${ten} tự hiện ở đây.`),
    App.co('cd_du_lieu') ? html`<a class="nut" href="#ket-noi">Mở màn Kết nối</a>` : '')}</div>`;

  /* ---------- Tồn kho ---------- */
  async function veTon(el, q, _, bao) {
    const S = { q: q.q || '', kho: q.kho || '', tt: LOC.some(l => l[0] === q.tt) ? q.tt : '', con: CON.some(c => c[0] === q.con) ? q.con : '', trang: +q.trang || 1 }, mo = new Map(); /* sản phẩm đang mở -> kho đang xem */
    let d = null, luot = 0, moi = soDong();
    ve(el, html`<div class="pk-tt" data-tab></div><div data-so></div><div class="sp-loc" data-loc-thanh><input type="search" name="q" value="${S.q}" placeholder="Tìm mã, tên, màu" aria-label="Tìm sản phẩm" enterkeyhint="search"><select name="kho" aria-label="Kho" hidden></select><span data-cho-gap></span></div><div data-bang></div>`);
    const bang = $('[data-bang]', el);

    const oLuoi = (b, k) => {
      const v = k ? b.kho[k] : b;
      if (!v) return html`<span role="cell" class="mo">–</span>`;
      const t = b.tt === 'ngung' ? 'ngung' : !k ? b.tt : v.an ? 'an' : v.ban <= 0 ? 'het' : v.sap ? 'sap' : 'con';
      const phu = [v.no && `nợ ${fmt.so(v.no)}`, v.ve && `+${fmt.so(v.ve)} về`].filter(Boolean).join(', ');
      const day = [`Bán được ${fmt.so(v.ban)}`, `có thật trong kho ${fmt.so(v.that)}`, v.cho && `khách chờ ${fmt.so(v.cho)}`, v.dat && `đang đặt mua ${fmt.so(v.dat)}`, v.giao && `đang giao ${fmt.so(v.giao)}`, v.ve && `đang hoàn về ${fmt.so(v.ve)}`, v.loi && `hàng lỗi ${fmt.so(v.loi)}`].filter(Boolean).join(', ');
      return html`<span role="cell" class="pk-o ${t}" title="${t === 'an' ? (d.chua_nhap ? 'POS Cake chưa nhập tồn' : 'Khóa POS Cake chưa được xem số này') : day}"><b class="so">${t === 'an' ? '?' : fmt.so(v.ban)}</b>${t === 'ngung' ? html`<small>ngừng bán</small>` : phu ? html`<small class="so">${phu}</small>` : ''}</span>`;
    };
    const luoi = s => {
      const dong = [...new Map(s.bt.map(b => [`${b.mau}|${b.khac}`, [b.mau, b.khac].filter(Boolean).join(', ')]))], coKho = d.kho.filter(k => k.id && s.bt.some(b => b.kho[k.id]));
      const k = S.kho || (coKho.some(x => x.id === mo.get(khoa(s))) ? mo.get(khoa(s)) : ''), cot = s.size.some(Boolean) ? s.size : [''];
      return html`${!S.kho && coKho.length > 1 ? html`<div class="tab" role="group" aria-label="Xem theo kho">${[{ id: '', ten: 'Tất cả kho' }, ...coKho].map(x => html`<button type="button" data-xem-kho="${x.id}" aria-pressed="${String(x.id === k)}">${x.ten}</button>`)}</div>` : ''}
        <div class="pk-cuon"><div class="pk-luoi" role="table" aria-label="Tồn theo màu và size của ${s.ten}" style="--cot:${cot.length}">
          <div role="row"><span role="columnheader">Màu</span>${cot.map(c => html`<span role="columnheader">${c || (s.size.length > 1 ? 'Khác' : 'Bán được')}</span>`)}</div>
          ${dong.map(([kh, ten]) => html`<div role="row"><span role="rowheader">${ten || 'Mọi màu'}</span>${cot.map(c => { const o1 = s.bt.filter(b => `${b.mau}|${b.khac}` === kh && b.size === c); return o1.length ? html`<span class="pk-gop" role="none">${o1.map(b => oLuoi(b, k))}</span>` : html`<span role="cell" class="mo">–</span>`; })}</div>`)}</div></div>
        <small class="mo">Số trong ô là số bán được. ${[s.cho && `Khách đang chờ hàng ${fmt.so(s.cho)}`, s.dat && `đang đặt mua ${fmt.so(s.dat)}`, s.giao && `đang giao ${fmt.so(s.giao)}`, s.loi && `hàng lỗi ${fmt.so(s.loi)}`].filter(Boolean).join(', ')}</small>`;
    };
    const dong = s => {
      const dang = mo.has(khoa(s));
      return html`<tr data-id="${khoa(s)}" class="${dang ? 'pk-dang' : ''}"><td class="dau-the"><button type="button" class="pk-ten" data-mo aria-expanded="${String(dang)}">${anhSP(s.ma || { anh: [] })}<span><b>${s.ten}</b><small>${s.ma || s.ma_pos}${s.ma ? '' : html` <span class="pk-chua">chưa khớp với CRM</span>`}</small></span>${icon('xuong')}</button></td>
        <td class="phai-chu so" data-nhan="Bán được"><b>${s.tt === 'an' ? '?' : fmt.so(s.ban)}</b>${s.no ? html`<small>nợ khách ${fmt.so(s.no)}</small>` : ''}</td><td class="phai-chu so" data-nhan="Có thật trong kho">${s.tt === 'an' ? '?' : fmt.so(s.that)}</td><td class="phai-chu so" data-nhan="Đang hoàn về">${fmt.so(s.ve)}</td>
        <td class="phai-chu so" data-nhan="Còn bán khoảng">${ngayChu(s.ngay) || html`<span class="mo">Chưa có số</span>`}</td><td class="goc-the">${nhan(s.tt)}</td></tr>${dang ? html`<tr class="pk-mo" data-cua="${khoa(s)}"><td colspan="6" class="ca-dong">${luoi(s)}</td></tr>` : ''}`;
    };
    const veBang = () => {
      const loc = S.q || S.tt || S.kho || S.con;
      ve(bang, d.ds.length ? html`<div class="bang the">${phanTrang({ tong: d.tong, trang: d.trang, moi })}<table><thead><tr><th>Sản phẩm</th><th class="phai-chu">Bán được</th><th class="phai-chu">Có thật trong kho</th><th class="phai-chu">Đang hoàn về</th><th class="phai-chu" title="Theo số bán ra mỗi ngày trong 14 ngày trước hôm nay, bỏ ngày hết hàng, gồm cả đơn chờ xác nhận. Cùng cách tính với Gợi ý nhập">Còn bán khoảng</th><th>Tình trạng</th></tr></thead><tbody>${d.ds.map(dong)}</tbody></table></div>`
        : html`<div class="bang">${trong(loc ? 'Không có sản phẩm nào khớp' : 'POS Cake chưa có sản phẩm nào', loc ? '' : 'Thêm sản phẩm ở POS Cake, CRM tự lấy về sau ít phút.', loc ? html`<button type="button" class="nut" data-bo-loc>Xem tất cả</button>` : '')}</div>`);
    };
    const tai = async () => {
      const l = ++luot, kq = await App.nap(bang, () => api.get('/api/pos/kho', { ...S, moi_trang: moi }));
      if (l !== luot) return;
      d = kq; S.trang = d.trang; bao(d);
      $('[data-loc-thanh]', el).hidden = !d.co;
      if (!d.co) { ve($('[data-tab]', el), ''); ve($('[data-so]', el), ''); return ve(bang, chuaCo(d, 'tồn kho')); }
      const kho = d.kho.filter(k => k.id), oKho = $('[name=kho]', el), so = d.so;
      if (S.kho && !kho.some(k => k.id === S.kho)) S.kho = ''; /* kho này không còn ở POS Cake */
      oKho.hidden = kho.length < 2; oKho.classList.toggle('dang-loc', !!S.kho);
      ve(oKho, [['', 'Tất cả kho'], ...kho.map(k => [k.id, k.ten])].map(([v, t]) => html`<option value="${v}" ${v === S.kho ? 'selected' : ''}>${t}</option>`));
      const h = d.hinh, mo_ = GAP.mo(), tab = $('[data-tab] .tm-nhom', el), x = tab?.scrollLeft || 0;
      if (S.con && !h) S.con = ''; /* xem riêng một kho thì chưa tính được số ngày còn bán */
      const PHU = { '': mo_ ? 'trong danh mục' : `Bán được ${fmt.so(so.ban)}`, con: 'còn bán được', sap: `${fmt.so(so.bt_sap)} màu, size`, thieu: 'hết vài size', het: so.bt_het ? `${fmt.so(so.bt_het)} màu, size` : 'chưa có mẫu nào', ve: `${fmt.so(so.ve)} cái`, ngung: so.ngung_that ? `còn ${fmt.so(so.ngung_that)} trong kho` : '' };
      const GIAI = { sap: 'Theo mức báo sắp hết đặt ở POS Cake. Dòng dưới là số màu, size sắp hết của mọi mẫu', het: 'Mẫu đã hết sạch. Dòng dưới là số màu, size đã hết của mọi mẫu', thieu: 'Mẫu vẫn còn, nhưng có màu hoặc size đã hết', ve: 'Hàng khách không nhận, đang quay lại kho' };
      ve($('[data-tab]', el), Tam.nhom({ thuoc: 'data-loc', dang: S.tt, nhan: 'Tình trạng', ds: LOC.filter(([k, , n]) => ['', 'sap', 'het'].includes(k) || k === S.tt || d.dem[n || k]).map(([k, t, n]) => ({ khoa: k, ten: t, so: d.dem[n || k], phu: PHU[k], giai: GIAI[k] || '', icon: HINH[k][0], mau: HINH[k][1] })) }));
      if (x) $('[data-tab] .tm-nhom', el).scrollLeft = x;
      ve($('[data-cho-gap]', el), GAP.nut());
      const hang = (ten, ic, ds, phu, chu) => ds.length ? Tam.hang({ icon: ic, ten, phu, thuoc: 'data-ma-hinh', dang: S.q, ds: ds.slice(0, 3).map(r => ({ khoa: r.ma, ten: r.ma, hinh: anhSP(r.ma), phu: chu(r), giai: `${r.ten}, còn ${fmt.so(r.ban)}. Bấm để xem màu, size` })) }) : '';
      ve($('[data-so]', el), !mo_ ? '' : Tam.luoi([
        Tam.tien({ icon: 'hop', ten: 'Bán được', so: fmt.so(so.ban), phu: 'cái, còn hứa với khách được', duoi: [[fmt.so(so.that), 'có thật trong kho'], [fmt.so(so.ve), 'đang hoàn về'], [fmt.so(so.loi), 'hàng lỗi']] }),
        h ? Tam.cot({ icon: 'lich', ten: 'Còn bán được bao lâu', phu: 'gồm cả đơn chờ xác nhận', thuoc: 'data-con', dang: S.con || null, ds: CON.map(([k, t, g]) => ({ khoa: k, ten: t, so: h.dem[k], giai: `${g}. Tính theo số bán ra trong 14 ngày trước hôm nay, bỏ ngày hết hàng, gồm cả đơn chờ xác nhận` })) }) : '',
        h ? hang('Hết sớm nhất', 'canh', h.gap, 'nên nhập trước', r => `còn ${ngayChu(r.ngay)}`) : '',
        h ? hang('Nằm lâu', 'kho', h.lau, '14 ngày không bán, tính theo mã', r => `${fmt.so(r.ban)} cái`) : '',
      ]));
      veBang();
    };
    const doi = async them => {
      Object.assign(S, { trang: 1 }, them); mo.clear();
      try { await tai(); } catch (e) { return App.toast(e.message, 'loi'); }
      const p = new URLSearchParams(duong({ ...S, trang: S.trang > 1 ? S.trang : '' })), h = '#pos-kho' + (p.size ? '?' + p : '');
      if (el.isConnected && location.hash.startsWith('#pos-kho') && h !== location.hash) history.replaceState(null, '', h);
    };
    on(el, 'input', '[name=q]', tre(i => { if (S.q !== i.value.trim()) doi({ q: i.value.trim() }); }));
    on(el, 'change', '[name=kho]', s => doi({ kho: s.value }));
    on(el, 'click', '[data-loc]', b => doi({ tt: b.dataset.loc }));
    on(el, 'click', '[data-con]', b => doi({ con: S.con === b.dataset.con ? '' : b.dataset.con }));
    on(el, 'click', '[data-ma-hinh]', async b => { const ma = b.dataset.maHinh, bo = S.q === ma; $('[name=q]', el).value = bo ? '' : ma; await doi({ q: bo ? '' : ma, tt: '', con: '' }); if (!bo && d.ds?.length === 1) { mo.set(khoa(d.ds[0]), ''); veBang(); } });
    on(el, 'click', '[data-gap]', () => { GAP.doi(); doi(); });
    on(el, 'click', '[data-bo-loc]', () => { $('[name=q]', el).value = ''; doi({ q: '', tt: '', kho: '', con: '' }); });
    on(el, 'click', '.phan-trang [data-trang]', b => doi({ trang: +b.dataset.trang }));
    on(el, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; doi(); });
    on(bang, 'click', 'tr[data-id]', r => {
      const sp = r.dataset.id; mo.has(sp) ? mo.delete(sp) : mo.set(sp, '');
      veBang(); $$('tr[data-id]', bang).find(t => t.dataset.id === sp)?.querySelector('[data-mo]').focus({ preventScroll: true });
    });
    on(bang, 'click', '[data-xem-kho]', b => {
      const sp = b.closest('[data-cua]').dataset.cua, k = b.dataset.xemKho; mo.set(sp, k);
      const td = b.closest('td'); ve(td, luoi(d.ds.find(s => khoa(s) === sp)));
      $$('[data-xem-kho]', td).find(n => n.dataset.xemKho === k)?.focus({ preventScroll: true });
    });
    await tai();
    if (S.q && d.ds?.length === 1) { mo.set(khoa(d.ds[0]), ''); veBang(); } /* mở từ màn khác theo mã: thấy ngay màu, size */
  }

  /* ---------- Xuất nhập tồn: hỏi thẳng POS Cake lúc xem. Số xuất mang dấu trừ nên cộng ngang là ra cuối kỳ ---------- */
  const COT = [['nhap', 'Nhập hàng', 'Hàng nhập từ nhà cung cấp'], ['hoan', 'Hoàn về', 'Hàng khách trả, hãng giao trả về đã nhập lại kho'], ['ban', 'Bán ra'], ['vao', 'Chuyển vào', 'Nhận từ kho khác'], ['ra', 'Chuyển ra', 'Chuyển sang kho khác'], ['kiem', 'Kiểm kho', 'Tăng, giảm khi kiểm kho'], ['khac', 'Khác', 'Phần nhập, xuất còn lại ở POS Cake, gồm xuất trả nhà cung cấp']];
  const LOAI = [['that', 'Tồn thật trong kho'], ['ban', 'Số bán được']], NGAY_XNT = 92;
  const dau = n => n > 0 ? '+' + fmt.so(n) : n < 0 ? '−' + fmt.so(-n) : '0';
  const cho = ms => new Promise(r => setTimeout(r, ms));

  async function veXNT(el, q, _, bao) {
    let [k, tu, den] = ky.doc(q); if (soNgay(tu, den) >= NGAY_XNT) [k, tu, den] = ky.doc({});
    const S = { ky: k, tu, den, kho: q.kho || '', loai: q.loai === 'ban' ? 'ban' : 'that', xem: q.xem === 'het' ? 'het' : 'dong', q: q.q || '', trang: +q.trang || 1 }, mo = new Set();
    let d = null, luot = 0, moi = soDong();
    ve(el, html`${thanhKy(k, tu, den, { ds: ['nay', 'qua', ...Object.keys(ky.RIENG), '3', '7', '14', '30', '90', 'tuan', 'tuan_truoc', 'thang', 'truoc'], toiDa: NGAY_XNT })}<div class="sp-loc" data-loc-thanh><input type="search" name="q" value="${S.q}" placeholder="Tìm mã, tên, màu" aria-label="Tìm sản phẩm" enterkeyhint="search"><select name="kho" aria-label="Kho" hidden></select>${chon('loai', LOAI, S.loai, { nhan: 'Tính theo' })}
      <div class="tab" role="group" aria-label="Mẫu nào">${[['dong', 'Có biến động'], ['het', 'Tất cả']].map(([v, t]) => html`<button type="button" data-xem="${v}" aria-pressed="${String(v === S.xem)}">${t}</button>`)}</div></div><div data-than-xnt><div data-so></div><div data-lech></div><div data-bang></div></div>`);
    const than = $('[data-than-xnt]', el), bang = $('[data-bang]', el);

    const oSoDong = s => html`<td class="phai-chu so" data-nhan="Đầu kỳ">${fmt.so(s.dau)}</td>${COT.map(([c, t]) => html`<td class="phai-chu so ${s[c] ? '' : 'mo bo-dd'}" data-nhan="${t}">${dau(s[c])}</td>`)}<td class="phai-chu so" data-nhan="Cuối kỳ"><b>${fmt.so(s.cuoi)}</b></td>`;
    const dong = s => {
      const dang = mo.has(khoa(s));
      return html`<tr data-id="${khoa(s)}"><td class="dau-the"><button type="button" class="pk-ten" data-mo aria-expanded="${String(dang)}">${anhSP(s.ma || { anh: [] })}<span><b>${s.ten}</b><small>${s.xoa ? 'Hoặc mẫu vừa tạo, CRM chưa kịp lấy về' : html`${s.ma || s.ma_pos}${s.ma ? '' : html` <span class="pk-chua">chưa khớp với CRM</span>`}`}</small></span>${icon('xuong')}</button></td>${oSoDong(s)}</tr>
        ${dang ? s.bt.map(b => html`<tr class="xnt-con"><td class="dau-the">${b.ten || b.ma || 'Mọi màu'}${b.ngung && !s.xoa ? html` <small>ngừng bán</small>` : ''}</td>${oSoDong(b)}</tr>`) : ''}`;
    };
    const veBang = () => {
      const loc = S.q || S.kho || S.xem === 'dong';
      ve(bang, d.ds.length ? html`<div class="bang the xnt-bang">${phanTrang({ tong: d.tong, trang: d.trang, moi })}<table><thead><tr><th>Sản phẩm</th><th class="phai-chu">Đầu kỳ</th>${COT.map(([, t, g]) => html`<th class="phai-chu" title="${g || ''}">${t}</th>`)}<th class="phai-chu">Cuối kỳ</th></tr></thead>
        <tbody><tr class="xnt-tong"><td class="dau-the"><b>Tổng các sản phẩm đang liệt kê</b> <small>${fmt.so(d.tong)} sản phẩm</small></td>${oSoDong(d.tong_cong)}</tr>${d.ds.map(dong)}</tbody></table></div>`
        : html`<div class="bang">${trong(S.q ? 'Không có sản phẩm nào khớp' : S.xem === 'dong' ? 'Kho chưa có nhập, xuất trong những ngày này' : 'POS Cake chưa có sản phẩm nào', '', loc ? html`<button type="button" class="nut" data-bo-loc>Xem tất cả sản phẩm</button>` : '')}</div>`);
    };

    const bangLech = (ds, cot) => html`<div class="bang the"><table><thead><tr><th>Mẫu</th><th>Kho</th>${cot.map(c => html`<th class="phai-chu">${c[0]}</th>`)}</tr></thead><tbody>${ds.map(r => html`<tr><td class="dau-the">${r.ten}<small>${[r.bt, r.ma].filter(Boolean).join(' · ')}</small></td><td data-nhan="Kho">${r.kho}</td>${cot.map(([t, f]) => html`<td class="phai-chu so" data-nhan="${t}">${f(r)}</td>`)}</tr>`)}</tbody></table></div>`;
    const ganLech = (sel, ds, cot) => { const h = $(sel, el); if (h) App.chiaTrang(h, ds, x => bangLech(x, cot)); };
    const veLech = () => {
      const s = d.so_sanh, n = d.so_lech_cong, tenLoai = LOAI.find(l => l[0] === d.loai)[1].toLowerCase(), nut = App.co('ghi') ? html`<button type="button" class="nut be" data-lay-lai>${icon('lap')}Lấy lại số</button>` : '';
      const nhieu = (so, ds) => so > ds.length ? html`<p class="mo">Đang hiện ${fmt.so(ds.length)} dòng lệch nhiều nhất.</p>` : '';
      ve($('[data-lech]', el), html`${n ? html`<div class="nhac do xnt-nhac">${icon('canh')}<div><b>${fmt.so(n)} dòng cộng không khớp ở POS Cake</b><p>Đầu kỳ cộng nhập, xuất không bằng cuối kỳ. Xem lại các mẫu này ở POS Cake.</p><details><summary>Xem mẫu không khớp</summary>${nhieu(n, d.lech_cong)}<div data-ds-cong></div></details></div></div>` : ''}
        ${!s || !s.da_so ? '' : s.so ? html`<div class="nhac vang xnt-nhac">${icon('canh')}<div><b>${fmt.so(s.so)} số tồn khác nhau giữa POS Cake và CRM</b><p>POS Cake lúc ${fmt.gio(d.luc)}, CRM lấy số lúc ${fmt.gio(s.luc)}. CRM lấy 10 phút một lần nên lệch ít do vừa có đơn, vừa nhập hàng là bình thường.</p>
          <details><summary>Xem mẫu lệch</summary>${nhieu(s.so, s.ds)}<div data-ds-lech></div></details>${nut}</div></div>`
          : html`<p class="nhac xnt-nhac">${icon('xong')}<span>Cuối kỳ khớp với tồn trong CRM (${tenLoai}), CRM lấy số lúc ${fmt.gio(s.luc)}.</span></p>`}`);
      if (n) ganLech('[data-ds-cong]', d.lech_cong, [['Cộng ra', r => fmt.so(r.tinh)], ['Cuối kỳ POS Cake', r => fmt.so(r.cuoi)]]);
      if (s?.so) ganLech('[data-ds-lech]', s.ds, [['POS Cake', r => r.pos == null ? 'Không có' : fmt.so(r.pos)], ['CRM', r => fmt.so(r.crm)], ['Chênh', r => dau(r.crm - (r.pos || 0))]]);
    };

    const tai = async () => {
      const l = ++luot, { ky: _k, ...loc } = S, kq = await App.nap(than, () => api.get('/api/pos/kho/xnt', { ...loc, moi_trang: moi }));
      if (l !== luot) return;
      d = kq; bao({ luc: d.luc });
      const co = d.co && !d.loi, oKho = $('[name=kho]', el);
      $('[data-loc-thanh]', el).hidden = !d.co; $('.thanh-ky', el).hidden = !d.co;
      if (!co) {
        ve($('[data-so]', el), ''); ve($('[data-lech]', el), '');
        ve(bang, d.co ? html`<div class="bang">${trong('Chưa lấy được báo cáo từ POS Cake', d.loi, html`<button type="button" class="nut" data-lay-moi>Thử lại</button>`)}</div>` : chuaCo(d, 'xuất nhập tồn'));
      }
      S.kho = d.chon; oKho.hidden = d.kho.length < 2; oKho.classList.toggle('dang-loc', !!S.kho);
      ve(oKho, [['', 'Tất cả kho'], ...d.kho.map(x => [x.id, x.ten])].map(([v, t]) => html`<option value="${v}" ${v === S.kho ? 'selected' : ''}>${t}</option>`));
      if (!co) return;
      S.trang = d.trang;
      const t = d.so, doi_ = COT.filter(([c]) => ['nhap', 'hoan', 'ban'].includes(c) || t[c]), max = Math.max(1, ...doi_.map(([c]) => Math.abs(t[c]))), chenh = t.cuoi - t.dau;
      ve($('[data-so]', el), Tam.luoi([
        Tam.tien({ icon: 'kho', ten: 'Cuối kỳ cả kho', so: fmt.so(t.cuoi), phu: chenh ? `${chenh > 0 ? 'tăng' : 'giảm'} ${fmt.so(Math.abs(chenh))} so với đầu kỳ` : 'bằng đầu kỳ', duoi: [[fmt.so(t.dau), 'đầu kỳ'], [dau(doi_.reduce((a, [c]) => a + Math.max(0, t[c]), 0)), 'vào kho'], [dau(doi_.reduce((a, [c]) => a + Math.min(0, t[c]), 0)), 'ra khỏi kho']] }),
        Tam.the({ icon: 'hai_chieu', ten: 'Hàng vào, hàng ra', phu: 'cả kho đang chọn' }, html`<div class="xnt-vao-ra">${doi_.map(([c, ten, g]) => html`<div class="${t[c] < 0 ? 'ra' : 'vao'}" title="${c === 'ban' ? S.loai === 'ban' ? 'Tính ngay khi có đơn' : 'Tính khi đơn chuyển sang chờ gửi hàng' : g || ''}"><span>${ten}</span><i style="--c:${(Math.abs(t[c]) / max * 50).toFixed(1)}%"></i><b class="so">${dau(t[c])}</b></div>`)}</div>`),
      ]));
      $$('[data-xem]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.xem === S.xem)));
      veLech(); veBang();
    };
    const doi = async (them = {}) => {
      const cu = { ...S }; Object.assign(S, { trang: 1 }, them); if (!('trang' in them)) mo.clear();
      try { await tai(); } catch (e) { Object.assign(S, cu); datKy(el, S.ky, S.tu, S.den); return App.toast(e.message, 'loi'); }
      datKy(el, S.ky, S.tu, S.den);
      const h = '#pos-kho?' + new URLSearchParams(duong({ tab: 'xnt', ...ky.q(S.ky, S.tu, S.den), kho: S.kho, loai: S.loai === 'ban' ? 'ban' : '', xem: S.xem === 'het' ? 'het' : '', q: S.q, trang: S.trang > 1 ? S.trang : '' }));
      if (el.isConnected && location.hash.startsWith('#pos-kho') && h !== location.hash) history.replaceState(null, '', h);
    };
    /* CRM đọc lại tồn ở nền, thường mất vài giây: hỏi tới khi xong rồi mới vẽ lại */
    const layLai = async () => {
      const { moc } = await api.post('/api/pos/kho/xnt/lay_lai');
      for (let i = 0; i < 20; i++) {
        await cho(1500); if (!el.isConnected) return;
        const r = await api.get('/api/pos/kho/xnt/lay_lai', { moc });
        if (r.xong) { if (r.loi) throw new Error(r.loi); await tai(); return App.toast(d.so_sanh?.so ? 'Đã lấy số mới, vẫn còn mẫu lệch' : 'Đã lấy số mới'); }
      }
      throw new Error('POS Cake trả lời chậm. CRM vẫn đang lấy, xem lại sau ít phút');
    };
    ganKy(el, doi);
    on(el, 'input', '[name=q]', tre(i => { if (S.q !== i.value.trim()) doi({ q: i.value.trim() }); }));
    on(el, 'change', '[name=kho]', s => doi({ kho: s.value }));
    on(el, 'change', '[name=loai]', s => doi({ loai: s.value }));
    on(el, 'click', '[data-xem]', b => doi({ xem: b.dataset.xem }));
    on(el, 'click', '[data-lay-moi]', () => doi());
    on(el, 'click', '[data-lay-lai]', b => App.lam(b, layLai));
    on(el, 'click', '[data-bo-loc]', () => { $('[name=q]', el).value = ''; doi({ q: '', kho: '', xem: 'het' }); });
    on(bang, 'click', '.phan-trang [data-trang]', b => doi({ trang: +b.dataset.trang }));
    on(bang, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; doi(); });
    on(bang, 'click', 'tr[data-id]', r => {
      const sp = r.dataset.id; mo.has(sp) ? mo.delete(sp) : mo.add(sp);
      veBang(); $$('tr[data-id]', bang).find(t => t.dataset.id === sp)?.querySelector('[data-mo]').focus({ preventScroll: true });
    });
    await tai();
  }

  /* ---------- Combo, khuyến mại ---------- */
  const han = d => d.tu && d.den ? `${fmt.gio(d.tu)} đến ${fmt.gio(d.den)}` : d.tu ? `Từ ${fmt.gio(d.tu)}` : d.den ? `Đến ${fmt.gio(d.den)}` : 'Không giới hạn ngày';
  const mon = m => (m.sl > 1 ? `${fmt.so(m.sl)} ` : '') + m.ten;
  const ngayGon = s => s.slice(0, 4) === homNay().slice(0, 4) ? fmt.ngayNgan(s) : fmt.ngay(s);
  /* Hạn viết gọn, rê chuột xem đủ giờ. Còn từ 3 ngày trở xuống thì nhắc */
  const hanGon = (d, tt) => {
    const con = d.den ? soNgay(homNay(), d.den.slice(0, 10)) : 99, gap = tt === 'chay' && con <= 3;
    const chu = tt === 'het' ? `Hết hạn ${ngayGon(d.den)}` : tt === 'sap' ? `Chạy từ ${ngayGon(d.tu)}${d.den ? ` đến ${ngayGon(d.den)}` : ''}` : d.den ? `Đến ${ngayGon(d.den)}` : 'Không giới hạn ngày';
    return html`<small class="ud-han ${gap ? 'gap' : ''}" title="${han(d)}">${chu}${gap ? con <= 0 ? ', hết trong hôm nay' : `, còn ${con} ngày` : ''}</small>`;
  };
  /* Ảnh đại diện: mỗi sản phẩm một ảnh kèm số lượng, tối đa 4 ô. Nhiều màu của cùng một sản phẩm gộp làm một */
  const anhGop = (d, coSo) => {
    const nhom = new Map(); for (const m of d.mon) { const k = m.anh || m.ten, c = nhom.get(k); c ? c.sl += m.sl : nhom.set(k, { anh: m.anh, sl: m.sl }); }
    const ds = [...nhom.values()], hien = ds.slice(0, ds.length > 4 ? 3 : 4);
    return html`<div class="ud-anh n${Math.min(ds.length, 4) || 1}" aria-hidden="true">${(hien.length ? hien : [{ sl: 1 }]).map(m => html`<span>${anhSP({ anh: m.anh ? [m.anh] : [] })}${coSo && m.sl > 1 ? html`<b class="so">×${fmt.so(m.sl)}</b>` : ''}</span>`)}${ds.length > 4 ? html`<span class="ud-anh-con so">+${ds.length - 3}</span>` : ''}</div>`;
  };
  const XEP_UD = [['mon', 'Xếp theo sản phẩm'], ['han', 'Sắp hết hạn trước'], ['gia', 'Giá thấp trước'], ['bot', 'Tiết kiệm nhiều trước']];
  const TT_UD = [['chay', 'Đang chạy'], ['sap', 'Sắp chạy'], ['het', 'Đã hết hạn'], ['tat', 'Đang tắt']];
  /* Màn Sản phẩm dùng lại đúng danh sách này */
  App.uuDaiPos = (el, loai) => { ve(el, html`<p class="mo ud-pos-luc" data-luc></p><div data-bao></div><div data-than></div>`); return veUuDai($('[data-than]', el), {}, loai, d => baoTinh(el, d)); };
  async function veUuDai(el, q, loai, bao) {
    const ten = loai === 'combo' ? 'combo' : 'khuyến mại', S = { tt: TT_UD.some(t => t[0] === q.tt) ? q.tt : 'chay', trang: +q.trang || 1, q: '', xep: loai === 'combo' ? 'mon' : 'han' };
    let moi = soDong(), luot = 0;
    ve(el, html`<div class="sp-loc"><input type="search" name="q" placeholder="Tìm tên, mã, sản phẩm" aria-label="Tìm ${ten}" enterkeyhint="search"><div class="tab" role="group" aria-label="Tình trạng" data-tab></div>${loai === 'combo' ? chon('xep', XEP_UD, S.xep, { nhan: 'Cách xếp' }) : ''}</div><div class="sp-ds" data-bang></div>`);
    const bang = $('[data-bang]', el);
    const gom = d => {
      if (!d.mon.length) return '';
      const nhom = new Map(); for (const m of d.mon) { const k = m.muc || ''; nhom.set(k, [...nhom.get(k) || [], m]); }
      const con = d.so_mon - d.mon.length;
      return html`${[...nhom].map(([k, ds]) => html`<div>${k ? html`<b>${k}:</b> ` : ''}${ds.slice(0, 8).map(mon).join(loai === 'combo' ? ' + ' : ', ')}${ds.length > 8 ? html`<details><summary>Xem thêm ${fmt.so(ds.length - 8)} mẫu</summary>${ds.slice(8).map(mon).join(', ')}</details>` : ''}</div>`)}${con > 0 ? html`<p class="mo">Còn ${fmt.so(con)} mẫu nữa, xem ở POS Cake</p>` : ''}`;
    };
    const the = d => {
      const gia = d.gia_ban || d.gia, chinh = gia ? fmt.tien(gia) : d.muc.join('. '), dk = [...d.dk, ...(d.kho.length ? [`Chỉ ở ${d.kho.join(', ')}`] : [])];
      return html`<article class="ud-the ud-pos">${loai === 'combo' || d.mon.length ? anhGop(d, loai === 'combo') : ''}<div class="ud-than"><h3>${d.ten}</h3>${d.ma ? html`<small class="mo">${d.ma_giam ? 'Mã giảm giá ' : 'Mã '}${d.ma}</small>` : ''}
        ${chinh ? html`<div class="ud-gia"><b class="ud-uu so">${chinh}</b>${d.bot_tien ? html`<s class="so" aria-label="Mua lẻ ${fmt.tien(d.le)}">${fmt.tien(d.le)}</s>` : ''}</div>` : d.mon.some(m => m.muc) || d.tang.length || d.ship ? '' : html`<b class="mo">Xem mức giảm ở POS Cake</b>`}
        ${d.bot_tien || d.ship ? html`<div class="ud-nhan">${d.bot_tien ? html`<span class="tt tot so">Tiết kiệm ${fmt.tien(d.bot_tien)}</span>` : ''}${d.ship ? html`<span class="tt">Miễn phí giao</span>` : ''}</div>` : ''}
        <div class="ud-gom">${gom(d)}${d.tang.length ? html`<p><b>Tặng:</b> ${d.tang.map(mon).join(', ')}</p>` : ''}${dk.length ? html`<p>${dk.join('. ')}</p>` : ''}</div>${hanGon(d, S.tt)}</div></article>`;
    };
    const tai = async () => {
      const l = ++luot, d = await App.nap(bang, () => api.get('/api/pos/kho/uu_dai', { loai, ...S, moi_trang: moi }));
      if (l !== luot) return;
      S.trang = d.trang; bao(d);
      $('.sp-loc', el).hidden = !d.co;
      if (!d.co) return ve(bang, chuaCo(d, ten));
      ve($('[data-tab]', el), TT_UD.filter(([k]) => k === 'chay' || k === S.tt || d.dem[k]).map(([k, t]) => html`<button type="button" data-loc="${k}" aria-pressed="${String(S.tt === k)}">${t} ${dem(d.dem[k])}</button>`));
      ve(bang, d.ds.length ? html`${phanTrang({ tong: d.tong, trang: d.trang, moi })}<div class="ud-luoi">${d.ds.map(the)}</div>`
        : html`<div class="bang">${trong(S.q ? `Không có ${ten} nào khớp` : `POS Cake không có ${ten} nào ${{ chay: 'đang chạy', sap: 'sắp chạy', het: 'đã hết hạn', tat: 'đang tắt' }[S.tt]}`, S.q ? '' : `Tạo hoặc bật ${ten} ở POS Cake, CRM tự lấy về sau ít phút.`)}</div>`);
    };
    const doi = them => { Object.assign(S, { trang: 1 }, them); return tai().catch(e => App.toast(e.message, 'loi')); };
    on(el, 'input', '[name=q]', tre(i => { if (S.q !== i.value.trim()) doi({ q: i.value.trim() }); }));
    on(el, 'click', '[data-loc]', b => doi({ tt: b.dataset.loc }));
    on(el, 'change', '[name=xep]', s => doi({ xep: s.value }));
    on(el, 'click', '.phan-trang [data-trang]', b => doi({ trang: +b.dataset.trang }));
    on(el, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; doi(); });
    await tai();
  }
})();
