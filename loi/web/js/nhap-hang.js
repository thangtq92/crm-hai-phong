'use strict';
/* Tab Gợi ý nhập của màn Tồn kho: mã cần đặt, phiếu đặt chờ duyệt, nhà cung cấp. CRM chỉ soạn, người duyệt rồi tự đặt với nhà cung cấp.
   Tiền, nhà cung cấp và phiếu chỉ hiện với người có quyền cd_gia, máy chủ cũng chặn đúng như vậy */
const NhapHang = (() => {
  const G = '/api/nhap_hang';
  const TT = { can: ['Cần đặt', 'xau'], thieu_ncc: ['Thiếu thông tin', 'chu-y'], dang_ve: ['Đang đặt', 'moi'], chua_ro: ['Chưa rõ', ''], it_ngay: ['Chưa rõ', ''], it_don: ['Chưa rõ', ''], an: ['Chưa rõ', ''], du: ['Chưa cần', 'tot'], khong_ban: ['Không bán', ''] };
  const LOC = [['can', 'Cần đặt', 'canh', 'do'], ['thieu_ncc', 'Thiếu thông tin', 'nguoi', 'cam'], ['chua_ro', 'Chưa rõ', 'dong_ho', 'vang'], ['dang_ve', 'Đang đặt', 'xe', 'xanh'], ['', 'Tất cả', 'hop', 'xam']];
  const TT_P = { nhap: ['Chờ duyệt', 'chu-y'], duyet: ['Đã duyệt', 'moi'], ve: ['Hàng đã về', 'tot'], bo: ['Đã bỏ', ''] };
  const le = n => n == null ? '–' : n.toLocaleString('vi-VN', { maximumFractionDigits: 1 });
  const ngay = n => n == null ? '–' : n <= 0 ? 'Đã hết' : n < 1 ? 'dưới 1 ngày' : n > 365 ? 'hơn 1 năm' : `${fmt.so(Math.floor(n))} ngày`;
  const nhan = ([t, l]) => html`<span class="tt ${l}">${t}</span>`;
  const tienChu = (tien, thieu) => html`${tien ? fmt.tien(tien) : thieu ? '' : '0đ'}${thieu ? html`<small class="nh-thieu">${tien ? 'chưa gồm' : 'thiếu giá vốn'} ${fmt.so(thieu)} mã${tien ? ' thiếu giá vốn' : ''}</small>` : ''}`;
  const chuNcc = n => [n.cho_ngay == null ? 'chưa có số ngày chờ hàng' : `chờ hàng ${n.cho_ngay} ngày`, n.toi_thieu == null ? 'chưa có mức tối thiểu' : n.toi_thieu ? `tối thiểu ${fmt.so(n.toi_thieu)} món` : 'không đặt mức tối thiểu'].join(', ');
  const tenBt = b => [b.mau, b.size].filter(Boolean).join(', ') || 'Một loại';
  const di = (q = {}) => App.diToi('pos-kho', Object.fromEntries(Object.entries({ tab: 'nhap', ...q }).filter(([, v]) => v)));

  /* Vì sao ra tình trạng này, một câu ngắn */
  const vi = (b, d) => [b.tt === 'an' && 'POS Cake chưa cho xem đủ số tồn', b.tt === 'it_don' && 'chưa đủ 3 ngày có đơn', b.tt === 'it_ngay' && `hết hàng ${b.bo} trên ${d.so_ngay} ngày, chưa tính được mức bán`,
    b.tt !== 'it_ngay' && b.bo && `đã bỏ ${b.bo} ngày hết hàng`, b.la && `${b.la} ngày chưa rõ còn hay hết`, b.dang_dat && `đang đặt ${fmt.so(b.dang_dat)}`, b.no && `nợ khách ${fmt.so(b.no)}`].filter(Boolean).join(', ');

  async function ve_(el, q, _, bao) {
    const ql = App.co('cd_gia'), xem = ql && ['phieu', 'ncc'].includes(q.xem) ? q.xem : '';
    ve(el, html`${ql ? html`<div class="tab nh-tab" role="group" aria-label="Phần của Gợi ý nhập">${[['', 'Gợi ý'], ['phieu', 'Phiếu đặt'], ['ncc', 'Nhà cung cấp']].map(([k, t]) => html`<button type="button" data-xem="${k}" aria-pressed="${String(k === xem)}">${t}</button>`)}</div>` : ''}<div data-nh></div>`);
    on(el, 'click', '[data-xem]', b => di({ xem: b.dataset.xem }));
    await ({ '': veGoiY, phieu: vePhieu, ncc: veNcc })[xem]($('[data-nh]', el), q, ql, bao);
  }

  /* ---------- Gợi ý ---------- */
  async function veGoiY(el, q, ql, bao) {
    const S = { tt: LOC.some(l => l[0] === q.tt) ? q.tt : 'can', q: q.q || '', trang: +q.trang || 1 }, mo = new Set(), chonMa = new Set();
    let d = null, luot = 0, moi = soDong();
    ve(el, html`<div class="pk-tt" data-o></div><div data-nhac></div><div data-ncc></div><div class="sp-loc" data-thanh><input type="search" name="q" value="${S.q}" placeholder="Tìm mã, tên" aria-label="Tìm sản phẩm" enterkeyhint="search"><span data-gan></span></div><div data-bang></div><div data-do class="nh-do"></div>`);
    const bang = $('[data-bang]', el);
    const chiTiet = m => html`<table class="nh-ct"><thead><tr><th>Màu, size</th><th class="phai-chu">Bán được</th><th class="phai-chu">Bán mỗi ngày</th><th class="phai-chu">Hết sau</th><th class="phai-chu">Nên đặt</th></tr></thead><tbody>
      ${[...m.bt].sort((a, b) => b.sl - a.sl).map(b => { const v = vi(b, d); return html`<tr><td><b>${tenBt(b)}</b> ${b.tt === 'can' ? '' : nhan(TT[b.tt])}${v ? html`<small>${v}</small>` : ''}</td><td class="phai-chu so">${b.tt === 'an' ? '?' : fmt.so(b.ban)}</td><td class="phai-chu so">${le(b.tb)}</td><td class="phai-chu so">${ngay(b.ngay)}</td><td class="phai-chu so">${b.sl ? html`<b>${fmt.so(b.sl)}</b>` : '–'}</td></tr>`; })}</tbody></table>
      ${m.lac ? html`<p class="mo">${fmt.so(m.lac)} món bán ra không khớp màu, size nào nên chưa tính vào mức bán.</p>` : ''}
      ${ql ? html`<p class="nh-chan"><span>${m.ncc ? `${m.ncc.ten}, ${chuNcc(m.ncc)}` : 'Chưa có nhà cung cấp'}</span><button type="button" class="nut" data-dat-ncc="${m.ma}">${m.ncc ? 'Đổi nhà cung cấp' : 'Chọn nhà cung cấp'}</button></p>` : ''}`;
    const dong = m => {
      const dang = mo.has(m.ma), chon1 = ql && S.tt === 'thieu_ncc', thieu = m.thieu.includes('ncc') ? 'Chưa có nhà cung cấp' : m.thieu.length ? 'Chưa có số ngày chờ hoặc mức tối thiểu' : '';
      return html`<tr data-id="${m.ma}" class="${dang ? 'pk-dang' : ''}"><td class="dau-the"><div class="nh-dau">${chon1 ? html`<label class="nh-tick"><input type="checkbox" data-chon="${m.ma}" ${chonMa.has(m.ma) ? 'checked' : ''} aria-label="Chọn ${m.ma}"></label>` : ''}<button type="button" class="pk-ten" data-mo aria-expanded="${String(dang)}">${anhSP(m.ma)}<span><b>${m.ten}</b><small>${[m.ma, ql && m.ncc?.ten].filter(Boolean).join(' · ')}</small></span>${icon('xuong')}</button></div></td>
        <td class="phai-chu so" data-nhan="Bán được">${fmt.so(m.ban)}</td><td class="phai-chu so" data-nhan="Bán mỗi ngày">${le(m.tb)}</td><td class="phai-chu so" data-nhan="Hết sớm nhất">${m.tb == null ? html`<span class="mo" title="Có màu, size còn hàng mà chưa đủ ngày để biết mức bán. Mở mã để xem từng size">Chưa có số</span>` : ngay(m.ngay)}</td>
        <td class="phai-chu so" data-nhan="Nên đặt">${m.sl ? html`<b>${fmt.so(m.sl)}</b>` : '–'}</td>${ql ? html`<td class="phai-chu so" data-nhan="Tiền dự kiến">${m.sl ? m.tien == null ? html`<span class="nh-thieu">Thiếu giá vốn</span>` : fmt.tien(m.tien) : '–'}</td>` : ''}
        <td class="goc-the">${nhan(TT[m.tt])}${thieu && ql ? html`<small>${thieu}</small>` : ''}</td></tr>${dang ? html`<tr class="pk-mo"><td colspan="${ql ? 7 : 6}" class="ca-dong">${chiTiet(m)}</td></tr>` : ''}`;
    };
    const veTrong = () => S.q ? trong('Không có mã nào khớp') : S.tt === 'can' ? trong('Chưa có mã nào cần đặt', d.dem.thieu_ncc ? `${fmt.so(d.dem.thieu_ncc)} mã chưa có nhà cung cấp, số ngày chờ hàng hoặc mức tối thiểu nên CRM chưa khuyên được.` : '', d.dem.thieu_ncc && ql ? html`<button type="button" class="nut" data-loc="thieu_ncc">Xem các mã đó</button>` : '') : trong('Không có mã nào ở mục này');
    const veBang = () => ve(bang, d.ds.length ? html`<div class="bang the nh-bang">${phanTrang({ tong: d.tong, trang: d.trang, moi })}<table><thead><tr><th>Sản phẩm</th><th class="phai-chu">Bán được</th><th class="phai-chu" title="Trung bình 14 ngày qua, gồm cả đơn chờ xác nhận, đã bỏ ngày hết hàng">Bán mỗi ngày</th><th class="phai-chu" title="Màu, size hết sớm nhất">Hết sớm nhất</th><th class="phai-chu">Nên đặt</th>${ql ? html`<th class="phai-chu" title="Số nên đặt nhân giá vốn">Tiền dự kiến</th>` : ''}<th>Tình trạng</th></tr></thead><tbody>${d.ds.map(dong)}</tbody></table></div>` : html`<div class="bang">${veTrong()}</div>`);
    const veGan = () => ve($('[data-gan]', el), ql && S.tt === 'thieu_ncc' && d.ds.length ? html`<button type="button" class="nut" data-gan-loat ${chonMa.size ? '' : 'disabled'}>Chọn nhà cung cấp cho ${fmt.so(chonMa.size)} mã</button>` : '');
    const theNcc = n => {
      const p = d.ds_ncc.find(x => x.id === n.id)?.phieu, con = n.toi_thieu - n.sl;
      return html`<section class="nh-ncc"><div><b>${n.ten}</b><small>${fmt.so(n.so_ma)} mã, ${fmt.so(n.sl)} món${con > 0 ? html`, <span class="nh-thieu">còn thiếu ${fmt.so(con)} món mới đủ mức tối thiểu</span>` : ''}</small></div><div class="so nh-tien">${tienChu(n.tien, n.thieu_von)}</div>${p ? html`<button type="button" class="nut" data-mo-phieu="${p}">Xem phiếu chờ duyệt</button>` : html`<button type="button" class="nut chinh" data-soan="${n.id}">Soạn phiếu</button>`}</section>`;
    };
    const tai = async () => {
      const l = ++luot, kq = await App.nap(bang, () => api.get(G, { ...S, moi_trang: moi }));
      if (l !== luot) return;
      d = kq; S.trang = d.trang; bao(d);
      const co = d.so_ngay != null; $('[data-thanh]', el).hidden = !co;
      if (!co) { for (const k of ['o', 'nhac', 'ncc', 'gan']) ve($(`[data-${k}]`, el), ''); return ve(bang, html`<div class="bang">${trong('Chưa có số tồn để tính', d.chua_nhap ? 'Nhập tồn ở POS Cake thì CRM mới biết mã nào sắp hết.' : 'CRM lấy tồn từ POS Cake 10 phút một lần. Quay lại sau ít phút.')}</div>`); }
      ve($('[data-o]', el), Tam.nhom({ thuoc: 'data-loc', dang: S.tt, nhan: 'Tình trạng nhập hàng', ds: LOC.map(([k, t, i, m]) => ({ khoa: k || 'tat_ca', ten: t, so: d.dem[k || 'tat_ca'], phu: k === 'can' && d.sl ? `${fmt.so(d.sl)} món nên đặt` : '', icon: i, mau: m })) }));
      $$('[data-o] [data-loc]', el).forEach(b => b.setAttribute('aria-pressed', String((b.dataset.loc === 'tat_ca' ? '' : b.dataset.loc) === S.tt)));
      ve($('[data-nhac]', el), html`${d.biet < d.so_ngay ? html`<p class="nhac vang pk-nhac">${icon('canh')}<span>CRM mới biết đủ còn hay hết hàng của ${d.biet} trên ${d.so_ngay} ngày. Những ngày chưa rõ vẫn tính vào mức bán nên mức bán có thể thấp hơn thật: mã ghi Cần đặt là chắc, mã ghi Chưa rõ thì tự xem thêm.</span></p>` : ''}
        <p class="nh-luat mo">Cần đặt khi hàng còn bán được không quá số ngày chờ hàng cộng ${d.luat.du_phong} ngày dự phòng. Mức bán gồm cả đơn chờ xác nhận. Số nên đặt đủ bán thêm ${d.luat.ban_them} ngày.${ql ? html` <button type="button" class="nut-chu" data-luat>Sửa mức</button>` : ''}</p>`);
      ve($('[data-ncc]', el), ql && d.ncc?.length && S.tt === 'can' ? html`<div class="nh-ds">${d.ncc.map(theNcc)}</div>` : '');
      veGan(); veBang();
    };
    const doi = async them => {
      Object.assign(S, { trang: 1 }, them); mo.clear(); chonMa.clear();
      try { await tai(); } catch (e) { return App.toast(e.message, 'loi'); }
      const h = '#pos-kho?' + new URLSearchParams(Object.entries({ tab: 'nhap', tt: S.tt, q: S.q, trang: S.trang > 1 ? S.trang : '' }).filter(([k, v]) => v || k === 'tt'));
      if (el.isConnected && location.hash.startsWith('#pos-kho') && h !== location.hash) history.replaceState(null, '', h);
    };
    on(el, 'input', '[name=q]', tre(i => { if (S.q !== i.value.trim()) doi({ q: i.value.trim() }); }));
    on(el, 'click', '[data-loc]', b => doi({ tt: b.dataset.loc === 'tat_ca' ? '' : b.dataset.loc }));
    on(el, 'click', '.phan-trang [data-trang]', b => doi({ trang: +b.dataset.trang }));
    on(el, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; doi(); });
    on(bang, 'click', '[data-mo]', b => { const ma = b.closest('tr').dataset.id; mo.has(ma) ? mo.delete(ma) : mo.add(ma); veBang(); $$('tr[data-id]', bang).find(t => t.dataset.id === ma)?.querySelector('[data-mo]').focus({ preventScroll: true }); });
    on(bang, 'change', '[data-chon]', i => { i.checked ? chonMa.add(i.dataset.chon) : chonMa.delete(i.dataset.chon); veGan(); });
    on(el, 'click', '[data-dat-ncc]', b => chonNcc(d.ds_ncc, [b.dataset.datNcc], d.ds.find(m => m.ma === b.dataset.datNcc)?.ncc?.id));
    on(el, 'click', '[data-gan-loat]', () => chonNcc(d.ds_ncc, [...chonMa]));
    on(el, 'click', '[data-mo-phieu]', b => moPhieu(+b.dataset.moPhieu));
    on(el, 'click', '[data-soan]', b => App.lam(b, async () => { const { id } = await api.post(G + '/phieu/soan', { ncc: +b.dataset.soan }); await App.lamMoi(); await moPhieu(id); }));
    on(el, 'click', '[data-luat]', () => App.modal({ tieuDe: 'Mức nhập hàng', rong: 'nho', than: html`<div class="luoi mot">${o('Số ngày dự phòng', html`<input name="du_phong" inputmode="numeric" value="${d.luat.du_phong}">`, { goi: 'Cộng thêm vào số ngày chờ hàng, phòng khi hàng về trễ' })}${o('Đặt đủ bán thêm mấy ngày', html`<input name="ban_them" inputmode="numeric" value="${d.luat.ban_them}">`, { goi: 'Tính từ sau khi hàng về' })}</div>`, luu: async f => { await api.post(G + '/luat', f); App.toast('Đã lưu'); App.lamMoi(); } }));
    await tai();
    if (d.so_ngay != null) veDo($('[data-do]', el), await api.get(G + '/do'));
  }

  function veDo(el, d) {
    if (!d.co) return;
    const h = d.het_hang, n = d.nam_lau;
    const biet = h.ds.filter(r => r.biet);
    ve(el, Tam.luoi([
      Tam.the({ icon: 'canh', ten: 'Mã bán chạy hết hàng mấy ngày', phu: `${h.ngay} ngày qua` }, !h.ds.length ? html`<p class="mo">Chưa có mã nào bán được.</p>` : !biet.length ? html`<p class="mo">Chưa đủ lịch sử tồn để biết. CRM bắt đầu ghi còn hay hết hàng mỗi ngày từ bản này.</p>`
        : html`<table class="nh-ct"><thead><tr><th>Mã</th><th class="phai-chu">Đã bán</th><th class="phai-chu" title="Không còn màu, size nào">Hết sạch</th><th class="phai-chu" title="Thiếu ít nhất một màu, size đang bán">Thiếu màu, size</th></tr></thead><tbody>${h.ds.map(r => html`<tr><td><b>${r.ma}</b>${r.biet < h.ngay ? html`<small>biết ${r.biet} trên ${h.ngay} ngày</small>` : ''}</td><td class="phai-chu so">${fmt.so(r.so)}</td><td class="phai-chu so">${r.biet ? `${r.het} ngày` : '–'}</td><td class="phai-chu so">${r.biet ? `${r.thieu} ngày` : '–'}</td></tr>`)}</tbody></table>`),
      Tam.the({ icon: 'kho', ten: `Hàng quá ${n.ngay} ngày chưa bán`, phu: n.du ? `${fmt.so(n.so)} món, tính theo từng màu, size` : '' }, !n.du ? html`<p class="mo">CRM mới có đơn từ ngày ${fmt.ngay(n.tu_ngay)}, chưa đủ ${n.ngay} ngày để biết.</p>` : html`${n.tien != null ? html`<p class="nh-lon so"><b>${n.tien || !n.thieu_von ? fmt.tien(n.tien) : 'Chưa tính được'}</b><small>${n.thieu_von ? `tiền vốn, chưa gồm ${fmt.so(n.thieu_von)} mã thiếu giá vốn` : 'tiền vốn đang nằm trong kho'}</small></p>` : ''}
        ${n.ds.length ? html`<table class="nh-ct"><thead><tr><th>Mã</th><th class="phai-chu">Còn trong kho</th>${n.tien != null ? html`<th class="phai-chu">Tiền vốn</th>` : ''}</tr></thead><tbody>${n.ds.map(r => html`<tr><td><b>${r.ma}</b></td><td class="phai-chu so">${fmt.so(r.so)}</td>${n.tien != null ? html`<td class="phai-chu so">${r.tien == null ? 'Thiếu giá vốn' : fmt.tien(r.tien)}</td>` : ''}</tr>`)}</tbody></table>` : html`<p class="mo">Không có mã nào.</p>`}${n.chua_ro ? html`<p class="mo">${fmt.so(n.chua_ro)} mã khác chưa tính vì có thể là hàng mới về.</p>` : ''}`),
    ]));
  }

  /* ---------- Phiếu đặt ---------- */
  async function vePhieu(el, q) {
    let d, tt = q.tt in TT_P ? q.tt : '', trang = +q.trang || 1, moi = soDong();
    ve(el, html`<div class="tab nh-loc" role="group" aria-label="Tình trạng phiếu" data-o></div><div data-bang></div>`);
    const tai = async () => {
      d = await App.nap(el, () => api.get(G + '/phieu', { tt, trang, moi_trang: moi })); trang = d.trang;
      const tong = Object.values(d.dem).reduce((a, b) => a + b, 0);
      ve($('[data-o]', el), [['', 'Tất cả', tong], ...Object.entries(TT_P).map(([k, [t]]) => [k, t, d.dem[k]])].map(([k, t, n]) => html`<button type="button" data-loc="${k}" aria-pressed="${String(k === tt)}">${t} <small class="so">${fmt.so(n)}</small></button>`));
      ve($('[data-bang]', el), d.ds.length ? html`<div class="bang the">${phanTrang({ tong: d.tong, trang, moi })}<table><thead><tr><th>Phiếu</th><th class="phai-chu">Số mã</th><th class="phai-chu">Số món</th><th class="phai-chu">Tiền dự kiến</th><th>Người duyệt</th><th>Tình trạng</th></tr></thead><tbody>${d.ds.map(p => html`<tr><td class="dau-the"><button type="button" class="pk-ten" data-mo-phieu="${p.id}"><span><b>${p.ten}</b><small>Phiếu ${p.id}, soạn ${fmt.ngay(p.tao_luc)}</small></span></button></td><td class="phai-chu so" data-nhan="Số mã">${fmt.so(p.so_ma)}</td><td class="phai-chu so" data-nhan="Số món">${fmt.so(p.sl)}</td><td class="phai-chu so" data-nhan="Tiền dự kiến">${tienChu(p.tien, p.thieu_von)}</td><td data-nhan="Người duyệt">${p.nguoi_chot ? html`${p.nguoi_chot}<small>${fmt.gio(p.chot_luc)}</small>` : '–'}</td><td class="goc-the">${nhan(TT_P[p.tt])}</td></tr>`)}</tbody></table></div>`
        : html`<div class="bang">${trong('Chưa có phiếu nào', 'Mở phần Gợi ý, bấm Soạn phiếu ở nhà cung cấp cần đặt.')}</div>`);
    };
    const doi = () => tai().catch(e => App.toast(e.message, 'loi'));
    on(el, 'click', '[data-loc]', b => { tt = b.dataset.loc; trang = 1; doi(); });
    on(el, 'click', '.phan-trang [data-trang]', b => { trang = +b.dataset.trang; doi(); });
    on(el, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; trang = 1; doi(); });
    on(el, 'click', '[data-mo-phieu]', b => moPhieu(+b.dataset.moPhieu));
    await tai();
  }

  async function moPhieu(id) {
    const p = await api.get(G + '/phieu/mot', { id }), nhap = p.tt === 'nhap';
    let ban = p.ban;
    const doc = dlg => $$('[data-sl]', dlg).map(i => ({ id: +i.dataset.sl, sl: i.value.trim() }));
    const luuSo = async dlg => { ban = (await api.post(G + '/phieu/sua', { id, ban, dong: doc(dlg), ghi_chu: $('[name=ghi_chu]', dlg).value })).ban; };
    const cong = dlg => {
      const sl = r => nhap ? Math.max(0, +$(`[data-sl="${r.id}"]`, dlg).value || 0) : r.sl, co = p.dong.filter(r => sl(r)), mon = co.reduce((t, r) => t + sl(r), 0), con = p.toi_thieu - mon;
      ve($('[data-cong]', dlg), html`<b class="so">${fmt.so(mon)} món</b><span class="so">${tienChu(co.reduce((t, r) => t + sl(r) * (r.gia_von || 0), 0), new Set(co.filter(r => !r.gia_von).map(r => r.ma)).size)}</span>${con > 0 ? html`<small class="nh-thieu">Còn thiếu ${fmt.so(con)} món mới đủ mức tối thiểu ${fmt.so(p.toi_thieu)}</small>` : ''}`);
    };
    App.modal({
      tieuDe: `Phiếu ${p.id}: ${p.ten}`, keo: true, nut: 'Duyệt phiếu', huy: 'Đóng',
      than: html`<p class="nh-chan"><span>${nhan(TT_P[p.tt])} <span class="mo">Soạn ${fmt.gio(p.tao_luc)}${p.nguoi_chot ? `, ${p.nguoi_chot} duyệt ${fmt.gio(p.chot_luc)}` : ''}</span></span></p><div class="nh-cong" data-cong></div>
        <table class="nh-ct"><thead><tr><th>Mã, màu, size</th><th class="phai-chu">Hết sau</th><th class="phai-chu">Số đặt</th><th class="phai-chu">Giá vốn</th></tr></thead><tbody>${p.dong.map(r => html`<tr><td><b>${r.ma}</b> ${tenBt(r)}<small>lúc soạn còn ${fmt.so(r.ton)}, bán ${le(r.tb)} mỗi ngày</small></td><td class="phai-chu so">${ngay(r.ngay_het)}</td><td class="phai-chu so">${nhap ? html`<input class="nh-sl" name="sl_${r.id}" data-sl="${r.id}" inputmode="numeric" value="${r.sl}" aria-label="Số đặt ${r.ma} ${tenBt(r)}">` : fmt.so(r.sl)}${r.sl !== r.goi_y || nhap ? html`<small>gợi ý ${fmt.so(r.goi_y)}</small>` : ''}</td><td class="phai-chu so">${r.gia_von ? fmt.tien(r.gia_von) : html`<span class="nh-thieu">Thiếu</span>`}</td></tr>`)}</tbody></table>
        ${nhap ? o('Ghi chú', html`<textarea name="ghi_chu" rows="2" maxlength="500">${p.ghi_chu}</textarea>`) : p.ghi_chu ? html`<p>${p.ghi_chu}</p>` : ''}
        ${nhap || p.tt === 'duyet' ? html`<p class="mo">CRM không gửi phiếu cho nhà cung cấp và không ghi sang POS Cake. Duyệt xong bạn tự đặt hàng.</p>` : ''}
        ${nhap ? html`<p class="nhac vang" data-vi-sao ${p.duyet_chan ? '' : 'hidden'}>${icon('khoa')}<span>${p.duyet_chan}</span></p>` : ''}
        <p class="nh-chan">${nhap ? html`<button type="button" class="nut" data-luu-so>Lưu, chưa duyệt</button>` : ''}${p.tt === 'duyet' ? html`<button type="button" class="nut chinh" data-ve>Hàng đã về</button>` : ''}${nhap || p.tt === 'duyet' ? html`<button type="button" class="nut" data-bo>Bỏ phiếu</button>` : ''}</p>`,
      luu: nhap ? async (_, dlg) => { await luuSo(dlg); await api.post(G + '/phieu/duyet', { id, ban }); App.toast('Đã duyệt. Bạn tự đặt hàng với nhà cung cấp'); App.lamMoi(); } : undefined,
      mo: dlg => {
        /* Người soạn, người đổi số lượng không tự duyệt khi còn người khác duyệt được */
        const xetDuyet = () => {
          const doi = p.dong.some(r => $(`[data-sl="${r.id}"]`, dlg).value.trim() !== String(r.sl)), chan = doi ? p.sua_chan : p.duyet_chan, h = $('[data-vi-sao]', dlg);
          h.hidden = !chan; $('span', h).textContent = chan; $('footer .chinh', dlg).disabled = !!chan;
        };
        cong(dlg); if (nhap) xetDuyet();
        on(dlg, 'input', '[data-sl]', () => { cong(dlg); xetDuyet(); });
        const xong = async (nut, viec, chu) => { if (await App.lam(nut, viec) === false) return; App.toast(chu); dlg.dong(); App.lamMoi(); };
        on(dlg, 'click', '[data-luu-so]', b => xong(b, () => luuSo(dlg), 'Đã lưu phiếu'));
        on(dlg, 'click', '[data-ve]', b => xong(b, () => api.post(G + '/phieu/ve', { id }), 'Đã ghi hàng về'));
        on(dlg, 'click', '[data-bo]', async b => { if (await App.hoi('Bỏ phiếu này?', { nut: 'Bỏ phiếu', nguy: true, giaiThich: 'Phiếu vẫn còn trong danh sách Đã bỏ.' })) xong(b, () => api.post(G + '/phieu/bo', { id, ban }), 'Đã bỏ phiếu'); });
      },
    });
  }

  /* ---------- Nhà cung cấp ---------- */
  const suaNcc = n => App.modal({
    tieuDe: n ? 'Sửa nhà cung cấp' : 'Thêm nhà cung cấp', rong: 'nho',
    than: html`<div class="luoi mot">${o('Tên', html`<input name="ten" maxlength="100" value="${n?.ten || ''}">`, { bat: true })}${o('Số ngày chờ hàng về', html`<input name="cho_ngay" inputmode="numeric" value="${n?.cho_ngay ?? ''}">`, { goi: 'Từ lúc đặt tới lúc hàng vào kho. Chưa biết thì để trống' })}${o('Nhập tối thiểu mỗi lần (món)', html`<input name="toi_thieu" inputmode="numeric" value="${n?.toi_thieu ?? ''}">`, { goi: 'Không yêu cầu thì ghi 0. Chưa biết thì để trống' })}${o('Ghi chú', html`<textarea name="ghi_chu" rows="2" maxlength="500">${n?.ghi_chu || ''}</textarea>`)}</div>`,
    luu: async f => { await api.post(G + '/ncc/luu', { ...f, id: n?.id }); App.toast('Đã lưu nhà cung cấp'); App.lamMoi(); },
  });
  const chonNcc = (ds, ma, dang) => !ds.length ? App.toast('Thêm nhà cung cấp trước, ở phần Nhà cung cấp', 'loi') : App.modal({
    tieuDe: ma.length > 1 ? `Nhà cung cấp của ${fmt.so(ma.length)} mã` : `Nhà cung cấp của ${ma[0]}`, rong: 'nho', than: html`<div class="luoi mot">${o('Nhà cung cấp', chon('ncc', ds.map(n => [n.id, n.ten]), dang || '', { rong: 'Chưa có' }))}</div>`,
    luu: async f => { await api.post(G + '/ncc/gan', { ncc: f.ncc, ma }); App.toast('Đã lưu'); App.lamMoi(); },
  });
  async function veNcc(el, q) {
    let d, trang = 1, moi = soDong();
    const so = (v, chu) => v == null ? html`<span class="nh-thieu">Chưa có</span>` : `${fmt.so(v)} ${chu}`;
    const tai = async () => {
      d = await api.get(G + '/ncc', { trang, moi_trang: moi }); trang = d.trang;
      ve(el, html`<div class="sp-loc"><button type="button" class="nut chinh" data-them>Thêm nhà cung cấp</button></div>${d.ds.length ? html`<div class="bang the">${phanTrang({ tong: d.tong, trang, moi })}<table><thead><tr><th>Nhà cung cấp</th><th class="phai-chu">Chờ hàng về</th><th class="phai-chu">Nhập tối thiểu</th><th class="phai-chu">Số mã</th></tr></thead><tbody>${d.ds.map(n => html`<tr><td class="dau-the"><button type="button" class="pk-ten" data-sua="${n.id}"><span><b>${n.ten}</b>${n.ghi_chu ? html`<small>${n.ghi_chu}</small>` : ''}</span></button></td><td class="phai-chu so" data-nhan="Chờ hàng về">${so(n.cho_ngay, 'ngày')}</td><td class="phai-chu so" data-nhan="Nhập tối thiểu">${so(n.toi_thieu, 'món')}</td><td class="phai-chu so" data-nhan="Số mã">${fmt.so(n.so_ma)}</td></tr>`)}</tbody></table></div>`
        : html`<div class="bang">${trong('Chưa có nhà cung cấp nào', 'Thêm tên, số ngày chờ hàng và mức nhập tối thiểu thì CRM mới khuyên được mã nào cần đặt.')}</div>`}`);
    };
    const doi = () => tai().catch(e => App.toast(e.message, 'loi'));
    on(el, 'click', '[data-them]', () => suaNcc());
    on(el, 'click', '[data-sua]', b => suaNcc(d.ds.find(n => n.id === +b.dataset.sua)));
    on(el, 'click', '.phan-trang [data-trang]', b => { trang = +b.dataset.trang; doi(); });
    on(el, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; trang = 1; doi(); });
    await tai();
  }
  return { ve: ve_ };
})();
