'use strict';
/* Lịch chăm sóc: lịch tháng hoặc tuần, bên cạnh (điện thoại: bên dưới) là việc của ngày đang chọn */
(() => {
  const LOAI = [['follow', 'Follow', 'chat', 'vang'], ['cskh', 'Chăm sóc', 'tim_yeu', 'ngoc'], ['goi', 'Gọi', 'goi', 'xanh'], ['khac', 'Khác', 'hop', 'tim']];
  const THU = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật'];
  const PHIM = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 };

  const thuMay = s => { const [y, m, d] = s.split('-').map(Number); return (new Date(y, m - 1, d).getDay() + 6) % 7; };
  /* Cùng ngày ở tháng khác; tháng ngắn thì lấy ngày cuối tháng */
  const congThang = (s, n) => {
    const [y, m, d] = s.split('-').map(Number), t = new Date(y, m - 1 + n, 1);
    const cuoi = new Date(t.getFullYear(), t.getMonth() + 1, 0).getDate();
    return congNgay(`${t.getFullYear()}-${t.getMonth() + 1}-1`, Math.min(d, cuoi) - 1);
  };
  /* Giao hàng và sự cố gộp vào "Khác" */
  const loaiCua = v => ['follow', 'cskh', 'goi'].includes(v.kind) ? v.kind : 'khac';
  const tenMoc = v => v.milestone == null ? v.title
    : v.kind === 'follow' ? `Follow ngày ${v.milestone}`
      : v.kind === 'cskh' ? (v.milestone === 0 ? 'Chăm sóc ngày nhận hàng' : `Chăm sóc ngày ${v.milestone} sau nhận hàng`) : v.title;

  const gioChu = g => g.replace(/^0/, '');
  const daDoi = v => v.so_lan_doi >= 2 ? html`<small class="lich-da-doi">Đã dời ${v.so_lan_doi} lần</small>` : '';

  /* Giữ ngày và bộ lọc khi màn hình được vẽ lại sau khi lưu */
  let st = null;

  /* Ô ngày và giờ hẹn kèm nút chọn nhanh, dùng chung cho dời lịch và thêm việc */
  const oHen = (nhan, due, gio = '') => {
    const nay = homNay(), nut = (o_, ds) => html`<div class="lich-nhanh">${ds.map(([t, v, nho]) => html`<button type="button" class="nut" data-dat="${o_}" data-gt="${v}">${t}${nho ? html`<small>${nho}</small>` : ''}</button>`)}</div>`;
    return html`<div class="o lich-hen"><span>${nhan}</span>${nut('due', [['Hôm nay', 0], ['Ngày mai', 1], ['3 ngày nữa', 3], ['1 tuần nữa', 7]].map(([t, n]) => { const d = congNgay(nay, n); return [t, d, fmt.ngayNgan(d)]; }))}${oNgay('due', due, { min: nay, nhan })}</div>
      <div class="o lich-hen"><span>Giờ hẹn (không bắt buộc)</span>${nut('gio', [['Sáng 9:00', '09:00'], ['Chiều 14:00', '14:00'], ['Tối 19:30', '19:30']])}<input type="time" name="gio" value="${gio}" aria-label="Giờ hẹn"></div>`;
  };
  const noiHen = dlg => {
    const sang = () => $$('[data-dat]', dlg).forEach(b => b.setAttribute('aria-pressed', $(`[name=${b.dataset.dat}]`, dlg).value === b.dataset.gt));
    on(dlg, 'click', '[data-dat]', b => {
      const i = $(`[name=${b.dataset.dat}]`, dlg);
      i.value = i.name === 'gio' && i.value === b.dataset.gt ? '' : b.dataset.gt; /* bấm lại giờ đang chọn là bỏ giờ */
      i.dispatchEvent(new Event('input', { bubbles: true }));
    });
    on(dlg, 'input', '[name=due],[name=gio]', sang);
    sang();
  };
  const kiemHen = (d, dlg) => {
    if (!$('[name=gio]', dlg).validity.valid) throw new Error('Giờ hẹn chưa đủ giờ và phút');
    if (!d.due || d.due < homNay()) throw new Error('Chọn ngày từ hôm nay trở đi');
    if (d.gio && d.due === homNay() && d.gio < new Date().toTimeString().slice(0, 5)) throw new Error(`${gioChu(d.gio)} hôm nay đã qua, chọn giờ khác`);
  };

  App.doiLich = (viec, xong) => {
    const mai = congNgay(homNay(), 1), gio = viec.gio || '';
    App.modal({
      tieuDe: 'Dời lịch', huongDan: 'lich.doi', rong: 'nho', nut: 'Dời lịch',
      than: html`<div class="luoi mot"><div><p><b>${viec.name}</b></p><p class="mo">${tenMoc(viec)}, đang hẹn ${gio ? gioChu(gio) + ' ' : ''}${fmt.ngay(viec.due)}</p>${daDoi(viec)}</div>
        ${oHen('Ngày mới', viec.due < mai ? mai : viec.due, gio)}</div>`,
      luu: async (d, dlg) => {
        if (d.due === viec.due && d.gio === gio) throw new Error('Việc đang hẹn đúng lúc này rồi, chọn ngày hoặc giờ khác');
        kiemHen(d, dlg);
        await api.post('/api/viec/doi', { id: viec.id, due: d.due, gio: d.gio });
        App.toast(`Đã dời sang ${d.gio ? gioChu(d.gio) + ' ' : ''}${fmt.ngay(d.due)}`);
        (xong || App.lamMoi)(d.due);
      },
      mo: dlg => { noiHen(dlg); $('[data-dat][aria-pressed=true]', dlg)?.focus(); },
    });
  };

  const themViec = App.themViec = (ngay, xong) => {
    const nay = homNay();
    let khach = null, ds = [], luot = 0;
    App.modal({
      tieuDe: 'Thêm việc', huongDan: 'lich.them', rong: 'nho', nut: 'Thêm việc',
      than: html`<div class="luoi mot">
        <div class="o"><span>Khách</span><div data-khach></div></div>
        ${o('Việc cần làm', html`<input name="title" maxlength="200" placeholder="Ví dụ: Gọi hỏi lại về sản phẩm đã tư vấn">`)}
        ${oHen('Ngày làm', ngay < nay ? nay : ngay)}</div>`,
      luu: async (d, dlg) => {
        if (!khach) throw new Error('Tìm và chọn khách trước');
        if (!d.title) throw new Error('Nhập việc cần làm');
        kiemHen(d, dlg);
        await api.post('/api/viec/them', { customer_id: khach.id, title: d.title, due: d.due, gio: d.gio });
        App.toast('Đã thêm việc');
        xong(d.due);
      },
      mo: dlg => {
        noiHen(dlg);
        const vung = $('[data-khach]', dlg);
        const veTim = doi => {
          khach = null; ds = []; luot++;
          ve(vung, html`<input type="search" data-tim autocomplete="off" aria-label="Tìm khách" placeholder="Tên hoặc số điện thoại"><div class="lich-kq"></div>`);
          if (doi || !camUng()) $('input', vung).focus(); /* vừa mở hộp trên điện thoại thì chưa bật bàn phím */
        };
        const lay = b => {
          khach = ds.find(c => c.id === +b.dataset.lay);
          ve(vung, html`<div class="lich-da-chon"><b>${khach.name}</b><span class="so">${soMang(khach.phone)}</span><button type="button" class="nut phu be" data-doi-khach>Đổi</button></div>`);
          $('[name=title]', dlg).focus();
        };
        const tim = tre(async () => {
          const i = $('[data-tim]', vung), q = i?.value.trim(), l = ++luot;
          if (!i) return;
          const kq = $('.lich-kq', vung);
          if (q.length < 2) return ve(kq, '');
          try {
            const d = await api.get('/api/khach', { q, moi_trang: 8 });
            if (l !== luot) return;
            ds = d.ds;
            ve(kq, ds.length ? ds.map(c => html`<button type="button" data-lay="${c.id}" ${c.dnc ? 'disabled' : ''}><b>${c.name}</b><span class="so">${soMang(c.phone)}</span>${c.dnc ? html`<small>Đã từ chối liên hệ</small>` : ''}</button>`) : html`<p class="mo">Không có khách nào khớp</p>`);
            if (dt.matches) vung.scrollIntoView({ block: 'start' }); /* chừa chỗ cho kết quả phía trên bàn phím */
          } catch (e) { if (l === luot) ve(kq, html`<p class="qua-han">${e.message}</p>`); }
        });
        on(vung, 'input', '[data-tim]', tim);
        on(vung, 'keydown', '[data-tim]', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); $('[data-lay]:not(:disabled)', vung)?.click(); } });
        on(vung, 'click', '[data-lay]', lay);
        on(vung, 'click', '[data-doi-khach]', veTim);
        veTim();
      },
    });
  };

  const giaiThich = () => {
    const ds = (moc, chu) => html`<ul class="lich-moc">${Object.entries(moc).map(([m, ten]) => html`<li><b class="so">${chu(+m)}</b>${ten}</li>`)}</ul>`;
    App.modal({
      tieuDe: 'Lịch tự đặt theo mốc nào', rong: 'nho', than: html`<h3>Khách chưa mua <span class="mo">tính từ lần tư vấn đầu</span></h3>${ds(App.meta.moc_follow, m => `Ngày ${m}`)}
        <p class="mo">Hết các mốc thì hỏi lại mỗi ${App.meta.quy_trinh.hoi_lai} ngày.</p>
        <h3>Khách đã mua <span class="mo">tính từ ngày nhận hàng</span></h3>${ds(App.meta.moc_cskh, m => m ? `Ngày ${m}` : 'Ngày nhận')}
        <p class="mo">Mời mua lại từ ngày ${App.meta.quy_trinh.mua_lai}. Hết các mốc thì hỏi thăm mỗi ${App.meta.quy_trinh.dinh_ky} ngày.</p>
        <p class="mo">Khách từ chối liên hệ thì lịch dừng. Khách đang có sự cố thì lịch tạm dừng đến khi xử lý xong.</p>${App.co('cd_gia') ? html`<p><a href="#cai-dat?tab=quy-trinh">Sửa quy trình chăm lại</a></p>` : ''}` });
  };

  const TRONG = { follow: 0, cskh: 0, goi: 0, khac: 0, tong: 0 };
  const dt = matchMedia('(max-width: 860px)');
  const dauTuan = s => congNgay(s, -thuMay(s));

  App.page('lich', {
    ten: 'Lịch chăm sóc', icon: 'lich',
    async render(el) {
      /* xem: 'thang' | 'tuan'. qua: đang mở danh sách việc quá hạn thay cho một ngày */
      if (!st || App.hien !== 'lich' || st.me !== App.me.id) st = { me: App.me.id, ngay: homNay(), loai: '', owner: '', qua: false, trang: 1, xem: nho.lay('lich-xem') || (dt.matches ? 'tuan' : 'thang') };
      const ghi = App.co('ghi'), het = App.co('xem_het');
      let so = {}, qua = TRONG, viec = [], tong = 0, luotLuoi = 0, luotNgay = 0, dangTai = '', keo = null; // dangTai: khoảng của lượt tải lưới gần nhất
      const loc = () => ({ owner: het ? st.owner : '' });
      /* Các ngày đang hiện: trọn tuần, tháng thì kèm mấy ngày của tháng bên cạnh cho đủ hàng */
      const khoang = () => {
        if (st.xem === 'tuan') { const d = dauTuan(st.ngay); return [d, congNgay(d, 6)]; }
        const t = st.ngay.slice(0, 7), [y, m] = t.split('-').map(Number), cuoi = `${t}-${new Date(y, m, 0).getDate()}`;
        return [dauTuan(t + '-01'), congNgay(cuoi, 6 - thuMay(cuoi))];
      };

      ve(el, html`<div class="dau"><h1>Lịch chăm sóc</h1>${het ? nvChon('owner', Number(st.owner) || '', { rong: 'Tất cả nhân viên', nhan: 'Nhân viên' }) : ''}</div>
        <div data-host-loai></div>
        <div class="lich-khung"><section class="khoi lich-trai" aria-label="Lịch">
            <div class="lich-thanh"><button type="button" class="nut-icon" data-buoc="-1" title="Trước" aria-label="Trước">${icon('trai')}</button><h2 aria-live="polite"></h2><button type="button" class="nut-icon" data-buoc="1" title="Sau" aria-label="Sau">${icon('phai')}</button>
              <button type="button" class="nut be" data-nay>Hôm nay</button>
              <div class="tab lich-kieu" role="group" aria-label="Kiểu lịch">${[['tuan', 'Tuần'], ['thang', 'Tháng']].map(([k, t]) => html`<button type="button" data-xem="${k}">${t}</button>`)}</div></div>
            <div data-loi-luoi hidden></div><div data-luoi role="grid" aria-label="Chọn ngày"></div></section>
          <section class="khoi lich-phai" aria-label="Danh sách việc"><header><div class="lich-dau-ngay"></div><button type="button" class="nut be lich-qua" data-qua hidden></button>
            ${ghi ? html`<button type="button" class="nut be chinh" data-them aria-label="Thêm việc">${icon('them')}<span>Thêm việc</span></button>` : ''}</header><div class="lich-ds"></div></section></div>
        <button type="button" class="nut phu be lich-giai" data-giai>Lịch tự đặt theo mốc nào?</button>`);
      const luoi = $('[data-luoi]', el), dau = $('.lich-dau-ngay', el), khungDS = $('.lich-ds', el), loiLuoi = $('[data-loi-luoi]', el);
      const oNgay_ = d => $(`[data-ngay="${d}"]`, luoi);
      const gop = x => { const ds = LOAI.filter(([k]) => x?.[k] && (!st.loai || st.loai === k)).map(([k, t]) => [k, t, x[k]]); return { ds, tong: ds.reduce((a, v) => a + v[2], 0) }; };

      const khoa = () => st.xem + khoang().join('') + '|' + loc().owner; // đổi người cũng là lưới khác

      /* ---- Lưới lịch ---- */
      const veSo = () => {
        const cac = $$('[data-ngay]', luoi), max = Math.max(1, ...cac.map(b => gop(so[b.dataset.ngay]).tong)), nay = homNay();
        for (const b of cac) {
          const d = b.dataset.ngay, { ds, tong } = gop(so[d]), tre_ = tong && d < nay;
          b.classList.toggle('tre', !!tre_);
          ve(b, html`<span class="lich-so"><b>${+d.slice(8)}</b>${tong ? html`<small>${tong}</small>` : ''}</span>
            ${st.xem === 'tuan' ? html`<span class="lich-loai">${ds.map(([k, t, n]) => html`<span class="lich-${k}"><i class="lich-cham"></i><span>${k === 'cskh' ? 'CSKH' : t}</span><b>${n}</b></span>`)}</span>` : ''}
            <span class="lich-vach" ${tong ? html`style="width:${Math.max(14, tong / max * 100).toFixed(0)}%"` : ''}>${ds.map(([k, , n]) => html`<i class="lich-${k}" style="flex:${n}"></i>`)}</span>`);
          const chiTiet = ds.map(([, t, n]) => `${t} ${n}`).join(', ');
          b.title = chiTiet;
          b.setAttribute('aria-label', `${THU[thuMay(d)]} ${fmt.ngay(d)}, ${tong ? `${tong} việc${tre_ ? ' quá hạn' : ''}: ${chiTiet}` : 'không có việc'}`);
        }
        veQua(); veTab();
      };
      /* Nút chuyển giữa việc của ngày và mọi việc quá hạn */
      const veQua = () => {
        const q = gop(qua).tong, b = $('[data-qua]', el);
        b.hidden = !q && !st.qua; b.setAttribute('aria-pressed', st.qua); ve(b, st.qua ? 'Xem theo ngày' : html`${icon('canh')}Quá hạn ${dem(q)}`);
      };
      /* Số trên từng loại: cả tháng, cả tuần đang xem (không tính ngày của tháng bên cạnh), hoặc mọi việc quá hạn khi đang mở mục đó */
      const veTab = () => {
        const t = st.ngay.slice(0, 7), cac = st.qua ? [qua] : Object.entries(so).filter(([d]) => st.xem === 'tuan' || d.slice(0, 7) === t).map(x => x[1]);
        const noi = st.qua ? 'mọi ngày quá hạn' : st.xem === 'tuan' ? 'tuần đang xem' : `tháng ${+t.slice(5)}`, host = $('[data-host-loai]', el), o_ = document.activeElement?.closest('[data-loai]')?.dataset.loai;
        const o1 = (khoa, ten, icon, mau) => { const k = khoa || 'tong'; return { khoa, ten, icon, mau, khi: khoa ? '' : noi, so: cac.reduce((a, x) => a + x[k], 0), phu: st.qua ? '' : qua[k] ? `${fmt.so(qua[k])} quá hạn` : khoa ? '' : 'Không trễ việc nào', giai: `${khoa === 'khac' ? 'Giao hàng, sự cố và việc tự thêm, ' : 'Số việc '}${noi}` }; };
        ve(host, Tam.nhom({ thuoc: 'data-loai', dang: st.loai, nhan: 'Loại việc', ds: [o1('', 'Tất cả', 'lich', 'troi'), ...LOAI.map(l => o1(...l))] }));
        if (o_ != null) $(`[data-loai="${o_}"]`, host)?.focus({ preventScroll: true });
      };
      const danhDau = () => {
        $$('[data-ngay]', luoi).forEach(b => { const c = b.dataset.ngay === st.ngay; b.setAttribute('aria-selected', c && !st.qua); b.tabIndex = c ? 0 : -1; });
        veQua();
        $('[data-nay]', el).setAttribute('aria-pressed', st.ngay === homNay() && !st.qua);
        veTab();
      };
      const veLuoi = () => {
        const [tu, den] = khoang(), n = soNgay(tu, den) + 1, nay = homNay(), t = st.ngay.slice(0, 7);
        $('.lich-thanh h2', el).textContent = st.xem === 'thang' ? `Tháng ${+t.slice(5)}/${t.slice(0, 4)}` : `${tu.slice(0, 7) === den.slice(0, 7) ? tu.slice(8) : fmt.ngayNgan(tu)} – ${fmt.ngayNgan(den)}`;
        $$('[data-xem]', el).forEach(b => b.setAttribute('aria-pressed', b.dataset.xem === st.xem));
        ve(luoi, html`<div class="lich-tuan" role="row">${THU.map((x, i) => html`<span class="lich-thu" role="columnheader" aria-label="${x}">${i < 6 ? 'T' + (i + 2) : 'CN'}</span>`)}</div>
          ${Array.from({ length: n / 7 }, (_, w) => html`<div class="lich-tuan" role="row">${Array.from({ length: 7 }, (_, i) => { const d = congNgay(tu, w * 7 + i); return html`<button type="button" class="lich-ngay ${st.xem === 'thang' && d.slice(0, 7) !== t ? 'ngoai' : ''} ${d < nay ? 'qua' : ''}" role="gridcell" data-ngay="${d}" ${d === nay ? html`aria-current="date"` : ''}></button>`; })}</div>`)}`);
        luoi.dataset.khoang = khoa(); luoi.className = 'lich-xem-' + st.xem;
        veSo(); danhDau();
      };

      /* ---- Danh sách việc của ngày, hoặc việc quá hạn ---- */
      const veDong = v => {
        const k = loaiCua(v), rieng = v.kind === 'giao' || v.kind === 'su_co', tre_ = v.due < homNay();
        return html`<article class="lich-viec lich-${k}" data-viec="${v.id}" ${ghi && v.kind !== 'su_co' && !dt.matches ? html`draggable="true"` : ''}>
          ${ddKhach(v)}<div class="lich-tin"><div class="lich-ai"><button type="button" class="lich-ten cat" data-mo>${v.name}</button>${v.muc ? html`<span class="tt ${{ 'Nặng': 'xau', 'Vừa': 'chu-y' }[v.muc] || ''}">Mức ${v.muc.toLowerCase()}</span>` : ''}<span class="so mo lich-sdt">${soMang(v.phone)}</span></div>
            <p class="cat" title="${tenMoc(v)}${v.so_lan_doi >= 2 ? `, đã dời ${v.so_lan_doi} lần` : ''}"><i class="lich-cham"></i>${v.gio ? html`<b class="so">${gioChu(v.gio)}</b> ` : ''}${v.title}<span class="mo">${v.so_lan_doi >= 2 ? ` · dời ${v.so_lan_doi} lần` : ''}</span></p>
            ${het && !st.owner ? html`<p class="mo lich-nv cat">${ddNV(v.owner_id)}${v.owner_name || 'Chưa giao'}</p>` : ''}</div>
          ${v.dnc ? '' : html`<a class="nut-icon lich-goi-nut" href="tel:${v.phone}" data-goi-k="${v.customer_id}" data-goi-v="${v.id}" aria-label="Gọi ${v.name}">${icon('goi')}</a>`}
          ${ghi && !rieng ? html`<button type="button" class="nut be lich-ghi" data-ghi>Ghi kết quả</button>` : ''}
          ${ghi && v.kind !== 'su_co' ? html`<button type="button" class="nut-icon" data-them-lam title="Dời, hủy, việc khác" aria-label="Việc khác với ${v.name}">${icon('ba_cham')}</button>` : ''}</article>`;
      };
      const veDau = n => {
        const d = st.ngay, nay = homNay(), chu = n == null ? '' : `${fmt.so(n)} việc`;
        ve(dau, st.qua ? html`<h2>Việc quá hạn</h2><span class="so mo" aria-live="polite">${chu}</span>`
          : html`<h2>${THU[thuMay(d)]}, ${fmt.ngayNgan(d)}</h2><span class="tt ${d < nay ? (n ? 'xau' : '') : d === nay ? 'dang' : 'moi'}">${d < nay && !n ? 'Đã qua' : hanChu(d)}</span><span class="so mo" aria-live="polite">${chu}</span>`);
      };
      /* Đọc theo buổi; mục quá hạn thì theo ngày. Cả trang chung một buổi thì không cần tên nhóm */
      const buoi = v => st.qua ? `${thuNgay(v.due).replace(/\/\d{4}$/, '')}, trễ ${soNgay(v.due, homNay())} ngày` : !v.gio ? 'Không hẹn giờ' : v.gio < '12' ? 'Buổi sáng' : v.gio < '18' ? 'Buổi chiều' : 'Buổi tối';
      const theoBuoi = ds => {
        const ten = ds.map(buoi), can = st.qua || new Set(ten).size > 1;
        return ds.map((v, i) => html`${can && ten[i] !== ten[i - 1] ? html`<h3 class="lich-buoi ${st.qua ? 'qua-han' : ''}">${ten[i]}</h3>` : ''}${veDong(v)}`);
      };
      const veDS = () => {
        const con = st.loai && (st.qua ? qua : so[st.ngay])?.tong;
        veDau(tong);
        ve(khungDS, tong ? html`${phanTrang({ tong, trang: st.trang, moi: soDong() })}${theoBuoi(viec)}`
          : trong(st.qua ? 'Không còn việc quá hạn' : 'Không có việc nào', con ? 'Còn việc thuộc loại khác, chọn Tất cả để xem.' : '', !con && ghi && !st.qua && st.ngay >= homNay() ? html`<button type="button" class="nut" data-them>Thêm việc cho ngày này</button>` : ''));
      };

      /* Số liệu về rồi mới vẽ, lưới và danh sách cũ đứng yên trong lúc chờ nên không nháy */
      const taiLuoi = async () => {
        const l = ++luotLuoi, [tu, den] = khoang(); dangTai = khoa();
        let loi = null, d = null;
        try { d = await App.nap(luoi, () => api.get('/api/viec/thang', { tu, den, ...loc() })); } catch (e) { loi = e; }
        if (l !== luotLuoi) return;
        const moi = luoi.dataset.khoang !== khoa();
        if (d) { so = d.ngay; qua = d.qua_han; } else if (moi) so = {};
        loiLuoi.hidden = !loi;
        if (loi) ve(loiLuoi, html`<p class="qua-han">Chưa tải được số việc. ${loi.message} <button type="button" class="nut phu be" data-lai>Thử lại</button></p>`);
        if (moi) veLuoi(); else { veSo(); danhDau(); }
      };
      const taiNgay = async () => {
        const l = ++luotNgay, d = st.ngay;
        try {
          const r = await App.nap(khungDS, () => api.get('/api/viec', { ...(st.qua ? { den: congNgay(homNay(), -1) } : { tu: d, den: d }), ...loc(), loai: st.loai, trang: st.trang, moi_trang: soDong() }));
          if (l !== luotNgay) return;
          viec = r.ds; tong = r.tong; st.trang = r.trang; veDS();
        } catch (e) {
          if (l !== luotNgay) return;
          viec = []; tong = 0; veDau(); ve(khungDS, trong('Chưa tải được việc', e.message, html`<button type="button" class="nut" data-lai>Thử lại</button>`));
        }
      };
      const taiNgayCham = tre(taiNgay, 120); /* giữ phím mũi tên không gọi máy chủ liên tục */

      const chonNgay = async (d, { tieu = false, cham = false } = {}) => {
        const doi = d !== st.ngay || st.qua;
        st.ngay = d; st.qua = false;
        if (doi) { st.trang = 1; luotNgay++; cham ? taiNgayCham() : taiNgay(); }
        if (luoi.dataset.khoang !== khoa()) await taiLuoi(); else { if (dangTai !== khoa()) luotLuoi++; danhDau(); } /* lượt đang tải đúng lưới này thì để nó về, bỏ đi là số cũ nằm lại */
        if (tieu && st.ngay === d) oNgay_(d)?.focus({ preventScroll: true });
      };
      const buoc = n => chonNgay(st.xem === 'tuan' ? congNgay(st.ngay, 7 * n) : congThang(st.ngay, n));
      const taiLai = async () => {
        App.demViec();
        await Promise.all([taiLuoi(), taiNgay()]);
        /* Dòng vừa bấm đã mất thì đưa bàn phím về ngày đang chọn */
        if (document.activeElement === document.body) oNgay_(st.ngay)?.focus({ preventScroll: true });
      };

      on(luoi, 'click', '[data-ngay]', b => chonNgay(b.dataset.ngay, { tieu: true }));
      on(luoi, 'keydown', '[data-ngay]', (b, e) => {
        if (e.ctrlKey || e.altKey || e.metaKey) return;
        const d = st.ngay; /* không lấy từ ô: lưới tháng mới có thể chưa kịp hiện */
        const den = PHIM[e.key] ? congNgay(d, PHIM[e.key]) : e.key === 'PageUp' ? congThang(d, -1) : e.key === 'PageDown' ? congThang(d, 1)
          : e.key === 'Home' ? congNgay(d, -thuMay(d)) : e.key === 'End' ? congNgay(d, 6 - thuMay(d)) : '';
        if (den) { e.preventDefault(); chonNgay(den, { tieu: true, cham: true }); }
      });
      on(el, 'click', '[data-buoc]', b => buoc(+b.dataset.buoc));
      on(el, 'click', '[data-nay]', () => chonNgay(homNay()));
      on(el, 'click', '[data-xem]', b => { st.xem = b.dataset.xem; nho.dat('lich-xem', st.xem); taiLuoi(); });
      on(el, 'click', '[data-qua]', async () => { st.qua = !st.qua; st.trang = 1; danhDau(); await taiNgay(); if (dt.matches && st.qua) $('.lich-phai', el).scrollIntoView({ behavior: 'smooth', block: 'start' }); });
      on(el, 'click', '[data-giai]', giaiThich);
      on(el, 'click', '[data-loai]', b => {
        st.loai = b.dataset.loai; st.trang = 1;
        veSo(); taiNgay();
      });
      on(el, 'change', '[name=owner]', s => { st.owner = s.value; st.trang = 1; taiLuoi(); taiNgay(); });
      on(el, 'click', '[data-lai]', taiLai);
      on(el, 'click', '[data-them]', () => themViec(st.ngay, d => { Object.assign(st, { ngay: d, qua: false, trang: 1 }); taiLai(); }));

      /* Điện thoại: vuốt ngang trên lịch để sang tuần, tháng khác */
      let cham = null;
      luoi.addEventListener('touchstart', e => { cham = e.touches.length === 1 ? e.touches[0] : null; }, { passive: true });
      luoi.addEventListener('touchend', e => {
        if (!cham) return;
        const x = e.changedTouches[0].clientX - cham.clientX, y = e.changedTouches[0].clientY - cham.clientY;
        if (Math.abs(x) > 60 && Math.abs(x) > 2 * Math.abs(y)) buoc(x < 0 ? 1 : -1);
      }, { passive: true });

      const cua = b => viec.find(v => v.id === +b.closest('[data-viec]').dataset.viec);
      const ghiKQ = v => App.ghiNhan({ customer: { ...v, id: v.customer_id, status: v.c_status }, task: v, xong: taiLai });
      const huy = async v => {
        if (!await App.hoi('Bỏ việc này khỏi lịch?', { nut: 'Bỏ việc này', nguy: true, giaiThich: `${v.name}: ${tenMoc(v)}, hẹn ${fmt.ngay(v.due)}. Các việc khác của khách vẫn giữ nguyên.` })) return;
        if (await App.lam(null, () => api.post('/api/viec/huy', { id: v.id }), 'Đã hủy việc')) taiLai();
      };
      on(khungDS, 'click', '.phan-trang [data-trang]', async b => { st.trang = +b.dataset.trang; await taiNgay(); $('.lich-phai', el).scrollIntoView({ block: 'nearest' }); $('.lich-ten', khungDS)?.focus({ preventScroll: true }); });
      on(khungDS, 'change', '[name=moi]', () => { st.trang = 1; taiNgay(); });
      on(khungDS, 'click', '[data-viec]', (d, e) => { if (!e.target.closest('a, button:not([data-mo])') && !String(getSelection())) App.moKhach(cua(d).customer_id); });
      on(khungDS, 'click', '[data-ghi]', b => ghiKQ(cua(b)));
      on(khungDS, 'click', '[data-them-lam]', b => {
        const v = cua(b), rieng = v.kind === 'giao';
        App.menu(b, [!rieng && { ten: 'Ghi kết quả', icon: 'xong', lam: () => ghiKQ(v) },
          !rieng && App.duocVao('tro-ly') && { ten: 'Gọi theo kịch bản', icon: 'goi', lam: () => App.diToi('tro-ly', { khach: v.customer_id, viec: v.id }) },
          { ten: 'Dời lịch', icon: 'lich', lam: () => App.doiLich(v, taiLai) },
          { ten: 'Mở hồ sơ', icon: 'nguoi', lam: () => App.moKhach(v.customer_id) },
          !rieng && { ten: 'Hủy việc', icon: 'xoa', do: true, lam: () => huy(v) }]);
      });

      /* Kéo một việc thả vào ngày trên lịch để dời; giờ hẹn giữ nguyên */
      const oTha = e => { const b = e.target.closest?.('[data-ngay]'); return b && b.dataset.ngay >= homNay() && b.dataset.ngay !== keo.due ? b : null; };
      const sang = b => { $$('.nhan-tha', luoi).forEach(x => x !== b && x.classList.remove('nhan-tha')); b?.classList.add('nhan-tha'); };
      on(khungDS, 'dragstart', '[data-viec]', (d, e) => { keo = cua(d); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', keo.name); setTimeout(() => { if (keo) { d.classList.add('nhac-len'); luoi.classList.add('dang-keo'); } }); });
      khungDS.addEventListener('dragend', () => { keo = null; sang(null); luoi.classList.remove('dang-keo'); $('.nhac-len', khungDS)?.classList.remove('nhac-len'); });
      luoi.addEventListener('dragover', e => { if (!keo) return; const b = oTha(e); if (b) e.preventDefault(); sang(b); });
      luoi.addEventListener('dragleave', e => { if (!luoi.contains(e.relatedTarget)) sang(null); });
      luoi.addEventListener('drop', e => {
        const v = keo, b = v && oTha(e);
        if (!b) return;
        e.preventDefault();
        const due = b.dataset.ngay;
        if (v.gio && due === homNay() && v.gio < new Date().toTimeString().slice(0, 5)) return App.toast(`${gioChu(v.gio)} hôm nay đã qua. Dùng Dời lịch để chọn giờ khác`, 'loi');
        App.lam(null, async () => { await api.post('/api/viec/doi', { id: v.id, due }); await taiLai(); }, `Đã dời ${v.name} sang ${fmt.ngay(due)}`);
      });

      await Promise.all([taiLuoi(), taiNgay()]);
    },
  });
})();
