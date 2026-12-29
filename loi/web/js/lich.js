'use strict';
/* Lịch chăm sóc: trên cùng là ba ô quá hạn, hôm nay, 7 ngày tới. Dưới là lịch theo ngày (dải 7 ngày và danh sách), theo tuần (bảng 7 cột), theo tháng (lưới và danh sách bên cạnh).
   Các hộp xử lý, dời, thêm việc ở lich-hop.js */
(() => {
  const LOAI = [['follow', 'Follow'], ['cskh', 'Chăm sóc'], ['goi', 'Gọi'], ['khac', 'Khác']];
  const KIEU = [['ngay', 'Ngày'], ['tuan', 'Tuần'], ['thang', 'Tháng']];
  const THU = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật'];
  const PHIM = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 };
  const TRONG = { follow: 0, cskh: 0, goi: 0, khac: 0, tong: 0 }, TOI_DA = 300; /* bằng TOI_DA ở api_lich.py */

  const thuMay = s => { const [y, m, d] = s.split('-').map(Number); return (new Date(y, m - 1, d).getDay() + 6) % 7; };
  /* Cùng ngày ở tháng khác; tháng ngắn thì lấy ngày cuối tháng */
  const congThang = (s, n) => {
    const [y, m, d] = s.split('-').map(Number), t = new Date(y, m - 1 + n, 1);
    const cuoi = new Date(t.getFullYear(), t.getMonth() + 1, 0).getDate();
    return congNgay(`${t.getFullYear()}-${t.getMonth() + 1}-1`, Math.min(d, cuoi) - 1);
  };
  const dauTuan = s => congNgay(s, -thuMay(s));
  const thuGon = i => i < 6 ? 'T' + (i + 2) : 'CN';
  const dt = matchMedia('(max-width: 860px)');

  /* Giữ ngày, bộ lọc, việc đang chọn khi màn hình được vẽ lại sau khi lưu.
     xem: ngay | tuan | thang. muc: '' | qua (mọi việc quá hạn) | toi (7 ngày tới), mở thay cho danh sách của một ngày. chon: null hoặc các mã việc đang chọn */
  let st = null;

  App.page('lich', {
    ten: 'Lịch chăm sóc', icon: 'lich',
    async render(el) {
      if (!st || App.hien !== 'lich' || st.me !== App.me.id) st = { me: App.me.id, ngay: homNay(), loai: '', owner: '', muc: '', trang: 1, chon: null, xem: nho.lay('lich-xem') || (dt.matches ? 'ngay' : 'tuan') };
      const L = App.Lich, { loaiCua, tenMoc, gioChu } = L, ghi = App.co('ghi'), het = App.co('xem_het');
      let so = {}, han = { qua: TRONG, nay: TRONG, toi: TRONG }, bang = {}, viec = [], tong = 0, luotLuoi = 0, luotNgay = 0, dangTai = '', keo = null; // dangTai: khoảng của lượt tải lưới gần nhất
      const loc = () => ({ owner: het ? st.owner : '' });
      const kieu = () => st.muc && st.xem === 'tuan' ? 'ngay' : st.xem; /* đang mở một mục thì bảng tuần nhường chỗ cho danh sách */
      /* Các ngày đang hiện: trọn tuần, tháng thì kèm mấy ngày của tháng bên cạnh cho đủ hàng */
      const khoang = () => {
        if (st.xem !== 'thang') { const d = dauTuan(st.ngay); return [d, congNgay(d, 6)]; }
        const t = st.ngay.slice(0, 7), [y, m] = t.split('-').map(Number), cuoi = `${t}-${new Date(y, m, 0).getDate()}`;
        return [dauTuan(t + '-01'), congNgay(cuoi, 6 - thuMay(cuoi))];
      };
      /* Khoảng ngày của danh sách đang mở */
      const khoangDS = () => { const nay = homNay(); return st.muc === 'qua' ? { den: congNgay(nay, -1) } : st.muc === 'toi' ? { tu: congNgay(nay, 1), den: congNgay(nay, 7) } : { tu: st.ngay, den: st.ngay }; };

      ve(el, html`<div class="dau"><h1>Lịch chăm sóc</h1>${het ? chon('owner', dsSale(st.owner), maSale(st.owner), { rong: 'Tất cả nhân viên', nhan: 'Nhân viên' }) : ''}
          ${ghi ? html`<button type="button" class="nut chinh lich-nut-them" data-them aria-label="Thêm việc">${icon('them')}<span>Thêm việc</span></button>` : ''}</div>
        <div data-host-han></div>
        <div class="lich-dieu-khien"><div class="lich-thanh"><button type="button" class="nut-icon" data-buoc="-1" title="Trước" aria-label="Trước">${icon('trai')}</button><h2 aria-live="polite"></h2><button type="button" class="nut-icon" data-buoc="1" title="Sau" aria-label="Sau">${icon('phai')}</button>
            <button type="button" class="nut be" data-nay>Hôm nay</button></div>
          <div class="lich-loc" role="group" aria-label="Loại việc"></div>
          <div class="tab lich-kieu" role="group" aria-label="Xem theo">${KIEU.map(([k, t]) => html`<button type="button" data-xem="${k}">${t}</button>`)}</div></div>
        <div class="lich-khung"><section class="khoi lich-trai" aria-label="Lịch"><div data-loi-luoi hidden></div><div data-luoi></div></section>
          <section class="khoi lich-phai" aria-label="Danh sách việc"><header><div class="lich-dau-ngay"></div><div class="lich-dau-nut"></div></header><div class="lich-ds"></div></section></div>
        <div class="lich-chon" role="region" aria-label="Việc đang chọn" hidden></div>
        <button type="button" class="nut phu be lich-giai" data-giai>Lịch tự đặt theo mốc nào?</button>`);
      const khung = $('.lich-khung', el), luoi = $('[data-luoi]', el), dau = $('.lich-dau-ngay', el), dauNut = $('.lich-dau-nut', el), khungDS = $('.lich-ds', el), loiLuoi = $('[data-loi-luoi]', el), oChon = $('.lich-chon', el);
      const oNgay_ = d => $(`[data-ngay="${d}"]`, luoi);
      const gop = x => { const ds = LOAI.filter(([k]) => x?.[k] && (!st.loai || st.loai === k)).map(([k, t]) => [k, t, x[k]]); return { ds, tong: ds.reduce((a, v) => a + v[2], 0) }; };
      const khoa = () => kieu() + khoang().join('') + '|' + loc().owner; // đổi người cũng là lưới khác

      /* ---- Ba ô theo hạn, dải loại việc ---- */
      const veHan = () => {
        const n = k => gop(han[k]).tong, nay = homNay(), o_ = document.activeElement?.closest('[data-muc]')?.dataset.muc, host = $('[data-host-han]', el);
        ve(host, Tam.nhom({ thuoc: 'data-muc', dang: st.muc || (st.ngay === nay && st.xem !== 'tuan' ? 'nay' : '-'), nhan: 'Xem việc theo hạn', ds: [
          { khoa: 'qua', ten: 'Quá hạn', icon: 'canh', mau: n('qua') ? 'do' : 'xam', so: n('qua'), phu: n('qua') ? 'Xử lý trước' : 'Không trễ việc nào' },
          { khoa: 'nay', ten: 'Hôm nay', icon: 'viec', mau: 'xanh', so: n('nay'), phu: thuNgay(nay).replace(/\/\d{4}$/, '') },
          { khoa: 'toi', ten: '7 ngày tới', icon: 'lich', mau: 'cam', so: n('toi'), phu: `Tới ${fmt.ngayNgan(congNgay(nay, 7))}` }] }));
        if (o_ != null) $(`[data-muc="${o_}"]`, host)?.focus({ preventScroll: true });
      };
      /* Số trên từng loại là số của phần đang xem: mục đang mở, một ngày, một tuần, hoặc trọn tháng */
      const veLoai = () => {
        const t = st.ngay.slice(0, 7), host = $('.lich-loc', el), o_ = document.activeElement?.closest('[data-loai]')?.dataset.loai;
        const cac = st.muc ? [han[st.muc]] : st.xem === 'ngay' ? [so[st.ngay] || TRONG] : Object.entries(so).filter(([d]) => st.xem === 'tuan' || d.slice(0, 7) === t).map(x => x[1]);
        const n = k => cac.reduce((a, x) => a + x[k], 0);
        ve(host, [['', 'Tất cả'], ...LOAI].map(([k, ten]) => html`<button type="button" data-loai="${k}" class="${k ? 'lich-' + k : ''}" aria-pressed="${String(k === st.loai)}" title="${k === 'khac' ? 'Giao hàng, sự cố và việc tự thêm' : ''}">${k ? html`<i class="lich-cham"></i>` : ''}${ten}<b class="so">${fmt.so(n(k || 'tong'))}</b></button>`));
        if (o_ != null) $(`[data-loai="${o_}"]`, host)?.focus({ preventScroll: true });
      };

      /* ---- Lịch ---- */
      const veThe = v => {
        const tre_ = v.due < homNay();
        return html`<button type="button" class="lich-the lich-${loaiCua(v)} ${tre_ ? 'tre' : ''}" data-viec="${v.id}" title="${tenMoc(v)}" ${ghi && v.kind !== 'su_co' && !dt.matches ? html`draggable="true"` : ''}>
          <span class="lich-the-ten"><i class="lich-cham"></i><b class="cat ten-nguoi">${v.name}</b></span><small>${v.gio ? html`<b class="so">${gioChu(v.gio)}</b> ` : ''}${v.title}</small>${het && !st.owner ? html`<small class="mo cat">${v.owner_name ? html`<span class="ten-nguoi">${v.owner_name}</span>` : 'Chưa giao'}</small>` : ''}</button>`;
      };
      const veSo = () => {
        const cac = $$('[data-ngay]', luoi), max = Math.max(1, ...cac.map(b => gop(so[b.dataset.ngay]).tong)), nay = homNay(), tuan = kieu() === 'tuan';
        for (const b of cac) {
          const d = b.dataset.ngay, { ds, tong } = gop(so[d]), tre_ = tong && d < nay;
          b.classList.toggle('tre', !!tre_);
          ve(b, html`${kieu() === 'thang' ? '' : html`<span class="lich-thu">${thuGon(thuMay(d))}</span>`}<span class="lich-so"><b>${+d.slice(8)}</b>${tong ? html`<small>${tong}</small>` : ''}</span>
            <span class="lich-vach" ${tong ? html`style="width:${Math.max(14, tong / max * 100).toFixed(0)}%"` : ''}>${ds.map(([k, , n]) => html`<i class="lich-${k}" style="flex:${n}"></i>`)}</span>`);
          const chiTiet = ds.map(([, t, n]) => `${t} ${n}`).join(', ');
          b.title = chiTiet;
          b.setAttribute('aria-label', `${THU[thuMay(d)]} ${fmt.ngay(d)}, ${tong ? `${tong} việc${tre_ ? ' quá hạn' : ''}: ${chiTiet}` : 'không có việc'}${tuan ? '. Mở ngày này' : ''}`);
          if (!tuan) continue;
          const cot = b.closest('[data-cot]'), ds_ = bang[d] || [];
          cot.classList.toggle('rong', !tong);
          ve($('.lich-cot-ds', cot), html`${ds_.map(veThe)}${tong > ds_.length ? html`<button type="button" class="nut phu be lich-con" data-mo-ngay="${d}">Xem đủ ${fmt.so(tong)} việc</button>` : ''}`);
        }
        veHan(); veLoai();
      };
      const danhDau = () => {
        $$('[data-ngay]', luoi).forEach(b => { const c = b.dataset.ngay === st.ngay; if (kieu() !== 'tuan') { b.setAttribute('aria-selected', c && !st.muc); b.tabIndex = c ? 0 : -1; } });
        $$('[data-xem]', el).forEach(b => b.setAttribute('aria-pressed', String(!st.muc && b.dataset.xem === st.xem)));
        $('[data-nay]', el).disabled = !st.muc && st.ngay === homNay();
        veHan(); veLoai();
      };
      const veLuoi = () => {
        const [tu, den] = khoang(), n = soNgay(tu, den) + 1, nay = homNay(), t = st.ngay.slice(0, 7), k = kieu();
        const o1 = (d, vai) => html`<button type="button" class="lich-ngay ${st.xem === 'thang' && d.slice(0, 7) !== t ? 'ngoai' : ''} ${d < nay ? 'qua' : ''}" ${vai ? html`role="gridcell"` : ''} data-ngay="${d}" ${d === nay ? html`aria-current="date"` : ''}></button>`;
        khung.className = 'lich-khung lich-k-' + k;
        if (k === 'tuan') { luoi.removeAttribute('role'); luoi.removeAttribute('aria-label'); } else { luoi.setAttribute('role', 'grid'); luoi.setAttribute('aria-label', 'Chọn ngày'); }
        ve(luoi, k === 'tuan' ? html`<div class="lich-bang">${Array.from({ length: 7 }, (_, i) => { const d = congNgay(tu, i); return html`<div class="lich-cot ${d === nay ? 'nay' : d < nay ? 'qua' : ''}" data-cot="${d}">${o1(d)}<div class="lich-cot-ds"></div></div>`; })}</div>`
          : html`${k === 'thang' ? html`<div class="lich-tuan" role="row">${THU.map((x, i) => html`<span class="lich-thu" role="columnheader" aria-label="${x}">${thuGon(i)}</span>`)}</div>` : ''}
          ${Array.from({ length: n / 7 }, (_, w) => html`<div class="lich-tuan" role="row">${Array.from({ length: 7 }, (_, i) => o1(congNgay(tu, w * 7 + i), true))}</div>`)}`);
        luoi.dataset.khoang = khoa();
        veSo(); danhDau();
      };
      const veTen = () => {
        const [tu, den] = khoang(), t = st.ngay.slice(0, 7);
        $('.lich-thanh h2', el).textContent = st.xem === 'thang' ? `Tháng ${+t.slice(5)}/${t.slice(0, 4)}` : st.xem === 'ngay' ? `${thuGon(thuMay(st.ngay))}, ${fmt.ngayNgan(st.ngay)}` : `${fmt.ngayNgan(tu)} – ${fmt.ngayNgan(den)}`;
      };

      /* ---- Danh sách việc ---- */
      const veDong = v => {
        const k = loaiCua(v), lam = ghi && !['giao', 'su_co'].includes(v.kind), doi = ghi && v.kind !== 'su_co', chon_ = st.chon?.has(v.id), goi = { ten: v.name, id: v.customer_id, viec: ['giao', 'su_co'].includes(v.kind) ? 0 : v.id, dnc: v.dnc }, ten = html`<button type="button" class="lich-ten cat" data-mo>${v.name}</button>`;
        return html`<article class="lich-viec lich-${k} ${chon_ ? 'da-chon' : ''}" data-viec="${v.id}" ${doi && !st.chon && !dt.matches ? html`draggable="true"` : ''}>
          ${st.chon ? html`<input type="checkbox" class="lich-o-chon" ${chon_ ? 'checked' : ''} aria-label="Chọn việc của ${v.name}">` : ''}${ddKhach(v)}<div class="lich-tin"><div class="lich-ai">${st.chon ? ten : tenGoi(ten, v.phone, goi)}${v.muc ? html`<span class="tt ${{ 'Nặng': 'xau', 'Vừa': 'chu-y' }[v.muc] || ''}">Mức ${v.muc.toLowerCase()}</span>` : ''}<span class="so mo lich-sdt">${soMang(v.phone, st.chon ? null : goi)}</span></div>
            <p class="cat" title="${tenMoc(v)}${v.so_lan_doi >= 2 ? `, đã dời ${v.so_lan_doi} lần` : ''}"><i class="lich-cham"></i>${v.gio ? html`<b class="so">${gioChu(v.gio)}</b> ` : ''}${v.title}<span class="mo">${v.so_lan_doi >= 2 ? ` · dời ${v.so_lan_doi} lần` : ''}</span></p>
            ${het && !st.owner ? html`<p class="mo lich-nv">${ddNV(v.owner_id)}<span class="${v.owner_name ? 'ten-nguoi' : ''} cat">${v.owner_name || 'Chưa giao'}</span></p>` : ''}</div>
          ${st.chon ? '' : html`${doi ? html`<button type="button" class="nut be lich-nut-pc" data-doi>Dời ngày</button>` : ''}${lam ? html`<button type="button" class="nut be lich-nut-pc" data-ghi title="Ghi kết quả rồi xong việc">Xong</button>` : ''}`}</article>`;
      };
      const veDau = n => {
        const d = st.ngay, nay = homNay(), chu = n == null ? '' : `${fmt.so(n)} việc`;
        ve(dau, st.muc ? html`<h2>${st.muc === 'qua' ? 'Việc quá hạn' : 'Việc 7 ngày tới'}</h2><span class="so mo" aria-live="polite">${chu}</span>`
          : html`<h2>${THU[thuMay(d)]}, ${fmt.ngayNgan(d)}</h2><span class="tt ${d < nay ? (n ? 'xau' : '') : d === nay ? 'dang' : 'moi'}">${d < nay && !n ? 'Đã qua' : hanChu(d)}</span><span class="so mo" aria-live="polite">${chu}</span>`);
        ve(dauNut, !ghi || !n ? '' : html`${st.muc === 'qua' && n > 1 && !st.chon ? html`<button type="button" class="nut be" data-rai title="Chia việc quá hạn ra mấy ngày tới cho kịp làm">Rải đều</button>` : ''}<button type="button" class="nut be" data-chon-nhieu aria-pressed="${String(!!st.chon)}">${st.chon ? 'Thôi chọn' : 'Chọn nhiều'}</button>`);
      };
      /* Đọc theo buổi; mục quá hạn, 7 ngày tới thì theo ngày. Cả trang chung một buổi thì không cần tên nhóm */
      const buoi = v => st.muc ? `${thuNgay(v.due).replace(/\/\d{4}$/, '')}, ${st.muc === 'qua' ? `trễ ${soNgay(v.due, homNay())} ngày` : hanChu(v.due).toLowerCase()}` : !v.gio ? 'Không hẹn giờ' : v.gio < '12' ? 'Buổi sáng' : v.gio < '18' ? 'Buổi chiều' : 'Buổi tối';
      const theoBuoi = ds => {
        const ten = ds.map(buoi), can = st.muc || new Set(ten).size > 1;
        return ds.map((v, i) => html`${can && ten[i] !== ten[i - 1] ? html`<h3 class="lich-buoi ${st.muc === 'qua' ? 'qua-han' : ''}">${ten[i]}</h3>` : ''}${veDong(v)}`);
      };
      const veChon = () => {
        const n = st.chon?.size;
        oChon.hidden = !st.chon; el.classList.toggle('lich-dang-chon', !!st.chon);
        if (st.chon) ve(oChon, html`<b aria-live="polite">${n ? `Đã chọn ${fmt.so(n)}` : 'Chạm việc để chọn'}</b><button type="button" class="nut be" data-chon-het>${n && n >= Math.min(tong, TOI_DA) ? 'Bỏ hết' : `Chọn cả ${fmt.so(Math.min(tong, TOI_DA))}`}</button><button type="button" class="nut be chinh" data-doi-chon ${n ? '' : 'disabled'}>Dời ngày</button><button type="button" class="nut-icon" data-chon-nhieu aria-label="Thôi chọn">${icon('dong')}</button>`);
      };
      const veDS = () => {
        const con = st.loai && (st.muc ? han[st.muc] : so[st.ngay])?.tong;
        if (!tong) st.chon = null;
        veDau(tong); veChon();
        ve(khungDS, tong ? html`${phanTrang({ tong, trang: st.trang, moi: soDong() })}${theoBuoi(viec)}`
          : trong(st.muc === 'qua' ? 'Không còn việc quá hạn' : st.muc ? '7 ngày tới chưa có lịch' : 'Không có việc nào', con ? 'Còn việc thuộc loại khác, chọn Tất cả để xem.' : '', !con && ghi && !st.muc && st.ngay >= homNay() ? html`<button type="button" class="nut" data-them>Thêm việc cho ngày này</button>` : ''));
      };

      /* Số liệu về rồi mới vẽ, lưới và danh sách cũ đứng yên trong lúc chờ nên không nháy */
      const taiLuoi = async () => {
        const l = ++luotLuoi, [tu, den] = khoang(), tuan = kieu() === 'tuan'; dangTai = khoa();
        let loi = null, d = null, b = null;
        veTen();
        try { [d, b] = await App.nap(luoi, () => Promise.all([api.get('/api/viec/thang', { tu, den, ...loc() }), tuan && api.get('/api/viec/tuan', { tu, ...loc(), loai: st.loai, moi: dt.matches ? 4 : 8 })])); } catch (e) { loi = e; }
        if (l !== luotLuoi) return;
        const moi = luoi.dataset.khoang !== khoa();
        if (d) { so = d.ngay; han = { qua: d.qua_han, nay: d.hom_nay, toi: d.sap_toi }; bang = b?.ngay || {}; } else if (moi) { so = {}; bang = {}; }
        loiLuoi.hidden = !loi;
        if (loi) ve(loiLuoi, html`<p class="qua-han">Chưa tải được số việc. ${loi.message} <button type="button" class="nut phu be" data-lai>Thử lại</button></p>`);
        if (moi) veLuoi(); else { veSo(); danhDau(); }
      };
      const taiNgay = async () => {
        const l = ++luotNgay;
        if (kieu() === 'tuan') { st.chon = null; return veChon(); } /* bảng tuần không có danh sách */
        try {
          const r = await App.nap(khungDS, () => api.get('/api/viec', { ...khoangDS(), ...loc(), loai: st.loai, trang: st.trang, moi_trang: soDong() }));
          if (l !== luotNgay) return;
          viec = r.ds; tong = r.tong; st.trang = r.trang; veDS();
        } catch (e) {
          if (l !== luotNgay) return;
          viec = []; tong = 0; st.chon = null; veDau(); veChon(); ve(khungDS, trong('Chưa tải được việc', e.message, html`<button type="button" class="nut" data-lai>Thử lại</button>`));
        }
      };
      const taiNgayCham = tre(taiNgay, 120); /* giữ phím mũi tên không gọi máy chủ liên tục */

      const chonNgay = async (d, { tieu = false, cham = false } = {}) => {
        const doi = d !== st.ngay || st.muc;
        st.ngay = d; st.muc = '';
        if (doi) { st.trang = 1; st.chon = null; luotNgay++; cham ? taiNgayCham() : taiNgay(); }
        if (luoi.dataset.khoang !== khoa()) await taiLuoi(); else { if (dangTai !== khoa()) luotLuoi++; veTen(); danhDau(); } /* lượt đang tải đúng lưới này thì để nó về, bỏ đi là số cũ nằm lại */
        if (tieu && st.ngay === d) oNgay_(d)?.focus({ preventScroll: true });
      };
      const buoc = n => chonNgay(st.xem === 'ngay' ? congNgay(st.ngay, n) : st.xem === 'tuan' ? congNgay(st.ngay, 7 * n) : congThang(st.ngay, n));
      /* Đổi kiểu xem, mở mục, đổi bộ lọc: lịch và danh sách cùng tải lại */
      const di = them => { Object.assign(st, { trang: 1, chon: null }, them); return Promise.all([taiLuoi(), taiNgay()]); };
      const moNgay = d => di({ xem: 'ngay', ngay: d, muc: '' });
      const taiLai = async () => {
        App.demViec();
        await Promise.all([taiLuoi(), taiNgay()]);
        /* Dòng vừa bấm đã mất thì đưa bàn phím về ngày đang chọn */
        if (document.activeElement === document.body) oNgay_(st.ngay)?.focus({ preventScroll: true });
      };

      on(luoi, 'click', '[data-ngay]', b => kieu() === 'tuan' ? moNgay(b.dataset.ngay) : chonNgay(b.dataset.ngay, { tieu: true }));
      on(luoi, 'click', '[data-mo-ngay]', b => { moNgay(b.dataset.moNgay); scrollTo(0, 0); });
      on(luoi, 'keydown', '[data-ngay]', (b, e) => {
        if (e.ctrlKey || e.altKey || e.metaKey || kieu() === 'tuan') return;
        const d = st.ngay; /* không lấy từ ô: lưới tháng mới có thể chưa kịp hiện */
        const den = PHIM[e.key] ? congNgay(d, PHIM[e.key]) : e.key === 'PageUp' ? congThang(d, -1) : e.key === 'PageDown' ? congThang(d, 1)
          : e.key === 'Home' ? congNgay(d, -thuMay(d)) : e.key === 'End' ? congNgay(d, 6 - thuMay(d)) : '';
        if (den) { e.preventDefault(); chonNgay(den, { tieu: true, cham: true }); }
      });
      on(el, 'click', '[data-buoc]', b => buoc(+b.dataset.buoc));
      on(el, 'click', '[data-nay]', () => chonNgay(homNay()));
      on(el, 'click', '[data-xem]', b => { nho.dat('lich-xem', b.dataset.xem); di({ xem: b.dataset.xem, muc: '' }); });
      on(el, 'click', '[data-muc]', b => {
        const m = b.dataset.muc;
        if (m === 'nay') return st.xem === 'thang' ? chonNgay(homNay()) : moNgay(homNay());
        di({ muc: st.muc === m ? '' : m });
        if (dt.matches && st.xem === 'thang') $('.lich-phai', el).scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
      on(el, 'click', '[data-giai]', L.giaiThich);
      on(el, 'click', '[data-loai]', b => di({ loai: b.dataset.loai }));
      on(el, 'change', '[name=owner]', s => di({ owner: s.value }));
      on(el, 'click', '[data-lai]', taiLai);
      on(el, 'click', '[data-them]', () => App.themViec(st.ngay, d => { Object.assign(st, { ngay: d, muc: '', trang: 1 }); taiLai(); }));

      /* Điện thoại: vuốt ngang trên lịch hoặc danh sách để sang ngày, tuần, tháng khác */
      let cham = null;
      for (const o_ of [luoi, khungDS]) {
        o_.addEventListener('touchstart', e => { cham = e.touches.length === 1 ? e.touches[0] : null; }, { passive: true });
        o_.addEventListener('touchend', e => {
          if (!cham || (o_ === khungDS && (st.muc || st.chon || st.xem === 'thang'))) return;
          const x = e.changedTouches[0].clientX - cham.clientX, y = e.changedTouches[0].clientY - cham.clientY;
          if (Math.abs(x) > 60 && Math.abs(x) > 2 * Math.abs(y)) buoc(x < 0 ? 1 : -1);
        }, { passive: true });
      }

      /* ---- Xử lý một việc ---- */
      const cua = b => { const id = +b.closest('[data-viec]').dataset.viec; return (kieu() === 'tuan' ? Object.values(bang).flat() : viec).find(v => v.id === id); };
      on(luoi, 'click', '[data-viec]', b => L.moViec(cua(b), taiLai));
      on(khungDS, 'click', '.phan-trang [data-trang]', async b => { st.trang = +b.dataset.trang; await taiNgay(); $('.lich-phai', el).scrollIntoView({ block: 'nearest' }); $('.lich-ten', khungDS)?.focus({ preventScroll: true }); });
      on(khungDS, 'change', '[name=moi]', () => { st.trang = 1; taiNgay(); });
      on(khungDS, 'click', '[data-viec]', (d, e) => {
        if (st.chon) {
          const id = +d.dataset.viec, bo = st.chon.has(id);
          if (!bo && st.chon.size >= TOI_DA) { $('.lich-o-chon', d).checked = false; return App.toast(`Mỗi lượt tối đa ${TOI_DA} việc`, 'loi'); }
          bo ? st.chon.delete(id) : st.chon.add(id);
          d.classList.toggle('da-chon', !bo); $('.lich-o-chon', d).checked = !bo;
          return veChon();
        }
        if (!e.target.closest('a, button:not([data-mo])') && !String(getSelection())) L.moViec(cua(d), taiLai);
      });
      on(khungDS, 'click', '[data-ghi]', b => L.ghiKQ(cua(b), taiLai));
      on(khungDS, 'click', '[data-doi]', b => App.doiLich(cua(b), taiLai));

      /* ---- Dời nhiều việc ---- */
      const layHet = async () => { const r = await api.get('/api/viec/ma', { ...khoangDS(), ...loc(), loai: st.loai }); if (r.tong > r.ids.length) App.toast(`Mỗi lượt tối đa ${TOI_DA} việc, lấy ${TOI_DA} việc cũ nhất`); return r.ids; };
      const doiXong = () => { st.chon = null; taiLai(); };
      on(el, 'click', '[data-chon-nhieu]', () => { st.chon = st.chon ? null : new Set(); veDS(); });
      on(el, 'click', '[data-chon-het]', b => App.lam(b, async () => { st.chon = new Set(st.chon.size >= Math.min(tong, TOI_DA) ? [] : await layHet()); veDS(); }));
      on(el, 'click', '[data-doi-chon]', () => L.doiLoat([...st.chon], { ...loc(), xong: doiXong }));
      on(el, 'click', '[data-rai]', b => App.lam(b, async () => L.doiLoat(await layHet(), { ...loc(), rai: true, xong: doiXong })));

      /* Kéo một việc thả vào ngày khác, cách phụ của nút Dời ngày; giờ hẹn giữ nguyên */
      const oTha = e => { const b = e.target.closest?.('[data-cot], [data-ngay]'), d = b?.dataset.cot || b?.dataset.ngay; return b && d >= homNay() && d !== keo.due ? b : null; };
      const sang = b => { $$('.nhan-tha', luoi).forEach(x => x !== b && x.classList.remove('nhan-tha')); b?.classList.add('nhan-tha'); };
      on(khung, 'dragstart', '[data-viec]', (d, e) => { keo = cua(d); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', keo.name); setTimeout(() => { if (keo) { d.classList.add('nhac-len'); luoi.classList.add('dang-keo'); } }); });
      khung.addEventListener('dragend', () => { keo = null; sang(null); luoi.classList.remove('dang-keo'); $('.nhac-len', khung)?.classList.remove('nhac-len'); });
      luoi.addEventListener('dragover', e => { if (!keo) return; const b = oTha(e); if (b) e.preventDefault(); sang(b); });
      luoi.addEventListener('dragleave', e => { if (!luoi.contains(e.relatedTarget)) sang(null); });
      luoi.addEventListener('drop', e => {
        const v = keo, b = v && oTha(e);
        if (!b) return;
        e.preventDefault();
        const due = b.dataset.cot || b.dataset.ngay;
        if (v.gio && due === homNay() && v.gio < new Date().toTimeString().slice(0, 5)) return App.toast(`${gioChu(v.gio)} hôm nay đã qua. Dùng Dời ngày để chọn giờ khác`, 'loi');
        App.lam(null, async () => { await api.post('/api/viec/doi', { id: v.id, due }); await taiLai(); }, `Đã dời ${v.name} sang ${fmt.ngay(due)}`);
      });

      await Promise.all([taiLuoi(), taiNgay()]);
    },
  });
})();
