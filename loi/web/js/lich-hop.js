'use strict';
/* Các hộp của Lịch chăm sóc: xử lý một việc, dời một việc, dời nhiều việc, thêm việc, giải thích mốc. Màn chính ở lich.js, dùng qua App.Lich */
(() => {
  const L = App.Lich = {};
  /* Giao hàng và sự cố gộp vào "Khác" */
  const loaiCua = v => ['follow', 'cskh', 'goi'].includes(v.kind) ? v.kind : 'khac';
  const tenMoc = v => v.milestone == null ? v.title
    : v.kind === 'follow' ? `Follow ngày ${v.milestone}`
      : v.kind === 'cskh' ? (v.milestone === 0 ? 'Chăm sóc ngày nhận hàng' : `Chăm sóc ngày ${v.milestone} sau nhận hàng`) : v.title;

  const gioChu = g => g.replace(/^0/, '');
  const daDoi = v => v.so_lan_doi >= 2 ? html`<small class="lich-da-doi">Đã dời ${v.so_lan_doi} lần</small>` : '';

  /* Ô ngày và giờ hẹn kèm nút chọn nhanh, dùng chung cho dời lịch và thêm việc */
  const oHen = (nhan, due, gio = '') => {
    const nay = homNay(), nut = (o_, ds) => html`<div class="lich-nhanh">${ds.map(([t, v, nho]) => html`<button type="button" class="nut" data-dat="${o_}" data-gt="${v}">${t}${nho ? html`<small data-dem-ngay="${v}">${nho}</small>` : ''}</button>`)}</div>`;
    return html`<div class="o lich-hen"><span>${nhan}</span>${nut('due', [['Hôm nay', 0], ['Ngày mai', 1], ['3 ngày nữa', 3], ['1 tuần nữa', 7]].map(([t, n]) => { const d = congNgay(nay, n); return [t, d, fmt.ngayNgan(d)]; }))}${oNgay('due', due, { min: nay, nhan })}</div>
      <div class="o lich-hen"><span>Giờ hẹn (không bắt buộc)</span>${nut('gio', [['Sáng 9:00', '09:00'], ['Chiều 14:00', '14:00'], ['Tối 19:30', '19:30']])}<input type="time" name="gio" value="${gio}" aria-label="Giờ hẹn"></div>`;
  };
  /* Ngày chọn nhanh kèm số việc người đó đang có, để khỏi dồn vào ngày đã đông. Không lấy được số thì chỉ còn ngày */
  const demNgay = async (dlg, ai) => {
    if (!App.co('lich')) return;
    const nay = homNay();
    try {
      const { ngay } = await api.get('/api/viec/thang', { tu: nay, den: congNgay(nay, 7), owner: ai ?? '' });
      for (const o_ of $$('[data-dem-ngay]', dlg)) o_.textContent = `${fmt.ngayNgan(o_.dataset.demNgay)}, ${ngay[o_.dataset.demNgay]?.tong || 0} việc`;
    } catch { /* giữ nguyên ngày */ }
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
      mo: dlg => { noiHen(dlg); demNgay(dlg, viec.owner_id); $('[data-dat][aria-pressed=true]', dlg)?.focus(); },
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
            if (dienThoai()) vung.scrollIntoView({ block: 'start' }); /* chừa chỗ cho kết quả phía trên bàn phím */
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

  /* Một việc, xử lý tại chỗ: gọi, nhắn, xong, dời. Điện thoại là tấm trượt từ dưới lên, nút nằm trong tầm ngón cái */
  L.moViec = (v, xong) => {
    const ghi = App.co('ghi'), lienHe = !v.dnc, lam = ghi && !['giao', 'su_co'].includes(v.kind), doi = ghi && v.kind !== 'su_co', nay = homNay();
    const mau = lam && lienHe && App.loiNhan(v), khach = { ...v, id: v.customer_id, status: v.c_status };
    const dlg = App.modal({
      tieuDe: v.name, rong: 'nho lich-tam', huongDan: 'lich', than: html`<p class="lich-tam-ai">${soMang(v.phone)}${v.c_status ? nhanTT(v.c_status) : ''}${v.muc ? html`<span class="tt xau">Mức ${v.muc.toLowerCase()}</span>` : ''}</p>
        <div class="lich-tam-viec lich-${loaiCua(v)}"><p><i class="lich-cham"></i><b>${v.title}</b></p>
          <p class="mo ${v.due < nay ? 'qua-han' : ''}">${v.gio ? gioChu(v.gio) + ', ' : ''}${thuNgay(v.due)} (${hanChu(v.due).toLowerCase()})</p>
          ${v.owner_name && App.co('xem_het') ? html`<p class="mo">${v.owner_name} phụ trách</p>` : ''}${daDoi(v)}
          ${mau ? html`<p class="lich-loi" title="Lời nhắn mẫu của mốc này">${App.dienLoi(mau, khach)}</p>` : ''}</div>
        ${doi ? html`<div class="lich-tam-doi"><h3>Dời sang</h3><div class="lich-nhanh">${[['Ngày mai', 1], ['3 ngày nữa', 3], ['1 tuần nữa', 7]].map(([t, n]) => { const d = congNgay(nay, n); return html`<button type="button" class="nut" data-sang="${d}" ${d === v.due ? 'disabled' : ''}>${t}<small data-dem-ngay="${d}">${fmt.ngayNgan(d)}</small></button>`; })}<button type="button" class="nut" data-lam="doi">Ngày khác<small>Chọn giờ</small></button></div></div>` : ''}
        <div class="lich-tam-nut">${lienHe ? html`<button class="nut" ${nutBamGoi(v.phone, { ten: v.name, id: v.customer_id, viec: ['giao', 'su_co'].includes(v.kind) ? 0 : v.id })}>${icon('goi')}Gọi</button><button type="button" class="nut" data-lam="nhan" aria-haspopup="menu">${icon('chat')}Nhắn</button>` : html`<p class="mo">Khách đã từ chối liên hệ</p>`}
          ${lam ? html`<button type="button" class="nut chinh" data-lam="xong">${icon('xong')}Xong</button>` : ''}</div>
        <div class="lich-tam-phu"><button type="button" class="nut phu be" data-lam="ho-so">Mở hồ sơ</button>${lam && lienHe && App.duocVao('tro-ly') ? html`<button type="button" class="nut phu be" data-lam="kich-ban">Gọi theo kịch bản</button>` : ''}${lam ? html`<button type="button" class="nut phu be do" data-lam="huy">Bỏ việc này</button>` : ''}</div>` });
    const ghiKQ = () => { dlg.dong(); L.ghiKQ(v, xong); };
    const viec = {
      doi: () => { dlg.dong(); App.doiLich(v, xong); }, xong: ghiKQ, huy: () => { dlg.dong(); L.huy(v, xong); },
      nhan: b => App.nhanKhach(b, khach, v, { dong: dlg.dong, sau: ghiKQ }),
      'ho-so': () => { dlg.dong(); App.moKhach(v.customer_id); },
      'kich-ban': () => { dlg.dong(); App.diToi('tro-ly', { khach: v.customer_id, viec: v.id }); },
    };
    on(dlg, 'click', '[data-lam]', b => viec[b.dataset.lam](b));
    on(dlg, 'click', '[data-sang]', async b => {
      const due = b.dataset.sang;
      if (await App.lam(b, () => api.post('/api/viec/doi', { id: v.id, due }), `Đã dời ${v.name} sang ${fmt.ngay(due)}`)) { dlg.dong(); xong(); }
    });
    if (doi) demNgay(dlg, v.owner_id);
    if (!camUng()) $('.lich-tam-nut .chinh, .lich-tam-nut .nut', dlg)?.focus({ preventScroll: true });
  };
  L.ghiKQ = (v, xong) => App.ghiNhan({ customer: { ...v, id: v.customer_id, status: v.c_status }, task: v, xong });
  L.huy = async (v, xong) => {
    if (!await App.hoi('Bỏ việc này khỏi lịch?', { nut: 'Bỏ việc này', nguy: true, giaiThich: `${v.name}: ${tenMoc(v)}, hẹn ${fmt.ngay(v.due)}. Các việc khác của khách vẫn giữ nguyên.` })) return;
    if (await App.lam(null, () => api.post('/api/viec/huy', { id: v.id }), 'Đã hủy việc')) xong();
  };

  /* Dời nhiều việc: cùng một ngày, hoặc rải đều nhiều ngày. Máy chủ tính thử nên thấy trước từng ngày sẽ có bao nhiêu việc. owner: nhân viên đang lọc trên Lịch, để số xem trước khớp với lịch */
  L.doiLoat = (ids, { rai = false, owner = '', xong }) => {
    const mai = congNgay(homNay(), 1), nay = homNay();
    let luot = 0;
    const doc = dlg => { const f = App.form($('form', dlg)); return { ids, owner, due: f.due, rai: f.kieu === 'rai' ? +f.so_ngay : 1, nghi_cn: f.kieu === 'rai' && f.nghi_cn }; };
    const xemThu = async dlg => {
      const l = ++luot, d = doc(dlg), o_ = $('[data-thu]', dlg);
      if (!d.due || d.due < nay) return ve(o_, html`<p class="mo">Chọn ngày từ hôm nay trở đi</p>`);
      try {
        const r = await App.nap(o_, () => api.post('/api/viec/doi_loat', { ...d, xem: true }));
        if (l !== luot || !dlg.open) return;
        const max = Math.max(1, ...r.ngay.map(x => x.co + x.them));
        ve(o_, html`<h3>Sau khi dời</h3><ul class="lich-thu-ds">${r.ngay.map(x => html`<li><span>${thuNgay(x.ngay).replace(/\/\d{4}$/, '')}</span><i aria-hidden="true"><u style="width:${x.co / max * 100}%"></u><u class="them" style="width:${x.them / max * 100}%"></u></i><b class="so">${fmt.so(x.co + x.them)} việc</b></li>`)}</ul>
          <p class="lich-chu"><span><i></i>Đang có</span><span><i class="them"></i>Dời tới</span></p>
          ${r.bo_gio ? html`<p class="mo">${r.bo_gio} việc có giờ hẹn cũ đã qua, dời sang hôm nay sẽ bỏ giờ.</p>` : ''}${r.bo_qua.length ? html`<p class="qua-han">${r.bo_qua.length} việc không dời được: ${r.bo_qua[0].vi}</p>` : ''}`);
      } catch (e) { if (l === luot) ve(o_, html`<p class="qua-han">${e.message}</p>`); }
    };
    App.modal({
      tieuDe: `Dời ${fmt.so(ids.length)} việc`, huongDan: 'lich.nhieu', rong: 'nho', nut: `Dời ${fmt.so(ids.length)} việc`,
      than: html`<div class="luoi mot lich-loat"><div role="radiogroup" aria-label="Cách dời" class="lich-cach"><label class="the-chon"><input type="radio" name="kieu" value="mot" ${rai ? '' : 'checked'}>Cùng một ngày</label><label class="the-chon"><input type="radio" name="kieu" value="rai" ${rai ? 'checked' : ''}>Rải đều nhiều ngày</label></div>
        <div class="o lich-hen"><span data-nhan-ngay></span><div class="lich-nhanh">${[['Hôm nay', 0], ['Ngày mai', 1], ['3 ngày nữa', 3], ['1 tuần nữa', 7]].map(([t, n]) => html`<button type="button" class="nut" data-dat="due" data-gt="${congNgay(nay, n)}">${t}<small>${fmt.ngayNgan(congNgay(nay, n))}</small></button>`)}</div>${oNgay('due', rai ? nay : mai, { min: nay, nhan: 'Ngày mới' })}</div>
        <div class="lich-rai" data-rai><label class="o"><span>Rải trong</span>${chon('so_ngay', [2, 3, 4, 5, 7, 10, 14].map(n => [n, n + ' ngày']), ids.length > 40 ? 5 : 3)}</label><label class="kiem"><input type="checkbox" name="nghi_cn" checked> Không xếp vào Chủ nhật</label></div>
        <div data-thu class="lich-thu-o" aria-live="polite"></div><p class="mo">Giờ hẹn giữ nguyên. Việc trễ lâu nhất được xếp làm trước.</p></div>`,
      luu: async (f, dlg) => {
        const d = doc(dlg);
        if (!d.due || d.due < nay) throw new Error('Chọn ngày từ hôm nay trở đi');
        const r = await api.post('/api/viec/doi_loat', d);
        App.toast(r.bo_qua.length ? `Đã dời ${fmt.so(r.xong)} việc. ${r.bo_qua.length} việc chưa dời: ${r.bo_qua[0].vi}` : `Đã dời ${fmt.so(r.xong)} việc`, r.xong ? 'ok' : 'loi', { lau: r.bo_qua.length ? 6000 : 0 });
        xong();
      },
      mo: dlg => {
        const cham = tre(() => xemThu(dlg), 200), doiCach = () => { const r = $('[name=kieu]:checked', dlg).value === 'rai'; $('[data-rai]', dlg).hidden = !r; $('[data-nhan-ngay]', dlg).textContent = r ? 'Bắt đầu từ' : 'Ngày mới'; };
        noiHen(dlg); doiCach(); xemThu(dlg);
        on(dlg, 'change', '[name=kieu]', doiCach);
        on(dlg, 'input', '[name]', cham); on(dlg, 'change', '[name]', cham);
      },
    });
  };

  L.giaiThich = () => {
    const ds = (moc, chu) => html`<ul class="lich-moc">${Object.entries(moc).map(([m, ten]) => html`<li><b class="so">${chu(+m)}</b>${ten}</li>`)}</ul>`;
    App.modal({
      tieuDe: 'Lịch tự đặt theo mốc nào', rong: 'nho', than: html`<h3>Khách chưa mua <span class="mo">tính từ lần tư vấn đầu</span></h3>${ds(App.meta.moc_follow, m => `Ngày ${m}`)}
        <p class="mo">Hết các mốc thì hỏi lại mỗi ${App.meta.quy_trinh.hoi_lai} ngày.</p>
        <h3>Khách đã mua <span class="mo">tính từ ngày nhận hàng</span></h3>${ds(App.meta.moc_cskh, m => m ? `Ngày ${m}` : 'Ngày nhận')}
        <p class="mo">Mời mua lại từ ngày ${App.meta.quy_trinh.mua_lai}. Hết các mốc thì hỏi thăm mỗi ${App.meta.quy_trinh.dinh_ky} ngày.</p>
        <p class="mo">Khách từ chối liên hệ thì lịch dừng. Khách đang có sự cố thì lịch tạm dừng đến khi xử lý xong.</p>${App.co('cd_gia') ? html`<p><a href="#cai-dat?tab=quy-trinh">Sửa quy trình chăm lại</a></p>` : ''}` });
  };

  Object.assign(L, { loaiCua, tenMoc, gioChu });
})();
