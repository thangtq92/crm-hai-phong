'use strict';
/* Sản phẩm: danh mục, ảnh, duyệt giá, thuộc tính; combo và khuyến mại. Sửa cần cd_gia, người có quyền don chỉ xem */
(() => {
  const oTien = (name, v) => html`<span class="sp-tien"><input class="o-tien" name="${name}" inputmode="numeric" autocomplete="off" value="${v === '' || v == null ? '' : fmt.so(v)}"><i>đ</i></span>`;

  App.page('san-pham', {
    ten: 'Sản phẩm', icon: 'hop', quyen: ['cd_gia', 'don'],
    async render(el, q) {
      const TAB = [['', 'Sản phẩm'], ['combo', 'Combo'], ['km', 'Khuyến mại']], tab = TAB.some(t => t[0] === q.tab) ? q.tab : '';
      ve(el, html`<div class="dau"><h1>Sản phẩm</h1><div class="nhom-nut" data-nut></div></div>
        <div class="tab gach" role="group" aria-label="Phần">${TAB.map(([k, t]) => html`<button type="button" data-phan="${k}" aria-pressed="${String(k === tab)}">${t}</button>`)}</div><div data-than></div>`);
      on(el, 'click', '[data-phan]', b => App.diToi('san-pham', b.dataset.phan ? { tab: b.dataset.phan } : {}));
      const noi = $('[data-than]', el), nut = $('[data-nut]', el);
      /* Đơn lên ở POS Cake thì combo, khuyến mại cũng do POS Cake tính: hiện đúng danh sách bên đó */
      if (!tab && q.loc) Object.assign(locSP, { q: '', loc: q.loc, nhom: '', trang: 1 });
      await (!tab ? veSanPham(noi, nut) : App.meta.don_ngoai && App.uuDaiPos ? App.uuDaiPos(noi, tab) : veUuDai(noi, tab, nut));
    },
  });

  /* ---------- Danh mục sản phẩm ---------- */
  const ANH_TOI_DA = 8, laAnh = f => /^image\/(?!svg)/.test(f.type);
  const oTep = html`<input type="file" accept="image/jpeg,image/png,image/webp" multiple hidden data-tep>`;
  /* Mã đã duyệt mà đổi giá: vẫn bán giá cũ (gia), giá mới chờ ở gia_cho. Người đặt giá không tự duyệt khi còn người khác duyệt được */
  let nguoiDuyet = [];
  const giaMoi = s => s.gia_cho ?? s.gia, choDuyet = s => s.gia_cho != null || !s.gia_duyet, tenDuyet = () => nguoiDuyet.slice(0, 3).join(', ') + (nguoiDuyet.length > 3 ? ` và ${nguoiDuyet.length - 3} người khác` : '');
  const cuaToi = s => choDuyet(s) && !!s.gia_toi && nguoiDuyet.length > 0, viSaoChua = () => `Bạn là người đặt giá này nên người khác phải duyệt. Người duyệt được: ${tenDuyet()}`;
  const ttSP = s => !s.dang_ban ? html`<span class="tt">Ngừng bán</span>` : !s.gia_duyet ? html`<span class="tt chu-y">Chưa duyệt giá</span>` : s.gia_cho != null ? html`<span class="tt chu-y">Giá mới ${fmt.tien(s.gia_cho)} chờ duyệt</span>` : html`<span class="tt tot">Đang bán</span>`;
  let chuaNhapTon = false; /* cửa hàng không quản kho ở POS Cake thì số 0 không có nghĩa là hết hàng */
  const tonChu = t => t.tt === 'ngung' ? html`<span class="mo">Ngừng bán ở POS Cake</span>` : t.tt === 'an' ? html`<span class="mo">${chuaNhapTon ? 'POS Cake chưa nhập tồn' : 'Chưa rõ số tồn'}</span>`
    : t.ban > 0 ? html`<span class="${t.tt === 'sap' ? 'sp-ton-sap' : 'sp-ton-con'}">Còn <b class="so">${fmt.so(t.ban)}</b>${t.tt === 'sap' ? ', sắp hết' : t.tt === 'thieu' ? ', thiếu màu, size' : ''}</span>`
    : html`<span class="qua-han">Hết hàng${t.no ? `, nợ khách ${fmt.so(t.no)}` : ''}</span>`;
  const giaChu = s => s.gia ? fmt.tien(s.gia) : html`<span class="qua-han">Chưa có giá</span>`;
  const duyetDuoc = s => s.dang_ban && choDuyet(s) && giaMoi(s) > 0 && !cuaToi(s);
  /* Bản nhỏ 400 điểm: đủ nét cho thẻ sản phẩm */
  const guiAnhSP = tep => App.taiAnh(tep, { nho: 400 });
  /* Chạy hết danh sách, mỗi lúc tối đa n việc */
  const chayNhieu = async (ds, n, fn) => { let i = 0; await Promise.all(Array.from({ length: Math.min(n, ds.length) }, async () => { while (i < ds.length) await fn(ds[i++]); })); };
  const thanhGui = (xong, tong) => html`<div class="sp-tien-do" role="status"><span>Đang gửi ảnh <b class="so">${xong}/${tong}</b></span><progress max="${tong}" value="${xong}"></progress></div>`;
  /* Kéo thả tệp vào hộp, hoặc dán ảnh khi hộp đang ở trên cùng */
  const nhanTep = (d, nhan) => {
    const coTep = e => [...e.dataTransfer?.types || []].includes('Files');
    d.addEventListener('dragover', e => { if (coTep(e)) { e.preventDefault(); d.classList.add('dang-keo'); } });
    d.addEventListener('dragleave', e => { if (!d.contains(e.relatedTarget)) d.classList.remove('dang-keo'); });
    d.addEventListener('drop', e => { if (!coTep(e)) return; e.preventDefault(); d.classList.remove('dang-keo'); nhan([...e.dataTransfer.files]); });
    const dan = e => {
      const ds = [...e.clipboardData?.files || []].filter(laAnh);
      if (!ds.length || $$('dialog[open]').pop() !== d || (e.target.matches?.('input, textarea') && e.clipboardData.types.includes('text/plain'))) return;
      e.preventDefault(); nhan(ds);
    };
    document.addEventListener('paste', dan); d.addEventListener('close', () => document.removeEventListener('paste', dan));
    on(d, 'click', '[data-chon-tep]', () => $('[data-tep]', d).click());
    on(d, 'change', '[data-tep]', i => { const ds = [...i.files]; i.value = ''; if (ds.length) nhan(ds); });
  };
  /* Hỏi lại khi đóng hộp mà còn thay đổi ngoài các ô nhập (ảnh, nút gợi ý) */
  const giuHop = (d, doi, cau, giaiThich) => {
    let hoi = false; const goc = d.thuDong, ban = d.dangBan;
    d.dangBan = () => ban() || doi();
    d.thuDong = async () => {
      if (ban() || !doi()) return goc();
      if (hoi) return;
      hoi = true; const bo = await App.hoi(cau, { nut: 'Bỏ, không lưu', huy: 'Nhập tiếp', nguy: true, giaiThich }); hoi = false;
      if (bo) d.dong();
    };
  };

  const GAP = App.gapHinh('sp-hinh'), LOAI_TT = { '': ['hop', 'xanh', 'trong danh mục'], ban: ['don', 'ngoc', 'sale thấy khi lên đơn'], con: ['xong', 'la', 'còn bán được'], het: ['canh', 'do', 'theo POS Cake'], ngoai_pos: ['khoa', 'cam', 'chưa khớp mã'], chua_duyet: ['tien', 'vang', 'giá mới hoặc mã mới'], thieu_anh: ['tai', 'tim', 'nên thêm ảnh'], ngung: ['dong', 'xam', 'đã cất đi'] };
  const locSP = { q: '', loc: '', nhom: '', trang: 1 }; /* giữ bộ lọc sau khi lưu */
  async function veSanPham(el, nut) {
    const BT = App.meta.du_an.bien_the, sua = App.co('cd_gia'), dt = dienThoai(), chon1 = new Map(); /* mã đang chọn để duyệt: mã -> giá đang thấy */
    let d = null, luot = 0, moi = soDong();
    ve(nut, !sua ? '' : html`<button type="button" class="nut" data-loat aria-label="Tải ảnh hàng loạt" title="Tải ảnh hàng loạt">${icon('len')}<span class="sp-may">Tải ảnh hàng loạt</span></button><button type="button" class="nut chinh" data-them>${icon('them')}<span>Thêm<span class="sp-may"> sản phẩm</span></span></button>`);
    ve(el, html`${dt ? '' : html`<div data-tt></div>`}<div data-hinh-sp></div><div class="loc sp-tim"><input type="search" name="q" value="${locSP.q}" placeholder="Tìm mã, tên" aria-label="Tìm sản phẩm" enterkeyhint="search">${dt ? html`<select name="tt" aria-label="Tình trạng" data-tt hidden></select>` : ''}<select name="nhom" aria-label="Nhóm hàng" hidden></select><span data-cho-gap></span></div>
      <div class="sp-duyet" data-duyet-thanh hidden></div><div class="sp-ds" data-bang></div>`);
    const bang = $('[data-bang]', el);
    const veDuyet = () => {
      const co = sua ? d.ds.filter(duyetDuoc) : [], t = $('[data-duyet-thanh]', el), toi = sua && !co.length && locSP.loc === 'chua_duyet' ? d.ds.filter(s => s.dang_ban && cuaToi(s)) : [];
      if (toi.length) { t.hidden = false; return ve(t, html`<span><b>${fmt.so(toi.length)} mã do bạn đặt giá, chờ người khác duyệt</b></span><small>Người duyệt được: ${tenDuyet()}</small>`); }
      t.hidden = !co.length || (dt && !chon1.size && locSP.loc !== 'chua_duyet'); /* điện thoại: đánh dấu một mã, hoặc lọc Chưa duyệt giá thì thanh này mới hiện */
      if (co.length) ve(t, html`<label class="kiem"><input type="checkbox" data-ca-trang ${co.every(s => chon1.has(s.ma)) ? 'checked' : ''}><span>${chon1.size ? `Đã chọn ${fmt.so(chon1.size)} trong ${fmt.so(co.length)} mã` : html`<b>${fmt.so(co.length)} mã chờ bạn duyệt giá</b><span class="sp-may">, mã mới thì sale chưa lên đơn được</span>`}</span></label>${chon1.size ? html`<button type="button" class="nut chinh" data-duyet>Duyệt giá</button>` : html`<small>Chọn để duyệt</small>`}`);
    };
    const the = s => { const bt = [...BT].sort((a, b) => (b === 'size') - (a === 'size')).map(k => s[k].join(', ')).filter(Boolean).join(' · '); return html`<article class="sp-the ${s.dang_ban ? '' : 'ngung'}" data-ma="${s.ma}">
      <div class="sp-the-anh"><button type="button" data-xem aria-label="Xem ${s.ten}">${s.anh.length ? html`<img class="anh-sp lon" src="${anhUrl(s.anh[0])}" alt="" loading="lazy" decoding="async">` : html`<span class="anh-sp lon trong-anh">${icon('hop')}<small>Chưa có ảnh</small></span>`}</button>
        ${sua && duyetDuoc(s) ? html`<label class="sp-the-chon"><input type="checkbox" data-chon aria-label="Chọn ${s.ten} để duyệt giá"></label>` : ''}${s.anh.length > 1 ? html`<span class="sp-the-so so">${s.anh.length} ảnh</span>` : ''}</div>
      <div class="sp-the-chu"><h3>${s.ten}</h3>${s.ma !== s.ten ? html`<small class="mo">${s.ma}</small>` : ''}<div class="sp-the-gia"><b class="so">${giaChu(s)}</b>${s.ton ? html`<small class="sp-ton">${tonChu(s.ton)}</small>` : ''}</div>
        ${bt ? html`<small class="cat" title="${bt}">${bt}</small>` : ''}${s.thuoc_tinh.slice(0, 2).map(([a, b]) => html`<small class="cat sp-may" title="${a}: ${b}">${a}: ${b}</small>`)}${ttSP(s)}</div>
      ${sua ? html`<button type="button" class="nut-icon" data-viec aria-label="Thao tác với ${s.ten}">${icon('ba_cham')}</button>` : ''}</article>`; };
    const tai = async () => {
      const l = ++luot, kq = await App.nap(bang, () => api.get('/api/san_pham', { q: locSP.q, loc: locSP.loc, nhom: locSP.nhom, trang: locSP.trang, moi_trang: moi, ...(GAP.mo() ? { hinh: 1 } : {}) }));
      if (l !== luot) return;
      d = kq; nguoiDuyet = kq.nguoi_duyet || []; chuaNhapTon = !!kq.ton?.chua_nhap; locSP.trang = d.trang; chon1.clear();
      const oTT = $('[data-tt]', el), tt = [['', 'Tất cả', 'tat_ca'], ['ban', 'Đang bán', 'ban'], ['con', 'Còn hàng', 'con'], ['het', 'Hết hàng', 'het'], ['ngoai_pos', 'Không có ở POS Cake', 'ngoai_pos'], ['chua_duyet', 'Chưa duyệt giá', 'chua_duyet'], ['thieu_anh', 'Chưa có ảnh', 'thieu_anh'], ['ngung', 'Ngừng bán', 'ngung']].filter(([k, , n]) => d.dem[n] != null && (sua || ['', 'con', 'het'].includes(k)) && (!k || d.dem[n] || locSP.loc === k));
      /* Mọi mã đều đang bán thì ô Đang bán chỉ lặp lại ô Tất cả */
      ve(oTT, dt ? tt.map(([k, t, n]) => html`<option value="${k}" ${locSP.loc === k ? 'selected' : ''}>${t} (${fmt.so(d.dem[n])})</option>`)
        : !d.dem.tat_ca && !locSP.loc ? '' : Tam.nhom({ thuoc: 'data-loc', dang: locSP.loc, nhan: 'Tình trạng', ds: tt.filter(([k]) => k !== 'ban' || locSP.loc === k || d.dem.ban !== d.dem.tat_ca).map(([k, t, n]) => ({ khoa: k, ten: t, so: d.dem[n], icon: LOAI_TT[k][0], mau: LOAI_TT[k][1], phu: LOAI_TT[k][2] })) }));
      const h = d.hinh, minh = !App.co('xem_het');
      ve($('[data-cho-gap]', el), GAP.nut());
      ve($('[data-hinh-sp]', el), !GAP.mo() || !h?.top.length ? '' : Tam.luoi([
        Tam.tien({ icon: 'don', ten: minh ? 'Khách của bạn đã mua' : 'Đã bán', so: fmt.so(h.tong), phu: `món trong 14 ngày, ${fmt.so(h.so_ma)} mã`, cot: h.ngay.map(x => ({ nhan: fmt.ngayNgan(x.ngay), so: x.so, chu: `${fmt.so(x.so)} món` })) }),
        Tam.hang({ icon: 'bieudo', ten: minh ? 'Khách của bạn mua nhiều' : 'Bán chạy', phu: '14 ngày qua', thuoc: 'data-xem-ma', dang: null, ds: h.top.map(r => ({ khoa: r.ma, ten: r.ten, hinh: anhSP(r.ma), giai: `${r.ten}, bán ${fmt.so(r.so)}. Bấm để xem`, phu: html`${fmt.so(r.so)} món${r.ton && !['an', 'ngung'].includes(r.ton.tt) ? r.ton.ban > 0 ? html`, <span class="${r.ton.tt === 'sap' ? 'sp-ton-sap' : ''}">còn ${fmt.so(r.ton.ban)}</span>` : html`, <span class="qua-han">hết hàng</span>` : ''}` })) }),
      ]));
      oTT.hidden = !sua && d.dem.con == null; oTT.classList.toggle('dang-loc', dt && !!locSP.loc);
      const oNhom = $('[name=nhom]', el); oNhom.hidden = !d.nhom.length && !locSP.nhom;
      ve(oNhom, [['', 'Tất cả nhóm hàng'], ...d.nhom.map(n => [n, n])].map(([v, n]) => html`<option value="${v}" ${v === locSP.nhom ? 'selected' : ''}>${n}</option>`));
      const loc = locSP.q || locSP.loc || locSP.nhom;
      ve(bang, d.ds.length ? html`${d.ton?.cu ? html`<p class="mo">${d.ton.bat ? `Số tồn lấy lúc ${fmt.gio(d.ton.luc)}, hơn 1 giờ chưa có số mới` : `Kết nối POS Cake đang tắt nên đây là số tồn cũ, lấy lúc ${fmt.gio(d.ton.luc)}`}. Xem lại ở POS Cake trước khi hứa với khách.</p>` : ''}${phanTrang({ tong: d.tong, trang: d.trang, moi })}<div class="sp-luoi ${d.ds.length < 5 ? 'it' : ''}">${d.ds.map(the)}</div>`
        : html`<div class="bang">${trong(locSP.loc === 'thieu_anh' && !locSP.q ? 'Mã đang bán nào cũng có ảnh rồi' : loc ? 'Không có sản phẩm nào khớp' : 'Chưa có sản phẩm nào', loc || !sua ? '' : 'Bấm nút Thêm ở trên để bắt đầu lên đơn.', loc ? html`<button type="button" class="nut" data-bo-loc>Xem tất cả</button>` : '')}</div>`);
      veDuyet();
    };
    const doi = them => { Object.assign(locSP, { trang: 1 }, them); return tai().catch(e => App.toast(e.message, 'loi')); };
    /* Bán hàng ở các màn khác dùng danh mục trong App.meta nên phải lấy lại */
    const xong = async () => { await App.taiMeta(); await tai(); };
    const cua = n => d.ds.find(s => s.ma === n.closest('[data-ma]').dataset.ma);
    const gui = (b, duong, du, bao) => App.lam(b, async () => { try { await api.post('/api/san_pham/' + duong, du); } finally { await xong(); } }, bao);
    const duyet1 = s => gui(null, 'duyet', { ds: [{ ma: s.ma, gia: giaMoi(s) }] }, 'Đã duyệt giá');
    on(nut, 'click', '[data-them]', () => suaSP(null, xong));
    on(nut, 'click', '[data-loat]', b => App.lam(b, () => anhHangLoat(xong)));
    on(el, 'input', '[name=q]', tre(i => { if (locSP.q !== i.value.trim()) doi({ q: i.value.trim() }); }));
    on(el, 'click', '[data-loc]', b => doi({ loc: b.dataset.loc }));
    on(el, 'click', '[data-gap]', () => { GAP.doi(); doi(); });
    on(el, 'click', '[data-xem-ma]', b => App.xemSP(b.dataset.xemMa));
    on(el, 'click', '[data-bo-loc]', async () => { $('[name=q]', el).value = ''; await doi({ q: '', loc: '', nhom: '' }); $('.loc-tam', el)?.dispatchEvent(new Event('change')); /* nút Lọc đếm lại */ });
    on(el, 'change', '[name=tt]', s => doi({ loc: s.value }));
    on(el, 'change', '[name=nhom]', s => doi({ nhom: s.value }));
    on(el, 'click', '[data-trang]', b => doi({ trang: +b.dataset.trang }));
    on(el, 'change', '[name=moi]', s => { moi = +s.value; doi(); });
    on(el, 'change', '[data-chon]', i => { const s = cua(i); if (i.checked) chon1.set(s.ma, giaMoi(s)); else chon1.delete(s.ma); veDuyet(); });
    on(el, 'change', '[data-ca-trang]', i => { chon1.clear(); $$('[data-chon]', el).forEach(o1 => { o1.checked = i.checked; const s = cua(o1); if (i.checked) chon1.set(s.ma, giaMoi(s)); }); veDuyet(); });
    on(el, 'click', '[data-duyet]', async b => {
      const ds = [...chon1].map(([ma, gia]) => ({ ma, gia }));
      if (await App.hoi(`Duyệt giá ${fmt.so(ds.length)} mã?`, { nut: 'Duyệt giá', giaiThich: 'Sale sẽ bán theo giá đang chờ duyệt hiện trên màn.' })) gui(b, 'duyet', { ds }, `Đã duyệt giá ${fmt.so(ds.length)} mã`);
    });
    on(el, 'click', '[data-viec]', b => {
      const s = cua(b), xep = !locSP.q && !locSP.loc && !locSP.nhom, xepToi = vi_tri => gui(null, 'xep', { ma: s.ma, vi_tri });
      App.menu(b, [
        { ten: 'Sửa', icon: 'sua', lam: () => suaSP(s, xong) },
        duyetDuoc(s) && { ten: `Duyệt giá ${fmt.tien(giaMoi(s))}`, icon: 'xong', lam: () => duyet1(s) },
        s.dang_ban && cuaToi(s) && { ten: 'Chờ người khác duyệt giá', icon: 'khoa', lam: () => App.toast(viSaoChua()) },
        xep && s.vi_tri > 2 && { ten: 'Đưa lên đầu', icon: 'len', lam: () => xepToi(1) },
        xep && s.vi_tri > 1 && { ten: 'Đưa lên trước', icon: 'trai', lam: () => xepToi(s.vi_tri - 1) },
        xep && s.vi_tri < d.tong && { ten: 'Đưa ra sau', icon: 'phai', lam: () => xepToi(s.vi_tri + 1) },
        s.dang_ban ? { ten: 'Ngừng bán', icon: 'dong', do: true, lam: () => gui(null, 'luu', { ma: s.ma, dang_ban: false }, 'Đã ngừng bán') } : { ten: 'Bán lại', icon: 'xong', lam: () => gui(null, 'luu', { ma: s.ma, dang_ban: true }, 'Đã bán lại') },
        !s.dang_ban && { ten: 'Xóa hẳn', icon: 'xoa', do: true, lam: async () => { if (await App.hoi(`Xóa ${s.ten}?`, { nut: 'Xóa', nguy: true, giaiThich: 'Chỉ xóa được mã nhập nhầm, chưa có trong đơn nào.' })) gui(null, 'xoa', { ma: s.ma }, 'Đã xóa'); } },
      ]);
    });
    on(el, 'click', '.sp-the', (r, e) => { if (e.target.closest('[data-viec], .sp-the-chon')) return; const s = cua(r); App.xemSP(s, sua ? { sua: () => suaSP(s, xong), duyet: duyetDuoc(s) && (() => duyet1(s)) } : {}); });
    await tai();
  }

  /* Xem một sản phẩm: ảnh lớn, vuốt hoặc bấm qua từng ảnh. Màn khác cũng gọi được: App.xemSP('ML01'). sp = mã hoặc sản phẩm trong App.meta.san_pham */
  App.xemSP = (sp, { sua, duyet } = {}) => {
    const s = typeof sp === 'string' ? App.meta.san_pham.find(x => x.ma === sp) : sp, n = s?.anh.length;
    if (!s) return App.toast('Sản phẩm này không còn trong danh mục', 'loi');
    const dong = [['Mã', s.ma], ['Nhóm hàng', s.nhom], ...(s.thuoc_tinh || []), ['Màu', s.mau_sac.join(', ')], ['Cỡ', s.size.join(', ')], ['Ngày hàng về', fmt.ngay(s.ngay_ve)], ['Giá vốn', s.gia_von != null && fmt.tien(s.gia_von)], ['Ghi chú', s.ghi_chu]].filter(x => x[1]);
    const d = App.modal({
      tieuDe: s.ten, rong: 'rong xem-sp',
      than: html`<div class="xem-sp-trai">${n ? html`<div class="xem-sp-khung"><div class="xem-sp-luot" data-luot>${s.anh.map((a, i) => html`<img src="${anhUrl(a, false)}" alt="${s.ten}, ảnh ${i + 1}" ${i ? html`loading="lazy"` : ''} decoding="async">`)}</div>
          ${n > 1 ? html`<button type="button" data-buoc="-1" aria-label="Ảnh trước">${icon('trai')}</button><button type="button" data-buoc="1" aria-label="Ảnh sau">${icon('phai')}</button><span class="so" data-so>1/${n}</span>` : ''}</div>
          ${n > 1 ? html`<div class="xem-sp-nho">${s.anh.map((a, i) => html`<button type="button" data-toi="${i}" aria-label="Ảnh ${i + 1}" ${i ? '' : html`aria-current="true"`}><img class="anh-sp" src="${anhUrl(a)}" alt=""></button>`)}</div>` : ''}`
        : html`<span class="anh-sp lon trong-anh">${icon('hop')}<small>Chưa có ảnh</small></span>`}</div>
        <div class="xem-sp-phai"><b class="xem-sp-gia so">${giaChu(s)}</b>${ttSP(s)}${sua && s.dang_ban && cuaToi(s) ? html`<p class="mo" data-vi-sao>${viSaoChua()}</p>` : ''}<dl>${dong.map(([t, v]) => html`<div><dt>${t}</dt><dd>${v}</dd></div>`)}</dl>
          ${App.duocVao('mot-san-pham') ? html`<p><a href="#mot-san-pham?ma=${encodeURIComponent(s.ma)}" data-dong>Xem bán, tồn, hoàn, quảng cáo của mã này</a></p>` : ''}
          ${sua || duyet ? html`<div class="nhom-nut">${duyet ? html`<button type="button" class="nut" data-duyet1>Duyệt giá</button>` : ''}${sua ? html`<button type="button" class="nut chinh" data-sua>${icon('sua')}${n ? 'Sửa' : 'Sửa, thêm ảnh'}</button>` : ''}</div>` : ''}</div>`,
    });
    const l = $('[data-luot]', d), dang = () => Math.round(l.scrollLeft / l.clientWidth), em = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
    const toi = i => l.scrollTo({ left: (i + n) % n * l.clientWidth, behavior: em });
    if (n > 1) {
      l.addEventListener('scroll', () => { const i = dang(); $('[data-so]', d).textContent = `${i + 1}/${n}`; $$('[data-toi]', d).forEach((b, k) => k === i ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current')); }, { passive: true });
      on(d, 'click', '[data-buoc]', b => toi(dang() + +b.dataset.buoc));
      on(d, 'click', '[data-toi]', b => toi(+b.dataset.toi));
      d.addEventListener('keydown', e => { const k = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (k) { e.preventDefault(); toi(dang() + k); } });
    }
    on(d, 'click', '[data-sua]', () => { d.dong(); sua(); });
    on(d, 'click', '[data-duyet1]', () => { d.dong(); duyet(); });
    if (App.pages['pos-kho'] && App.duocVao('pos-kho')) api.get('/api/pos/kho/ton', { ma: s.ma }).then(t => {
      if (!t.co || !d.open) return;
      const h = document.createElement('div'); h.className = 'xem-sp-ton';
      ve(h, t.chua_nhap ? html`<h3>POS Cake chưa nhập tồn</h3><p class="mo">Nhập số lượng ở POS Cake thì CRM mới biết còn hay hết.</p>` : html`<h3>${t.ban > 0 ? `Còn bán được ${fmt.so(t.ban)}` : 'Hết hàng'}${t.no ? `, nợ khách ${fmt.so(t.no)}` : ''}</h3>${t.cu ? html`<p class="mo">Số lấy lúc ${fmt.gio(t.luc)}, có thể đã cũ</p>` : ''}<dl>${t.o.map(x => html`<div><dt>${[x.mau, x.size].filter(Boolean).join(', ') || 'Mọi màu, size'}</dt><dd class="so" title="${x.kho.map(k => `${k.ten}: ${fmt.so(k.ban)}`).join(', ')}">${x.ban == null ? 'chưa rõ' : x.ban > 0 ? fmt.so(x.ban) : html`<span class="qua-han">Hết</span>`}</dd></div>`)}</dl><a href="#pos-kho?q=${encodeURIComponent(s.ma)}">Xem từng kho</a>`);
      $('.xem-sp-phai', d).append(h);
    }).catch(() => { });
    return d;
  };

  /* Khu ảnh trong hộp thêm, sửa sản phẩm. Ảnh gửi lên ngay khi chọn, nhưng chỉ gắn vào sản phẩm khi bấm Lưu */
  function khuAnh(d, cu) {
    const h = $('[data-khu-anh]', d), cho = new Set(); let ds = cu.map(ma => ({ ma })), xong = 0, tong = 0, hong = 0;
    const lai = () => ve(h, html`<div class="sp-anh-dau"><h3>Ảnh sản phẩm ${dem(ds.length)}</h3><small class="mo">${ds.length > 1 ? 'Ảnh đầu là ảnh đại diện' : `Tối đa ${ANH_TOI_DA} ảnh`}</small></div>
      <div class="sp-anh-luoi">${ds.map((x, i) => html`<div class="sp-anh-o ${i ? '' : 'dau'}">${x.ma ? html`<img class="anh-sp lon" src="${anhUrl(x.ma)}" alt="Ảnh ${i + 1}">` : html`<span class="anh-sp lon trong-anh sp-dang-gui">${icon('len')}<small>Đang gửi</small></span>`}
          <button type="button" class="sp-anh-xoa" data-xoa-anh="${i}" aria-label="Xóa ảnh ${i + 1}">${icon('dong')}</button>
          ${i ? html`<button type="button" class="nut be" data-dai-dien="${i}" ${x.ma ? '' : 'disabled'}>Đặt làm đại diện</button>` : html`<span class="sp-anh-nhan">Ảnh đại diện</span>`}</div>`)}
        ${ds.length < ANH_TOI_DA ? html`<button type="button" class="sp-tha ${ds.length ? '' : 'to'}" data-chon-tep>${icon('them')}<b>Thêm ảnh</b><small>${ds.length ? '' : 'Chọn được nhiều ảnh một lần'}<span class="chi-may-tinh">${ds.length ? 'hoặc kéo thả, dán' : '. Hoặc kéo thả, dán ảnh vào đây'}</span></small></button>` : ''}</div>
      ${xong < tong ? thanhGui(xong, tong) : ''}`);
    const them = tep => {
      const anh = tep.filter(laAnh), vao = anh.slice(0, ANH_TOI_DA - ds.length).map(t => ({ t }));
      if (anh.length < tep.length) App.toast('Chỉ nhận ảnh JPG, PNG hoặc WebP', 'loi');
      if (vao.length < anh.length) App.toast(`Mỗi sản phẩm tối đa ${ANH_TOI_DA} ảnh, đã bỏ ${anh.length - vao.length} ảnh`, 'loi');
      if (!vao.length) return;
      if (xong === tong) xong = tong = 0;
      ds.push(...vao); tong += vao.length; lai();
      const viec = chayNhieu(vao, 2, async x => {
        if (!d.open) return;
        try {
          const ma = await guiAnhSP(x.t);
          if (ds.some(y => y.ma === ma)) { ds = ds.filter(y => y !== x); App.toast('Ảnh này đã có rồi'); } else x.ma = ma;
        } catch (e) { hong++; ds = ds.filter(y => y !== x); App.toast(`${x.t.name || 'Ảnh'}: ${e.message}`, 'loi'); }
        xong++; if (d.open) lai();
      }).finally(() => cho.delete(viec));
      cho.add(viec);
    };
    nhanTep(d, them);
    on(d, 'click', '[data-xoa-anh]', b => { ds.splice(+b.dataset.xoaAnh, 1); lai(); });
    on(d, 'click', '[data-dai-dien]', b => { ds.unshift(...ds.splice(+b.dataset.daiDien, 1)); lai(); });
    lai();
    const ma = () => ds.filter(x => x.ma).map(x => x.ma);
    return {
      ma, doi: () => cho.size > 0 || ma().join() !== cu.join(),
      async doiGui() { const truoc = hong; await Promise.all(cho); if (hong > truoc) throw new Error('Có ảnh chưa gửi được nên chưa lưu. Chọn lại ảnh đó, hoặc bấm Lưu để bỏ qua'); },
    };
  }

  function suaSP(s, xong) {
    const BT = App.meta.du_an.bien_the, tach = v => v.split(/[,;\n]/).map(t => t.trim()).filter(Boolean);
    /* Màu, cỡ đã dùng ở mã khác: bấm là thêm, khỏi gõ */
    const oBT = (k, ten) => { const co = [...new Set(App.meta.san_pham.flatMap(x => x[k]))].slice(0, 12); return !BT.includes(k) ? '' : html`<div class="ca">${o(ten, html`<input name="${k}" autocomplete="off" value="${s?.[k].join(', ') || ''}">`, { goi: 'Cách nhau bằng dấu phẩy' + (co.length ? ', hoặc bấm chọn' : '') })}${co.length ? html`<div class="sp-goi-y" data-goi-y="${k}">${co.map(v => html`<button type="button" data-gt="${v}">${v}</button>`)}</div>` : ''}</div>`; };
    let anh, goc, form;
    const dongTT = ([a, b] = ['', '']) => html`<div class="sp-tt-dong"><input data-tt-ten maxlength="40" value="${a}" list="sp-ds-tt" placeholder="Ví dụ: Dung tích" aria-label="Tên thuộc tính" autocomplete="off"><input data-tt-gt maxlength="200" value="${b}" placeholder="300ml" aria-label="Giá trị" autocomplete="off"><button type="button" class="nut-icon" data-bo-tt aria-label="Bỏ thuộc tính này">${icon('dong')}</button></div>`;
    const docTT = () => $$('.sp-tt-dong', form).map(h => $$('input', h).map(i => i.value.trim())).filter(v => v[0] || v[1]);
    const docHet = () => JSON.stringify([App.form(form), docTT()]);
    const d = App.modal({
      tieuDe: s ? 'Sửa ' + s.ten : 'Thêm sản phẩm', nut: s ? 'Lưu' : 'Thêm sản phẩm', rong: 'sua-sp',
      than: html`<div class="luoi"><section class="ca sp-anh" data-khu-anh></section>${oTep}
        ${s ? '' : o('Mã', html`<input name="ma" maxlength="40" autocomplete="off" autocapitalize="characters" spellcheck="false">`, { bat: true, goi: 'Viết liền, sau này không đổi được' })}
        ${o('Tên', html`<input name="ten" maxlength="100" autocomplete="off" value="${s?.ten || ''}">`, { bat: true })}
        ${o('Giá bán', oTien('gia', (s && giaMoi(s)) || ''), { bat: true })}
        ${o('Giá vốn', oTien('gia_von', s?.gia_von ?? ''), { goi: 'Chỉ người quản lý giá thấy' })}
        ${o('Nhóm hàng', html`<input name="nhom" maxlength="60" autocomplete="off" list="sp-ds-nhom" value="${s?.nhom || ''}"><datalist id="sp-ds-nhom">${[...new Set(App.meta.san_pham.map(x => x.nhom).filter(Boolean))].map(n => html`<option value="${n}"></option>`)}</datalist>`)}
        ${oBT('mau_sac', 'Màu')}${oBT('size', 'Cỡ')}
        <section class="ca sp-tt"><h3>Thuộc tính</h3><div data-tt></div><button type="button" class="nut be" data-them-tt>${icon('them')}Thêm thuộc tính</button>
          <datalist id="sp-ds-tt">${[...new Set([...App.meta.san_pham.flatMap(x => x.thuoc_tinh.map(a => a[0])), 'Dung tích', 'Chất liệu', 'Xuất xứ'])].map(n => html`<option value="${n}"></option>`)}</datalist></section>
        <label class="cong-tac ca"><span>Giá đã duyệt<small class="mo sp-ghi" data-ghi-duyet></small></span><input type="checkbox" role="switch" name="duyet" ${s && !choDuyet(s) ? 'checked' : ''}></label>
        <details class="ca sp-them" ${s?.ghi_chu || s?.ngay_ve ? 'open' : ''}><summary>Thông tin thêm</summary><div class="luoi">
          ${o('Tên gọi ngắn', html`<input name="ngan" maxlength="40" autocomplete="off" value="${s && s.ngan !== s.ten ? s.ngan : ''}" placeholder="Để trống thì dùng tên">`)}
          ${BT.length ? o('Ngày hàng về', oNgay('ngay_ve', s?.ngay_ve)) : ''}
          ${o('Ghi chú', html`<input name="ghi_chu" maxlength="500" autocomplete="off" value="${s?.ghi_chu || ''}">`, { ca: true })}</div></details></div>`,
      mo: dlg => {
        form = $('form', dlg); anh = khuAnh(dlg, s?.anh || []);
        const gia = $('[name=gia]', dlg), duyet = $('[name=duyet]', dlg), so = () => Number(gia.value.replace(/\D/g, '') || 0);
        /* Đổi giá thì bỏ dấu duyệt, trả lại giá đang bán thì dấu cũng trở lại. Giá mình đặt mà còn người khác duyệt được thì khóa dấu */
        let cu = (s && giaMoi(s)) || 0;
        const veKhoa = () => {
          const dangBan = !!s?.gia_duyet && so() === s.gia, toi = !dangBan && nguoiDuyet.length > 0 && !(s && so() === giaMoi(s) && !s.gia_toi);
          duyet.disabled = toi; if (toi) duyet.checked = false;
          $('[data-ghi-duyet]', dlg).textContent = [dangBan || duyet.checked ? '' : s?.gia_duyet ? `Trong lúc chờ duyệt vẫn bán theo giá ${fmt.tien(s.gia)}.` : 'Chưa duyệt thì sale chưa lên đơn được.', toi && viSaoChua()].filter(Boolean).join(' ');
        };
        gia.addEventListener('input', () => { if (so() !== cu) { duyet.checked = !!s && so() === s.gia && !!s.gia_duyet; cu = so(); } veKhoa(); });
        duyet.addEventListener('change', veKhoa); veKhoa();
        const xemGoiY = () => $$('[data-goi-y]', dlg).forEach(h => { const co = tach($(`[name=${h.dataset.goiY}]`, dlg).value); $$('button', h).forEach(b => b.setAttribute('aria-pressed', co.includes(b.dataset.gt))); });
        xemGoiY(); dlg.addEventListener('input', xemGoiY);
        on(dlg, 'click', '[data-gt]', b => { const i = $(`[name=${b.parentElement.dataset.goiY}]`, dlg), co = tach(i.value), v = b.dataset.gt; i.value = (co.includes(v) ? co.filter(x => x !== v) : [...co, v]).join(', '); xemGoiY(); });
        ve($('[data-tt]', dlg), (s?.thuoc_tinh || []).map(dongTT));
        on(dlg, 'click', '[data-them-tt]', () => { $('[data-tt]', dlg).insertAdjacentHTML('beforeend', String(dongTT())); $$('[data-tt-ten]', dlg).pop().focus(); });
        on(dlg, 'click', '[data-bo-tt]', b => b.parentElement.remove());
        goc = docHet();
        if (!camUng()) $(s ? '[name=ten]' : '[name=ma]', dlg).focus({ preventScroll: true });
      },
      luu: async (d1, dlg) => {
        const sai = (k, loi) => { $(`[name=${k}]`, dlg).focus(); throw new Error(loi); };
        if (!s && !d1.ma) sai('ma', 'Nhập mã sản phẩm');
        if (!d1.ten) sai('ten', 'Nhập tên sản phẩm');
        if (d1.gia < 1000 && (d1.gia || d1.duyet)) sai('gia', 'Giá bán ít nhất 1.000đ');
        for (const k of BT) d1[k] = tach(d1[k]);
        if (!$('[name=gia_von]', dlg).value.trim()) d1.gia_von = null;
        d1.thuoc_tinh = docTT();
        if (d1.thuoc_tinh.some(v => !v[0] || !v[1])) throw new Error('Mỗi thuộc tính cần cả tên và giá trị');
        if (!d1.duyet && s?.gia_duyet && d1.gia !== s.gia) delete d1.duyet; /* giá mới chờ duyệt, không phải bỏ duyệt giá đang bán */
        await anh.doiGui();
        if (anh.doi()) d1.anh = anh.ma();
        const kq = await api.post('/api/san_pham/luu', s ? { ...d1, ma: s.ma } : { ...d1, moi: true });
        await xong();
        App.toast(kq.gia_duyet ? 'Đã lưu sản phẩm' : kq.gia_cho != null ? `Đã lưu. Giá mới chờ duyệt${nguoiDuyet.length ? ', người duyệt được: ' + tenDuyet() : ''}. Vẫn bán theo giá cũ` : 'Đã lưu. Giá chưa duyệt nên sale chưa lên đơn được');
      },
    });
    giuHop(d, () => anh.doi() || docHet() !== goc, 'Bỏ thay đổi?', 'Ảnh và nội dung vừa sửa chưa được lưu.');
  }

  /* Tải ảnh hàng loạt: tên tệp bắt đầu bằng mã sản phẩm thì tự gắn. ML01.jpg, ML01-2.jpg, "ML01 (3).jpg" đều vào ML01; ML010.jpg thì không */
  async function anhHangLoat(xong) {
    const { ds: sp } = await api.get('/api/san_pham/ma');
    if (!sp.length) throw new Error('Thêm sản phẩm trước rồi mới tải ảnh');
    const chuan = t => t.normalize('NFC').trim().toUpperCase(), ma = sp.map(s => [chuan(s.ma), s.ma]).sort((a, b) => b[0].length - a[0].length), kho = new Map(sp.map(s => [s.ma, s]));
    const khop = ten => { const t = chuan(ten.replace(/\.[^.]+$/, '')); return ma.find(([m]) => t === m || (t.startsWith(m) && !/[\p{L}\p{N}]/u.test(t[m.length])))?.[1] || ''; };
    const thuTu = new Intl.Collator('vi', { numeric: true }), tenGon = t => t.replace(/\.[^.]+$/, '');
    let tep = [], thay = false, dangVe = false, dung = false, so = 0;
    const d = App.modal({
      tieuDe: 'Tải ảnh hàng loạt', nut: 'Lưu ảnh', rong: 'rong sp-loat',
      than: html`<button type="button" class="sp-tha to" data-chon-tep>${icon('len')}<b>Chọn nhiều ảnh</b><small>Đặt tên tệp bắt đầu bằng mã sản phẩm, ví dụ ${sp[0].ma}.jpg, ${sp[0].ma}-2.jpg<span class="chi-may-tinh">. Kéo thả cả loạt vào đây cũng được</span></small></button>${oTep}<div data-kq></div>`,
      luu: async () => {
        const gui = nhom().flatMap(g => g.nhan);
        if (!gui.length) throw new Error(tep.length ? 'Chưa có ảnh nào khớp mã. Chọn mã cho từng ảnh rồi lưu' : 'Chọn ảnh trước');
        const than = $('.than', d), tien = document.createElement('div'); let n = 0;
        $('footer', d).before(tien); ve(tien, thanhGui(0, gui.length)); than.classList.add('dang-nap');
        try {
          await chayNhieu(gui, 3, async x => {
            if (dung) return;
            try { x.kq ||= await guiAnhSP(x.tep); } catch (e) { x.loiGui = e.message; }
            ve(tien, thanhGui(++n, gui.length));
          });
          if (dung) return;
          const ds = nhom().map(g => ({ ma: g.s.ma, anh: g.nhan.filter(x => x.kq).map(x => x.kq) })).filter(g => g.anh.length);
          const kq = ds.length ? await api.post('/api/san_pham/anh', { ds, thay }) : { so_ma: 0, so_anh: 0 };
          const hong = gui.filter(x => !x.kq);
          await xong();
          if (kq.so_anh) App.toast(`Đã lưu ${fmt.so(kq.so_anh)} ảnh cho ${fmt.so(kq.so_ma)} mã`);
          else if (!hong.length) App.toast('Các ảnh này đã có sẵn trong sản phẩm');
          if (hong.length) {
            const l = hong[0].loiGui; tep = hong; for (const g of ds) kho.get(g.ma).anh = thay ? g.anh : [...new Set([...kho.get(g.ma).anh, ...g.anh])];
            thay = false; lai(); throw new Error(`${hong.length} ảnh chưa gửi được: ${l}. Bấm Lưu để thử lại`);
          }
          tep = [];
        } finally { tien.remove(); than.classList.remove('dang-nap'); }
      },
    });
    /* Ảnh gom theo mã; nhan = ảnh sẽ lưu, thua = ảnh vượt quá 8 */
    const nhom = () => sp.flatMap(s => {
      const cua = tep.filter(x => x.ma === s.ma && !x.loi).sort((a, b) => thuTu.compare(tenGon(a.tep.name), tenGon(b.tep.name))), con = Math.max(0, ANH_TOI_DA - (thay ? 0 : s.anh.length));
      return cua.length ? [{ s, nhan: cua.slice(0, con), thua: cua.slice(con) }] : [];
    });
    const oNho = x => html`<img class="anh-sp" data-nho="${x.id}" src="${x.xem || 'data:,'}" alt="">`;
    const lai = () => {
      const g = nhom(), n = g.reduce((t, x) => t + x.nhan.length, 0), thua = g.reduce((t, x) => t + x.thua.length, 0), le = tep.filter(x => !x.ma && !x.loi), hong = tep.filter(x => x.loi), nut = $('footer .chinh', d);
      nut.textContent = n ? `Lưu ${fmt.so(n)} ảnh` : 'Lưu ảnh'; nut.disabled = !n;
      ve($('[data-kq]', d), !tep.length ? '' : html`<div class="sp-loat-tom"><span class="tt ${n ? 'tot' : ''}">${n ? `Khớp ${fmt.so(n)} ảnh vào ${fmt.so(g.filter(x => x.nhan.length).length)} mã` : 'Chưa khớp mã nào'}</span>${le.length ? html`<span class="tt chu-y">${fmt.so(le.length)} ảnh chưa khớp</span>` : ''}${thua ? html`<span class="tt chu-y">${fmt.so(thua)} ảnh vượt quá ${ANH_TOI_DA}, sẽ bỏ</span>` : ''}${hong.length ? html`<span class="tt xau">${fmt.so(hong.length)} tệp không mở được</span>` : ''}</div>
        ${g.some(x => x.s.anh.length) ? html`<div class="sp-loat-cach" role="radiogroup" aria-label="Mã đã có ảnh thì"><span>Mã đã có ảnh thì</span>${[['', 'Thêm vào sau'], ['1', 'Thay ảnh cũ']].map(([v, t]) => html`<label class="the-chon"><input type="radio" name="cach" value="${v}" ${thay === !!v ? 'checked' : ''}>${t}</label>`)}</div>` : ''}
        ${le.length ? html`<h3>Chưa khớp mã nào</h3><ul class="sp-loat-ds">${le.map(x => html`<li>${oNho(x)}<span class="cat" title="${x.tep.name}">${x.tep.name}</span><select data-gan="${x.id}" aria-label="Chọn mã cho ${x.tep.name}"><option value="">Bỏ qua ảnh này</option>${sp.map(s => html`<option value="${s.ma}">${s.ma}${s.ten !== s.ma ? ' · ' + s.ten : ''}</option>`)}</select></li>`)}</ul>` : ''}
        ${hong.length ? html`<h3>Không mở được</h3><ul class="sp-loat-ds">${hong.map(x => html`<li><span class="anh-sp trong-anh">${icon('canh')}</span><span class="cat">${x.tep.name}</span></li>`)}</ul>` : ''}
        ${g.length ? html`<h3>Đã khớp</h3><ul class="sp-loat-khop">${g.map(({ s, nhan, thua: t }) => html`<li><div><b>${s.ma}</b>${s.ten !== s.ma ? html`<span class="mo"> ${s.ten}</span>` : ''}<small class="mo">${s.anh.length ? `Đang có ${s.anh.length} ảnh` : 'Chưa có ảnh'}${s.dang_ban ? '' : ', đã ngừng bán'}</small></div>
          <div class="sp-loat-anh">${[...nhan, ...t].map((x, i) => html`<figure class="${i < nhan.length ? '' : 'thua'}">${oNho(x)}<figcaption class="cat" title="${x.tep.name}">${i < nhan.length ? x.tep.name : 'Bỏ, quá ' + ANH_TOI_DA}</figcaption><button type="button" data-go="${x.id}" aria-label="Bỏ ${x.tep.name}">${icon('dong')}</button></figure>`)}</div></li>`)}</ul>` : ''}`);
      veNho();
    };
    /* Vẽ ảnh nhỏ lần lượt để máy yếu không đứng; tệp hỏng lộ ra ngay ở bước này */
    const veNho = async () => {
      if (dangVe) return;
      dangVe = true;
      for (let x; !dung && (x = tep.find(y => !y.xem && !y.loi));) {
        try {
          const b = await thuNho(x.tep, 160, true);
          x.xem = await new Promise((r, e) => { const f = new FileReader(); f.onload = () => r(f.result); f.onerror = e; f.readAsDataURL(b); });
          const i = $(`[data-nho="${x.id}"]`, d); if (i) i.src = x.xem;
        } catch { x.loi = true; if (!dung) lai(); }
      }
      dangVe = false;
    };
    nhanTep(d, ds => {
      const co = new Set(tep.map(x => x.tep.name + x.tep.size)), moi = ds.filter(t => laAnh(t) && !co.has(t.name + t.size));
      if (ds.some(t => !laAnh(t))) App.toast('Đã bỏ các tệp không phải ảnh JPG, PNG, WebP', 'loi');
      tep.push(...moi.map(t => ({ id: ++so, tep: t, ma: khop(t.name) }))); lai();
    });
    on(d, 'change', '[data-gan]', i => { tep.find(x => x.id === +i.dataset.gan).ma = i.value; lai(); });
    on(d, 'click', '[data-go]', b => { tep = tep.filter(x => x.id !== +b.dataset.go); lai(); });
    on(d, 'change', '[name=cach]', i => { thay = !!i.value; lai(); });
    d.addEventListener('close', () => { dung = true; });
    giuHop(d, () => tep.length > 0, 'Bỏ các ảnh đã chọn?', 'Ảnh chưa được gắn vào sản phẩm nào.');
    $('footer .chinh', d).disabled = true;
  }

  /* ---------- Combo và khuyến mại ---------- */
  const TT_UD = { chay: ['Đang chạy', 'tot'], sap: ['Sắp chạy', 'chu-y'], het: ['Đã hết hạn', ''], tat: ['Đang tắt', ''] };
  const LOAI = {
    combo: { ten: 'combo', them: 'Tạo combo', trong: 'Chưa có combo giảm giá nào', mo: 'Combo là nhiều món bán chung với giá tốt hơn mua lẻ. Lên đơn đủ món là phần mềm tự giảm.' },
    km: { ten: 'khuyến mại', them: 'Tạo khuyến mại', trong: 'Chưa có khuyến mại nào', mo: 'Ví dụ: đơn từ 1 triệu giảm 5%, khách mới miễn phí giao. Đơn đủ điều kiện là phần mềm tự giảm.' },
  };
  const monChu = ds => ds.map(m => `${m.ten} x${m.so_luong}`).join(', ');
  const uuChu = d => d.kieu === 'gia' ? `Trọn gói ${fmt.tien(d.gia_tri)}` : d.kieu === 'tien' ? `Giảm ${fmt.tien(d.gia_tri)}` : d.kieu === 'pt' ? `Giảm ${d.gia_tri}%${d.toi_da ? `, tối đa ${fmt.tien(d.toi_da)}` : ''}`
    : d.kieu === 'ship' ? `Miễn phí giao${d.toi_da ? `, tối đa ${fmt.tien(d.toi_da)}` : ''}` : `Tặng ${monChu(d.mon) || '...'}`;
  const dkChu = d => {
    const so = [d.tu_tien && `từ ${fmt.tien(d.tu_tien)}`, d.tu_mon > 1 && `từ ${fmt.so(d.tu_mon)} món`].filter(Boolean).join(' và '), ma = d.ten_ma || [];
    return [`${{ moi: 'Khách mới', cu: 'Khách cũ' }[d.khach] || 'Mọi khách'}, ${so ? `đơn ${so}` : 'mọi đơn'}`, ma.length && `chỉ tính trên ${ma.slice(0, 3).join(', ')}${ma.length > 3 ? ` và ${ma.length - 3} mã khác` : ''}`].filter(Boolean).join(', ');
  };
  const hanChu = d => d.tu && d.den ? `${fmt.ngay(d.tu)} đến ${fmt.ngay(d.den)}` : d.tu ? `Từ ${fmt.ngay(d.tu)}` : d.den ? `Đến hết ${fmt.ngay(d.den)}` : 'Không giới hạn ngày';

  const locUD = { combo: { q: '', loc: '', trang: 1 }, km: { q: '', loc: '', trang: 1 } };
  async function veUuDai(el, loai, nut) {
    const L = LOAI[loai], loc = locUD[loai], sua = App.co('cd_gia'); let d = null, luot = 0, moi = soDong();
    ve(nut, sua ? html`<button type="button" class="nut chinh" data-them>${icon('them')}${L.them}</button>` : '');
    ve(el, html`<div class="sp-loc"><input type="search" name="q" value="${loc.q}" placeholder="Tìm tên, mã" aria-label="Tìm ${L.ten}" enterkeyhint="search"><div class="tab" role="group" aria-label="Tình trạng" data-tab></div></div><div class="sp-ds" data-bang></div><div data-co-san></div>`);
    const bang = $('[data-bang]', el);
    const the = c => html`<article class="ud-the" data-id="${c.id}"><div class="ud-dau"><h3>${c.ten}</h3><span class="tt ${TT_UD[c.tinh_trang][1]}">${TT_UD[c.tinh_trang][0]}</span>${sua ? html`<button type="button" class="nut-icon" data-viec aria-label="Thao tác với ${c.ten}">${icon('ba_cham')}</button>` : ''}</div>
      <b class="ud-uu">${loai === 'combo' ? html`${fmt.tien(c.gia_ban)} ${c.gia_ban < c.gia_le ? html`<s>${fmt.tien(c.gia_le)}</s>` : ''}` : uuChu(c)}</b>
      <p>${loai === 'combo' ? monChu(c.mon) : dkChu(c)}</p>${loai === 'km' && c.cong ? html`<p>Cộng thêm với combo</p>` : ''}
      <small class="mo">${hanChu(c)}${c.so_don ? html`. Đã dùng <span class="so">(${fmt.so(c.so_don)})</span> đơn, giảm ${fmt.tien(c.da_giam)}` : ''}</small>
      ${c.canh ? html`<p class="ud-canh">${icon('canh')}${c.canh}</p>` : ''}</article>`;
    const tai = async () => {
      const l = ++luot, kq = await App.nap(bang, () => api.get('/api/uu_dai', { loai, q: loc.q, loc: loc.loc, trang: loc.trang, moi_trang: moi }));
      if (l !== luot) return;
      d = kq; loc.trang = d.trang;
      ve($('[data-tab]', el), [['', 'Tất cả'], ...Object.entries(TT_UD).map(([k, v]) => [k, v[0]])].filter(([k]) => !k || k === loc.loc || d.dem[k]).map(([k, t]) => html`<button type="button" data-loc="${k}" aria-pressed="${String(loc.loc === k)}">${t} ${dem(d.dem[k])}</button>`));
      const dang = loc.q || loc.loc; $('[data-tab]', el).hidden = !dang && !d.ds.length;
      ve(bang, d.ds.length ? html`${phanTrang({ tong: d.tong, trang: d.trang, moi })}<div class="ud-luoi">${d.ds.map(the)}</div>`
        : html`<div class="bang">${trong(dang ? `Không có ${L.ten} nào khớp` : L.trong, dang ? '' : L.mo, dang ? html`<button type="button" class="nut" data-bo-loc>Xem tất cả</button>` : '')}</div>`);
      /* Nhóm món khai sẵn của dự án: chỉ để chọn nhanh khi lên đơn, giá vẫn là giá lẻ */
      const san = loai === 'combo' ? App.meta.du_an.combo : [];
      ve($('[data-co-san]', el), san.length ? html`<h3 class="ud-san-dau">Nút chọn nhanh có sẵn, không giảm giá</h3><div class="ud-luoi">${san.map(b => { const mon = Object.entries(b.dong).map(([ma, n]) => ({ sp: App.meta.san_pham.find(s => s.ma === ma), so_luong: n, ma }));
        return html`<article class="ud-the"><h3>${b.ten}</h3><p>${monChu(mon.map(m => ({ ten: m.sp?.ten || m.ma, so_luong: m.so_luong })))}</p><small class="mo">Giá lẻ cộng lại ${fmt.tien(mon.reduce((a, m) => a + (m.sp?.gia || 0) * m.so_luong, 0))}</small></article>`; })}</div>` : '');
    };
    const doi = them => { Object.assign(loc, { trang: 1 }, them); return tai().catch(e => App.toast(e.message, 'loi')); };
    const cua = n => d.ds.find(c => c.id === +n.closest('[data-id]').dataset.id);
    const gui = (duong, du, bao) => App.lam(null, async () => { try { await api.post('/api/uu_dai/' + duong, du); } finally { await tai(); } }, bao);
    on(nut, 'click', '[data-them]', b => App.lam(b, () => suaUuDai(loai, null, tai)));
    on(el, 'input', '[name=q]', tre(i => { if (loc.q !== i.value.trim()) doi({ q: i.value.trim() }); }));
    on(el, 'click', '[data-loc]', b => doi({ loc: b.dataset.loc }));
    on(el, 'click', '[data-bo-loc]', () => { $('[name=q]', el).value = ''; doi({ q: '', loc: '' }); });
    on(el, 'click', '[data-trang]', b => { loc.trang = +b.dataset.trang; tai().catch(e => App.toast(e.message, 'loi')); });
    on(el, 'change', '[name=moi]', s => { moi = +s.value; doi(); });
    if (sua) {
      on(el, 'click', '[data-viec]', b => {
        const c = cua(b);
        App.menu(b, [
          { ten: 'Sửa', icon: 'sua', lam: () => App.lam(null, () => suaUuDai(loai, c, tai)) },
          c.bat ? { ten: 'Tắt', icon: 'dong', do: true, lam: () => gui('bat', { id: c.id, bat: false }, 'Đã tắt') } : { ten: 'Bật', icon: 'xong', lam: () => gui('bat', { id: c.id, bat: true }, 'Đã bật') },
          !c.so_don && { ten: 'Xóa', icon: 'xoa', do: true, lam: async () => { if (await App.hoi(`Xóa ${c.ten}?`, { nut: 'Xóa', nguy: true, giaiThich: 'Chương trình này sẽ bị xóa hẳn.' })) gui('xoa', { id: c.id }, 'Đã xóa'); } },
        ].filter(Boolean));
      });
      on(el, 'click', '.ud-the[data-id]', (r, e) => { if (!e.target.closest('[data-viec]')) App.lam(null, () => suaUuDai(loai, cua(r), tai)); });
    }
    await tai();
  }

  /* Khu chọn món trong hộp: gõ tên, chạm để thêm. coSo = có số lượng. Trả {ds(), doi} */
  function chonMon(h, kho, san, coSo, doiSo) {
    const co = new Map(san), chuan = bo => bo.normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/gi, 'd').toLowerCase();
    ve(h, html`<div class="ud-mon"></div><input type="search" placeholder="Tìm sản phẩm để thêm" aria-label="Tìm sản phẩm để thêm" autocomplete="off" enterkeyhint="search"><div class="ud-goi"></div>`);
    const oTim = $('input', h);
    const goi = () => {
      const tu = chuan(oTim.value.trim()).split(/\s+/), hop = [...kho.values()].filter(s => s.dang_ban && !co.has(s.ma) && tu.every(t => chuan(`${s.ma} ${s.ten}`).includes(t)));
      ve($('.ud-goi', h), hop.length ? html`${hop.slice(0, 6).map(s => html`<button type="button" data-them-mon="${s.ma}">${anhSP(s, 'be')}<span class="cat">${s.ten}</span></button>`)}${hop.length > 6 ? html`<small class="mo">Còn ${dem(hop.length - 6)}, gõ tên để tìm</small>` : ''}` : oTim.value ? html`<small class="mo">Không có sản phẩm nào khớp</small>` : '');
    };
    const lai = () => {
      ve($('.ud-mon', h), [...co].map(([ma, n]) => { const s = kho.get(ma) || { ma, ten: ma }; return html`<div>${anhSP(s, 'be')}<span><b>${s.ten}</b>${s.gia ? html`<small class="mo so">${fmt.tien(s.gia)}</small>` : ''}</span>
        ${coSo ? html`<div class="don-sl"><button type="button" data-n="-1" data-mon="${ma}" aria-label="Bớt ${s.ten}">−</button><output class="so">${n}</output><button type="button" data-n="1" data-mon="${ma}" aria-label="Thêm ${s.ten}">+</button></div>` : html`<button type="button" class="nut-icon" data-n="-1" data-mon="${ma}" aria-label="Bỏ ${s.ten}">${icon('dong')}</button>`}</div>`; }));
      goi(); doiSo();
    };
    oTim.addEventListener('input', e => { e.stopPropagation(); goi(); });
    oTim.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); if (oTim.value.trim()) $('[data-them-mon]', h)?.click(); } });
    on(h, 'click', '[data-them-mon]', b => { co.set(b.dataset.themMon, 1); oTim.value = ''; lai(); });
    on(h, 'click', '[data-mon]', b => { const ma = b.dataset.mon, n = co.get(ma) + +b.dataset.n; if (n > 0) co.set(ma, Math.min(100, n)); else co.delete(ma); lai(); });
    return { co, lai };
  }

  async function suaUuDai(loai, c, xong) {
    const { ds } = await api.get('/api/san_pham/ma'), kho = new Map(ds.map(s => [s.ma, s])), L = LOAI[loai], laCombo = loai === 'combo';
    if (!ds.some(s => s.dang_ban)) throw new Error('Thêm sản phẩm trước đã');
    const KIEU = laCombo ? [['gia', 'Giá trọn gói'], ['tien', 'Giảm tiền'], ['pt', 'Giảm %']] : [['tien', 'Giảm tiền'], ['pt', 'Giảm %'], ['ship', 'Miễn phí giao'], ['tang', 'Tặng sản phẩm']], kieu0 = c?.kieu || KIEU[0][0];
    let mon, ma = null, goc = '', form;
    const doc = () => {
      const f = App.form(form), k = f.kieu;
      return { ten: f.ten, kieu: k, gia_tri: k === 'pt' ? Number(f.phan_tram || 0) : ['gia', 'tien'].includes(k) ? f.tien : 0, toi_da: k === 'pt' ? f.toi_da : k === 'ship' ? f.toi_da : 0, tu: f.tu, den: f.den, bat: f.bat,
        ...(laCombo || k === 'tang' ? { dong: [...mon.co].map(([m, n]) => ({ ma: m, so_luong: n })) } : {}), ...(laCombo ? {} : { tu_tien: f.tu_tien, tu_mon: Number(f.tu_mon || 0), khach: f.khach, cong: f.cong, ma: [...ma.co.keys()] }) };
    };
    const xem = () => {
      if (!goc && goc !== null) return;
      const d = doc(), hien = (q, co) => { $(q, form).hidden = !co; }, ten = m => kho.get(m)?.ten || m;
      hien('[data-o=tien]', ['gia', 'tien'].includes(d.kieu)); hien('[data-o=pt]', d.kieu === 'pt'); hien('[data-o=toi-da]', ['pt', 'ship'].includes(d.kieu));
      $('[data-o=tien] .o > span', form).firstChild.textContent = d.kieu === 'gia' ? 'Giá trọn gói' : 'Số tiền giảm';
      if (!laCombo) hien('[data-khu-mon]', d.kieu === 'tang');
      let chu;
      if (laCombo) {
        const le = d.dong.reduce((a, m) => a + (kho.get(m.ma)?.gia || 0) * m.so_luong, 0), bot = d.kieu === 'gia' ? (d.gia_tri ? le - d.gia_tri : 0) : d.kieu === 'tien' ? d.gia_tri : Math.min(d.toi_da || Infinity, le, Math.round(le * d.gia_tri / 1e5) * 1000);
        const von = d.dong.every(m => kho.get(m.ma)?.gia_von > 0) && d.dong.reduce((a, m) => a + kho.get(m.ma).gia_von * m.so_luong, 0);
        chu = !d.dong.length ? 'Chọn các món trong combo' : bot > 0 && bot < le ? `Mua lẻ ${fmt.tien(le)}, khách trả ${fmt.tien(le - bot)}, bớt ${fmt.tien(bot)}.${von === false ? '' : le - bot < von ? ` Thấp hơn giá vốn ${fmt.tien(von)}.` : ` Còn lãi ${fmt.tien(le - bot - von)}.`}` : bot ? `Mức giảm phải thấp hơn giá mua lẻ ${fmt.tien(le)}` : `Mua lẻ ${fmt.tien(le)}`;
      } else {
        const uu = (d.kieu === 'tien' || d.kieu === 'pt') && !d.gia_tri ? '' : d.kieu === 'tang' && !d.dong.length ? '' : uuChu({ ...d, mon: (d.dong || []).map(m => ({ ten: ten(m.ma), so_luong: m.so_luong })) });
        chu = uu ? `${dkChu({ ...d, ten_ma: d.ma.map(ten) })}: ${uu[0].toLowerCase()}${uu.slice(1)}. ${d.cong ? 'Cộng thêm với combo.' : 'Không cộng với combo, máy chọn mức lợi hơn cho khách.'}` : 'Nhập mức ưu đãi';
      }
      $('[data-tom]', form).textContent = chu;
    };
    const o1 = (k, trong_) => html`<div data-o="${k}" hidden>${trong_}</div>`;
    const d = App.modal({
      tieuDe: c ? 'Sửa ' + c.ten : L.them, nut: c ? 'Lưu' : L.them, rong: 'sua-ud',
      than: html`${o('Tên', html`<input name="ten" maxlength="80" autocomplete="off" value="${c?.ten || ''}" placeholder="${laCombo ? 'Ví dụ: Bộ chăm sóc tóc' : 'Ví dụ: Ưu đãi khách mới'}">`, { bat: true })}
        ${laCombo ? html`<section><h3>Các món trong combo</h3><div data-khu-mon></div></section>` : ''}
        <section><h3>${laCombo ? 'Giá combo' : 'Khách được gì'}</h3><div class="cac-chon" role="radiogroup" aria-label="Kiểu ưu đãi">${KIEU.map(([v, t]) => html`<label class="the-chon"><input type="radio" name="kieu" value="${v}" ${v === kieu0 ? 'checked' : ''}>${t}</label>`)}</div>
          <div class="luoi ud-muc">${o1('tien', o('Số tiền', oTien('tien', ['gia', 'tien'].includes(c?.kieu) ? c.gia_tri : ''), { bat: true }))}
            ${o1('pt', o('Giảm bao nhiêu %', html`<input name="phan_tram" type="number" inputmode="numeric" min="1" max="100" step="1" value="${c?.kieu === 'pt' ? c.gia_tri : ''}">`, { bat: true }))}
            ${o1('toi-da', o('Giảm tối đa', oTien('toi_da', c?.toi_da || ''), { goi: 'Để trống là không giới hạn' }))}</div>${laCombo ? '' : html`<div data-khu-mon hidden></div>`}</section>
        ${laCombo ? '' : html`<section><h3>Điều kiện</h3><div class="luoi">${o('Đơn từ', oTien('tu_tien', c?.tu_tien || ''), { goi: 'Để trống là mọi đơn' })}${o('Mua từ mấy món', html`<input name="tu_mon" type="number" inputmode="numeric" min="0" max="1000" step="1" value="${c?.tu_mon || ''}">`, { goi: 'Để trống là không cần' })}
            ${o('Khách', chon('khach', [['', 'Mọi khách'], ['moi', 'Khách mới, chưa mua lần nào'], ['cu', 'Khách cũ, đã từng mua']], c?.khach || ''), { ca: true })}</div>
          <details class="ud-ma" ${c?.ma.length ? 'open' : ''}><summary>Chỉ áp dụng cho một số mã</summary><p class="mo">Không chọn mã nào là áp dụng cho mọi sản phẩm</p><div data-khu-ma></div></details>
          <label class="cong-tac"><span>Cộng thêm với combo<small class="mo sp-ghi">Tắt thì đơn chỉ được một ưu đãi, máy chọn mức lợi hơn</small></span><input type="checkbox" role="switch" name="cong" ${c?.cong ? 'checked' : ''}></label></section>`}
        <section><h3>Thời gian</h3><div class="luoi ud-ngay">${o('Từ ngày', oNgay('tu', c?.tu))}${o('Đến hết ngày', oNgay('den', c?.den), { goi: 'Để trống là chạy mãi' })}</div>
          <label class="cong-tac"><span>Đang bật</span><input type="checkbox" role="switch" name="bat" ${!c || c.bat ? 'checked' : ''}></label></section>
        <p class="nhac ud-tom" role="status" data-tom></p>`,
      mo: dlg => {
        form = $('form', dlg); goc = '';
        mon = chonMon($('[data-khu-mon]', dlg), kho, (c?.mon || []).map(m => [m.ma, m.so_luong]), true, xem);
        if (!laCombo) ma = chonMon($('[data-khu-ma]', dlg), kho, (c?.ma || []).map(m => [m, 1]), false, xem);
        mon.lai(); ma?.lai();
        goc = JSON.stringify(doc()); xem();
        for (const ev of ['input', 'change']) form.addEventListener(ev, xem);
      },
      luu: async (_, dlg) => {
        const d1 = doc(), sai = (k, loi) => { $(k, dlg)?.focus(); throw new Error(loi); };
        if (!d1.ten) sai('[name=ten]', 'Nhập tên');
        if (laCombo && d1.dong.reduce((a, m) => a + m.so_luong, 0) < 2) throw new Error('Combo cần ít nhất 2 món');
        if (d1.kieu === 'pt' && !(d1.gia_tri >= 1 && d1.gia_tri <= 100 && Number.isInteger(d1.gia_tri))) sai('[name=phan_tram]', 'Phần trăm giảm từ 1 đến 100');
        if (['gia', 'tien'].includes(d1.kieu) && d1.gia_tri < 1000) sai('[name=tien]', 'Nhập số tiền, ít nhất 1.000đ');
        if (d1.kieu === 'tang' && !d1.dong.length) throw new Error('Chọn sản phẩm tặng');
        if (d1.tu && d1.den && d1.den < d1.tu) sai('[name=den]', 'Ngày kết thúc phải sau ngày bắt đầu');
        await api.post('/api/uu_dai/luu', c ? { ...d1, id: c.id } : { ...d1, loai });
        await xong();
        App.toast(c ? 'Đã lưu. Đơn đã lên trước đó giữ nguyên giá' : 'Đã tạo');
      },
    });
    giuHop(d, () => JSON.stringify(doc()) !== goc, 'Bỏ thay đổi?', 'Nội dung vừa sửa chưa được lưu.');
  }
})();
